# Brighton Shot Tracker — Quadrants App How-To (for Ryan)

**Audience:** Coach Ryan (and staff building the 2027 non-region schedule)  
**Device:** iPhone, held **portrait** (the UI is designed for ~390×844)  
**Where:** Shot Tracker → staff PIN → **Prep → Quadrants**  
**Companion docs:** [Coaching brief](RYAN_2027_SCHEDULING_BRIEF.md) · [PDF / data pack](RYAN_2027_PDF_SPEC_AND_DATA.md)

This guide is written so you can paste screenshots next to each section when building a how-to for Ryan. Screenshot suggestions are marked **[Screenshot]**.

---

## 1. What this tool is (and isn’t)

### What it is

An interactive **2027 non-region booking planner** inside Brighton’s Shot Tracker. It helps you:

1. See every Utah school on a chart of **rating help** vs **program predictability**.
2. Read a short **5-character code** that grades fit, rating impact, win chance, upset risk, and class.
3. Build a candidate **7-game non-region slate**, enter predicted margins, and run **Calc Impact**.
4. Compare that slate to **last year’s actual 2026 preseason** on the **same assumptions**.

### What it is not

- Not a travel / rest / development decision-maker. Those are coaching calls.
- Not a guarantee of final UHSAA seeds. It uses the MaxPreps/Freeman rating model we validated against 2026 selection.
- Not a substitute for the locked **Region 5** schedule. Region games are already “paid for.”
- Not final until UHSAA’s **Dec. 17** alignment is locked (current data uses the **Dec. 9 draft**).

### Coaching priorities (already agreed)

1. **Development & winning culture** — winnable games, attacking reps, meaningful minutes.  
2. **Regular-season 6A seeding** at the UHSAA selection cutoff.  
3. **Postseason prep** across the whole season (Olympus ×2 and Park City ×2 already give real tests in region).

**Schedule budget:** **17 games** = **10 Region 5** + **7 non-region**. An 8th non-region game usually adds almost nothing and can hurt if it’s a weak booking. Protect rest.

---

## 2. How to open the app

1. Open the Brighton Shot Tracker site (phone browser or home-screen bookmark).
2. If prompted, enter the **staff PIN** (writes / Calc Impact are PIN-gated).
3. Tap the menu / navigate to **Prep**.
4. Tap the **Quadrants** tab among Prep tabs (Opponent Prep · Scenarios · Explore · **Quadrants**).

**[Screenshot]** Prep header with **Quadrants** selected.

At the bottom of Quadrants you’ll see a floating panel bar:

**Chart · List · Compare · Slate · 2026 · FAQ**

**[Screenshot]** Bottom panel bar.

---

## 3. The big picture: Region spine + non-region slate

Brighton’s 2027 season is modeled as:

| Block | Games | Notes |
|---|---|---|
| **Region 5** | 10 | Alta, Hillcrest, Olympus, Park City, Skyline — **×2 each**. Locked. Shown as hollow diamonds on the chart. |
| **Non-region (preseason-style)** | **7** | What you’re building in **Slate**. |

When you tap **Calc Impact**, the app does **not** add your 7 games onto last year’s finished MaxPreps rating (that old “16.88” number was misleading).

Instead it uses a fixed spine:

> **Assume Brighton goes 8–2 in Region 5**  
> (wins by **+2**, losses by **−1** to **Olympus** and **Alta**),  
> **then** add your proposed 7 non-region results.

That same spine is used for **last year’s 5-game preseason**, so you can compare **this slate vs 2026** fairly (total Δ and Δ per game).

**[Screenshot]** Slate result strip showing “On 2027 Region 5 (8–2)” with before → after, Δ This slate, Δ 2026 pre.

---

## 4. Chart tab — the quadrant map

### Axes (coach language)

- **Left → right:** “Rating help if we book them.” Right of the dashed line = useful lift for seeding.  
- **Bottom → top:** “More predictable.” Higher = steadier program year to year (2023–2026).

### Four colors

