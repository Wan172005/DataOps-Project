select
    ProductID as product_id,
    nullif(ltrim(rtrim(Name)), '') as product_name,
    nullif(ltrim(rtrim(ProductNumber)), '') as product_number,
    nullif(ltrim(rtrim(Color)), '') as color,
    cast(StandardCost as decimal(19,4)) as standard_cost,
    cast(ListPrice as decimal(19,4)) as list_price,
    ProductSubcategoryID as subcategory_id,
    cast(SellStartDate as date) as sell_start_date,
    cast(SellEndDate as date) as sell_end_date,
    cast(DiscontinuedDate as date) as discontinued_date,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks_production', 'Product') }}
