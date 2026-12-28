/**
 * The Journal, in four sections: cursed spirits by grade, cursed tools, curse users and sorcerers. It fills up while playing.
 *  - A spirit is a dark shape and a hint until the first meeting, then who it is, and how to beat it once one of them is exorcised.
 *    The texts are jjk.curse.<key>.hint, .what and .how; the pictures come from dev/tools/make_portraits.py.
 *  - A tool is a dark shape until the curse that leaves it is exorcised: the first time it always does.
 *  - The people are only heard of. None of them is in the world, so nothing here may promise that they come. A higher grade hears of more of them.
 *    jjk.who.<key>.name and .text; the signs are in dev/tools/make_ui_art.py.
 */
import { CURSES, GRADES, TOOLS } from "./config.js";
import { drawing, FLAG, lines, noted, OURS, page, paragraphs } from "./handbook.js";
import { getState } from "./state.js";
import { gradeBadge, gradeName, join, tr, txt } from "./ui.js";

/** @typedef {import("./handbook.js").Book} Book */
/** @typedef {import("./handbook.js").Page} Page */
/** @typedef {import("./handbook.js").Thing} Thing */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./state.js").TechniqueKey} TechniqueKey */

/** Curses with pictures and a short line of their own for the page of portraits. A curse without them still gets its page. */
const DRAWN = new Set(["flyhead", "lurker", "mimic", "slit_woman", "latchkey", "ganesha"]);
/** Portraits in the row of one grade. Up to `NAMED` of them have their names beside them. */
const ROW = 5;
const NAMED = 2;

/** Who leaves which tool behind. @type {Record<keyof typeof TOOLS, string>} */
const LEFT_BY = { shears: "jjk:slit_woman", spare_key: "jjk:latchkey", tusk: "jjk:ganesha" };

/**
 * People from the story, by the grade at which a player hears of them. With a technique instead: the one who has the player's own.
 * That one is known from the start, and nobody else ever sees the name here.
 * @typedef {{ key: string, gradeIndex: number, technique?: TechniqueKey }} Person
 * @type {Record<"users" | "sorcerers", Person[]>}
 */
const PEOPLE = {
  users: [
    { key: "sukuna", gradeIndex: 0, technique: "shrine" },
    { key: "juzo", gradeIndex: 0 },
    { key: "haruta", gradeIndex: 1 },
    { key: "geto", gradeIndex: 2 },
    { key: "toji", gradeIndex: 3 },
    { key: "uraume", gradeIndex: 3 },
    { key: "kenjaku", gradeIndex: 4 },
  ],
  sorcerers: [
    { key: "gojo", gradeIndex: 0, technique: "limitless" },
    { key: "todo", gradeIndex: 0, technique: "boogie_woogie" },
    { key: "naoya", gradeIndex: 0, technique: "projection" },
    { key: "megumi", gradeIndex: 0, technique: "ten_shadows" },
    { key: "yuji", gradeIndex: 0 },
    { key: "maki", gradeIndex: 0 },
    { key: "nobara", gradeIndex: 1 },
    { key: "panda", gradeIndex: 2 },
    { key: "inumaki", gradeIndex: 3 },
    { key: "nanami", gradeIndex: 3 },
    { key: "yuta", gradeIndex: 4 },
  ],
};

/** A name that stands out from the words after it. @param {import("@minecraft/server").RawMessage} name */
const bright = (name) => join(txt("§h"), name, txt("§r"));

// ---------------------------------------------------------------- sections

/** @param {Book} book @returns {Page} */
export function journalPage(book) {
  return page(book, (here) => {
    const st = getState(book.player);
    const curses = Object.keys(CURSES);
    const beaten = curses.filter((type) => st.journal[type] > 0).length;
    const met = curses.filter((type) => st.journal[type] !== undefined).length;
    const tools = toolKeys();
    /** @param {string} key @param {string} icon @param {Page} to @param {number} have @param {number} all */
    const section = (key, icon, to, have, all) =>
      noted({ label: tr(`jjk.journal.${key}`), icon: drawing(icon), flag: FLAG.lit, to },
        key === "spirits" && beaten === all ? tr("jjk.journal.complete", [String(all)]) : tr(`jjk.journal.${key}.count`, [String(have), String(all)]));
    /** @param {"users" | "sorcerers"} side */
    const people = (side) => section(side, side, peoplePage(book, side, here), peopleOf(st, side).filter((who) => heardOf(st, who)).length, peopleOf(st, side).length);
    return {
      kind: "sections",
      tab: "journal",
      title: tr("jjk.book.journal"),
      things: [
        ...section("spirits", "topic_curses", spiritsPage(book, here), met, curses.length),
        ...section("tools", "topic_tools", toolsPage(book, here), tools.filter((key) => isFound(st, key)).length, tools.length),
        ...people("users"),
        ...people("sorcerers"),
      ],
    };
  });
}

