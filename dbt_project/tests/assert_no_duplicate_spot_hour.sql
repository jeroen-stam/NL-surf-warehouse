select
    spot_id,
    condition_hour_utc,
    count(*) as row_count
from {{ ref('fct_surf_conditions') }}
group by spot_id, condition_hour_utc
having count(*) > 1
