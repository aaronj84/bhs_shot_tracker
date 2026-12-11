# Brighton Girls Soccer — 2027 Non-Region Scheduling Technical Spec & PDF Data Pack

*Use this document directly with ChatGPT or Cursor to design/render any custom PDF or presentation for Coach Ryan. Every number is verified against offline reproducible replays (`E01–E04`) as of Dec. 11, 2026.*

## 1. Methodology Summary (Technical Overview)

- **Coaching Priorities (Confirmed by Ryan, Dec. 10):** (1) **Development & winning culture** (winnable games, attacking reps, meaningful minutes, no chasing inflated margins) > (2) **Regular-season 6A seeding** at the UHSAA selection cutoff (zero state playoff games) > (3) **Postseason preparation** across the full season (counting Olympus ×2 and Park City ×2 in Region 5; prefer avoiding likely 6A playoff opponents in non-region, not a hard ban).
- **Schedule Budget:** 17 total games with rest built in = **10 Draft Region 5 games** (Alta, Hillcrest, Olympus, Park City, Skyline ×2) + **7 non-region games** (optional 8th only if clearly justified without sacrificing rest).
- **Rating Scorer (Frozen October Freeman, commit `51254fd`):** Ridge-regularized least squares (`ridge = 1.0`, margin cap `4.0`, win/loss bonus `±10.0`, PK margin `1.0`, direct home advantage `0.0`, affine scale `1.366 * raw + 0.238`). Validated on the recovered **2026 UHSAA selection-day tables (`112/112` records matched, `945` rated regular-season games, `0` playoffs)**: `0.078` MAE in 6A (`18/18` exact 6A seed order reproduced), `0.122` MAE in 5A.
- **Multi-Year Panel & Out-of-Sample Backtest (E03):** Archived 2023 (`107` teams), 2024 (`108`), 2025 (`112`), and 2026 (`113` final + `112` UHSAA selection) statewide MaxPreps rankings joined by exact `school_id` UUID. Aligned 2023–2025 final ratings onto the pre-playoff selection scale (`slope = 0.8125`, `intercept = 0.0773`) to strip post-playoff inflation. Recency-weighted multi-year shrinkage (`50/25/15/10%` across 4 yrs, shrunk toward statewide mean) beat 1-year persistence on every holdout:
  - **2025 Final OOS (`n=107`):** MAE `5.392` vs. `5.885` persistence (RMSE `6.793` vs. `7.321`).
  - **2026 Final OOS (`n=106`):** MAE `4.481` vs. `4.903` persistence (RMSE `5.477` vs. `6.089`).
  - **2026 Pre-Playoff Selection OOS (`n=106`, actual target):** MAE **`4.382`** vs. `5.270` persistence (RMSE **`5.433`** vs. `6.595`).
- **Honest Note on Program Stability:** 3-year YoY RMS volatility modestly correlates with next-year error (`r = +0.12`, low-vol MAE `4.34` vs. high-vol `4.43`). Stability is a genuine booking-confidence differentiator, not a guarantee against graduation swings (`±4.5–6.0` rating pts remains realistic in high school soccer).
- **2027 Draft Classifications (E04):** Parsed directly from the official UHSAA Dec. 9 BOT Second-Consideration alignment PDF (`112/112` soccer teams matched; pending Dec. 17 finalization). **21 teams in 2027 Draft 6A** — Brighton, Olympus, Skyline (Region 5), and **Maple Mountain** (Region 3) move UP from 5A to 6A; Salt Lake Academy drops 6A to 2A. Crimson Cliffs, Desert Hills, Green Canyon, Park City, Ridgeline, and Timpanogos move UP 4A to 5A.
- **5-Character Opponent Shorthand Code (`[Tier][Big-Win][Win%][Downside][Class]`):**
  - Char 1 (`1–9`): Overall fit tier (`1` Preferred, `2` Aggressive Sweet Spot, `3` Confidence & Dev, `4` Productive Test, `5` Rating-Neutral Dev, `6` Challenging Test, `7` Elite Stretch, `8` Moderate Sacrifice, `9` Avoid).
  - Char 2 (`A–F`): Big-win (`+4` cap) rating delta.
  - Char 3 (`A–F`): Calibrated 2027 win probability (`A >= 95%`, `B >= 85%`, `C >= 70%`, `D >= 55%`, `E >= 40%`, `F < 40%`).
  - Char 4 (`A–F`): Downside loss risk `P(loss) × |Δr_loss|` (`A <= 0.05` safest).
  - Char 5 (`6–1`): **2027 Draft Classification** (zero weight in score; pure filter tag to avoid 6A playoff opponents).
