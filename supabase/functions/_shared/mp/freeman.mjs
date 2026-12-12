/**
 * Freeman-style capped-margin least-squares power rating (MaxPreps.com family).
 * Port of maxprep/deClaude/mp_rating.margin_power_rating — keep in sync.
 * Pure JS; usable from Deno edge functions and Node/Vitest.
 */

/**
 * pk_winner: UHSAA has no ties. A level game goes to PKs; MaxPreps keeps the
 * level score and credits the shootout winner. null only for a true draw.
 * is_deleted: contest MaxPreps deleted (still on a team schedule); not rated.
 *
 * @typedef {{ date: string, home: string, away: string, home_score: number, away_score: number, neutral?: boolean, is_forfeit?: boolean, is_deleted?: boolean, pk_winner?: "home"|"away"|null }} Game
 */

/**
 * Fit against MaxPreps' published UT girls ratings (5A on 2026-10-07 and the
 * statewide 2026-09-13 snapshot): RMSE 0.14 rating points on 5A. A win is
 * worth ~13.7 MaxPreps points, each goal of margin ~1.4 up to 4 goals, a PK
 * win about like a 1-goal win, no home edge.
 */
export const MAXPREPS_RATING_OPTS = Object.freeze({
  cap: 4,
  ridge: 1,
  resultBonus: 10,
  pkMargin: 1,
  homeAdv: 0,
  scale: Object.freeze({ slope: 1.366, offset: 0.238 }),
});

/**
 * Games MaxPreps rates: no forfeits, no deleted contests.
 * @param {Game[]} games
 * @returns {Game[]}
 */
export function dropForfeits(games) {
  return games.filter((g) => !g.is_forfeit && !g.is_deleted);
}

/**
 * +1 home won (in regulation, overtime, or on PKs), -1 away won, 0 true draw.
 * @param {Game} g
 */
export function resultSign(g) {
  const m = g.home_score - g.away_score;
  if (m !== 0) return Math.sign(m);
  if (g.pk_winner === "home") return 1;
  if (g.pk_winner === "away") return -1;
  return 0;
}

/**
 * @param {Game[]} games
 * @returns {Record<string, number>}
 */
export function teamIndex(games) {
  const names = [
    ...new Set(games.flatMap((g) => [g.home, g.away])),
  ].sort();
  /** @type {Record<string, number>} */
  const idx = {};
  names.forEach((n, i) => {
    idx[n] = i;
  });
  return idx;
}

/**
 * Margin fed to the fit: capped goal difference, a PK win counted as
 * pkMargin goals, plus resultBonus toward the winner.
 *
 * @param {Game} g
 * @param {number} cap
 * @param {number} resultBonus
 * @param {number} pkMargin
 * @returns {number}
 */
function fitMargin(g, cap, resultBonus, pkMargin) {
  const s = resultSign(g);
  const raw = g.home_score - g.away_score;
  const goals = raw === 0 ? pkMargin * s : raw;
  return Math.max(-cap, Math.min(cap, goals)) + resultBonus * s;
}

/**
 * Ratings on a goals scale, or on the MaxPreps rating scale when
 * opts.scale is set. Predicted margin for home = r_h - r_a + hfa.
 * Observed margin is clipped to +/- cap before fitting.
 *
 * @param {Game[]} games
 * @param {{ cap?: number, ridge?: number, homeAdv?: number|null, resultBonus?: number, pkMargin?: number, scale?: { slope: number, offset: number }|null, maxIter?: number }} [opts]
 * @returns {Record<string, number>}
 */
