"""Derive shore normals and harbour-mole shelter sectors from OpenStreetMap.

Reproduces the wind sectors in dbt_project/seeds/spots.csv (see ADR 0007):

* Shore normal: principal direction of the OSM coastline within 1.5 km of
  the spot; OSM coastlines keep land on the left, so the sea is on the right.
* Land (offshore) sector: the half-plane on the land side of the coastline,
  i.e. shore normal + 90 to shore normal + 270 degrees, clockwise.
* Shelter sector: bearings from positions in the surf zone to every vertex
  of the Scheveningen harbour moles; wind from those bearings passes over
  the mole before reaching the water.

Run manually (needs network): python scripts/derive_spot_geometry.py
Map data (c) OpenStreetMap contributors, ODbL.
"""

from __future__ import annotations

import math

import requests

from ingestion.common import request_with_retry

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
QUERY = """[out:json][timeout:60];
(way["natural"="coastline"](52.05,4.18,52.25,4.45);
 way["man_made"="breakwater"](52.09,4.24,52.12,4.29););
out geom;"""
EARTH_RADIUS_KM = 6371.0
LAT0 = 52.15
HARBOUR_MOUTH = (52.1035, 4.2560)  # between the Scheveningen harbour moles

Point = tuple[float, float]


def to_xy(point: Point) -> tuple[float, float]:
    """Equirectangular projection to local kilometres (fine at this scale)."""
    lat, lon = point
    return (
        math.radians(lon) * EARTH_RADIUS_KM * math.cos(math.radians(LAT0)),
        math.radians(lat) * EARTH_RADIUS_KM,
    )


def to_latlon(x: float, y: float) -> Point:
    return (
        math.degrees(y / EARTH_RADIUS_KM),
        math.degrees(x / (EARTH_RADIUS_KM * math.cos(math.radians(LAT0)))),
    )


def bearing(origin: Point, target: Point) -> float:
    (x1, y1), (x2, y2) = to_xy(origin), to_xy(target)
    return (math.degrees(math.atan2(x2 - x1, y2 - y1)) + 360) % 360


def shore_normal(coast: list[Point], center: Point, radius_km: float = 1.5) -> float:
    """Seaward normal from a principal-axis fit of nearby coastline vertices."""
    near = [p for p in coast if math.dist(to_xy(p), to_xy(center)) <= radius_km]
    xy = [to_xy(p) for p in near]
    mean_x = sum(x for x, _ in xy) / len(xy)
    mean_y = sum(y for _, y in xy) / len(xy)
    sxx = sum((x - mean_x) ** 2 for x, _ in xy)
    syy = sum((y - mean_y) ** 2 for _, y in xy)
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in xy)
    along = (90 - math.degrees(0.5 * math.atan2(2 * sxy, sxx - syy))) % 360
    way_direction = bearing(near[0], near[-1])
    if abs((along - way_direction + 540) % 360 - 180) > 90:
        along = (along + 180) % 360
    return (along + 90) % 360


def main() -> None:
    response = request_with_retry(
        requests.Session(),
        "POST",
        OVERPASS_URL,
        retries=5,
        backoff_seconds=5,
        data={"data": QUERY},
        headers={"User-Agent": "nl-surf-warehouse-geometry-script"},
        timeout=120,
    )
    elements = response.json()["elements"]
    coast: list[Point] = []
    moles: list[Point] = []
    for element in elements:
        points = [(node["lat"], node["lon"]) for node in element["geometry"]]
        if element["tags"].get("natural") == "coastline" and len(points) > 300:
            coast = points  # the long way from Noordwijk to the harbour
        elif element["tags"].get("man_made") == "breakwater" and any(
            math.dist(to_xy(p), to_xy(HARBOUR_MOUTH)) < 0.6 for p in points
        ):
            moles.extend(points)

    spots = {"scheveningen_noord": (52.1047, 4.2613), "katwijk": (52.2065, 4.3895)}
    for spot, position in spots.items():
        normal = shore_normal(coast, position)
        land_from, land_to = (normal + 90) % 360, (normal + 270) % 360
        print(
            f"{spot}: shore normal {normal:.0f}, land sector {land_from:.0f}"
            f" -> {land_to:.0f}, onshore {normal - 45:.0f} -> {(normal + 45) % 360:.0f}"
        )

    # Shelter by the harbour moles, seen from the surf zone north of them.
    normal = shore_normal(coast, spots["scheveningen_noord"])
    root = min(coast, key=lambda c: min(math.dist(to_xy(c), to_xy(m)) for m in moles))
    rx, ry = to_xy(root)
    along_x, along_y = (
        math.sin(math.radians(normal + 90)),
        math.cos(math.radians(normal + 90)),
    )
    out_x, out_y = math.sin(math.radians(normal)), math.cos(math.radians(normal))
    print("metres north of mole, metres offshore: mole shelter sector")
    for along_m in (100, 300, 500, 800):
        for offshore_m in (50, 150):
            position = to_latlon(
                rx + (along_x * along_m + out_x * offshore_m) / 1000,
                ry + (along_y * along_m + out_y * offshore_m) / 1000,
            )
            # Angles relative to SW avoid wrapping through north.
            relative = sorted(
                (bearing(position, m) - 225 + 180) % 360 - 180 for m in moles
            )
            print(
                f"  {along_m:4d} m, {offshore_m:3d} m: "
                f"{(relative[0] + 225) % 360:.0f} -> {(relative[-1] + 225) % 360:.0f}"
            )


if __name__ == "__main__":
    main()
