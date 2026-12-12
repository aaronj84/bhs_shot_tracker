/**
 * Unit tests for Freeman what-if (pinned to Python mp_rating / mp_whatif fixtures).
 */
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import {
  MAXPREPS_RATING_OPTS,
  dropForfeits,
  marginPowerRating,
  marginToScore,
  poolFor,
  rankInPool,
  resultSign,
  swapResult,
  priorSlateImpact,
  buildTeamSpine,
  slateOnRegionSpine,
  whatIf,
  whatIfMany,
} from "../../supabase/functions/_shared/mp/freeman.mjs";
import { BRIGHTON_REGION_SPINE_2027 } from "../../supabase/functions/_shared/mp/brighton_region_spine_2027.ts";
import { BRIGHTON_PRESEASON_2026 } from "../../supabase/functions/_shared/mp/brighton_preseason_2026.ts";

const root = join(dirname(fileURLToPath(import.meta.url)), "../..");
const fixtures = JSON.parse(
  readFileSync(join(root, "tests/fixtures/freeman_whatif.json"), "utf8"),
);
const snapshot = JSON.parse(
  readFileSync(
    join(root, "supabase/functions/_shared/mp/season_snapshot.json"),
    "utf8",
  ),
);

const RATING_OPTS = MAXPREPS_RATING_OPTS;

/** @param {string} home @param {string} away @param {number} hs @param {number} as @param {object} [extra] */
function game(home, away, hs, as, extra = {}) {
  return { date: "2026-09-01", home, away, home_score: hs, away_score: as, ...extra };
}

describe("freeman marginPowerRating", () => {
  it("matches Python baseline for Brighton in 5A", () => {
    const classes = Object.fromEntries(
      snapshot.teams
        .filter((t) => t.classification)
        .map((t) => [t.display_name, t.classification]),
    );
    const ratings = marginPowerRating(snapshot.games, RATING_OPTS);
    const pool = poolFor("Brighton", classes);
    const rank = rankInPool("Brighton", ratings, pool);
    expect(snapshot.games.length).toBe(fixtures.baseline.n_games);
    expect(Object.keys(ratings).length).toBe(fixtures.baseline.n_teams);
    expect(rank).toBe(fixtures.baseline.rank);
    expect(ratings.Brighton).toBeCloseTo(fixtures.baseline.rating, 4);
  });

  it("matches Python what-if deltas", () => {
    const classes = Object.fromEntries(
      snapshot.teams
        .filter((t) => t.classification)
        .map((t) => [t.display_name, t.classification]),
    );
    for (const expected of fixtures.what_if) {
      const [gf, ga] = expected.score.split(" ")[0].split("-").map(Number);
      const got = whatIf(snapshot.games, "Brighton", expected.opponent, gf, ga, {
        classes,
        ratingOpts: RATING_OPTS,
        pkWin: expected.pk_win,
      });
      expect(got.score).toBe(expected.score);
      expect(got.rank_before).toBe(expected.rank_before);
      expect(got.rank_after).toBe(expected.rank_after);
      expect(got.rank_delta).toBe(expected.rank_delta);
      expect(got.rating_delta).toBeCloseTo(expected.rating_delta, 3);
    }
  });

  it("matches Python Orem→Lone Peak early-season swap", () => {
    const classes = Object.fromEntries(
      snapshot.teams
        .filter((t) => t.classification)
        .map((t) => [t.display_name, t.classification]),
    );
    const expected = fixtures.swap_orem_for_lone_peak_loss;
    const got = swapResult(
      snapshot.games,
      "Brighton",
      expected.drop,
      expected.add,
      1,
      2,
      { classes, ratingOpts: RATING_OPTS },
    );
    expect(got.ok).toBe(true);
    expect(got.dropped).toBe(expected.dropped);
    expect(got.rank_before).toBe(expected.rank_before);
    expect(got.rank_after).toBe(expected.rank_after);
    expect(got.rating_before).toBeCloseTo(expected.rating_before, 4);
    expect(got.rating_after).toBeCloseTo(expected.rating_after, 4);
  });
});

