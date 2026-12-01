{{ config(enabled=var('enable_part2_test_lab', false), materialized='table', schema='qa', tags=['part2_lab']) }}
-- Deliberately invalid QA data. Never used as input to Bronze/Silver/Gold.
select
    case_id, record_id, parent_id, category, quantity, discount, label,
    cast(order_date as date) as order_date,
    cast(ship_date as date) as ship_date
from (values
    (1,  1,    1, 'A',  2, cast(0.10 as decimal(9,6)), 'Valid', '2014-01-01', '2014-01-02'),
    (2,  null, 1, 'A',  1, 0.00, 'Null primary key', '2014-01-01', '2014-01-02'),
    (3,  1,    1, 'A',  1, 0.00, 'Duplicate key', '2014-01-01', '2014-01-02'),
    (4,  4, 9999, 'A',  1, 0.00, 'Orphan key', '2014-01-01', '2014-01-02'),
    (5,  5,    1, 'X',  1, 0.00, 'Invalid category', '2014-01-01', '2014-01-02'),
    (6,  6,    1, 'A', -1, 0.00, 'Negative quantity', '2014-01-01', '2014-01-02'),
    (7,  7,    1, 'A',  1, 1.10, 'Discount over 100 percent', '2014-01-01', '2014-01-02'),
    (8,  8,    1, 'A',  1, 0.00, '   ', '2014-01-01', '2014-01-02'),
    (9,  9,    1, 'A',  1, 0.00, 'Date outside range', '1999-12-31', '2000-01-01'),
    (10, 10,   1, 'A',  1, 0.00, 'Shipment before order', '2014-01-02', '2014-01-01'),
    (11, 11,   1, 'A',  1, 0.00, 'Optional shipment date', '2014-01-01', null),
    (12, 12,   1, 'B',  1, 1.00, 'Upper bound discount', '2014-01-01', '2014-01-01')
) fixture(case_id, record_id, parent_id, category, quantity, discount, label, order_date, ship_date)
