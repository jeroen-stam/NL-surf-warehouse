# Owner checklist

* [ ] Keep comparing `fct_surf_conditions` with your own sessions
      (log them in `docs/VALIDATION.md`).
* [ ] Confirm the side_light / side_hard quality scores in
      `wind_period_quality.csv` (not in the forecast app).
* [ ] Align offshore sectors between this repo and nl-surf-forecast
      (the app uses 200-250 + sheltered for Scheveningen Noord and 90-150
      for Katwijk).
* [x] Confirm the onshore sectors in `spots.csv` (derived from shore normals
      310 and 298 degrees).
* [ ] Add data attribution to the README/dashboard per the RWS and KNMI
      open-data terms before publishing screenshots.
* [x] Exclude night-time hours from `is_surfable` (civil twilight cut-off).
* [ ] Enable the scheduled refresh in CI once the score is tuned.
