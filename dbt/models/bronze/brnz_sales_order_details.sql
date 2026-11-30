select
    SalesOrderDetailID as order_detail_id,
    SalesOrderID as sales_order_id,
    ProductID as product_id,
    cast(OrderQty as int) as order_qty,
    cast(UnitPrice as decimal(19,4)) as unit_price,
    cast(UnitPriceDiscount as decimal(9,6)) as unit_price_discount,
    cast(LineTotal as decimal(19,6)) as line_total,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks', 'SalesOrderDetail') }}
