select
    spot_id,
    sum(idw_weight) as total_weight
from {{ ref('int_spot_wind_station_weights') }}
group by spot_id
having abs(sum(idw_weight) - 1) > 0.0001
