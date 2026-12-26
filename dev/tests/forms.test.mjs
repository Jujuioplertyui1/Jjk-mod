/** forms.js: waiting for an answer, closing from the script's side, and the marks that give a form its look. */
import test from "node:test";
import { assert, clean, render, solo } from "./helpers.mjs";

test("forms: an answer after some reading, silence that a script ends, and leaving in the middle", async () => {
  const { W, p } = await solo(); const { show, closeForms } = W.forms, out = [];
  const ask = () => void show(p.$h, new W.sui.ActionFormData().title("a").body("b").button("one").button("two")).then((r) => out.push([W.tick, r?.selection]), (e) => out.push([W.tick, `threw ${e}`]));
  p.formResponder = () => ({ selection: 1, after: 30 }); const t = W.tick; ask(); await W.run(60); assert.equal(out[0][1], 1); assert.ok(out[0][0] - t >= 30 && out[0][0] - t <= 40, `after ${out[0][0] - t}`);
  p.formResponder = () => ({ selection: 1, after: Infinity }); ask(); await W.run(100); assert.equal(out.length, 1); closeForms(p.$h); await W.run(5); assert.equal(out.length, 2); assert.equal(out[1][1], undefined);
  ask(); await W.run(20); W.leave(p); await W.run(20); closeForms(p.$h); assert.deepEqual(W.$.errors, []);
});

test("forms: a second form waits while the first is open", async () => {
  const { W, p } = await solo(); const { show } = W.forms, out = []; p.formResponder = (f) => ({ selection: 0, after: f.title === "first" ? 45 : 0 });
  for (const title of ["first", "second"]) void show(p.$h, new W.sui.ActionFormData().title(title).button("ok")).then((r) => out.push([title, r?.selection]));
  await W.run(120); assert.deepEqual(out, [["first", 0], ["second", 0]]); clean(W);
});

test("forms: a skin is an invisible mark in front of the title, and plain menus have none", async () => {
  const { W, p, st } = await solo(); const { SKIN, titled } = W.forms, title = { translate: "jjk.book.settings" };
  const marks = Object.values(SKIN); assert.equal(new Set(marks).size, marks.length); for (const a of marks) { assert.match(a, /^(§[0-9])+§r$/); for (const b of marks) assert.ok(a === b || !a.includes(b), "one mark hides in another"); }
  assert.deepEqual(titled(p.$h, SKIN.talk_bare, title), title, "nobody knows yet whether our look works here"); st().bookTries = -1;
  assert.ok(render(titled(p.$h, SKIN.book, title)).startsWith(SKIN.book)); st().settings.plain = true; assert.deepEqual(titled(p.$h, SKIN.book, title), title);
});
