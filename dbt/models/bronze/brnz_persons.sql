select
    BusinessEntityID as person_id,
    nullif(ltrim(rtrim(FirstName)), '') as first_name,
    nullif(ltrim(rtrim(LastName)), '') as last_name,
    EmailPromotion as email_promotion,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks_person', 'Person') }}
