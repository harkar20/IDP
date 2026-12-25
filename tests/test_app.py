"""Exercise the FastAPI routes. Storage integration requires the demo emulator."""
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

import httpx

from backend.main import app
from backend.traffic_store import local_client


def reading(road):
    return {"roadId": road, "deviceId": "counter-1", "windowEnd": "2024-01-02T09:00:00Z",
            "count": 12, "observedLanes": 2, "source": "simulated"}


class AppTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.api = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.api.aclose)

    async def test_storage_requires_local_emulator(self):
        local_client.cache_clear()
        self.addCleanup(local_client.cache_clear)
        with patch.dict(os.environ, FIRESTORE_EMULATOR_HOST=""):
            self.assertEqual((await self.api.get("/roads/test/readings")).status_code, 503)
            self.assertEqual((await self.api.get("/")).status_code, 200)

    async def test_invalid_observations_and_limits(self):
        body = reading("Test Road")
        future = datetime.now(timezone.utc).date() + timedelta(days=2)
        for changes in ({"count": True}, {"count": -1}, {"count": 1.5}, {"count": None},
                        {"observedLanes": 0}, {"observedLanes": True}, {"speedKmh": -0.1},
                        {"windowEnd": "2024-01-02T09:01:00Z"}, {"windowEnd": f"{future}T09:00:00Z"},
                        {"windowEnd": "2024-01-02T09:00:00"}, {"roadId": "r/sub"},
                        {"source": "unknown"}):
            with self.subTest(changes=changes):
                res = await self.api.post("/traffic/readings", json=body | changes)
                self.assertEqual(res.status_code, 422)
        for field in ("count", "observedLanes", "source", "roadId", "deviceId", "windowEnd"):
            payload = body.copy()
            del payload[field]
            self.assertEqual((await self.api.post("/traffic/readings", json=payload)).status_code, 422)
        for limit in (0, 289):
            self.assertEqual((await self.api.get(f"/roads/test/readings?limit={limit}")).status_code, 422)

    @unittest.skipUnless(os.environ.get("FIRESTORE_EMULATOR_HOST"), "requires local Firestore emulator")
    async def test_firestore_retries_zero_conflict_and_recent_history(self):
        road = f"Test Road {uuid4().hex}"
        original = reading(road)
        res = await self.api.post("/traffic/readings", json=original)
        self.assertEqual((res.status_code, res.json()), (201, {"created": True}))
        replay = original | {"windowEnd": "2024-01-02T14:30:00+05:30"}
        res = await self.api.post("/traffic/readings", json=replay)
        self.assertEqual((res.status_code, res.json()), (200, {"created": False}))
        self.assertEqual((await self.api.post("/traffic/readings", json=replay | {"count": 10})).status_code, 409)
        history = (await self.api.get(f"/roads/{road}/readings")).json()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["count"], 12)
        self.assertEqual(history[0]["flowVehHourLane"], 72)
        self.assertEqual(history[0]["observedLanes"], 2)
        self.assertIsNone(history[0]["speedKmh"])

        zero = original | {"count": 0, "source": "measured", "windowEnd": "2024-01-02T09:10:00Z"}
        earlier = original | {"windowEnd": "2024-01-02T09:05:00Z", "speedKmh": 28.5}
        for payload in (zero, earlier, original | {"roadId": road + " B"}):
            self.assertEqual((await self.api.post("/traffic/readings", json=payload)).status_code, 201)
        latest = (await self.api.get(f"/roads/{road}/readings?limit=2")).json()
        self.assertEqual([row["count"] for row in latest], [0, 12])
        self.assertEqual([row["speedKmh"] for row in latest], [None, 28.5])
        self.assertEqual(latest[0]["source"], "measured")
        self.assertEqual([datetime.fromisoformat(row["windowEnd"]).isoformat() for row in latest],
                         ["2024-01-02T09:10:00+00:00", "2024-01-02T09:05:00+00:00"])
        self.assertEqual(len((await self.api.get(f"/roads/{road}/readings")).json()), 3)