| Color | Name | Meaning | When to use |
|---|---|---|---|
| **Green** | **Leaders** | High rating lift **and** dependable | Primary non-region targets |
| **Amber** | **High-Var** | Strong lift, boom/bust program | OK if you accept volatility |
| **Blue** | **Steady Dev** | Safe win, little rating help | 1–2 early confidence games — don’t stack |
| **Red** | **Avoid** | Rating drag or painful stretch risk | Generally skip for non-region |

**[Screenshot]** Full Chart panel with all four colored regions labeled.

### Marker shapes

| Shape | Meaning |
|---|---|
| ▲ Triangle | 2027 Draft **6A** (likely playoff pool) |
| ■ Square | 2027 Draft **5A** |
| ● Circle | 2027 Draft **4A** (and lower) |
| ◇ Hollow diamond | Already in Brighton’s **Draft Region 5** — not a free non-region date |

**[Screenshot]** Chart caption / legend: schools · shapes · Region 5 diamonds.

### Interacting with the chart

1. Tap a school’s marker.  
2. The **team card** opens under the chart (stays on Chart — it does not jump you to List).  
3. Tap empty chart space / clear selection as needed; empty outline says “No school selected.”

**[Screenshot]** Chart with one school selected + team card below.

---

## 5. Sticky filters (work on Chart + List)

Filters stay at the top while you switch panels (except **2026** and **FAQ**, which hide them).

### Code dials (five)

Tap a dial to open checkboxes for that code position. Empty = allow any. Multi-select is allowed (e.g. Tier **1+2+3** and Class **5+4**).

| Dial | What it filters | Grades (best → worst) |
|---|---|---|
| **Tier** | Overall fit for our schedule | **1–9** (1 preferred, 9 avoid) |
| **Impact** | Rating lift from a strong win | **A–F** |
| **Win%** | Chance we beat them | **A–F** |
| **Risk** | Upset cost if we lose | **A–F** |
| **Class** | 2027 UHSAA class | **6 / 5 / 4 / 3 / 2 / 1** |

**Clear** resets all dials.

**[Screenshot]** Dial row with one dial open (checkboxes).  
**[Screenshot]** Filters set to Leaders / Tier 1–3 example.

### Quadrant + shortcut chips

- **All · Leaders · High-Var · Steady · Avoid** — color / quadrant filters.  
- Shortcuts such as **Top 30**, **Leads**, **+ Reg 5** — quick cuts for outreach lists or region context.

Chart and List both respect dials + chips together.

---

## 6. Reading a school card (detail)

When a school is selected you’ll typically see:

- **Name + 5-character code** (color-coded by quadrant)  
- **Quadrant badge** (Leaders / High-Var / Steady Dev / Avoid)  
- Key numbers (forecast, win %, expected lift, distance, etc.)  
- **Code tiles** — one tile per code letter with a plain-English gloss  
- Actions: **+ Compare**, **+ Slate** (on list rows / cards)

**[Screenshot]** Full team card with five code tiles visible.

### Distance

Straight-line miles from Brighton High. A **≈** means town-center fallback. Drive times are longer — especially mountain routes. Always sanity-check travel separately.

---

## 7. The 5-character code (deep dive)

Example: **`1BAB5`**

| Position | Letter/Digit | Name | Meaning in this example |
|---|---|---|---|
| 1 | **1** | **Tier** | Preferred Scheduling Target |
| 2 | **B** | **Rating Impact** | Solid lift from a 4-goal win |
| 3 | **A** | **Winnability** | Very high win odds (≥ 95%) |
| 4 | **B** | **Risk** | Low upset cost |
| 5 | **5** | **Class** | 2027 Draft **5A** (tag only — not a grade) |

### Position 1 — Fit tier (1–9)

Assigned by the first rule that fits (checked 1 → 9):

| Tier | Name | Rough rule of thumb |
|---|---|---|
| **1** | Preferred Scheduling Target | High win odds + strong expected lift + low downside |
| **2** | Aggressive Sweet Spot | Still strong lift; slightly more risk than Tier 1 |
| **3** | Confidence & Development | Near-certain win with modest but positive lift |
| **4** | Productive Competitive Test | Winnable test that still helps rating |
| **5** | Rating-Neutral Developmental | Easy win; little seeding help |
| **6** | Challenging Competitive Test | Real game; lift may be thin |
| **7** | Elite Stretch / Competitive Risk | Harder matchup that didn’t fit 1–6 |
| **8** | Moderate Rating Sacrifice | Booking tends to cost rating even when we win |
| **9** | Avoid Scheduling | Trap / drag — skip for non-region |

