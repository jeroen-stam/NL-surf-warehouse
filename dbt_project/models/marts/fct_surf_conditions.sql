{{ config(
    materialized='incremental',
    unique_key=['spot_id', 'condition_hour_utc'],
    incremental_strategy='merge',
    on_schema_change='fail'
) }}

with
{% if is_incremental() %}
    -- Reprocess a 3-day window: KNMI hourly data lands with a lag, so
    -- hours first loaded with a gap get completed on later runs.
    loaded as (
        select max(previous_fact.condition_hour_utc) as max_hour
        from {{ this }} as previous_fact
    ),
{% endif %}

conditions as (
    select hourly.*
    from {{ ref('int_conditions_hourly') }} as hourly
    {% if is_incremental() %}
        cross join loaded
        where
            loaded.max_hour is null
            or hourly.condition_hour_utc >= {{ dbt.dateadd('day', -3, 'loaded.max_hour') }}
    {% endif %}
),

classified as (
    select
        conditions.*,
        rules.rule_name,
        rules.min_wave_height_m,
        rules.max_wave_height_m,
        rules.min_period_s,
        rules.max_wind_speed_ms,
        rules.allowed_wind_classes,
        rules.wave_weight,
        rules.period_weight,
        rules.wind_weight,
        rules.surfable_score_threshold,
        rules.min_sun_elevation_degrees,
        {{ solar_elevation_degrees(
            'conditions.condition_hour_utc', 'spot.latitude', 'spot.longitude'
        ) }} as sun_elevation_degrees,
        {{ wind_class(
            'conditions.wind_direction_degrees',
            'conditions.wind_speed_ms',
            'spot.offshore_from_degrees',
            'spot.offshore_to_degrees',
            'spot.onshore_from_degrees',
            'spot.onshore_to_degrees',
            'spot.shore_normal_degrees',
            'rules.calm_wind_speed_ms'
        ) }} as wind_class
    from conditions
    inner join {{ ref('dim_spot') }} as spot
        on conditions.spot_id = spot.spot_id
    cross join {{ ref('surfability_rules') }} as rules
),

scored as (
    select
        *,
        {{ surfability_score(
            'wave_height_m',
            'wave_period_s',
            'wind_speed_ms',
            'wind_class',
            'classified'
        ) }} as surfability_score
    from classified
)

select
    spot_id,
    condition_hour_utc,
    wave_height_m,
    wave_period_s,
    water_temperature_c,
    wind_speed_ms,
    wind_direction_degrees,
    wind_gust_ms,
    air_temperature_c,
    wind_station_count,
    has_gap,
    rule_name,
    wind_class,
    surfability_score,
    sun_elevation_degrees,
    wind_class = 'offshore' as is_offshore,
    sun_elevation_degrees >= min_sun_elevation_degrees as is_daylight,
    surfability_score >= surfable_score_threshold
    and not has_gap
    and sun_elevation_degrees >= min_sun_elevation_degrees as is_surfable
from scored
