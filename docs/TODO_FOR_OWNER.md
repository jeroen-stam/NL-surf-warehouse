# Owner checklist

* [ ] Compare `fct_surf_conditions` for Nov-Dec 2026 with your own sessions
      at Scheveningen and Katwijk, then tune `surfability_rules.csv`
      (thresholds, weights, calm speed, score cutoff).
* [x] Confirm the onshore sectors in `spots.csv` (derived from shore normals
      310 and 298 degrees).
* [ ] Add data attribution to the README/dashboard per the RWS and KNMI
      open-data terms before publishing screenshots.
* [x] Exclude night-time hours from `is_surfable` (civil twilight cut-off).
* [ ] Enable the scheduled refresh in CI once the score is tuned.
