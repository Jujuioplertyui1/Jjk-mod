/**
 * The Handbook: a small window with five tabs at its left edge (Skill tree, Moves, Journal, Guide, Settings). It shows the player's own
 * technique and no other: the only door to the rest is the page where a technique is chosen, once at the start and later from Settings.
 *
 * Every page is told once, as a list of things to show, and drawn in one of two ways. In our own look (JJK_RP/ui/jjk_book.json, written by
 * dev/tools/make_ui.py) every button has its fixed place, so a page always sends SLOTS of them. The plain list is the game's own menu:
 * what can be tapped first, the tabs last. It needs nothing of ours, so it is the way out if our look ever fails: it opens with
 * "Plain menus" on, and always while sneaking. And if the book is closed again and again without one tap ever arriving, it asks in the
 * game's own menu whether its buttons can be seen.
 */
import { EquipmentSlot, GameMode, world } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { changeTechnique, giveKit } from "./abilities.js";
import { BLACK_FLASH, CE, DASH, DOMAINS, GRADES, HANDBOOK_ITEM, MAXIMUM, MOVES, PARTICLE_LEVELS, SPEED, TECHNIQUES } from "./config.js";
import { show, SKIN } from "./forms.js";
import { journalPage } from "./journal.js";
import { BUTTON_SIDES, getState, HUD_STYLES, infinityUpkeep, maxCe, movesOf, output, saveState, setGrade, setTechnique } from "./state.js";
import { gradeName, join, moveName, seconds, techniqueName, toast, tr, txt } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").RawMessage} RawMessage */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./state.js").MoveKey} MoveKey */
/** @typedef {import("./state.js").TechniqueKey} TechniqueKey */
/** @typedef {{ player: Player, plain: boolean }} Book */
/** @typedef {() => Promise<Page | undefined>} Page shows itself and answers with the page that comes next, or with nothing: the book closes */
/** @typedef {"tree" | "moves" | "journal" | "guide" | "settings"} Tab */
/**
 * One thing on a page: a button, or only words or a picture. An empty one keeps its place free.
 * @typedef {object} Thing
 * @property {RawMessage} [label]
 * @property {string} [icon]
 * @property {string} [flag] of FLAG: how our own look draws it
 * @property {Page} [to] where a tap leads. The plain list shows only things that lead somewhere
 * @property {RawMessage} [plain] other words for the plain list
 * @property {"look" | "list"} [only] in our own look only, or in the plain list only
 */
/**
 * @typedef {object} Sheet
 * @property {keyof typeof PAGE} kind the layout
 * @property {Tab} [tab] the tab it belongs to. Without one there are no tabs: this page wants an answer first
 * @property {RawMessage} title
 * @property {RawMessage} [body]
 * @property {RawMessage} [plainBody] other words for the plain list
 * @property {Thing[]} things
 * @property {Page} [back]
 */

// ---------------------------------------------------------------- the two ways to draw a page

/**
 * Colour codes that show as nothing. PAGE stands in the title after SKIN.book and picks the layout, FLAG stands in front of a
 * button's words and says how to draw it. make_ui.py reads them from here, so they are written down only once.
 */
export const PAGE = {
  tree: "§1§a§r", // the skill tree
  moves: "§1§b§r", // six buttons, each with a name and a note
  sections: "§1§c§r", // four, larger
  settings: "§1§7§r", // three in a column
  tools: "§1§d§r", // the same with a way back
  spirits: "§1§e§r", // a row for every grade
  people: "§1§f§r", // ten names in two columns
  guide: "§1§2§r", // twelve in three columns
  page: "§1§3§r", // one thing in full: a picture and a text
  topic: "§1§4§r", // only a text
  choice: "§1§5§r", // four cards
  born: "§1§6§r", // the same for somebody new: no tabs, and in the middle of the window
};
/** empty: nothing there. lit: open. next: one step away. wide: its name stands beside it. */
export const FLAG = { empty: "§0§e§r", lit: "§0§a§r", next: "§0§b§r", wide: "§0§d§r" };
/** Buttons on every page in our own look: five tabs, the grade, Back, then the page's own. The fullest page (the cursed spirits) needs them all. */
export const SLOTS = 37;
const TABS = 5;

