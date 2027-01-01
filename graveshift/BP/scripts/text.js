/**
 * Every name and every line anybody says, in one place. Change a word here and it changes everywhere in the game.
 * (Item, mob and pack names are in RP/texts/en_US.lang.)
 */
export const NAME = {
  technique: "Last Light Arcade", energy: "Hex", domain: "Grand Opening", jackpot: "Open All Night", sense: "Hex Sense", thief: "The Lodger",
  book: "Shift Book", stamp: "stamp", stamps: "stamps", tickets: "Tickets",
};
export const MOVES = {
  lucky_draw: { name: "Lucky Draw", how: "Use", line: "Crank the drum, fire one ball. You find out what it was when it lands." },
  fan: { name: "Extra Turn", how: "Sneak + use", line: "Shake the drum empty: five balls in a fan." },
  closing_time: { name: "Closing Time", how: "Use", line: "A steel shutter drops on whoever you look at and pins them." },
  half_shut: { name: "Half Shut", how: "Sneak + use", line: "A shutter in front of you stops everything for a second, then you kick it out." },
  side_door: { name: "Side Door", how: "Use", line: "In through one door, out behind your target." },
  trapdoor: { name: "Trapdoor", how: "Sneak + use", line: "The floor opens. They come out of a door in the sky." },
  bell_ringer: { name: "Bell Ringer", how: "Use, three times", line: "Two quick hits, and the big bell answers the third." },
  ring_out: { name: "Ring Out", how: "Sneak + use", line: "Three waves of sound throw back whatever stands close." },
  hex_sense: { name: "Hex Sense", how: "Use", line: "See who is near, and what they are. Use it again on a person to call them out." },
  open_arcade: { name: "Grand Opening", how: "Use", line: "Open the street. Three balls alike win the night." },
};
/** Skill street. row and col place the shop on the map; need is the shop next door that has to be open first. */
export const SKILLS = {
  draw: { name: "Lucky Draw", row: 0, col: 0, cost: 0, text: "Crank the raffle drum and fire one ball.\nWhite: tissues. Red: bursts. Blue: bounces to three more. Green: heals you. Gold: the big one.\n8 Hex" },
  extra: { name: "Extra Turn", row: 0, col: 1, cost: 2, need: "draw", text: "Sneak + use: five balls in a fan, every one with its own colour.\n18 Hex" },
  loaded: { name: "Loaded Drum", row: 0, col: 2, cost: 4, need: "extra", text: "Somebody swapped the balls. White falls from 50% to 38%, gold climbs from 5% to 8%." },
  golden: { name: "Golden Ticket", row: 0, col: 3, cost: 6, need: "loaded", text: "A gold ball makes every other move ready again at once." },
  close: { name: "Closing Time", row: 1, col: 0, cost: 1, text: "A shutter slams down on your target and holds it in place.\n18 Hex" },
  half: { name: "Half Shut", row: 1, col: 1, cost: 2, need: "close", text: "Sneak + use: a shutter stops shots and blows, then you kick it into them. Block something first and the kick hits harder.\n16 Hex" },
  double: { name: "Double Shutter", row: 1, col: 2, cost: 5, need: "half", text: "Closing Time brings a second shutter in from the side." },
  door: { name: "Side Door", row: 1, col: 3, cost: 1, text: "Step through a door and come out behind your target. Your first hit after it lands harder.\n14 Hex" },
  trap: { name: "Trapdoor", row: 1, col: 4, cost: 3, need: "door", text: "Sneak + use: drop your target through the floor and out of the sky.\n20 Hex" },
  bell: { name: "Bell Ringer", row: 2, col: 0, cost: 1, text: "A rush of three hits. The third one rings the big bell.\n6 Hex a hit" },
  ringout: { name: "Ring Out", row: 2, col: 1, cost: 3, need: "bell", text: "Sneak + use: three waves of sound around you. Stops shots in the air.\n22 Hex" },
  breath: { name: "Deep Breath", row: 2, col: 3, cost: 2, text: "Your lanterns hold 30 more Hex." },
  wind: { name: "Second Wind", row: 2, col: 4, cost: 3, need: "breath", text: "Hex comes back half again as fast." },
  sense: { name: "Hex Sense", row: 3, col: 0, cost: 0, text: "See the auras and names of everybody near you, even through walls. Use it again on a person to call them out." },
  long: { name: "Long Sight", row: 3, col: 1, cost: 2, need: "sense", text: "Hex Sense reaches 40 blocks instead of 24." },
  second: { name: "Second Pulse", row: 3, col: 2, cost: 4, need: "long", text: "You can hear auras now. A stolen one beats twice." },
  open: { name: "Grand Opening", row: 4, col: 0, cost: 5, need: "draw", text: "Your street opens and shuts everybody in with you. Three balls alike win Open All Night.\n80 Hex" },
  pity: { name: "Pity Jar", row: 4, col: 1, cost: 4, need: "open", text: "Every dry draw warms the drum twice as fast." },
  encore: { name: "Encore", row: 4, col: 2, cost: 5, need: "pity", text: "Open All Night lasts ten seconds longer, and a red win heats the drum like a gold one." },
};
export const BALL_LINE = { white: "White. Tissues.", red: "Red!", blue: "Blue, and on it goes", green: "Green. A little luck for you", gold: "GOLD! The house pays" };
export const SHOWS = {
  umbrella: { name: "The umbrella shop", ask: "Will it open?", stars: 1 }, fish: { name: "The fish stall", ask: "Cat or mackerel?", stars: 2 },
  ramen: { name: "The ramen cart", ask: "Is there an egg left?", stars: 3 }, lamp: { name: "The lamplighter", ask: "The last match", stars: 4 },
};
export const T = {
  noHex: "Not enough Hex", locked: (n) => `${n} is still shuttered. Open it in the Shift Book.`, wait: (s) => `Ready in ${s} s`, noTarget: "Nobody there", noRoom: "No room for a door there",
  noSky: "There is no sky down here to hang a street in", blocked: "Something is built where the street would go", streetBusy: "Another street is already open tonight", rest: (s) => `The street is being swept. ${s} s`,
  rulesTitle: "House rules", rules: "Every hit buys tickets. Three tickets turn the drum.\nThree balls alike win the night.",
  reach: "REACH!", last: "Last orders, please", saved: "You shouted it home", closing: "Closing. Thank you for coming.", win: { gold: "Three of a kind!", red: "Three of a kind!" }, prize: { gold: "OPEN ALL NIGHT", red: "OPEN LATE" }, hot: "The drum is still warm. Open again within 30 s.", nightOver: "The night is over", lastBreath: "Not while we are open.",
  stamp: (n, all) => `+${n} ${n === 1 ? NAME.stamp : NAME.stamps} (${all})`, rank: (r) => `You are now ${r}`, bought: (n) => `${n} is open for business`, poor: (n) => `${n} more ${n === 1 ? NAME.stamp : NAME.stamps} needed`, needs: (n) => `First open ${n}`,
  farDoor: "Somewhere nearby, a door just closed.", wrong: (n) => `${n} is just ${n}.`, wrongHurt: "They will remember that.", senseOff: "", noOne: "Nobody near you",
  perfect: "Shut out!", trapped: "Mind the gap", welcome: "Open the Shift Book to begin.", moved: (n) => `He lives in ${n} now.`, lodgerDead: "The room is empty. Somebody should tell them.",
};
/** The call-out. */
export const CALL = { title: (n) => n, body: (n) => `Their aura says ${n}. Their face says ${n}.\n\nAre you sure?`, yes: (n) => `You are not ${n}.`, no: "Say nothing" };
/** The reveal, with the second each line starts. */
export const REVEAL = [
  [.5, 2.9, "", (n) => `"You are not ${n}."`], [3.3, 2.0, "them", () => "..."], [5.6, 1.5, "", () => "*knock knock*"], [6.35, 1.3, "a voice, inside", () => "Come in. It sticks a little."],
  [9.0, 1.9, "the lodger", () => "Oh. It's you."], [10.9, 2.0, "the lodger", () => "I did wonder who would notice."],
];
export const REVEAL_TITLE = ["The Lodger", "He only ever rents"];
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
  coinmaw: { name: "Coinmaw", sub: "60 health, 2 stamps", text: "A vending machine in a place where nobody would put one. It hums until you are close.\n\nIt throws cans, pulls you in with the coil, and tips over on you. While it lies there it cannot do a thing. That is when you hit it." },
  crease: { name: "Crease", sub: "24 health, 1 stamp", text: "A flyer that got tired of the wall. Its paper head opens on a number: that is how many cuts are coming. Count them, then hit back.\n\nIt folds into a plane and dives. Rain and water make it slow." },
  lodger: { name: "The Lodger", sub: "180 health, 6 stamps", text: "He lives in people. He has their face, their name and their aura, and he is good at it.\n\nLook with Hex Sense and call him out. If you are wrong, you have hurt somebody for nothing. Keep others away when you fight him: at half his health he moves." },
};
