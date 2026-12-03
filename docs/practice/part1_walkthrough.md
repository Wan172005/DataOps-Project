# Part 1 — DBT Data Models: thực hành từng requirement

Tài liệu này ghi lại **đã sửa code ở đâu, sửa để làm gì và cách kiểm chứng trên hệ thống**.
Đọc phần khởi động một lần, sau đó thực hành từng mục **P1-B1 → P1-G4**.
Các tiêu đề in đậm giữ nguyên từng dòng Requirements của Part 1 trong đề.

**Phạm vi:** 7 bảng nguồn → 7 Bronze view → 3 Silver table → 3 Gold mart.
Source AdventureWorks2014 được giữ nguyên. Code mẫu trước đây có join ngay trong Bronze,
tính AOV theo dòng hàng và có nguy cơ đếm trùng đơn; triển khai Part 1 đã sửa những điểm này.
Commit hoàn thành Part 1 ban đầu: `47841ce`. Tài liệu đang mô tả **code hiện tại**,
bao gồm test được bổ sung ở Part 2; không nhầm số test lịch sử 43 với số test hiện tại 125.

{{SYSTEM_START}}

## Sơ đồ dữ liệu và cách đọc tên model

```mermaid
flowchart LR
    SC[Sales.Customer] --> BC[brnz_customers]
    PP[Person.Person] --> BP[brnz_persons]
    PR[Production.Product] --> BPR[brnz_products]
    PS[Production.ProductSubcategory] --> BS[brnz_product_subcategories]
    PC[Production.ProductCategory] --> BPC[brnz_product_categories]
    SH[Sales.SalesOrderHeader] --> BH[brnz_sales_orders]
    SD[Sales.SalesOrderDetail] --> BD[brnz_sales_order_details]
    BC --> C[slvr_customers]
    BP --> C
    BPR --> P[slvr_products]
    BS --> P
    BPC --> P
    BH --> S[slvr_sales_orders]
    BD --> S
    S --> GS[gld_sales_summary]
    S --> GC[gld_customer_metrics]
    C --> GC
    S --> GP[gld_product_performance]
    P --> GP
```

`brnz_` là Bronze, `slvr_` là Silver, `gld_` là Gold. Schema SQL Server đã kiểm
chứng với adapter 1.8.7 là **bronze / silver / gold** (không phải `dbo_bronze`).
`ref('tên_model')` giúp dbt biết model nào chạy trước; không hard-code tên schema trong model.

## Bản đồ file và toàn bộ code

{{FILE_MAP}}

Mỗi requirement dưới đây trỏ đến các khối **toàn bộ file, không dùng dấu `...` rút gọn**
ở phụ lục cuối tài liệu. Phụ lục ghi đường dẫn, số dòng và SHA256 của bản code đã đọc.
Code tham số test tùy chỉnh được giải thích sâu hơn trong [Part 2](PART2_AUTOMATED_TESTING.md).

## P1-B1 — **Extract at least 3 source tables from AdventureWorks**

**Hiểu yêu cầu:** phải đọc tối thiểu 3 bảng thật của AdventureWorks; không phải tạo
3 bản sao từ cùng một bảng. Mỗi model Bronze ở đây giữ đúng grain của một bảng nguồn.

**Đã thực hiện:** khai báo source đúng schema Sales/Person/Production, dùng `source()`
trong 7 file Bronze và SELECT rõ các cột cần dùng. Nguồn `raw.dbo` sai trong mẫu đã
được bỏ khỏi danh sách hoạt động; `brnz_example` được disable để không đếm ví dụ thừa.

{{FILES:P1-B1}}

**Chạy và kiểm chứng** (sau phần khởi động):

```powershell
docker compose exec -T dbt dbt run --select path:models/bronze
docker compose exec -T dbt python scripts/inspect_requirement.py P1-B1
```

**Expected output:** tạo 7 view, `PASS=7 ERROR=0`. Lệnh đọc SQL trả đúng 7 dòng sau,
với `source_rows = bronze_rows` ở mỗi dòng:

| Source | Số dòng nguồn và Bronze |
|---|---:|
| Sales.Customer | 19.820 |
| Person.Person | 19.972 |
| Production.Product | 504 |
| Production.ProductSubcategory | 37 |
| Production.ProductCategory | 4 |
| Sales.SalesOrderHeader | 31.465 |
| Sales.SalesOrderDetail | 121.317 |

Nếu số dòng lệch, xem lại WHERE/JOIN trong Bronze. Bronze chỉ projection/cleaning,
nên không được làm mất dòng. **Bằng chứng:** `part1_validation.json → row_counts`.

## P1-B2 — **Implement basic data cleaning and standardization**