/** @param {Book} book @param {(here: Page) => Sheet} write told anew every time the page is shown @returns {Page} */
export function page(book, write) {
  /** @type {Page} */
  const here = () => turn(book, here, write(here));
  return here;
}

/** @param {Book} book @param {Page} here @param {Sheet} sheet @returns {Promise<Page | undefined>} */
async function turn(book, here, { kind, tab, title, body, plainBody, things, back }) {
  const { player, plain } = book;
  const words = plain ? plainBody ?? body : body;
  const form = new ActionFormData().title(plain ? title : join(txt(SKIN.book + PAGE[kind]), title));
  if (words) form.body(words);

  const shown = things.filter(({ to, only }) => (plain ? to && only !== "look" : only !== "list"));
  const rail = tab ? tabs(book) : [];
  const goBack = back ? { label: tr("jjk.book.back"), to: back } : undefined;
  /** @type {Thing[]} */
  let places;
  if (plain) {
    places = [...shown, ...(goBack ? [goBack] : rail.filter((other) => other.tab !== tab))];
  } else {
    places = rail.map(({ label, icon, to, tab: other }) => ({ label, icon, to, flag: other === tab ? FLAG.lit : undefined }));
    while (places.length < TABS) places.push({});
    places.push(tab ? badge(book) : {}, goBack ?? {}, ...shown);
    while (places.length < SLOTS) places.push({});
    places.length = SLOTS;
  }
  for (const thing of places) form.button(plain ? thing.plain ?? thing.label ?? txt("") : marked(thing), thing.icon);

  const picked = (await show(player, form))?.selection;
  if (picked === undefined) return undefined;
  if (!plain) countTap(player);
  return places[picked]?.to ?? here;
}

/** @param {Thing} thing @returns {RawMessage} */
function marked({ label, icon, flag }) {
  if (!label && !icon) return txt(FLAG.empty);
  return flag ? join(txt(flag), label ?? txt("")) : label ?? txt("");
}

/** @param {RawMessage[]} parts @returns {RawMessage} */
export function paragraphs(parts) {
  return join(...parts.flatMap((part, i) => (i === 0 ? [part] : [txt("\n\n"), part])));
}

/** @param {RawMessage[]} parts @returns {RawMessage} */
export function lines(parts) {
  return join(...parts.flatMap((part, i) => (i === 0 ? [part] : [txt("\n"), part])));
}

/** A button with a note beside it. The plain list has both in one, unless the button brings its own words for it. @param {Thing} thing @param {RawMessage} note @returns {Thing[]} */
export function noted(thing, note) {
  return [{ plain: lines([thing.label ?? txt(""), note]), ...thing }, { label: note, only: "look" }];
}

// ---------------------------------------------------------------- pictures

const ICON = "textures/items/";
/** Every picture of ours starts with it. */
export const OURS = "jjk_";
/** The Handbook's own pictures. @param {string} name */
export const drawing = (name) => `${ICON}${OURS}ui_${name}.png`;
/** @param {MoveKey} key the item's own picture: textures/items/jjk_<item>.png */
const moveIcon = (key) => `${ICON}${MOVES[key].item.replace(":", "_")}.png`;
/** @param {number} index */
const gradePicture = (index) => `textures/ui/${OURS}grade_${GRADES[index].id}.png`;

const BEADS = 12;
/** The emblem of the tree: twelve beads that light up on the way to the next grade. @param {PlayerState} st */
function emblem(st) {
  const from = GRADES[st.gradeIndex].xp;
  const to = GRADES[st.gradeIndex + 1]?.xp;
  const lit = to === undefined ? BEADS : Math.max(0, Math.min(BEADS, Math.floor(((st.xp - from) / (to - from)) * BEADS)));
  return `textures/ui/${OURS}ring_${lit}.png`;
}

// ---------------------------------------------------------------- tabs

