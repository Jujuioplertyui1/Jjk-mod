/** The Handbook: every page at every grade, in our own look and as the game's plain list, and what each tap leads to. */
import test from "node:test";
import { assert, clean, countItem, dummy, lang, render, solo, strip, TECHNIQUE_OF, toastSeen } from "./helpers.mjs";
import { everyPage, find, follow, plainly, received } from "../tools/preview_ui.mjs";

const TABS = ["Skill tree", "Moves", "Journal", "Guide", "Settings"], BADGE = 5, BACK = 6, OWN = 7;
const TECHNIQUES = ["limitless", "shrine", "boogie_woogie", "projection"], DOMAINS = ["limitless", "projection"], CHOICE = "What were you born with?";
const text = (b) => strip(b.text).trim(), first = (b) => text(b).split("\n")[0];
/** The page at the end of a way through the book, as the menu gets it: { title, body, buttons }. */
const open = async (who, path = [], sneak = false) => { const form = await follow(who, path, sneak); return form && received(form, render); };
/** A player who has made the choice, at a grade, with some of the journal filled. */
async function reader(technique, grade, journal = {}) {
  const who = await solo({ grade }); who.W.state.setTechnique(who.p.$h, technique); who.st().journal = { ...journal }; return who;
}
const EVERYTHING = Object.fromEntries(["flyhead", "lurker", "mimic", "slit_woman", "latchkey", "ganesha"].map((k) => [`jjk:${k}`, 3]));

test("handbook: every page at every grade, in our look and plain: the same pages, whole texts, the right number of buttons", async () => {
  for (const technique of TECHNIQUES) for (const grade of technique === "shrine" ? [0, 1, 2, 3, 4] : [0, 4]) {
    const who = await reader(technique, grade, { "jjk:flyhead": 12, "jjk:lurker": 0 }), { W } = who, look = await everyPage(who), plain = await everyPage(who, true), at = `${technique} ${grade}`;
    const { SLOTS, FLAG } = W.handbook, empty = (b) => b.text === FLAG.empty && !b.icon;
    for (const { form, page, title, kind } of look) {
      if (form.kind !== "action") continue; assert.ok(kind, `${at}: ${JSON.stringify(page.title)} has no layout`); assert.equal(page.buttons.length, SLOTS, `${at}: ${title}`);
      assert.deepEqual(page.buttons.slice(0, 5).map(first), TABS); assert.ok(page.buttons.slice(0, BADGE + 1).every((b) => b.icon), title); assert.equal(empty(page.buttons[BACK]), ["tree", "moves", "sections", "settings", "guide"].includes(kind), `${title}: a way back`);
    }
    for (const { form, page, title } of plain) { if (form.kind !== "action") continue; for (const b of page.buttons) { assert.ok(first(b), `${at}: an empty button in the plain list of ${title}`); assert.ok(b.text.split("\n").length < 3, `${at}: ${title}: ${b.text} is too much for one of the game's buttons`); } assert.doesNotMatch(page.title + page.buttons.map((b) => b.text).join(""), /§[01]/); }
    for (const { form, title } of [...look, ...plain]) for (const part of [form.title, ...form.parts.map((x) => x.label)]) assert.doesNotMatch(strip(render(part ?? "")), /jjk\.|%\d|%s|undefined|NaN|\{|\}/, `${at}: ${title}`);
    const names = (pages) => [...new Set(pages.map(({ title }) => title))].sort(), skills = technique === "limitless" ? 6 : 5;
    assert.deepEqual(names(plain), names(look), at); const lists = ["Cursed spirits", "Cursed tools", "Curse users", "Sorcerers", CHOICE]; for (const name of [lang[`jjk.technique.${technique}`], "Your technique", ...TABS.slice(1), "Stats", ...lists]) assert.ok(names(look).includes(name), `${at}: no page ${name}`);
    assert.ok(look.length >= 7 + lists.length + skills + 6 + 3 + 10, `${at}: only ${look.length} pages`); clean(W);
  }
});

