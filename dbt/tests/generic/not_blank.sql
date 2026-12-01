{% test not_blank(model, column_name, allow_null=false) %}
select *
from {{ model }}
where
    {% if not allow_null %} {{ column_name }} is null or {% endif %}
    ({{ column_name }} is not null and len(ltrim(rtrim({{ column_name }}))) = 0)
{% endtest %}
