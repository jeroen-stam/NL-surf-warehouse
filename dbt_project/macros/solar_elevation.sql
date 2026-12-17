{#
    Approximate solar elevation in degrees at the middle of a UTC hour, using
    the NOAA general solar position equations (accurate to well under a
    degree, ample for a daylight cut-off). Positive is above the horizon.
#}
{#- dayofyear() and hour() exist in both DuckDB and Snowflake. -#}
{% macro solar_elevation_degrees(hour_utc, latitude, longitude) -%}
    {%- set day_of_year = 'dayofyear(' ~ hour_utc ~ ')' -%}
    {%- set minutes = '(hour(' ~ hour_utc ~ ') * 60 + 30)' -%}
    {%- set day_fraction = '(' ~ day_of_year ~ ' - 1 + (' ~ minutes ~ ' / 60.0 - 12) / 24)' -%}
    {%- set gamma = '(2 * pi() / 365 * ' ~ day_fraction ~ ')' -%}
    {%- set eqtime -%}
        (229.18 * (
            0.000075 + 0.001868 * cos({{ gamma }}) - 0.032077 * sin({{ gamma }})
            - 0.014615 * cos(2 * {{ gamma }}) - 0.040849 * sin(2 * {{ gamma }})
        ))
    {%- endset -%}
    {%- set declination -%}
        (
            0.006918 - 0.399912 * cos({{ gamma }}) + 0.070257 * sin({{ gamma }})
            - 0.006758 * cos(2 * {{ gamma }}) + 0.000907 * sin(2 * {{ gamma }})
            - 0.002697 * cos(3 * {{ gamma }}) + 0.00148 * sin(3 * {{ gamma }})
        )
    {%- endset -%}
    {%- set true_solar_minutes = '(' ~ minutes ~ ' + ' ~ eqtime ~ ' + 4 * ' ~ longitude ~ ')' -%}
    {%- set hour_angle = '(radians(' ~ true_solar_minutes ~ ' / 4 - 180))' -%}
    90 - degrees(acos(
        sin(radians({{ latitude }})) * sin({{ declination }})
        + cos(radians({{ latitude }})) * cos({{ declination }}) * cos({{ hour_angle }})
    ))
{%- endmacro %}
