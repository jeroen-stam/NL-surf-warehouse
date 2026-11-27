select
    rule_name,
    wave_weight,
    period_weight,
    wind_weight
from {{ ref('surfability_rules') }}
where
    wave_weight < 0
    or period_weight < 0
    or wind_weight < 0
    or abs(wave_weight + period_weight + wind_weight - 1) > 0.0001