**Hiểu yêu cầu:** cùng một ý nghĩa dữ liệu cần tên/kiểu thống nhất, chuỗi không có
khoảng trắng thừa. NULL vẫn biểu diễn thiếu dữ liệu, không tự biến mọi NULL thành 0.

**Đã thực hiện:** tên cột snake_case; `nullif(ltrim(rtrim(...)), '')` cho chuỗi;
`cast(... as date/datetime2/decimal/int)` cho ngày/số. Ví dụ Product.Name thành
`product_name`; UnitPriceDiscount giữ nghĩa **tỷ lệ**, không đổi thành số tiền.

{{FILES:P1-B2}}

```powershell
docker compose exec -T dbt dbt run --select path:models/bronze
docker compose exec -T dbt python scripts/inspect_requirement.py P1-B2
docker compose exec -T dbt dbt test --select test_name:not_blank
```

**Expected output:** `dirty_nonnull_product_names = 0`; nhóm not_blank có
{{EXPECTED:not_blank}}. Mở `bronze.brnz_products` trong VS Code: thấy `product_id`,
`product_name`, `standard_cost` thay vì tên cột nguồn không chuẩn hóa.
Test not_blank được Part 2 bổ sung để việc làm sạch tiếp tục được kiểm tra tự động.

## P1-B3 — **Add source freshness checks**

**Hiểu yêu cầu:** hỏi "dữ liệu nguồn đã được cập nhật gần đây chưa?", không hỏi
"model vừa chạy xong chưa?". Restore database hôm nay không làm ModifiedDate thành hôm nay.

**Đã thực hiện:** 7 source table kế thừa `loaded_at_field: ModifiedDate`, warn 24 giờ,
error 48 giờ. Part 2 bổ sung metadata giải thích SLA và snapshot lịch sử.

{{FILES:P1-B3}}

```powershell
docker compose exec -T dbt dbt source freshness
$LASTEXITCODE
docker compose exec -T dbt python scripts/inspect_requirement.py P1-B3
```

**Expected output:** 7 dòng `ERROR STALE`, exit code **1**, JSON có `source_count: 7`
và `stale_count: 7`. Đây là bằng chứng check đã chạy và phát hiện nguồn cũ; **không phải
7 freshness PASS**. Xem chính sách chi tiết ở P2-F1/F2/F3. Nếu gặp `runtime error`
hoặc lỗi login, đó là vấn đề khác cần sửa, không được coi là stale đúng dự kiến.

## P1-B4 — **Document all columns**

**Hiểu yêu cầu:** người mới phải biết mỗi cột có nghĩa gì, đơn vị gì và NULL có hợp lệ
hay không; chỉ ghi tên model chưa đủ.

**Đã thực hiện:** mô tả đủ 125 cột đầu ra của 13 model trong 3 `schema.yml`;
mô tả các cột nguồn được sử dụng trong `src_adventureworks.yml`. Script đối chiếu
tên cột **thật trong catalog SQL Server** với khai báo có description, không chỉ đếm YAML.

{{FILES:P1-B4}}

```powershell
docker compose exec -T dbt dbt docs generate
docker compose exec -T dbt python scripts/verify_part1.py
docker compose exec -T dbt python scripts/inspect_requirement.py P1-B4
```

**Expected output:** `Catalog written to .../target/catalog.json`; verification
`status: pass`; inspector `model_count: 13`, `documented_columns: 125`.
Mở dbt Docs theo hướng dẫn chung → chọn `slvr_sales_orders` → Columns, đọc
`unit_price_discount`, `line_total`, `effective_unit_price`; mở graph để thấy parent Bronze.
Danh sách grain và ý nghĩa cột cũng nằm nguyên trong source YAML ở phụ lục.

## P1-S1 — **Create at least 2 silver models**

**Hiểu yêu cầu:** Silver là dữ liệu đã ghép và có ý nghĩa nghiệp vụ, không chỉ đổi tên Bronze.

**Đã thực hiện:** `slvr_customers` một dòng/khách; `slvr_products` một dòng/sản phẩm;
`slvr_sales_orders` một dòng hàng (`order_detail_id`). Silver materialize thành table.

{{FILES:P1-S1}}

```powershell
docker compose exec -T dbt dbt run --select path:models/silver
docker compose exec -T dbt python scripts/inspect_requirement.py P1-S1
```

**Expected output:** `PASS=3 ERROR=0`; SQL trả 3 tên model trên. Cần chạy Bronze trước
(phần khởi động đã `dbt build`). Nếu bắt đầu từ database chưa có Bronze, dùng
`dbt run --select +slvr_customers +slvr_products +slvr_sales_orders` để lấy cả parent.

## P1-S2 — **Implement business logic transformations**

