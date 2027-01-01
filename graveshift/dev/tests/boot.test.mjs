import test from "node:test";
import { assert, boot, clean, solo, told } from "./helpers.mjs";

test("starts, greets, and hands out the first items once", async () => {
  const W = await boot(), p = await W.join("Ada"); await W.run(60);
  const ids = p.inv.slots.filter(Boolean).map((s) => s.typeId); assert.ok(ids.includes("gs:shift_book") && ids.includes("gs:lucky_draw") && ids.includes("gs:hex_sense"), ids.join());
  assert.ok(told(W, p, W.text.T.welcome)); clean(W);
  W.leave(p); await W.run(5); const q = await W.join("Ada"); await W.run(60);
  assert.equal(q.inv.slots.filter((s) => s?.typeId === "gs:shift_book").length, 1, "no second book"); clean(W);
});
test("nothing happens in an empty minute", async () => { const { W } = await solo(); await W.run(1200); clean(W); });