- **Full-Schedule Portfolio Simulation (`N = 5,000` frozen-Freeman seasons, Common Random Numbers):** Portfolios A & B (`Highland, Cedar, Crimson Cliffs, Desert Hills` + 3 steady Leaders) tie at **`18.18–18.21` rating, `#3.43–#3.44` expected 6A seed, `76.8%` Top-4 QF Home odds, `14.3–14.5` wins, zero non-region 6A opponents** — beating the Cyprus/Trap control by **`+1.01` pts (`+11.1%` Top-4 odds)** and beating the heavy battle-tested slate (`Bountiful + Green Canyon + Riverton`) on **both** wins (`+0.53`) and seeding (`+0.27` pts). Adding an 8th game yields only `+0.03 to +0.05` pts even for a Tier 1/Idaho opponent while Cyprus costs `−0.43` pts (`−4.4%` Top-4 odds), proving Ryan's **17-game rest target is optimal**.

## 2. Conceptual 2D Quadrants (Magic Quadrant Framework)

- **X-Axis:** Expected 2027 Rating Return `E[Δr]` (rating points added to Brighton per game; vertical divider at **`+0.15` pts**).
- **Y-Axis:** Program Stability = 2023–2026 Year-over-Year Rating Volatility RMS (inverted so **steadier / lower RMS is higher**; horizontal divider at **`6.0` RMS**).

| Quadrant | X (`E[Δr]`) | Y (YoY RMS) | Coaching Role | Examples |
|---|---|---|---|---|
| **Top-Right: Leaders** | `>= +0.15` | `<= 6.0` (Steady) | **Primary outreach targets.** Strong seeding return + dependable program. | West Field, East, Uintah, Mountain View, Wasatch, Sky View, Cedar, Ridgeline, Crimson Cliffs, Timpanogos, Timpview |
| **Bottom-Right: High-Variance Bets** | `>= +0.15` | `> 6.0` (Volatile) | **Secondary / selective.** High upside, wide YoY swings. | Desert Hills, Box Elder, Pleasant Grove, Springville, Spanish Fork, Mountain Crest, Snow Canyon |
| **Top-Left: Steady Dev / Low Lift** | `< +0.15` | `<= 6.0` (Steady) | **Confidence & minutes (max 1–2).** Near-certain wins, near-zero rating lift. | Highland, Dixie, Orem |
| **Bottom-Left: Avoid / Traps** | `< +0.15` | `> 6.0` (Volatile) | **Avoid.** Rating drag (e.g., Cyprus) or high-downside 6A stretch. | Cyprus (`-0.289`), Kearns, Lone Peak (6A) |

## 3. Top 30 Recommended Non-Region Opponents (Non-6A, Non-Region 5)