export function marginPowerRating(games, opts = {}) {
  const cap = opts.cap ?? 5.0;
  const ridge = opts.ridge ?? 1.0;
  const resultBonus = opts.resultBonus ?? 0.0;
  const pkMargin = opts.pkMargin ?? 0.0;
  const scale = opts.scale ?? null;
  const maxIter = opts.maxIter ?? 1000;
  const homeAdvOpt = opts.homeAdv === undefined ? null : opts.homeAdv;

  const clean = dropForfeits(games);
  const idx = teamIndex(clean);
  const n = Object.keys(idx).length;
  if (n === 0) return {};

  const estHfa = homeAdvOpt === null || homeAdvOpt === undefined;
  let hfa = estHfa ? 0.0 : Number(homeAdvOpt);

  const m = clean.length;
  const y = new Float64Array(m);
  const hi = new Int32Array(m);
  const ai = new Int32Array(m);
  const atHome = new Float64Array(m);
  const weights = new Float64Array(m);

  for (let i = 0; i < m; i += 1) {
    const g = clean[i];
    hi[i] = idx[g.home];
    ai[i] = idx[g.away];
    atHome[i] = g.neutral ? 0.0 : 1.0;
    weights[i] = 1.0;
    y[i] = fitMargin(g, cap, resultBonus, pkMargin);
  }

  let r = new Float64Array(n);
  for (let iter = 0; iter < maxIter; iter += 1) {
    const num = new Float64Array(n);
    const den = new Float64Array(n);
    for (let t = 0; t < n; t += 1) den[t] = ridge;
    for (let i = 0; i < m; i += 1) {
      const target = y[i] - hfa * atHome[i];
      const w = weights[i];
      num[hi[i]] += w * (target + r[ai[i]]);
      den[hi[i]] += w;
      num[ai[i]] += w * (r[hi[i]] - target);
      den[ai[i]] += w;
    }
    const newR = new Float64Array(n);
    let mean = 0;
    for (let t = 0; t < n; t += 1) {
      newR[t] = num[t] / den[t];
      mean += newR[t];
    }
    mean /= n;
    let delta = 0;
    for (let t = 0; t < n; t += 1) {
      newR[t] -= mean;
      delta = Math.max(delta, Math.abs(newR[t] - r[t]));
    }
    r = newR;
    if (estHfa) {
      let wSum = 0;
      let residSum = 0;
      for (let i = 0; i < m; i += 1) {
        if (atHome[i] <= 0) continue;
        const resid = y[i] - (r[hi[i]] - r[ai[i]]);
        residSum += weights[i] * resid;
        wSum += weights[i];
      }
      if (wSum > 0) hfa = residSum / wSum;
    }
    if (delta < 1e-10) break;
  }

  const slope = scale ? scale.slope : 1;
  const offset = scale ? scale.offset : 0;
  /** @type {Record<string, number>} */
  const out = {};
  for (const [name, i] of Object.entries(idx)) out[name] = slope * r[i] + offset;
  return out;
}

/**
 * @param {Record<string, number>} ratings
 * @param {string} team
 * @param {string[]|null|undefined} pool
 * @returns {number}
 */
export function rankInPool(team, ratings, pool) {
  const members = Object.keys(ratings).filter((t) => !pool || pool.includes(t));
  members.sort((a, b) => (ratings[b] ?? 0) - (ratings[a] ?? 0));
  const i = members.indexOf(team);
  return i >= 0 ? i + 1 : -1;
}

/**
 * @param {string} team
 * @param {Record<string, string>|null|undefined} classes
 * @returns {string[]|null}
 */
export function poolFor(team, classes) {
  if (!classes) return null;
  const my = classes[team];
  if (!my) return null;
  return Object.entries(classes)
    .filter(([, c]) => c === my)
    .map(([t]) => t);
}

/**
 * @param {Game[]} games
 * @param {string} team
 * @param {string} opponent
 * @param {number} goalsFor
 * @param {number} goalsAgainst
 * @param {{ date?: string, neutral?: boolean, pkWin?: boolean|null }} [opts]
 *   pkWin: for a level score, whether `team` won the shootout.
 * @returns {Game[]}
 */
export function addGame(games, team, opponent, goalsFor, goalsAgainst, opts = {}) {
  const level = goalsFor === goalsAgainst;
  const pkWin = opts.pkWin ?? null;
  return [
    ...games,
    {
      date: opts.date || "2099-01-01",
      home: team,
      away: opponent,
      home_score: goalsFor,
      away_score: goalsAgainst,
      neutral: opts.neutral !== false,
      is_forfeit: false,
      pk_winner: level && pkWin !== null ? (pkWin ? "home" : "away") : null,
    },
  ];
}

/**
 * @param {number} goalsFor
 * @param {number} goalsAgainst
 * @param {boolean|null|undefined} pkWin
 */
export function scoreLabel(goalsFor, goalsAgainst, pkWin) {
  const base = `${goalsFor}-${goalsAgainst}`;
  if (goalsFor !== goalsAgainst || pkWin == null) return base;
  return `${base} (${pkWin ? "won" : "lost"} on PKs)`;
}

