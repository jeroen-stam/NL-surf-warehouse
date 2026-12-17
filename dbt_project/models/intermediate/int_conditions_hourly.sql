with spots as (
    select
        cast(spot_id as {{ dbt.type_string() }}) as spot_id,
        cast(wave_station_id as {{ dbt.type_string() }}) as wave_station_id
    from {{ ref('spots') }}
),

wave_hourly as (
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
            case when quantity_name = 'water_temperature' then measurement_value end
        ) as water_temperature_c
    from {{ ref('stg_rws__waves') }}
    where not is_impossible_value and is_quality_accepted
    group by 1, 2
),

spot_waves as (
    select
        spots.spot_id,
        waves.condition_hour_utc,
        waves.wave_height_m,
        waves.wave_period_s,
        waves.water_temperature_c
    from spots
    inner join wave_hourly as waves
        on spots.wave_station_id = waves.station_id
),

spot_wind as (
    select
        weights.spot_id,
        wind.hour_start_utc as condition_hour_utc,
        {{ weighted_mean('wind.wind_speed_ms', 'weights.idw_weight') }} as wind_speed_ms,
        {{ weighted_circular_mean_degrees('wind.wind_direction_degrees', 'weights.idw_weight') }}
            as wind_direction_degrees,
        {{ weighted_mean('wind.wind_gust_ms', 'weights.idw_weight') }} as wind_gust_ms,
        {{ weighted_mean('wind.air_temperature_c', 'weights.idw_weight') }}
            as air_temperature_c,
        count(*) as wind_station_count
    from {{ ref('int_spot_wind_station_weights') }} as weights
    inner join {{ ref('stg_knmi__wind') }} as wind
        on weights.wind_station_id = wind.station_id
    where not wind.is_impossible_value
    group by 1, 2
),

candidate_hours as (
    select
        spot_id,
        condition_hour_utc
    from spot_waves
    union
    select
        spot_id,
        condition_hour_utc
    from spot_wind
)

select
    candidates.spot_id,
    candidates.condition_hour_utc,
    spot_waves.wave_height_m,
    spot_waves.wave_period_s,
    spot_waves.water_temperature_c,
    spot_wind.wind_speed_ms,
    spot_wind.wind_direction_degrees,
    spot_wind.wind_gust_ms,
    spot_wind.air_temperature_c,
    coalesce(spot_wind.wind_station_count, 0) as wind_station_count,
    spot_waves.spot_id is null or spot_wind.spot_id is null as has_gap
from candidate_hours as candidates
left join spot_waves
    on
        candidates.spot_id = spot_waves.spot_id
        and candidates.condition_hour_utc = spot_waves.condition_hour_utc
left join spot_wind
    on
        candidates.spot_id = spot_wind.spot_id
        and candidates.condition_hour_utc = spot_wind.condition_hour_utc