**Đã thực hiện và lý do:**

- Khách có StoreID dùng nhãn `Store <id>`, không gán tên người giả cho cửa hàng.
- Product thiếu phân loại dùng `Uncategorized`, màu thiếu dùng `N/A` để dashboard có nhãn rõ.
- Dòng hàng có `order_channel`, `gross_amount`, `discount_amount`,
  `effective_unit_price`, `has_discount`. Ví dụ giá 100, số lượng 2, discount 0.10:
  gross=200, net=180, discount_amount=20, effective_unit_price=90.
- Giữ mọi status ở Silver. Dòng sai không bị WHERE âm thầm loại đi; test phải phát hiện.

{{FILES:P1-S2}}

```powershell
docker compose exec -T dbt dbt run --select path:models/silver
docker compose exec -T dbt python scripts/inspect_requirement.py P1-S2
docker compose exec -T dbt dbt test --select assert_sales_line_business_rules
```

**Expected output:** SQL in 5 dòng có `has_discount = 1`; `gross_amount - line_total`
khớp `discount_amount`; `effective_unit_price * order_qty` xấp xỉ line_total theo
độ chính xác decimal. Test `PASS=1 ERROR=0`. Có thể dùng máy tính kiểm tra một dòng
SQL in ra, không cần tự tin rằng công thức đúng chỉ vì tên cột trông hợp lý.

## P1-S3 — **Join multiple bronze models**

**Đã thực hiện:** Customer LEFT JOIN Person; Product LEFT JOIN Subcategory LEFT JOIN
Category; Header INNER JOIN Detail. LEFT JOIN giữ khách/sản phẩm thiếu thông tin tùy chọn.
Header và detail ghép theo `sales_order_id`, nhưng grain đầu ra là **dòng hàng**.

{{FILES:P1-S3}}

```powershell
docker compose exec -T dbt dbt compile --select path:models/silver
docker compose exec -T dbt python scripts/inspect_requirement.py P1-S3
```

**Expected output:** compile exit 0; `source_lines = bronze_join_lines = silver_lines = 121317`.
Mở `dbt/target/compiled/dbt_sqlserver_project/models/silver/slvr_sales_orders.sql`:
`ref()` đã thành quan hệ SQL Server thật. Trong graph dbt Docs, Silver sales có hai
parent Bronze, customer có hai parent, product có ba parent.

## P1-S4 — **Add appropriate tests**

**Đã thực hiện:** test PK theo đúng grain; FK tới parent có trong pipeline;
accepted_values cho kênh/status; kiểm tra quantity, giá, discount, ngày và subtotal.
Không đặt unique cho `slvr_sales_orders.sales_order_id` vì một đơn có nhiều dòng.
Part 2 bổ sung generic tests; các declaration hiện tại và code test đều có ở phụ lục.

{{FILES:P1-S4}}

```powershell
docker compose exec -T dbt dbt test --select path:models/silver
docker compose exec -T dbt dbt test --select assert_sales_line_business_rules assert_order_subtotal_reconciles
docker compose exec -T dbt python scripts/inspect_requirement.py P1-S4
```

**Expected output trên bản hiện tại:** lệnh chọn Silver có
`PASS=48 WARN=0 ERROR=0 SKIP=0 TOTAL=48`; lệnh chọn rõ hai test singular có `PASS=2`.
Inspector liệt kê 3 Silver model, PK tương ứng và số test gắn với từng model.
48 test ở lệnh chọn đường dẫn còn gồm indirect selection của dbt;
không so tổng đó với 125 của toàn project. Bằng chứng lần chạy này được lưu ở
`dbt/artifacts/part2-silver-walkthrough-results.json`.
Xem Part 2 để chạy riêng từng loại và đọc dòng lỗi.

## P1-G1 — **Create at least 2 business-ready mart models**

**Đã thực hiện:** 3 mart có grain rõ ràng: `gld_sales_summary` theo ngày đặt hàng,
`gld_customer_metrics` theo khách, `gld_product_performance` theo sản phẩm.
Chỉ lấy đơn **status=5 (Shipped)** trong các tổng hợp bán hàng.

{{FILES:P1-G1}}

```powershell
docker compose exec -T dbt dbt run --select path:models/gold
docker compose exec -T dbt python scripts/inspect_requirement.py P1-G1
```

**Expected output:** `PASS=3 ERROR=0`; SQL trả đúng 3 mart. `part1_validation.json`
có 1.124 dòng daily, 19.820 dòng customer, 504 dòng product.

## P1-G2 — **Implement aggregations and metrics**

