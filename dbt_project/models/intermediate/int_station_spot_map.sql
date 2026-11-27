select
    cast(spot_id as {{ dbt.type_string() }}) as spot_id,
    cast(wave_station_id as {{ dbt.type_string() }}) as wave_station_id,
    cast(wind_station_id as {{ dbt.type_string() }}) as wind_station_id
from {{ ref('spots') }}
