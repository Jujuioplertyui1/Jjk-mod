/** The Shift Book: every move, the domain, the skill street and the rest of it behind buttons. */
import { system } from "@minecraft/server";
import { RANKS } from "../config.js";
import { CARDS, SHOPS, TABS } from "../data/pages.js";
import { calm, hear } from "../core/fx.js";
import { isFamily } from "../core/hurt.js";
import { report } from "../core/seq.js";
import { dist } from "../core/vec.js";
import { give, itemOf, kit } from "../items.js";
import { callOut } from "../lodger/callout.js";
import { isPerson } from "../lodger/people.js";
import { around, aura, rangeOf } from "../lodger/sense.js";
import { price, skillOf, use } from "../moves/cast.js";
import { buy, has, maxHex, obstacle, rank, refundAll, shout, state, touch, waitFor } from "../state.js";
import { BOOK, MOVES, SKILLS, T, UI } from "../text.js";
import { admin, isAdmin } from "./admin.js";
import { ask, show } from "./forms.js";

const PAGES = { moves, street, sense, haunts, settings, admin };
/** A button's `go` says what comes next: a page to turn to, false to close the book, nothing to stay. */
export async function openBook(p, page = "moves") {
  const st = state(p); if (st.book || st.locked) return;
  st.book = true; hear(p, "ui_open", { volume: .6 });
  let at = page;
  try {
    while (at && p.isValid && !st.locked) {
      const sheet = PAGES[at](p, st), here = at;
      const tabs = TABS.map((k) => (k === "admin" && !isAdmin(p) ? { text: "" } : { text: UI.tabs[k], pic: `tab_${k}_${k === here ? 1 : 0}`, go: () => k })), buttons = [...tabs, ...sheet.buttons];
      const i = await show(p, at, { title: UI.tabs[at], body: sheet.body, buttons }); if (i === undefined || !p.isValid) break;
      const next = await buttons[i].go?.(); at = next === undefined ? here : next;
    }
  } catch (e) { report("book", e); } finally { st.book = false; }
}
/** Closes the book and does it. */
const cast = (p, key) => () => { system.run(() => use(p, key)); return false; };
const seconds = (s) => (s < 1 ? s.toFixed(1) : Math.ceil(s));
/** What a page has to say once. */
function note(st, otherwise) { const n = st.note; st.note = undefined; return n ?? otherwise; }

function moves(p, st) {
  const M = UI.moves, hex = Math.floor(st.hex);
  const card = (key) => {
    const skill = skillOf(key); if (!has(st, skill)) return { text: `${MOVES[key].name}\n${M.shut}`, pic: `card_${key}_shut`, go: () => { st.pick = skill; return "street"; } };
    const left = waitFor(st, key), cost = price(st, key), can = st.hex >= cost;
    return { text: `${MOVES[key].name}\n${left ? M.wait(seconds(left)) : st.night ? M.free : can ? M.cost(cost) : M.poor(cost)}`, pic: `card_${key}_${!left && can ? "on" : "off"}`, go: cast(p, key) };
  };
  const big = () => {
    const key = "open_arcade"; if (!has(st, "open")) return { text: `§l${MOVES[key].name}§r\n${M.domainShut}`, pic: "card_domain_shut", go: () => { st.pick = "open"; return "street"; } };
    const left = waitFor(st, key), cost = price(st, key), can = st.hex >= cost;
    return { text: `§l${MOVES[key].name}§r\n${left ? M.wait(seconds(left)) : st.night ? M.free : (can ? M.domain : M.domainPoor)(cost, hex)}`, pic: `card_domain_${!left && can ? "on" : "off"}`, go: cast(p, key) };
  };
  return { body: M.body(hex, maxHex(st), st.stamps), buttons: [...CARDS.map(card), big(), { text: `${MOVES.hex_sense.name}\n${st.sense ? M.on : M.off}`, pic: `strip_${st.sense ? "live" : "on"}`, go: cast(p, "hex_sense") }] };
}

