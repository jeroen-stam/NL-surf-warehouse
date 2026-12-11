{% macro utc_wall_timestamp(expression) -%}
    {{ return(adapter.dispatch('utc_wall_timestamp', 'nl_surf_warehouse')(expression)) }}
{%- endmacro %}

{% macro duckdb__utc_wall_timestamp(expression) -%}
    timezone('UTC', {{ expression }})
{%- endmacro %}

{% macro snowflake__utc_wall_timestamp(expression) -%}
    convert_timezone('UTC', {{ expression }})::timestamp_ntz
{%- endmacro %}

{% macro default__utc_wall_timestamp(expression) -%}
    {{ exceptions.raise_compiler_error(
        'utc_wall_timestamp is not implemented for this dbt adapter'
    ) }}
{%- endmacro %}
