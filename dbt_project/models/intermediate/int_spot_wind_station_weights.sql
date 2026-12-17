-- Inverse-distance weights for the wind stations assigned to each spot.
-- No KNMI station sits at Scheveningen or Katwijk, so wind is interpolated
-- between the nearest coastal stations instead of borrowed from one of them.
with pairs as (
    select
        cast(spot_station.spot_id as {{ dbt.type_string() }}) as spot_id,
        cast(spot_station.wind_station_id as {{ dbt.type_string() }}) as wind_station_id,
        {{ haversine_km(
            'spot.latitude', 'spot.longitude', 'station.latitude', 'station.longitude'
        ) }} as distance_km
    from {{ ref('spot_wind_stations') }} as spot_station
    inner join {{ ref('spots') }} as spot
        on spot_station.spot_id = spot.spot_id
    inner join {{ ref('wind_stations') }} as station
        on spot_station.wind_station_id = station.wind_station_id
)

select
    spot_id,
    wind_station_id,
    distance_km,
    (1.0 / distance_km) / sum(1.0 / distance_km) over (partition by spot_id) as idw_weight
from pairs
