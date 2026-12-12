# Brighton girls soccer: 2027 non-region scheduling research

This is an offline research workspace within the existing MaxPreps research area. E01 recovered and tested the 2026 work; E01b recovered and validated against the official UHSAA regular-season selection tables. We have not made 2027 opponent or bucket recommendations. There are no app, database, or deployment changes.

- [Findings and recovered models](FINDINGS.md): where Freeman tracks published changes, where it misses, and what the Hillcrest and Cyprus games tell us.
- [Data inventory](data/README.md): release vintages, match reconciliation, and known defects. Includes the 113-team Nov. 27 MaxPreps release.
- [Assumption register](ASSUMPTIONS.md): the Dec. 9 proposal, contest-count scenarios, and how observations, model choices, and coaching inputs are separated.
- [Coaching inputs](COACHING_INPUTS.md): Ryan's approved priority order, fixture leads, and directional strength scenarios.
- [Research log](RESEARCH_LOG.md) and [open questions](OPEN_QUESTIONS.md): the record of decisions and the next checkpoint.
- [E00 results](results/e00-2026-12-10.json): descriptive 2026 reproduction, input hashes, cutoff diagnostics, and score-conditioned cases.
- [E00a results](results/e00a-2026-12-10-september-lineage.json): original Cyprus replay and same-input comparison of the early and shipped margin scorers.
- [E01 results](results/e01-2026-12-10-frozen-freeman.json): record audits, per-team release changes, and final holdout residuals.
- [E01b selection-day data](data/uhsaa_2026_gsoccer_selection.csv) and [results](results/e01b-2026-12-10-selection.json): 112 UHSAA ratings and class ranks, plus a replay with no state playoff games.
- [E02a Cyprus inputs](data/e02a_cyprus_inputs.json) and [results](results/e02a-2026-12-10-cyprus-realignment.json): score-conditioned Cyprus region-swap replay under frozen Freeman with capacity controls and backfill sensitivity.
- [E02b Brighton region inputs](data/e02b_brighton_region_inputs.json) and [results](results/e02b-2026-12-11-brighton-region-baseline.json): Brighton draft Region 5 vs. 2026 Region 6 baseline under a fixed 2-region-loss framing.
- [E02c Pass 1 statewide opponent codes](results/e02c-2026-12-11-pass1-statewide.json): all 111 non-Brighton UHSAA schools scored on the E02b baseline (`?[Big-Win][Winnability][Downside][Class]`), with Char 1 (`1–9`) held open for tier review.
- [E02d Fit Tiers & Opportunity Matrix](results/e02d-2026-12-11-fit-tiers.json) and [tier config](data/e02d_tier_config.json): provisional criterion-based Char 1 (`1–9`) tier rules on unrounded metrics, split-letter coherence audit, and threshold sensitivity checks.
- [E03 Multi-year backtest & 2027 forecast](results/e03-2026-12-11-multiyear-forecast.json): 2023–2026 statewide MaxPreps panel, rolling out-of-sample backtests, 2027 recency-weighted shrunk forecasts, program stability grades, and Brighton 9–1/8–2/7–3/6–4 stress tests.
- [E04 2027 Draft Classifications, Coaching Scenarios & 7-Game Portfolios](results/e04-2026-12-11-portfolios-and-2027-draft.json): official UHSAA Dec. 9 draft classes (112/112 matched, 21-team 6A pool), Bountiful/Timpview/Crimson Cliffs coaching scenarios, full 17-game portfolio simulations (N=5,000), and 8th-game vs. rest sensitivity.
- [Coach-ready brief for Ryan](RYAN_2027_SCHEDULING_BRIEF.md): 1-page action summary of live leads, steady non-6A outreach targets, and two recommended 7-game blueprints.
- [Quadrants app how-to for Ryan](RYAN_QUADRANT_APP_HOWTO.md): detailed phone-UI guide (Chart / List / Compare / Slate / 2026 / FAQ), code key, Calc Impact spine, screenshot checklist for an illustrated handout.

## What we are optimizing

Ryan approved the following order. Keep the outcomes separate so a single score does not hide the tradeoffs.

1. **Development and winning culture.** Build for the years ahead. Seek winnable games, attacking opportunities, meaningful playing time, and tactical reps, with room for legitimate player production rather than inflated margins. Treat confidence and roster development as coaching judgments when we cannot measure them.
2. **Regular-season seeding.** Improve Brighton's expected rank within its classification (projected 6A) at the UHSAA cutoff. Report rating points and seed separately; statewide rank is context and state playoff outcomes do not enter the calculation.
3. **Postseason preparation.** Evaluate quality and variety of competition across the whole regular season. Ryan expects Olympus and Park City to test us in region. In non-region play, prefer avoiding likely playoff opponents where practical; do not exclude 6A outright, and consider some 5A teams.