| # | Team | 2027 Class & Region | Code | Quadrant | 2027 Fcst | 23–26 History (Sel Scale) | Stab (RMS) | Win% | E[Δr] | Rob | Why |
|---:|---|---|---|---|---:|---|---|---:|---:|---:|---|
| 1 | **West Field** | 5A (Region 4) | `1BAB5` | Leaders | 6.48 | 24:+6.5 / 25:+7.8 / 26:+6.6 | A (1.23) | 95% | +0.332 | 4/4 | Flagship 5A Leader: ultra-consistent 4-yr profile (Stab A, RMS 1.23), 95% win, +0.332 EV, 4/4 Brighton stress-test robust. |
| 2 | **East** | 4A (Region 8) | `1ABB4` | Leaders | 9.23 | 23:+6.2 / 24:+5.9 / 25:+9.2 / 26:+12.5 | B (2.68) | 90% | +0.370 | 3/4 | Local SLC 4A Leader: high rating lift (+0.370 EV) with 90% win odds and strong 4-yr stability (Stab B, RMS 2.68). |
| 3 | **Uintah** | 4A (Region 10) | `1BAB4` | Leaders | 6.21 | 23:+3.1 / 24:+6.1 / 25:+7.7 / 26:+7.0 | A (1.99) | 96% | +0.320 | 4/4 | Rock-solid 4A Leader (Stab A, RMS 1.99): 96% win, +0.320 EV, 4/4 robust. Best as a Brighton home game to avoid Vernal drive. |
| 4 | **Manti** | 3A (Region 14) | `1ABB3` | Leaders | 7.66 | 23:+2.5 / 24:+3.5 / 25:+4.2 / 26:+12.9 | D (5.08) | 94% | +0.375 | 3/4 | Top 3A powerhouse (+0.375 EV, 94% win, 3/4 robust), though 3A classification & Sanpete travel make it a lower practical priority. |
| 5 | **Box Elder** | 5A (Region 4) | `1ABB5` | High-Variance Bets | 7.48 | 23:+3.2 / 24:-1.2 / 25:+8.2 / 26:+11.8 | E (6.33) | 94% | +0.359 | 4/4 | High-EV 5A Tier 1 (+0.359 EV, 94% win, 4/4 robust), but higher year-to-year swing (Stab E, RMS 6.33). |
| 6 | **Bonneville** | 4A (Region 7) | `1AAB4` | Leaders | 6.62 | 23:-3.1 / 24:+4.0 / 25:+6.2 / 26:+10.5 | D (4.99) | 95% | +0.337 | 4/4 | Northern 4A Tier 1 (drops from 5A): +0.337 EV, 95% win, 4/4 robust; moderate volatility (Stab D, RMS 4.99). |
| 7 | **Timpanogos** | 5A (Region 6) | `1ABB5` | Leaders | 7.64 | 23:+11.3 / 24:+12.4 / 25:+4.5 / 26:+8.2 | D (5.07) | 94% | +0.359 | 3/4 | Nearby 5A (up from 4A) Tier 1 target: +0.359 EV, 94% win, 3/4 robust, moderate stability (Stab D). |
| 8 | **Pleasant Grove** | 5A (Region 6) | `1ABB5` | High-Variance Bets | 8.04 | 23:+4.2 / 24:+10.6 / 25:+4.5 / 26:+11.1 | E (6.32) | 93% | +0.371 | 3/4 | Nearby Utah County 5A Tier 1 (+0.371 EV, 93% win, 4/4 robust), though program fluctuates (Stab E, RMS 6.32). |
| 9 | **Springville** | 5A (Region 6) | `1ABB5` | High-Variance Bets | 8.45 | 23:+10.9 / 24:+4.2 / 25:+13.2 / 26:+8.3 | E (7.14) | 92% | +0.379 | 3/4 | Utah County 5A Tier 1 (+0.379 EV, 92% win), strong upside but volatile 4-yr curve (Stab E, RMS 7.14). |
| 10 | **Mountain View** | 4A (Region 10) | `2ABC4` | Leaders | 10.60 | 23:+10.1 / 24:+8.4 / 25:+10.7 / 26:+13.3 | B (2.22) | 87% | +0.388 | 2/4 | Nearby Utah County 4A power (Stab B, RMS 2.22): top-tier +0.388 EV with 87% win odds; sharpens prep without 6A exposure. |
| 11 | **Sky View** | 4A (Region 7) | `1BAB4` | Leaders | 4.71 | 23:+5.7 / 24:+4.5 / 25:+6.6 / 26:+4.1 | A (2.03) | 97% | +0.274 | 4/4 | Cache Valley 4A Leader (Stab A, RMS 2.03): 97% win floor, +0.274 EV, 4/4 stress-test robust. |
| 12 | **Cedar** | 4A (Region 11) | `1BAB4` | Leaders | 5.27 | 23:+0.8 / 24:+3.2 / 25:+7.0 / 26:+6.6 | B (2.58) | 96% | +0.274 | 4/4 | Ryan's Southern Utah anchor (Stab B, RMS 2.58): 96% win, +0.274 EV, 4/4 robust — ideal centerpiece for a 2-game Cedar City trip. |
| 13 | **Wasatch** | 4A (Region 10) | `2ABC4` | Leaders | 10.53 | 23:+11.6 / 24:+10.7 / 25:+8.7 / 26:+13.2 | B (2.84) | 87% | +0.386 | 2/4 | Nearby Heber 4A Leader (Stab B, RMS 2.84): +0.386 EV, 87% win odds, consistent program with easy Wasatch Back access. |
| 14 | **Stansbury** | 4A (Region 9) | `1BAB4` | Leaders | 5.86 | 23:+10.8 / 24:+2.7 / 25:+8.0 / 26:+5.5 | D (5.78) | 96% | +0.317 | 4/4 | 4A Tier 1 (Region 9): +0.317 EV, 96% win, 4/4 robust; manageable Tooele Valley drive, moderate stability (Stab D). |
| 15 | **Judge Memorial Catholic** | 3A (Region 13) | `1BBB3` | High-Variance Bets | 6.63 | 23:-1.1 / 24:+9.8 / 25:+6.4 / 26:+8.3 | E (6.72) | 95% | +0.321 | 4/4 | Local SLC 3A (drops from 4A) Tier 1 (+0.321 EV, 95% win, 4/4 robust) — convenient local option despite Stab E volatility. |
| 16 | **Carbon** | 3A (Region 14) | `1BAB3` | Leaders | 4.94 | 23:-1.0 / 24:-2.7 / 25:+7.2 / 26:+7.8 | D (5.75) | 97% | +0.285 | 4/4 | 3A Tier 1 (+0.285 EV, 97% win, 4/4 robust), moderate stability (Stab D); Price travel limits practicality unless neutral/home. |
| 17 | **Timpview** | 5A (Region 6) | `2ABC5` | Leaders | 9.37 | 23:+10.4 / 24:+4.7 / 25:+11.9 / 26:+11.0 | D (5.28) | 90% | +0.383 | 2/4 | Forgiving 5A backup (Region 6): stays Tier 1-3 (+0.21 to +0.38 EV, 84-98% win) even if Ryan's downside scenario hits (-6 pts). |
| 18 | **Spanish Fork** | 5A (Region 6) | `1BAB5` | High-Variance Bets | 5.82 | 23:+6.0 / 24:+1.6 / 25:+12.3 / 26:+4.6 | F (8.03) | 96% | +0.310 | 4/4 | Utah County 5A Tier 1 (+0.310 EV, 96% win, 4/4 robust), sits in High-Variance Bets due to wide YoY swings (Stab F, RMS 8.03). |
| 19 | **Salem Hills** | 5A (Region 6) | `1BAB5` | Leaders | 4.25 | 23:+2.8 / 24:+1.9 / 25:+0.3 / 26:+7.6 | C (4.34) | 97% | +0.250 | 4/4 | Steady Utah County 5A Tier 1 (Stab C, RMS 4.34): 97% win floor, +0.250 EV, 4/4 robust across all Brighton scenarios. |
| 20 | **Desert Hills** | 5A (Region 11) | `2ABC5` | High-Variance Bets | 9.62 | 23:+9.4 / 24:+4.5 / 25:+15.9 / 26:+9.8 | F (8.02) | 89% | +0.389 | 2/4 | Top Cedar-trip St. George partner (5A, up from 4A): +0.389 EV, 89% win; high-variance program (Stab F, RMS 8.02). |
| 21 | **Ogden** | 3A (Region 12) | `2ABC3` | High-Variance Bets | 10.21 | 23:+12.0 / 24:+6.2 / 25:+19.6 / 26:+8.2 | F (10.68) | 88% | +0.387 | 2/4 | Strong 3A Tier 2 (+0.387 EV, 88% win), very volatile YoY (Stab F, RMS 10.68). |
| 22 | **Mountain Crest** | 4A (Region 7) | `2ABC4` | High-Variance Bets | 10.35 | 23:+11.1 / 24:+25.4 / 25:+12.9 / 26:+6.4 | F (11.58) | 87% | +0.395 | 2/4 | Huge rating EV (+0.395, 87% win) in 4A, but Utah's wildest YoY roller coaster (Stab F, RMS 11.58: +25.4 in '24 to +6.4 in '26). |
| 23 | **Ridgeline** | 5A (Region 4) | `4ACC5` | Leaders | 13.05 | 23:+14.3 / 24:+14.4 / 25:+15.4 / 26:+13.9 | A (1.01) | 77% | +0.340 | 0/4 | Utah's steadiest 5A test (Stab A, RMS 1.01, up from 4A): +0.340 EV, 77% win — clean postseason-prep rep with zero 6A overlap. |
| 24 | **Crimson Cliffs** | 5A (Region 11) | `4ACC5` | Leaders | 12.72 | 23:+9.3 / 24:+7.1 / 25:+14.5 / 26:+16.8 | D (4.60) | 79% | +0.347 | 1/4 | Ryan's early-season lead (5A, up from 4A): already +0.347 EV (79% win) at baseline, and jumps to Tier 1-2 if they regress 3-6 pts. |
| 25 | **Viewmont** | 5A (Region 1) | `3BAA5` | Leaders | 4.31 | 23:-1.8 / 24:+2.1 / 25:+3.0 / 26:+7.2 | C (3.37) | 97% | +0.233 | 4/4 | Former Region 6 neighbor (5A, Stab C, RMS 3.37): 97% win floor, +0.233 EV, 4/4 robust — easy Davis County developmental win. |
| 26 | **Canyon View** | 3A (Region 15) | `3BAA3` | Leaders | 3.11 | 23:+5.5 / 24:+1.0 / 25:-1.7 / 26:+5.7 | D (5.25) | 98% | +0.208 | 4/4 | Cedar City 3A confidence win (98% win, +0.208 EV, 4/4 robust) — easy secondary option if pairing a second Cedar City game. |
| 27 | **Snow Canyon** | 4A (Region 11) | `4ACC4` | High-Variance Bets | 12.86 | 23:+8.2 / 24:+12.2 / 25:+23.1 / 26:+11.5 | F (9.49) | 78% | +0.341 | 1/4 | Tougher St. George trip alternate (4A): +0.341 EV, 78% win — strong test if Desert Hills isn't available, volatile (Stab F). |
| 28 | **Morgan** | 4A (Region 7) | `3BAA4` | High-Variance Bets | 4.39 | 23:+6.0 / 24:+12.0 / 25:-1.9 / 26:+5.3 | F (9.64) | 97% | +0.243 | 4/4 | 4A (up from 3A) confidence builder (97% win, +0.243 EV, 4/4 robust), familiar 2026 opponent; high historical swing (Stab F). |
| 29 | **Waterford** | 2A (Region 17) | `3BAA2` | High-Variance Bets | 3.87 | 23:+3.3 / 24:+1.5 / 25:+13.3 / 26:+0.2 | F (10.26) | 98% | +0.239 | 4/4 | Local Sandy 2A Tier 3 (98% win, +0.239 EV, 4/4 robust) — ultra-local confidence game, high YoY variance (Stab F). |
| 30 | **Maeser Prep Academy** | 3A (Region 13) | `3CAA3` | Steady Dev / Low Lift | 1.68 | 23:-4.9 / 24:-1.3 / 25:-0.6 / 26:+4.7 | C (3.74) | 99% | +0.139 | 3/4 | Utah County 3A (up from 2A) steady confidence win (Stab C, 99% win, +0.139 EV). |

