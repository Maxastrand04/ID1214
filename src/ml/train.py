"""Training script for the ID1214 ML weather forecasting bundle.

Builds a TrainingDataset via src/ml/features.py, splits chronologically with a gap,
trains the 5 models required by Forecaster, scores on validation vs persistence,
saves src/ml/models/<x.y.z>.joblib, and logs the run in src/ml/models/versions.json.

Run from the repo root:
    .venv/bin/python -m src.ml.train --bump features
    .venv/bin/python -m src.ml.train --bump config --max-depth 8
    .venv/bin/python -m src.ml.train --no-save
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import brier_score_loss, mean_absolute_error, roc_auc_score

from src.ml.features import TrainingDataset, build_training_dataset

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DATASET_PATH = _REPO_ROOT / "data" / "dataset.db"
_DEFAULT_MODELS_DIR = Path(__file__).resolve().parent / "models"
_VERSIONS_FILENAME = "versions.json"

_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
_REPORT_HORIZONS: tuple[int, ...] = (1, 6, 12, 24)
_REGRESSION_TARGETS: tuple[tuple[str, str, float | None, float | None], ...] = (
    ("temperature", "C", None, None),
    ("precipitation", "mm/h", 0.0, None),
    ("wind_speed", "m/s", 0.0, None),
    ("sunshine", "s/h", 0.0, 3600.0),
)


@dataclass
class SplitMasks:
    train: np.ndarray
    val: np.ndarray
    test: np.ndarray
    train_range: tuple[str, str]
    val_range: tuple[str, str]
    test_range: tuple[str, str]


@dataclass
class HorizonScore:
    target: str
    horizon: int | None
    model_metric: float
    baseline_metric: float
    secondary_metric: float | None = None
    metric_name: str = "MAE"


@dataclass
class TrainOutput:
    bundle: dict[str, Any]
    splits: SplitMasks
    config: dict[str, Any]
    val_scores: list[HorizonScore]
    test_scores: list[HorizonScore] | None = None


def load_registry(models_dir: Path = _DEFAULT_MODELS_DIR) -> dict[str, Any]:
    path = Path(models_dir) / _VERSIONS_FILENAME
    if not path.is_file():
        return {"latest": None, "versions": []}
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_next_version(
    registry: dict[str, Any],
    *,
    bump: str | None = None,
    explicit_version: str | None = None,
) -> str:
    if bump is not None and explicit_version is not None:
        raise ValueError("Pass either --bump or --version, not both.")

    existing = {entry["version"] for entry in registry["versions"]}

    if explicit_version is not None:
        if not _VERSION_RE.match(explicit_version):
            raise ValueError(f"Invalid version '{explicit_version}'. Expected 'x.y.z'.")
        if explicit_version in existing:
            raise ValueError(f"Version '{explicit_version}' already exists in versions.json.")
        return explicit_version

    latest = registry["latest"]
    if latest is None:
        return "1.0.0"

    if bump is None:
        raise ValueError(
            f"Latest version is '{latest}'. Pass --bump {{config,features,model}}, --version x.y.z, or --no-save."
        )

    x, y, z = (int(part) for part in _VERSION_RE.match(latest).groups())
    if bump == "config":
        candidate = f"{x}.{y}.{z + 1}"
    elif bump == "features":
        candidate = f"{x}.{y + 1}.0"
    elif bump == "model":
        candidate = f"{x + 1}.0.0"
    else:
        raise ValueError(f"Unknown bump '{bump}'. Use 'config', 'features', or 'model'.")

    if candidate in existing:
        raise ValueError(f"Version '{candidate}' already exists in versions.json.")
    return candidate


def _scores_to_dict(scores: list[HorizonScore]) -> dict[str, Any]:
    out: dict[str, dict[str, Any]] = {}
    for s in scores:
        h_key = "all" if s.horizon is None else f"{s.horizon}h"
        gain_pct = (
            round(((s.baseline_metric - s.model_metric) / s.baseline_metric) * 100.0, 1)
            if s.baseline_metric > 0
            else None
        )
        row: dict[str, Any] = {
            s.metric_name.lower(): round(s.model_metric, 4),
            "persistence": round(s.baseline_metric, 4),
            "gain_pct": gain_pct,
        }
        if s.secondary_metric is not None and not np.isnan(s.secondary_metric):
            row["roc_auc"] = round(s.secondary_metric, 4)
        out.setdefault(s.target, {})[h_key] = row
    return out


def record_version(
    *,
    version: str,
    result: TrainOutput,
    dataset: TrainingDataset,
    models_dir: Path = _DEFAULT_MODELS_DIR,
) -> tuple[Path, Path]:
    """Save <version>.joblib and append its summary to versions.json."""
    models_path = Path(models_dir)
    models_path.mkdir(parents=True, exist_ok=True)

    registry = load_registry(models_path)
    result.bundle["version"] = version
    saved_path = models_path / f"{version}.joblib"
    joblib.dump(result.bundle, saved_path)

    registry["versions"].append(
        {
            "version": version,
            "n_features": int(dataset.X.shape[1]),
            "config": {"lookback_days": dataset.lookback_days, **result.config},
            "val_scores": _scores_to_dict(result.val_scores),
        }
    )
    registry["latest"] = version

    registry_path = models_path / _VERSIONS_FILENAME
    registry_path.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    return saved_path, registry_path


def make_chronological_splits(
    dataset: TrainingDataset,
    val_fraction: float = 0.15,
    test_fraction: float = 0.15,
) -> SplitMasks:
    """Split origin timestamps chronologically into train, val, and test with a gap."""
    unique_origins = np.unique(dataset.origin_times)
    n_origins = unique_origins.shape[0]
    val_start = unique_origins[int(n_origins * (1.0 - val_fraction - test_fraction))]
    test_start = unique_origins[int(n_origins * (1.0 - test_fraction))]

    gap = np.timedelta64(max(dataset.lookback_days, 7) * 24 + 24, "h")
    train_mask = dataset.origin_times < (val_start - gap)
    val_mask = (dataset.origin_times >= val_start) & (dataset.origin_times < (test_start - gap))
    test_mask = dataset.origin_times >= test_start

    for name, mask in (("train", train_mask), ("val", val_mask), ("test", test_mask)):
        if not np.any(mask):
            raise ValueError(f"Split '{name}' is empty. Use a wider date range.")

    def _span(mask: np.ndarray) -> tuple[str, str]:
        ts = dataset.origin_times[mask]
        return (str(ts.min()), str(ts.max()))

    return SplitMasks(
        train=train_mask,
        val=val_mask,
        test=test_mask,
        train_range=_span(train_mask),
        val_range=_span(val_mask),
        test_range=_span(test_mask),
    )


def _fit_regressor(X: np.ndarray, y: np.ndarray, *, loss: str, **kwargs: Any) -> HistGradientBoostingRegressor:
    mask = ~np.isnan(y)
    if loss == "poisson":
        mask &= y >= 0.0
    model = HistGradientBoostingRegressor(loss=loss, early_stopping=False, **kwargs)
    model.fit(X[mask], y[mask])
    return model


def _fit_classifier(X: np.ndarray, y: np.ndarray, **kwargs: Any) -> HistGradientBoostingClassifier:
    mask = ~np.isnan(y)
    model = HistGradientBoostingClassifier(early_stopping=False, **kwargs)
    model.fit(X[mask], y[mask].astype(np.int32))
    return model


def _positive_proba(model: Any, X: np.ndarray) -> np.ndarray:
    proba = model.predict_proba(X)
    classes = list(getattr(model, "classes_", []))
    if 1 in classes:
        return np.asarray(proba[:, classes.index(1)], dtype=np.float64)
    return np.asarray(proba[:, -1], dtype=np.float64)


def evaluate_bundle(
    bundle: dict[str, Any],
    dataset: TrainingDataset,
    mask: np.ndarray,
) -> list[HorizonScore]:
    """Score all 5 models on `mask`, overall and at 1h, 6h, 12h, and 24h."""
    X_eval = dataset.X[mask]
    leads_eval = dataset.lead_hours[mask]
    slices: list[tuple[int | None, np.ndarray]] = [(None, np.ones(X_eval.shape[0], dtype=bool))]
    slices.extend((h, leads_eval == h) for h in _REPORT_HORIZONS if np.any(leads_eval == h))

    scores: list[HorizonScore] = []

    for target, _, clip_min, clip_max in _REGRESSION_TARGETS:
        preds = np.asarray(bundle[f"{target}_model"].predict(X_eval), dtype=np.float64)
        if clip_min is not None or clip_max is not None:
            preds = np.clip(preds, clip_min, clip_max)
        y_all = dataset.targets[target][mask]
        base_all = dataset.persistence[target][mask]

        for horizon, h_mask in slices:
            valid = h_mask & ~np.isnan(y_all) & ~np.isnan(base_all)
            if not np.any(valid):
                continue
            scores.append(
                HorizonScore(
                    target=target,
                    horizon=horizon,
                    model_metric=float(mean_absolute_error(y_all[valid], preds[valid])),
                    baseline_metric=float(mean_absolute_error(y_all[valid], base_all[valid])),
                    metric_name="MAE",
                )
            )

    rain_proba = np.clip(_positive_proba(bundle["rain_probability_model"], X_eval), 0.0, 1.0)
    rain_y = dataset.targets["rain_probability"][mask]
    rain_base = dataset.persistence["rain_probability"][mask]

    for horizon, h_mask in slices:
        valid = h_mask & ~np.isnan(rain_y) & ~np.isnan(rain_base)
        if not np.any(valid):
            continue
        y_bin = rain_y[valid].astype(np.int32)
        p_hat = rain_proba[valid]
        auc = float(roc_auc_score(y_bin, p_hat)) if np.unique(y_bin).size == 2 else float("nan")
        scores.append(
            HorizonScore(
                target="rain_probability",
                horizon=horizon,
                model_metric=float(brier_score_loss(y_bin, p_hat)),
                baseline_metric=float(brier_score_loss(y_bin, rain_base[valid])),
                secondary_metric=auc,
                metric_name="Brier",
            )
        )

    return scores


def train_and_evaluate(
    dataset: TrainingDataset,
    *,
    val_fraction: float = 0.15,
    test_fraction: float = 0.15,
    max_iter: int = 200,
    max_depth: int = 6,
    learning_rate: float = 0.08,
    min_samples_leaf: int = 30,
    l2_regularization: float = 1.0,
    random_state: int = 42,
    eval_test: bool = False,
) -> TrainOutput:
    """Train the 5 forecast models on any TrainingDataset and score them."""
    splits = make_chronological_splits(dataset, val_fraction=val_fraction, test_fraction=test_fraction)
    X_train = dataset.X[splits.train]

    empty_cols = [i for i in range(X_train.shape[1]) if not np.any(~np.isnan(X_train[:, i]))]
    if empty_cols:
        raise ValueError(f"Training split has {len(empty_cols)} all-NaN feature column(s).")

    config = {
        "max_iter": max_iter,
        "max_depth": max_depth,
        "learning_rate": learning_rate,
        "min_samples_leaf": min_samples_leaf,
        "l2_regularization": l2_regularization,
        "random_state": random_state,
    }

    bundle: dict[str, Any] = {
        "temperature_model": _fit_regressor(
            X_train, dataset.targets["temperature"][splits.train], loss="squared_error", **config
        ),
        "precipitation_model": _fit_regressor(
            X_train, dataset.targets["precipitation"][splits.train], loss="poisson", **config
        ),
        "rain_probability_model": _fit_classifier(
            X_train, dataset.targets["rain_probability"][splits.train], **config
        ),
        "wind_speed_model": _fit_regressor(
            X_train, dataset.targets["wind_speed"][splits.train], loss="squared_error", **config
        ),
        "sunshine_model": _fit_regressor(
            X_train, dataset.targets["sunshine"][splits.train], loss="squared_error", **config
        ),
        "lookback_days": dataset.lookback_days,
        "feature_names": dataset.feature_names,
    }

    val_scores = evaluate_bundle(bundle, dataset, splits.val)
    test_scores = evaluate_bundle(bundle, dataset, splits.test) if eval_test else None
    return TrainOutput(
        bundle=bundle,
        splits=splits,
        config=config,
        val_scores=val_scores,
        test_scores=test_scores,
    )


def _print_scores(title: str, scores: list[HorizonScore]) -> None:
    print(f"\n{title}")
    print(f"{'Target':<18} {'Horizon':<8} {'Metric':<7} {'Model':>10} {'Persist':>10} {'Gain':>9} {'ROC-AUC':>9}")
    print("-" * 77)
    for s in scores:
        h_label = "all" if s.horizon is None else f"{s.horizon}h"
        gain_pct = (
            ((s.baseline_metric - s.model_metric) / s.baseline_metric) * 100.0
            if s.baseline_metric > 0
            else float("nan")
        )
        auc_str = f"{s.secondary_metric:.3f}" if s.secondary_metric is not None else "-"
        print(
            f"{s.target:<18} {h_label:<8} {s.metric_name:<7} "
            f"{s.model_metric:>10.4f} {s.baseline_metric:>10.4f} "
            f"{gain_pct:>+8.1f}% {auc_str:>9}"
        )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the ID1214 weather forecast bundle.")
    parser.add_argument("--bump", choices=("config", "features", "model"), default=None)
    parser.add_argument("--version", type=str, default=None)
    parser.add_argument("--lookback-days", type=int, default=7)
    parser.add_argument("--since", type=str, default="2015-01-01")
    parser.add_argument("--stride", type=int, default=13)
    parser.add_argument("--max-iter", type=int, default=200)
    parser.add_argument("--max-depth", type=int, default=6)
    parser.add_argument("--learning-rate", type=float, default=0.08)
    parser.add_argument("--eval-test", action="store_true")
    parser.add_argument("--no-save", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    since = None if args.since.lower() == "all" else args.since

    target_version: str | None = None
    if not args.no_save:
        target_version = resolve_next_version(
            load_registry(_DEFAULT_MODELS_DIR),
            bump=args.bump,
            explicit_version=args.version,
        )

    dataset = build_training_dataset(
        dataset_path=_DEFAULT_DATASET_PATH,
        lookback_days=args.lookback_days,
        since=since,
        origin_stride=args.stride,
    )
    print(f"Dataset: {dataset.X.shape[0]} samples, {dataset.X.shape[1]} features")

    result = train_and_evaluate(
        dataset,
        max_iter=args.max_iter,
        max_depth=args.max_depth,
        learning_rate=args.learning_rate,
        eval_test=args.eval_test,
    )

    s = result.splits
    print(f"Train:   {int(s.train.sum()):>7} rows  ({s.train_range[0]} .. {s.train_range[1]})")
    print(f"Val:     {int(s.val.sum()):>7} rows  ({s.val_range[0]} .. {s.val_range[1]})")
    print(f"Test:    {int(s.test.sum()):>7} rows  ({s.test_range[0]} .. {s.test_range[1]})")

    _print_scores("Validation scores", result.val_scores)
    if result.test_scores is not None:
        _print_scores("Test scores", result.test_scores)

    if target_version is not None:
        saved_path, registry_path = record_version(
            version=target_version,
            result=result,
            dataset=dataset,
        )
        size_mb = saved_path.stat().st_size / (1024 * 1024)
        print(f"\nSaved {target_version} -> {saved_path} ({size_mb:.2f} MB)")
        print(f"Updated {registry_path}")


if __name__ == "__main__":
    main()