### Position 2 — Rating Impact (A–F)

Graded mainly on a **4-goal win** (the scorer caps margin at 4). The Impact tile also shows **win-by-1** and **loss** effects.

| Grade | Approx. 4-goal-win lift |
|---|---|
| A | ≥ +0.55 |
| B | ≥ +0.30 |
| C | ≥ +0.10 |
| D | ≥ −0.05 |
| E | ≥ −0.25 |
| F | worse than −0.25 |

**Coach takeaway:** An 8–0 vs a weak team can still be **Impact D/F**. Scoreline ≠ seeding help.

### Position 3 — Winnability (A–F)

| Grade | Win odds |
|---|---|
| A | ≥ 95% |
| B | ≥ 85% |
| C | ≥ 70% |
| D | ≥ 55% |
| E | ≥ 40% |
| F | under 40% |

### Position 4 — Risk / upset cost (A–F)

**Lose chance × rating points we’d drop if we lose.**  
Example: 5% lose × 1.75 hit ≈ **0.08** → roughly Risk **B**.

| Grade | Upset cost |
|---|---|
| A | ≤ 0.05 |
| B | ≤ 0.15 |
| C | ≤ 0.35 |
| D | ≤ 0.65 |
| E | ≤ 1.00 |
| F | above 1.00 |

### Position 5 — Class

Filter tag only: **6**=6A, **5**=5A, **4**=4A, etc. Does not change the “score” of the code.

**[Screenshot]** FAQ / code key table (or a card with `1BAB5` tiles annotated).

---

## 8. List tab

Use List when you want to scroll, search, and queue-add.

1. Open **List**.  
2. Optional: search by school / region / code.  
3. Sort by: Top 30 rank · Expected lift · Steadiest · Win % · 2027 forecast · Closest · A–Z.  
4. On each row: **+ Compare** and **+ Slate**.

**[Screenshot]** List with a few rows showing codes, + Compare / + Slate chips.

**Tip:** Filter to Leaders + Class 5/4 first, then sort by Top 30 or Expected lift for outreach order.

---

## 9. Compare tab

Side-by-side for up to **4** schools.

1. From List or a card, tap **+ Compare** (or use compare mode on the list).  
2. Open the **Compare** panel.  
3. Best value in each metric row is highlighted (higher win odds / lift / forecast / robustness; lower downside / RMS / distance).

**[Screenshot]** Compare panel with 2–3 schools.

Clear compares when you’re done so the set doesn’t linger mentally as “finalists.”

---

## 10. Slate tab — build and score a 7-game slate

This is the main booking tool.

### Build the slate

1. Open **Slate**.  
2. Fill **7 different** opponents (dropdowns), **or** tap **Fill Top 7** for the current recommended Top 7.  
3. Set each **Margin**:  
   - `+2` = we win by 2  
   - `−2` = we lose by 2  
   - Default is often `+2` — change it if you expect a grind or a blowout.  
4. Tap **Calc Impact** (needs staff session / PIN path working).

**[Screenshot]** Empty / partially filled slate table.  
**[Screenshot]** Full 7 with margins before Calc Impact.

### Read the result

**Headline** — e.g. “Big rating lift (+X.XX) from this preseason slate.”

**Stat strip:**

| Field | Meaning |
|---|---|
| **Slate W–L** | Wins–losses from your entered margins |
| **On 2027 Region 5 (8–2)** | Rating **before → after** on the region spine + your slate |
| **Δ This slate** | Total rating change from the 7 games; also shows **/game** |
| **Δ 2026 pre** | Same spine + last year’s 5 preseason results; also **/game** |

**2026 comparison blurb** — whether this slate is better/behind last year’s preseason on total and per-game.

**Game-by-game impact table:**

| Column | Meaning |
|---|---|
| **#** | Slot order |
| **Result** | Opponent, score label, code tiles |
| **Marg** | Your predicted margin |
| **Δ** | Leave-one-out impact: *how much this game is worth inside this slate* |