## 4. Teams Ryan Mentioned — Where They Fit & Why

| Team | Role / Mention | Quadrant & Class | 2027 Code & Fit Summary |
|---|---|---|---|
| **Cedar** | Lead — Cedar City trip anchor | Top-Right Leaders (4A) | 1BAB4 (Stab B): 96% win, +0.274 EV, 4/4 robust. Anchor of the Southern Utah trip. |
| **Crimson Cliffs** | Lead — Early-season test | Top-Right Leaders (5A) | 4ACC5 (Stab D): Multi-year shrinkage pulls 16.8 -> 12.7 (79% win, +0.347 EV). If Ryan's downside read (-3 to -6 pts) hits, jumps to Tier 1-2 (+0.34 to +0.39 EV, 89-95% win). |
| **Highland** | Lead — Intends to pursue | Top-Left Steady Dev (4A) | 5CAA4 (Stab C): 99% win, +0.082 EV. Clean developmental/confidence game; keep 1-2 like this, not 4. |
| **Desert Hills** | Lead — St. George Cedar-trip pair | Bottom-Right High-Variance (5A) | 2ABC5 (Stab F): +0.389 EV, 89% win. Huge return for a Region 11 trip partner, with higher YoY swing. |
| **Snow Canyon** | Alt — St. George Cedar-trip pair | Bottom-Right High-Variance (4A) | 4ACC4 (Stab F): +0.341 EV, 78% win. Tougher Southern Utah test if Desert Hills isn't available. |
| **Timpview** | Coaching downside scenario | Top-Right Leaders (5A) | 2ABC5 (Stab D): Stays Tier 1-3 (+0.21 to +0.38 EV, 84-98% win) across the entire -6 to +2 pt range. Forgiving backup. |
| **Bountiful** | Coaching downside scenario | Top-Right Leaders (5A, edge) | 6ADD5 (Stab D): 62% win (+0.174 EV) at baseline; drops to 49% (+0.038 EV) if they reload. Only book if confident they drop 3-6 pts. |
| **Cyprus** | 2026 example / Realignment test | Bottom-Left Avoid (5A) | 9FAA5 (Stab F): Even after moving to Region 9, forecasts -6.2 (-0.289 EV). Costs -0.43 pts as an 8th game. |
| **Hillcrest** | 2026 example -> Draft Region 5 | Locked In-Region (5A) | 8DAA5 (Stab D): Moves into Brighton's Region 5 (2 mandatory games), supplying built-in confidence/rotation minutes. |
| **Olympus & Park City** | In-region postseason prep | Locked In-Region (6A / 5A) | Olympus (6ADC6, 15.3) & Park City (4ACC5, 13.5) give Brighton 4 guaranteed high-level region prep tests. |

