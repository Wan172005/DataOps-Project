select
    c.customer_id,
    c.account_number,
    coalesce(p.first_name, 'Unknown') as first_name,
    coalesce(p.last_name, 'Unknown') as last_name,
    case when c.store_id is not null then concat('Store ', c.store_id)
         else concat(coalesce(p.first_name, 'Unknown'), ' ', coalesce(p.last_name, 'Unknown')) end as full_name,
    case when c.store_id is not null then 'Store' else 'Individual' end as customer_type,
    p.email_promotion,
    c.store_id,
    c.territory_id,
    case when p.last_modified_date > c.last_modified_date then p.last_modified_date
         else c.last_modified_date end as last_modified_date
from {{ ref('brnz_customers') }} c
left join {{ ref('brnz_persons') }} p on c.person_id = p.person_id