**Đã thực hiện:** doanh thu thuần tổng từ `LineTotal`, chưa tax/freight; đếm đơn
`count(distinct sales_order_id)`; AOV=net revenue/số đơn; online/offline và đơn giảm
giá đếm distinct. Giá bán sản phẩm bình quân theo số lượng, không AVG giá từng dòng.
Lợi nhuận được đặt tên **estimated_profit**, vì chỉ có StandardCost hiện tại.

{{FILES:P1-G2}}

```powershell
docker compose exec -T dbt python scripts/inspect_requirement.py P1-G2
docker compose exec -T dbt dbt test --select assert_gold_revenue_reconciles assert_gold_order_metrics assert_gold_product_metrics
```

**Expected output:** `total_orders: 31465`, `units: 274914`,
`revenue: "109846381.399888"`, `online_orders: 27659`, `offline_orders: 3806`;
3 test `PASS=3 ERROR=0`. Script `verify_part1.py` còn tính lại cùng chỉ số từ bảng
**nguồn** Header JOIN Detail để tránh hai mart cùng sai mà vẫn khớp nhau.

## P1-G3 — **Optimize for query performance**

**Hiểu yêu cầu:** dashboard không nên mỗi lần chạy lại toàn bộ join nguồn và aggregation.

**Đã thực hiện:** Bronze view; Silver và Gold table; tổng hợp sớm ở đúng grain;
3 post-hook tạo unique nonclustered index trên khóa tra cứu của từng mart.
Index được tạo lại sau mỗi lần dbt thay bảng; không tạo index hay sửa source.

{{FILES:P1-G3}}

```powershell
docker compose exec -T dbt dbt run --select path:models/gold
docker compose exec -T dbt python scripts/inspect_requirement.py P1-G3
```

**Expected output:** 3 dòng index `ix_gld_sales_summary_date`, `ix_gld_customer_metrics_id`,
`ix_gld_product_performance_id`; `is_unique: true` ở mỗi dòng. Chạy lại hai command
lần nữa vẫn `PASS=3`, không lỗi "index already exists". Đây là bằng chứng cấu hình
tối ưu và khả năng chạy lại; **chưa tuyên bố nhanh hơn X%** khi chưa benchmark workload.

## P1-G4 — **Ensure models are analysis-ready**

**Đã thực hiện:** cột có tên/đơn vị rõ; khách chưa mua và sản phẩm chưa bán được giữ
nhờ LEFT JOIN; tổng cộng dồn của nhóm chưa bán là 0; ngày hoặc tỷ lệ không xác định
là NULL. `nullif` ngăn chia 0. Không ép estimated_profit âm thành 0 vì đó là thông tin.
Không cộng `total_orders` theo sản phẩm để suy ra tổng đơn toàn công ty: cùng đơn có thể có nhiều sản phẩm.

{{FILES:P1-G4}}

```powershell
docker compose exec -T dbt python scripts/inspect_requirement.py P1-G4
docker compose exec -T dbt dbt test --select assert_gold_customer_activity assert_gold_product_metrics
docker compose exec -T dbt python scripts/verify_part1.py
```

**Expected output:** inspector có customer `rows_without_sales: 701`, product
`rows_without_sales: 238`, cả hai `invalid_rows: 0`; hai test `PASS=2`;
verification `status: pass`, đủ 13 model và 125 cột.
Nếu không có thành viên trong một nhóm trên dataset khác, SUM có thể NULL thay vì 0;
report của dataset AdventureWorks2014 hiện tại được lưu để đối chiếu.

## Kết quả thực tế và cách tự đối chiếu

{{ACTUAL_RESULTS}}

Ngày chạy ban đầu Part 1 (30/11/2026): 13 model + 43 test PASS. Ngày kiểm chứng lại
sau Part 2 (01/12/2026): giữ nguyên 13 model/125 cột, tăng lên 125 test.
`dbt/artifacts/part1_validation.json` xác nhận nguồn và Gold khớp; report Part 2 ghi
command cụ thể và số test. Không dùng kết quả lab FAIL để kết luận model sản xuất bị lỗi.

## Tài liệu tham khảo và công khai AI

- [Custom generic tests — dbt](https://docs.getdbt.com/best-practices/writing-custom-generic-tests).
- [Source freshness — dbt](https://docs.getdbt.com/reference/resource-configs/freshness).
- [SQL Server container và mssql-tools18 — Microsoft](https://learn.microsoft.com/sql/linux/quickstart-install-connect-docker).

Code dùng dbt 1.8.7, nên không copy nguyên cú pháp `arguments:`/`config:` dành cho
phiên bản mới từ tài liệu web vào project này. AI (Codex) hỗ trợ SQL/test/tài liệu;
thành viên nhóm cần hiểu, tự chạy kiểm chứng và công khai việc sử dụng AI theo đề.

{{CODE_APPENDIX}}
