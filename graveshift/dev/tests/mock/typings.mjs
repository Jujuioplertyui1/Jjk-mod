/**
 * Reads the real typings and turns them into a table the mock enforces, so the mock cannot be more
 * permissive than the API: unknown members, restricted-execution, early-execution, readonly, invalid entities.
 */
import { readFileSync } from "node:fs";

/** @returns {{classes:Map<string,{base?:string,members:Map<string,Member>}>, enums:Record<string,Record<string,any>>, errors:string[], consts:Record<string,number>}} */
export function parseTypings(file) {
  const lines = readFileSync(file, "utf8").split("\n");
  const classes = new Map(), enums = {}, errors = [], consts = {};
  let cur = null, en = null, doc = "", inDoc = false, depth = 0, pending = "";
  for (const line of lines) {
    if (/^\s*\/\*\*/.test(line)) { inDoc = !line.includes("*/"); doc = line; continue; }
    if (inDoc) { doc += "\n" + line; if (line.includes("*/")) inDoc = false; continue; }
    let m;
    if ((m = /^export class (\w+)(?:<.*?>)?(?: extends (\w+))?.*\{/.exec(line))) {
      cur = { base: m[2], members: new Map() }; classes.set(m[1], cur); depth = 0;
      if (m[2] === "Error") errors.push(m[1]);
      doc = ""; continue;
    }
    if ((m = /^export enum (\w+)/.exec(line))) { en = enums[m[1]] = {}; continue; }
    if ((m = /^export const (\w+) = (\d+);/.exec(line))) { consts[m[1]] = Number(m[2]); continue; }
    if (/^\}/.test(line)) { cur = en = null; continue; }
    if (en) {
      if ((m = /^\s+'?([\w:]+)'? = (.+),/.exec(line))) en[m[1]] = m[2].startsWith("'") ? m[2].slice(1, -1) : Number(m[2]);
      continue;
    }
    if (!cur) continue;
    // Members sit at exactly four spaces of indentation; deeper lines continue a signature.
    if ((m = /^    (static )?(readonly )?'?(\w+)'?(\?)?(<[^(]*>)?\s*([(:])/.exec(line)) && m[3] !== "private") {
      if (m[3] !== "constructor") {
        cur.members.set(m[3], {
          method: m[6] === "(", readonly: !!m[2], isStatic: !!m[1], optional: !!m[4],
          restricted: doc.includes("can't be called in restricted-execution") || doc.includes("can't be edited in restricted-execution"),
          early: doc.includes("early-execution mode"),
          needsValid: doc.includes("InvalidEntityError"),
        });
      } else cur.ctorEarly = doc.includes("early-execution mode");
      doc = "";
    }
  }
  return { classes, enums, errors, consts };
}

/** Flattened member lookup including base classes. */
export function memberTable(classes, name) {
  const out = new Map();
  for (let c = name; c; c = classes.get(c)?.base) {
    for (const [k, v] of classes.get(c)?.members ?? []) if (!out.has(k)) out.set(k, v);
  }
  return out;
}
