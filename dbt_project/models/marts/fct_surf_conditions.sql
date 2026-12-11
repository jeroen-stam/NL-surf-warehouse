{{ config(
    materialized='incremental',
    unique_key=['spot_id', 'condition_hour_utc'],
    incremental_strategy='merge'
) }}

with conditions as (
    select hourly.*
    from {{ ref('int_conditions_hourly') }} as hourly
    {% if is_incremental() %}
        where hourly.condition_hour_utc >= (
            select coalesce(max(fact.condition_hour_utc), timestamp '1900-01-01')
            from {{ this }} as fact
        )
    {% endif %}
),

mapped as (
    select
        conditions.*,
        spot.shore_normal_degrees
    from conditions
    inner join {{ ref('dim_spot') }} as spot
        on conditions.spot_id = spot.spot_id
),

classified as (
    select
        *,
        {{ is_offshore('wind_direction_degrees', 'shore_normal_degrees') }}
            as is_offshore,
        {{ wind_class('wind_direction_degrees', 'shore_normal_degrees') }}
            as wind_class
    from mapped
),

scored as (
    select
        classified.spot_id,
        classified.condition_hour_utc,
        classified.wave_height_m,
        classified.wave_period_s,
        classified.water_level_m,
        classified.water_temperature_c,
        classified.wind_speed_ms,
        classified.wind_direction_degrees,
        classified.wind_gust_ms,
        classified.air_temperature_c,
        classified.has_gap,
        classified.shore_normal_degrees,
        classified.is_offshore,
        classified.wind_class,
        rules.rule_name,
        rules.surfable_score_threshold,
        {{ surfability_score(
            'wave_height_m',
            'wave_period_s',
            'wind_speed_ms',
            'wind_class',
            'rules'
        ) }} as surfability_score
    from classified
    cross join {{ ref('surfability_rules') }} as rules
)

select
    spot_id,
    condition_hour_utc,
    wave_height_m,
    wave_period_s,
    water_level_m,
    water_temperature_c,
    wind_speed_ms,
    wind_direction_degrees,
    wind_gust_ms,
    air_temperature_c,
    has_gap,
    rule_name,
    is_offshore,
    wind_class,
    surfability_score,
    surfability_score >= surfable_score_threshold and not has_gap as is_surfable
from scored
