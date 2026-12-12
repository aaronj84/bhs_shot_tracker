/**
 * Brighton 2026 Fall preseason (non-region) — actual results + Freeman rating impact.
 * Impact = final-graph rating with these games minus rating with them removed.
 * Generated from season_snapshot + 2026-varsity-schedule.csv (game_type=preseason).
 */
window.PRESEASON_2026 = {
  season: "2026 Fall",
  label: "2026 preseason",
  note: "Last year’s 5 non-region games, graded with today’s 2027 codes. Δ rating +2.42 on the final Freeman graph — the baseline for judging a 2027 slate.",
  impact: {
    rating_with: 14.719,
    rating_without: 12.304,
    rating_delta: 2.415,
    record: { wins: 5, losses: 0 },
  },
  games: [
    {
      date: "2026-08-05",
      opponent: "Orem",
      score: "5-0",
      margin: 5,
      venue: "home",
      coach_note: "Blowout vs a weak 2027 4A — easy win, little rating help on the code (Tier 5 / Impact D).",
    },
    {
      date: "2026-08-07",
      opponent: "Cedar",
      score: "2-0",
      margin: 2,
      venue: "home",
      coach_note: "Best booking of the slate by today’s codes — Tier 1 Leader, strong win-by-4 lift.",
    },
    {
      date: "2026-08-11",
      opponent: "Hillcrest",
      score: "7-0",
      margin: 7,
      venue: "home",
      coach_note: "Huge score, weak rating opponent (Tier 8). In 2027 they’re draft Region 5 — region, not a free non-region date.",
    },
    {
      date: "2026-08-13",
      opponent: "Cyprus",
      score: "8-0",
      margin: 8,
      venue: "away",
      coach_note: "Classic trap win: 8–0 but Tier 9 Avoid on rating impact (big win still hurts seeding math).",
    },
    {
      date: "2026-08-17",
      opponent: "Morgan",
      score: "6-0",
      margin: 6,
      venue: "away",
      coach_note: "Solid productive win — Tier 3 / Impact B, high-variance program but good lift when we win big.",
    },
  ],
};
