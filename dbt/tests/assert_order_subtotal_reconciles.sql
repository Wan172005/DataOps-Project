with totals as (
    select sales_order_id, sum(line_total) as net_revenue
    from {{ ref('slvr_sales_orders') }} group by sales_order_id
)
select h.sales_order_id
from {{ ref('brnz_sales_orders') }} h
left join totals t on h.sales_order_id = t.sales_order_id
where t.sales_order_id is null or abs(h.subtotal - t.net_revenue) > 0.01