/**
 * @param {Game} game
 * @param {string} team
 * @param {string} opponent
 */
function teamWon(game, team, opponent) {
  if (game.is_forfeit || game.is_deleted) return false;
  if (game.home === team && game.away === opponent) return resultSign(game) > 0;
  if (game.away === team && game.home === opponent) return resultSign(game) < 0;
  return false;
}

/**
 * Drop wins by `team` vs `opponent`. Returns { kept, dropped }.
 * @param {Game[]} games
 * @param {string} team
 * @param {string} opponent
 */
export function dropWinsVs(games, team, opponent) {
  /** @type {Game[]} */
  const kept = [];
  /** @type {Game[]} */
  const dropped = [];
  for (const g of games) {
    if (teamWon(g, team, opponent)) dropped.push(g);
    else kept.push(g);
  }
  return { kept, dropped };
}

/**
 * Drop specific team games by date + opponent (from `team`'s view).
 * @param {Game[]} games
 * @param {string} team
 * @param {Array<{ date: string, opponent: string }>} specs
 * @returns {{ kept: Game[], dropped: Game[] }}
 */
export function dropTeamGames(games, team, specs) {
  const want = new Set(
    (specs || []).map((s) => `${String(s.date)}|${String(s.opponent)}`),
  );
  /** @type {Game[]} */
  const kept = [];
  /** @type {Game[]} */
  const dropped = [];
  for (const g of games) {
    let hit = false;
    if (want.size) {
      const date = String(g.date || "");
      if (g.home === team && want.has(`${date}|${g.away}`)) hit = true;
      else if (g.away === team && want.has(`${date}|${g.home}`)) hit = true;
    }
    if (hit) dropped.push(g);
    else kept.push(g);
  }
  return { kept, dropped };
}

/**
 * Rating impact of an already-played slate: full graph vs graph with those games removed.
 * @param {Game[]} games
 * @param {string} team
 * @param {Array<{ date: string, opponent: string, goals_for?: number, goals_against?: number }>} slate
 * @param {{ ratingOpts?: object }} [opts]
 */
export function priorSlateImpact(games, team, slate, opts = {}) {
  const ratingOpts = opts.ratingOpts || MAXPREPS_RATING_OPTS;
  const { kept, dropped } = dropTeamGames(games, team, slate);
  if (dropped.length !== (slate || []).length) {
    throw new Error(
      `prior slate: expected ${slate.length} games on graph, found ${dropped.length}`,
    );
  }
  const withR = marginPowerRating(games, ratingOpts);
  const withoutR = marginPowerRating(kept, ratingOpts);
  const gamesOut = (slate || []).map((s) => {
    const g = dropped.find(
      (x) =>
        String(x.date) === String(s.date) &&
        ((x.home === team && x.away === s.opponent) ||
          (x.away === team && x.home === s.opponent)),
    );
    let gf = s.goals_for;
    let ga = s.goals_against;
    if (g && (gf == null || ga == null)) {
      gf = g.home === team ? g.home_score : g.away_score;
      ga = g.home === team ? g.away_score : g.home_score;
    }
    const margin = Number(gf) - Number(ga);
    return {
      date: s.date,
      opponent: s.opponent,
      margin,
      score: scoreLabel(Number(gf), Number(ga), null),
    };
  });
  const wins = gamesOut.filter((g) => g.margin > 0).length;
  return {
    model: "freeman",
    games: gamesOut,
    record: { wins, losses: gamesOut.length - wins },
    rating_with: round4(withR[team] ?? 0),
    rating_without: round4(withoutR[team] ?? 0),
    rating_delta: round4((withR[team] ?? 0) - (withoutR[team] ?? 0)),
    n_dropped: dropped.length,
  };
}

/**
 * Convert a signed margin of victory (from `team`'s view) into goals + PK flag.
 * +2 → 2-0 win; -2 → 0-2 loss; 0 → level score won on PKs (Utah has no ties).
 * @param {number} margin
 * @returns {{ goalsFor: number, goalsAgainst: number, pkWin: boolean|null }}
 */
