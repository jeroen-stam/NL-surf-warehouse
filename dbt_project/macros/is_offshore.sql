{% macro is_offshore(direction_expression, shore_normal_expression) -%}
    case
        when {{ direction_expression }} is null or {{ shore_normal_expression }} is null
            then null
        when abs(
            mod(
                {{ direction_expression }} - ({{ shore_normal_expression }} + 180) + 540,
                360
            ) - 180
        ) <= 45 then true
        else false
    end
{%- endmacro %}

{% macro wind_class(direction_expression, shore_normal_expression) -%}
    case
        when {{ direction_expression }} is null or {{ shore_normal_expression }} is null
            then null
        when abs(
            mod(
                {{ direction_expression }} - ({{ shore_normal_expression }} + 180) + 540,
                360
            ) - 180
        ) <= 45 then 'offshore'
        when abs(
            mod(
                {{ direction_expression }} - ({{ shore_normal_expression }} + 180) + 540,
                360
            ) - 180
        ) >= 135 then 'onshore'
        else 'cross'
    end
{%- endmacro %}
