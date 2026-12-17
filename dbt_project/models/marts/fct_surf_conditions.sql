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
        rules.flat_wave_height_m,
        rules.good_wave_height_m,
        rules.big_wave_height_m,
        rules.soft_height_score,
        rules.good_height_score,
        rules.big_height_score,
        rules.short_period_s,
        rules.long_period_s,
        rules.light_wind_speed_ms,
        rules.wind_period_weight,
        rules.wave_height_weight,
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

tiered as (
    select
        *,
        {{ surf_wind_category('wind_class', 'wind_speed_ms', 'light_wind_speed_ms') }}
            as wind_category,
        {{ surf_period_tier('wave_period_s', 'short_period_s', 'long_period_s') }}
            as period_tier,
        {{ surf_height_tier(
            'wave_height_m', 'flat_wave_height_m', 'good_wave_height_m', 'big_wave_height_m'
        ) }} as height_tier
    from classified
),

scored as (
    select
        tiered.*,
        quality.quality_score,
        {{ surfability_score('tiered.height_tier', 'quality.quality_score', 'tiered') }}
            as surfability_score
    from tiered
    left join {{ ref('wind_period_quality') }} as quality
        on
            tiered.rule_name = quality.rule_name
            and tiered.wind_category = quality.wind_category
            and tiered.period_tier = quality.period_tier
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
    wind_category,
    period_tier,
    height_tier,
    quality_score,
    surfability_score,
    sun_elevation_degrees,
    wind_class = 'offshore' as is_offshore,
    sun_elevation_degrees >= min_sun_elevation_degrees as is_daylight,
    coalesce(surfability_score >= surfable_score_threshold, false)
    and not has_gap
    and sun_elevation_degrees >= min_sun_elevation_degrees as is_surfable
from scored
