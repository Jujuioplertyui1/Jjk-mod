/**
 * The way of a run, worked out before the first step: along the ground, up a step, down a slope, over a gap, round a post.
 * Nothing here moves anybody.
 */
import { add, clearDistance, fitsPlayer, isBadFloor } from "./space.js";

/** @typedef {import("@minecraft/server").Dimension} Dimension */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/**
 * places: feet, half a block apart, beginning with where it starts. stopped: why it is shorter than it should be, a wall or an edge
 * @typedef {{ places: Vector3[], far: number, stopped?: "wall" | "edge" }} Course
 */

const STRIDE = 0.5; // less than the width of a body, so no pane and no door slips through between two places
/** Up and aside, the likeliest first. @type {[number, number][]} */
const WAYS = [[0, 0], [0.5, 0], [1, 0], [0, 0.5], [0, -0.5], [0, 1], [0, -1], [1, 0.5], [1, -0.5]];
const DOWN = { x: 0, y: -1, z: 0 };
const STEP = 1.55; // it follows the ground down by as much as this
const DROP = 4; // and does not end over anything deeper

/**
 * @param {Dimension} dim @param {Vector3} from feet @param {Vector3} dir length 1 @param {number} far
 * @param {boolean} ground it keeps to the ground; otherwise it is one straight leap through the air
 * @returns {Course}
 */
export function course(dim, from, dir, far, ground) {
  const side = { x: -dir.z, y: 0, z: dir.x };
  const places = [from];
  let feet = from;
  let done = 0;
  let firm = 0; // the last place with something to stand on
  /** @type {Course["stopped"]} */
  let stopped;
  while (done < far - 0.01) {
    const stride = Math.min(STRIDE, far - done);
    const ahead = add(feet, dir, stride);
    let next = (ground ? WAYS : WAYS.slice(0, 1)).map(([lift, aside]) => add({ ...ahead, y: ahead.y + lift }, side, aside)).find((spot) => fitsPlayer(dim, spot));
    if (!next) {
      stopped = "wall";
      break;
    }
    if (ground) {
      next = settle(dim, next);
      const floor = below(dim, next);
      if (floor === "bad") {
        stopped = "edge";
        break;
      }
      if (floor === "firm") firm = places.length;
    }
    places.push(next);
    feet = next;
    done += stride;
  }
  if (ground && firm < places.length - 1) {
    done -= (places.length - 1 - firm) * STRIDE;
    places.length = firm + 1;
    stopped = "edge";
  }
  return { places, far: Math.max(0, done), stopped };
}

/** Down onto the ground, if it is only a step away. @param {Dimension} dim @param {Vector3} feet */
function settle(dim, feet) {
  const drop = clearDistance(dim, { ...feet, y: feet.y + 0.05 }, DOWN, STEP + 0.05) - 0.05;
  if (drop < 0.02 || drop > STEP - 0.01) return feet;
  const lower = { ...feet, y: feet.y - drop };
  return fitsPlayer(dim, lower) ? lower : feet;
}

/** @param {Dimension} dim @param {Vector3} feet @returns {"firm" | "deep" | "bad"} */
function below(dim, feet) {
  try {
    // water carries: it is far too fast to sink in
    const hit = dim.getBlockFromRay({ ...feet, y: feet.y + 0.05 }, DOWN, { maxDistance: DROP, includePassableBlocks: false, includeLiquidBlocks: true });
    if (!hit) return "deep";
    return isBadFloor(hit.block.typeId) ? "bad" : "firm";
  } catch {
    return "deep";
  }
}
