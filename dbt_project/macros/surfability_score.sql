{% macro surfability_score(
    wave_height_expression,
    period_expression,
    wind_speed_expression,
    wind_class_expression,
    rule_alias
) -%}
    case
        when {{ wave_height_expression }} is null
            or {{ period_expression }} is null
            or {{ wind_speed_expression }} is null
            or {{ wind_class_expression }} is null
            then 0
        when {{ wave_height_expression }} < {{ rule_alias }}.min_wave_height_m
            or {{ wave_height_expression }} > {{ rule_alias }}.max_wave_height_m
            or {{ period_expression }} < {{ rule_alias }}.min_period_s
            or {{ wind_speed_expression }} > {{ rule_alias }}.max_wind_speed_ms
            or (
                '|' || {{ rule_alias }}.allowed_wind_classes || '|'
            ) not like '%|' || {{ wind_class_expression }} || '|%'
            then 0
        else round(
            100 * (
                {{ rule_alias }}.wave_weight
                    * least(
                        1,
                        greatest(
                            0,
                            ({{ wave_height_expression }} - {{ rule_alias }}.min_wave_height_m)
                                / nullif(
                                    {{ rule_alias }}.max_wave_height_m
                                        - {{ rule_alias }}.min_wave_height_m,
                                    0
                                )
                        )
                    )
                + {{ rule_alias }}.period_weight
                    * least(
                        1,
                        {{ period_expression }} / nullif({{ rule_alias }}.min_period_s, 0)
                    )
                + {{ rule_alias }}.wind_weight
                    * greatest(
                        0,
                        1 - {{ wind_speed_expression }}
                            / nullif({{ rule_alias }}.max_wind_speed_ms, 0)
                    )
            ),
            1
        )
    end
{%- endmacro %}
