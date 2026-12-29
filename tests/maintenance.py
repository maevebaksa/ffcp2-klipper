"""Run with python3 -B -m unittest tests.maintenance."""
import unittest
from unittest.mock import patch
from host import maintenance as m


class Maintenance(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.s = {"idle_timeout": {"state": "Idle"}, "print_stats": {"state": "standby"},
                  "pause_resume": {"is_paused": False}, "virtual_sdcard": {"is_active": False},
                  "heaters": {"available_heaters": ["heater_bed", "extruder", "extruder1"]}}
        for heater in self.s["heaters"]["available_heaters"]:
            self.s[heater] = {"target": 0, "power": 0, "temperature": 24}
        self.queue = {"queue_state": "ready", "queued_jobs": []}
        self.k = {"branch": "klipper", "owner": "maevebaksa", "repo_name": "ffcp2-klipper",
                  "remote_alias": "origin", "is_valid": True, "detached": False,
                  "channel": "dev", "pristine": True, "commits_behind_count": 1}
        self.apps = {"klipper": self.k, "moonraker": dict(self.k),
                     "system": {"package_count": 1},
                     "mainsail": {"is_valid": True, "version": "1", "remote_version": "2"}}
        self.status = {"busy": False, "version_info": self.apps}
        self.info = {"klippy_state": "ready"}
        stub = patch.object(m, "api", self.api)
        stub.start()
        self.addCleanup(stub.stop)
        clock = patch.object(m.time, "sleep")
        self.sleep = clock.start()
        self.addCleanup(clock.stop)

    def api(self, path, body=None):
        if path == "/server/info":
            return self.info
        if path == "/server/job_queue/status":
            return self.queue
        if path.startswith("/printer/objects/query?"):
            return {"status": self.s}
        if path in ("/machine/update/refresh", "/machine/update/status"):
            return self.status
        self.assertEqual(path, "/machine/update/upgrade")
        self.calls.append(body["name"])
        return "ok"

    def test_order(self):
        m.maintain()
        self.assertFalse(self.calls)
        m.maintain(True)
        self.assertEqual(self.calls, ["mainsail", "klipper", "moonraker"])
        self.calls.clear()
        m.maintain(True, True)
        self.assertEqual(self.calls, ["system", "mainsail", "klipper", "moonraker"])

    def test_interlocks(self):
        for obj, key, value in [
            (self.info, "klippy_state", "shutdown"), (self.queue, "queued_jobs", [1]),
            (self.s["print_stats"], "state", "paused"), (self.s["print_stats"], "state", "printing"),
            (self.s["virtual_sdcard"], "is_active", True), (self.s["pause_resume"], "is_paused", True),
            (self.s["idle_timeout"], "state", "Ready"), (self.s["extruder1"], "target", 180),
            (self.s["heater_bed"], "temperature", 40), (self.s["extruder"], "power", .2),
            (self.s["heaters"], "available_heaters", []), (self.status, "busy", True),
            (self.k, "branch", "main"), (self.k, "pristine", False), (self.k, "detached", True)
        ]:
            with self.subTest(key=key, value=value), patch.dict(obj, {key: value}):
                self.assertRaises(m.Skip, m.maintain, True)
                self.assertFalse(self.calls)

    def test_new_print(self):
        self.sleep.side_effect = lambda _: self.s["print_stats"].update(state="printing")
        self.assertRaises(m.Skip, m.maintain, True)
        self.assertFalse(self.calls)

    def test_missing_status(self):
        del self.s["extruder1"]
        self.assertRaises(KeyError, m.maintain, True)
        self.assertFalse(self.calls)