An opponent has at least three distinct quantities: preseason competitive strength, realized record/rating under its own schedule, and the result distribution against Brighton. Never replace one with another. An apparently favorable 2026 booking may change value or become a required region fixture in 2027.

## Working MaxPreps model

Use the frozen October Freeman implementation as the **sole rating scorer** for 2027 research. Staff found its fall projections useful for scheduling, and [E01b](FINDINGS.md#e01b--the-actual-seeding-target) reproduced the full 2026 6A selection order given regular-season scores. It is an approximation to an unpublished formula, not a validation of exact future seeds or of the effect of booking one game. Bethel remains a historical comparison and does not enter new calculations. See [A07](ASSUMPTIONS.md#outcomes-and-ratings) for the frozen settings. Preseason strength and matchup forecasts are separate from the rating scorer and can still be compared independently.

## Working schedule

Ryan's target is **17 total games with rest built in**. With 10 region games and no other counted commitments, plan around **seven non-region games**. An eighth is optional for an especially favorable matchup that fits the calendar and preserves rest, subject to the 2027 contest limit. Default to non-region before region play; a possible later Idaho game is the exception to investigate. The 10-game region format, dates, and rest needs remain planning inputs, not confirmed rules. See [A12](ASSUMPTIONS.md#coaching-inputs-and-research-choices).

## Checkpoint order

1. **E01 / E01b — Complete.** Reconciled the 2026 result graph, checked rating changes against holding ratings unchanged, and recovered official selection-day ratings. Use the pre-playoff benchmark for scheduling; keep the Nov. 27 mismatch as historical evidence only.
2. **E02 — Realignment mechanism (E02a complete; Brighton baseline / live leads queued).** E02a isolated Cyprus's draft Region 9 swap on the 2026 selection graph with Brighton's backdrop and matchup score held fixed. Next before E03: Brighton's own draft Region 5 baseline and contrasting movers/leads, still holding strengths fixed.
3. **E03 — Test preseason forecasting.** Acquire earlier seasons incrementally, benchmark last season vs shrinkage/recency, and evaluate outcome probabilities and raw goals on rolling season holdouts. Use empirical volatility before fitting program-specific uncertainty; keep documentable staff scenarios separate. E02 can start as a sensitivity exercise with fixed inputs; it becomes a 2027 prediction only after this step.
4. **Later — Compare feasible schedules.** Look for stable opponent archetypes and whole-season tradeoffs, starting with development and winning culture. Hold Freeman fixed and compare tradeoffs across plausible strength, matchup, and schedule scenarios before choosing buckets or a schedule. Sequence and availability are coaching/operational inputs until the data support anything stronger.

## Reproduce the checkpoints

The historical comparisons are preserved unchanged. Replay from the repo root with Python 3.9+ and NumPy (recovery tested on Python 3.9.6 / NumPy 2.0.2):

```bash
python3 -B maxprep/research/scheduling-2027/experiments/recover_2026.py \
  --check maxprep/research/scheduling-2027/results/e00-2026-12-10.json

# E00a also needs the original CSV in Git revision 11721aa (no network).
python3 -B maxprep/research/scheduling-2027/experiments/recover_2026.py \
  --september-lineage --check maxprep/research/scheduling-2027/results/e00a-2026-12-10-september-lineage.json

# E01: inspect alignment without scoring, verify the run, then inspect record-tied cuts.
e01=maxprep/research/scheduling-2027/experiments/validate_freeman_2026.py
python3 -B "$e01" --audit-only
python3 -B "$e01" --check maxprep/research/scheduling-2027/results/e01-2026-12-10-frozen-freeman.json
python3 -B "$e01" --tie-sensitivity

# E01b: verify the playoff-free selection-day replay.
python3 -B maxprep/research/scheduling-2027/experiments/validate_freeman_selection_2026.py \
  --check maxprep/research/scheduling-2027/results/e01b-2026-12-10-selection.json

# E02a: verify the Cyprus local region-swap replay.
python3 -B maxprep/research/scheduling-2027/experiments/replay_cyprus_realignment.py \
  --check maxprep/research/scheduling-2027/results/e02a-2026-12-10-cyprus-realignment.json

# E02b: verify Brighton's draft Region 5 vs. Region 6 baseline replay.
python3 -B maxprep/research/scheduling-2027/experiments/replay_brighton_region_baseline.py \
  --check maxprep/research/scheduling-2027/results/e02b-2026-12-11-brighton-region-baseline.json
```

The replay uses local files only, no random draws, no cloud services, and no credentials. For a new run, print to stdout or pass `--out` with a fresh result path. Keep dated data and outputs; never replace an older observation or experiment with a later estimate.