**[Screenshot]** Full Calc Impact result with strip + game-by-game Marg/Δ.  
**[Screenshot]** Close-up of one row: high Δ vs low/negative Δ.

### How to interpret Δ

- **Positive Δ** on a game = removing that game would make the slate worse (it’s helping).  
- **Near-zero / negative Δ** = that booking isn’t pulling its weight (or is a trap), even if the scoreline looks good.  
- Compare **Δ This slate** and **/game** to **Δ 2026 pre** — beating last year on **/game** matters when 7 ≠ 5.

### Important scorer note

The Freeman engine **caps margin at 4 goals**.  
`+8` and `+4` are almost the same for rating. Don’t chase inflated margins for the model’s sake — chase the right opponent.

### Clear / refill

- **Clear** empties the slate.  
- **Fill Top 7** reloads from the current Top 30–style recommendation (respects that you’re building non-6A / non-Region-5 targets in the research pack).

---

## 11. 2026 tab — last year’s preseason, today’s codes

Opens a summary of Brighton’s **actual 2026 Fall preseason** (5 non-region games):

1. Orem  
2. Cedar  
3. Hillcrest  
4. Cyprus  
5. Morgan  

For each game you’ll see:

- Date, venue, score, margin  
- **Today’s 2027 code** + tiles (how that opponent grades *now*)  
- A short coach note (e.g. Cyprus = trap win; Cedar = strong booking)

Also shows the historical contribution of those 5 games on last year’s finished graph (context), but for slate shopping the important compare is the **same-spine** compare under **Slate → Calc Impact**.

**[Screenshot]** 2026 tab header + first two games with codes.  
**[Screenshot]** Cyprus / Avoid example as a teaching point.

---

## 12. FAQ tab

In-app definitions and methodology. Searchable. Expand/collapse.

Useful topics for Ryan:

- What the 4 quadrants mean  
- How to read the 5-character code  
- How dials work  
- How tiers 1–9 are assigned  
- Expected rating return E[Δr]  
- Stability / RMS  
- Marker shapes  
- Distance  
- Compare  
- Why 17 games instead of 18  
- Whether 2027 classes are final (Dec. 17)

**[Screenshot]** FAQ list with search box.

---

## 13. Recommended workflow (step by step)

### A. Scout targets (10–15 minutes)

1. Open **Chart**.  
2. Set dials: **Tier 1–3** (optionally add 4), **Class 5+4** (add 6 only if you want a 6A look).  
3. Chip: **Leaders**.  
4. Tap schools in the green zone; read tiles + distance.  
5. **+ Slate** keepers; **+ Compare** when choosing between two similar Leaders.

### B. Stress-check the short list

1. Open **Compare** for finalists.  
2. Prefer higher lift + steadier RMS + acceptable travel.  
3. Peek **List → sort Steadiest** if you want rock-solid programs.

### C. Build the slate

1. Open **Slate**.  
2. Confirm 7 unique opponents.  
3. Set **honest** margins (don’t enter +4 on every game unless you believe it).  
4. **Calc Impact**.

### D. Judge the slate

Ask:

1. Is **Δ This slate** clearly positive?  
2. Does it beat **Δ 2026 pre** on **total** and/or **/game**?  
3. Are any game-row **Δ** values near zero or negative? Swap those first.  
4. Did I stack too many Steady Dev / Tier 5 “easy” games?  
5. Did I accidentally include Region 5 (◇) or a Tier 8–9 Avoid?

### E. Cross-check history

1. Open **2026**.  
2. Remember: last year’s Cyprus 8–0 still grades poorly on today’s codes — scoreboard ≠ seeding.  
3. Cedar / Morgan-style productive wins are the pattern to repeat.

### F. Lock coaching judgment

After the model looks good, still check:

- Travel / overnight / school days  
- Rest vs region weeks  
- Development minutes vs seeding  
- Whether you want one harder “prep” game even if Δ is smaller  

---

## 14. Two example mindsets (for screenshots + teaching)

### Good pattern

- Mostly **Leaders** / Tier **1–3**  
- Mix of local 4A/5A + one southern trip pair if travel works  
- Calc Impact: solid positive Δ, competitive with or better than 2026 **/game**  
- Few or no Avoid / Tier 8–9 rows  

