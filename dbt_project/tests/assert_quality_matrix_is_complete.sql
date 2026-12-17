-- Every rule set needs a quality score for each wind category x period tier.
with categories as (
    select 'offshore' as wind_category
    union all
    select 'side_light'
    union all
    select 'onshore_light'
    union all
    select 'side_hard'
    union all
    select 'onshore_hard'
),

tiers as (
    select 'long' as period_tier
    union all
    select 'mid'
    union all
    select 'short'
),

expected as (
    select
        rules.rule_name,
        categories.wind_category,
        tiers.period_tier
    from {{ ref('surfability_rules') }} as rules
    cross join categories
    cross join tiers
)

select expected.*
from expected
left join {{ ref('wind_period_quality') }} as quality
    on
        expected.rule_name = quality.rule_name
        and expected.wind_category = quality.wind_category
        and expected.period_tier = quality.period_tier
where quality.quality_score is null
