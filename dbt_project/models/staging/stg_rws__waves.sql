with source_data as (
    select
        cast(station_id as {{ dbt.type_string() }}) as station_id,
        {{ utc_wall_timestamp('timestamp') }} as observed_at_utc,
        cast(quantity_name as {{ dbt.type_string() }}) as quantity_name,
        cast(measurement_value as {{ dbt.type_float() }}) as source_value,
        cast(unit as {{ dbt.type_string() }}) as source_unit,
        cast(quality_code as {{ dbt.type_int() }}) as quality_code,
        {{ utc_wall_timestamp('_loaded_at') }} as loaded_at_utc,
        cast(_source as {{ dbt.type_string() }}) as source_name,
        cast(_batch_id as {{ dbt.type_string() }}) as batch_id
    from {{ source('raw', 'rws_waves') }}
),

converted as (
    select
        *,
        case source_unit
            when 'cm' then source_value / 100.0
            else source_value
        end as measurement_value,
        case quantity_name
            when 'wave_height' then 'm'
            when 'wave_period' then 's'
            when 'water_temperature' then 'degC'
        end as unit
    from source_data
),

flagged as (
    select
        *,
        {{ convert_timestamp_timezone('observed_at_utc', 'UTC', 'Europe/Amsterdam') }}
            as observed_at_amsterdam,
        -- Per-quantity physical bounds; also catches the RWS 999999999 missing sentinel.
        case quantity_name
            when 'wave_height' then measurement_value < 0 or measurement_value > 20
            when 'wave_period' then measurement_value <= 0 or measurement_value > 30
            when 'water_temperature' then measurement_value < -3 or measurement_value > 35
            else true
        end as is_impossible_value,
        -- RWS Kwaliteitswaardecode 0 = normal value; other codes are suspect or missing.
        coalesce(quality_code = 0, false) as is_quality_accepted
    from converted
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
    source_value,
    source_unit,
    quality_code,
    is_impossible_value,
    is_quality_accepted,
    source_name,
    loaded_at_utc,
    batch_id
from deduplicated
where row_num = 1
