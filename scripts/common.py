"""Start a BRouter server for each segment folder and send requests to it."""
import json
import math
import os
import subprocess
import time
import urllib.error
import urllib.request

JAVA = os.path.join(os.environ["JAVA_HOME"], "bin", "java") if os.environ.get("JAVA_HOME") else "java"
# JVM options from misc/scripts/standalone/server.sh
OPTS = "-Xmx128M -Xms128M -Xmn8M -DmaxRunningTime=300 -DuseRFCMimeType=false -DusePOSTRequests=false".split()

# The profiles that are compared, with the route tags each of them reads
NAMES = {
    "trekking": [f"route_bicycle_{n}" for n in ("icn", "ncn", "rcn", "lcn")],
    "hiking-mountain": [f"route_hiking_{n}" for n in ("iwn", "nwn", "rwn", "lwn", "")] + [f"route_foot_{n}" for n in ("nwn", "rwn", "lwn", "")],
}


class Server:
    def __init__(self, jar, segments, profiles, port):
        self.url = f"http://127.0.0.1:{port}/brouter"
        self.process = subprocess.Popen(
            [JAVA, *OPTS, "-cp", jar, "btools.server.RouteServer", segments, profiles, "customprofiles", str(port), "1", "127.0.0.1"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2).read()
                return
            except urllib.error.HTTPError:
                return
            except OSError:
                time.sleep(0.1)
        raise RuntimeError("server did not start")

    def get(self, points, profile):
        lonlats = "|".join(f"{lon:.6f},{lat:.6f}" for lon, lat in points)
        url = f"{self.url}?lonlats={lonlats}&profile={profile}&alternativeidx=0&format=geojson"
        started = time.perf_counter()
        try:
            body = urllib.request.urlopen(url, timeout=600).read()
        except urllib.error.HTTPError as e:
            if e.code != 400:  # 400 means that BRouter found no route
                raise
            body = e.read()
        return body, (time.perf_counter() - started) * 1000

    def route(self, points, profile):
        """The route as a dict. If BRouter found none, the dict only has its message."""
        body, _ = self.get(points, profile)
        if not body.startswith(b"{"):
            return {"error": body.decode().strip()}
        feature = json.loads(body)["features"][0]
        p = feature["properties"]
        head, *rows = p["messages"]
        tags, dist = head.index("WayTags"), head.index("Distance")
        return {
            "length": int(p["track-length"]), "cost": int(p["cost"]),
            "coordinates": [tuple(c[:2]) for c in feature["geometry"]["coordinates"]],
            "ways": [(int(r[dist]), r[tags]) for r in rows],
        }

    def stop(self):
        self.process.terminate()
        self.process.wait()


def on_route(route, *names):
    """Metres of a route on ways that have one of the given route tags."""
    return sum(d for d, tags in route["ways"] if any(f"{n}=yes" in tags.split() for n in names))


def km(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])), a[1] - b[1]) * 111.2
