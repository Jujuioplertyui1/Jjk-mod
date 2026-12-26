/**
 * The Handbook: a book with four tabs (Skill Tree, Moves, Journal, Guide). Every page is told once, as a list of things to show,
 * and drawn in one of two ways. In our own look (JJK_RP/ui/jjk_book.json, written by dev/tools/make_ui.py) every button has its
 * fixed place, so a page always sends SLOTS of them. The plain list is the game's own menu: what can be tapped first, the tabs last.
 * It needs nothing of ours, so it is the way out if our look ever fails: it opens with "Plain menus" on, and always while sneaking.
 * And if the book is closed again and again without one tap ever arriving, it asks in the game's own menu whether its buttons can be seen.
 */
import { EquipmentSlot, GameMode, world } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { changeTechnique, giveKit } from "./abilities.js";
import { BLACK_FLASH, DASH, GRADES, HANDBOOK_ITEM, MOVES, PARTICLE_LEVELS, TECHNIQUES } from "./config.js";
import { show, SKIN } from "./forms.js";
import { journalPage } from "./journal.js";
import { BUTTON_SIDES, getState, hasMove, HUD_STYLES, maxCe, movesOf, output, saveState, setGrade } from "./state.js";
import { gradeName, join, moveName, seconds, techniqueName, toast, tr, txt } from "./ui.js";

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").RawMessage} RawMessage */
/** @typedef {import("./state.js").PlayerState} PlayerState */
/** @typedef {import("./state.js").MoveKey} MoveKey */
/** @typedef {import("./state.js").TechniqueKey} TechniqueKey */
/** @typedef {{ player: Player, plain: boolean }} Book */
/** @typedef {() => Promise<Page | undefined>} Page shows itself and answers with the page that comes next, or with nothing: the book closes */
/** @typedef {"tree" | "moves" | "journal" | "guide"} Tab */
/**
 * One thing on a page: a button, or only words or a picture.
 * @typedef {object} Thing
 * @property {RawMessage} [label]
 * @property {string} [icon]
 * @property {string} [flag] one of FLAG: how our own look draws it
 * @property {Page} [to] where a tap leads. The plain list shows only things that lead somewhere
 * @property {RawMessage} [plain] other words for the plain list
 * @property {"look" | "list"} [only] in our own look only, or in the plain list only
 */
/**
 * @typedef {object} Sheet
 * @property {keyof typeof PAGE} kind the layout
 * @property {Tab} tab the tab it belongs to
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
export const PAGE = { tree: "§1§a§r", moves: "§1§b§r", journal: "§1§c§r", guide: "§1§d§r", page: "§1§e§r", topic: "§1§f§r" };
export const FLAG = { empty: "§0§e§r", lit: "§0§a§r", next: "§0§b§r", dim: "§0§c§r" };
/** Buttons on every page in our own look: four tabs, the grade badge, then the page's own. The fullest page (the journal) needs them all. */
export const SLOTS = 23;
/** Where `page` and `topic` have their Back button. */
const BACK = 7;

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
  const goBack = back ? [{ label: tr("jjk.book.back"), to: back }] : [];
  /** @type {Thing[]} */
  const places = plain ? [...shown, ...(back ? goBack : tabs(book).filter((other) => other.tab !== tab))] : [];
  if (!plain) {
    places.push(...tabs(book).map((one) => ({ label: one.label, to: one.to, flag: one.tab === tab ? FLAG.lit : undefined })), badge(book), ...shown);
    if (kind === "page" || kind === "topic") {
      while (places.length < BACK) places.push({});
      places.push(...goBack);
    }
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

// ---------------------------------------------------------------- pictures

const ICON = "textures/items/";
/** Every picture of ours starts with it. */
export const OURS = "jjk_";
const LOCKED = `${ICON}jjk_ui_locked.png`;
/** @param {MoveKey} key the item's own picture: textures/items/jjk_<item>.png */
const moveIcon = (key) => `${ICON}${MOVES[key].item.replace(":", "_")}.png`;
/** @type {Record<TechniqueKey, string>} */
const CREST = {
  limitless: `${ICON}jjk_ui_limitless.png`,
  shrine: `${ICON}jjk_ui_shrine.png`,
  boogie_woogie: `${ICON}jjk_ui_boogie_woogie.png`,
};
/** @param {PlayerState} st */
const gradePicture = (st) => `textures/ui/${OURS}grade_${GRADES[st.gradeIndex].id}.png`;

const BEADS = 12;
/** The emblem in the middle of the tree: twelve beads that light up on the way to the next grade. @param {PlayerState} st */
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
    { tab: "tree", label: tr("jjk.book.tree"), icon: CREST[st.technique], to: treePage(book) },
    { tab: "moves", label: tr("jjk.book.moves"), icon: moveIcon(movesOf(st)[0]), to: movesPage(book) },
    { tab: "journal", label: tr("jjk.book.journal"), icon: `${ICON}jjk_ui_journal.png`, to: journalPage(book) },
    { tab: "guide", label: tr("jjk.book.guide"), icon: `${ICON}jjk_ui_guide.png`, to: guidePage(book) },
  ];
}