## 5. Detailed Top-Right Quadrant ('Leaders') — 2027 Draft 5A (Non-Region 5)

Plot axes for 5A Zoomed Top-Right chart: `X = E[Δr]` (`+0.14` to `+0.42`), `Y = YoY RMS` (`6.2` bottom to `0.4` top). Region 5 5A benchmarks (`Park City`: `EV=+0.281, RMS=5.28`; `Alta`: `EV=+0.215, RMS=3.05`) can be shown as hollow diamonds.

| Team | 2027 Region | Code | X (`E[Δr]`) | Y (`RMS`) | Stab | 2027 Fcst | Win% | Notes |
|---|---|---|---:|---:|---|---:|---:|---|
| **Timpview** | Region 6 | `2ABC5` | +0.383 | 5.28 | D | 9.37 | 90% | Forgiving 5A backup (Region 6): stays Tier 1-3 (+0.21 to +0.38 EV, 84-98% win) even if Ryan's downside scenario hits (-6 pts). |
| **Timpanogos** | Region 6 | `1ABB5` | +0.359 | 5.07 | D | 7.64 | 94% | Nearby 5A (up from 4A) Tier 1 target: +0.359 EV, 94% win, 3/4 robust, moderate stability (Stab D). |
| **Crimson Cliffs** | Region 11 | `4ACC5` | +0.347 | 4.60 | D | 12.72 | 79% | Ryan's early-season lead (5A, up from 4A): already +0.347 EV (79% win) at baseline, and jumps to Tier 1-2 if they regress 3-6 pts. |
| **Ridgeline** | Region 4 | `4ACC5` | +0.340 | 1.01 | A | 13.05 | 77% | Utah's steadiest 5A test (Stab A, RMS 1.01, up from 4A): +0.340 EV, 77% win — clean postseason-prep rep with zero 6A overlap. |
| **West Field** | Region 4 | `1BAB5` | +0.332 | 1.23 | A | 6.48 | 95% | Flagship 5A Leader: ultra-consistent 4-yr profile (Stab A, RMS 1.23), 95% win, +0.332 EV, 4/4 Brighton stress-test robust. |
| **Salem Hills** | Region 6 | `1BAB5` | +0.250 | 4.34 | C | 4.25 | 97% | Steady Utah County 5A Tier 1 (Stab C, RMS 4.34): 97% win floor, +0.250 EV, 4/4 robust across all Brighton scenarios. |
| **Viewmont** | Region 1 | `3BAA5` | +0.233 | 3.37 | C | 4.31 | 97% | Former Region 6 neighbor (5A, Stab C, RMS 3.37): 97% win floor, +0.233 EV, 4/4 robust — easy Davis County developmental win. |
| **Green Canyon** | Region 7 | `6ADD5` | +0.209 | 4.27 | C | 15.45 | 64% | 5A Leaders: 64% win, +0.209 EV, Stab C (RMS 4.27). |
| **Bountiful** | Region 1 | `6ADD5` | +0.173 | 5.19 | D | 15.67 | 62% | 5A Leaders: 62% win, +0.173 EV, Stab D (RMS 5.19). |

