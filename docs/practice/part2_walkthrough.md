# Part 2 — Automated Testing: thực hành từng requirement

Mục tiêu là **phát hiện dữ liệu sai tự động và giải thích được vì sao test PASS/FAIL**.
Tài liệu liệt kê nguyên từng dòng Requirements của Part 2, code ở file nào, lý do
thay đổi, command thực hành, expected output và bằng chứng đã chạy trên SQL Server.

**Điểm xuất phát:** Part 1 có 43 test và 13 model. Part 2 giữ 13 model nghiệp vụ,
mở rộng thành **125 test**, thêm **4 custom generic test**, 2 singular test và một
bài lab QA lỗi mẫu bật theo yêu cầu. SQL biến đổi Bronze/Silver/Gold không cần sửa.

{{SYSTEM_START}}

## File nào đã chỉnh, mục đích là gì?

{{FILE_MAP}}

Ba `models/*/schema.yml` được **sửa**, giữ description và bổ sung `data_tests`.
`src_adventureworks.yml` được **sửa** phần metadata độ trễ; vẫn dùng ModifiedDate
và warn/error 24/48 giờ của Part 1. Bốn file test generic, macro documentation,
2 test singular mới, model/YAML QA, các script và tài liệu Part 2 được **thêm mới**.
4 singular test từ Part 1 được **tái sử dụng**; không nhận là code mới của Part 2.

`scripts/configure_part2_tests.py` ghi các khai báo bằng YAML một cách lặp lại được:

```powershell
docker compose exec -T dbt python scripts/configure_part2_tests.py
```

Expected: thông báo updated 3 schema và metadata 7 nguồn; chạy lần hai không tạo
thêm test trùng. Đây là script hỗ trợ tạo cấu hình; code YAML đã được lưu sẵn nên
người học không bắt buộc chạy nó trước mỗi lần test.

**Cách khai báo của dbt 1.8:** argument đặt trực tiếp dưới tên test, ví dụ
`numeric_range: {min_value: 0}`; không dùng cấu trúc `arguments:` của dbt mới.
`data_tests:` là tên thuộc tính đang dùng. Test definition có `{% test ... %}`;
chỉ tạo một file SELECT singular không đáp ứng yêu cầu "custom generic".

## P2-S1 — **Add `not_null` tests for primary keys**

**Hiểu yêu cầu:** PK thiếu giá trị thì không nhận diện được dòng. Grain khác nhau
có PK khác nhau: order header dùng sales_order_id, order line dùng order_detail_id.

**Đã thực hiện:** giữ not_null trên PK của đủ 13 model và thêm trên mã nghiệp vụ/cột
cần tính toán. Có tổng cộng **22 not_null test**, không phải 22 model. NULL ở cột
FK tùy chọn như person_id hay ship_date không tự động bị cấm.

{{FILES:P2-S1}}

Ví dụ declaration thật trong `dbt/models/silver/schema.yml`:

```yaml
- name: order_detail_id
  description: Unique order line identifier; model grain.
  data_tests:
  - not_null
  - unique
```

```powershell
docker compose exec -T dbt dbt test --select test_name:not_null
$LASTEXITCODE
docker compose exec -T dbt python scripts/inspect_requirement.py P2-S1
```

**Expected output:** {{EXPECTED:not_null}}; exit 0. JSON liệt kê PK của đủ 13 model,
có `not_null` và `unique` cho mỗi PK. Nếu FAIL, compiled SQL có điều kiện `is null`;
hãy tìm dòng thiếu mã, không thay tất cả NULL bằng cùng một ID giả.
Bài lab case 2 chứng minh một PK NULL bị test phát hiện.

## P2-S2 — **Add `unique` tests for identifiers**

**Hiểu yêu cầu:** hai dòng cùng mã ở cùng grain gây JOIN nhân bản và tổng tiền sai.
Unique không thay thế not_null: cần cả hai cho PK.

