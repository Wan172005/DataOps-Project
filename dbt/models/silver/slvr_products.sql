select
    p.product_id,
    p.product_name,
    p.product_number,
    coalesce(p.color, 'N/A') as color,
    p.standard_cost,
    p.list_price,
    p.subcategory_id,
    coalesce(s.subcategory_name, 'Uncategorized') as subcategory_name,
    s.category_id,
    coalesce(c.category_name, 'Uncategorized') as category_name,
    p.sell_start_date,
    p.sell_end_date,
    case when p.discontinued_date is not null then 1 else 0 end as is_discontinued,
    (select max(v.modified_at) from (values
        (p.last_modified_date), (s.last_modified_date), (c.last_modified_date)
    ) v(modified_at)) as last_modified_date
from {{ ref('brnz_products') }} p
left join {{ ref('brnz_product_subcategories') }} s on p.subcategory_id = s.subcategory_id
left join {{ ref('brnz_product_categories') }} c on s.category_id = c.category_id
