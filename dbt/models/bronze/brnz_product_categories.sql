select
    ProductCategoryID as category_id,
    nullif(ltrim(rtrim(Name)), '') as category_name,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks_production', 'ProductCategory') }}