*5A Bottom-Right ('High-Variance Bets' just below the `6.0` RMS line):* Desert Hills (`2ABC5`, EV +0.389, RMS 8.02), Springville (`1ABB5`, EV +0.379, RMS 7.14), Pleasant Grove (`1ABB5`, EV +0.371, RMS 6.32), Box Elder (`1ABB5`, EV +0.359, RMS 6.33), Spanish Fork (`1BAB5`, EV +0.310, RMS 8.03).

## 6. Detailed Top-Right Quadrant ('Leaders') — 2027 Draft 4A

Plot axes for 4A Zoomed Top-Right chart: `X = E[Δr]` (`+0.14` to `+0.42`), `Y = YoY RMS` (`6.2` bottom to `0.4` top).

| Team | 2027 Region | Code | X (`E[Δr]`) | Y (`RMS`) | Stab | 2027 Fcst | Win% | Notes |
|---|---|---|---:|---:|---|---:|---:|---|
| **Mountain View** | Region 10 | `2ABC4` | +0.388 | 2.22 | B | 10.60 | 87% | Nearby Utah County 4A power (Stab B, RMS 2.22): top-tier +0.388 EV with 87% win odds; sharpens prep without 6A exposure. |
| **Wasatch** | Region 10 | `2ABC4` | +0.386 | 2.84 | B | 10.53 | 87% | Nearby Heber 4A Leader (Stab B, RMS 2.84): +0.386 EV, 87% win odds, consistent program with easy Wasatch Back access. |
| **East** | Region 8 | `1ABB4` | +0.370 | 2.68 | B | 9.23 | 90% | Local SLC 4A Leader: high rating lift (+0.370 EV) with 90% win odds and strong 4-yr stability (Stab B, RMS 2.68). |
| **Bonneville** | Region 7 | `1AAB4` | +0.337 | 4.99 | D | 6.62 | 95% | Northern 4A Tier 1 (drops from 5A): +0.337 EV, 95% win, 4/4 robust; moderate volatility (Stab D, RMS 4.99). |
| **Uintah** | Region 10 | `1BAB4` | +0.320 | 1.99 | A | 6.21 | 96% | Rock-solid 4A Leader (Stab A, RMS 1.99): 96% win, +0.320 EV, 4/4 robust. Best as a Brighton home game to avoid Vernal drive. |
| **Stansbury** | Region 9 | `1BAB4` | +0.317 | 5.78 | D | 5.86 | 96% | 4A Tier 1 (Region 9): +0.317 EV, 96% win, 4/4 robust; manageable Tooele Valley drive, moderate stability (Stab D). |
| **Sky View** | Region 7 | `1BAB4` | +0.274 | 2.03 | A | 4.71 | 97% | Cache Valley 4A Leader (Stab A, RMS 2.03): 97% win floor, +0.274 EV, 4/4 stress-test robust. |
| **Cedar** | Region 11 | `1BAB4` | +0.274 | 2.58 | B | 5.27 | 96% | Ryan's Southern Utah anchor (Stab B, RMS 2.58): 96% win, +0.274 EV, 4/4 robust — ideal centerpiece for a 2-game Cedar City trip. |