export function marginToScore(margin) {
  const m = Math.round(Number(margin));
  if (!Number.isFinite(m)) {
    throw new Error("margin must be a number");
  }
  if (m === 0) return { goalsFor: 0, goalsAgainst: 0, pkWin: true };
  if (m > 0) return { goalsFor: m, goalsAgainst: 0, pkWin: null };
  return { goalsFor: 0, goalsAgainst: Math.abs(m), pkWin: null };
}

/**
 * Effect of one hypothetical result on `team`'s rating and class seed.
 *
 * @param {Game[]} games
 * @param {string} team
 * @param {string} opponent
 * @param {number} goalsFor
 * @param {number} goalsAgainst
 * @param {{ classes?: Record<string, string>|null, ratingOpts?: object, baseline?: { ratings: Record<string, number>, rank: number }|null, pkWin?: boolean|null }} [opts]
 */
export function whatIf(games, team, opponent, goalsFor, goalsAgainst, opts = {}) {
  const classes = opts.classes ?? null;
  const ratingOpts = opts.ratingOpts || MAXPREPS_RATING_OPTS;
  const pkWin = opts.pkWin ?? null;
  const pool = poolFor(team, classes);

  let baseR;
  let baseRank;
  if (opts.baseline) {
    baseR = opts.baseline.ratings;
    baseRank = opts.baseline.rank;
  } else {
    baseR = marginPowerRating(games, ratingOpts);
    baseRank = rankInPool(team, baseR, pool);
  }

  const newR = marginPowerRating(
    addGame(games, team, opponent, goalsFor, goalsAgainst, { pkWin }),
    ratingOpts,
  );
  const newRank = rankInPool(team, newR, pool);

  return {
    model: "freeman",
    opponent,
    opp_rating: round4(baseR[opponent]),
    score: scoreLabel(goalsFor, goalsAgainst, pkWin),
    rating_before: round4(baseR[team] ?? 0),
    rating_after: round4(newR[team] ?? 0),
    rating_delta: round4((newR[team] ?? 0) - (baseR[team] ?? 0)),
    rank_before: baseRank,
    rank_after: newRank,
    rank_delta: baseRank - newRank,
  };
}

/**
 * Effect of adding several hypothetical results (one re-rate).
 * Each entry: { opponent, margin } or { opponent, goalsFor, goalsAgainst, pkWin? }.
 *
 * @param {Game[]} games
 * @param {string} team
 * @param {Array<{ opponent: string, margin?: number, goalsFor?: number, goalsAgainst?: number, pkWin?: boolean|null }>} results
 * @param {{ classes?: Record<string, string>|null, ratingOpts?: object, baseline?: { ratings: Record<string, number>, rank: number }|null }} [opts]
 */
export function whatIfMany(games, team, results, opts = {}) {
  const classes = opts.classes ?? null;
  const ratingOpts = opts.ratingOpts || MAXPREPS_RATING_OPTS;
  const pool = poolFor(team, classes);

  let baseR;
  let baseRank;
  if (opts.baseline) {
    baseR = opts.baseline.ratings;
    baseRank = opts.baseline.rank;
  } else {
    baseR = marginPowerRating(games, ratingOpts);
    baseRank = rankInPool(team, baseR, pool);
  }

  let graph = games;
  const gamesOut = [];
  for (const r of results) {
    const opponent = String(r.opponent || "").trim();
    if (!opponent) throw new Error("each result needs an opponent");
    let gf;
    let ga;
    let pkWin;
    if (r.margin != null && r.goalsFor == null && r.goalsAgainst == null) {
      const scored = marginToScore(r.margin);
      gf = scored.goalsFor;
      ga = scored.goalsAgainst;
      pkWin = scored.pkWin;
    } else {
      gf = Math.round(Number(r.goalsFor));
      ga = Math.round(Number(r.goalsAgainst));
      pkWin = r.pkWin ?? null;
      if (!Number.isFinite(gf) || !Number.isFinite(ga) || gf < 0 || ga < 0) {
        throw new Error(`bad score for ${opponent}`);
      }
      if (gf === ga && pkWin == null) pkWin = true;
    }
    graph = addGame(graph, team, opponent, gf, ga, { pkWin });
    gamesOut.push({
      opponent,
      margin: gf === ga ? 0 : gf - ga,
      score: scoreLabel(gf, ga, pkWin),
      opp_rating: round4(baseR[opponent]),
    });
  }

  const newR = marginPowerRating(graph, ratingOpts);
  const newRank = rankInPool(team, newR, pool);
  const wins = gamesOut.filter((g) => g.margin > 0 || g.score.includes("won on PKs")).length;
  const losses = gamesOut.length - wins;
  const capped = gamesOut.filter((g) => Math.abs(g.margin) > 4).length;

  return {
    model: "freeman",
    games: gamesOut,
    record: { wins, losses, capped_margins: capped },
    rating_before: round4(baseR[team] ?? 0),
    rating_after: round4(newR[team] ?? 0),
    rating_delta: round4((newR[team] ?? 0) - (baseR[team] ?? 0)),
    rank_before: baseRank,
    rank_after: newRank,
    rank_delta: baseRank - newRank,
    standings_before: standings(baseR, pool, 8),
    standings_after: standings(newR, pool, 8),
  };
}