**Đã thực hiện:** 13 PK có unique, thêm ProductNumber ở Bronze/Silver và
Customer.AccountNumber ở Bronze: **16 unique test**. Không bắt unique
sales_order_id ở fact dòng hàng, vì một đơn có nhiều dòng hợp lệ.

{{FILES:P2-S2}}

```powershell
docker compose exec -T dbt dbt test --select test_name:unique
docker compose exec -T dbt python scripts/inspect_requirement.py P2-S2
```

**Expected output:** {{EXPECTED:unique}}. Bài lab case 1 và 3 dùng cùng record_id=1:
test unique trả **1 nhóm trùng** với count=2. Vì vậy log `Got 1 result` ở đây không
có nghĩa chỉ có một dòng dữ liệu liên quan.

## P2-S3 — **Add `relationships` tests for foreign keys**

**Hiểu yêu cầu:** mã khách/sản phẩm ở bảng con phải có trong bảng cha để JOIN không
âm thầm mất dữ liệu. Test relationships mặc định bỏ qua NULL; FK bắt buộc phải có
thêm not_null riêng.

**Đã thực hiện:** 15 relationship test cho các FK/định danh có parent trong pipeline:
Customer→Person; Product→Subcategory; Subcategory→Category; Order→Customer;
Detail→Header/Product; Silver→Bronze/dimension; Gold customer/product→Silver.
StoreID/TerritoryID chưa có dimension nguồn tương ứng trong phạm vi 7 bảng nên
không tuyên bố đã kiểm tra hai miền FK này. Mở rộng nguồn sau này cần bổ sung test.

{{FILES:P2-S3}}

Ví dụ declaration của fact:

```yaml
- name: product_id
  description: Ordered product.
  data_tests:
  - not_null
  - relationships:
      to: ref('slvr_products')
      field: product_id
```

```powershell
docker compose exec -T dbt dbt test --select test_name:relationships
docker compose exec -T dbt python scripts/inspect_requirement.py P2-S3
```

**Expected output:** {{EXPECTED:relationships}}. QA case 4 có parent_id=9999 không
thuộc category 1..4 nên một relationship FAIL đúng dự kiến. Với dữ liệu thật, FAIL
thường nghĩa là parent chưa nạp đủ hoặc FK nguồn sai; xem cả hai phía trước khi sửa.

## P2-S4 — **Add `accepted_values` tests where appropriate**

**Hiểu yêu cầu:** cột phân loại/flag chỉ nhận một tập giá trị có nghĩa. Không áp
accepted_values cho số tiền hoặc tên khách có miền mở.

**Đã thực hiện:** 10 test cho status 1..6, online flag 0/1, email promotion 0/1/2,
is_discontinued/has_discount 0/1, kênh Online/Offline và loại khách Store/Individual.
Giá trị số khai báo `quote: false`; chuỗi dùng quote mặc định. Test này không tự
bảo đảm NOT NULL; việc thiếu giá trị được quyết định riêng theo nghiệp vụ.

{{FILES:P2-S4}}

```powershell
docker compose exec -T dbt dbt test --select test_name:accepted_values
docker compose exec -T dbt python scripts/inspect_requirement.py P2-S4
```

**Expected output:** {{EXPECTED:accepted_values}}. QA case 5 có category `X` nhưng
miền chỉ A/B nên FAIL. Để biết status 5 là gì, đọc mô tả cột: **Shipped**; không đổi
số status chỉ để vượt qua test.

## P2-C1 — **Create at least 3 custom generic tests**

**Đã thực hiện 4 definition thật** dưới `dbt/tests/generic/`, tái sử dụng qua YAML:

| Generic test | Cách suy nghĩ | NULL mặc định |
|---|---|---|
| numeric_range | Khoảng số, cận inclusive/exclusive tùy tham số | FAIL |
| date_range | Ngày từ min_date đến max_date; max mặc định hôm nay UTC | FAIL |
| date_not_before | Ngày kết thúc không trước ngày bắt đầu | FAIL, trừ allow_null=true |
| not_blank | Chuỗi sau trim không được rỗng | FAIL, trừ allow_null=true |