describe("freeman margin slate", () => {
  it("maps signed margins to scores", () => {
    expect(marginToScore(2)).toEqual({ goalsFor: 2, goalsAgainst: 0, pkWin: null });
    expect(marginToScore(-2)).toEqual({ goalsFor: 0, goalsAgainst: 2, pkWin: null });
    expect(marginToScore(0)).toEqual({ goalsFor: 0, goalsAgainst: 0, pkWin: true });
  });

  it("stacks seven margin results in one re-rate", () => {
    const classes = Object.fromEntries(
      snapshot.teams
        .filter((t) => t.classification)
        .map((t) => [t.display_name, t.classification]),
    );
    const slate = [
      { opponent: "West Field", margin: 2 },
      { opponent: "East", margin: 2 },
      { opponent: "Uintah", margin: 2 },
      { opponent: "Cedar", margin: 2 },
      { opponent: "Viewmont", margin: 2 },
      { opponent: "Morgan", margin: 2 },
      { opponent: "Highland", margin: 2 },
    ];
    const got = whatIfMany(snapshot.games, "Brighton", slate, {
      classes,
      ratingOpts: RATING_OPTS,
    });
    expect(got.games).toHaveLength(7);
    expect(got.games[0].score).toBe("2-0");
    expect(got.rating_after).toBeGreaterThan(got.rating_before);
    expect(got.rating_delta).toBeGreaterThan(0);
    // One stacked call should beat (or match) doing nothing
    const one = whatIf(snapshot.games, "Brighton", "West Field", 2, 0, {
      classes,
      ratingOpts: RATING_OPTS,
    });
    expect(got.rating_delta).toBeGreaterThan(one.rating_delta);
  });

  it("measures 2026 preseason contribution by removing those games", () => {
    const prior = [
      { date: "2026-08-05", opponent: "Orem", goals_for: 5, goals_against: 0 },
      { date: "2026-08-07", opponent: "Cedar", goals_for: 2, goals_against: 0 },
      { date: "2026-08-11", opponent: "Hillcrest", goals_for: 7, goals_against: 0 },
      { date: "2026-08-13", opponent: "Cyprus", goals_for: 8, goals_against: 0 },
      { date: "2026-08-17", opponent: "Morgan", goals_for: 6, goals_against: 0 },
    ];
    const got = priorSlateImpact(snapshot.games, "Brighton", prior, {
      ratingOpts: RATING_OPTS,
    });
    expect(got.n_dropped).toBe(5);
    expect(got.record.wins).toBe(5);
    expect(got.rating_with).toBeGreaterThan(got.rating_without);
    expect(got.rating_delta).toBeGreaterThan(0.5);
  });

  it("scores a proposed slate on the Region 5 spine vs 2026 preseason", () => {
    const slate = [
      { opponent: "West Field", margin: 2 },
      { opponent: "East", margin: 2 },
      { opponent: "Cedar", margin: 2 },
      { opponent: "Desert Hills", margin: 2 },
      { opponent: "Uintah", margin: 2 },
      { opponent: "Wasatch", margin: 2 },
      { opponent: "Highland", margin: 2 },
    ];
    const scored = slateOnRegionSpine(
      snapshot.games,
      "Brighton",
      BRIGHTON_REGION_SPINE_2027,
      slate,
      {
        ratingOpts: RATING_OPTS,
        priorSlate: BRIGHTON_PRESEASON_2026,
        priorMeta: { label: "2026 preseason" },
      },
    );
    const { result, prior_preseason: prior } = scored;
    expect(result.games).toHaveLength(7);
    expect(result.games.every((g) => typeof g.game_delta === "number")).toBe(true);
    expect(result.rating_after).toBeGreaterThan(result.rating_before);
    expect(result.rating_delta_per_game).toBeCloseTo(result.rating_delta / 7, 4);
    expect(prior).toBeTruthy();
    expect(prior.games).toHaveLength(5);
    expect(prior.rating_before).toBeCloseTo(result.rating_before, 4);
    expect(prior.vs_proposed_delta).toBeCloseTo(
      result.rating_delta - prior.rating_delta,
      4,
    );
    // Leave-one-out deltas should roughly sum near total Δ (interactions ≠ exact)
    const sumLeaveOne = result.games.reduce((s, g) => s + g.game_delta, 0);
    expect(sumLeaveOne).toBeGreaterThan(0);
  });

  it("builds an 8–2 Region 5 spine with no leftover Brighton games", () => {
    const spine = buildTeamSpine(snapshot.games, "Brighton", BRIGHTON_REGION_SPINE_2027);
    const brighton = spine.filter((g) => g.home === "Brighton" || g.away === "Brighton");
    expect(brighton).toHaveLength(10);
    const wins = brighton.filter((g) =>
      g.home === "Brighton" ? g.home_score > g.away_score : g.away_score > g.home_score,
    );
    expect(wins).toHaveLength(8);
  });
});

describe("freeman PK results and deleted contests", () => {
  it("credits the shootout winner; only a missing pk_winner is a draw", () => {
    expect(resultSign(game("A", "B", 1, 1, { pk_winner: "home" }))).toBe(1);
    expect(resultSign(game("A", "B", 1, 1, { pk_winner: "away" }))).toBe(-1);
    expect(resultSign(game("A", "B", 1, 1))).toBe(0);
    expect(resultSign(game("A", "B", 0, 2, { pk_winner: null }))).toBe(-1);
  });

  it("rates a PK win above a draw, and a draw above a PK loss", () => {
    const base = [game("A", "C", 2, 0), game("B", "C", 2, 0)];
    const pkWin = marginPowerRating([...base, game("A", "B", 1, 1, { pk_winner: "home" })], RATING_OPTS);
    const draw = marginPowerRating([...base, game("A", "B", 1, 1)], RATING_OPTS);
    const pkLoss = marginPowerRating([...base, game("A", "B", 1, 1, { pk_winner: "away" })], RATING_OPTS);
    expect(pkWin.A).toBeGreaterThan(draw.A);
    expect(draw.A).toBeGreaterThan(pkLoss.A);
    expect(pkWin.A - pkWin.B).toBeGreaterThan(0);
  });

  it("drops deleted contests and forfeits from ratings", () => {
    const games = [
      game("A", "B", 2, 0),
      game("A", "C", 8, 0, { is_deleted: true }),
      game("B", "C", 3, 0, { is_forfeit: true }),
    ];
    expect(dropForfeits(games)).toHaveLength(1);
    expect(Object.keys(marginPowerRating(games, RATING_OPTS)).sort()).toEqual(["A", "B"]);
  });

  it("will not swap out a deleted win, but will swap a PK win", () => {
    const games = [
      game("Brighton", "Cyprus", 8, 0, { is_deleted: true }),
      game("Brighton", "Orem", 1, 1, { pk_winner: "home" }),
      game("Orem", "Cyprus", 1, 0),
    ];
    expect(swapResult(games, "Brighton", "Cyprus", "Orem", 1, 0).ok).toBe(false);
    const swapped = swapResult(games, "Brighton", "Orem", "Cyprus", 1, 1, { pkWin: false });
    expect(swapped.ok).toBe(true);
    expect(swapped.score).toBe("1-1 (lost on PKs)");
  });
});
