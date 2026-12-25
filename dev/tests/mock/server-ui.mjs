/**
 * Mock of @minecraft/server-ui 2.3.0. A test answers forms through `player.formResponder(form)`. With `after: ticks` in the answer the
 * player reads that long first (Infinity: never answers); a script that closes the form, or leaving, ends it before that.
 */
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { $, raw, chkRaw, pause, E as SE } from "@minecraft/server";
import { parseTypings, memberTable } from "./typings.mjs";
const T = parseTypings(join(dirname(fileURLToPath(import.meta.url)), "../../node_modules/@minecraft/server-ui/index.d.ts"));
export const E = { FormRejectError: class FormRejectError extends Error { constructor(r) { super(r); this.reason = r; } } };
for (const n of T.errors) E[n] ??= class extends Error {};

const typed = (cls, o) => { const t = memberTable(T.classes, cls); return new Proxy(o, { get(x, k) { if (typeof k === "string" && !t.has(k) && !["then", "constructor", "kind", "parts", "player"].includes(k)) $.unknown.add(`${cls}.${k}`); const v = Reflect.get(x, k, x); return typeof v === "function" && k !== "constructor" ? v.bind(x) : v; } }); };
const value = (v) => v && typeof v === "object" && typeof v.getData === "function" ? v.getData() : v;
const raw2 = (v) => { const x = value(v); chkRaw(x); return x; };

/** Shared show(): needs a live player, refuses in read-only mode, one form at a time, answers next tick. */
async function present(form, player) {
  if ($.mode === "restricted") throw new SE.EngineError("show() does not have required privileges");
  const p = raw(player); if (!p?.isPlayer) throw new TypeError("show(player)"); if (p.gone) throw new SE.InvalidEntityError();
  const seen = { kind: form.kind, title: form.t, parts: form.parts, tick: $.tick }; p.forms.push(seen); $.formLog.push(seen);
  if (p.formOpen || p.formBusy) return { canceled: true, cancelationReason: "UserBusy" };
  p.formOpen = true; await pause(2); const { after = 0, ...answer } = (!p.gone && p.formResponder?.(seen)) || { canceled: true, cancelationReason: "UserClosed" };
  for (let i = 0; i < after && p.formOpen && !p.gone; i++) await pause(1);
  const closed = !p.formOpen; p.formOpen = false; if (p.gone) throw new E.FormRejectError("PlayerQuit");
  return closed ? { canceled: true, cancelationReason: "UserClosed" } : answer;
}
$.formLog ??= [];
class Base {
  constructor(cls, kind) { this.kind = kind; this.parts = []; this.t = ""; this.$h = typed(cls, this); return this.$h; }
  add(type, label, x) { if (label !== undefined) chkRaw(label); this.parts.push({ type, label, ...x }); return this.$h; }
  title(t) { chkRaw(t); this.t = t; return this.$h; } body(t) { return this.add("body", t); } header(t) { return this.add("header", t); } label(t) { return this.add("label", t); } divider() { return this.add("divider"); }
}
export class ActionFormData extends Base {
  constructor() { super("ActionFormData", "action"); }
  button(t, icon) { if (icon !== undefined && typeof icon !== "string") throw new TypeError("iconPath"); return this.add("button", t, { icon }); }
  async show(p) { const r = await present(this, p); const n = this.parts.filter((x) => x.type === "button").length; if (!r.canceled && !(r.selection >= 0 && r.selection < n)) throw new Error("test chose a button that is not there"); return { canceled: false, ...r }; }
}
export class MessageFormData extends Base {
  constructor() { super("MessageFormData", "message"); } button1(t) { return this.add("button", t); } button2(t) { return this.add("button", t); }
  async show(p) { return { canceled: false, ...await present(this, p) }; }
}
export class ModalFormData extends Base {
  constructor() { super("ModalFormData", "modal"); }
  toggle(l, o) { if (o !== undefined && typeof o !== "object") throw new TypeError("toggle options must be an object since server-ui 2.0"); return this.add("toggle", l, { value: o?.defaultValue ?? false }); }
  dropdown(l, items, o) { items.forEach(chkRaw); if (o !== undefined && typeof o !== "object") throw new TypeError("dropdown options"); const i = o?.defaultValueIndex ?? 0; if (i < 0 || i >= items.length) throw new RangeError("defaultValueIndex"); return this.add("dropdown", l, { items, value: i }); }
  slider(l, min, max, o) { if (o !== undefined && typeof o !== "object") throw new TypeError("slider options"); return this.add("slider", l, { value: o?.defaultValue ?? min }); }
  textField(l, ph, o) { chkRaw(ph); return this.add("text", l, { value: o?.defaultValue ?? "" }); } submitButton(t) { chkRaw(t); return this.$h; }
  async show(p) { return { canceled: false, ...await present(this, p) }; }
}
class Obs {
  constructor(d, o) { this.d = d; this.o = o; this.s = []; } getData() { return this.d; } setData(d) { this.d = d; for (const f of [...this.s]) f(d); }
  subscribe(f) { this.s.push(f); return f; } unsubscribe(f) { const i = this.s.indexOf(f); if (i >= 0) this.s.splice(i, 1); return i >= 0; }
}
export class ObservableBoolean extends Obs {} export class ObservableNumber extends Obs {} export class ObservableString extends Obs {} export class ObservableUIRawMessage extends Obs {}
export class CustomForm extends Base {
  constructor(player, title) { super("CustomForm", "custom"); const s = this; s.player = player; s.t = raw2(title); s.open = false; }
  button(l, onClick, o) { if (typeof onClick !== "function") throw new TypeError("onClick"); return this.add("button", raw2(l), { onClick, o, live: l }); } closeButton() { return this.$h; } header(l) { return this.add("header", raw2(l), { live: l }); } label(l) { return this.add("label", raw2(l), { live: l }); }
  spacer() { return this.$h; } image(src, packId) { return this.add("image", undefined, { src: value(src), packId: value(packId) }); } toggle(l, ob) { return this.add("toggle", raw2(l), { ob }); } dropdown(l, ob, items) { return this.add("dropdown", raw2(l), { ob, items }); } slider(l, ob) { return this.add("slider", raw2(l), { ob }); } textField(l, ob) { return this.add("text", raw2(l), { ob }); }
  isShowing() { return this.open; } close() { this.open = false; }
  /** The responder may call onClick() or ob.setData() on parts itself, then the form counts as closed. */
  async show() { this.open = true; const r = await present(this, this.player); this.open = false; return r.cancelationReason === "UserBusy" ? "UserBusy" : "ClientClosed"; }
}
export class MessageBox extends Base { constructor(p, t) { super("MessageBox", "messagebox"); this.player = p; this.t = raw2(t); } button1(l) { return this.add("button", raw2(l)); } button2(l) { return this.add("button", raw2(l)); } async show() { const r = await present(this, this.player); return { closeReason: "ClientClosed", selection: r.selection }; } }
export const uiManager = { closeAllForms(p) { const r = raw(p); if (r) r.formOpen = false; } };
