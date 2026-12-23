import os
import tempfile
import time
import unittest

from webapp import runs

NOON = time.mktime((2026, 12, 23, 12, 0, 0, 0, 0, -1))


class RunsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "runs.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_a_restart_keeps_the_day(self):
        r = runs.Runs(self.path)
        midnight, restart = NOON - 12 * 3600, NOON + 3600
        sim = {"at": NOON - 60, "dungeon": 289, "dungeonName": "Scholomance", "level": 60, "bots": 5, "durationS": 900}
        r.note(NOON, sim={"today": {"since": midnight, "runs": 40, "bossKills": 200}, "last": [sim]})
        r.note(NOON + 15, sim={"today": {"since": midnight, "runs": 41, "bossKills": 205}, "last": [sim]})
        r = runs.Runs(self.path)                   # the dashboard restarts too
        r.note(NOON + 4000, sim={"today": {"since": restart, "runs": 2, "bossKills": 9}, "last": []})
        day = r.today(NOON + 4000)
        self.assertEqual((day["sim"]["runs"], day["sim"]["bossKills"]), (43, 214))
        self.assertEqual(day["byDungeon"][0]["sim"], 1)     # seen twice, kept once
        self.assertEqual(day["byBand"], [{"band": 5, "runs": 0, "cleared": 0, "wipes": 0, "sim": 1}])
        self.assertEqual(r.today(NOON + 86400)["sim"], {})

    def test_more_than_the_last_eight(self):
        r = runs.Runs(self.path)
        for i in range(20):
            r.note(NOON + i, bg={"today": {"since": NOON - 100, "matches": i + 1}, "last": [
                {"at": NOON + i, "bg": 30 if i % 4 == 0 else 489, "bgName": "Alterac Valley" if i % 4 == 0 else "Warsong Gulch",
                 "levelMin": 60, "bots": 20, "winner": "horde"}]})
        self.assertEqual([(b["bgName"], b["matches"], b["horde"]) for b in r.today(NOON + 30)["byBg"]], [("Warsong Gulch", 15, 15), ("Alterac Valley", 5, 5)])

    def test_somebody_seen_once_is_no_run_and_no_name_is_kept(self):
        r = runs.Runs(self.path)
        real = lambda i, start, end, **k: dict({"instance": i, "map": 230, "dungeonName": "Blackrock Depths", "level": 55, "startedAt": start, "endedAt": end,
                                                "leader": "Somebody", "result": "left", "bossesKilled": 0, "wipes": 0}, **k)
        r.note(NOON, real={"today": {"since": NOON - 5000, "runs": 2}, "last": [real(1, NOON - 900, NOON - 900), real(2, NOON - 900, NOON - 10, result="clear", bossesKilled=3)]})
        day = r.today(NOON)
        self.assertEqual(day["real"]["runs"], 1)
        self.assertEqual((day["byDungeon"][0]["runs"], day["byDungeon"][0]["cleared"], day["byDungeon"][0]["medianS"]), (1, 1, 890))
        with open(self.path, encoding="utf-8") as handle:
            self.assertNotIn("Somebody", handle.read())

    def test_the_database_gives_a_least_number(self):
        r = runs.Runs(self.path)
        day = r.today(NOON, 1351)
        self.assertEqual((day["sim"]["runs"], day["sim"]["atLeast"]), (271, True))
        r.note(NOON, sim={"today": {"since": NOON - 60, "runs": 300}})
        self.assertNotIn("atLeast", r.today(NOON, 1351)["sim"])


if __name__ == "__main__":
    unittest.main()
