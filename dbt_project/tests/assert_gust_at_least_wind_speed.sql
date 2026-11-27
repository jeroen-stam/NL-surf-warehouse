select
    station_id,
    observed_at_utc,
    wind_speed_ms,
    wind_gust_ms
from {{ ref('stg_knmi__wind') }}
where wind_gust_ms < wind_speed_ms
