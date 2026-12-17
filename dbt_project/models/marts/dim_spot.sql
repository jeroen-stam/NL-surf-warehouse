select
    cast(spot_id as {{ dbt.type_string() }}) as spot_id,
    cast(spot_name as {{ dbt.type_string() }}) as spot_name,
    cast(coast_section as {{ dbt.type_string() }}) as coast_section,
    cast(latitude as {{ dbt.type_float() }}) as latitude,
    cast(longitude as {{ dbt.type_float() }}) as longitude,
    cast(shore_normal_degrees as {{ dbt.type_float() }}) as shore_normal_degrees,
    cast(offshore_from_degrees as {{ dbt.type_float() }}) as offshore_from_degrees,
    cast(offshore_to_degrees as {{ dbt.type_float() }}) as offshore_to_degrees,
    cast(onshore_from_degrees as {{ dbt.type_float() }}) as onshore_from_degrees,
    cast(onshore_to_degrees as {{ dbt.type_float() }}) as onshore_to_degrees,
    cast(wave_station_id as {{ dbt.type_string() }}) as wave_station_id
from {{ ref('spots') }}