// ---------------------------------------------------------------- cursed spirits

/** @param {string} type */
const keyOf = (type) => type.slice(type.indexOf(":") + 1);

/** @param {string} type index of its grade */
function rankOf(type) {
  const { gradeId } = /** @type {Record<string, { gradeId: string }>} */ (CURSES)[type];
  return Math.max(0, GRADES.findIndex(({ id }) => id === gradeId));
}

/** @param {string} type */
const curseName = (type) => tr(`entity.${type}.name`);

/** @param {string} key @param {boolean} met */
function portrait(key, met) {
  if (!DRAWN.has(key)) return undefined;
  return met ? `textures/ui/${OURS}curse_${key}.png` : `textures/ui/${OURS}curse_${key}_dark.png`;
}

/** What the player has to do with it so far. @param {number | undefined} count exorcised; undefined = never met */
function tally(count) {
  if (count === undefined) return tr("jjk.journal.unmet");
  return count === 0 ? tr("jjk.journal.met") : tr("jjk.journal.count", [String(count)]);
}

/** A row for every grade, the weakest first. @param {Book} book @param {Page} back @returns {Page} */
function spiritsPage(book, back) {
  return page(book, (here) => {
    const { journal } = getState(book.player);
    const all = Object.keys(CURSES);
    const beaten = all.filter((type) => journal[type] > 0).length;
    /** @param {string} type @param {boolean} named @returns {Thing} */
    const face = (type, named) => {
      const key = keyOf(type);
      const count = journal[type];
      const name = count === undefined ? tr("jjk.journal.unmet") : curseName(type);
      const note = count !== undefined ? tally(count) : tr(DRAWN.has(key) ? `jjk.journal.${key}` : `jjk.curse.${key}.hint`);
      return {
        label: lines([count === undefined ? name : bright(name), note]), icon: portrait(key, count !== undefined),
        flag: (named ? FLAG.wide : "") + (count === undefined ? "" : count > 0 ? FLAG.lit : FLAG.next),
        to: cursePage(book, type, here), plain: join(gradeBadge(rankOf(type)), txt(" "), name, txt("\n"), note),
      };
    };
    return {
      kind: "spirits",
      tab: "journal",
      title: tr("jjk.journal.spirits"),
      body: tr("jjk.journal.progress", [String(beaten), String(all.length)]),
      things: [
        ...GRADES.map((_, rank) => /** @type {Thing} */ ({ label: gradeName(rank), only: "look" })),
        ...GRADES.flatMap((_, rank) => {
          const types = all.filter((type) => rankOf(type) === rank);
          const row = Array.from({ length: ROW }, (_, i) => (types[i] ? face(types[i], types.length <= NAMED) : {}));
          return [...row, ...types.slice(ROW).map((type) => /** @type {Thing} */ ({ ...face(type, false), only: "list" }))];
        }),
      ],
      back,
    };
  });
}

/** @param {Book} book @param {string} type @param {Page} back @returns {Page} */
function cursePage(book, type, back) {
  return page(book, () => {
    const key = keyOf(type);
    const count = getState(book.player).journal[type];
    const met = count !== undefined;
    const grade = gradeName(rankOf(type));
    const words = met
      ? [tr(`jjk.curse.${key}.what`), count > 0 ? tr(`jjk.curse.${key}.how`) : tr("jjk.journal.how_later")]
      : [tr(`jjk.curse.${key}.hint`)];
    return {
      kind: "page",
      tab: "journal",
      title: met ? curseName(type) : tr("jjk.journal.unmet"),
      body: paragraphs(words),
      plainBody: paragraphs([met ? lines([grade, tally(count)]) : grade, ...words]),
      things: [{ label: met ? lines([grade, tally(count)]) : grade, icon: portrait(key, met), flag: FLAG.lit, only: "look" }],
      back,
    };
  });
}

// ---------------------------------------------------------------- cursed tools