/** Stamps still missing for the next rank. */
function climb(st) { const next = RANKS.find(([n]) => Number(n) > st.earned); return UI.street.rank(rank(st), next ? Number(next[0]) - st.earned : 0, next?.[1]); }
function street(p, st) {
  const S = UI.street, k = SKILLS[st.pick] ? st.pick : "draw", s = SKILLS[k], why = obstacle(st, k);
  const shops = SHOPS.map((id) => {
    const q = SKILLS[id], look = has(st, id) ? "on" : !q.need || has(st, q.need) ? "half" : "shut";
    return { text: `${id === k ? "» " : ""}${q.name}, ${look === "on" ? S.owned : look === "half" ? S.forSale(q.cost) : S.shut}`, pic: `shop_${id}_${look}`, go: () => { st.pick = id; } };
  });
  const deal = why === "owned" ? { text: S.have, pic: "btn_done" } : why ? { text: why, pic: "btn_no", go: () => { hear(p, "ui_deny", { volume: .7 }); } } : {
    text: S.buy(s.cost), pic: "btn_go", go: () => {
      if (!buy(p, k)) { hear(p, "ui_deny", { volume: .7 }); return; }
      hear(p, "ui_buy", { volume: .9 }); hear(p, "shut_up", { volume: .6 }); const item = itemOf(k); if (item) give(p, item); shout(st, `§6${T.bought(s.name)}`, 60);
    },
  };
  return { body: `§l${s.name}§r\n\n${s.text}\n\n${has(st, k) ? S.paid : S.price(s.cost)}`, buttons: [...shops, deal, { text: S.stamps(st.stamps) }, { text: climb(st) }] };
}

function sense(p, st) {
  const S = UI.sense, seen = st.sense ? around(p, rangeOf(st)).slice(0, 6) : [];
  const rows = Array.from({ length: 6 }, (_, i) => {
    const e = seen[i]; if (!e) return { text: i ? S.empty : st.sense ? S.none : S.closed, pic: "row_none" };
    const a = aura(e), d = Math.round(dist(e.location, p.location));
    return { text: S.row(a.name, d), pic: `row_${a.colour}`, go: () => {
      if (!e.isValid) return undefined;
      if (isPerson(e)) { if (dist(e.location, p.location) > 12) { st.note = S.far(a.name); return undefined; } system.run(() => callOut(p, e)); return false; }
      if (isFamily(e, "haunt")) { st.haunt = isFamily(e, "lodger") ? "lodger" : e.typeId.slice(3); return "haunts"; }
      st.note = S.real(a.name); return undefined;
    } };
  });
  // turned on from here, it stays on this page: the list fills while you look at it
  const flip = async () => { if (st.sense) { const job = st.sense; use(p, "hex_sense"); if (st.sense === job) return false; return undefined; } if (!use(p, "hex_sense")) return false; await new Promise((done) => system.runTimeout(() => done(undefined), 12)); return undefined; };
  return { body: note(st, S.body), buttons: [...rows, { text: st.sense ? S.shut : S.open, pic: st.sense ? "btn_plain" : "btn_go", go: flip }] };
}

function haunts(p, st) {
  const H = UI.haunts, keys = Object.keys(BOOK), pick = BOOK[st.haunt] ? st.haunt : keys.find((k) => st.met[k] !== undefined) ?? keys[0];
  const cards = keys.map((k) => {
    const n = st.met[k]; if (n === undefined) return { text: `${H.unknown}\n${H.unmet}`, pic: `haunt_${k}_0`, go: () => { st.haunt = k; } };
    return { text: `${BOOK[k].name}\n§7${BOOK[k].sub}\n${typeof n === "number" && n > 0 ? H.beaten(n) : H.never}`, pic: `haunt_${k}_1`, go: () => { st.haunt = k; } };
  });
  return { body: st.met[pick] === undefined ? H.missing : `§l${BOOK[pick].name}§r\n\n${BOOK[pick].text}`, buttons: cards };
}

function settings(p, st) {
  const S = UI.settings;
  const flip = (k) => ({ text: `${S[k]}§7, ${st.set[k] ? S.on : S.off}`, pic: `switch_${st.set[k] ? 1 : 0}`, go: () => {
    st.set[k] = !st.set[k]; touch(st);
    if (k === "shake") { if (st.set.shake) calm.delete(p.id); else calm.add(p.id); }
  } });
  return { body: note(st, S.body), buttons: [...["shake", "music", "hud", "cinema"].map(flip),
    { text: S.kit, pic: "btn_wide", go: () => { st.note = kit(p) ? S.kitDone : S.kitNone; } },
    { text: S.respec, pic: "btn_wide", go: async () => {
      const n = [...st.skills].reduce((sum, k) => sum + SKILLS[k].cost, 0); if (!n) { st.note = S.respecNone; return; }
      if (await ask(p, { ...S.sure, body: S.sure.body(n) })) { refundAll(p); hear(p, "shut_slam", { volume: .6 }); st.note = S.respecDone(n); }
    } }] };
}
