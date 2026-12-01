{% test date_range(model, column_name, min_date='2000-01-01', max_date=none, allow_null=false) %}
{# max_date omitted means today's UTC date, not an artificial sample-data clock. #}
select *
from {{ model }}
where
    {% if not allow_null %} {{ column_name }} is null or {% endif %}
    (
        {{ column_name }} is not null and (
            cast({{ column_name }} as date) < cast('{{ min_date }}' as date)
            or cast({{ column_name }} as date) >
            {% if max_date is not none %} cast('{{ max_date }}' as date)
            {% else %} cast(getutcdate() as date) {% endif %}
        )
    )
{% endtest %}
