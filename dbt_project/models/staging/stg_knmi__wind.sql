with source_data as (
    select
        cast(station_id as {{ dbt.type_string() }}) as station_id,
        {{ utc_wall_timestamp('timestamp') }} as observed_at_utc,
        cast(wind_speed_ms as {{ dbt.type_float() }}) as wind_speed_ms,
        cast(wind_direction_degrees as {{ dbt.type_float() }}) as wind_direction_degrees,
        cast(wind_gust_ms as {{ dbt.type_float() }}) as wind_gust_ms,
        cast(air_temperature_c as {{ dbt.type_float() }}) as air_temperature_c,
        {{ utc_wall_timestamp('_loaded_at') }} as loaded_at_utc,
        cast(_source as {{ dbt.type_string() }}) as source_name,
        cast(_batch_id as {{ dbt.type_string() }}) as batch_id
    from {{ source('raw', 'knmi_wind') }}
),

flagged as (
    select
        *,
        -- KNMI reports the END of the hourly interval (HH 1-24 UT); FH and FX
        -- describe the hour before it. Align on the interval start like RWS buckets.
        {{ dbt.dateadd('hour', -1, 'observed_at_utc') }} as hour_start_utc,
        {{ convert_timestamp_timezone('observed_at_utc', 'UTC', 'Europe/Amsterdam') }}
            as observed_at_amsterdam,
        coalesce(
            wind_speed_ms < 0 or wind_speed_ms > 100
            or wind_gust_ms < 0 or wind_gust_ms > 100
            or wind_direction_degrees < 0 or wind_direction_degrees > 360
            or air_temperature_c < -100 or air_temperature_c > 70,
            false
        ) as is_impossible_value
    from source_data
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by station_id, observed_at_utc
            order by loaded_at_utc desc, batch_id desc
        ) as row_num
    from flagged
)

select
    station_id,
    observed_at_utc,
    hour_start_utc,
    observed_at_amsterdam,
    wind_speed_ms,
    wind_direction_degrees,
    wind_gust_ms,
    air_temperature_c,
    is_impossible_value,
    source_name,
    loaded_at_utc,
    batch_id
from deduplicated
where row_num = 1
