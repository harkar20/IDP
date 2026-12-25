"""Profile, export or train a 30-minute speed candidate from local UTD19 measurements."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

from .traffic_queries import profile, select_detector


def cleaned(raw, date_format):
    data = raw.copy()
    ok = data.error.str.strip().str.lower().isin(["", "0", "0.0", "false", "na", "nan", "null"])
    for name in ("flow", "speed", "interval"):
        data[name] = pd.to_numeric(data[name], errors="coerce")
    day = pd.to_datetime(data.day, format=date_format, errors="coerce")
    if not day.notna().any():
        raise ValueError("No dates matched --date-format.")
    interval = data.interval
    ok &= interval.between(0, 86399) & (interval % 1 == 0) & day.notna()
    frame = data.loc[ok, ["flow", "speed"]].copy()
    # The source interval is seconds since local midnight at window start.
    frame.index = day[ok] + pd.to_timedelta(interval[ok] + 300, unit="s")
    frame = frame.where((frame >= 0) & np.isfinite(frame))
    frame = frame.loc[~frame.index.duplicated(keep=False)].sort_index()
    delta = frame.index.to_series().diff().dt.total_seconds().dropna()
    if (delta.empty or (delta == 300).mean() < 0.80
            or (frame.index.minute % 5 != 0).any() or (frame.index.second != 0).any()):
        raise ValueError("Select a detector with regular five-minute observations.")
    return frame


def training_rows(frame):
    end = frame.index
    rows = pd.DataFrame(index=end)
    for minutes in (0, 5, 10, 15):
        rows[f"flow_{minutes}"] = frame.flow.reindex(end - pd.Timedelta(minutes=minutes)).to_numpy()
    rows["minute"] = end.hour * 60 + end.minute
    rows["weekday"] = end.day_of_week
    # Exact clock-time joins keep gaps from shifting the target or any lag.
    rows["speed_kmh_30m"] = frame.speed.reindex(end + pd.Timedelta(minutes=30)).to_numpy()
    return rows.dropna()


def fit_candidate(frame, out, info, *, validation_only=False):
    rows = training_rows(frame)
    target = "speed_kmh_30m"
    names = rows.columns.drop(target).tolist()
    days = rows.index.normalize().unique().sort_values()
    if len(days) < 10:
        raise ValueError("Training needs at least 10 usable dates.")
    validation_from, test_from = days[int(.70 * len(days))], days[int(.85 * len(days))]
    times = rows.index
    targets = times + pd.Timedelta(minutes=30)
    groups = {
        "train": rows[targets < validation_from],
        "validation": rows[(times >= validation_from) & (targets < test_from)],
        "test": rows[times >= test_from],
    }
    if min(map(len, groups.values())) < 20:
        raise ValueError("Too few examples after removing gaps and cross-boundary labels.")
    train = groups["train"]
    model = RandomForestRegressor(n_estimators=100, min_samples_leaf=5, random_state=42, n_jobs=2)
    model.fit(train[names], train[target])
    typical = train.groupby(["weekday", "minute"])[target].median()
    scores = {}
    for part in (("validation",) if validation_only else ("validation", "test")):
        group = groups[part]
        keys = pd.MultiIndex.from_frame(group[["weekday", "minute"]])
        baseline = typical.reindex(keys).fillna(train[target].median())
        scores[part] = {
            "maeKmh": float(mean_absolute_error(group[target], model.predict(group[names]))),
            "historicalMaeKmh": float(mean_absolute_error(group[target], baseline)),
        }
    report = dict(info, version=sklearn.__version__, features=names, horizonMinutes=30,
                  intervalSeconds=300, target="speed_kmh", status="research_only",
                  eligibleRows=len(rows), partitionRows={k: len(v) for k, v in groups.items()},
                  firstForecast=str(times.min()), lastForecast=str(times.max()), usableDateCount=len(days),
                  validationFrom=str(validation_from), testFrom=str(test_from), scores=scores)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(f"Choose a new candidate directory: {out}")
    with TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / "candidate"
        staged.mkdir()
        joblib.dump({"model": model, "info": report}, staged / "candidate.joblib", compress=3)
        (staged / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        staged.rename(out)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local observations CSV or detector Parquet")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--profile", action="store_true", help="List up to 15 candidate city/detector pairs")
    mode.add_argument("--export", type=Path, help="Write the selected detector to a new Parquet file")
    mode.add_argument("--out", type=Path, help="Train into a new directory (default ml/runs/speed_candidate)")
    parser.add_argument("--city")
    parser.add_argument("--detector")
    parser.add_argument("--sep", help="CSV delimiter (default: auto-detect)")
    parser.add_argument("--date-format", default="%Y-%m-%d")
    parser.add_argument("--validation-only", action="store_true", help="Reserve the final test period without scoring it")
    args = parser.parse_args()
    try:
        if args.profile:
            if args.detector:
                parser.error("Use --city to narrow the profile; select a detector after profiling.")
            hits = profile(args.source, args.sep, args.city)
            if not hits:
                parser.error("No pairs with finite nonnegative flow and speed.")
            print("city\tdetector\tpaired_rows")
            for pair in hits:
                print(*pair, sep="\t")
            return
        if not args.city or not args.detector:
            parser.error("Supply --city and --detector, or run --profile first.")
        if args.export:
            n = select_detector(args.source, args.city, args.detector, args.sep, args.export)
            print(f"Saved {n} raw observations to {args.export}")
            return
        raw = select_detector(args.source, args.city, args.detector, args.sep)
        frame = cleaned(raw, args.date_format)
        with args.source.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        info = {"city": args.city, "detector": args.detector, "selectedRows": len(raw),
                "sourceSha256": digest, "cleanWindows": len(frame), "queryEngine": "duckdb",
                "queryVersion": duckdb.__version__}
        out = args.out or Path(__file__).resolve().parent / "runs" / "speed_candidate"
        print(json.dumps(fit_candidate(frame, out, info, validation_only=args.validation_only), indent=2))
    except (ValueError, OSError, duckdb.Error) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