/** @param {Book} book @returns {(Thing & { tab: Tab })[]} */
function tabs(book) {
  const st = getState(book.player);
  return [
    { tab: "tree", label: tr("jjk.book.tree"), icon: drawing(`sign_${st.technique}`), to: treePage(book) },
    { tab: "moves", label: tr("jjk.book.moves"), icon: moveIcon(movesOf(st)[0]), to: movesPage(book) },
    { tab: "journal", label: tr("jjk.book.journal"), icon: drawing("journal"), to: journalPage(book) },
    { tab: "guide", label: tr("jjk.book.guide"), icon: drawing("guide"), to: guidePage(book) },
    { tab: "settings", label: tr("jjk.book.settings"), icon: drawing("settings"), to: settingsPage(book) },
  ];
}

/** Over the tabs on every page. @param {Book} book @returns {Thing} */
function badge(book) {
  const { gradeIndex } = getState(book.player);
  return { label: gradeName(gradeIndex), icon: gradePicture(gradeIndex), to: statsPage(book, treePage(book)) };
}

// ---------------------------------------------------------------- what a player can do

/**
 * One of the player's own moves, MAX or the domain. price: what it takes, then how long until the next one.
 * @typedef {{ name: RawMessage, icon: string, gradeIndex: number, price: RawMessage[], words: RawMessage[] }} Skill
 */

/** The domain of a technique, if it has one. @param {TechniqueKey} technique */
const domainIn = (technique) => (Object.hasOwn(DOMAINS, technique) ? DOMAINS[/** @type {keyof typeof DOMAINS} */ (technique)] : undefined);

/** What MAX makes of a move: a form of its own, or simply harder blows for a moment. @param {MoveKey} key */
const atMaximum = (key) =>
  "maximum" in MOVES[key] ? tr(`jjk.move.${key}.max`) : tr("jjk.maximum.boost", [String(MAXIMUM.damage), seconds(MAXIMUM.boostTicks)]);

/** @param {PlayerState} st @param {MoveKey} key */
function moveCost(st, key) {
  if (key === "infinity") return tr("jjk.moves.cost_per_second", [String(infinityUpkeep(st))]);
  return MOVES[key].ce > 0 ? tr("jjk.moves.cost", [String(MOVES[key].ce)]) : tr("jjk.moves.cost_free");
}

/** @param {number} ticks */
const cooldown = (ticks) => tr("jjk.moves.cooldown", [seconds(ticks)]);

/** The four moves, then MAX, then the domain if there is one. Never anything of another technique. @param {PlayerState} st @returns {Skill[]} */
function skillsOf(st) {
  /** @type {Skill[]} */
  const skills = movesOf(st).map((key) => ({
    name: moveName(key),
    icon: moveIcon(key),
    gradeIndex: MOVES[key].gradeIndex,
    price: [moveCost(st, key), cooldown(MOVES[key].cooldown)],
    words: [tr(`jjk.move.${key}.what`), tr(`jjk.move.${key}.how`), atMaximum(key)],
  }));
  skills.push({
    name: tr("jjk.maximum.name"), icon: drawing("maximum"), gradeIndex: MAXIMUM.gradeIndex, price: [tr("jjk.maximum.price")],
    words: [tr("jjk.maximum.what"), tr("jjk.maximum.how")],
  });
  const domain = domainIn(st.technique);
  if (domain) {
    const least = GRADES[domain.gradeIndex].maxCe * domain.share;
    skills.push({
      name: tr(`jjk.domain.${st.technique}.name`), icon: drawing(`domain_${st.technique}`), gradeIndex: domain.gradeIndex,
      price: [tr("jjk.moves.cost", [String(Math.round(least))]), cooldown(domain.cooldown)],
      words: [tr(`jjk.domain.${st.technique}.what`), tr(`jjk.domain.${st.technique}.how`)],
    });
  }
  return skills;
}

/** @param {PlayerState} st @param {Skill} skill */
const isOpen = (st, skill) => st.gradeIndex >= skill.gradeIndex;
/** @param {PlayerState} st @param {Skill} skill */
const status = (st, skill) => (isOpen(st, skill) ? tr("jjk.moves.ready") : tr("jjk.moves.locked", join(gradeName(skill.gradeIndex))));

