# Assumptions

* A surf condition record has an hourly UTC timestamp. Naive source timestamps
  are interpreted as Europe/Amsterdam local time before conversion to UTC.
* Hourly wave values are averaged per station, hour, and quantity; wind fields
  are averaged per station and hour. Source quality flags remain available in
  raw data but have not yet been mapped to a common quality policy.
* The committed fixture identifiers and values are synthetic examples only;
  they do not represent real monitoring stations or validated measurements.
  The first seed spot maps to these synthetic fixture identifiers and uses a
  synthetic shore normal so the sample data exercises the complete dbt path.
  Replace these fixture-only values before any real-world use.
* KNMI Open Data is file-based and uses an Authorization header. The API base
  and file-list/download URL shapes were checked against the official
  documentation. The appropriate dataset, version, file encoding, station
  mapping, and variable mapping still require verification.
* The KNMI adapter currently accepts CSV files only. A non-CSV product is
  rejected explicitly until a format-specific parser is implemented.
  Live ingestion requires verified source columns and canonical units (m/s,
  degrees, and degC); a different source unit needs an explicit conversion.
* The `rws-waterinfo` package documents seven-field list requests and a
  `get_data` function. Source parameter codes and the precise returned-column
  set must be checked against the selected data series. Live ingestion rejects
  unconfigured quantities, locations, and returned unit codes.
* Spot geometry, coast section, and station relationships are intentionally
  unresolved in the seeds. Illustrative spot names are not claims about
  station coverage.
* Surfability scores are an explicit starter heuristic, not a validated
  forecast or safety assessment.
* CI does not call either source API. Python dependencies and dbt packages
  must be available to the CI runner; fixture execution itself is offline.
