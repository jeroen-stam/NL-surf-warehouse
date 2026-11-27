with source_data as (
    select
        cast(station_id as {{ dbt.type_string() }}) as station_id,
        {{ utc_wall_timestamp('timestamp') }} as observed_at_utc,
        cast(quantity_name as {{ dbt.type_string() }}) as quantity_name,
        cast(measurement_value as {{ dbt.type_float() }}) as measurement_value,
        cast(unit as {{ dbt.type_string() }}) as unit,
        {{ utc_wall_timestamp('_loaded_at') }} as loaded_at_utc,
        cast(_source as {{ dbt.type_string() }}) as source_name,
        cast(_batch_id as {{ dbt.type_string() }}) as batch_id
    from {{ source('raw', 'rws_waves') }}
),

flagged as (
    select
        *,
        {{ convert_timestamp_timezone('observed_at_utc', 'UTC', 'Europe/Amsterdam') }}
            as observed_at_amsterdam,
        measurement_value < 0 or measurement_value > 100 as is_impossible_value
    from source_data
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by station_id, observed_at_utc, quantity_name
            order by loaded_at_utc desc, batch_id desc
        ) as row_num
    from flagged
)

select
    station_id,
    observed_at_utc,
    observed_at_amsterdam,
    quantity_name,
    measurement_value,
    unit,
    is_impossible_value,
    source_name,
    loaded_at_utc,
    batch_id
from deduplicated
where row_num = 1
