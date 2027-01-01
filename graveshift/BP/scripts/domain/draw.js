/**
 * The odds of the big drum, and nothing else: no game objects, so they can be counted a million times in a test.
 *
 * One draw: some of them become a Reach (two alike). Which shop then opens decides how likely the third ball is the same,
 * and that number is the truth: one star wins 20 times in 100, four stars 92. Dry draws warm the drum: a warm drum gives
 * more Reaches, and better shops. Hits while a show is running can save one that was going to lose.
 */
export const SHOWS = ["umbrella", "fish", "ramen", "lamp"];
export const TRUTH = { umbrella: .2, fish: .4, ramen: .65, lamp: .92 };
/** Per warmth 0 to 5: chance of a Reach, and how often each shop gets it. */
const WARM = [
  { reach: .08, shops: [.7, .24, .05, .01] }, { reach: .1, shops: [.62, .28, .08, .02] }, { reach: .13, shops: [.52, .32, .13, .03] },
  { reach: .17, shops: [.42, .34, .19, .05] }, { reach: .21, shops: [.32, .34, .25, .09] }, { reach: .26, shops: [.22, .32, .32, .14] },
];
const STEP = 4; // points for one more level of warmth
export const CHEER = .015, MOST_CHEER = .15, GOLD = .7;
const COLOURS = ["white", "red", "blue", "green", "gold"];

/** hot: the last win was gold and not long ago. pity: every dry draw counts twice. */
export const night = ({ hot = false, pity = false } = {}) => ({ points: hot ? STEP * 2.5 : 0, pity, dry: 0, draws: 0 });
export const warmth = (n) => Math.min(5, Math.floor(n.points / STEP));
export const stoke = (n, points) => { n.points += points; };
const from = (weights, x) => { for (let i = 0; i < weights.length; i++) if ((x -= weights[i]) < 0) return i; return weights.length - 1; };
const other = (not, random) => { const rest = COLOURS.filter((c) => c !== not); return rest[Math.floor(random() * rest.length)]; };

/** Turns the drum once. The third ball of a Reach is only settled by `settle`, when the show is over. */
export function turn(n, random = Math.random) {
  const w = WARM[warmth(n)]; n.draws++;
  if (random() >= w.reach) {
    const a = COLOURS[Math.floor(random() * 5)], b = other(a, random);
    n.points += n.pity ? 2 : 1; n.dry++;
    return { reach: false, balls: [a, b, COLOURS[Math.floor(random() * 5)]] };
  }
  const show = SHOWS[from(w.shops, random())], wins = random() < TRUTH[show], colour = wins ? (random() < GOLD ? "gold" : "red") : COLOURS[Math.floor(random() * 5)];
  return { reach: true, show, wins, balls: [colour, colour, undefined] };
}
/** The end of a show. `hits` landed while it ran. */
export function settle(n, r, hits = 0, random = Math.random) {
  let saved = false;
  if (!r.wins && random() < Math.min(MOST_CHEER, hits * CHEER)) { r.wins = saved = true; r.balls[0] = r.balls[1] = random() < GOLD ? "gold" : "red"; }
  r.balls[2] = r.wins ? r.balls[0] : other(r.balls[0], random);
  if (!r.wins) { n.points += n.pity ? 2 : 1; n.dry++; }
  return { wins: r.wins, saved, prize: r.wins ? r.balls[0] : undefined };
}
/** A draw with a known end, for the admin page. */
export const rigged = (prize, show = "lamp") => ({ reach: true, show, wins: true, balls: [prize, prize, undefined] });
