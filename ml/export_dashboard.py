"""Export hourly validation aggregates from a local STIP trial for the web dashboard."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import joblib
import pandas as pd

from .traffic_queries import select_detector
from .train_speed import cleaned, training_rows


def build_dashboard(source, run):
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    with source.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != report["sourceSha256"]:
            raise ValueError("The input file does not match the trial report.")
    bundle = joblib.load(run / "candidate.joblib")
    if bundle["info"] != report:
        raise ValueError("The saved model and report describe different trials.")

    raw = select_detector(source, report["city"], report["detector"])
    rows = training_rows(cleaned(raw, "%Y-%m-%d"))
    label_time = rows.index + pd.Timedelta(minutes=report["horizonMinutes"])
    validation_from = pd.Timestamp(report["validationFrom"])
    train = rows.loc[label_time < validation_from]
    validation = rows.loc[(rows.index >= validation_from) & (label_time < pd.Timestamp(report["testFrom"]))]
    partitions = report["partitionRows"]
    if (len(train), len(validation)) != (partitions["train"], partitions["validation"]):
        raise ValueError("The reconstructed partitions do not match the saved trial.")

    target = "speed_kmh_30m"
    reference = train.groupby(["weekday", "minute"])[target].median()
    reference_keys = pd.MultiIndex.from_frame(validation[["weekday", "minute"]])
    values = pd.DataFrame(index=validation.index)
    values["measured"] = validation[target]
    values["forecast"] = bundle["model"].predict(validation[report["features"]])
    values["baseline"] = reference.reindex(reference_keys).fillna(train[target].median()).to_numpy()
    values["flow"] = validation.flow_0
    values["mae"] = (values.forecast - values.measured).abs()
    scores = report["scores"]["validation"]
    for computed, saved in [(values.mae.mean(), scores["maeKmh"]),
                            ((values.baseline - values.measured).abs().mean(), scores["historicalMaeKmh"])]:
        if not math.isclose(computed, saved, abs_tol=1e-9):
            raise ValueError("Recomputed validation error differs from the saved report.")

    days = {}
    for hour, group in values.groupby(values.index.floor("h")):
        averages = group.mean().round(3).to_dict()
        days.setdefault(hour.date().isoformat(), []).append({"hour": hour.hour, "count": len(group), **averages})
    return {"trial": run.name, "report": report, "days": days}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="The exact local source file used for the trial")
    parser.add_argument("run", type=Path, help="Local trial directory containing the report and candidate")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] /
                        "frontend/src/data/torino-validation.json")
    args = parser.parse_args()
    dashboard = build_dashboard(args.source, args.run)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=args.output.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_text(json.dumps(dashboard, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        os.replace(temp, args.output)
    finally:
        temp.unlink(missing_ok=True)
    print(f"Exported {sum(map(len, dashboard['days'].values()))} hourly aggregates to {args.output}")


if __name__ == "__main__":
    main()
