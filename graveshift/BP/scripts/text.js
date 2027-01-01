/**
 * Every name and every line anybody says, in one place. Change a word here and it changes everywhere in the game.
 * (Item, mob and pack names are in RP/texts/en_US.lang.)
 */
export const NAME = {
  mod: "Graveshift", technique: "Last Light Arcade", energy: "Hex", domain: "Grand Opening", jackpot: "Open All Night", sense: "Hex Sense", thief: "The Lodger",
  coinmaw: "Coinmaw", crease: "Crease", book: "Shift Book", stamp: "stamp", stamps: "stamps",
};
const N = NAME, stamps = (n) => `${n} ${n === 1 ? N.stamp : N.stamps}`;
export const MOVES = {
  lucky_draw: { name: "Lucky Draw" }, fan: { name: "Extra Turn" }, closing_time: { name: "Closing Time" }, half_shut: { name: "Half Shut" },
  side_door: { name: "Side Door" }, trapdoor: { name: "Trapdoor" }, bell_ringer: { name: "Bell Ringer" }, ring_out: { name: "Ring Out" },
  hex_sense: { name: N.sense }, open_arcade: { name: N.domain },
};
/** Skill street. row and col place the shop on the map; need is the shop next door that has to be open first. */
export const SKILLS = {
  draw: { name: MOVES.lucky_draw.name, row: 0, col: 0, cost: 0, text: `Crank the raffle drum and fire one ball.\nWhite: tissues. Red: bursts. Blue: bounces to three more. Green: heals you. Gold: the big one.\n8 ${N.energy}` },
  extra: { name: MOVES.fan.name, row: 0, col: 1, cost: 2, need: "draw", text: `Sneak + use: five balls in a fan, every one with its own colour.\n18 ${N.energy}` },
  loaded: { name: "Loaded Drum", row: 0, col: 2, cost: 4, need: "extra", text: "Somebody swapped the balls. White falls from 50% to 38%, gold climbs from 5% to 8%." },
  golden: { name: "Golden Ticket", row: 0, col: 3, cost: 6, need: "loaded", text: "A gold ball makes every other move ready again at once." },
  close: { name: MOVES.closing_time.name, row: 1, col: 0, cost: 1, text: `A shutter slams down on your target and holds it in place.\n18 ${N.energy}` },
  half: { name: MOVES.half_shut.name, row: 1, col: 1, cost: 2, need: "close", text: `Sneak + use: a shutter stops shots and blows, then you kick it into them. Block something first and the kick hits harder.\n16 ${N.energy}` },
  double: { name: "Double Shutter", row: 1, col: 2, cost: 5, need: "half", text: `${MOVES.closing_time.name} brings a second shutter in from the side.` },
  door: { name: MOVES.side_door.name, row: 1, col: 3, cost: 1, text: `Step through a door and come out behind your target. Your first hit after it lands harder.\n14 ${N.energy}` },
  trap: { name: MOVES.trapdoor.name, row: 1, col: 4, cost: 3, need: "door", text: `Sneak + use: drop your target through the floor and out of the sky.\n20 ${N.energy}` },
  bell: { name: MOVES.bell_ringer.name, row: 2, col: 0, cost: 1, text: `A rush of three hits. The third one rings the big bell.\n6 ${N.energy} a hit` },
  ringout: { name: MOVES.ring_out.name, row: 2, col: 1, cost: 3, need: "bell", text: `Sneak + use: three waves of sound around you. Stops shots in the air.\n22 ${N.energy}` },
  breath: { name: "Deep Breath", row: 2, col: 3, cost: 2, text: `Your lanterns hold 30 more ${N.energy}.` },
  wind: { name: "Second Wind", row: 2, col: 4, cost: 3, need: "breath", text: `${N.energy} comes back half again as fast.` },
  sense: { name: MOVES.hex_sense.name, row: 3, col: 0, cost: 0, text: "See the auras and names of everybody near you, even through walls. Use it again on a person to call them out." },
  long: { name: "Long Sight", row: 3, col: 1, cost: 2, need: "sense", text: `${N.sense} reaches 40 blocks instead of 24.` },
  second: { name: "Second Pulse", row: 3, col: 2, cost: 4, need: "long", text: "You can hear auras now. A stolen one beats twice." },
  open: { name: MOVES.open_arcade.name, row: 4, col: 0, cost: 5, need: "draw", text: `Your street opens and shuts everybody in with you. Three balls alike win ${N.jackpot}.\n80 ${N.energy}` },
  pity: { name: "Pity Jar", row: 4, col: 1, cost: 4, need: "open", text: "Every dry draw warms the drum twice as fast." },
  encore: { name: "Encore", row: 4, col: 2, cost: 5, need: "pity", text: `${N.jackpot} lasts ten seconds longer, and a red win heats the drum like a gold one.` },
};
export const BALL_LINE = { white: "White. Tissues.", red: "Red!", blue: "Blue, and on it goes", green: "Green. A little luck for you", gold: "GOLD! The house pays" };
export const SHOWS = {
  umbrella: { name: "The umbrella shop", ask: "Will it open?", stars: 1 }, fish: { name: "The fish stall", ask: "Cat or mackerel?", stars: 2 },
  ramen: { name: "The ramen cart", ask: "Is there an egg left?", stars: 3 }, lamp: { name: "The lamplighter", ask: "The last match", stars: 4 },
};
export const T = {
  noHex: `Not enough ${N.energy}`, locked: (n) => `${n} is still shuttered. Open it in the ${N.book}.`, wait: (s) => `Ready in ${s} s`, noTarget: "Nobody there", noRoom: "No room for a door there",
  noSky: "There is no sky down here to hang a street in", blocked: "Something is built where the street would go", streetBusy: "Another street is already open tonight",
  rulesTitle: "House rules", rules: "Every hit buys tickets. Three tickets turn the drum.\nThree balls alike win the night.",
  reach: "REACH!", last: "Last orders, please", saved: "You shouted it home", closing: "Closing. Thank you for coming.", win: { gold: "Three of a kind!", red: "Three of a kind!" }, prize: { gold: N.jackpot.toUpperCase(), red: "OPEN LATE" }, hot: "The drum is still warm. Open again within 30 s.", nightOver: "The night is over", lastBreath: "Not while we are open.",
  stamp: (n, all) => `+${stamps(n)} (${all})`, rank: (r) => `You are now ${r}`, bought: (n) => `${n} is open for business`, poor: (n) => `${n} more ${n === 1 ? N.stamp : N.stamps} needed`, needs: (n) => `First open ${n}`,
  farDoor: "Somewhere nearby, a door just closed.", wrong: (n) => `${n} is just ${n}.`, wrongHurt: "They will remember that.",
  perfect: "Shut out!", trapped: "Mind the gap", welcome: `Open the ${N.book} to begin.`, moved: (n) => `He lives in ${n} now.`, lodgerDead: "The room is empty. Somebody should tell them.", newPage: (n) => `${n} is in the ${N.book} now`,
};
/** The call-out. */
export const CALL = { title: (n) => n, body: (n) => `Their aura says ${n}. Their face says ${n}.\n\nAre you sure?`, yes: (n) => `You are not ${n}.`, no: "Say nothing" };
/** The reveal, with the second each line starts. @type {any[][]} */
export const REVEAL = [
  [.5, 2.9, "", (n) => `"You are not ${n}."`], [3.3, 2.0, "them", () => "..."], [5.6, 1.5, "", () => "*knock knock*"], [6.35, 1.3, "a voice, inside", () => "Come in. It sticks a little."],
  [9.0, 1.9, "the lodger", () => "Oh. It's you."], [10.9, 2.0, "the lodger", () => "I did wonder who would notice."],
];
export const REVEAL_TITLE = [N.thief, "He only ever rents"];
export const LODGER = {
  throw: ["That was somebody's spare.", "Hold this for me.", "I kept all their keys."], reach: ["Come a little closer.", "There is room for two."], slam: ["Mind the door.", "Not at this hour."],
  leave: ["Time to move.", "This one is getting draughty."], moved: ["Much better.", "Nice light in here."], last: ["Who will feed the..."],
};
export const PEOPLE = ["Aoi", "Ben", "Cora", "Dai", "Edda", "Femi", "Goro", "Hana", "Ines", "Jun", "Kaya", "Leo", "Mina", "Noor", "Otto", "Petra", "Ravi", "Suki", "Tomas", "Uma", "Vera", "Wim", "Yuna", "Zoe"];
export const LOOKS = { clerk: "shop clerk", student: "student", baker: "baker", courier: "courier", grandma: "grandmother", nurse: "nurse" };
export const TALK = {
  clerk: ["We close at nine. Officially.", "The shutter at the end of the row was open last night. Nobody owns that shop."], student: ["If I miss the last train I am walking, aren't I.", "Somebody in my class came back different after the holidays."],
  baker: ["First bread is at four. I see all sorts at four.", "You look like you could use something with sugar."], courier: ["Third time I ring there. I can hear them breathing.", "Is there a house number on this block or not?"],
  grandma: ["My husband says hello. He has been saying it for eleven years.", "Count the people at the bus stop, dear. Then count them again."], nurse: ["Twelve hours on, and then the walk home.", "Knock on wood. Not on your head, people always do that."],
};
/** What he says while he wears somebody. Ordinary, nearly. */
export const TALK_WORN = ["Do I know you from somewhere? Before this, I mean.", "It gets cold in here at night.", "I like this street. I have lived all over it.", "Have you eaten? I forget how often one should."];
export const BOOK = {
  coinmaw: { name: N.coinmaw, sub: "60 health, 2 stamps", text: "A vending machine in a place where nobody would put one. It hums until you are close.\n\nIt throws cans, pulls you in with the coil, and tips over on you. While it lies there it cannot do a thing. That is when you hit it." },
  crease: { name: N.crease, sub: "24 health, 1 stamp", text: "A flyer that got tired of the wall. Its paper head opens on a number: that is how many cuts are coming. Count them, then hit back.\n\nIt folds into a plane and dives. Rain and water make it slow." },
  lodger: { name: N.thief, sub: "180 health, 6 stamps", text: `He lives in people. He has their face, their name and their aura, and he is good at it.\n\nLook with ${N.sense} and call him out. If you are wrong, you have hurt somebody for nothing. Keep others away when you fight him: at half his health he moves.` },
};
/** The pages of the Shift Book. */
export const UI = {
  tabs: { moves: "Moves", street: "Street", sense: "Sense", haunts: "Haunts", settings: "Options", admin: "Admin" },
  moves: {
    body: (hex, all, have) => `${N.energy} ${hex} of ${all}. ${stamps(have)} to spend.`,
    cost: (n) => `§e${n} ${N.energy}`, poor: (n) => `§c${n} ${N.energy}`, free: "§eFree tonight", wait: (s) => `§7Ready in ${s} s`, shut: "§7Shuttered", on: "§bLooking", off: "§7Eyes closed",
    domain: (n, have) => `§e${n} ${N.energy}§7, you have ${have}`, domainPoor: (n, have) => `§c${n} ${N.energy}§7, you have ${have}`, domainShut: "§7Open it on the Street",
  },
  street: {
    owned: "open", forSale: (n) => `${stamps(n)}`, shut: "shuttered", price: (n) => (n ? `§4${stamps(n)}` : "§4Free"), paid: "§2Yours",
    buy: (n) => `Open it for ${stamps(n)}`, have: "Open for business", stamps: (n) => `§l${stamps(n)}`, rank: (r, n, next) => (next ? `${r}\n${n} more to ${next}` : `${r}\nNobody above you`),
  },
  sense: {
    body: "§lWho is near§r\n\nBlue is a person. Violet is a haunt. Gold is somebody on a winning night.\n\nOne of the blue ones may not be who they say. Go up to them and tap their name.\n\nIf you are wrong, it hurts them.",
    closed: "Your eyes are closed", none: "Nobody near you", empty: "-", row: (n, d) => `${n}§7, ${d} m`, open: "Look around", shut: "Stop looking",
    far: (n) => `§lToo far away§r\n\nYou have to say that to ${n}'s face.`, real: (n) => `§l${n}§r\n\nThat one is a player. Their face, their hands, their aura. He can only borrow the name.`,
  },
  haunts: { unknown: "???", beaten: (n) => `§7Beaten ${n === 1 ? "once" : `${n} times`}`, never: "§7Not beaten yet", unmet: "§7Not met yet", missing: `§lA blank page§r\n\nYou have not met this one.\n\nLook for it at night, with ${N.sense}. What you see is written down here.` },
  settings: {
    shake: "Screen shake", music: "Music", hud: "Lanterns on screen", cinema: "Camera scenes", on: "on", off: "off", kit: "Give me my items", respec: "Take my stamps back",
    body: `§lHow it works§r\n\nMoves burn ${N.energy}. Your lanterns show what is left. It comes back by itself.\n\nHaunts come out after dark and pay in stamps. Stamps open shops on the Street.\n\nEvery item has two moves: use, and sneak + use. The first page casts them too.\n\nLost the book? /gs:book`,
    sure: { title: "Shut every shop?", body: (n) => `You get ${stamps(n)} back and choose again.`, yes: "Shut them", no: "Leave it" }, kitDone: "§lDone§r\n\nWhat was missing is in your bag.", kitNone: "§lNothing missing§r\n\nYou have all of them.", respecDone: (n) => `§lShutters down§r\n\n${stamps(n)} back in your pocket.`, respecNone: "§lNothing to give back§r\n\nYou have not bought anything yet.",
  },
  admin: {
    person: "Add a person", worn: "Add a person he wears", enter: "Put him into the nearest person", reveal: "Play the reveal", coinmaw: `Add a ${N.coinmaw}`, crease: `Add a ${N.crease}`, hex: `Fill ${N.energy}, end all waits`, stamps: "20 stamps", all: "Open every shop", win: "Next draw wins", reset: "Start over", clear: "Clear all creatures",
    body: `§lTesting ${N.thief}§r\n\n1. Add a person he wears.\n2. Use ${N.sense}. Their aura is blue, like anybody's.\n3. Look at them, use it again, and say it.`, now: (list) => `\n\n§4He is in:§r\n${list}`, nowhere: "\n\nHe is in nobody near you.",
    done: { hex: "§lLanterns full§r", stamps: "§l20 stamps added§r", all: "§lEvery shop is open§r", winNow: "§lThe next draw is gold§r", winLater: "§lYour next street wins on its first draw§r", reset: "§lYou are new here§r", clear: (n) => `§l${n} ${n === 1 ? "creature" : "creatures"} gone§r`, nobody: "§lNobody near§r\nAdd a person first.", noRoom: "§lNo room in front of you§r" },
    added: (n) => `${n} is here`, addedWorn: (n) => `${n} is here. He is inside.`, entered: (n) => `He is in ${n} now`, sure: { title: "Start over?", body: "Stamps, shops and the haunts you have met are gone after this.", yes: "Start over", no: "Keep them" },
  },
};
