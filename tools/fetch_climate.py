#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""도시별 월평균 기온·강수를 Open-Meteo 재분석(archive)에서 받아 climate.json 으로 저장한다.

- 대상: tools/build_cities.py 의 CITIES 와 같은 20곳 좌표/시간대
- 기간: 2025-01-01 ~ 2025-12-31 (완결된 1년)
- 출력: climate.json  [{m, tmax, tmin, pr}, ...] × 12
- 사용: python3 tools/fetch_climate.py
"""
import json
import os
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

POINTS = [
    ("tokyo", 35.6595, 139.7005, "Asia/Tokyo"), ("osaka", 34.6687, 135.5013, "Asia/Tokyo"),
    ("fukuoka", 33.5912, 130.3986, "Asia/Tokyo"), ("sapporo", 43.0553, 141.353, "Asia/Tokyo"),
    ("kyoto", 35.0037, 135.7752, "Asia/Tokyo"), ("okinawa", 26.2125, 127.6797, "Asia/Tokyo"),
    ("kanazawa", 36.5622, 136.6626, "Asia/Tokyo"), ("taipei", 25.0275, 121.5866, "Asia/Taipei"),
    ("hongkong", 22.2936, 114.1722, "Asia/Hong_Kong"), ("danang", 16.0544, 108.2478, "Asia/Ho_Chi_Minh"),
    ("nhatrang", 12.2388, 109.1967, "Asia/Ho_Chi_Minh"), ("bangkok", 13.744, 100.551, "Asia/Bangkok"),
    ("singapore", 1.283, 103.851, "Asia/Singapore"), ("cebu", 10.3157, 123.8854, "Asia/Manila"),
    ("bali", -8.7963, 115.176, "Asia/Makassar"), ("paris", 48.8584, 2.2945, "Europe/Paris"),
    ("london", 51.5055, -0.09, "Europe/London"), ("rome", 41.896, 12.4824, "Europe/Rome"),
    ("newyork", 40.758, -73.9855, "America/New_York"), ("losangeles", 34.1016, -118.3267, "America/Los_Angeles"),
]


def fetch(points):
    out = {}
    for i in range(0, len(points), 10):
        grp = points[i:i + 10]
        q = {
            "latitude": ",".join(str(p[1]) for p in grp),
            "longitude": ",".join(str(p[2]) for p in grp),
            "start_date": "2025-01-01",
            "end_date": "2025-12-31",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": ",".join(p[3] for p in grp),
        }
        url = "https://archive-api.open-meteo.com/v1/archive?" + urllib.parse.urlencode(q, safe=",")
        with urllib.request.urlopen(url, timeout=180) as r:
            data = json.load(r)
        if isinstance(data, dict):
            data = [data]
        for p, d in zip(grp, data):
            out[p[0]] = d.get("daily")
    return out


def summarize(daily):
    dates, mx, mn, pr = daily["time"], daily["temperature_2m_max"], daily["temperature_2m_min"], daily["precipitation_sum"]
    months = {m: {"max": [], "min": [], "pr": 0.0} for m in range(1, 13)}
    for i, ds in enumerate(dates):
        m = int(ds[5:7])
        if mx[i] is not None:
            months[m]["max"].append(mx[i])
        if mn[i] is not None:
            months[m]["min"].append(mn[i])
        if pr[i] is not None:
            months[m]["pr"] += pr[i]
    rows = []
    for m in range(1, 13):
        a = months[m]
        rows.append({
            "m": m,
            "tmax": round(sum(a["max"]) / len(a["max"]), 1) if a["max"] else None,
            "tmin": round(sum(a["min"]) / len(a["min"]), 1) if a["min"] else None,
            "pr": round(a["pr"], 1),
        })
    return rows


def main():
    raw = fetch(POINTS)
    clim = {k: summarize(v) for k, v in raw.items()}
    path = os.path.join(ROOT, "climate.json")
    json.dump(clim, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", path, len(clim), "cities")


if __name__ == "__main__":
    main()
