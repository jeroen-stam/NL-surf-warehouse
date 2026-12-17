select
    rule_name,
    wind_period_weight,
    wave_height_weight
from {{ ref('surfability_rules') }}
where
    wind_period_weight < 0
    or wave_height_weight < 0
    or abs(wind_period_weight + wave_height_weight - 1) > 0.0001