/** How a button for it looks. @param {PlayerState} st @param {Skill} skill @returns {Thing} */
function skillButton(st, skill) {
  return {
    icon: isOpen(st, skill) ? skill.icon : drawing("locked"),
    flag: isOpen(st, skill) ? FLAG.lit : skill.gradeIndex === st.gradeIndex + 1 ? FLAG.next : undefined,
    plain: lines([skill.name, status(st, skill)]),
  };
}

/** One of them in full. @param {Book} book @param {number} index its place in skillsOf @param {Tab} tab @param {Page} back @returns {Page} */
const skillPage = (book, index, tab, back) =>
  page(book, () => {
    const st = getState(book.player);
    const skill = skillsOf(st)[index];
    const words = [...(isOpen(st, skill) ? [] : [status(st, skill)]), ...skill.words];
    return {
      kind: "page",
      tab,
      title: skill.name,
      body: paragraphs(words),
      plainBody: paragraphs([...words, lines(skill.price)]),
      things: [{ label: lines(skill.price), icon: skill.icon, only: "look" }],
      back,
    };
  });

// ---------------------------------------------------------------- Skill tree and Moves

/** What comes next, and what it needs. @param {PlayerState} st @returns {RawMessage} */
function comesNext(st) {
  const next = GRADES[st.gradeIndex + 1];
  if (!next) return tr("jjk.tree.done");
  const left = txt(String(Math.max(0, next.xp - st.xp)));
  const skill = skillsOf(st).find(({ gradeIndex }) => gradeIndex === st.gradeIndex + 1);
  return skill
    ? tr("jjk.tree.next", join(skill.name, gradeName(st.gradeIndex + 1), left))
    : tr("jjk.tree.next_grade", join(gradeName(st.gradeIndex + 1), left));
}

/** @param {PlayerState} st @returns {RawMessage} */
function progress(st) {
  const next = GRADES[st.gradeIndex + 1];
  return next ? tr("jjk.hud.xp", [String(st.xp), String(next.xp)]) : tr("jjk.hud.xp_max", [String(st.xp)]);
}

/** The emblem with the player's crest in it, and one branch: everything that grows out of it. @param {Book} book @returns {Page} */
const treePage = (book) =>
  page(book, (here) => {
    const st = getState(book.player);
    return {
      kind: "tree",
      tab: "tree",
      title: techniqueName(st.technique),
      body: comesNext(st),
      plainBody: lines([gradeName(st.gradeIndex), progress(st), comesNext(st)]),
      things: [
        { label: lines([gradeName(st.gradeIndex), progress(st)]), icon: emblem(st), only: "look" },
        { label: techniqueName(st.technique), icon: drawing(st.technique), to: techniquePage(book, here), plain: lines([techniqueName(st.technique), tr("jjk.technique.current")]) },
        ...skillsOf(st).map((skill, i) => ({
          ...skillButton(st, skill), label: isOpen(st, skill) ? skill.name : lines([skill.name, gradeName(skill.gradeIndex)]), to: skillPage(book, i, "tree", here),
        })),
        { label: tr("jjk.book.stats"), to: statsPage(book, here), only: "list" },
      ],
    };
  });

/** What the player's technique is like. @param {Book} book @param {Page} back @returns {Page} */
const techniquePage = (book, back) =>
  page(book, () => {
    const { technique } = getState(book.player);
    return {
      kind: "page", tab: "tree", title: tr("jjk.technique.current"), body: tr(`jjk.technique.${technique}.what`),
      things: [{ label: techniqueName(technique), icon: drawing(`sign_${technique}`), only: "look" }], back,
    };
  });

/** The same as in the tree, with their prices. @param {Book} book @returns {Page} */
const movesPage = (book) =>
  page(book, (here) => {
    const st = getState(book.player);
    return {
      kind: "moves",
      tab: "moves",
      title: tr("jjk.book.moves"),
      things: skillsOf(st).flatMap((skill, i) => {
        const price = isOpen(st, skill) ? skill.price : [status(st, skill)];
        return noted({ ...skillButton(st, skill), label: skill.name, to: skillPage(book, i, "moves", here), plain: lines([skill.name, price[0]]) }, lines(price));
      }),
    };
  });

// ---------------------------------------------------------------- Guide and stats