Macro documentation ở `tests/generic/schema.yml` dùng tên `test_<tên>` và giải thích
mọi tham số. not_blank kiểm tra chuỗi rỗng/khoảng trắng thường, chưa chuẩn hóa mọi
Unicode whitespace/tab/newline; không mô tả nó như một bộ làm sạch văn bản tổng quát.

{{FILES:P2-C1}}

```powershell
docker compose exec -T dbt dbt test --select test_name:numeric_range
docker compose exec -T dbt dbt test --select test_name:date_range
docker compose exec -T dbt dbt test --select test_name:date_not_before
docker compose exec -T dbt dbt test --select test_name:not_blank
docker compose exec -T dbt python scripts/inspect_requirement.py P2-C1
```

**Expected output lần lượt:** {{EXPECTED:numeric_range}}; {{EXPECTED:date_range}};
{{EXPECTED:date_not_before}}; {{EXPECTED:not_blank}}. **4 definition tạo 56 test
invocation** trên dữ liệu thật: cùng một khuôn được gọi nhiều lần với cột/tham số khác nhau.
Lab còn gọi 5 invocation custom, nhưng không cộng chúng vào 125 test sản xuất.

## P2-C2 — **Implement business logic validation tests**

**Hiểu yêu cầu:** số có thể đúng kiểu nhưng sai ý nghĩa; ví dụ AOV chia theo dòng
thay vì đơn vẫn tạo một số hợp lệ. Cần kiểm tra công thức và sự khớp giữa các model.

**Đã thực hiện 6 singular tests**:

| File trong dbt/tests/ | Quy tắc | Nguồn gốc |
|---|---|---|
| assert_sales_line_business_rules.sql | Qty/giá/discount/ngày và LineTotal theo công thức | Tái sử dụng Part 1 |
| assert_order_subtotal_reconciles.sql | Tổng line khớp header subtotal, tolerance 0.01 | Tái sử dụng Part 1 |
| assert_gold_revenue_reconciles.sql | Doanh thu 3 mart khớp Silver shipped sales | Tái sử dụng Part 1 |
| assert_gold_order_metrics.sql | Online+offline=orders, discounted orders không vượt tổng, AOV khớp | Tái sử dụng Part 1 |
| assert_gold_product_metrics.sql | Bình quân theo số lượng, estimated profit/margin, NULL khi mẫu số 0 | Thêm Part 2 |
| assert_gold_customer_activity.sql | Khách chưa mua có tổng 0/ngày NULL; khách đã mua có khoảng ngày hợp lệ | Thêm Part 2 |

{{FILES:P2-C2}}

```powershell
docker compose exec -T dbt dbt test --select test_type:singular
docker compose exec -T dbt python scripts/inspect_requirement.py P2-C2
```

**Expected output:** {{EXPECTED:business_rules}}. Mỗi SELECT trả **0 dòng vi phạm**.
Các tolerance 0.01/0.10 dùng cho chênh lệch làm tròn decimal, không phải ngưỡng bỏ qua
lỗi tùy ý. Doanh thu là net merchandise, chưa thuế/freight; estimated profit dùng giá vốn
hiện tại nên không ép nó phải dương và không gọi nó là lợi nhuận kế toán thực tế.

## P2-C3 — **Add data quality checks (e.g., positive values, date ranges)**

**Đã thực hiện:**