/** Top left on every page. @param {Book} book @returns {Thing} */
function badge(book) {
  const st = getState(book.player);
  return { label: gradeName(st.gradeIndex), icon: gradePicture(st), to: statsPage(book, treePage(book)) };
}

// ---------------------------------------------------------------- Skill Tree

/** What comes next, and what it needs. @param {PlayerState} st @returns {RawMessage} */
function comesNext(st) {
  const next = GRADES[st.gradeIndex + 1];
  if (!next) return tr("jjk.tree.done");
  const left = txt(String(Math.max(0, next.xp - st.xp)));
  const move = movesOf(st).find((key) => MOVES[key].gradeIndex === st.gradeIndex + 1);
  return move
    ? tr("jjk.tree.next", join(moveName(move), gradeName(st.gradeIndex + 1), left))
    : tr("jjk.tree.next_grade", join(gradeName(st.gradeIndex + 1), left));
}

/** @param {PlayerState} st @returns {RawMessage} */
function progress(st) {
  const next = GRADES[st.gradeIndex + 1];
  return next ? tr("jjk.hud.xp", [String(st.xp), String(next.xp)]) : tr("jjk.hud.xp_max", [String(st.xp)]);
}

/** The emblem, then the player's own branch, then the other two: a crest and four moves each. @param {Book} book @returns {Page} */
const treePage = (book) =>
  page(book, (here) => {
    const st = getState(book.player);
    const others = /** @type {TechniqueKey[]} */ (Object.keys(TECHNIQUES)).filter((key) => key !== st.technique);
    /** @param {TechniqueKey} key @returns {Thing} */
    const crest = (key) => ({
      label: techniqueName(key),
      icon: CREST[key],
      to: techniquePage(book, key),
      plain: lines([techniqueName(key), tr(key === st.technique ? "jjk.technique.current" : `jjk.technique.${key}.short`)]),
    });
    return {
      kind: "tree",
      tab: "tree",
      title: tr("jjk.book.title"),
      body: comesNext(st),
      plainBody: lines([gradeName(st.gradeIndex), progress(st), comesNext(st)]),
      things: [
        { label: lines([gradeName(st.gradeIndex), progress(st)]), icon: emblem(st), to: statsPage(book, here), plain: tr("jjk.book.stats") },
        crest(st.technique),
        ...movesOf(st).map((key) => ({
          label: hasMove(st, key) ? moveName(key) : lines([moveName(key), gradeName(MOVES[key].gradeIndex)]),
          icon: hasMove(st, key) ? moveIcon(key) : LOCKED,
          flag: hasMove(st, key) ? FLAG.lit : MOVES[key].gradeIndex === st.gradeIndex + 1 ? FLAG.next : FLAG.dim,
          to: movePage(book, key, "tree", here),
          plain: lines([moveName(key), moveStatus(st, key)]),
        })),
        ...others.flatMap((technique) => [
          crest(technique),
          ...movesIn(technique).map((key) => /** @type {Thing} */ ({ label: moveName(key), icon: moveIcon(key), to: movePage(book, key, "tree", here), only: "look" })),
        ]),
      ],
    };
  });

/** @param {TechniqueKey} technique */
const movesIn = (technique) => /** @type {MoveKey[]} */ (TECHNIQUES[technique]);

/** What a technique is like, its four moves, and the button to take it. @param {Book} book @param {TechniqueKey} technique @returns {Page} */
const techniquePage = (book, technique) =>
  page(book, (here) => {
    const mine = technique === getState(book.player).technique;
    /** @type {Page} */
    const take = async () => {
      changeTechnique(book.player, technique);
      return undefined;
    };
    const what = tr(`jjk.technique.${technique}.what`);
    return {
      kind: "page",
      tab: "tree",
      title: techniqueName(technique),
      body: mine ? what : paragraphs([what, tr("jjk.technique.body")]),
      things: [
        { label: tr(mine ? "jjk.technique.current" : `jjk.technique.${technique}.short`), icon: CREST[technique], only: "look" },
        ...(mine ? [] : [{ label: tr("jjk.technique.use"), to: take }]),
        ...movesIn(technique).map((key) => /** @type {Thing} */ ({
          label: lines([moveName(key), gradeName(MOVES[key].gradeIndex)]), icon: moveIcon(key), to: movePage(book, key, "tree", here), only: "list",
        })),
      ],
      back: treePage(book),
    };
  });

// ---------------------------------------------------------------- Moves

/** @param {PlayerState} st @param {MoveKey} key */
const moveStatus = (st, key) =>
  hasMove(st, key) ? tr("jjk.moves.ready") : tr("jjk.moves.locked", join(gradeName(MOVES[key].gradeIndex)));