/** Techniques with moves that have another form while sneaking: jjk.guide.sneak.<technique> tells which. */
const SNEAKY = new Set(["limitless", "shrine", "projection", "ten_shadows"]);

/**
 * The topics of the guide. What is only true for some techniques is left out for the others.
 * @param {PlayerState} st @returns {{ key: string, name?: RawMessage, words: RawMessage[] }[]}
 */
function topicsOf({ technique }) {
  const sneaky = SNEAKY.has(technique);
  /** @param {string} key @param {string[]} [args] */
  const text = (key, args) => tr(`jjk.guide.${key}.text`, args);
  return [
    { key: "curses", words: [text("curses")] },
    { key: "tools", words: [text("tools")] },
    { key: "black_flash", words: [text("black_flash", [String(BLACK_FLASH.ce)])] },
    { key: "zone", words: [text("zone", [seconds(BLACK_FLASH.zoneTicks)])] },
    { key: "dash", words: [text("dash", [String(DASH.ce)])] },
    ...(technique === "projection" ? [{ key: "speed", words: [text("speed", [seconds(SPEED.lasts)])] }] : []),
    ...(technique === "ten_shadows" ? [{ key: "shadows", words: [text("shadows"), tr("jjk.guide.shadows.merge")] }] : []),
    ...(sneaky ? [{ key: "sneak", words: [text("sneak"), tr(`jjk.guide.sneak.${technique}`)] }] : []),
    domainIn(technique)
      ? { key: "maximum", words: [text("maximum"), tr("jjk.guide.maximum.domain")] }
      : { key: "maximum", name: tr("jjk.maximum.name"), words: [text("maximum")] },
    { key: "technique", words: [text("technique")] },
    { key: "energy", words: [text("energy", [String(Math.round(1 / CE.regenPerSecond))]), ...(technique === "limitless" ? [tr("jjk.guide.energy.limitless")] : [])] },
    { key: "buttons", words: [text("buttons"), ...(sneaky ? [tr("jjk.guide.buttons.sneak")] : []), tr("jjk.guide.buttons.settings")] },
    { key: "menus", words: [text("menus")] },
  ];
}

/** One short page per topic: on a phone a single long page means scrolling past all of it to get back. @param {Book} book @returns {Page} */
const guidePage = (book) =>
  page(book, (here) => ({
    kind: "guide",
    tab: "guide",
    title: tr("jjk.book.guide"),
    things: topicsOf(getState(book.player)).map(({ key, name = tr(`jjk.guide.${key}`), words }) => ({
      label: name, icon: drawing(`topic_${key}`), flag: FLAG.lit, to: topicPage(book, name, words, here),
    })),
  }));

/** @param {Book} book @param {RawMessage} title @param {RawMessage[]} words @param {Page} back @returns {Page} */
const topicPage = (book, title, words, back) => page(book, () => ({ kind: "topic", tab: "guide", title, body: paragraphs(words), things: [], back }));

/** @param {Book} book @param {Page} back @returns {Page} */
const statsPage = (book, back) =>
  page(book, () => {
    const st = getState(book.player);
    const next = GRADES[st.gradeIndex + 1];
    const rows = lines([
      next
        ? tr("jjk.stats.xp", join(txt(String(st.xp)), txt(String(next.xp)), gradeName(st.gradeIndex + 1)))
        : tr("jjk.stats.xp_max", [String(st.xp)]),
      tr("jjk.stats.ce", [String(Math.floor(st.ce)), String(maxCe(st))]),
      tr("jjk.stats.output", [String(output(st))]),
      tr("jjk.stats.kills", [String(st.kills)]),
      tr("jjk.stats.black_flashes", [String(st.blackFlashes)]),
      tr("jjk.stats.best_chain", [String(st.bestChain)]),
    ]);
    const who = lines([gradeName(st.gradeIndex), techniqueName(st.technique)]);
    return {
      kind: "page", tab: "tree", title: tr("jjk.book.stats"), body: rows, plainBody: paragraphs([who, rows]),
      things: [{ label: who, icon: drawing("stats"), only: "look" }], back,
    };
  });

// ---------------------------------------------------------------- Settings

