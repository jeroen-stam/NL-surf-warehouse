select
    cast(spot_id as {{ dbt.type_string() }}) as spot_id,
    cast(spot_name as {{ dbt.type_string() }}) as spot_name,
    cast(coast_section as {{ dbt.type_string() }}) as coast_section,
    case
        when shore_normal_degrees = 'TODO_VERIFY'
            then cast(null as {{ dbt.type_float() }})
        else cast(shore_normal_degrees as {{ dbt.type_float() }})
    end as shore_normal_degrees,
    cast(wave_station_id as {{ dbt.type_string() }}) as wave_station_id,
    cast(wind_station_id as {{ dbt.type_string() }}) as wind_station_id,
    cast(is_illustrative as {{ dbt.type_boolean() }}) as is_illustrative
from {{ ref('spots') }}
