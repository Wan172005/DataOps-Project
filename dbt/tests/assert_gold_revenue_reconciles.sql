with source_total as (
    select coalesce(sum(line_total), 0) as revenue from {{ ref('slvr_sales_orders') }} where status = 5
), mart_totals as (
    select 'daily' as mart, coalesce(sum(total_revenue), 0) as revenue from {{ ref('gld_sales_summary') }}
    union all
    select 'customer', coalesce(sum(total_revenue), 0) from {{ ref('gld_customer_metrics') }}
    union all
    select 'product', coalesce(sum(total_revenue), 0) from {{ ref('gld_product_performance') }}
)
select m.mart from mart_totals m cross join source_total s
where abs(m.revenue - s.revenue) > 0.01
