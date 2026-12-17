{#
    Weighted mean that re-normalises over rows where the value is present,
    so a station with a missing reading does not drag the mean towards zero.
#}
{% macro weighted_mean(value_expression, weight_expression) -%}
    sum({{ weight_expression }} * {{ value_expression }})
    / nullif(
        sum(case when {{ value_expression }} is not null then {{ weight_expression }} end),
        0
    )
{%- endmacro %}

{#
    Weighted circular mean of compass directions in degrees, via the sum of
    weighted unit vectors: the arithmetic mean of 350 and 10 would be 180.
#}
{% macro weighted_circular_mean_degrees(direction_expression, weight_expression) -%}
    mod(
        degrees(
            atan2(
                sum({{ weight_expression }} * sin(radians({{ direction_expression }}))),
                sum({{ weight_expression }} * cos(radians({{ direction_expression }})))
            )
        ) + 360,
        360
    )
{%- endmacro %}

{% macro haversine_km(lat1, lon1, lat2, lon2) -%}
    2 * 6371.0 * asin(
        sqrt(
            power(sin(radians({{ lat2 }} - {{ lat1 }}) / 2), 2)
            + cos(radians({{ lat1 }})) * cos(radians({{ lat2 }}))
            * power(sin(radians({{ lon2 }} - {{ lon1 }}) / 2), 2)
        )
    )
{%- endmacro %}