test("handbook: every tap leads where it says", async () => {
  const who = await reader("limitless", 2, { "jjk:flyhead": 1, "jjk:lurker": 0 }), { W } = who, top = { "Skill tree": "Limitless" };
  for (const sneak of [false, true]) for (const { path, form, page, title, kind } of await everyPage(who, sneak)) {
    if (form.kind !== "action" || title === CHOICE) continue;
    for (const [i, b] of page.buttons.entries()) {
      if (path.length > 1 && !sneak && i < 5) continue; // the tabs are the same everywhere
      const name = first(b), next = await open(who, [...path, i], sneak), to = next && plainly(next.title); assert.ok(next, `${title} > ${name} closed the book`);
      const words = !sneak && (!name || i >= OWN && ((["moves", "sections", "settings", "tools"].includes(kind) && (i - OWN) % 2) || kind === "page" || kind === "topic" || kind === "spirits" && (i < OWN + 5 || !name) || kind === "tree" && i === OWN));
      if (words) { assert.equal(to, title, `${title}, place ${i}: no button, and it turns the page`); continue; }
      if (name === "Back") { assert.notEqual(to, title); continue; }
      const want = !sneak && i === BADGE ? "Stats" : title === "Limitless" && name === "Limitless" ? "Your technique" : name === "Options" ? "Settings" : name === "Change technique" ? CHOICE : name === "Not found yet" || /^You will hear/.test(name) ? undefined : name.replace(/^.* (Not met yet)$/, "$1");
      if (want) assert.equal(to, top[want] ?? want, `${title} > ${name}`); else assert.notEqual(to, title);
    }
  }
  clean(W);
});

test("handbook: plain lists put what can be tapped first and the tabs last; Back stands at the end", async () => {
  const who = await reader("limitless", 1);
  for (const { form, page, title } of await everyPage(who, true)) {
    if (form.kind !== "action") continue; const names = page.buttons.map(first), way = (n) => n === "Back" || TABS.includes(n), at = names.findIndex(way); assert.ok(at >= 0, title); assert.ok(names.slice(at).every(way), `${title}: ${names}`);
    assert.equal(names.length - at, names.at(-1) === "Back" ? 1 : 4, `${title}: ${names}`);
  }
});

test("handbook: no page, no picture and no list names another technique, its moves or who has it", async () => {
  const wields = { limitless: ["Satoru Gojo"], shrine: ["Ryomen Sukuna"], boogie_woogie: ["Aoi Todo"], projection: ["Naoya Zen'in"] }, { W: any } = await solo(), { MOVES, DOMAINS } = any.config;
  /** Every name and picture that belongs to one technique alone. */
  const of = (technique) => ({
    names: [lang[`jjk.technique.${technique}`], ...Object.keys(MOVES).filter((k) => TECHNIQUE_OF[k] === technique).map((k) => lang[`jjk.move.${k}.name`]), ...(DOMAINS[technique] ? [lang[`jjk.domain.${technique}.name`]] : []), ...wields[technique]],
    icons: [`ui_${technique}`, `ui_sign_${technique}`, `ui_domain_${technique}`, ...Object.keys(MOVES).filter((k) => TECHNIQUE_OF[k] === technique).map((k) => MOVES[k].item.replace(":", "_"))],
  });
  const found = [];
  for (const technique of TECHNIQUES) for (const grade of [0, 4]) {
    const who = await reader(technique, grade, grade ? EVERYTHING : {}); if (grade) who.p.gameMode = "Creative"; const others = TECHNIQUES.filter((t) => t !== technique).map(of);
    for (const sneak of [false, true]) {
      const pages = await everyPage(who, sneak); assert.ok(pages.length > 30, `only ${pages.length} pages`);
      for (const { form, page, title } of pages) {
        if (title === CHOICE) continue; const all = strip(render(form.title) + "\n" + form.parts.map((x) => render(x.label ?? "")).join("\n"));
        for (const { names, icons } of others) { for (const name of names) if (new RegExp(`(?<![\\w-])${name}(?![\\w-])`).test(all)) found.push(`${technique}, ${title}: ${name}`); for (const icon of icons) for (const b of page.buttons) if (b.icon?.endsWith(`/${icon}.png`) || b.icon?.endsWith(`/jjk_${icon}.png`)) found.push(`${technique}, ${title}: ${b.icon}`); }
      }
      assert.ok(pages.some(({ form }) => strip(render(form.title)).includes(wields[technique][0])), `${technique}: ${wields[technique][0]} is known from the start`);
    }
    clean(who.W);
  }
  assert.deepEqual([...new Set(found)], []);
});