/**
 * Replace a win vs `drop` with a hypothetical result vs `add`.
 *
 * @param {Game[]} games
 * @param {string} team
 * @param {string} drop
 * @param {string} add
 * @param {number} goalsFor
 * @param {number} goalsAgainst
 * @param {{ classes?: Record<string, string>|null, ratingOpts?: object, pkWin?: boolean|null }} [opts]
 */
export function swapResult(games, team, drop, add, goalsFor, goalsAgainst, opts = {}) {
  const classes = opts.classes ?? null;
  const ratingOpts = opts.ratingOpts || MAXPREPS_RATING_OPTS;
  const pkWin = opts.pkWin ?? null;
  const pool = poolFor(team, classes);
  const { kept, dropped } = dropWinsVs(games, team, drop);
  if (!dropped.length) {
    return {
      ok: false,
      error: `No win vs ${drop} in the season data. Cannot swap a result that is not there.`,
    };
  }
  const swapped = addGame(kept, team, add, goalsFor, goalsAgainst, { pkWin });
  const baseR = marginPowerRating(games, ratingOpts);
  const newR = marginPowerRating(swapped, ratingOpts);
  const before = rankInPool(team, baseR, pool);
  const after = rankInPool(team, newR, pool);
  return {
    ok: true,
    model: "freeman",
    drop,
    add,
    score: scoreLabel(goalsFor, goalsAgainst, pkWin),
    dropped: dropped.length,
    rating_before: round4(baseR[team] ?? 0),
    rating_after: round4(newR[team] ?? 0),
    rating_delta: round4((newR[team] ?? 0) - (baseR[team] ?? 0)),
    rank_before: before,
    rank_after: after,
    rank_delta: before - after,
  };
}

/**
 * Drop every game involving `team`.
 * @param {Game[]} games
 * @param {string} team
 * @returns {Game[]}
 */
export function dropAllTeamGames(games, team) {
  return games.filter((g) => g.home !== team && g.away !== team);
}

/**
 * Replace `team`'s real season with a fixed spine of margin results.
 * @param {Game[]} games
 * @param {string} team
 * @param {Array<{ opponent: string, margin?: number, goalsFor?: number, goalsAgainst?: number, pkWin?: boolean|null, date?: string }>} spineResults
 * @returns {Game[]}
 */
export function buildTeamSpine(games, team, spineResults) {
  let graph = dropAllTeamGames(games, team);
  for (const r of spineResults || []) {
    const opponent = String(r.opponent || "").trim();
    if (!opponent) throw new Error("spine entry needs an opponent");
    let gf;
    let ga;
    let pkWin;
    if (r.margin != null && r.goalsFor == null && r.goalsAgainst == null) {
      const scored = marginToScore(r.margin);
      gf = scored.goalsFor;
      ga = scored.goalsAgainst;
      pkWin = scored.pkWin;
    } else {
      gf = Math.round(Number(r.goalsFor));
      ga = Math.round(Number(r.goalsAgainst));
      pkWin = r.pkWin ?? null;
      if (!Number.isFinite(gf) || !Number.isFinite(ga) || gf < 0 || ga < 0) {
        throw new Error(`bad spine score for ${opponent}`);
      }
      if (gf === ga && pkWin == null) pkWin = true;
    }
    graph = addGame(graph, team, opponent, gf, ga, {
      pkWin,
      date: r.date || "2099-01-01",
    });
  }
  return graph;
}

