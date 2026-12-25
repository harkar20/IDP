import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from ml.traffic_queries import profile, select_detector
from ml.train_speed import cleaned, training_rows


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "ml/sample_data/synthetic_traffic.csv"


class TrainingTests(unittest.TestCase):
    def test_detector_export_retains_raw_data_and_ids(self):
        self.assertEqual(profile(FIXTURE), [("Sample City", "007", 10), ("Other City", "007", 1),
                                           ("Sample City", "7", 1)])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "observations.parquet"
            args = ["Sample City", "007"]
            self.assertEqual(select_detector(FIXTURE, *args, export=out), 11)
            self.assertEqual(profile(out), [("Sample City", "007", 10)])
            csv_frame = select_detector(FIXTURE, *args).sort_values("interval").reset_index(drop=True)
            pq_frame = select_detector(out, *args).sort_values("interval").reset_index(drop=True)
            pd.testing.assert_frame_equal(csv_frame, pq_frame)
            self.assertIn("flagged", pq_frame.error.values)
            with self.assertRaises(ValueError):
                select_detector(FIXTURE, *args, export=out)
            missing = Path(tmp) / "missing.parquet"
            with self.assertRaises(ValueError):
                select_detector(FIXTURE, "Sample City", "absent", export=missing)
            self.assertFalse(missing.exists())

    def test_exact_speed_target_and_lags(self):
        frame = cleaned(select_detector(FIXTURE, "Sample City", "007"), "%Y-%m-%d")
        rows = training_rows(frame)
        end = pd.Timestamp("2024-01-01 00:20:00")
        self.assertEqual(rows.index.tolist(), [end])
        self.assertEqual(rows.loc[end, "flow_15"], 0)
        self.assertEqual(rows.loc[end, "speed_kmh_30m"], 33)
        self.assertTrue(training_rows(frame.drop(end + pd.Timedelta(minutes=30))).empty)

    def test_train_separate_speed_candidate_from_parquet(self):
        # Four hours each day for ten synthetic dates provides a small chronological split.
        day = pd.date_range("2024-01-01", periods=10).repeat(48)
        slot = np.tile(np.arange(48), 10)
        data = pd.DataFrame({"day": day.strftime("%Y-%m-%d"), "interval": slot * 300,
                             "city": "Sample City", "detid": "007", "flow": slot * 12,
                             "speed": 50 - slot / 2, "error": "0"})
        with tempfile.TemporaryDirectory() as tmp:
            csv = Path(tmp) / "training.csv"
            pq = Path(tmp) / "training.parquet"
            out = Path(tmp) / "run"
            data.to_csv(csv, index=False, sep=";")
            self.assertEqual(select_detector(csv, "Sample City", "007", export=pq), 480)
            command = [sys.executable, "-m", "ml.train_speed", str(pq), "--city", "Sample City",
                       "--detector", "007"]
            result = subprocess.run([*command, "--out", str(out)], cwd=ROOT,
                                    capture_output=True, text=True, check=True)
            report = json.loads(result.stdout)
            self.assertEqual(report, json.loads((out / "report.json").read_text(encoding="utf-8")))
            self.assertEqual(joblib.load(out / "candidate.joblib")["info"], report)
            self.assertEqual((report["target"], report["horizonMinutes"]), ("speed_kmh", 30))
            self.assertTrue(all(n >= 20 for n in report["partitionRows"].values()))
            validation_run = subprocess.run(
                [*command, "--out", str(Path(tmp) / "validation_only"), "--validation-only"],
                cwd=ROOT, capture_output=True, text=True, check=True)
            validation_report = json.loads(validation_run.stdout)
            self.assertEqual(validation_report["partitionRows"], report["partitionRows"])
            self.assertEqual(validation_report["scores"].keys(), {"validation"})
            self.assertAlmostEqual(validation_report["scores"]["validation"]["maeKmh"],
                                   report["scores"]["validation"]["maeKmh"])