**[Screenshot]** A “good” slate Calc Impact result.

### Trap pattern

- Several weak blowout opponents (old Cyprus / Orem style)  
- Big scorelines, **Impact D–F**, Tier **8–9**  
- Calc Impact: flat or behind 2026; some game Δ near zero/negative  

**[Screenshot]** A “trap” slate or the 2026 Cyprus card.

---

## 15. Live leads & outreach context (from the research brief)

These are starting points from the Dec. 11 coaching brief — always re-check codes in the app (numbers move as forecasts update):

**Strong / priority style bookings (examples):** Cedar, Crimson Cliffs (as asymmetric win), Desert Hills (trip pair), West Field, East, Mountain View, Wasatch, Uintah, Sky View…

**Good developmental:** Highland (safe, rating-neutral — don’t stack three of these).

**Wait / sensitive:** Bountiful (coin-flip depending on reload).

**Avoid pattern:** Cyprus-style bookings (even after realignment, codes can stay Avoid).

Full narrative shortlist: see [RYAN_2027_SCHEDULING_BRIEF.md](RYAN_2027_SCHEDULING_BRIEF.md).

---

## 16. Common questions

**Q: Why isn’t the starting rating our current MaxPreps number?**  
A: Because we’re planning **2027**. Stacking a future slate on a finished 2026 season mixes years. The app uses a fixed **Region 5 8–2** spine so every slate is judged the same way.

**Q: Why compare to 2026 if that was only 5 games?**  
A: Same spine for both. Use **total Δ** and especially **Δ/game** so 5 vs 7 stays fair.

**Q: Why does an 8–0 still look weak on Impact?**  
A: Margin is capped at 4, and a weak opponent doesn’t move seeding much. The model is telling you the booking is soft, not that the kids didn’t play well.

**Q: Can I book a 6A school non-region?**  
A: You can. The chart marks them ▲. Prefer avoiding likely playoff opponents in non-region when practical; region already gives Olympus/Park City tests.

**Q: Are classes final?**  
A: **Not until UHSAA Dec. 17.** Re-open Quadrants after that and re-check anything near a class/region boundary (Maple Mountain, Olympus, Skyline, Brighton in 6A, etc.).

**Q: Does Calc Impact change real MaxPreps?**  
A: No. It’s a what-if on our copy of the rating engine for planning only.

---

## 17. Screenshot checklist (for the ChatGPT / handout doc)

Use this order when assembling Ryan’s illustrated guide:

1. Prep → **Quadrants** selected  
2. Bottom panels: Chart / List / Compare / Slate / 2026 / FAQ  
3. Full **Chart** with quadrant colors + legend  
4. Filters: dials + Leaders chip  
5. Selected school **team card** with code tiles  
6. **List** rows with + Compare / + Slate  
7. **Compare** side-by-side  
8. **Slate** filled with 7 opponents + margins  
9. **Calc Impact** result strip (Region 5 spine, Δ this / Δ 2026, /game)  
10. Game-by-game **Marg + Δ** table  
11. **2026** tab (Cedar good vs Cyprus trap)  
12. **FAQ** code key  

---

## 18. One-page cheat sheet (print / pin)

1. **Prep → Quadrants** (phone, portrait).  
2. Chart: hunt **green Leaders**; ignore hollow ◇ Region 5 as free dates.  
3. Read the **code**: want Tier **1–3**, Impact **A–C**, Win **A–B**, Risk **A–C**; Class as a filter.  
4. Build **7** non-region games on **Slate**; enter honest margins.  
5. **Calc Impact** on the **Region 5 8–2** spine.  
6. Beat **2026 pre** on Δ and/or Δ/game; fix low-Δ rows.  
7. Don’t chase 8–0s vs soft teams. Cap is 4.  
8. Recheck after **Dec. 17**. Trust coaching for rest, travel, and culture.

---

*Generated for Brighton varsity scheduling · Quadrants module in Shot Tracker · Data: 2023–2026 MaxPreps shrunk forecasts + UHSAA Dec. 9 draft alignment (pending Dec. 17).*