/** The switches are in a form of the game, which holds no buttons. So they are one button here, and what else there is to change are the others. @param {Book} book @returns {Page} */
const settingsPage = (book) =>
  page(book, (here) => ({
    kind: "settings",
    tab: "settings",
    title: tr("jjk.book.settings"),
    things: [
      ...noted({ label: tr("jjk.settings.options"), icon: drawing("settings"), flag: FLAG.lit, to: optionsPage(book) }, tr("jjk.settings.options.note")),
      ...noted({ label: tr("jjk.settings.change"), icon: drawing("change"), flag: FLAG.lit, to: choicePage(book, here) }, tr("jjk.settings.change.note")),
      ...(book.player.getGameMode() === GameMode.Creative
        ? noted({ label: tr("jjk.book.test"), icon: drawing("test"), flag: FLAG.lit, to: testPage(book, here) }, tr("jjk.book.test.note"))
        : []),
    ],
  }));

const LEVELS = /** @type {(keyof typeof PARTICLE_LEVELS)[]} */ (Object.keys(PARTICLE_LEVELS));

/** The game's own form with switches, in the game's own look. @param {Book} book @returns {Page} */
const optionsPage = ({ player }) => async () => {
  const { settings } = getState(player);
  const form = new ModalFormData()
    .title(tr("jjk.book.settings"))
    .dropdown(tr("jjk.settings.particles"), LEVELS.map((level) => tr(`jjk.settings.particles.${level}`)), {
      defaultValueIndex: Math.max(0, LEVELS.indexOf(settings.particles)),
    })
    .dropdown(tr("jjk.settings.hud"), HUD_STYLES.map((style) => tr(`jjk.settings.hud.${style}`)), { defaultValueIndex: HUD_STYLES.indexOf(settings.hud) })
    .dropdown(tr("jjk.settings.buttons"), BUTTON_SIDES.map((side) => tr(`jjk.settings.buttons.${side}`)), { defaultValueIndex: BUTTON_SIDES.indexOf(settings.buttons) })
    .toggle(tr("jjk.settings.ambience"), { defaultValue: settings.ambience })
    .toggle(tr("jjk.settings.plain"), { defaultValue: settings.plain })
    .submitButton(tr("jjk.settings.save"));
  const values = (await show(player, form))?.formValues;
  if (!values) return undefined;
  const st = getState(player);
  st.settings = {
    ...st.settings,
    particles: LEVELS[Number(values[0])] ?? st.settings.particles,
    hud: HUD_STYLES[Number(values[1])] ?? st.settings.hud,
    buttons: BUTTON_SIDES[Number(values[2])] ?? st.settings.buttons,
    ambience: values[3] === true,
    plain: values[4] === true,
  };
  saveState(player);
  toast(player, "jjk.toast.saved", undefined, "good");
  return undefined;
};

/** Creative only: jump to any grade with its moves, full energy and no cooldowns. @param {Book} book @param {Page} back @returns {Page} */
const testPage = (book, back) =>
  page(book, () => ({
    kind: "people",
    tab: "settings",
    title: tr("jjk.book.test"),
    body: tr("jjk.test.body"),
    things: GRADES.map((_, i) => ({ label: gradeName(i), icon: gradePicture(i), flag: FLAG.lit, to: jumpTo(book.player, i) })),
    back,
  }));

/** @param {Player} player @param {number} index @returns {Page} */
const jumpTo = (player, index) => async () => {
  if (player.getGameMode() !== GameMode.Creative) return undefined;
  setGrade(player, index);
  const st = getState(player);
  st.ce = maxCe(st);
  st.cooldowns = {};
  for (const move of Object.values(MOVES)) player.startItemCooldown(move.item, 0);
  giveKit(player);
  toast(player, "jjk.toast.grade_up", [GRADES[index].id], "epic");
  return undefined;
};

// ---------------------------------------------------------------- the choice

const BORN_WITH = /** @type {TechniqueKey[]} */ (Object.keys(TECHNIQUES));

