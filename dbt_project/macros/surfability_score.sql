{#
    Scoring ported from the nl-surf-forecast app (src/scoring/surfability.py)
    so both projects rate conditions the same way. Thresholds, weights and
    the wind x period quality matrix live in seeds.
#}

{#
    Map the warehouse wind class onto the forecast app's wind categories,
    extended with side_light / side_hard: side-shore wind is still nice when
    light, so it scores between offshore and onshore.
    Calm counts as offshore: no wind, clean surface.
#}
{% macro surf_wind_category(wind_class, wind_speed, light_wind_speed) -%}
    case
        when {{ wind_class }} in ('offshore', 'calm') then 'offshore'
        when {{ wind_class }} = 'onshore' and {{ wind_speed }} < {{ light_wind_speed }}
            then 'onshore_light'
        when {{ wind_class }} = 'onshore' then 'onshore_hard'
        when {{ wind_class }} in ('side_onshore', 'cross')
            and {{ wind_speed }} < {{ light_wind_speed }}
            then 'side_light'
        when {{ wind_class }} in ('side_onshore', 'cross') then 'side_hard'
    end
{%- endmacro %}

{% macro surf_period_tier(period, short_period, long_period) -%}
    case
        when {{ period }} is null then null
        when {{ period }} >= {{ long_period }} then 'long'
        when {{ period }} >= {{ short_period }} then 'mid'
        else 'short'
    end
{%- endmacro %}

{% macro surf_height_tier(height, flat_height, good_height, big_height) -%}
    case
        when {{ height }} is null then null
        when {{ height }} < {{ flat_height }} then 'flat'
        when {{ height }} >= {{ big_height }} then 'big'
        when {{ height }} >= {{ good_height }} then 'good'
        else 'soft'
    end
{%- endmacro %}

{#
    0 when flat; otherwise round-half-up of the weighted quality and height
    scores, clipped to 1-5. NULL when an input is missing.
#}
{% macro surfability_score(height_tier, quality_score, rules) -%}
    case
        when {{ height_tier }} is null or {{ quality_score }} is null then null
        when {{ height_tier }} = 'flat' then 0
        else greatest(1, least(5, floor(
            {{ rules }}.wind_period_weight * {{ quality_score }}
            + {{ rules }}.wave_height_weight * case {{ height_tier }}
                when 'soft' then {{ rules }}.soft_height_score
                when 'good' then {{ rules }}.good_height_score
                when 'big' then {{ rules }}.big_height_score
            end
            + 0.5
        )))
    end
{%- endmacro %}