const toolKeys = () => /** @type {(keyof typeof TOOLS)[]} */ (Object.keys(TOOLS));
/** The first one of its curse to be exorcised always leaves it. @param {PlayerState} st @param {keyof typeof TOOLS} key */
const isFound = (st, key) => st.journal[LEFT_BY[key]] > 0;
/** The numbers in jjk.journal.tool.<key>.more. @type {Record<keyof typeof TOOLS, () => number[]>} */
const TOOL_NUMBERS = {
  shears: () => [(TOOLS.shears.wound.times * TOOLS.shears.wound.every) / 20],
  spare_key: () => [TOOLS.spare_key.range, TOOLS.spare_key.ticks / 20, TOOLS.spare_key.bossTicks / 20],
  tusk: () => [TOOLS.tusk.range],
};
/** @param {keyof typeof TOOLS} key @param {boolean} found */
const toolPicture = (key, found) => (found ? `textures/items/${TOOLS[key].item.replace(":", "_")}.png` : `textures/ui/${OURS}tool_${key}_dark.png`);
/** @param {keyof typeof TOOLS} key @param {boolean} found */
const toolName = (key, found) => (found ? tr(`item.${TOOLS[key].item}`) : tr("jjk.journal.not_found"));
/** @param {keyof typeof TOOLS} key @param {boolean} found */
const origin = (key, found) => (found ? tr("jjk.journal.left_by", join(curseName(LEFT_BY[key]))) : tr("jjk.journal.left_by_grade", join(gradeName(rankOf(LEFT_BY[key])))));

/** @param {Book} book @param {Page} back @returns {Page} */
function toolsPage(book, back) {
  return page(book, (here) => {
    const st = getState(book.player);
    return {
      kind: "tools",
      tab: "journal",
      title: tr("jjk.journal.tools"),
      things: toolKeys().flatMap((key) => {
        const found = isFound(st, key);
        return noted(
          {
            label: toolName(key, found), icon: toolPicture(key, found), flag: found ? FLAG.lit : undefined, to: toolPage(book, key, here),
            plain: lines([toolName(key, found), origin(key, found)]),
          },
          found ? lines([tr(`jjk.journal.tool.${key}`), origin(key, found)]) : origin(key, found),
        );
      }),
      back,
    };
  });
}

/** @param {Book} book @param {keyof typeof TOOLS} key @param {Page} back @returns {Page} */
function toolPage(book, key, back) {
  return page(book, () => {
    const found = isFound(getState(book.player), key);
    const words = found
      ? [join(tr(TOOLS[key].lore), txt("§r")), tr(`jjk.journal.tool.${key}`), tr(`jjk.journal.tool.${key}.more`, TOOL_NUMBERS[key]().map(String))]
      : [tr("jjk.journal.tool_later")];
    return {
      kind: "page",
      tab: "journal",
      title: toolName(key, found),
      body: paragraphs(words),
      plainBody: paragraphs([origin(key, found), ...words]),
      things: [{ label: origin(key, found), icon: toolPicture(key, found), only: "look" }],
      back,
    };
  });
}

// ---------------------------------------------------------------- people

/** @param {PlayerState} st @param {"users" | "sorcerers"} side */
const peopleOf = (st, side) => PEOPLE[side].filter(({ technique }) => technique === undefined || technique === st.technique);
/** @param {PlayerState} st @param {Person} who */
const heardOf = (st, who) => st.gradeIndex >= who.gradeIndex;
/** @param {Person} who @param {boolean} known */
const signOf = (who, known) => `textures/ui/${OURS}who_${who.key}${known ? "" : "_dark"}.png`;
/** @param {Person} who @param {boolean} known */
const aboutLater = (who, known) => (known ? tr(`jjk.who.${who.key}.text`) : tr("jjk.journal.later", join(gradeName(who.gradeIndex))));

/** @param {Book} book @param {"users" | "sorcerers"} side @param {Page} back @returns {Page} */
function peoplePage(book, side, back) {
  return page(book, (here) => {
    const st = getState(book.player);
    return {
      kind: "people",
      tab: "journal",
      title: tr(`jjk.journal.${side}`),
      things: peopleOf(st, side).map((who) => {
        const known = heardOf(st, who);
        return {
          label: known ? tr(`jjk.who.${who.key}.name`) : aboutLater(who, known), icon: signOf(who, known), flag: known ? FLAG.lit : undefined,
          to: personPage(book, side, who, here),
        };
      }),
      back,
    };
  });
}

/** @param {Book} book @param {"users" | "sorcerers"} side @param {Person} who @param {Page} back @returns {Page} */
function personPage(book, side, who, back) {
  return page(book, () => {
    const known = heardOf(getState(book.player), who);
    const what = tr(`jjk.journal.${side}.one`);
    return {
      kind: "page",
      tab: "journal",
      title: known ? tr(`jjk.who.${who.key}.name`) : tr("jjk.journal.unheard"),
      body: aboutLater(who, known),
      plainBody: paragraphs([what, aboutLater(who, known)]),
      things: [{ label: known ? lines([what, tr("jjk.journal.heard")]) : what, icon: signOf(who, known), only: "look" }],
      back,
    };
  });
}
