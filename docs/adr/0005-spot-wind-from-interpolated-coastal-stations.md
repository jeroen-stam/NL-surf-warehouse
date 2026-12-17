# ADR 0005: Spot wind from interpolated coastal stations and per-spot sectors

## Context

No KNMI station sits at Scheveningen or Katwijk. The nearest coastal
stations are Hoek van Holland (330, ~16 km from Scheveningen) and IJmuiden
(225, ~44 km). Inland Voorschoten (215) is closer to both spots but read
~38% lower wind speeds than 330/225 over Sep-Dec 2026 (median ratio 0.62),
which would overstate clean, light-wind conditions. Directions at 215, 225,
and 330 differed by a median of ~10 degrees.

Offshore wind at a spot is also not a simple function of coastline angle:
the harbour mole at Scheveningen shelters SW wind, so Scheveningen Noord is
offshore from NE through SW, while Katwijk is offshore only from NE to S.

## Decision

* Interpolate spot wind from the coastal stations listed in
  `spot_wind_stations` with inverse-distance weights (1/d, haversine
  distance from seeded coordinates), computed in
  `int_spot_wind_station_weights`.
* Average speed, gust, and temperature as weighted means re-normalised over
  stations that reported; average direction as a weighted circular mean of
  unit vectors (an arithmetic mean of 350 and 10 degrees would give 180).
* Classify wind per spot with clockwise sectors seeded in `spots.csv`:
  offshore sectors from local surf knowledge, onshore sectors as the shore
  normal +/- 45 degrees, everything else cross, and `calm` below a seeded
  speed regardless of direction.

## Consequences

Each spot's wind is an explicit, auditable estimate rather than a borrowed
station reading; `wind_station_count` exposes hours where only one station
reported. Weights are geometric, not meteorological: a coastal sea breeze or
a front passing between the stations is not modelled. Changing to a single
station is a one-row change in `spot_wind_stations`.