test("handbook: somebody new begins with the choice, and it holds", async () => {
  const picks = [["Limitless", "limitless"], ["Shrine", "shrine"], ["Boogie Woogie", "boogie_woogie"], ["Projection Sorcery", "projection"], ["Ten Shadows", "ten_shadows"], ["Let fate decide", "limitless", 0], ["Let fate decide", "shrine", 0.3], ["Let fate decide", "boogie_woogie", 0.5], ["Let fate decide", "projection", 0.7], ["Let fate decide", "ten_shadows", 0.999]];
  for (const sneak of [false, true]) for (const [button, technique, luck] of picks) {
    const who = await solo(), { W, p, st } = who; assert.equal(st().chosen, false); st().bookTries = -1; let page = await open(who, [], sneak); assert.equal(plainly(page.title), CHOICE);
    const shown = page.buttons.filter((b) => text(b)).map(first).filter((n) => !["Pull, push and stop", "Cut and burn", "Clap to trade places", "Run, freeze and break", "Tame, call and merge beasts"].includes(n)); assert.deepEqual(shown, ["Limitless", "Shrine", "Boogie Woogie", "Projection Sorcery", "Ten Shadows", "Let fate decide"]);
    if (!sneak) { assert.ok(page.title.includes(W.handbook.PAGE.born)); assert.ok(page.buttons.slice(0, OWN).every((b) => b.text === W.handbook.FLAG.empty), "no tabs and no way back before the answer"); }
    assert.equal(plainly((await open(who, [], sneak)).title), CHOICE, "closing it is no answer"); assert.equal(st().chosen, false);
    const { random } = Math; if (luck !== undefined) Math.random = () => luck; try { page = await open(who, [button], sneak); } finally { Math.random = random; }
    assert.equal(plainly(page.title), lang[`jjk.technique.${technique}`], "it goes on with the tree"); assert.equal(st().technique, technique); assert.equal(st().chosen, true); assert.ok(toastSeen(W, p, "technique"));
    const own = W.state.movesOf(st())[0]; assert.equal(countItem(p, W.config.MOVES[own].item), 1, "its first move is there"); for (const [key, { item }] of Object.entries(W.config.MOVES)) if (TECHNIQUE_OF[key] !== technique) assert.equal(countItem(p, item), 0, `${item} is left over`);
    assert.equal(plainly((await open(who, [], sneak)).title), lang[`jjk.technique.${technique}`], "and is not asked again"); clean(W);
  }
});

test("handbook: Settings lead back to the choice, which keeps the grade and says no in a fight", async () => {
  for (const sneak of [false, true]) {
    const who = await reader("limitless", 2), { W, p, st } = who, path = ["Settings", "Change technique"]; st().xp = 640; let page = await open(who, path, sneak); assert.equal(plainly(page.title), CHOICE); assert.match(page.body, /You keep your grade/);
    if (!sneak) { assert.ok(page.title.includes(W.handbook.PAGE.choice)); const lit = page.buttons.filter((b, i) => i >= OWN && b.text.startsWith(W.handbook.FLAG.lit)).map(first); assert.deepEqual(lit, ["Limitless"], "the own one is marked"); }
    assert.equal(plainly((await open(who, [...path, "Back"], sneak)).title), "Settings"); assert.equal(plainly((await open(who, [...path, "Limitless"], sneak)).title), "Limitless", "the same one again is no change");
    W.attack(p, dummy(W), 1); await W.run(2); const t = W.tick; assert.equal(await open(who, [...path, "Shrine"], sneak), undefined, "refused: the book closes, so that the words can be seen"); assert.ok(toastSeen(W, p, "technique_busy", t)); assert.equal(st().technique, "limitless");
    await W.run(160); page = await open(who, [...path, "Shrine"], sneak); assert.equal(plainly(page.title), "Shrine"); assert.deepEqual([st().technique, st().gradeIndex, st().xp], ["shrine", 2, 640]); clean(W);
  }
});

