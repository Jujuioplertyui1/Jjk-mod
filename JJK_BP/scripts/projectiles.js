/**
 * One listener for every projectile in the add-on. Each kind says what happens where it lands.
 * A kind that answers true was only passing by: it flies on.
 */
import { world } from "@minecraft/server";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/**
 * @typedef {object} Landing
 * @property {Entity} projectile may already be gone
 * @property {Entity | undefined} owner
 * @property {import("@minecraft/server").Dimension} dimension
 * @property {Vector3} location
 * @property {Entity | undefined} entity what it hit, when that was not a block
 * @property {import("@minecraft/server").Direction | undefined} face the side of the block it hit
 */

/** @type {Map<string, (landing: Landing) => boolean | void>} */
const landings = new Map();

/** @param {string} typeId @param {(landing: Landing) => boolean | void} action */
export function onProjectileHit(typeId, action) {
  landings.set(typeId, action);
}

/** @param {Entity} projectile @param {Omit<Landing, "projectile">} landing */
function land(projectile, landing) {
  try {
    const action = landings.get(projectile.typeId);
    const fliesOn = action?.({ projectile, ...landing });
    if (action && fliesOn !== true && projectile.isValid) projectile.remove();
  } catch (error) {
    console.warn(`[JJK] projectile: ${error}`);
  }
}

export function registerProjectiles() {
  world.afterEvents.projectileHitEntity.subscribe((event) => {
    const { projectile, source, dimension, location } = event;
    let entity;
    try {
      entity = event.getEntityHit().entity;
    } catch {
      // it died from the same hit
    }
    land(projectile, { owner: source, dimension, location, entity, face: undefined });
  });
  world.afterEvents.projectileHitBlock.subscribe((event) => {
    const { projectile, source, dimension, location } = event;
    let face;
    try {
      face = event.getBlockHit().face;
    } catch {
      // the block unloaded
    }
    land(projectile, { owner: source, dimension, location, entity: undefined, face });
  });
}