/** The one page that names every technique. Somebody new begins with it; later it is found in Settings. @param {Book} book @param {Page} [back] @returns {Page} */
const choicePage = (book, back) =>
  page(book, () => {
    const { technique } = getState(book.player);
    /** @type {Page} */
    const fate = async () => take(book, BORN_WITH[Math.floor(Math.random() * BORN_WITH.length)]);
    return {
      kind: back ? "choice" : "born",
      tab: back ? "settings" : undefined,
      title: tr("jjk.choice.title"),
      body: tr(back ? "jjk.choice.again" : "jjk.choice.first"),
      things: [
        ...BORN_WITH.flatMap((key) => {
          const own = !!back && key === technique;
          const short = tr(`jjk.technique.${key}.short`);
          return noted({
            label: techniqueName(key), icon: drawing(key), flag: own ? FLAG.lit : undefined, to: async () => take(book, key),
            plain: lines([techniqueName(key), own ? tr("jjk.technique.current") : short]),
          }, short);
        }),
        { label: tr("jjk.choice.fate"), to: fate },
      ],
      back,
    };
  });

/** Takes a technique and turns to its tree. In a fight nothing changes: the book closes, and the toast says why. @param {Book} book @param {TechniqueKey} technique */
function take(book, technique) {
  const { player } = book;
  const st = getState(player);
  if (st.technique !== technique) {
    changeTechnique(player, technique);
  } else if (!st.chosen) { // the one everybody starts with: nothing to swap, but now it is a choice
    setTechnique(player, technique);
    giveKit(player);
    toast(player, "jjk.toast.technique", [technique], "epic");
  }
  return getState(player).technique === technique ? treePage(book) : undefined;
}

// ---------------------------------------------------------------- open

/** Players with the Handbook open, so a held Use never stacks two copies. @type {Set<string>} */
const reading = new Set();
world.afterEvents.playerLeave.subscribe(({ playerId }) => void reading.delete(playerId));

/** How often the book may close without one tap ever having come from our look, before it asks whether its buttons can be seen at all. */
const SILENT_CLOSES = 2;

/** A tap has come out of our own look, so it works on this device. @param {Player} player */
function countTap(player) {
  const st = getState(player);
  if (st.bookTries === -1) return;
  st.bookTries = -1;
  saveState(player);
}

/** Asks in the game's own menu whether our look can be used. @param {Player} player @returns {Promise<boolean>} false: no answer, so no book either */
async function askAboutLook(player) {
  const form = new ActionFormData().title(tr("jjk.book.title")).body(tr("jjk.book.check")).button(tr("jjk.book.check.yes")).button(tr("jjk.book.check.no"));
  const picked = (await show(player, form))?.selection;
  if (picked === undefined) return false;
  const st = getState(player);
  st.bookTries = picked === 0 ? -1 : 0;
  if (picked === 1) st.settings = { ...st.settings, plain: true };
  saveState(player);
  return true;
}

/** The way to plain menus also stands on the item itself, where it can be read without opening anything. @param {Player} player */
function describe(player) {
  const hands = player.getComponent("minecraft:equippable");
  const item = hands?.getEquipment(EquipmentSlot.Mainhand);
  if (item?.typeId !== HANDBOOK_ITEM || item.getLore().length > 0) return;
  item.setLore([tr("jjk.book.lore")]);
  hands?.setEquipment(EquipmentSlot.Mainhand, item);
}

/** @param {Player} player */
export async function openHandbook(player) {
  const { id } = player;
  if (reading.has(id)) return;
  reading.add(id);
  try {
    describe(player);
    // Sneaking is the way out that needs no menu: whatever goes wrong with our look, the plain list still opens.
    const sneaking = player.isSneaking;
    const { settings, bookTries } = getState(player);
    if (!sneaking && !settings.plain && bookTries >= SILENT_CLOSES && !(await askAboutLook(player))) return;
    const book = { player, plain: sneaking || getState(player).settings.plain };
    /** @type {Page | undefined} */
    let next = getState(player).chosen ? treePage(book) : choicePage(book);
    while (next && player.isValid) next = await next();
    const st = getState(player);
    if (book.plain || st.bookTries === -1 || !player.isValid) return;
    st.bookTries++;
    saveState(player);
  } catch (error) {
    if (player.isValid) console.warn(`[JJK] handbook: ${error}`);
  } finally {
    reading.delete(id);
  }
}
