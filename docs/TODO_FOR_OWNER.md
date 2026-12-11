# Owner verification checklist

Replace each `TODO_VERIFY` below only after checking the relevant source
catalogue and recording the chosen metadata and licence.

* `ingestion/config/stations.yml`
  * `rws.quantities[].compartiment_code`
  * `rws.quantities[].eenheid_code`
  * `rws.quantities[].meetapparaat_code`
  * `rws.quantities[].grootheid_code` (including Hm0 / significant wave height,
    wave period, water level, and water temperature series)
  * `rws.quantities[].locatie_code`
  * `rws.quantities[].expected_unit` (must match the source series unit)
  * `knmi.open_data.dataset_name`
  * `knmi.open_data.version`
  * `knmi.open_data.file_format`
  * `knmi.open_data.filename_date_regex`
  * `knmi.open_data.filename_date_format`
  * `knmi.stations[].station_id`
  * `knmi.stations[].name`
  * `knmi.csv_columns.station_id`
  * `knmi.csv_columns.timestamp`
  * `knmi.csv_columns.wind_speed_ms`
  * `knmi.csv_columns.wind_direction_degrees`
  * `knmi.csv_columns.wind_gust_ms`
  * `knmi.csv_columns.air_temperature_c`
  * `knmi.csv_units.wind_speed_ms`
  * `knmi.csv_units.wind_direction_degrees`
  * `knmi.csv_units.wind_gust_ms`
  * `knmi.csv_units.air_temperature_c`
  * Confirm KNMI dataset file format and configured variable column names
    against the selected dataset's metadata.
* `dbt_project/seeds/spots.csv`
  * Replace the first row's fixture-only station mappings and synthetic
    `shore_normal_degrees` value with verified production values.
  * Replace the `TODO_VERIFY` wave/wind station mappings for the other spots.
  * Replace each illustrative `shore_normal_degrees` value with a verified
    coastline normal, measured clockwise from true north and pointing seaward.
  * Confirm spot names and coast-section labels are appropriate.
* Confirm applicable Rijkswaterstaat and KNMI data licences/attribution for
  use in a public portfolio and any downstream dashboard.
* Validate the surfability thresholds and the minimum score for "surfable"
  with a domain expert before publishing score interpretations.

Do not enable the scheduled live-refresh workflow before completing this list.