test("handbook: moves, MAX and the domain: locked until their grade, with a price, and what MAX makes of a move", async () => {
  for (const technique of TECHNIQUES) for (let grade = 0; grade < 5; grade++) {
    const who = await reader(technique, grade), { W, st } = who, { MOVES, MAXIMUM, DOMAINS, GRADES } = W.config, page = await open(who, ["Moves"]), tree = await open(who, []), moves = W.state.movesOf(st());
    const skills = [...moves.map((k) => [lang[`jjk.move.${k}.name`], MOVES[k].gradeIndex]), ["MAX", MAXIMUM.gradeIndex], ...(DOMAINS[technique] ? [[lang[`jjk.domain.${technique}.name`], DOMAINS[technique].gradeIndex]] : [])];
    const { lit, next } = W.handbook.FLAG, how = (b) => (b.text.startsWith(lit) ? "open" : b.text.startsWith(next) ? "next" : "far");
    skills.forEach(([name, at], i) => {
      const button = page.buttons[OWN + 2 * i], note = text(page.buttons[OWN + 2 * i + 1]), node = tree.buttons[OWN + 2 + i], want = at <= grade ? "open" : at === grade + 1 ? "next" : "far"; assert.equal(first(button), name); assert.equal(how(button), want, `${name} at ${grade}`); assert.equal(how(node), want); assert.equal(first(node), name);
      if (at > grade) { assert.equal(note, `Unlocks at ${lang[`jjk.grade.${GRADES[at].id}`]}`); assert.match(button.icon, /locked/); assert.match(text(node), new RegExp(lang[`jjk.grade.${GRADES[at].id}`])); } else assert.doesNotMatch(button.icon, /locked/);
    });
    assert.ok(page.buttons.slice(OWN + 2 * skills.length).every((b) => b.text === W.handbook.FLAG.empty)); assert.ok(tree.buttons.slice(OWN + 2 + skills.length).every((b) => b.text === W.handbook.FLAG.empty));
    if (grade !== 2) continue;
    for (const [i, key] of moves.entries()) { const { body } = await open(who, ["Moves", OWN + 2 * i]), max = "maximum" in MOVES[key] ? lang[`jjk.move.${key}.max`] : `for ${MAXIMUM.boostTicks / 20} seconds everything you hit takes ${MAXIMUM.damage} times the damage`; for (const part of [lang[`jjk.move.${key}.what`], max]) assert.ok(strip(body).includes(strip(part)), `${key}: ${body}`); assert.equal(strip(body).startsWith("Unlocks at"), MOVES[key].gradeIndex > grade); }
  }
  const { W, p, st } = await reader("limitless", 2); for (const grade of [2, 3, 4]) { W.grade(p, grade); await W.run(100); const { buttons } = await open({ W, p }, ["Moves"]), at = find({ title: "", buttons }, "Infinity"); assert.equal(text(buttons[at + 1]).split("\n")[0], `Cost: ${W.state.infinityUpkeep(st())} energy a second`); }
  clean(W);
});

test("handbook: the guide speaks of what the player's own technique can do", async () => {
  for (const technique of TECHNIQUES) {
    const who = await reader(technique, 0), page = await open(who, ["Guide"]), topics = page.buttons.slice(OWN).map(first).filter(Boolean), sneaks = technique !== "boogie_woogie", domain = DOMAINS.includes(technique);
    assert.equal(topics.includes("Sneak and cast"), sneaks); assert.equal(topics.includes("Speed"), technique === "projection"); assert.ok(topics.includes(domain ? "MAX and domains" : "MAX")); assert.ok(topics.includes("Screen buttons")); assert.ok(topics.length >= 10 && topics.length <= 12);
    const max = await open(who, ["Guide", domain ? "MAX and domains" : "MAX"]); assert.match(max.body, /tap MAX, then use a move/); assert.equal(/open your domain/.test(max.body), domain); const tap = await open(who, ["Guide", "Screen buttons"]); assert.match(tap.body, /cast at once/); assert.match(tap.body, /In Settings you choose their side/); assert.equal(/second form/.test(tap.body), sneaks); clean(who.W);
  }
});

