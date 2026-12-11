#!/usr/bin/env python3
"""E03: Multi-year (2023-2026) backtest, 2027 rating forecasts, program stability, and Brighton stress tests."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from score_e02d_tiers import CONFIG_FILE as E02D_CONFIG, assign_tier, compute_unrounded_opponents
from score_pass1_opponents import grade_asc, grade_desc
from validate_freeman_2026 import DATA, MAXPREP, PARAMS, SCALE, sha256

HIST_FILES = {
    2023: DATA / "mp_statewide_2023.csv",
    2024: DATA / "mp_statewide_2024.csv",
    2025: DATA / "mp_statewide_2025.csv",
    2026: DATA / "mp_statewide_2026-11-27.csv",
}
SELECTION_2026 = DATA / "uhsaa_2026_gsoccer_selection.csv"


def load_csv(path):
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def metrics(y_true, y_pred):
    err = np.asarray(y_pred) - np.asarray(y_true)
    return {
        "n": int(len(err)),
        "mae": round(float(np.mean(np.abs(err))), 3),
        "rmse": round(float(np.sqrt(np.mean(err ** 2))), 3),
        "bias": round(float(np.mean(err)), 3),
        "corr": round(float(np.corrcoef(y_true, y_pred)[0, 1]), 4),
    }


def fit_ols(X, y):
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    Xa = np.column_stack([np.ones(len(X)), X])
    beta, *_ = np.linalg.lstsq(Xa, y, rcond=None)
    return beta


def predict_ols(beta, X):
    X = np.asarray(X, dtype=float)
    Xa = np.column_stack([np.ones(len(X)), X])
    return Xa @ beta


def run():
    cfg = json.loads(E02D_CONFIG.read_text(encoding="utf-8"))
    cuts = cfg["letter_grade_cutoffs"]
    tiers = cfg["provisional_tiers"]

    # Load historical statewide final panels keyed by school_id UUID.
    panel = {}
    for yr, path in HIST_FILES.items():
        panel[yr] = {
            r["school_id"]: {
                "team": r["team"],
                "rating": float(r["rating"]),
                "rank": int(r["rank"]),
                "record": r["record"],
            }
            for r in load_csv(path)
        }

    sel26 = {
        r["school_id"]: {
            "team": r["school"],
            "class_2026": r["classification"],
            "rating": float(r["rating"]),
            "rank": int(r["rank"]),
            "record": r["record"],
        }
        for r in load_csv(SELECTION_2026)
    }

    # --- 1. Rolling year-over-year backtests (final -> final, zero leakage) ---
    # 2023 -> 2024
    c2324 = sorted(panel[2023].keys() & panel[2024].keys())
    x23 = np.array([panel[2023][s]["rating"] for s in c2324])
    y24 = np.array([panel[2024][s]["rating"] for s in c2324])
    beta_1yr_2324 = fit_ols(x23[:, None], y24)

    # 2024 -> 2025 (evaluate out-of-sample using beta learned strictly on 2023->2024)
    c232425 = sorted(panel[2023].keys() & panel[2024].keys() & panel[2025].keys())
    r23_5 = np.array([panel[2023][s]["rating"] for s in c232425])
    r24_5 = np.array([panel[2024][s]["rating"] for s in c232425])
    r25_5 = np.array([panel[2025][s]["rating"] for s in c232425])

    bt_2025 = {
        "persistence_1yr": metrics(r25_5, r24_5),
        "shrink_1yr_oos": metrics(r25_5, predict_ols(beta_1yr_2324, r24_5[:, None])),
        "blend_70_30_raw": metrics(r25_5, 0.70 * r24_5 + 0.30 * r23_5),
        "blend_70_30_shrunk_oos": metrics(r25_5, predict_ols(beta_1yr_2324, (0.70 * r24_5 + 0.30 * r23_5)[:, None])),
    }

    # Fit 1-yr and 2-yr OLS strictly on <= 2025 to predict 2026 final AND 2026 selection.
    beta_1yr_to25 = fit_ols(
        np.concatenate([x23, r24_5])[:, None],
        np.concatenate([y24, r25_5]),
    )
    beta_2yr_to25 = fit_ols(np.column_stack([r24_5, r23_5]), r25_5)
    beta_trend_to25 = fit_ols(np.column_stack([r24_5, r24_5 - r23_5]), r25_5)

    c_all4 = sorted(panel[2023].keys() & panel[2024].keys() & panel[2025].keys() & panel[2026].keys() & sel26.keys())
    r23_6 = np.array([panel[2023][s]["rating"] for s in c_all4])
    r24_6 = np.array([panel[2024][s]["rating"] for s in c_all4])
    r25_6 = np.array([panel[2025][s]["rating"] for s in c_all4])
    r26_fin = np.array([panel[2026][s]["rating"] for s in c_all4])
    r26_sel = np.array([sel26[s]["rating"] for s in c_all4])

    pred_2yr_6 = predict_ols(beta_2yr_to25, np.column_stack([r25_6, r24_6]))
    pred_3yr_blend_6 = predict_ols(beta_1yr_to25, (0.55 * r25_6 + 0.30 * r24_6 + 0.15 * r23_6)[:, None])

    bt_2026_final = {
        "persistence_1yr": metrics(r26_fin, r25_6),
        "shrink_1yr_oos": metrics(r26_fin, predict_ols(beta_1yr_to25, r25_6[:, None])),
        "ols_2yr_oos": metrics(r26_fin, pred_2yr_6),
        "blend_3yr_shrunk_oos": metrics(r26_fin, pred_3yr_blend_6),
    }

    # Predict 2026 pre-playoff selection from <= 2025 final ratings (notice final->selection scale compression).
    bt_2026_selection = {
        "persistence_2025_final": metrics(r26_sel, r25_6),
        "shrink_1yr_oos": metrics(r26_sel, predict_ols(beta_1yr_to25, r25_6[:, None])),
        "ols_2yr_oos": metrics(r26_sel, pred_2yr_6),
        "blend_3yr_shrunk_oos": metrics(r26_sel, pred_3yr_blend_6),
    }

    # Check whether 2023-2025 volatility predicts 2026 forecast error magnitude.
    vol_23_25 = np.std(np.column_stack([r23_6, r24_6, r25_6]), axis=1, ddof=1)
    abs_err_26 = np.abs(r26_sel - pred_3yr_blend_6)
    med_vol = float(np.median(vol_23_25))
    vol_check = {
        "median_3yr_sd": round(med_vol, 3),
        "mae_low_vol_half": round(float(np.mean(abs_err_26[vol_23_25 <= med_vol])), 3),
        "mae_high_vol_half": round(float(np.mean(abs_err_26[vol_23_25 > med_vol])), 3),
        "corr_vol_vs_abs_err": round(float(np.corrcoef(vol_23_25, abs_err_26)[0, 1]), 4),
    }

    # --- 2. Final -> Selection scale alignment (2026 observed bridge) ---
    # Map 2023-2025 final ratings onto the pre-playoff selection scale so post-playoff
    # inflation doesn't bias 2027 pre-playoff forecasts.
    beta_fin_to_sel = fit_ols(r26_fin[:, None], r26_sel)

    def to_sel_scale(val):
        return float(beta_fin_to_sel[0] + beta_fin_to_sel[1] * val)

    # Fit shrinkage model on selection-scaled transitions (2023->2024, 2024->2025, 2025->2026_sel).
    xs_tr, ys_tr = [], []
    for s in c_all4:
        s23, s24, s25, s26 = to_sel_scale(panel[2023][s]["rating"]), to_sel_scale(panel[2024][s]["rating"]), to_sel_scale(panel[2025][s]["rating"]), sel26[s]["rating"]
        xs_tr.extend([s23, s24, s25])
        ys_tr.extend([s24, s25, s26])
    beta_sel_1yr = fit_ols(np.array(xs_tr)[:, None], np.array(ys_tr))
    base_resid_sd = float(np.std(np.array(ys_tr) - predict_ols(beta_sel_1yr, np.array(xs_tr)[:, None]), ddof=1))

    # --- 3. Score all 111 non-Brighton UHSAA schools with 2027 forecasts + stability + Brighton stress tests ---
    b_rating_26, cal, e02d_items = compute_unrounded_opponents()
    k_win, a_big, k_big = cal["k_win"], cal["a_big"], cal["k_big"]

    # Map team_id -> school_id using e01_2026_teams.csv
    teams_csv = {r["team_id"]: r for r in load_csv(DATA / "e01_2026_teams.csv")}

    # Brighton stress-test rating levels (centered around E02b 8-2 expected baseline 17.52,
    # +/- ~1.8 pts per region win/loss flip in Freeman).
    brighton_scenarios = {
        "9-1_breakout": b_rating_26 + 1.80,
        "8-2_expected": b_rating_26,
        "7-3_modest_reg": b_rating_26 - 1.80,
        "6-4_difficult": b_rating_26 - 3.60,
    }

    # Exact average linear slope of Freeman booking delta vs opponent rating from E02d
    # (for fast, transparent counterfactual rating deltas under 2027 forecasted ratings).
    # Delta_B(+4) ≈ lever * (14 - (r_B - r_opp)/1.366) -> verified slope ~ 0.0846 per rating point.
    # Use each team's exact E02d leverage factor = (d_big - d_1g) / (3.0 / 1.0) * ... actually exact:
    # d_big - d_1g = SCALE[0] * lev_b / denom * 3.0 -> scale_lev = (d_big - d_1g) / 3.0!
    opponents_2027 = []
    for x in e02d_items:
        tid = x["team_id"]
        sid = teams_csv[tid]["school_id"]
        hist = []
        for yr in (2023, 2024, 2025):
            if sid in panel[yr]:
                hist.append((yr, to_sel_scale(panel[yr][sid]["rating"])))
        r26 = sel26[sid]["rating"]
        hist.append((2026, r26))

        # Recency-weighted multi-year blend on selection scale, then shrunk toward statewide mean.
        vals = [v for _, v in hist]
        n_yrs = len(vals)
        if n_yrs >= 4:
            raw_blend = 0.50 * vals[-1] + 0.25 * vals[-2] + 0.15 * vals[-3] + 0.10 * vals[-4]
        elif n_yrs == 3:
            raw_blend = 0.55 * vals[-1] + 0.30 * vals[-2] + 0.15 * vals[-3]
        elif n_yrs == 2:
            raw_blend = 0.70 * vals[-1] + 0.30 * vals[-2]
        else:
            raw_blend = vals[-1]

        fc_2027 = float(beta_sel_1yr[0] + beta_sel_1yr[1] * raw_blend)
        yoy = [vals[i] - vals[i - 1] for i in range(1, n_yrs)]
        yoy_rms = float(math.sqrt(sum(d * d for d in yoy) / len(yoy))) if yoy else base_resid_sd * 1.4
        trend = float(vals[-1] - vals[0]) / max(1, n_yrs - 1) if n_yrs >= 2 else 0.0

        # Empirical uncertainty SD blends statewide residual SD with program's own YoY RMS (shrunk by n_yrs).
        w_prog = min(0.55, 0.18 * len(yoy))
        unc_sd = (1.0 - w_prog) * base_resid_sd + w_prog * yoy_rms
        if n_yrs <= 2:
            unc_sd *= 1.15  # wider band for newer programs with limited history

        # Program Stability grade (A = rock-solid <= 2.0 YoY RMS & >=3 yrs; F = highly volatile > 6.5)
        stab_grade = grade_asc(yoy_rms, (2.2, 3.2, 4.4, 5.8, 7.5))
        if n_yrs <= 2 and stab_grade in ("A", "B", "C"):
            stab_grade = "D"  # never claim high historical stability with < 3 seasons

        # Exact Freeman leverage per team from E02d
        scale_lev = (x["delta_big_win"] - x["delta_1goal_win"]) / 3.0

        def eval_at_brighton(b_r, opp_r):
            gap_raw = (b_r - opp_r) / SCALE[0]
            d_big = scale_lev * (14.0 - gap_raw)
            d_mid = scale_lev * (12.0 - gap_raw)
            d_one = scale_lev * (11.0 - gap_raw)
            d_loss = scale_lev * (-11.0 - gap_raw)
            diff = b_r - opp_r
            p_win = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, k_win * diff))))
            p_big = min(p_win, 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, a_big + k_big * diff)))))
            p_narrow = max(0.0, p_win - p_big)
            p_loss = max(0.0, 1.0 - p_win)
            ev = p_big * d_big + p_narrow * d_mid + p_loss * d_loss
            dn = p_loss * abs(d_loss)
            t = assign_tier(p_win, ev, dn, tiers)
            return {
                "d_big": d_big, "d_one": d_one, "d_loss": d_loss,
                "p_win": p_win, "ev": ev, "dn": dn, "tier": t["tier"], "tier_name": t["name"],
            }

        exp = eval_at_brighton(brighton_scenarios["8-2_expected"], fc_2027)
        stress = {name: eval_at_brighton(br, fc_2027)["tier"] for name, br in brighton_scenarios.items()}
        # Also evaluate opponent upside/downside (+/- 1 SD)
        tier_opp_up = eval_at_brighton(brighton_scenarios["8-2_expected"], fc_2027 + unc_sd)["tier"]
        tier_opp_dn = eval_at_brighton(brighton_scenarios["8-2_expected"], fc_2027 - unc_sd)["tier"]

        c2 = grade_desc(exp["d_big"], cuts["char2_big_win_delta_desc"])
        c3 = grade_desc(exp["p_win"], cuts["char3_p_win_desc"])
        c4 = grade_asc(exp["dn"], cuts["char4_downside_risk_asc"])
        c5 = x["class_2026"][0]
        code_2027 = f"{exp['tier']}{c2}{c3}{c4}{c5}"
        tier_2026 = assign_tier(x["p_win"], x["ev_delta"], x["downside_risk"], tiers)["tier"]

        opponents_2027.append({
            "team": x["team"],
            "school_id": sid,
            "class_2026": x["class_2026"],
            "in_draft_region_5": x["in_draft_region_5"],
            "seasons_observed": n_yrs,
            "history_sel_scale": {str(yr): round(v, 2) for yr, v in hist},
            "rating_2026_sel": round(r26, 2),
            "forecast_2027": round(fc_2027, 2),
            "uncertainty_sd": round(unc_sd, 2),
            "yoy_rms": round(yoy_rms, 2),
            "trend_per_yr": round(trend, 2),
            "stability_grade": stab_grade,
            "tier_2026": tier_2026,
            "tier_2027": exp["tier"],
            "tier_name_2027": exp["tier_name"],
            "code_2027": code_2027,
            "delta_big_win": round(exp["d_big"], 4),
            "delta_1goal_win": round(exp["d_one"], 4),
            "delta_1goal_loss": round(exp["d_loss"], 4),
            "p_win": round(exp["p_win"], 4),
            "ev_delta": round(exp["ev"], 4),
            "downside_risk": round(exp["dn"], 4),
            "brighton_stress_tiers": stress,
            "opp_1sd_tiers": {"minus_1sd": tier_opp_dn, "central": exp["tier"], "plus_1sd": tier_opp_up},
            "robust_top3_count": sum(t in (1, 2, 3) for t in stress.values()),
        })

    opponents_2027.sort(key=lambda r: (r["tier_2027"], -r["ev_delta"], r["yoy_rms"]))

    return {
        "run": "E03-2026-12-11-multiyear-forecast-v1",
        "inputs_sha256": {str(p.relative_to(MAXPREP)): sha256(p.read_bytes()) for p in (*HIST_FILES.values(), SELECTION_2026, E02D_CONFIG)},
        "backtest_2025_final": bt_2025,
        "backtest_2026_final": bt_2026_final,
        "backtest_2026_selection": bt_2026_selection,
        "volatility_predicts_error_check": vol_check,
        "scale_bridge_2026_final_to_selection": {"intercept": round(float(beta_fin_to_sel[0]), 4), "slope": round(float(beta_fin_to_sel[1]), 4)},
        "selection_scale_shrinkage_model": {"intercept": round(float(beta_sel_1yr[0]), 4), "slope": round(float(beta_sel_1yr[1]), 4), "residual_sd": round(base_resid_sd, 3)},
        "tier_2027_counts": dict(sorted(Counter(r["tier_2027"] for r in opponents_2027).items())),
        "stability_grade_counts": dict(sorted(Counter(r["stability_grade"] for r in opponents_2027).items())),
        "opponents_count": len(opponents_2027),
        "opponents": opponents_2027,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="New result file; do not overwrite")
    mode.add_argument("--check", type=Path, help="Verify against a saved result")
    args = parser.parse_args()
    text = json.dumps(run(), indent=2, allow_nan=False) + "\n"
    if args.check:
        if json.loads(text) != json.loads(args.check.read_text(encoding="utf-8")):
            raise SystemExit(f"Results differ from {args.check}")
        print(f"Verified {args.check}")
    elif args.out:
        with args.out.open("x", encoding="utf-8") as handle:
            handle.write(text)
        print(f"Wrote {args.out}")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