/** @param {MoveKey} key */
function moveCost(key) {
  if (key === "infinity") return tr("jjk.moves.cost_per_second", [String(MOVES.infinity.cePerSecond)]);
  return MOVES[key].ce > 0 ? tr("jjk.moves.cost", [String(MOVES[key].ce)]) : tr("jjk.moves.cost_free");
}

/** Cost and cooldown in as few words as a card has room for. @param {MoveKey} key */
const price = (key) => lines([moveCost(key), tr("jjk.moves.cooldown", [seconds(MOVES[key].cooldown)])]);

/** The player's own four as cards: name and picture, price, what it does, how to use it. @param {Book} book @returns {Page} */
const movesPage = (book) =>
  page(book, (here) => {
    const st = getState(book.player);
    return {
      kind: "moves",
      tab: "moves",
      title: techniqueName(st.technique),
      things: movesOf(st).flatMap((key) => {
        const has = hasMove(st, key);
        return /** @type {Thing[]} */ ([
          {
            label: moveName(key), icon: has ? moveIcon(key) : LOCKED, flag: has ? FLAG.lit : FLAG.dim,
            to: movePage(book, key, "moves", here), plain: lines([moveName(key), moveStatus(st, key)]),
          },
          { label: has ? price(key) : moveStatus(st, key), only: "look" },
          { label: tr(`jjk.move.${key}.short`), only: "look" },
          { label: tr(`jjk.move.${key}.use`), only: "look" },
        ]);
      }),
    };
  });

/** @param {Book} book @param {MoveKey} key @param {Tab} tab @param {Page} back @returns {Page} */
const movePage = (book, key, tab, back) =>
  page(book, () => {
    const st = getState(book.player);
    const locked = movesOf(st).includes(key) && !hasMove(st, key) ? [moveStatus(st, key)] : [];
    const words = [...locked, tr(`jjk.move.${key}.what`), tr(`jjk.move.${key}.how`)];
    return {
      kind: "page",
      tab,
      title: moveName(key),
      body: paragraphs(words),
      plainBody: paragraphs([...words, price(key)]),
      things: [{ label: price(key), icon: moveIcon(key), only: "look" }],
      back,
    };
  });

// ---------------------------------------------------------------- Guide, stats, settings

/** The topics of the guide, and the numbers their texts mention. @type {[string, string[]?][]} */
const GUIDE = [
  ["curses"],
  ["tools"],
  ["black_flash", [String(BLACK_FLASH.ce)]],
  ["zone", [seconds(BLACK_FLASH.zoneTicks)]],
  ["dash", [String(DASH.ce)]],
  ["sneak"],
  ["technique"],
  ["energy"],
  ["menus"],
];

/** One short page per topic: on a phone a single long page means scrolling past all of it to get back. @param {Book} book @returns {Page} */
const guidePage = (book) =>
  page(book, (here) => ({
    kind: "guide",
    tab: "guide",
    title: tr("jjk.book.guide"),
    things: [
      ...GUIDE.map(([topic, args]) => ({ label: tr(`jjk.guide.${topic}`), icon: `textures/items/${OURS}ui_topic_${topic}.png`, to: topicPage(book, topic, args) })),
      { label: tr("jjk.book.stats"), icon: `${ICON}jjk_ui_stats.png`, to: statsPage(book, here) },
      { label: tr("jjk.book.settings"), icon: `${ICON}jjk_ui_settings.png`, to: settingsPage(book) },
      ...(book.player.getGameMode() === GameMode.Creative ? [{ label: tr("jjk.book.test"), icon: `${ICON}jjk_ui_test.png`, to: testPage(book) }] : []),
    ],
  }));

/** @param {Book} book @param {string} topic @param {string[]} [args] @returns {Page} */
const topicPage = (book, topic, args) =>
  page(book, () => ({
    kind: "topic", tab: "guide", title: tr(`jjk.guide.${topic}`), body: tr(`jjk.guide.${topic}.text`, args), things: [], back: guidePage(book),
  }));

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
      things: [{ label: who, icon: gradePicture(st), only: "look" }], back,
    };
  });

const LEVELS = /** @type {(keyof typeof PARTICLE_LEVELS)[]} */ (Object.keys(PARTICLE_LEVELS));

/** The game's own form with switches, in the game's own look. @param {Book} book @returns {Page} */
const settingsPage = ({ player }) => async () => {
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

/** Creative only: jump to any grade with its moves, full energy and no cooldowns. @param {Book} book @returns {Page} */
const testPage = (book) =>
  page(book, () => ({
    kind: "guide",
    tab: "guide",
    title: tr("jjk.book.test"),
    body: tr("jjk.test.body"),
    things: GRADES.map((_, i) => ({ label: gradeName(i), to: jumpTo(book.player, i) })),
    back: guidePage(book),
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
    let next = treePage(book);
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
