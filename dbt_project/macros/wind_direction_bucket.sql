{% macro wind_direction_bucket(direction_expression) -%}
    case
        when {{ direction_expression }} is null then null
        when {{ direction_expression }} >= 337.5 or {{ direction_expression }} < 22.5 then 'N'
        when {{ direction_expression }} < 67.5 then 'NE'
        when {{ direction_expression }} < 112.5 then 'E'
        when {{ direction_expression }} < 157.5 then 'SE'
        when {{ direction_expression }} < 202.5 then 'S'
        when {{ direction_expression }} < 247.5 then 'SW'
        when {{ direction_expression }} < 292.5 then 'W'
        when {{ direction_expression }} < 337.5 then 'NW'
        else null
    end
{%- endmacro %}
