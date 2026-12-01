select product_id
from {{ ref('gld_product_performance') }}
where abs(estimated_profit - (total_revenue - total_quantity_sold * standard_cost)) > 0.01
   or (total_quantity_sold = 0 and avg_selling_price is not null)
   or (total_quantity_sold > 0 and (avg_selling_price is null
       or abs(avg_selling_price * total_quantity_sold - total_revenue) > 0.10))
   or (total_revenue = 0 and estimated_profit_margin_pct is not null)
   or (total_revenue <> 0 and (estimated_profit_margin_pct is null
       or abs(estimated_profit_margin_pct - estimated_profit / nullif(total_revenue, 0) * 100) > 0.01))
