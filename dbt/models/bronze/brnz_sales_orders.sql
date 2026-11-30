select
    SalesOrderID as sales_order_id,
    cast(OrderDate as date) as order_date,
    cast(DueDate as date) as due_date,
    cast(ShipDate as date) as ship_date,
    Status as status,
    cast(OnlineOrderFlag as int) as online_order_flag,
    CustomerID as customer_id,
    TerritoryID as territory_id,
    cast(SubTotal as decimal(19,4)) as subtotal,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks', 'SalesOrderHeader') }}