*4A Bottom-Right ('High-Variance Bets' just below the `6.0` RMS line):* Mountain Crest (`2ABC4`, EV +0.395, RMS 11.58), Snow Canyon (`4ACC4`, EV +0.341, RMS 9.49), Morgan (`3BAA4`, EV +0.243, RMS 9.64).

## 7. Recommended 7-Game Blueprints & 8th-Game Rule (Quick Reference)

- **Option A (Leads + Steady Leaders):** `Highland, Cedar, Crimson Cliffs, Desert Hills, West Field, Uintah, East` -> `14.5 wins / 17`, Rating `18.18`, Expected 6A Seed `#3.43`, **`76.8%` Top-4 QF Home**, `0` non-region 6A.
- **Option B (Lower-Travel Wasatch Front):** `Highland, Cedar, Crimson Cliffs, Desert Hills, East, Mountain View, Wasatch` -> `14.3 wins / 17`, Rating `18.21`, Expected 6A Seed `#3.44`, **`76.8%` Top-4 QF Home**, `0` non-region 6A.
- **8th Game Rule:** Keep 17 games for rest by default (`+0.03 to +0.05` pts max lift for an 18th game vs. `−0.43` pts penalty if Cyprus).

## 8. Suggested PDF Page Layout (If Rendering in ChatGPT / Cursor)

- **Page 1:** Executive Summary + Summarized Methodology + Conceptual 2×2 Quadrant Graphic + 5-Char Code Legend.
- **Page 2:** Teams Ryan Mentioned (Where They Fit & Why) + Coaching Sensitivity (Crimson Cliffs / Timpview / Bountiful) + Two Recommended 7-Game Blueprints.
- **Page 3:** Detailed Top-Right Quadrant Zoomed Scatter Plots + Tables for **2027 Draft 5A** (top half) and **2027 Draft 4A** (bottom half), with every team dot labeled.
- **Pages 4–5:** Top 30 Recommended Non-Region Opponents (1–15 on Page 4, 16–30 on Page 5) with tailored 'Why' notes.
