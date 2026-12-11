{% macro convert_timestamp_timezone(expression, source_timezone, target_timezone) -%}
    {{ return(adapter.dispatch('convert_timestamp_timezone', 'nl_surf_warehouse')(
        expression, source_timezone, target_timezone
    )) }}
{%- endmacro %}

{% macro duckdb__convert_timestamp_timezone(expression, source_timezone, target_timezone) -%}
    timezone(
        '{{ target_timezone }}',
        timezone('{{ source_timezone }}', {{ expression }})
    )
{%- endmacro %}

{% macro snowflake__convert_timestamp_timezone(expression, source_timezone, target_timezone) -%}
    convert_timezone('{{ source_timezone }}', '{{ target_timezone }}', {{ expression }})
{%- endmacro %}

{% macro default__convert_timestamp_timezone(expression, source_timezone, target_timezone) -%}
    {{ exceptions.raise_compiler_error(
        'convert_timestamp_timezone is not implemented for this dbt adapter'
    ) }}
{%- endmacro %}
