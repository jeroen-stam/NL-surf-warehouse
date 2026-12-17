select spots.spot_id
from {{ ref('spots') }} as spots
left join {{ ref('spot_wind_stations') }} as spot_station
    on spots.spot_id = spot_station.spot_id
where spot_station.spot_id is null