- `order_qty > 0`: min_value=0, min_inclusive=false; bằng 0 cũng FAIL.
- Giá, giá vốn, doanh thu, số đơn/số lượng tổng hợp `>= 0`; 0 hợp lệ cho hàng chưa bán.
- Discount thuộc **[0,1]**, gồm cả hai cận; 1 nghĩa là giảm 100%, không phải giảm 1%.
- Ngày đặt hàng từ 2000-01-01 đến ngày UTC hiện tại; không gắn upper bound cố định 2014.
- Due/ship date không trước order_date; sell_end không trước sell_start.
- ship_date/sell_end_date NULL được cho phép; end date có giá trị nhưng start NULL sẽ FAIL.
- Tên/mã bắt buộc không blank. Bình quân giá sản phẩm chưa bán có thể NULL, nên
  numeric_range của cột này đặt allow_null=true và business test kiểm tra trường hợp đó.

{{FILES:P2-C3}}

```powershell
docker compose exec -T dbt dbt test --select test_name:numeric_range test_name:date_range test_name:date_not_before test_name:not_blank
docker compose exec -T dbt python scripts/inspect_requirement.py P2-C3
```

**Expected output:** `PASS=56 WARN=0 ERROR=0 SKIP=0 TOTAL=56`.
QA case 6/7/8/9/10 lần lượt minh họa số âm, discount>1, blank, ngày ngoài khoảng,
ship trước order. Case 11 NULL ship date và case 12 discount=1/same-day là **hợp lệ**;
mỗi custom invocation chỉ báo 1 lỗi, chứng minh không bắt nhầm các case biên đó.

## P2-F1 — **Configure freshness checks for all sources**

**Đã thực hiện:** mọi source table trong `src_adventureworks.yml` đều được check.
Ba nhóm source Sales/Person/Production khai báo loaded_at_field/freshness ở cấp
source, các table kế thừa; tổng cộng **7 bảng**, không nhầm với 3 nhóm source.

{{FILES:P2-F1}}

```powershell
docker compose exec -T dbt dbt ls --resource-type source
docker compose exec -T dbt dbt source freshness
$LASTEXITCODE
docker compose exec -T dbt python scripts/inspect_requirement.py P2-F1
```

**Expected output:** ls liệt kê 7 source; freshness chạy đủ 7, mỗi source có
`max_loaded_at` thật và `ERROR STALE`, exit 1. JSON `part2-sources.json` giữ kết quả.
Script xác nhận không có `runtime error` hoặc source bị bỏ sót. Không đổi timestamp,
không giả GETDATE() làm loaded_at_field và không nới ngưỡng nhiều năm để làm PASS.

## P2-F2 — **Set appropriate warning and error thresholds**

**Đã thực hiện:** giả định nguồn sống cập nhật hằng ngày: warn_after=24 giờ,
error_after=48 giờ. Đây là SLA **giả định của bài lab**, không phải đo được từ hệ thống
sản xuất hay lịch cập nhật thực tế của Microsoft. Cả 7 bảng có cùng ngưỡng dễ kiểm chứng.

{{FILES:P2-F2}}

```powershell
docker compose exec -T dbt dbt source freshness
$LASTEXITCODE
docker compose exec -T dbt python scripts/inspect_requirement.py P2-F2
```

**Expected:** exit 1 cho snapshot lịch sử; report của mỗi source có
`warn_after_hours: 24`, `error_after_hours: 48`, age_seconds lớn hơn 172800.
Script xác nhận cấu hình từ manifest, không chỉ đọc chữ trong tài liệu.

| Tuổi dữ liệu so với clock UTC của dbt | Kỳ vọng theo ngưỡng |
|---|---|
| Không vượt 24 giờ | PASS |
| Vượt 24 giờ, chưa vượt 48 giờ | WARN |
| Vượt 48 giờ | ERROR STALE |

Bảng này giải thích logic ngưỡng; bộ AdventureWorks thật hiện chỉ minh chứng nhánh
**ERROR STALE**. Không tuyên bố đã tạo nguồn live PASS/WARN khi chưa làm điều đó.
Với dbt 1.8, command là `dbt source freshness`; test data thông thường không tự gọi freshness.

## P2-F3 — **Document expected data latency**

