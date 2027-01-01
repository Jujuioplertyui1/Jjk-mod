# Script API: what bites

`@minecraft/server` 2.11.0, `@minecraft/server-ui` 2.3.0, game 26.60. **M** = measured on a real server here.

## Time and events
- Nothing in the world may be changed inside a `beforeEvents` handler. Use `system.run`. Allowed there: `ev.cancel`, and `ev.damage` in `entityHurt`.
- Write choreography as generators and run all of them from one `system.runInterval(…, 1)`: `yield 5` is five ticks. Stopping one calls
  `it.return()`, so its `finally` puts everything back.
- A creature can be gone after every `yield`. Check `isValid`, and treat "invalid entity" and "unloaded chunk" as normal, not as faults.

## Damage
- **M** After a hit, 10 ticks without damage. Several hits in one blow need their own rule.
- Mark blows you deal yourself, or your own `entityHurt` handler counts them as sword hits.
- Mobs with own attacks still bite the vanilla way unless that is cancelled.
- To stop somebody from dying, lower `ev.damage` before the blow. Afterwards is too late.

## Places
- **M** `getBlockFromRay` cuts `maxDistance` to whole blocks, and gives 0 instead of 1 as the face place on top, east and south faces.
- **M** A ray does not see the block it starts in.
- `fillBlocks` takes 32768 blocks at most. With `ignoreChunkBoundErrors: true` it skips unloaded chunks **without a word**. Ask `isChunkLoaded` for
  the whole box first, and remember what is unfinished.
- Yaw: forward is `(-sin, 0, cos)`, the right hand is `(-cos, 0, -sin)`. Yaw 0 looks along +z, so +x is on the **left**. A model looks along its −z.

## Entities
- There is no `Entity.target` in the stable version. Search the target yourself.
- Properties set by a script arrive one tick later, for scripts and for the phone. Names need a namespace, enums are strings, and the client reads
  them with `q.property('gs:act')`.
- **M** A teleport takes a player's speed away. Give the push afterwards.
- Props that fly smoothly: `clearVelocity` and one `applyImpulse` a tick, with a fallback to `teleport` when that moves nothing.
- A player's skin cannot be put on a mob.

## Players
- Camera: `setCamera("minecraft:free", { location, facingLocation, easeOptions })`, `camera.fade`, `camera.setFov`, `camera.addShake`, and always
  `clear()` and `setFov()` afterwards.
- Hold somebody still with `inputPermissions.setPermissionCategory(Movement, false)`. It survives leaving the world: undo it when they join.
- `fogSettings.push(id, tag)` and `.remove(tag)` are per player. Same rule.
- Names through walls for one pair of eyes: `TextPrimitive` with `attachedTo`, `visibleTo`, `depthTest: false`.
- `world.getAllPlayers()` also gives dead players and spectators.
- Forms: `show()` rejects when the player leaves, and answers `UserBusy` while the chat is still closing. Try again a few times.

## Sound
- **M** A sound in the world is heard 16 blocks away, times its volume when that is above 1.
- `player.playSound` gives a handle that can `fade` and `stop`. Music goes there, never into the world.
- The game sends some events by itself from `sounds.json`: ambient, hurt, death, step, attack.

## Saving
- One JSON string per player in a dynamic property. Read it with defaults for every field. Save when something changed, at most once a second, and when
  they leave.
