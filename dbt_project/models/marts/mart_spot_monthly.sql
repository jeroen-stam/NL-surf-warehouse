select
    spot_id,
    {{ dbt.date_trunc('month', 'condition_hour_utc') }} as month_utc,
    count(*) as hours_measured,
    sum(case when is_daylight then 1 else 0 end) as daylight_hours,
    sum(case when is_surfable then 1 else 0 end) as hours_surfable,
    100.0 * sum(case when is_surfable then 1 else 0 end)
    / nullif(sum(case when is_daylight then 1 else 0 end), 0) as pct_daylight_surfable,
    avg(case when is_surfable then wave_height_m end)
        as avg_wave_height_when_surfable_m
from {{ ref('fct_surf_conditions') }}
group by 1, 2
