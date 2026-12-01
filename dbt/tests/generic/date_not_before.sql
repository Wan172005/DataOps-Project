{% test date_not_before(model, column_name, reference_column, allow_null=false) %}
{# Optional end dates may be NULL; a present end date needs a valid start date. #}
select *
from {{ model }}
where
    {% if not allow_null %} {{ column_name }} is null or {% endif %}
    (
        {{ column_name }} is not null
        and ({{ reference_column }} is null or {{ column_name }} < {{ reference_column }})
    )
{% endtest %}