/**
 * Leave-one-out rating contribution of each slate game on a fixed graph.
 * `game_delta` = rating(full slate) − rating(slate without this game).
 *
 * @param {Game[]} baseGames graph that already includes the spine (no slate)
 * @param {string} team
 * @param {Array<{ opponent: string, margin?: number, goalsFor?: number, goalsAgainst?: number, pkWin?: boolean|null }>} slate
 * @param {{ ratingOpts?: object, classes?: Record<string, string>|null }} [opts]
 */
export function slateGameImpacts(baseGames, team, slate, opts = {}) {
  const ratingOpts = opts.ratingOpts || MAXPREPS_RATING_OPTS;
  const classes = opts.classes ?? null;
  const full = whatIfMany(baseGames, team, slate, { ratingOpts, classes });
  const n = (slate || []).length || 1;
  const games = (full.games || []).map((g, i) => {
    const without = whatIfMany(
      baseGames,
      team,
      slate.filter((_, j) => j !== i),
      { ratingOpts, classes },
    );
    const gameDelta = round4(full.rating_after - without.rating_after);
    return {
      ...g,
      game_delta: gameDelta,
      margin: g.margin,
    };
  });
  return {
    ...full,
    games,
    rating_delta_per_game: round4(full.rating_delta / n),
  };
}

/**
 * Non-region slate scored on a fixed region spine (Brighton's real games removed).
 * Optionally scores a prior NR slate on the same spine for apples-to-apples Δ.
 *
 * @param {Game[]} games full statewide graph
 * @param {string} team
 * @param {Array<{ opponent: string, margin?: number, date?: string }>} spineResults
 * @param {Array<{ opponent: string, margin?: number, goalsFor?: number, goalsAgainst?: number }>} slate
 * @param {{ ratingOpts?: object, classes?: Record<string, string>|null, priorSlate?: Array<{ opponent: string, margin?: number, goals_for?: number, goals_against?: number }>|null, priorMeta?: object|null }} [opts]
 */
export function slateOnRegionSpine(games, team, spineResults, slate, opts = {}) {
  const ratingOpts = opts.ratingOpts || MAXPREPS_RATING_OPTS;
  const classes = opts.classes ?? null;
  const spineGames = buildTeamSpine(games, team, spineResults);
  const result = slateGameImpacts(spineGames, team, slate, { ratingOpts, classes });

  let prior = null;
  if (opts.priorSlate && opts.priorSlate.length) {
    const priorMargins = opts.priorSlate.map((s) => {
      if (s.margin != null) return { opponent: s.opponent, margin: s.margin };
      const gf = Number(s.goals_for ?? s.goalsFor);
      const ga = Number(s.goals_against ?? s.goalsAgainst);
      return { opponent: s.opponent, margin: gf - ga };
    });
    const priorFull = slateGameImpacts(spineGames, team, priorMargins, {
      ratingOpts,
      classes,
    });
    prior = {
      ...(opts.priorMeta || {}),
      games: priorFull.games,
      record: priorFull.record,
      rating_before: priorFull.rating_before,
      rating_after: priorFull.rating_after,
      rating_delta: priorFull.rating_delta,
      rating_delta_per_game: priorFull.rating_delta_per_game,
      vs_proposed_delta: round4(result.rating_delta - priorFull.rating_delta),
      vs_proposed_per_game: round4(
        result.rating_delta_per_game - priorFull.rating_delta_per_game,
      ),
    };
  }

  return {
    spine_games: spineResults.length,
    result,
    prior_preseason: prior,
  };
}

/**
 * Top-N standings within classification pool.
 * @param {Record<string, number>} ratings
 * @param {string[]|null} pool
 * @param {number} [limit]
 */
export function standings(ratings, pool, limit = 16) {
  const members = Object.keys(ratings).filter((t) => !pool || pool.includes(t));
  members.sort((a, b) => (ratings[b] ?? 0) - (ratings[a] ?? 0));
  return members.slice(0, limit).map((t, i) => ({
    rank: i + 1,
    team: t,
    rating: round4(ratings[t]),
  }));
}

function round4(n) {
  if (n == null || Number.isNaN(n)) return null;
  return Math.round(Number(n) * 10000) / 10000;
}
