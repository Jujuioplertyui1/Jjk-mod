/**
 * Loader hooks: `@minecraft/server` and `-ui` resolve to the mock, and a `?w=N` suffix is passed from importer to
 * imported, so each test gets its own fresh copy of the whole pack plus its own server.
 */
import { registerHooks } from "node:module";
import { readFileSync } from "node:fs";
import { parseTypings } from "./typings.mjs";
import { pathToFileURL, fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const map = { "@minecraft/server": "server.mjs", "@minecraft/server-ui": "server-ui.mjs" };
const packUrl = pathToFileURL(join(here, "../../../JJK_BP/scripts")).href;

registerHooks({
  resolve(spec, ctx, next) {
    const w = /[?&]w=(\d+)/.exec(ctx.parentURL ?? "")?.[1];
    if (map[spec]) return { url: `${pathToFileURL(join(here, map[spec])).href}?w=${w ?? 0}`, shortCircuit: true };
    const r = next(spec, ctx);
    if (w && r.url.startsWith(packUrl) && !r.url.includes("?w=")) return { ...r, url: `${r.url}?w=${w}` };
    return r;
  },
  load(url, ctx, next) {
    if (url.startsWith(packUrl)) return next(url, { ...ctx, format: "module" });
    const m = /mock\/(server|server-ui)\.mjs\?/.exec(url);
    if (m) {
      // Every enum, constant and error the typings export exists on the mock too, without listing them by hand.
      const src = readFileSync(join(here, `${m[1]}.mjs`), "utf8");
      const t = parseTypings(join(here, `../../node_modules/@minecraft/${m[1]}/index.d.ts`));
      const has = (n) => new RegExp(`export (const|class|function) ${n}\\b`).test(src) || (src.match(/^export const \{(.*)\} = E;/m)?.[1].split(",").some((x) => x.trim() === n) ?? false);
      const pick = (l) => l.filter((n) => !has(n)).join(", ");
      const extra = `\nexport const { ${pick(Object.keys(t.enums))} } = T.enums;\nexport const { ${pick(Object.keys(t.consts))} } = T.consts;\nexport const { ${pick(t.errors)} } = E;\n`;
      return { format: "module", source: src + extra, shortCircuit: true };
    }
    return next(url, ctx);
  },
});
