select
    CustomerID as customer_id,
    PersonID as person_id,
    StoreID as store_id,
    TerritoryID as territory_id,
    nullif(ltrim(rtrim(AccountNumber)), '') as account_number,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks', 'Customer') }}
