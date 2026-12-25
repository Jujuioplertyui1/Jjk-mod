/**
 * The Flyhead's script side. Its acid is in acid.js.
 */
import { think } from "./brain.js";

const FLYHEAD = "jjk:flyhead";

export function registerFlyhead() {
  think(FLYHEAD, {
    every: 10,
    start: () => ({}),
    step() {},
    /** A Black Flash close by: it breaks off and flees for a moment. */
    flinch({ entity }, from) {
      const x = entity.location.x - from.x;
      const z = entity.location.z - from.z;
      const away = Math.max(0.5, Math.hypot(x, z));
      entity.triggerEvent("jjk:scatter");
      entity.applyKnockback({ x: (x / away) * 0.7, z: (z / away) * 0.7 }, 0.25);
    },
  });
}
