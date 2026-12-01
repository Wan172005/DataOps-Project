{% test numeric_range(model, column_name, min_value=none, max_value=none, min_inclusive=true, max_inclusive=true, allow_null=false) %}
{# Return invalid rows: dbt passes only when the result has zero rows. #}
{% if min_value is none and max_value is none %}
    {{ exceptions.raise_compiler_error('numeric_range requires min_value or max_value') }}
{% endif %}
select *
from {{ model }}
where
    {% if not allow_null %} {{ column_name }} is null or {% endif %}
    (
        {{ column_name }} is not null and (
            1 = 0
            {% if min_value is not none %}
            or {{ column_name }} {{ '<' if min_inclusive else '<=' }} {{ min_value }}
            {% endif %}
            {% if max_value is not none %}
            or {{ column_name }} {{ '>' if max_inclusive else '>=' }} {{ max_value }}
            {% endif %}
        )
    )
{% endtest %}
