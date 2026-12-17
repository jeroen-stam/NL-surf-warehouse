# ADR 0007: Spot wind sectors derived from OpenStreetMap

## Context

Offshore sectors were first entered from the owner's description in compass
points ("SW to NE" at Scheveningen Noord, "S to NE" at Katwijk). That leaves
the exact boundaries open, and the seeded spot coordinates turned out to be
~200-300 m inland.

## Decision

Derive the geometry from OpenStreetMap with
`scripts/derive_spot_geometry.py`:

* Shore normal from a principal-axis fit of the coastline within 1.5 km of
  the spot (OSM coastlines keep land on the left): 315 degrees at
  Scheveningen Noord, 301 at Katwijk.
* Offshore = the land half-plane (normal + 90 to normal + 270): 45-225 at
  Scheveningen Noord, 31-211 at Katwijk.
* At Scheveningen Noord, add the bearings covered by the two harbour moles
  as seen from the surf zone. The sector shrinks with distance from the
  mole: about 170-260 at 300 m and 185-250 at 500 m. The offshore sector
  is extended to 255, covering the peak 300-500 m north of the mole.
* Onshore = shore normal +/- 45 degrees; the rest of the sea side is
  side-onshore.
* Spot coordinates moved to the surf zone (~100-150 m off the waterline).

## Consequences

The sectors are reproducible from public data and match the owner's
description: SW-NE at Scheveningen Noord, S-NE at Katwijk. Shelter is
geometric only: it ignores the mole's height, the wind's flow around it,
and the extra shelter close to the mole (up to ~290 within 100 m).
Map data (c) OpenStreetMap contributors, ODbL.