**Đã thực hiện:** ghi metadata trên từng bảng nguồn và giải thích tại tài liệu này:

- Expected refresh: daily đối với kịch bản nguồn live.
- Expected latency: không vượt 24 giờ; sau 24 giờ cần cảnh báo, sau 48 giờ cần xử lý lỗi nguồn.
- Timestamp hiện có: `ModifiedDate`, thời điểm sửa dữ liệu nghiệp vụ; **không phải ingestion timestamp**.
- AdventureWorks2014: dữ liệu cố định lịch sử, nên không thể cam kết dữ liệu mới mỗi ngày.
- Ngày order nguồn: 2011-05-31 → 2014-06-30; ModifiedDate header mới nhất: 2014-07-07.
- Khi thêm ingestion thật: phải có thời điểm nạp (`ingested_at` hoặc tương đương)
  và thống nhất SLA từ hệ thống nguồn; không sửa đồng hồ hoặc timestamp để che độ trễ.

{{FILES:P2-F3}}

```powershell
docker compose exec -T dbt python scripts/inspect_requirement.py P2-F3
```

**Expected:** JSON cho đủ 7 nguồn, có timestamp thật, tuổi dữ liệu và ngưỡng 24/48;
`part2_validation.json → freshness.interpretation` nói rõ **không phải freshness PASS**.
Mở YAML ở phụ lục: mỗi table có `meta.expected_latency_hours: 24`,
`historical_snapshot: true`, `timestamp_semantics`. Script kiểm chứng metadata từ manifest.

## Bài lab chứng minh test bắt được lỗi (không sửa dữ liệu thật)

File `models/qa/qa_part2_invalid_rows.sql` tạo **12 dòng** trong schema `qa` khi
`enable_part2_test_lab=true`; mặc định disabled. Không model Bronze/Silver/Gold nào
ref tới QA. `target/part2-lab` giữ manifest/compiled SQL riêng, tránh lẫn artifacts chính.

Chạy trong PowerShell. Giá trị sau `--vars` là một chuỗi YAML.

```powershell
docker compose exec -T dbt dbt run --select qa_part2_invalid_rows --vars '{enable_part2_test_lab: true}' --target-path target/part2-lab
docker compose exec -T dbt dbt test --select qa_part2_invalid_rows --vars '{enable_part2_test_lab: true}' --target-path target/part2-lab --store-failures
$LASTEXITCODE
```

**Expected:** run `PASS=1`; test `PASS=0 WARN=0 ERROR=9 SKIP=0 TOTAL=9`, exit 1.
Đó là chín invocation FAIL theo thiết kế, **không phải 9 lỗi thực thi SQL**.
Runner kiểm tra từng result có `status=fail` và `failures=1`; nếu login/SQL sai,
status sẽ là error và script không chấp nhận.

| Case | Dữ liệu mẫu | Test phải bắt |
|---|---|---|
| 1 | Dòng chuẩn, record_id=1 | Hợp lệ; tham gia nhóm trùng với case 3 |
| 2 | record_id=NULL | not_null |
| 3 | record_id=1 lặp case 1 | unique: 1 nhóm, 2 dòng |
| 4 | parent_id=9999 | relationships |
| 5 | category=X | accepted_values |
| 6 | quantity=-1 | numeric_range quantity |
| 7 | discount=1.10 | numeric_range discount |
| 8 | label chỉ có spaces | not_blank |
| 9 | order_date=1999-12-31 | date_range |
| 10 | ship_date trước order_date | date_not_before |
| 11 | ship_date=NULL, được cho phép | Không được bắt nhầm |
| 12 | discount=1, ship cùng ngày order | Không được bắt nhầm |

**Xem dòng lỗi thật:** trong output FAIL có `See test failures` và câu SELECT tới
schema `dbt_test__audit`. Copy câu SELECT đó vào VS Code SQL Server. Ví dụ:

```sql
SELECT * FROM dbt_test__audit.not_null_qa_part2_invalid_rows_record_id;
SELECT * FROM dbt_test__audit.unique_qa_part2_invalid_rows_record_id;
SELECT * FROM qa.qa_part2_invalid_rows ORDER BY case_id;
```

Expected: câu thứ nhất thấy record_id NULL; câu thứ hai có `unique_field=1` (alias
của record_id), `n_records=2`;
câu thứ ba có đủ 12 case. Một số test có tên audit được rút gọn bằng hash, nên dùng
đúng SELECT dbt in ra hoặc `part2_validation.json → negative_lab.tests[].failure_relation`.
Không đoán tên bảng bằng cách cắt chuỗi.

Chạy lại lệnh bình thường **không truyền var lab**, QA không nằm trong tập model/test
sản xuất. Bảng QA và bảng lỗi được giữ riêng để học viên xem lại. Không dùng chúng
để tính doanh thu và không chạy `down -v` chỉ để dọn bài lab.

## Đọc output và lần theo lỗi từ file đến SQL Server

1. Chạy một test, ví dụ `dbt test --select assert_order_subtotal_reconciles`.
2. Nếu PASS: SELECT trả 0 dòng; không có nghĩa không có dữ liệu trong bảng model.
3. Nếu FAIL: nhìn tên model/YAML trong output; mở `target/compiled/...` để thấy SQL
   thực tế; với `--store-failures`, đọc bảng audit để biết dòng vi phạm.
4. Nếu ERROR: đọc lỗi driver, login, missing relation hoặc cú pháp; sửa lỗi thực thi
   trước khi đánh giá dữ liệu. Không đổi severity sang warn chỉ để bỏ qua FAIL.
5. `run_results.json` bị command dbt sau ghi lại. Bản sao theo Part đã lưu trong
   `artifacts/part2-build-results.json`, `part2-negative-lab-results.json`, `part2-sources.json`.
   Script tổng hợp còn giữ command/exit code/số test trong `part2_validation.json`.

## Kết quả thực tế và bằng chứng

{{ACTUAL_RESULTS}}

Số test ở bảng được lấy từ manifest và kết quả chạy thật ngày **01/12/2026**.
Part 1 được kiểm chứng lại: đủ 13 model, 125 cột, nguồn/Gold khớp doanh thu và số lượng.
Không thay đổi dữ liệu nguồn để đạt PASS; 7 nguồn lịch sử vẫn được báo STALE rõ ràng.

## Cách giữ tài liệu và code khớp nhau

Nội dung hướng dẫn gốc nằm trong `docs/practice/`. Sau khi sửa code hoặc kết quả:

```powershell
python dbt/scripts/build_practice_guides.py
```

Chạy bằng Python 3.10+ trên Windows tại thư mục chứa `docker-compose.yml` (không chạy trong
container vì container dbt chỉ mount thư mục `dbt/`). Expected: sinh lại
`PART1_DATA_MODELS.md`, `PART2_AUTOMATED_TESTING.md` và inventory
code/hash. Script đọc **toàn bộ file thật** rồi chép vào phụ lục, thay số test bằng
report đã chạy; nếu report chưa PASS thì không phát hành bản guide như đã kiểm chứng.
Không gõ tay số PASS khác với output máy. Source của script này cũng có ở phụ lục.

## Tham khảo và công khai AI

- [Generic tests và model/column_name — dbt](https://docs.getdbt.com/best-practices/writing-custom-generic-tests).
- [Node selection — dbt](https://docs.getdbt.com/reference/node-selection/syntax).
- [Source freshness — dbt](https://docs.getdbt.com/reference/resource-configs/freshness).

AI (Codex) hỗ trợ viết và kiểm thử Part 2, bổ sung tài liệu Part 1. Nhóm cần tự chạy
từng bài thực hành và hiểu kết quả trước khi trình bày; công khai AI theo đề bài.

{{CODE_APPENDIX}}
