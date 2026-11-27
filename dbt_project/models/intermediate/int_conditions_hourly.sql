with wave_hourly as (
    select
        station_id,
        {{ dbt.date_trunc('hour', 'observed_at_utc') }} as condition_hour_utc,
        avg(
            case when quantity_name = 'wave_height' then measurement_value end
        ) as wave_height_m,
        avg(
            case when quantity_name = 'wave_period' then measurement_value end
        ) as wave_period_s,
        avg(
            case when quantity_name = 'water_level' then measurement_value end
        ) as water_level_m,
        avg(
            case when quantity_name = 'water_temperature' then measurement_value end
        ) as water_temperature_c
    from {{ ref('stg_rws__waves') }}
    where not is_impossible_value
    group by 1, 2
),

wind_hourly as (
    select
        station_id,
        {{ dbt.date_trunc('hour', 'observed_at_utc') }} as condition_hour_utc,
        avg(wind_speed_ms) as wind_speed_ms,
        avg(wind_direction_degrees) as wind_direction_degrees,
        max(wind_gust_ms) as wind_gust_ms,
        avg(air_temperature_c) as air_temperature_c
    from {{ ref('stg_knmi__wind') }}
    where not is_impossible_value
    group by 1, 2
),

candidate_hours as (
    select
        station_map.spot_id,
        waves.condition_hour_utc
    from {{ ref('int_station_spot_map') }} as station_map
    inner join wave_hourly as waves
        on station_map.wave_station_id = waves.station_id
    union
    select
        station_map.spot_id,
        wind.condition_hour_utc
    from {{ ref('int_station_spot_map') }} as station_map
    inner join wind_hourly as wind
        on station_map.wind_station_id = wind.station_id
)
select
    candidates.spot_id,
    candidates.condition_hour_utc,
    waves.wave_height_m,
    waves.wave_period_s,
    waves.water_level_m,
    waves.water_temperature_c,
    wind.wind_speed_ms,
    wind.wind_direction_degrees,
    wind.wind_gust_ms,
    wind.air_temperature_c,
    waves.station_id is null or wind.station_id is null as has_gap
from candidate_hours as candidates
inner join {{ ref('int_station_spot_map') }} as station_map
    on candidates.spot_id = station_map.spot_id
left join wave_hourly as waves
    on
        candidates.condition_hour_utc = waves.condition_hour_utc
        and station_map.wave_station_id = waves.station_id
left join wind_hourly as wind
    on
        candidates.condition_hour_utc = wind.condition_hour_utc
        and station_map.wind_station_id = wind.station_id
