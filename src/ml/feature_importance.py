"""Permutation importance inspection for a saved ID1214 forecast bundle.

Loads src/ml/models/<version>.joblib, rebuilds the dataset with the same
chronological split as src/ml/train.py, and computes permutation importance
on the validation split for all 5 models.

Run from the repo root:
    .venv/bin/python -m src.ml.feature_importance --version 1.0.0
    .venv/bin/python -m src.ml.feature_importance --version 1.0.0 --repeats 5 --top 15
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.inspection import permutation_importance
from sklearn.metrics import brier_score_loss, mean_absolute_error

from src.ml.features import build_training_dataset
from src.ml.train import (
    _DEFAULT_DATASET_PATH,
    _DEFAULT_MODELS_DIR,
    _REGRESSION_TARGETS,
    _positive_proba,
    load_registry,
    make_chronological_splits,
)


def _make_regression_scorer(clip_min: float | None, clip_max: float | None):
    def scorer(estimator: Any, X: np.ndarray, y: np.ndarray) -> float:
        preds = np.asarray(estimator.predict(X), dtype=np.float64)
        if clip_min is not None or clip_max is not None:
            preds = np.clip(preds, clip_min, clip_max)
        return -float(mean_absolute_error(y, preds))

    return scorer


def _brier_scorer(estimator: Any, X: np.ndarray, y: np.ndarray) -> float:
    proba = np.clip(_positive_proba(estimator, X), 0.0, 1.0)
    return -float(brier_score_loss(y, proba))


def _feature_family(name: str) -> str:
    if name in ("lead_hours", "target_hour", "hour_sin", "hour_cos", "doy_sin", "doy_cos"):
        return "calendar_and_horizon"
    if name.startswith("wind_dir_"):
        return "wind_dir"
    if name.startswith("dew_point_") or name.startswith("dew_spread_"):
        return "dew_point_and_spread"
    for suffix in (
        "_cur",
        "_lag1h",
        "_lag3h",
        "_lag6h",
        "_lag24h",
        "_diff3h",
        "_diff6h",
        "_diff24h",
        "_same_hour_1d",
        "_same_hour_2d",
        "_min_72h",
        "_max_72h",
        "_min_7d",
        "_max_7d",
        "_6h",
        "_24h",
        "_72h",
        "_7d",
    ):
        if name.endswith(suffix):
            return suffix.lstrip("_")
    return "other"


def compute_importances(
    bundle: dict[str, Any],
    *,
    dataset_path: Path = _DEFAULT_DATASET_PATH,
    since: str | None = "2015-01-01",
    origin_stride: int = 13,
    n_repeats: int = 3,
    random_state: int = 42,
    n_jobs: int = 1,
) -> tuple[tuple[str, ...], dict[str, dict[str, Any]]]:
    lookback_days = int(bundle.get("lookback_days", 7))
    dataset = build_training_dataset(
        dataset_path=dataset_path,
        lookback_days=lookback_days,
        since=since,
        origin_stride=origin_stride,
    )

    saved_names = tuple(bundle.get("feature_names", ()))
    if saved_names and saved_names != dataset.feature_names:
        raise ValueError(
            f"Bundle expects {len(saved_names)} features, but src/ml/features.py "
            f"produced {len(dataset.feature_names)}."
        )

    splits = make_chronological_splits(dataset)
    X_val = dataset.X[splits.val]

    results: dict[str, dict[str, Any]] = {}

    for target, unit, clip_min, clip_max in _REGRESSION_TARGETS:
        print(f"Scoring {target}...", flush=True)
        model = bundle[f"{target}_model"]
        y_val = dataset.targets[target][splits.val]
        valid = ~np.isnan(y_val)
        scorer = _make_regression_scorer(clip_min, clip_max)
        base_error = -scorer(model, X_val[valid], y_val[valid])
        perm = permutation_importance(
            model,
            X_val[valid],
            y_val[valid],
            scoring=scorer,
            n_repeats=n_repeats,
            random_state=random_state,
            n_jobs=n_jobs,
        )
        results[target] = {
            "metric": f"MAE ({unit})",
            "baseline_error": base_error,
            "importances_mean": perm.importances_mean,
            "importances_std": perm.importances_std,
            "rel_pct": (perm.importances_mean / base_error) * 100.0 if base_error > 0 else np.zeros_like(perm.importances_mean),
        }

    print("Scoring rain_probability...", flush=True)
    rain_model = bundle["rain_probability_model"]
    rain_y = dataset.targets["rain_probability"][splits.val]
    rain_valid = ~np.isnan(rain_y)
    rain_y_bin = rain_y[rain_valid].astype(np.int32)
    rain_base = -_brier_scorer(rain_model, X_val[rain_valid], rain_y_bin)
    rain_perm = permutation_importance(
        rain_model,
        X_val[rain_valid],
        rain_y_bin,
        scoring=_brier_scorer,
        n_repeats=n_repeats,
        random_state=random_state,
        n_jobs=n_jobs,
    )
    results["rain_probability"] = {
        "metric": "Brier",
        "baseline_error": rain_base,
        "importances_mean": rain_perm.importances_mean,
        "importances_std": rain_perm.importances_std,
        "rel_pct": (rain_perm.importances_mean / rain_base) * 100.0 if rain_base > 0 else np.zeros_like(rain_perm.importances_mean),
    }

    return dataset.feature_names, results


def _print_report(
    version: str,
    names: tuple[str, ...],
    results: dict[str, dict[str, Any]],
    top_n: int,
) -> None:
    targets = list(results.keys())
    print(f"\nPermutation importance on validation split for v{version} ({len(names)} features)")

    for target in targets:
        info = results[target]
        means = info["importances_mean"]
        stds = info["importances_std"]
        rels = info["rel_pct"]
        order = np.argsort(means)[::-1]

        print(f"\n=== {target} | base {info['metric']}: {info['baseline_error']:.4f} ===")
        print(f"{'Rank':<5} {'Feature':<28} {'Delta':>10} {'Std':>8} {'Rel %':>8}")
        for rank, idx in enumerate(order[:top_n], start=1):
            print(
                f"{rank:<5} {names[idx]:<28} {means[idx]:>+10.4f} {stds[idx]:>8.4f} {rels[idx]:>+7.2f}%"
            )

        n_zero_or_neg = int(np.sum(means <= 0.0))
        n_tiny = int(np.sum(rels < 0.1))
        print(f"Summary: {n_zero_or_neg} features <= 0, {n_tiny} features < 0.1% of baseline error.")

    rel_matrix = np.column_stack([results[t]["rel_pct"] for t in targets])
    max_rel = np.max(rel_matrix, axis=1)
    best_target_idx = np.argmax(rel_matrix, axis=1)

    print("\n=== Cross-target summary: weakest features (sorted by max Rel % across all 5 models) ===")
    print(f"{'Feature':<28} {'MaxRel%':>8} {'BestTarget':<18} {'Temp%':>7} {'Prec%':>7} {'Wind%':>7} {'Sun%':>7} {'Rain%':>7}")
    weak_order = np.argsort(max_rel)
    for idx in weak_order[:40]:
        vals = rel_matrix[idx]
        print(
            f"{names[idx]:<28} {max_rel[idx]:>+7.2f}% {targets[best_target_idx[idx]]:<18} "
            f"{vals[0]:>+6.2f}% {vals[1]:>+6.2f}% {vals[2]:>+6.2f}% {vals[3]:>+6.2f}% {vals[4]:>+6.2f}%"
        )

    n_all_neg = int(np.sum(max_rel <= 0.0))
    n_all_lt_01 = int(np.sum(max_rel < 0.1))
    n_all_lt_025 = int(np.sum(max_rel < 0.25))
    n_all_lt_05 = int(np.sum(max_rel < 0.5))
    print(
        f"\nAcross all 5 models: {n_all_neg} features <= 0% everywhere, "
        f"{n_all_lt_01} < 0.1% everywhere, {n_all_lt_025} < 0.25% everywhere, "
        f"{n_all_lt_05} < 0.5% everywhere."
    )

    families: dict[str, list[int]] = defaultdict(list)
    for i, name in enumerate(names):
        families[_feature_family(name)].append(i)

    print("\n=== Feature family summary (sum and max of max-across-targets Rel %) ===")
    print(f"{'Family':<24} {'Count':>5} {'SumMaxRel%':>11} {'PeakFeat%':>10} {'PeakFeature'}")
    fam_rows = []
    for fam, idxs in families.items():
        fam_maxes = max_rel[idxs]
        peak_local = int(np.argmax(fam_maxes))
        fam_rows.append((float(np.sum(fam_maxes)), fam, len(idxs), float(fam_maxes[peak_local]), names[idxs[peak_local]]))
    for total_rel, fam, cnt, peak_val, peak_name in sorted(fam_rows, reverse=True):
        print(f"{fam:<24} {cnt:>5} {total_rel:>+10.2f}% {peak_val:>+9.2f}% {peak_name}")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compute validation permutation importance for a saved model.")
    parser.add_argument("--version", type=str, default=None, help="Model version in src/ml/models (defaults to latest).")
    parser.add_argument("--since", type=str, default="2015-01-01")
    parser.add_argument("--stride", type=int, default=13)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--top", type=int, default=12)
    parser.add_argument("--n-jobs", type=int, default=1)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    version = args.version or load_registry(_DEFAULT_MODELS_DIR)["latest"]
    if not version:
        raise ValueError("No saved model found in src/ml/models/versions.json.")

    model_path = _DEFAULT_MODELS_DIR / f"{version}.joblib"
    bundle = joblib.load(model_path)
    since = None if args.since.lower() == "all" else args.since

    names, results = compute_importances(
        bundle,
        since=since,
        origin_stride=args.stride,
        n_repeats=args.repeats,
        n_jobs=args.n_jobs,
    )
    _print_report(version, names, results, top_n=args.top)


if __name__ == "__main__":
    main()
