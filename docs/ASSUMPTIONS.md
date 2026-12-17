# Assumptions

## Time

* Facts are hourly, keyed on the **start** of the UTC hour.
* RWS timestamps carry an explicit offset (`+01:00`) and 10-minute values
  are averaged into the hour that contains them.
* KNMI `HH` marks the end of the hourly interval in UT; staging subtracts one
  hour. Naive timestamps (only from untyped sources) are read as
  Europe/Amsterdam local time.

## Waves (RWS)

* Hollandse Kust Zuid platform Alpha is the only active RWS wave station
  between Hoek van Holland and IJmuiden (checked 2026-12-17); Zandmotor,
  Meetpost Noordwijk, and Noordwijk 2 km returned no recent data. Both spots
  use Alpha, ~14 km offshore, so nearshore effects (sandbanks, harbour
  refraction, tide) are not captured.
* Wave height is Hm0 in the 30-500 mHz band (`F003-050`); period is T1/3,
  which reads ~1.5 s higher than Tm02 and is closer to how surfers quote
  period. Neither is peak period (Tp).
* Values are stored raw in source units and converted in staging (cm to m).
* Only RWS quality code 0 is used; code 99 rows (e.g. 999.99 m) are flagged
  both by the quality filter and by per-quantity physical bounds.
* Most RWS observations are `Ongecontroleerd` (not yet validated) at load
  time; a re-load of the same range picks up later corrections.

## Wind (KNMI)

* Spot wind is an inverse-distance interpolation of Hoek van Holland (330)
  and IJmuiden (225); see ADR 0005. IJmuiden has no thermometer, so air
  temperature effectively comes from 330.
* Calm (DD=0) and variable (DD=990) hours have no direction; below the
  seeded calm speed the wind class is `calm` regardless.

## Spots and scoring

* Offshore sectors are local knowledge from the owner: Scheveningen Noord
  NE-SW (harbour mole shelters SW), Katwijk NE-S. Compass points are read as
  their full 45-degree buckets (SW = 202.5-247.5), so Scheveningen is
  offshore from 22.5 to 247.5 and Katwijk from 22.5 to 202.5.
* Onshore is shore normal +/- 45 degrees; other wind from the sea side
  (45-90 degrees off the normal) is `side_onshore`. For scoring both
  side-onshore and along-shore wind are side_light or side_hard by speed.
  Shore normals were measured from coastline coordinates.
* Validation against real sessions is logged in `docs/VALIDATION.md`.
* Onshore sectors were confirmed as roughly right by the owner (2026-12-17).
* `is_surfable` requires daylight: solar elevation at the middle of the hour
  at or above -6 degrees (civil twilight, i.e. first light), from the NOAA
  solar position equations. The score itself ignores daylight so conditions
  remain visible at night.
* The surfability score follows the nl-surf-forecast app (ADR 0006): 0-5,
  surfable from 3. Tide, current and the long-period penalty are not yet
  included. Hm0 is measured ~14 km offshore and may overstate nearshore
  wave height.