test("handbook: sneaking and the setting both open plain menus, and the setting can be switched back there", async () => {
  const who = await reader("limitless", 0), { W, p, st } = who, mark = async (sneak) => (await open(who, [], sneak)).title.includes(W.forms.SKIN.book);
  assert.ok(await mark()); assert.ok(!(await mark(true))); assert.ok(p.inv.slots.some((s) => s?.typeId === "jjk:handbook"));
  const settings = async (sneak, plain) => { const path = ["Settings", "Options"]; let step = 0; p.formResponder = (form) => (form.kind === "modal" ? { formValues: [1, 2, 1, true, plain] } : { selection: find(received(form, render), path[step++]) }); W.use(p, "jjk:handbook", { sneak }); await W.run(40); p.isSneaking = false; assert.equal(step, 2); };
  await settings(false, true); assert.deepEqual(st().settings, { particles: "medium", hud: "off", buttons: "left", ambience: true, plain: true }); assert.ok(!(await mark())); assert.ok(toastSeen(W, p, "saved"));
  await settings(false, false); assert.equal(st().settings.plain, false); assert.ok(await mark()); clean(W);
});

test("handbook: the item says how to get plain menus, and is still the only one", async () => {
  const who = await solo(); await follow(who, []); await follow(who, []); assert.equal(who.p.inv.slots.filter((s) => s?.typeId === "jjk:handbook").length, 1); clean(who.W);
});

test("handbook: jumping to a grade is there in creative only", async () => {
  const who = await reader("shrine", 0), { W, p, st } = who, has = async () => (await open(who, ["Settings"])).buttons.some((b) => first(b) === "Test grade"); assert.ok(!(await has())); p.gameMode = "Creative"; assert.ok(await has());
  assert.equal(await open(who, ["Settings", "Test grade", "Grade 1"]), undefined, "the book closes for the news"); assert.equal(st().gradeIndex, 3); assert.equal(st().ce, W.state.maxCe(st())); clean(W);
});

test("handbook: the tree says what comes next and the beads count the way there", async () => {
  const who = await reader("limitless", 0), { W, p, st } = who; st().bookTries = -1; const beads = (f) => Number(/ring_(\d+)/.exec(f.buttons[OWN].icon)[1]);
  let page = await open(who); assert.equal(strip(page.body), "Next: Red at Grade 3, 100 XP to go"); assert.equal(beads(page), 0); assert.match(text(page.buttons[OWN]), /^Grade 4\n0 \/ 100 XP$/);
  st().xp = 99; page = await open(who); assert.equal(beads(page), 11); assert.equal(strip(page.body), "Next: Red at Grade 3, 1 XP to go"); W.grade(p, 3); page = await open(who); assert.equal(strip(page.body), "Next: Unlimited Void at Special grade, 1100 XP to go"); W.grade(p, 4); page = await open(who); assert.equal(page.body, lang["jjk.tree.done"]); assert.equal(beads(page), 12);
  const other = await reader("shrine", 3); other.st().xp = W.config.GRADES[3].xp; assert.equal(strip((await open(other)).body), "Next: Special grade, 1100 XP to go", "no domain, no promise"); clean(W);
});

test("handbook: where our look never answers, it asks once in the game's own menu, and both answers hold", async () => {
  const tapping = async (W, p, tap) => { const seen = []; p.formResponder = (form) => { seen.push(received(form, render)); const at = seen.length === 1 ? tap : undefined; return at === undefined ? { canceled: true, cancelationReason: "UserClosed" } : { selection: at }; }; W.use(p, "jjk:handbook"); await W.run(20); return seen; };
  const ours = (W, page) => page.title.startsWith(W.forms.SKIN.book), asks = (page) => page.buttons.length === 2 && /can you see/.test(page.body);
  for (const answer of [0, 1]) {
    const { W, p, st } = await solo({ grade: 1 }); for (let i = 0; i < 2; i++) { const [page] = await tapping(W, p); assert.ok(ours(W, page)); }
    let seen = await tapping(W, p); assert.equal(seen.length, 1, "closing the question opens nothing"); assert.ok(!ours(W, seen[0]) && asks(seen[0]), "no question"); seen = await tapping(W, p, answer); assert.ok(asks(seen[0])); assert.equal(ours(W, seen[1]), answer === 0); assert.equal(st().settings.plain, answer === 1);
    for (let i = 0; i < 4; i++) { seen = await tapping(W, p); assert.ok(seen.length === 1 && !asks(seen[0]) && ours(W, seen[0]) === (answer === 0), "asked again"); } clean(W);
  }
  const { W, p, st } = await reader("limitless", 1); await tapping(W, p); await tapping(W, p, 1); assert.equal(st().bookTries, -1, "a tap proves it"); for (let i = 0; i < 4; i++) assert.ok(ours(W, (await tapping(W, p))[0])); clean(W);
});
