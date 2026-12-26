/**
 * The Journal: one page with a portrait of every curse in order of grade, and a page for each of them. It fills up while playing:
 * a dark shape and a hint until the first meeting, then who it is, and how to beat it once one of them is exorcised.
 * The texts are jjk.curse.<key>.hint, .what and .how; the pictures come from dev/tools/make_portraits.py.
 */
import { CURSES, GRADES } from "./config.js";
import { FLAG, lines, OURS, page, paragraphs } from "./handbook.js";
import { getState } from "./state.js";
import { gradeBadge, gradeName, join, tr, txt } from "./ui.js";

/** @typedef {import("./handbook.js").Book} Book */
/** @typedef {import("./handbook.js").Page} Page */
/** @typedef {import("./handbook.js").Thing} Thing */

/** Curses with pictures and a short line of their own for the page of portraits. A curse without them still gets its page. */
const DRAWN = new Set(["flyhead", "lurker", "mimic", "slit_woman", "latchkey", "ganesha"]);

/** @param {string} type */
const keyOf = (type) => type.slice(type.indexOf(":") + 1);

/** @param {string} type index of its grade */
function rankOf(type) {
  const { gradeId } = /** @type {Record<string, { gradeId: string }>} */ (CURSES)[type];
  return Math.max(0, GRADES.findIndex(({ id }) => id === gradeId));
}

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

/** @param {Book} book @returns {Page} */
export function journalPage(book) {
  return page(book, () => {
    const { journal } = getState(book.player);
    const all = Object.keys(CURSES).sort((a, b) => rankOf(a) - rankOf(b));
    const met = all.filter((type) => journal[type] !== undefined).length;
    const beaten = all.filter((type) => journal[type] > 0).length;
    return {
      kind: "journal",
      tab: "journal",
      title: tr("jjk.book.journal"),
      body: beaten === all.length ? tr("jjk.journal.complete") : tr("jjk.journal.progress", [String(met), String(beaten), String(all.length)]),
      things: all.flatMap((type) => {
        const key = keyOf(type);
        const count = journal[type];
        const name = count === undefined ? tr("jjk.journal.unmet") : tr(`entity.${type}.name`);
        const note = count !== undefined ? tally(count) : tr(DRAWN.has(key) ? `jjk.journal.${key}` : `jjk.curse.${key}.hint`);
        return /** @type {Thing[]} */ ([
          {
            label: name, icon: portrait(key, count !== undefined),
            flag: count === undefined ? FLAG.dim : count > 0 ? FLAG.lit : FLAG.next,
            to: cursePage(book, type), plain: join(gradeBadge(rankOf(type)), txt(" "), name, txt("\n"), note),
          },
          { label: note, only: "look" },
          { label: gradeBadge(rankOf(type)), only: "look" },
        ]);
      }),
    };
  });
}

/** @param {Book} book @param {string} type @returns {Page} */
function cursePage(book, type) {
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
      title: met ? tr(`entity.${type}.name`) : tr("jjk.journal.unmet"),
      body: paragraphs(words),
      plainBody: paragraphs([met ? lines([grade, tally(count)]) : grade, ...words]),
      things: [{ label: met ? lines([grade, tally(count)]) : grade, icon: portrait(key, met), flag: FLAG.lit, only: "look" }],
      back: journalPage(book),
    };
  });
}
