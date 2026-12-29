"""Optional single-printer maintenance via the local Moonraker API. Dry run by default."""
import argparse
import json
import sys
import time
from urllib.request import Request, build_opener, ProxyHandler


class Skip(Exception):
    pass


def api(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = Request("http://127.0.0.1:7125" + path, data=data,
                  headers={"Content-Type": "application/json"})
    with build_opener(ProxyHandler({})).open(req, timeout=1800) as response:
        return json.load(response)["result"]


def check_printer():
    if api("/server/info")["klippy_state"] != "ready":
        raise Skip("Klipper is unavailable")
    queue = api("/server/job_queue/status")
    if queue["queued_jobs"] != [] or queue["queue_state"] not in ("ready", "paused"):
        raise Skip("queue is occupied")
    heaters = {"extruder", "extruder1", "heater_bed"}
    query = "idle_timeout&print_stats&pause_resume&virtual_sdcard&heaters&extruder&extruder1&heater_bed"
    s = api("/printer/objects/query?" + query)["status"]
    if (s["idle_timeout"]["state"] != "Idle" or
            s["print_stats"]["state"] not in ("standby", "complete", "cancelled") or
            s["pause_resume"]["is_paused"] is not False or
            s["virtual_sdcard"]["is_active"] is not False):
        raise Skip("printer busy or paused")
    if set(s["heaters"]["available_heaters"]) != heaters:
        raise Skip("expected exactly two hotends and a bed")
    for name in heaters:
        h = s[name]
        if h["target"] != 0 or h["power"] != 0 or not 0 < h["temperature"] < 40:
            raise Skip(name + " active or outside idle temperature range")


def validate(result):
    if result["busy"] is not False:
        raise Skip("updater busy")
    apps = result["version_info"]
    kl = apps["klipper"]
    if (kl["branch"] != "klipper" or kl["channel"] != "dev" or
            kl["owner"] != "maevebaksa" or kl["repo_name"] != "ffcp2-klipper" or
            kl["remote_alias"] != "origin" or kl["pristine"] is not True or
            kl["detached"] is not False or kl["is_valid"] is not True):
        raise Skip("check Klipper branch, tracking and working tree")
    return apps


def pending(name, app):
    if name == "system":
        return app["package_count"] > 0
    if not app.get("is_valid") or app.get("is_dirty") or app.get("detached"):
        print("Skipping invalid or modified application", name)
        return False
    if "commits_behind_count" in app:
        return app["commits_behind_count"] > 0
    return app["remote_version"] not in ("", "?", None, app["version"])


def maintain(apply=False, system=False):
    check_printer()
    apps = validate(api("/machine/update/refresh", {}))
    names = [n for n in apps if n not in ("system", "klipper", "moonraker")]
    if system:
        names.insert(0, "system")
    names.extend(["klipper", "moonraker"])
    plan = [n for n in names if pending(n, apps[n])]
    print("Pending:", ", ".join(plan) or "none", flush=True)
    if not apply or not plan:
        return
    time.sleep(30)
    for name in plan:
        current = validate(api("/machine/update/status"))
        if not pending(name, current[name]):
            continue
        check_printer()
        print("Requesting update:", name, flush=True)
        if api("/machine/update/upgrade", {"name": name}) != "ok":
            raise RuntimeError("unexpected response upgrading " + name)
        if name == "klipper":
            # Do not chain another restart until Klippy has actually reconnected.
            for _ in range(24):
                time.sleep(5)
                if api("/server/info")["klippy_state"] == "ready":
                    break
            else:
                raise RuntimeError("Klipper did not reconnect, inspect klippy.log")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="install eligible software updates")
    parser.add_argument("--system", action="store_true", help="also include registered OS packages")
    args = parser.parse_args()
    try:
        maintain(args.apply, args.system)
    except Skip as e:
        print("Deferred:", e)
    except Exception as e:
        sys.exit("Maintenance stopped: " + str(e))
