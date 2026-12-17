{#
    True when a compass direction lies in the clockwise sector from
    from_degrees to to_degrees (inclusive). Handles sectors crossing north,
    e.g. 270 -> 45.
#}
{% macro in_compass_sector(direction_expression, from_expression, to_expression) -%}
    (
        mod({{ direction_expression }} - {{ from_expression }} + 720, 360)
        <= mod({{ to_expression }} - {{ from_expression }} + 720, 360)
    )
{%- endmacro %}

{# Smallest angle in degrees (0-180) between two compass directions. #}
{% macro compass_angle_between(first_expression, second_expression) -%}
    abs(mod({{ first_expression }} - {{ second_expression }} + 540, 360) - 180)
{%- endmacro %}

{#
    Wind relation to a spot, using per-spot sectors from the spots seed
    rather than a single shore normal, so local sheltering (e.g. the
    Scheveningen harbour mole making SW offshore) is expressible.
    Precedence: calm, offshore sector, onshore sector, then side_onshore
    for any remaining wind from the sea side (within 90 degrees of the shore
    normal); anything else blows roughly along the coast and is cross.
#}
{% macro wind_class(
    direction_expression,
    speed_expression,
    offshore_from,
    offshore_to,
    onshore_from,
    onshore_to,
    shore_normal_expression,
    calm_speed_expression
) -%}
    case
        when {{ speed_expression }} is null then null
        when {{ speed_expression }} < {{ calm_speed_expression }} then 'calm'
        when {{ direction_expression }} is null then null
        when {{ in_compass_sector(direction_expression, offshore_from, offshore_to) }}
            then 'offshore'
        when {{ in_compass_sector(direction_expression, onshore_from, onshore_to) }}
            then 'onshore'
        when {{ compass_angle_between(direction_expression, shore_normal_expression) }} <= 90
            then 'side_onshore'
        else 'cross'
    end
{%- endmacro %}
