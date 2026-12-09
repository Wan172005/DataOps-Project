# Part 2 — Automated Testing: thực hành từng requirement

Mục tiêu là **phát hiện dữ liệu sai tự động và giải thích được vì sao test PASS/FAIL**.
Tài liệu liệt kê nguyên từng dòng Requirements của Part 2, code ở file nào, lý do
thay đổi, command thực hành, expected output và bằng chứng đã chạy trên SQL Server.

**Điểm xuất phát:** Part 1 có 43 test và 13 model. Part 2 giữ 13 model nghiệp vụ,
mở rộng thành **125 test**, thêm **4 custom generic test**, 2 singular test và một
bài lab QA lỗi mẫu bật theo yêu cầu. SQL biến đổi Bronze/Silver/Gold không cần sửa.

## Mục lục theo từng dòng Requirements

- [P2-S1 — **Add `not_null` tests for primary keys**](#req-p2-s1)
- [P2-S2 — **Add `unique` tests for identifiers**](#req-p2-s2)
- [P2-S3 — **Add `relationships` tests for foreign keys**](#req-p2-s3)
- [P2-S4 — **Add `accepted_values` tests where appropriate**](#req-p2-s4)
- [P2-C1 — **Create at least 3 custom generic tests**](#req-p2-c1)
- [P2-C2 — **Implement business logic validation tests**](#req-p2-c2)
- [P2-C3 — **Add data quality checks (e.g., positive values, date ranges)**](#req-p2-c3)
- [P2-F1 — **Configure freshness checks for all sources**](#req-p2-f1)
- [P2-F2 — **Set appropriate warning and error thresholds**](#req-p2-f2)
- [P2-F3 — **Document expected data latency**](#req-p2-f3)

## Khởi động Part 1 và Part 2 bằng PowerShell

1. Mở Docker Desktop, chọn Linux containers và chờ engine sẵn sàng. Trong VS Code,
   mở thư mục gốc của repo rồi chọn **Terminal → New Terminal → PowerShell**.

2. Kiểm tra thư mục và engine trước khi build.

   ```powershell
   Test-Path .\docker-compose.yml
   docker version
   docker compose version
   ```

   Kỳ vọng `True`, hai mục Client và Server, cùng phiên bản Compose v2.17 trở lên.
   Nếu thấy `False`, dùng `Set-Location` tới thư mục chứa repo. Tất cả lệnh
   Docker bên dưới chạy ngay tại đây. Part 3 có hướng dẫn bật thêm Airflow
   và xem email lỗi trong [bài thực hành điều phối](PART3_AIRFLOW_ORCHESTRATION.md).

3. Build image lần đầu hoặc sau khi đổi Dockerfile/requirements:

   ```powershell
   docker compose build sqlserver dbt
   ```

   Expected: hai image cho service `sqlserver` và `dbt`
   được build, exit code 0. Lần đầu cần Internet để lấy image, package và backup
   AdventureWorks2014 chính thức; lần sau Docker có thể dùng cache.
   Không cần `--no-cache` cho mỗi lần sửa SQL vì thư mục `dbt/` được bind mount.

4. Bật service và kiểm tra:

   ```powershell
   docker compose up -d sqlserver dbt
   docker compose ps
   ```

   Expected: hai dòng `sqlserver` và `dbt` có trạng thái **Up**. SQL Server expose
   cổng 1433. Không có web UI của dbt ở bước này.

5. Chuẩn bị database và user dbt:

   ```powershell
   docker compose exec -T sqlserver bash /tmp/restore_db.sh
   ```

   Expected: lần đầu có `RESTORE DATABASE successfully processed ...`.
   Nếu database/user đã tồn tại thì có thể **không in gì** và vẫn exit 0.
   Script chờ SQL Server sẵn sàng tối đa 120 giây, không ghi đè database có sẵn.

6. Cài package và kiểm tra kết nối:

   ```powershell
   docker compose exec -T dbt dbt deps
   docker compose exec -T dbt dbt debug
   ```

   Expected: `dbt_utils` phiên bản 1.1.1 được cài; debug có
   `Connection test: [OK connection ok]` và `All checks passed!`.
   Thông báo có phiên bản dbt mới không phải lỗi; bài này dùng core/adapter 1.8.7.

7. Tạo dữ liệu và chạy mọi test đang bật:

   ```powershell
   docker compose exec -T dbt dbt build
   ```

   Expected trên bản code hiện tại sau Part 2:

   ```text
   Finished running 7 view models, 125 data tests, 6 table models ...
   Done. PASS=138 WARN=0 ERROR=0 SKIP=0 TOTAL=138
   ```

   `138` = **13 model + 125 test**, không phải 138 model. Part 1 lúc hoàn thành
   ban đầu có 43 test; Part 2 đã mở rộng lên 125. Nếu chỉ chọn một nhóm test,
   tổng số sẽ nhỏ hơn; requirement bên dưới ghi expected riêng.

8. Sinh tài liệu và bằng chứng cho cả hai Part:

   ```powershell
   docker compose exec -T dbt python scripts/verify_part2.py
   ```

   Expected: bước cuối in JSON có `"status": "pass"`, `"production_tests": 125`,
   `"negative_lab_failures": 9`, `"stale_sources": 7`. Toàn bộ command con, exit code,
   số test theo nhóm và freshness thật được lưu trong `dbt/artifacts/part2_validation.json`.
   Script cũng sinh dbt Docs và chạy lại đối soát Part 1. Lệnh này mất lâu hơn
   `dbt build` vì chạy lại từng nhóm test và bài lab dữ liệu lỗi có chủ đích.

   **Phân biệt ba kết quả:** test dữ liệu thật phải PASS; test QA lỗi mẫu phải FAIL
   đúng dự kiến; freshness nguồn lịch sử phải báo STALE. `status: pass` của script
   nghĩa là quan sát đúng ba điều đó, **không** khẳng định freshness đang tốt.

## Các khái niệm cần biết

| Từ | Giải thích cho người mới |
|---|---|
| Source | Bảng nguồn có sẵn, ví dụ `Sales.Customer`; không sửa để làm test xanh. |
| Model | File SELECT mà dbt biến thành view/table trong SQL Server. |
| Grain | Một dòng đại diện cho gì: một khách, một dòng hàng hay một ngày. |
| PK / identifier | Cột nhận diện một dòng ở đúng grain; thường vừa not_null vừa unique. |
| FK / relationship | Mã ở bảng con phải tìm thấy ở bảng cha nếu không NULL. |
| Generic test | Một khuôn SQL tái sử dụng trên nhiều cột/model, khai báo trong schema.yml. |
| Singular test | Một file SQL kiểm tra một quy tắc riêng, thường liên quan nhiều model. |
| PASS / FAIL | Test SELECT trả 0 dòng / có ít nhất 1 dòng vi phạm. |
| ERROR | Có thể là test FAIL được tổng hợp ở dòng cuối, hoặc lỗi thực thi. Cần đọc chi tiết. |
| Freshness | Tuổi dữ liệu nguồn so với ngưỡng; không đồng nghĩa logic biến đổi đúng/sai. |
| NULL | Thiếu giá trị; khác số 0 và khác chuỗi rỗng. |

`docker compose exec -T dbt ...` nghĩa là chạy `...` **bên trong container dbt**;
không cần cài dbt lên Python Windows. `-T` tắt pseudo-TTY để output dễ lưu.
`dbt run` chỉ tạo model; `dbt test` chỉ kiểm tra model đã tồn tại; `dbt build`
tạo model và chạy test theo dependency. `dbt source freshness` là bước riêng trong dbt 1.8.

Sau một command, xem exit code ngay trong PowerShell bằng:

```powershell
$LASTEXITCODE
```

Expected: 0 cho thành công, 1 cho test FAIL/freshness STALE trong ví dụ này.
Không chạy lệnh khác ở giữa nếu muốn đọc exit code của command trước.

## Xem bằng VS Code SQL Server hoặc dbt Docs

- Cài extension **SQL Server (mssql)**, ID `ms-mssql.mssql`.
- Tạo connection: server `localhost,1433`, authentication **SQL Login**, database
  `AdventureWorks2014`, user `imrandbtnew`, password lab `Imran@12345`.
  Với certificate tự ký của lab, bật Trust Server Certificate.
- Mở **New Query**, chọn connection đó và chạy SELECT; kết quả hiện ở Results.
  Các script `inspect_requirement.py` bên dưới in đúng SQL đọc dữ liệu đã chạy,
  nên có thể copy SELECT đó sang VS Code để tự thực hành. Không chạy lệnh shell trong ô SQL.
- Trong PowerShell, bật dbt Docs ở terminal thứ hai:

  ```powershell
  docker compose exec -T dbt dbt docs generate
  docker compose run --rm --no-deps -p 8081:8081 dbt dbt docs serve --host 0.0.0.0 --port 8081
  ```

  Expected: trình duyệt Windows mở `http://localhost:8081`, thấy project và các
  nhóm source/model. Chọn model để xem Columns/Tests; mở graph để xem lineage.
  Giữ lệnh serve chạy; Ctrl+C chỉ dừng web Docs, không xóa database.

## Dừng hệ thống và xử lý lỗi

```powershell
docker compose stop sqlserver dbt
```

Lần sau dùng `docker compose up -d sqlserver dbt`. Volume giữ database.
Không cần `docker compose down -v`: tùy chọn `-v` xóa volume/database của bài.

| Triệu chứng | Cách xử lý trên hệ thống |
|---|---|
| `service "dbt" is not running` | `docker compose up -d sqlserver dbt`, chạy lại command. |
| `Cannot connect to the Docker daemon` | Kiểm tra `docker version`; mở Docker Desktop và chờ engine sẵn sàng. |
| `Login failed` | Chạy `restore_db.sh`, rồi `dbt debug`; kiểm tra profile và biến môi trường trong container. |
| Không tìm thấy model/table | Chạy `dbt build` trước `dbt test`/SQL đọc bảng. |
| Cổng 1433 đã dùng | Xem `Get-NetTCPConnection -LocalPort 1433`; cần xử lý xung đột trước khi bật SQL Server. |
| Test FAIL | Mở log trong `dbt/artifacts/`, chạy SQL compiled hoặc failure query để tìm dòng lỗi. |
| Freshness STALE | Đọc chính sách snapshot lịch sử; không đổi ModifiedDate chỉ để PASS. |
| Không biết code test ở đâu | Xem file/line và toàn bộ source ở phụ lục của Part tương ứng. |

Các tài khoản/mật khẩu trên là giá trị mặc định của môi trường lab trong repo.
Ảnh chụp kết quả dbt Docs/VS Code có thể dùng bổ sung vào báo cáo; bằng chứng máy
đọc được đã nằm trong JSON, không cần tự suy đoán từ màu xanh/đỏ trên màn hình.


## File nào đã chỉnh, mục đích là gì?

| File (bấm để đọc toàn bộ code) | Mục đích |
|---|---|
| [dbt/models/bronze/schema.yml](#code-dbt-models-bronze-schema-yml) | Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation. |
| [dbt/models/bronze/src_adventureworks.yml](#code-dbt-models-bronze-src-adventureworks-yml) | 7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot. |
| [dbt/models/gold/schema.yml](#code-dbt-models-gold-schema-yml) | Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation. |
| [dbt/models/qa/qa_part2_invalid_rows.sql](#code-dbt-models-qa-qa-part2-invalid-rows-sql) | Part 2 thêm 12 case QA và 9 test cố ý FAIL; disabled trong pipeline mặc định. |
| [dbt/models/qa/schema.yml](#code-dbt-models-qa-schema-yml) | Part 2 thêm 12 case QA và 9 test cố ý FAIL; disabled trong pipeline mặc định. |
| [dbt/models/silver/schema.yml](#code-dbt-models-silver-schema-yml) | Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation. |
| [dbt/scripts/build_practice_guides.py](#code-dbt-scripts-build-practice-guides-py) | Part 2 sinh hai guide, file/line/hash inventory và chép toàn bộ code thật vào phụ lục. |
| [dbt/scripts/configure_part2_tests.py](#code-dbt-scripts-configure-part2-tests-py) | Part 2 thêm khai báo YAML/SLA có thể chạy lại, giữ description và không tạo duplicate test. |
| [dbt/scripts/inspect_requirement.py](#code-dbt-scripts-inspect-requirement-py) | Part 2 thêm command đọc SQL/artifact theo ID requirement cho người mới thực hành. |
| [dbt/scripts/verify_part2.py](#code-dbt-scripts-verify-part2-py) | Part 2 chạy build, từng nhóm test, freshness, QA lỗi mẫu và kiểm chứng lại Part 1; lưu evidence. |
| [dbt/tests/assert_gold_customer_activity.sql](#code-dbt-tests-assert-gold-customer-activity-sql) | SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2. |
| [dbt/tests/assert_gold_order_metrics.sql](#code-dbt-tests-assert-gold-order-metrics-sql) | SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2. |
| [dbt/tests/assert_gold_product_metrics.sql](#code-dbt-tests-assert-gold-product-metrics-sql) | SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2. |
| [dbt/tests/assert_gold_revenue_reconciles.sql](#code-dbt-tests-assert-gold-revenue-reconciles-sql) | SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2. |
| [dbt/tests/assert_order_subtotal_reconciles.sql](#code-dbt-tests-assert-order-subtotal-reconciles-sql) | SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2. |
| [dbt/tests/assert_sales_line_business_rules.sql](#code-dbt-tests-assert-sales-line-business-rules-sql) | SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2. |
| [dbt/tests/generic/date_not_before.sql](#code-dbt-tests-generic-date-not-before-sql) | Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments. |
| [dbt/tests/generic/date_range.sql](#code-dbt-tests-generic-date-range-sql) | Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments. |
| [dbt/tests/generic/not_blank.sql](#code-dbt-tests-generic-not-blank-sql) | Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments. |
| [dbt/tests/generic/numeric_range.sql](#code-dbt-tests-generic-numeric-range-sql) | Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments. |
| [dbt/tests/generic/schema.yml](#code-dbt-tests-generic-schema-yml) | Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments. |

Template tài liệu: `docs/practice/system_start.md`, `part1_walkthrough.md`,
`part2_walkthrough.md`. Kết quả/command: `dbt/artifacts/part2_validation.json`.
Inventory file/dòng/hash: `docs/evidence/code_inventory.json`.
Diff code Part 2 so với commit Part 1 `47841ce`: `docs/evidence/part2-code.patch`.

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

<a id="req-p2-s1"></a>

## P2-S1 — **Add `not_null` tests for primary keys**

**Hiểu yêu cầu:** PK thiếu giá trị thì không nhận diện được dòng. Grain khác nhau
có PK khác nhau: order header dùng sales_order_id, order line dùng order_detail_id.

**Đã thực hiện:** giữ not_null trên PK của đủ 13 model và thêm trên mã nghiệp vụ/cột
cần tính toán. Có tổng cộng **22 not_null test**, không phải 22 model. NULL ở cột
FK tùy chọn như person_id hay ship_date không tự động bị cấm.

**File/code làm bằng chứng:**

- [dbt/models/bronze/schema.yml — L1–L253](#code-dbt-models-bronze-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/silver/schema.yml — L1–L246](#code-dbt-models-silver-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/gold/schema.yml — L1–L216](#code-dbt-models-gold-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/scripts/verify_part2.py — L1–L144](#code-dbt-scripts-verify-part2-py): Part 2 chạy build, từng nhóm test, freshness, QA lỗi mẫu và kiểm chứng lại Part 1; lưu evidence.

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

**Expected output:** `PASS=22 WARN=0 ERROR=0 SKIP=0 TOTAL=22`; exit 0. JSON liệt kê PK của đủ 13 model,
có `not_null` và `unique` cho mỗi PK. Nếu FAIL, compiled SQL có điều kiện `is null`;
hãy tìm dòng thiếu mã, không thay tất cả NULL bằng cùng một ID giả.
Bài lab case 2 chứng minh một PK NULL bị test phát hiện.

<a id="req-p2-s2"></a>

## P2-S2 — **Add `unique` tests for identifiers**

**Hiểu yêu cầu:** hai dòng cùng mã ở cùng grain gây JOIN nhân bản và tổng tiền sai.
Unique không thay thế not_null: cần cả hai cho PK.

**Đã thực hiện:** 13 PK có unique, thêm ProductNumber ở Bronze/Silver và
Customer.AccountNumber ở Bronze: **16 unique test**. Không bắt unique
sales_order_id ở fact dòng hàng, vì một đơn có nhiều dòng hợp lệ.

**File/code làm bằng chứng:**

- [dbt/models/bronze/schema.yml — L1–L253](#code-dbt-models-bronze-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/silver/schema.yml — L1–L246](#code-dbt-models-silver-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/gold/schema.yml — L1–L216](#code-dbt-models-gold-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.

```powershell
docker compose exec -T dbt dbt test --select test_name:unique
docker compose exec -T dbt python scripts/inspect_requirement.py P2-S2
```

**Expected output:** `PASS=16 WARN=0 ERROR=0 SKIP=0 TOTAL=16`. Bài lab case 1 và 3 dùng cùng record_id=1:
test unique trả **1 nhóm trùng** với count=2. Vì vậy log `Got 1 result` ở đây không
có nghĩa chỉ có một dòng dữ liệu liên quan.

<a id="req-p2-s3"></a>

## P2-S3 — **Add `relationships` tests for foreign keys**

**Hiểu yêu cầu:** mã khách/sản phẩm ở bảng con phải có trong bảng cha để JOIN không
âm thầm mất dữ liệu. Test relationships mặc định bỏ qua NULL; FK bắt buộc phải có
thêm not_null riêng.

**Đã thực hiện:** 15 relationship test cho các FK/định danh có parent trong pipeline:
Customer→Person; Product→Subcategory; Subcategory→Category; Order→Customer;
Detail→Header/Product; Silver→Bronze/dimension; Gold customer/product→Silver.
StoreID/TerritoryID chưa có dimension nguồn tương ứng trong phạm vi 7 bảng nên
không tuyên bố đã kiểm tra hai miền FK này. Mở rộng nguồn sau này cần bổ sung test.

**File/code làm bằng chứng:**

- [dbt/models/bronze/schema.yml — L1–L253](#code-dbt-models-bronze-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/silver/schema.yml — L1–L246](#code-dbt-models-silver-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/gold/schema.yml — L1–L216](#code-dbt-models-gold-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.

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

**Expected output:** `PASS=15 WARN=0 ERROR=0 SKIP=0 TOTAL=15`. QA case 4 có parent_id=9999 không
thuộc category 1..4 nên một relationship FAIL đúng dự kiến. Với dữ liệu thật, FAIL
thường nghĩa là parent chưa nạp đủ hoặc FK nguồn sai; xem cả hai phía trước khi sửa.

<a id="req-p2-s4"></a>

## P2-S4 — **Add `accepted_values` tests where appropriate**

**Hiểu yêu cầu:** cột phân loại/flag chỉ nhận một tập giá trị có nghĩa. Không áp
accepted_values cho số tiền hoặc tên khách có miền mở.

**Đã thực hiện:** 10 test cho status 1..6, online flag 0/1, email promotion 0/1/2,
is_discontinued/has_discount 0/1, kênh Online/Offline và loại khách Store/Individual.
Giá trị số khai báo `quote: false`; chuỗi dùng quote mặc định. Test này không tự
bảo đảm NOT NULL; việc thiếu giá trị được quyết định riêng theo nghiệp vụ.

**File/code làm bằng chứng:**

- [dbt/models/bronze/schema.yml — L1–L253](#code-dbt-models-bronze-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/silver/schema.yml — L1–L246](#code-dbt-models-silver-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/gold/schema.yml — L1–L216](#code-dbt-models-gold-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.

```powershell
docker compose exec -T dbt dbt test --select test_name:accepted_values
docker compose exec -T dbt python scripts/inspect_requirement.py P2-S4
```

**Expected output:** `PASS=10 WARN=0 ERROR=0 SKIP=0 TOTAL=10`. QA case 5 có category `X` nhưng
miền chỉ A/B nên FAIL. Để biết status 5 là gì, đọc mô tả cột: **Shipped**; không đổi
số status chỉ để vượt qua test.

<a id="req-p2-c1"></a>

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

**File/code làm bằng chứng:**

- [dbt/tests/generic/date_not_before.sql — L1–L11](#code-dbt-tests-generic-date-not-before-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/date_range.sql — L1–L15](#code-dbt-tests-generic-date-range-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/not_blank.sql — L1–L7](#code-dbt-tests-generic-not-blank-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/numeric_range.sql — L1–L21](#code-dbt-tests-generic-numeric-range-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/schema.yml — L1–L33](#code-dbt-tests-generic-schema-yml): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/models/bronze/schema.yml — L1–L253](#code-dbt-models-bronze-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/silver/schema.yml — L1–L246](#code-dbt-models-silver-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/gold/schema.yml — L1–L216](#code-dbt-models-gold-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.

```powershell
docker compose exec -T dbt dbt test --select test_name:numeric_range
docker compose exec -T dbt dbt test --select test_name:date_range
docker compose exec -T dbt dbt test --select test_name:date_not_before
docker compose exec -T dbt dbt test --select test_name:not_blank
docker compose exec -T dbt python scripts/inspect_requirement.py P2-C1
```

**Expected output lần lượt:** `PASS=37 WARN=0 ERROR=0 SKIP=0 TOTAL=37`; `PASS=3 WARN=0 ERROR=0 SKIP=0 TOTAL=3`;
`PASS=7 WARN=0 ERROR=0 SKIP=0 TOTAL=7`; `PASS=9 WARN=0 ERROR=0 SKIP=0 TOTAL=9`. **4 definition tạo 56 test
invocation** trên dữ liệu thật: cùng một khuôn được gọi nhiều lần với cột/tham số khác nhau.
Lab còn gọi 5 invocation custom, nhưng không cộng chúng vào 125 test sản xuất.

<a id="req-p2-c2"></a>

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

**File/code làm bằng chứng:**

- [dbt/tests/assert_gold_customer_activity.sql — L1–L7](#code-dbt-tests-assert-gold-customer-activity-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_order_metrics.sql — L1–L9](#code-dbt-tests-assert-gold-order-metrics-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_product_metrics.sql — L1–L9](#code-dbt-tests-assert-gold-product-metrics-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_revenue_reconciles.sql — L1–L11](#code-dbt-tests-assert-gold-revenue-reconciles-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_order_subtotal_reconciles.sql — L1–L8](#code-dbt-tests-assert-order-subtotal-reconciles-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_sales_line_business_rules.sql — L1–L7](#code-dbt-tests-assert-sales-line-business-rules-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.

```powershell
docker compose exec -T dbt dbt test --select test_type:singular
docker compose exec -T dbt python scripts/inspect_requirement.py P2-C2
```

**Expected output:** `PASS=6 WARN=0 ERROR=0 SKIP=0 TOTAL=6`. Mỗi SELECT trả **0 dòng vi phạm**.
Các tolerance 0.01/0.10 dùng cho chênh lệch làm tròn decimal, không phải ngưỡng bỏ qua
lỗi tùy ý. Doanh thu là net merchandise, chưa thuế/freight; estimated profit dùng giá vốn
hiện tại nên không ép nó phải dương và không gọi nó là lợi nhuận kế toán thực tế.

<a id="req-p2-c3"></a>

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

**File/code làm bằng chứng:**

- [dbt/tests/generic/date_not_before.sql — L1–L11](#code-dbt-tests-generic-date-not-before-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/date_range.sql — L1–L15](#code-dbt-tests-generic-date-range-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/not_blank.sql — L1–L7](#code-dbt-tests-generic-not-blank-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/numeric_range.sql — L1–L21](#code-dbt-tests-generic-numeric-range-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/schema.yml — L1–L33](#code-dbt-tests-generic-schema-yml): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/models/bronze/schema.yml — L1–L253](#code-dbt-models-bronze-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/silver/schema.yml — L1–L246](#code-dbt-models-silver-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/gold/schema.yml — L1–L216](#code-dbt-models-gold-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.

```powershell
docker compose exec -T dbt dbt test --select test_name:numeric_range test_name:date_range test_name:date_not_before test_name:not_blank
docker compose exec -T dbt python scripts/inspect_requirement.py P2-C3
```

**Expected output:** `PASS=56 WARN=0 ERROR=0 SKIP=0 TOTAL=56`.
QA case 6/7/8/9/10 lần lượt minh họa số âm, discount>1, blank, ngày ngoài khoảng,
ship trước order. Case 11 NULL ship date và case 12 discount=1/same-day là **hợp lệ**;
mỗi custom invocation chỉ báo 1 lỗi, chứng minh không bắt nhầm các case biên đó.

<a id="req-p2-f1"></a>

## P2-F1 — **Configure freshness checks for all sources**

**Đã thực hiện:** mọi source table trong `src_adventureworks.yml` đều được check.
Ba nhóm source Sales/Person/Production khai báo loaded_at_field/freshness ở cấp
source, các table kế thừa; tổng cộng **7 bảng**, không nhầm với 3 nhóm source.

**File/code làm bằng chứng:**

- [dbt/models/bronze/src_adventureworks.yml — L1–L191](#code-dbt-models-bronze-src-adventureworks-yml): 7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot.
- [dbt/scripts/verify_part2.py — L1–L144](#code-dbt-scripts-verify-part2-py): Part 2 chạy build, từng nhóm test, freshness, QA lỗi mẫu và kiểm chứng lại Part 1; lưu evidence.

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

<a id="req-p2-f2"></a>

## P2-F2 — **Set appropriate warning and error thresholds**

**Đã thực hiện:** giả định nguồn sống cập nhật hằng ngày: warn_after=24 giờ,
error_after=48 giờ. Đây là SLA **giả định của bài lab**, không phải đo được từ hệ thống
sản xuất hay lịch cập nhật thực tế của Microsoft. Cả 7 bảng có cùng ngưỡng dễ kiểm chứng.

**File/code làm bằng chứng:**

- [dbt/models/bronze/src_adventureworks.yml — L1–L191](#code-dbt-models-bronze-src-adventureworks-yml): 7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot.
- [dbt/scripts/verify_part2.py — L1–L144](#code-dbt-scripts-verify-part2-py): Part 2 chạy build, từng nhóm test, freshness, QA lỗi mẫu và kiểm chứng lại Part 1; lưu evidence.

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

<a id="req-p2-f3"></a>

## P2-F3 — **Document expected data latency**

**Đã thực hiện:** ghi metadata trên từng bảng nguồn và giải thích tại tài liệu này:

- Expected refresh: daily đối với kịch bản nguồn live.
- Expected latency: không vượt 24 giờ; sau 24 giờ cần cảnh báo, sau 48 giờ cần xử lý lỗi nguồn.
- Timestamp hiện có: `ModifiedDate`, thời điểm sửa dữ liệu nghiệp vụ; **không phải ingestion timestamp**.
- AdventureWorks2014: dữ liệu cố định lịch sử, nên không thể cam kết dữ liệu mới mỗi ngày.
- Ngày order nguồn: 2011-05-31 → 2014-06-30; ModifiedDate header mới nhất: 2014-07-07.
- Khi thêm ingestion thật: phải có thời điểm nạp (`ingested_at` hoặc tương đương)
  và thống nhất SLA từ hệ thống nguồn; không sửa đồng hồ hoặc timestamp để che độ trễ.

**File/code làm bằng chứng:**

- [dbt/models/bronze/src_adventureworks.yml — L1–L191](#code-dbt-models-bronze-src-adventureworks-yml): 7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot.
- [dbt/scripts/verify_part2.py — L1–L144](#code-dbt-scripts-verify-part2-py): Part 2 chạy build, từng nhóm test, freshness, QA lỗi mẫu và kiểm chứng lại Part 1; lưu evidence.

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

| Nhóm test dữ liệu thật | Số test PASS |
|---|---:|
| accepted_values | 10 |
| date_not_before | 7 |
| date_range | 3 |
| not_blank | 9 |
| not_null | 22 |
| numeric_range | 37 |
| relationships | 15 |
| singular | 6 |
| unique | 16 |


**Tổng: 13 model + 125 test, PASS=138.**
Lab riêng: 9/9 test FAIL đúng dự kiến; source thật: 7/7 ERROR STALE do snapshot lịch sử.
Thời điểm kiểm chứng (UTC): `2026-12-01T14:15:30.623818+00:00`.
Các con số là kết quả chạy thực tế, không phải output giả định được gõ thay dbt.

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

## Phụ lục — toàn bộ code và bằng chứng file/dòng

Các khối dưới được chép nguyên từ working tree đã kiểm chứng (chuẩn hóa LF ở cuối file).

L1 là dòng đầu trong mỗi khối; so SHA256 với inventory nếu muốn kiểm tra file có đổi sau khi sinh guide.

Code YAML gọi generic test và file SQL định nghĩa test đều được đưa đầy đủ, không chỉ trích một ví dụ.

<a id="code-dbt-models-bronze-schema-yml"></a>

### `dbt/models/bronze/schema.yml`

L1–L253; SHA256 (LF): `a26e830c43990f22648a236ab4c36f463ddfc9333486de26bb43836c4032893e`.

Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.

```yaml
version: 2
models:
- name: brnz_customers
  description: One row per customer_id; projects and standardizes Sales.Customer without joins or row filtering.
  columns:
  - name: customer_id
    description: Unique customer identifier.
    data_tests:
    - not_null
    - unique
  - name: person_id
    description: Optional Person.BusinessEntityID; null for store-only customers.
    data_tests:
    - relationships:
        to: ref('brnz_persons')
        field: person_id
  - name: store_id
    description: Optional store identifier.
  - name: territory_id
    description: Sales territory identifier.
  - name: account_number
    description: Trimmed customer account number.
    data_tests:
    - not_null
    - unique
    - not_blank
  - name: last_modified_date
    description: Source modification timestamp; not ingestion time.
- name: brnz_persons
  description: One row per person_id; projects and standardizes Person.Person without joins or row filtering.
  columns:
  - name: person_id
    description: Unique person identifier.
    data_tests:
    - not_null
    - unique
  - name: first_name
    description: Trimmed first name; blank becomes null.
  - name: last_name
    description: Trimmed last name; blank becomes null.
  - name: email_promotion
    description: 'Email preference: 0 none, 1 AdventureWorks, 2 partners.'
    data_tests:
    - accepted_values:
        values:
        - 0
        - 1
        - 2
        quote: false
  - name: last_modified_date
    description: Source modification timestamp.
- name: brnz_products
  description: One row per product_id; projects and standardizes Production.Product without joins or row filtering.
  columns:
  - name: product_id
    description: Unique product identifier.
    data_tests:
    - not_null
    - unique
  - name: product_name
    description: Trimmed product name.
    data_tests:
    - not_blank
  - name: product_number
    description: Trimmed product code.
    data_tests:
    - not_null
    - unique
    - not_blank
  - name: color
    description: Trimmed color; unspecified remains null.
  - name: standard_cost
    description: Current standard unit cost; not historical cost.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: list_price
    description: Current list unit price.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: subcategory_id
    description: Optional product subcategory identifier.
    data_tests:
    - relationships:
        to: ref('brnz_product_subcategories')
        field: subcategory_id
  - name: sell_start_date
    description: Date the product became available.
  - name: sell_end_date
    description: Optional end of selling period.
    data_tests:
    - date_not_before:
        reference_column: sell_start_date
        allow_null: true
  - name: discontinued_date
    description: Optional discontinuation date.
  - name: last_modified_date
    description: Source modification timestamp.
- name: brnz_product_subcategories
  description: One row per subcategory_id; projects and standardizes Production.ProductSubcategory without joins
    or row filtering.
  columns:
  - name: subcategory_id
    description: Unique subcategory identifier.
    data_tests:
    - not_null
    - unique
  - name: category_id
    description: Parent product category identifier.
    data_tests:
    - relationships:
        to: ref('brnz_product_categories')
        field: category_id
  - name: subcategory_name
    description: Trimmed subcategory name.
    data_tests:
    - not_blank
  - name: last_modified_date
    description: Source modification timestamp.
- name: brnz_product_categories
  description: One row per category_id; projects and standardizes Production.ProductCategory without joins or row
    filtering.
  columns:
  - name: category_id
    description: Unique category identifier.
    data_tests:
    - not_null
    - unique
  - name: category_name
    description: Trimmed category name.
    data_tests:
    - not_blank
  - name: last_modified_date
    description: Source modification timestamp.
- name: brnz_sales_orders
  description: One row per sales_order_id; projects and standardizes Sales.SalesOrderHeader without joins or row
    filtering.
  columns:
  - name: sales_order_id
    description: Unique order header identifier.
    data_tests:
    - not_null
    - unique
  - name: order_date
    description: Order placement date.
    data_tests:
    - date_range:
        min_date: '2000-01-01'
  - name: due_date
    description: Promised due date.
    data_tests:
    - date_not_before:
        reference_column: order_date
  - name: ship_date
    description: Actual shipment date; null if not shipped.
    data_tests:
    - date_not_before:
        reference_column: order_date
        allow_null: true
  - name: status
    description: 1 in process, 2 approved, 3 backordered, 4 rejected, 5 shipped, 6 cancelled.
    data_tests:
    - accepted_values:
        values:
        - 1
        - 2
        - 3
        - 4
        - 5
        - 6
        quote: false
  - name: online_order_flag
    description: 1 online; 0 salesperson/offline order.
    data_tests:
    - accepted_values:
        values:
        - 0
        - 1
        quote: false
  - name: customer_id
    description: Customer placing the order.
    data_tests:
    - relationships:
        to: ref('brnz_customers')
        field: customer_id
  - name: territory_id
    description: Sales territory identifier.
  - name: subtotal
    description: Header merchandise subtotal, excluding tax and freight.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: last_modified_date
    description: Source modification timestamp.
- name: brnz_sales_order_details
  description: One row per order_detail_id; projects and standardizes Sales.SalesOrderDetail without joins or row
    filtering.
  columns:
  - name: order_detail_id
    description: Unique sales order line identifier.
    data_tests:
    - not_null
    - unique
  - name: sales_order_id
    description: Parent order identifier.
    data_tests:
    - relationships:
        to: ref('brnz_sales_orders')
        field: sales_order_id
  - name: product_id
    description: Ordered product identifier.
    data_tests:
    - relationships:
        to: ref('brnz_products')
        field: product_id
  - name: order_qty
    description: Number of units on this order line.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: false
        allow_null: false
  - name: unit_price
    description: Unit selling price before line discount.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: unit_price_discount
    description: Discount fraction, e.g. 0.10 means 10 percent.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
        max_value: 1
  - name: line_total
    description: 'Net merchandise amount: quantity * unit price * (1-discount).'
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: last_modified_date
    description: Source modification timestamp.
```

<a id="code-dbt-models-bronze-src-adventureworks-yml"></a>

### `dbt/models/bronze/src_adventureworks.yml`

L1–L191; SHA256 (LF): `bb4a04cfb3f4efebe597f89cdb1e1f95133abe62122e66be9675dc8ce1d03b9a`.

7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot.

```yaml
version: 2
sources:
- name: adventureworks
  database: AdventureWorks2014
  schema: Sales
  description: Historical AdventureWorks2014 snapshot. ModifiedDate measures source age, not restore time.
  loaded_at_field: ModifiedDate
  freshness:
    warn_after:
      count: 24
      period: hour
    error_after:
      count: 48
      period: hour
  tables:
  - name: Customer
    description: Original Sales.Customer; historical source data is unchanged.
    columns:
    - name: CustomerID
      description: Unique customer identifier.
    - name: PersonID
      description: Optional Person.BusinessEntityID; null for store-only customers.
    - name: StoreID
      description: Optional store identifier.
    - name: TerritoryID
      description: Sales territory identifier.
    - name: AccountNumber
      description: Trimmed customer account number.
    - name: ModifiedDate
      description: Source modification timestamp; not ingestion time.
    meta:
      expected_refresh: daily (assumed SLA for a live source)
      expected_latency_hours: 24
      historical_snapshot: true
      timestamp_semantics: ModifiedDate is a business modification timestamp, not ingestion time.
  - name: SalesOrderHeader
    description: Original Sales.SalesOrderHeader; historical source data is unchanged.
    columns:
    - name: SalesOrderID
      description: Unique order header identifier.
    - name: OrderDate
      description: Order placement date.
    - name: DueDate
      description: Promised due date.
    - name: ShipDate
      description: Actual shipment date; null if not shipped.
    - name: Status
      description: 1 in process, 2 approved, 3 backordered, 4 rejected, 5 shipped, 6 cancelled.
    - name: OnlineOrderFlag
      description: 1 online; 0 salesperson/offline order.
    - name: CustomerID
      description: Customer placing the order.
    - name: TerritoryID
      description: Sales territory identifier.
    - name: SubTotal
      description: Header merchandise subtotal, excluding tax and freight.
    - name: ModifiedDate
      description: Source modification timestamp.
    meta:
      expected_refresh: daily (assumed SLA for a live source)
      expected_latency_hours: 24
      historical_snapshot: true
      timestamp_semantics: ModifiedDate is a business modification timestamp, not ingestion time.
  - name: SalesOrderDetail
    description: Original Sales.SalesOrderDetail; historical source data is unchanged.
    columns:
    - name: SalesOrderDetailID
      description: Unique sales order line identifier.
    - name: SalesOrderID
      description: Parent order identifier.
    - name: ProductID
      description: Ordered product identifier.
    - name: OrderQty
      description: Number of units on this order line.
    - name: UnitPrice
      description: Unit selling price before line discount.
    - name: UnitPriceDiscount
      description: Discount fraction, e.g. 0.10 means 10 percent.
    - name: LineTotal
      description: 'Net merchandise amount: quantity * unit price * (1-discount).'
    - name: ModifiedDate
      description: Source modification timestamp.
    meta:
      expected_refresh: daily (assumed SLA for a live source)
      expected_latency_hours: 24
      historical_snapshot: true
      timestamp_semantics: ModifiedDate is a business modification timestamp, not ingestion time.
- name: adventureworks_person
  database: AdventureWorks2014
  schema: Person
  description: Historical AdventureWorks2014 snapshot. ModifiedDate measures source age, not restore time.
  loaded_at_field: ModifiedDate
  freshness:
    warn_after:
      count: 24
      period: hour
    error_after:
      count: 48
      period: hour
  tables:
  - name: Person
    description: Original Person.Person; historical source data is unchanged.
    columns:
    - name: BusinessEntityID
      description: Unique person identifier.
    - name: FirstName
      description: Trimmed first name; blank becomes null.
    - name: LastName
      description: Trimmed last name; blank becomes null.
    - name: EmailPromotion
      description: 'Email preference: 0 none, 1 AdventureWorks, 2 partners.'
    - name: ModifiedDate
      description: Source modification timestamp.
    meta:
      expected_refresh: daily (assumed SLA for a live source)
      expected_latency_hours: 24
      historical_snapshot: true
      timestamp_semantics: ModifiedDate is a business modification timestamp, not ingestion time.
- name: adventureworks_production
  database: AdventureWorks2014
  schema: Production
  description: Historical AdventureWorks2014 snapshot. ModifiedDate measures source age, not restore time.
  loaded_at_field: ModifiedDate
  freshness:
    warn_after:
      count: 24
      period: hour
    error_after:
      count: 48
      period: hour
  tables:
  - name: Product
    description: Original Production.Product; historical source data is unchanged.
    columns:
    - name: ProductID
      description: Unique product identifier.
    - name: Name
      description: Trimmed product name.
    - name: ProductNumber
      description: Trimmed product code.
    - name: Color
      description: Trimmed color; unspecified remains null.
    - name: StandardCost
      description: Current standard unit cost; not historical cost.
    - name: ListPrice
      description: Current list unit price.
    - name: ProductSubcategoryID
      description: Optional product subcategory identifier.
    - name: SellStartDate
      description: Date the product became available.
    - name: SellEndDate
      description: Optional end of selling period.
    - name: DiscontinuedDate
      description: Optional discontinuation date.
    - name: ModifiedDate
      description: Source modification timestamp.
    meta:
      expected_refresh: daily (assumed SLA for a live source)
      expected_latency_hours: 24
      historical_snapshot: true
      timestamp_semantics: ModifiedDate is a business modification timestamp, not ingestion time.
  - name: ProductSubcategory
    description: Original Production.ProductSubcategory; historical source data is unchanged.
    columns:
    - name: ProductSubcategoryID
      description: Unique subcategory identifier.
    - name: ProductCategoryID
      description: Parent product category identifier.
    - name: Name
      description: Trimmed subcategory name.
    - name: ModifiedDate
      description: Source modification timestamp.
    meta:
      expected_refresh: daily (assumed SLA for a live source)
      expected_latency_hours: 24
      historical_snapshot: true
      timestamp_semantics: ModifiedDate is a business modification timestamp, not ingestion time.
  - name: ProductCategory
    description: Original Production.ProductCategory; historical source data is unchanged.
    columns:
    - name: ProductCategoryID
      description: Unique category identifier.
    - name: Name
      description: Trimmed category name.
    - name: ModifiedDate
      description: Source modification timestamp.
    meta:
      expected_refresh: daily (assumed SLA for a live source)
      expected_latency_hours: 24
      historical_snapshot: true
      timestamp_semantics: ModifiedDate is a business modification timestamp, not ingestion time.
```

<a id="code-dbt-models-gold-schema-yml"></a>

### `dbt/models/gold/schema.yml`

L1–L216; SHA256 (LF): `0e0e2692f592f70173088ed5d699bf34a80f9f8cf8f76e70bf7bd4416a2ec685`.

Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.

```yaml
version: 2
models:
- name: gld_sales_summary
  description: Daily shipped-sales mart, one row per order date. Status=5 only; net merchandise amounts exclude
    tax/freight.
  columns:
  - name: order_date
    description: Unique order placement date with shipped sales.
    data_tests:
    - not_null
    - unique
    - date_range:
        min_date: '2000-01-01'
  - name: total_orders
    description: Distinct shipped order count.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: unique_customers
    description: Distinct customers with shipped orders.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: total_items_sold
    description: Sum of units on shipped order lines.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: total_revenue
    description: Net shipped merchandise revenue; excludes tax and freight.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: avg_order_value
    description: Total net revenue divided by distinct shipped orders.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: avg_order_line_value
    description: Unweighted mean net order-line revenue; distinct from average order value.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: online_orders
    description: Distinct online shipped orders; an order with multiple lines counts once.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: offline_orders
    description: Distinct offline shipped orders.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: discounted_revenue
    description: Net revenue from lines with a positive discount fraction.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: total_discount_amount
    description: Sum of gross minus net line revenue.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
- name: gld_customer_metrics
  description: Customer lifetime shipped-sales mart, one row per customer including nonbuyers.
  columns:
  - name: customer_id
    description: Unique customer identifier; includes customers without shipped sales.
    data_tests:
    - not_null
    - unique
    - relationships:
        to: ref('slvr_customers')
        field: customer_id
  - name: full_name
    description: Display name from Silver customer.
    data_tests:
    - not_blank
  - name: customer_type
    description: Store or Individual.
    data_tests:
    - accepted_values:
        values:
        - Store
        - Individual
  - name: territory_id
    description: Customer sales territory.
  - name: total_orders
    description: Distinct shipped orders, zero if none.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: total_revenue
    description: Net shipped merchandise revenue, zero if none.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: avg_order_value
    description: Net revenue divided by distinct orders, zero if no shipped orders.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: total_items_purchased
    description: Total shipped units, zero if none.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: first_order_date
    description: First shipped order placement date; null if none.
  - name: last_order_date
    description: Last shipped order placement date; null if none.
    data_tests:
    - date_not_before:
        reference_column: first_order_date
        allow_null: true
  - name: orders_with_discount
    description: Distinct shipped orders containing at least one discounted line.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
- name: gld_product_performance
  description: Product shipped-sales mart, one row per product including unsold products; profit uses current standard
    cost.
  columns:
  - name: product_id
    description: Unique product identifier; includes products with no shipped sales.
    data_tests:
    - not_null
    - unique
    - relationships:
        to: ref('slvr_products')
        field: product_id
  - name: product_name
    description: Product name.
  - name: category_name
    description: Product category label.
  - name: subcategory_name
    description: Product subcategory label.
  - name: color
    description: Product color or N/A.
  - name: list_price
    description: Current catalog price.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: standard_cost
    description: Current standard unit cost.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: total_orders
    description: Distinct shipped orders containing this product; not additive across products.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: total_quantity_sold
    description: Units shipped, zero if none.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: total_revenue
    description: Net shipped merchandise revenue, zero if none.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: avg_selling_price
    description: Net revenue divided by units sold (quantity weighted); null if no units.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: true
  - name: estimated_profit
    description: Net revenue minus units multiplied by CURRENT standard cost; estimate, not realized profit.
  - name: estimated_profit_margin_pct
    description: 100 * estimated profit / net revenue; null for zero revenue.
```

<a id="code-dbt-models-qa-qa-part2-invalid-rows-sql"></a>

### `dbt/models/qa/qa_part2_invalid_rows.sql`

L1–L20; SHA256 (LF): `ac0015fbfbcd002f51e15c77ec535a605d2e13e5c5908581f24bfc0c778ad653`.

Part 2 thêm 12 case QA và 9 test cố ý FAIL; disabled trong pipeline mặc định.

```sql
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
```

<a id="code-dbt-models-qa-schema-yml"></a>

### `dbt/models/qa/schema.yml`

L1–L50; SHA256 (LF): `8a696f591e243dcd21e48f17a9225ff92588475e4ebd19eed73c5438f20da133`.

Part 2 thêm 12 case QA và 9 test cố ý FAIL; disabled trong pipeline mặc định.

```yaml
version: 2
models:
  - name: qa_part2_invalid_rows
    description: Opt-in isolated negative-test lab. Cases 1/11/12 are valid boundaries; cases 2..10 each demonstrate one validation failure. Disabled by default.
    columns:
      - name: case_id
        description: Unique fixture row number used to explain the deliberate error.
      - name: record_id
        description: Case 2 is NULL and case 3 duplicates case 1.
        data_tests:
          - not_null
          - unique
      - name: parent_id
        description: Case 4 references nonexistent category 9999.
        data_tests:
          - relationships:
              to: ref('brnz_product_categories')
              field: category_id
      - name: category
        description: Case 5 has X; only A and B are allowed.
        data_tests:
          - accepted_values:
              values: ['A', 'B']
      - name: quantity
        description: Case 6 is negative; the minimum exclusive bound is zero.
        data_tests:
          - numeric_range:
              min_value: 0
              min_inclusive: false
      - name: discount
        description: Case 7 exceeds 1; 0 and 1 are valid inclusive boundaries.
        data_tests:
          - numeric_range:
              min_value: 0
              max_value: 1
      - name: label
        description: Case 8 contains only spaces.
        data_tests:
          - not_blank
      - name: order_date
        description: Case 9 precedes the lower bound.
        data_tests:
          - date_range:
              min_date: '2000-01-01'
      - name: ship_date
        description: Case 10 precedes the order date; case 11 NULL and same-day case 12 are valid.
        data_tests:
          - date_not_before:
              reference_column: order_date
              allow_null: true
```

<a id="code-dbt-models-silver-schema-yml"></a>

### `dbt/models/silver/schema.yml`

L1–L246; SHA256 (LF): `cdcaec231f1bf6d31b2a65a3a696ee046d5498d0be892dfcabf653d6daf9c3f6`.

Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.

```yaml
version: 2
models:
- name: slvr_customers
  description: Customer dimension joining Bronze customers and persons; one row per customer.
  columns:
  - name: customer_id
    description: Unique customer identifier; one row per Sales.Customer.
    data_tests:
    - not_null
    - unique
    - relationships:
        to: ref('brnz_customers')
        field: customer_id
  - name: account_number
    description: Customer account number.
  - name: first_name
    description: Person first name; Unknown when not available.
  - name: last_name
    description: Person last name; Unknown when not available.
  - name: full_name
    description: Store <StoreID> for stores, otherwise person full name with Unknown fallbacks.
    data_tests:
    - not_blank
  - name: customer_type
    description: Store if StoreID is present, otherwise Individual.
    data_tests:
    - accepted_values:
        values:
        - Store
        - Individual
  - name: email_promotion
    description: Person email preference; null when no matching person exists.
    data_tests:
    - accepted_values:
        values:
        - 0
        - 1
        - 2
        quote: false
  - name: store_id
    description: Optional source store identifier.
  - name: territory_id
    description: Sales territory identifier.
  - name: last_modified_date
    description: Latest modification of the joined customer and person.
- name: slvr_products
  description: Product dimension joining Bronze products, subcategories and categories; one row per product.
  columns:
  - name: product_id
    description: Unique product identifier.
    data_tests:
    - not_null
    - unique
    - relationships:
        to: ref('brnz_products')
        field: product_id
  - name: product_name
    description: Trimmed source product name.
    data_tests:
    - not_blank
  - name: product_number
    description: Trimmed source product code.
    data_tests:
    - not_null
    - unique
    - not_blank
  - name: color
    description: Source color, N/A when unspecified.
  - name: standard_cost
    description: Current standard unit cost; not a historical accounting cost.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: list_price
    description: Current catalog price per unit.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: subcategory_id
    description: Optional source subcategory identifier.
    data_tests:
    - relationships:
        to: ref('brnz_product_subcategories')
        field: subcategory_id
  - name: subcategory_name
    description: Subcategory label, Uncategorized if absent.
  - name: category_id
    description: Optional parent category identifier.
    data_tests:
    - relationships:
        to: ref('brnz_product_categories')
        field: category_id
  - name: category_name
    description: Category label, Uncategorized if absent.
  - name: sell_start_date
    description: First availability date.
  - name: sell_end_date
    description: Optional last selling date.
    data_tests:
    - date_not_before:
        reference_column: sell_start_date
        allow_null: true
  - name: is_discontinued
    description: 1 if source DiscontinuedDate exists, otherwise 0.
    data_tests:
    - accepted_values:
        values:
        - 0
        - 1
        quote: false
  - name: last_modified_date
    description: Latest modification of product, subcategory and category.
- name: slvr_sales_orders
  description: Order-line fact joining Bronze headers and details. All statuses and invalid values are retained
    for testing rather than silently dropped.
  columns:
  - name: sales_order_id
    description: Parent order identifier; repeats across order lines.
    data_tests:
    - not_null
    - relationships:
        to: ref('brnz_sales_orders')
        field: sales_order_id
  - name: order_detail_id
    description: Unique order line identifier; model grain.
    data_tests:
    - not_null
    - unique
  - name: order_date
    description: Order placement date.
    data_tests:
    - not_null
    - date_range:
        min_date: '2000-01-01'
  - name: due_date
    description: Promised due date.
    data_tests:
    - date_not_before:
        reference_column: order_date
  - name: ship_date
    description: Shipment date, nullable.
    data_tests:
    - date_not_before:
        reference_column: order_date
        allow_null: true
  - name: status
    description: Source status 1..6; all statuses retained in Silver.
    data_tests:
    - accepted_values:
        values:
        - 1
        - 2
        - 3
        - 4
        - 5
        - 6
        quote: false
  - name: order_channel
    description: Online if OnlineOrderFlag=1, otherwise Offline.
    data_tests:
    - accepted_values:
        values:
        - Online
        - Offline
  - name: customer_id
    description: Customer placing the order.
    data_tests:
    - not_null
    - relationships:
        to: ref('slvr_customers')
        field: customer_id
  - name: territory_id
    description: Order sales territory.
  - name: product_id
    description: Ordered product.
    data_tests:
    - not_null
    - relationships:
        to: ref('slvr_products')
        field: product_id
  - name: order_qty
    description: Units ordered on this line.
    data_tests:
    - not_null
    - numeric_range:
        min_value: 0
        min_inclusive: false
        allow_null: false
  - name: unit_price
    description: Price per unit before discount.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: unit_price_discount
    description: Fractional discount between 0 and 1.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
        max_value: 1
  - name: line_total
    description: Source net merchandise line revenue, excluding tax and freight.
    data_tests:
    - not_null
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: gross_amount
    description: Quantity multiplied by unit price, before discount.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: discount_amount
    description: Gross amount minus net line revenue.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: effective_unit_price
    description: Net line revenue divided by quantity; null for zero quantity.
    data_tests:
    - numeric_range:
        min_value: 0
        min_inclusive: true
        allow_null: false
  - name: has_discount
    description: 1 when the discount fraction is positive, otherwise 0.
    data_tests:
    - accepted_values:
        values:
        - 0
        - 1
        quote: false
  - name: last_modified_date
    description: Latest modification of order header and line.
```

<a id="code-dbt-scripts-build-practice-guides-py"></a>

### `dbt/scripts/build_practice_guides.py`

L1–L181; SHA256 (LF): `16c07ac7767c80cdda445b84fa187f4288003c78fe2829f17fc10527bd77396a`.

Part 2 sinh hai guide, file/line/hash inventory và chép toàn bộ code thật vào phụ lục.

```python
"""Build beginner guides from templates, live code and verified run evidence.

Run from the repository root in Ubuntu: python3 dbt/scripts/build_practice_guides.py
Only Python's standard library is required. This script does not change SQL models.
"""
import hashlib
import difflib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DBT = ROOT / 'dbt'
TEMPLATES = ROOT / 'docs/practice'
REPORT = json.loads((DBT / 'artifacts/part2_validation.json').read_text(encoding='utf-8'))
assert REPORT['status'] == 'pass', 'Run verify_part2.py successfully before publishing verified guides'

BRONZE = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'models/bronze').glob('brnz_*.sql'))
SILVER = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'models/silver').glob('*.sql'))
GOLD = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'models/gold').glob('*.sql'))
SCHEMAS = [f'dbt/models/{layer}/schema.yml' for layer in ('bronze','silver','gold')]
GENERIC = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'tests/generic').glob('*') if path.is_file())
SINGULAR = sorted(str(path.relative_to(ROOT)).replace('\\','/') for path in (DBT/'tests').glob('*.sql'))
SOURCES = ['dbt/models/bronze/src_adventureworks.yml']
INSPECT = ['dbt/scripts/inspect_requirement.py']
VERIFY1 = ['dbt/scripts/verify_part1.py']
SUPPORT = ['docker-compose.yml','dbt/dbt_project.yml','dbt/profiles.yml','dbt/Dockerfile',
           'dbt/requirements.txt','dbt/packages.yml','dbt/package-lock.yml','dbt/.dockerignore',
           'sqlserver/Dockerfile','sqlserver/download_backup.py','sqlserver/restore_db.sh']
REQ_FILES = {
    'P1-B1':SOURCES+BRONZE+['dbt/models/sources.yml'],
    'P1-B2':BRONZE,
    'P1-B3':SOURCES+['dbt/scripts/verify_part2.py'],
    'P1-B4':SCHEMAS+SOURCES+VERIFY1,
    'P1-S1':SILVER+['dbt/dbt_project.yml'],
    'P1-S2':SILVER,
    'P1-S3':SILVER,
    'P1-S4':[SCHEMAS[1]]+GENERIC+SINGULAR,
    'P1-G1':GOLD+[SCHEMAS[2]],
    'P1-G2':GOLD+SINGULAR+VERIFY1,
    'P1-G3':['dbt/dbt_project.yml']+GOLD,
    'P1-G4':GOLD+[SCHEMAS[2]]+SINGULAR+VERIFY1,
    'P2-S1':SCHEMAS+['dbt/scripts/verify_part2.py'],
    'P2-S2':SCHEMAS,
    'P2-S3':SCHEMAS,
    'P2-S4':SCHEMAS,
    'P2-C1':GENERIC+SCHEMAS,
    'P2-C2':SINGULAR,
    'P2-C3':GENERIC+SCHEMAS,
    'P2-F1':SOURCES+['dbt/scripts/verify_part2.py'],
    'P2-F2':SOURCES+['dbt/scripts/verify_part2.py'],
    'P2-F3':SOURCES+['dbt/scripts/verify_part2.py'],
}
PART2_EXTRA = ['dbt/models/qa/qa_part2_invalid_rows.sql','dbt/models/qa/schema.yml',
               'dbt/scripts/configure_part2_tests.py','dbt/scripts/verify_part2.py',
               'dbt/scripts/build_practice_guides.py']

def purpose(path):
    if '/models/bronze/brnz_' in path:
        return 'Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.'
    if '/models/silver/' in path and path.endswith('.sql'):
        return 'Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.'
    if '/models/gold/' in path and path.endswith('.sql'):
        return 'Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.'
    if path in SCHEMAS:
        return 'Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.'
    if path in SOURCES:
        return '7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot.'
    if '/tests/generic/' in path:
        return 'Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.'
    if path in SINGULAR:
        return 'SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.'
    if '/models/qa/' in path:
        return 'Part 2 thêm 12 case QA và 9 test cố ý FAIL; disabled trong pipeline mặc định.'
    descriptions = {
        'docker-compose.yml':'Cấu hình nền được cung cấp; dùng hai service sqlserver/dbt, không sửa file này trong Part 1/2.',
        'dbt/dbt_project.yml':'Cấu hình đường dẫn và materialization/schema; Part 2 chỉ dọn whitespace cuối dòng, không đổi logic.',
        'dbt/profiles.yml':'Part 1 sửa hostname sqlserver và ODBC 18; thông tin kết nối có thể override bằng environment.',
        'dbt/Dockerfile':'Part 1 dùng Python 3.11/Debian 12 và cài ODBC 18, dbt 1.8.7 để chạy được trong WSL.',
        'dbt/requirements.txt':'Part 1 đồng bộ core/adapter 1.8.7, pyodbc 5.1.0 và dotenv.',
        'dbt/packages.yml':'Khai báo dbt_utils của code nền; dbt deps cài package này.',
        'dbt/package-lock.yml':'Khóa phiên bản package dbt đã resolve.',
        'dbt/.dockerignore':'Part 1 loại target/logs/packages/cache khỏi build context.',
        'sqlserver/Dockerfile':'Part 1 chuẩn bị backup AdventureWorks trong image SQL Server 2019.',
        'sqlserver/download_backup.py':'Part 1 tải backup chính thức theo range nhỏ, có retry/timeout/kiểm tra độ dài.',
        'sqlserver/restore_db.sh':'Part 1 chờ readiness, restore nếu chưa có và tạo user lab; giữ database có sẵn.',
        'dbt/models/sources.yml':'Part 1 bỏ nguồn raw.dbo không đúng schema; nguồn thật chỉ khai báo một chỗ.',
        'dbt/scripts/verify_part1.py':'Part 1 đối chiếu catalog/cột, số dòng, Gold metrics với source và index thật.',
        'dbt/scripts/configure_part2_tests.py':'Part 2 thêm khai báo YAML/SLA có thể chạy lại, giữ description và không tạo duplicate test.',
        'dbt/scripts/verify_part2.py':'Part 2 chạy build, từng nhóm test, freshness, QA lỗi mẫu và kiểm chứng lại Part 1; lưu evidence.',
        'dbt/scripts/inspect_requirement.py':'Part 2 thêm command đọc SQL/artifact theo ID requirement cho người mới thực hành.',
        'dbt/scripts/build_practice_guides.py':'Part 2 sinh hai guide, file/line/hash inventory và chép toàn bộ code thật vào phụ lục.',
    }
    return descriptions.get(path, 'Code hỗ trợ requirement; xem toàn bộ source ở phụ lục.')

def anchor(path):
    return 'code-' + re.sub('[^a-z0-9]+','-',path.lower()).strip('-')

def source(path):
    return (ROOT/path).read_text(encoding='utf-8').rstrip()+'\n'

def info(path):
    content = source(path)
    return {'path':path,'line_count':len(content.splitlines()),
            'sha256_lf':hashlib.sha256(content.encode('utf-8')).hexdigest(),'purpose':purpose(path)}

inventory = {}
for part in ('part1','part2'):
    prefix = 'P1-' if part=='part1' else 'P2-'
    reqs = {key:value for key,value in REQ_FILES.items() if key.startswith(prefix)}
    paths = sorted(set(path for files in reqs.values() for path in files) | set(INSPECT)
                   | set(SUPPORT if part=='part1' else PART2_EXTRA))
    # Part 1 references current Part 2 tests; include their definitions and runner too.
    if part=='part1':
        paths = sorted(set(paths+GENERIC+SINGULAR+PART2_EXTRA))
    inventory[part] = {'requirements':reqs,'files':[info(path) for path in paths]}
    body = (TEMPLATES/f'{part}_walkthrough.md').read_text(encoding='utf-8')
    headings = re.findall(r'^## (P[12]-[A-Z]\d) — \*\*(.+)\*\*$',body,re.MULTILINE)
    assert len(headings)==len(reqs), 'Every requirement needs its own heading'
    toc = ['## Mục lục theo từng dòng Requirements','']
    toc += [f'- [{key} — **{title}**](#req-{key.lower()})' for key,title in headings]
    for key,title in headings:
        body = body.replace(f'## {key} — **{title}**',f'<a id="req-{key.lower()}"></a>\n\n## {key} — **{title}**')
    body = body.replace('{{SYSTEM_START}}','\n'.join(toc)+'\n\n'+(TEMPLATES/'system_start.md').read_text(encoding='utf-8'))
    file_map = ['| File (bấm để đọc toàn bộ code) | Mục đích |','|---|---|']
    for path in paths:
        file_map.append(f'| [{path}](#{anchor(path)}) | {purpose(path)} |')
    file_map += ['', 'Template tài liệu: `docs/practice/system_start.md`, `part1_walkthrough.md`,',
                 '`part2_walkthrough.md`. Kết quả/command: `dbt/artifacts/part2_validation.json`.',
                 'Inventory file/dòng/hash: `docs/evidence/code_inventory.json`.',
                 'Diff code Part 2 so với commit Part 1 `47841ce`: `docs/evidence/part2-code.patch`.']
    body = body.replace('{{FILE_MAP}}','\n'.join(file_map))
    for requirement, files in reqs.items():
        links = ['**File/code làm bằng chứng:**']
        for path in dict.fromkeys(files):
            metadata = info(path)
            links.append(f"- [{path} — L1–L{metadata['line_count']}](#{anchor(path)}): {purpose(path)}")
        body = body.replace('{{FILES:'+requirement+'}}','\n\n'.join([links[0],'\n'.join(links[1:])]))
    for group, result in REPORT['requirement_commands'].items():
        count = result['passed']
        body = body.replace('{{EXPECTED:'+group+'}}',f'`PASS={count} WARN=0 ERROR=0 SKIP=0 TOTAL={count}`')
    actual = ['| Nhóm test dữ liệu thật | Số test PASS |','|---|---:|']
    for group,count in REPORT['coverage']['test_types'].items():
        actual.append(f'| {group} | {count} |')
    build_count = REPORT['coverage']['model_count'] + REPORT['coverage']['test_count']
    actual += ['',f"**Tổng: {REPORT['coverage']['model_count']} model + {REPORT['coverage']['test_count']} test, PASS={build_count}.**",
               'Lab riêng: 9/9 test FAIL đúng dự kiến; source thật: 7/7 ERROR STALE do snapshot lịch sử.',
               f"Thời điểm kiểm chứng (UTC): `{REPORT['checked_at_utc']}`.",
               'Các con số là kết quả chạy thực tế, không phải output giả định được gõ thay dbt.']
    body = body.replace('{{ACTUAL_RESULTS}}','\n\n'.join(['\n'.join(actual[:2+len(REPORT['coverage']['test_types'])]),'\n'.join(actual[2+len(REPORT['coverage']['test_types']):])]))
    appendix = ['## Phụ lục — toàn bộ code và bằng chứng file/dòng',
                'Các khối dưới được chép nguyên từ working tree đã kiểm chứng (chuẩn hóa LF ở cuối file).',
                'L1 là dòng đầu trong mỗi khối; so SHA256 với inventory nếu muốn kiểm tra file có đổi sau khi sinh guide.',
                'Code YAML gọi generic test và file SQL định nghĩa test đều được đưa đầy đủ, không chỉ trích một ví dụ.']
    for path in paths:
        metadata = info(path)
        extension = Path(path).suffix
        language = {'.py':'python','.sql':'sql','.yml':'yaml','.sh':'bash','.txt':'text'}.get(extension,'dockerfile' if path.endswith('Dockerfile') else 'text')
        appendix += [f'<a id="{anchor(path)}"></a>',f'### `{path}`',
                     f"L1–L{metadata['line_count']}; SHA256 (LF): `{metadata['sha256_lf']}`.",
                     purpose(path),f'```{language}\n{source(path).rstrip()}\n```']
    assert not re.search(r'\{\{(?:FILES:|EXPECTED:|SYSTEM_START|FILE_MAP|ACTUAL_RESULTS)',body.replace('{{CODE_APPENDIX}}','')), 'Unresolved guide placeholder'
    body = body.replace('{{CODE_APPENDIX}}','\n\n'.join(appendix))
    output = ROOT / ('PART1_DATA_MODELS.md' if part=='part1' else 'PART2_AUTOMATED_TESTING.md')
    output.write_text(body.rstrip()+'\n',encoding='utf-8',newline='\n')
    print(f'Wrote {output.name}: {len(reqs)} requirements, {len(paths)} complete source files')
evidence = ROOT/'docs/evidence'
evidence.mkdir(parents=True,exist_ok=True)
(evidence/'code_inventory.json').write_text(json.dumps(inventory,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
patch = []
code_paths = sorted({item['path'] for entry in inventory.values() for item in entry['files']
                     if item['path'].startswith('dbt/') and Path(item['path']).suffix in ('.sql','.yml','.py')})
for path in code_paths:
    previous = subprocess.run(['git','-c',f'safe.directory={ROOT.as_posix()}','show',f'47841ce:{path}'],
                              cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    before = previous.stdout.splitlines(keepends=True) if previous.returncode==0 else []
    after = source(path).splitlines(keepends=True)
    if before != after:
        patch.extend(difflib.unified_diff(before,after,fromfile='a/'+path if previous.returncode==0 else '/dev/null',tofile='b/'+path))
(evidence/'part2-code.patch').write_text(''.join(patch),encoding='utf-8',newline='\n')
```

<a id="code-dbt-scripts-configure-part2-tests-py"></a>

### `dbt/scripts/configure_part2_tests.py`

L1–L112; SHA256 (LF): `d59b6b7e52d763f09c39eb608416d3aa0e07793db5c86823071efc75a0325988`.

Part 2 thêm khai báo YAML/SLA có thể chạy lại, giữ description và không tạo duplicate test.

```python
"""Idempotently add Part 2 declarations, preserving model/column descriptions."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
additions = {}

def add(model, column, *tests):
    additions.setdefault(model, {}).setdefault(column, []).extend(tests)

def relationship(model, column, parent, field):
    add(model, column, {'relationships': {'to': f"ref('{parent}')", 'field': field}})

def values(model, column, allowed, quote=True):
    add(model, column, {'accepted_values': {'values': allowed, 'quote': quote}})

def numeric(model, column, lower=0, upper=None, inclusive=True, allow_null=False):
    bounds = {'min_value': lower, 'min_inclusive': inclusive, 'allow_null': allow_null}
    if upper is not None:
        bounds['max_value'] = upper
    add(model, column, {'numeric_range': bounds})

for model, column, parent, field in [
    ('brnz_customers','person_id','brnz_persons','person_id'),
    ('brnz_products','subcategory_id','brnz_product_subcategories','subcategory_id'),
    ('brnz_product_subcategories','category_id','brnz_product_categories','category_id'),
    ('brnz_sales_orders','customer_id','brnz_customers','customer_id'),
    ('brnz_sales_order_details','sales_order_id','brnz_sales_orders','sales_order_id'),
    ('brnz_sales_order_details','product_id','brnz_products','product_id'),
    ('slvr_customers','customer_id','brnz_customers','customer_id'),
    ('slvr_products','product_id','brnz_products','product_id'),
    ('slvr_products','subcategory_id','brnz_product_subcategories','subcategory_id'),
    ('slvr_products','category_id','brnz_product_categories','category_id'),
    ('gld_customer_metrics','customer_id','slvr_customers','customer_id'),
    ('gld_product_performance','product_id','slvr_products','product_id'),
]:
    relationship(model, column, parent, field)

for model in ('brnz_products','slvr_products'):
    add(model, 'product_number', 'not_null', 'unique', 'not_blank')
    add(model, 'product_name', 'not_blank')
    numeric(model, 'standard_cost')
    numeric(model, 'list_price')
    add(model, 'sell_end_date', {'date_not_before': {'reference_column':'sell_start_date','allow_null':True}})
add('brnz_customers', 'account_number', 'not_null', 'unique', 'not_blank')
for model in ('brnz_product_categories','brnz_product_subcategories'):
    add(model, 'category_name' if model.endswith('categories') and not model.endswith('subcategories') else 'subcategory_name', 'not_blank')
values('brnz_persons','email_promotion',[0,1,2],False)
values('slvr_customers','email_promotion',[0,1,2],False)
values('brnz_sales_orders','status',[1,2,3,4,5,6],False)
values('brnz_sales_orders','online_order_flag',[0,1],False)
values('slvr_products','is_discontinued',[0,1],False)
values('slvr_sales_orders','has_discount',[0,1],False)
values('slvr_sales_orders','order_channel',['Online','Offline'])
values('slvr_customers','customer_type',['Store','Individual'])
for model in ('slvr_customers','gld_customer_metrics'):
    add(model, 'full_name', 'not_blank')

for model in ('brnz_sales_orders','slvr_sales_orders'):
    add(model,'order_date',{'date_range':{'min_date':'2000-01-01'}})
    add(model,'due_date',{'date_not_before':{'reference_column':'order_date'}})
    add(model,'ship_date',{'date_not_before':{'reference_column':'order_date','allow_null':True}})
numeric('brnz_sales_orders','subtotal')
for model in ('brnz_sales_order_details','slvr_sales_orders'):
    numeric(model,'order_qty',inclusive=False)
    numeric(model,'unit_price')
    numeric(model,'unit_price_discount',upper=1)
    numeric(model,'line_total')
for column in ('gross_amount','discount_amount','effective_unit_price'):
    numeric('slvr_sales_orders',column)

for model, columns in {
    'gld_sales_summary':['total_orders','unique_customers','total_items_sold','total_revenue','avg_order_value','avg_order_line_value','online_orders','offline_orders','discounted_revenue','total_discount_amount'],
    'gld_customer_metrics':['total_orders','total_revenue','avg_order_value','total_items_purchased','orders_with_discount'],
    'gld_product_performance':['list_price','standard_cost','total_orders','total_quantity_sold','total_revenue'],
}.items():
    for column in columns:
        numeric(model,column)
numeric('gld_product_performance','avg_selling_price',allow_null=True)
# Negative estimated profit is meaningful and must not be rejected as dirty data.
add('gld_sales_summary','order_date',{'date_range':{'min_date':'2000-01-01'}})
add('gld_customer_metrics','last_order_date',{'date_not_before':{'reference_column':'first_order_date','allow_null':True}})

for layer in ('bronze','silver','gold'):
    path = ROOT / 'models' / layer / 'schema.yml'
    document = yaml.safe_load(path.read_text(encoding='utf-8'))
    for model in document['models']:
        for column in model['columns']:
            existing = column.setdefault('data_tests', [])
            for test in additions.get(model['name'], {}).get(column['name'], []):
                kind = test if isinstance(test, str) else next(iter(test))
                kinds = [entry if isinstance(entry, str) else next(iter(entry)) for entry in existing]
                if kind not in kinds:
                    existing.append(test)
            if not existing:
                column.pop('data_tests')
    path.write_text(yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=110), encoding='utf-8', newline='\n')
print('Updated Bronze/Silver/Gold schema.yml test declarations.')

source_path = ROOT / 'models/bronze/src_adventureworks.yml'
sources = yaml.safe_load(source_path.read_text(encoding='utf-8'))
for source in sources['sources']:
    for table in source['tables']:
        table['meta'] = {
            'expected_refresh': 'daily (assumed SLA for a live source)',
            'expected_latency_hours': 24,
            'historical_snapshot': True,
            'timestamp_semantics': 'ModifiedDate is a business modification timestamp, not ingestion time.',
        }
source_path.write_text(yaml.safe_dump(sources, sort_keys=False, allow_unicode=True, width=110), encoding='utf-8', newline='\n')
print('Documented daily-source SLA and historical snapshot semantics on all 7 source tables.')
```

<a id="code-dbt-scripts-inspect-requirement-py"></a>

### `dbt/scripts/inspect_requirement.py`

L1–L87; SHA256 (LF): `edbcb3cda668c17b6b01c942499099c853c0e1cc2f0b74f4883a2fd925b884b5`.

Part 2 thêm command đọc SQL/artifact theo ID requirement cho người mới thực hành.

```python
"""Read-only SQL/artifact inspection for the requirement-by-requirement guides."""
import json
import os
from pathlib import Path
import sys

import pyodbc

ROOT = Path(__file__).resolve().parents[1]

def artifact(name):
    return json.loads((ROOT / 'artifacts' / name).read_text(encoding='utf-8'))

checks = {
    'P1-B1': '''SELECT 'Sales.Customer' AS source, (SELECT COUNT(*) FROM Sales.Customer) AS source_rows, (SELECT COUNT(*) FROM bronze.brnz_customers) AS bronze_rows
UNION ALL SELECT 'Person.Person', (SELECT COUNT(*) FROM Person.Person), (SELECT COUNT(*) FROM bronze.brnz_persons)
UNION ALL SELECT 'Production.Product', (SELECT COUNT(*) FROM Production.Product), (SELECT COUNT(*) FROM bronze.brnz_products)
UNION ALL SELECT 'Production.ProductSubcategory', (SELECT COUNT(*) FROM Production.ProductSubcategory), (SELECT COUNT(*) FROM bronze.brnz_product_subcategories)
UNION ALL SELECT 'Production.ProductCategory', (SELECT COUNT(*) FROM Production.ProductCategory), (SELECT COUNT(*) FROM bronze.brnz_product_categories)
UNION ALL SELECT 'Sales.SalesOrderHeader', (SELECT COUNT(*) FROM Sales.SalesOrderHeader), (SELECT COUNT(*) FROM bronze.brnz_sales_orders)
UNION ALL SELECT 'Sales.SalesOrderDetail', (SELECT COUNT(*) FROM Sales.SalesOrderDetail), (SELECT COUNT(*) FROM bronze.brnz_sales_order_details)''',
    'P1-B2': '''SELECT COUNT(*) AS dirty_nonnull_product_names FROM bronze.brnz_products
WHERE product_name IS NOT NULL AND (DATALENGTH(product_name) <> DATALENGTH(LTRIM(RTRIM(product_name))) OR LEN(product_name)=0)''',
    'P1-S1': "SELECT name AS silver_model FROM sys.tables WHERE schema_id=SCHEMA_ID('silver') ORDER BY name",
    'P1-S2': '''SELECT TOP (5) order_detail_id, order_qty, unit_price, unit_price_discount, line_total,
gross_amount, discount_amount, effective_unit_price, order_channel, has_discount
FROM silver.slvr_sales_orders WHERE has_discount=1 ORDER BY order_detail_id''',
    'P1-S3': '''SELECT (SELECT COUNT(*) FROM Sales.SalesOrderDetail) AS source_lines,
(SELECT COUNT(*) FROM bronze.brnz_sales_orders h JOIN bronze.brnz_sales_order_details d ON h.sales_order_id=d.sales_order_id) AS bronze_join_lines,
(SELECT COUNT(*) FROM silver.slvr_sales_orders) AS silver_lines''',
    'P1-G1': "SELECT name AS gold_mart FROM sys.tables WHERE schema_id=SCHEMA_ID('gold') ORDER BY name",
    'P1-G2': '''SELECT SUM(total_orders) AS total_orders, SUM(total_items_sold) AS units, SUM(total_revenue) AS revenue,
SUM(online_orders) AS online_orders, SUM(offline_orders) AS offline_orders FROM gold.gld_sales_summary''',
    'P1-G3': '''SELECT t.name AS mart, i.name AS index_name, i.is_unique FROM sys.indexes i
JOIN sys.tables t ON t.object_id=i.object_id JOIN sys.schemas s ON s.schema_id=t.schema_id
WHERE s.name='gold' AND i.name LIKE 'ix_gld_%' ORDER BY t.name''',
    'P1-G4': '''SELECT 'customer' AS mart, COUNT(*) AS rows_without_sales,
SUM(CASE WHEN total_revenue=0 AND total_items_purchased=0 AND avg_order_value=0 AND first_order_date IS NULL AND last_order_date IS NULL THEN 0 ELSE 1 END) AS invalid_rows
FROM gold.gld_customer_metrics WHERE total_orders=0
UNION ALL SELECT 'product', COUNT(*), SUM(CASE WHEN total_revenue=0 AND avg_selling_price IS NULL AND estimated_profit_margin_pct IS NULL THEN 0 ELSE 1 END)
FROM gold.gld_product_performance WHERE total_quantity_sold=0''',
}

if len(sys.argv) != 2:
    raise SystemExit('Usage: python scripts/inspect_requirement.py P1-B1 (or another ID from the guides)')
requirement = sys.argv[1]
if requirement in checks:
    settings = {
        'DRIVER':os.getenv('DBT_SQLSERVER_DRIVER','ODBC Driver 18 for SQL Server'),
        'SERVER':os.getenv('DBT_SQLSERVER_HOST','sqlserver'), 'DATABASE':'AdventureWorks2014',
        'UID':os.getenv('DBT_SQLSERVER_USER','imrandbtnew'), 'PWD':os.getenv('DBT_SQLSERVER_PASSWORD','Imran@12345'),
        'Encrypt':'yes', 'TrustServerCertificate':'yes',
    }
    connection_string = ';'.join(k+'={'+v.replace('}','}}')+'}' for k,v in settings.items())
    with pyodbc.connect(connection_string) as connection:
        cursor = connection.cursor()
        cursor.execute(checks[requirement])
        columns = [column[0] for column in cursor.description]
        output = [dict(zip(columns,row)) for row in cursor.fetchall()]
    print('SQL (read-only):\n' + checks[requirement])
elif requirement == 'P1-B4':
    report = artifact('part1_validation.json')
    output = {'model_count':report['model_count'], 'documented_columns':sum(report['documented_columns'].values()),
              'by_model':report['documented_columns']}
elif requirement in ('P1-B3','P2-F1','P2-F2','P2-F3'):
    report = artifact('part2_validation.json')
    output = {'command':report['freshness_command'], 'freshness':report['freshness']}
    if requirement == 'P2-F3':
        manifest = json.loads((ROOT / 'target/manifest.json').read_text(encoding='utf-8'))
        output['latency_metadata'] = {name:node['meta'] for name,node in manifest['sources'].items()}
elif requirement == 'P1-S4':
    report = artifact('part2_validation.json')
    output = {name:value for name,value in report['coverage']['models'].items() if name.startswith('slvr_')}
elif requirement in ('P2-S1','P2-S2','P2-S3','P2-S4'):
    name = {'P2-S1':'not_null','P2-S2':'unique','P2-S3':'relationships','P2-S4':'accepted_values'}[requirement]
    report = artifact('part2_validation.json')
    output = {'test_type':name, 'result':report['requirement_commands'][name],
              'primary_key_coverage':report['coverage']['models'] if requirement=='P2-S1' else None}
elif requirement in ('P2-C1','P2-C3'):
    report = artifact('part2_validation.json')
    output = {name:report['requirement_commands'][name] for name in ('numeric_range','date_range','date_not_before','not_blank')}
elif requirement == 'P2-C2':
    report = artifact('part2_validation.json')
    output = report['requirement_commands']['business_rules']
else:
    raise SystemExit(f'Unknown requirement ID: {requirement}')
print(json.dumps(output, indent=2, ensure_ascii=False, default=str))
```

<a id="code-dbt-scripts-verify-part2-py"></a>

### `dbt/scripts/verify_part2.py`

L1–L144; SHA256 (LF): `c8a79b98832c22bd66587a9b6ca0032c0c627bc6cdada712715a97e4caf2cc4f`.

Part 2 chạy build, từng nhóm test, freshness, QA lỗi mẫu và kiểm chứng lại Part 1; lưu evidence.

```python
"""Run Part 2, preserve evidence, and prove bad QA rows are detected.

Usage inside the dbt container: python scripts/verify_part2.py
All subprocess arguments are passed as a list; no shell quoting is required.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts'
ARTIFACTS.mkdir(exist_ok=True)

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))

def save(name, value):
    (ARTIFACTS / name).write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str) + '\n', encoding='utf-8')

def run(label, arguments, expected=(0,)):
    print(f'[{label}] {" ".join(arguments)}', flush=True)
    with (ARTIFACTS / f'part2-{label}.log').open('w', encoding='utf-8') as output:
        result = subprocess.run(arguments, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, text=True)
    if result.returncode not in expected:
        log = (ARTIFACTS / f'part2-{label}.log').read_text(encoding='utf-8')
        print(log[-8000:], file=sys.stderr)
        raise RuntimeError(f'{label} exited {result.returncode}; expected {expected}')
    return {'command':arguments, 'exit_code':result.returncode, 'log':f'artifacts/part2-{label}.log'}

report = {'checked_at_utc':datetime.now(timezone.utc).isoformat(), 'status':'running'}
try:
    report['build'] = run('build', ['dbt','build'])
    build = read_json(ROOT / 'target/run_results.json')
    save('part2-build-results.json', build)
    manifest = read_json(ROOT / 'target/manifest.json')
    models = {key:node for key,node in manifest['nodes'].items()
              if node['resource_type']=='model' and node['package_name']=='dbt_sqlserver_project'}
    tests = {key:node for key,node in manifest['nodes'].items()
             if node['resource_type']=='test' and node['package_name']=='dbt_sqlserver_project' and node['config']['enabled']}
    assert len(models) == 13, f'Expected 13 production models, found {len(models)}'
    assert all(row['status'] in ('pass','success') for row in build['results']), 'Build contains failed or skipped nodes'
    results = {row['unique_id']:row for row in build['results']}
    assert set(models).issubset(results), 'Build did not execute every production model'
    assert set(tests).issubset(results), 'Build did not execute every production test'

    primary_keys = {
        'brnz_customers':'customer_id','brnz_persons':'person_id','brnz_products':'product_id',
        'brnz_product_subcategories':'subcategory_id','brnz_product_categories':'category_id',
        'brnz_sales_orders':'sales_order_id','brnz_sales_order_details':'order_detail_id',
        'slvr_customers':'customer_id','slvr_products':'product_id','slvr_sales_orders':'order_detail_id',
        'gld_customer_metrics':'customer_id','gld_product_performance':'product_id','gld_sales_summary':'order_date',
    }
    coverage = {}
    for model_id, model in models.items():
        attached = [test for test in tests.values() if test.get('attached_node') == model_id]
        key = primary_keys[model['name']]
        key_tests = {test.get('test_metadata',{}).get('name') for test in attached
                     if test.get('column_name') == key}
        assert {'not_null','unique'} <= key_tests, f"Missing PK tests: {model['name']}.{key}"
        coverage[model['name']] = {'primary_key':key, 'primary_key_tests':sorted(key_tests),
                                 'attached_test_count':len(attached)}
    names = Counter(node.get('test_metadata',{}).get('name','singular') for node in tests.values())
    expected_custom = {'numeric_range','date_range','date_not_before','not_blank'}
    assert expected_custom <= names.keys(), 'Not every custom generic test has a production invocation'
    report['coverage'] = {'model_count':len(models), 'test_count':len(tests),
                          'test_types':dict(sorted(names.items())), 'models':coverage}

    groups = {}
    for name in ('not_null','unique','relationships','accepted_values','numeric_range','date_range','date_not_before','not_blank'):
        item = run(name, ['dbt','test','--select',f'test_name:{name}'])
        group_results = read_json(ROOT / 'target/run_results.json')['results']
        assert group_results and all(row['status']=='pass' for row in group_results), f'Group {name} did not pass'
        item.update(test_count=len(group_results), passed=len(group_results))
        groups[name] = item
    item = run('business-rules', ['dbt','test','--select','test_type:singular'])
    singular_results = read_json(ROOT / 'target/run_results.json')['results']
    assert len(singular_results) >= 6 and all(row['status']=='pass' for row in singular_results)
    item.update(test_count=len(singular_results), passed=len(singular_results))
    groups['business_rules'] = item
    report['requirement_commands'] = groups

    report['freshness_command'] = run('freshness', ['dbt','source','freshness'], expected=(1,))
    fresh = read_json(ROOT / 'target/sources.json')
    save('part2-sources.json', fresh)
    assert len(manifest['sources']) == len(fresh['results']) == 7, 'Freshness must cover all seven sources'
    freshness = []
    for result in fresh['results']:
        node = manifest['sources'][result['unique_id']]
        assert result['status']=='error' and result.get('max_loaded_at'), 'Expected stale data, not a query/runtime error'
        assert node['loaded_at_field']=='ModifiedDate'
        assert node['freshness']['warn_after']=={'count':24,'period':'hour'}
        assert node['freshness']['error_after']=={'count':48,'period':'hour'}
        assert node['meta']['expected_latency_hours']==24
        freshness.append({'source':result['unique_id'], 'status':result['status'],
                          'max_loaded_at':result['max_loaded_at'],
                          'age_seconds':result['max_loaded_at_time_ago_in_s'],
                          'warn_after_hours':24, 'error_after_hours':48})
    report['freshness'] = {'source_count':7, 'stale_count':7,
                           'interpretation':'Historical snapshot is stale. This is not a freshness PASS.', 'sources':freshness}

    lab_args = ['--vars',json.dumps({'enable_part2_test_lab':True}), '--target-path','target/part2-lab']
    report['negative_lab_setup'] = run('negative-lab-setup', ['dbt','run','--select','qa_part2_invalid_rows'] + lab_args)
    report['negative_lab_command'] = run('negative-lab', ['dbt','test','--select','qa_part2_invalid_rows','--store-failures'] + lab_args, expected=(1,))
    lab_results = read_json(ROOT / 'target/part2-lab/run_results.json')
    lab_manifest = read_json(ROOT / 'target/part2-lab/manifest.json')
    save('part2-negative-lab-results.json', lab_results)
    failures = []
    for result in lab_results['results']:
        node = lab_manifest['nodes'][result['unique_id']]
        assert result['status']=='fail' and result['failures']==1, f'Unexpected QA result: {result}'
        failures.append({'test':node['name'], 'type':node['test_metadata']['name'],
                         'column':node.get('column_name'), 'failures':result['failures'],
                         'failure_relation':node.get('relation_name')})
    assert len(failures)==9, f'Expected nine deliberately failing test invocations, got {len(failures)}'
    report['negative_lab'] = {'status':'expected failures observed', 'failed_tests':9,
                              'note':'The unique test returns one duplicate-key group, representing two rows.', 'tests':failures}

    report['docs'] = run('docs', ['dbt','docs','generate'])
    report['part1_regression'] = run('part1-regression', [sys.executable,'scripts/verify_part1.py'])
    part1 = read_json(ARTIFACTS / 'part1_validation.json')
    assert part1['status']=='pass'
    report['part1_summary'] = {'documented_columns':sum(part1['documented_columns'].values()),
                               'model_count':part1['model_count'], 'source_metrics':part1['source_metrics']}
    # Make the current evidence readable by inspection commands before final status.
    save('part2_validation.json', report)
    report['requirement_inspections'] = {}
    requirement_ids = [f'P1-B{i}' for i in range(1,5)] + [f'P1-S{i}' for i in range(1,5)] + [f'P1-G{i}' for i in range(1,5)]
    requirement_ids += [f'P2-S{i}' for i in range(1,5)] + [f'P2-C{i}' for i in range(1,4)] + [f'P2-F{i}' for i in range(1,4)]
    for requirement in requirement_ids:
        report['requirement_inspections'][requirement] = run('inspect-'+requirement, [sys.executable,'scripts/inspect_requirement.py',requirement])
    report['status'] = 'pass'
    report['meaning'] = 'Production model/data tests pass; QA errors are detected; all real sources are correctly reported stale.'
except Exception as error:
    report['status'] = 'failed'
    report['error'] = str(error)
    save('part2_validation.json', report)
    raise
save('part2_validation.json', report)
print(json.dumps({'status':report['status'], 'coverage':report['coverage']['test_types'],
                  'production_tests':report['coverage']['test_count'], 'negative_lab_failures':9,
                  'stale_sources':7, 'report':'artifacts/part2_validation.json'}, indent=2))
```

<a id="code-dbt-tests-assert-gold-customer-activity-sql"></a>

### `dbt/tests/assert_gold_customer_activity.sql`

L1–L7; SHA256 (LF): `fce5c54fdef9cc74893c8611568fa205e92dc3313da16d881b196d5ca42907b7`.

SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.

```sql
select customer_id
from {{ ref('gld_customer_metrics') }}
where orders_with_discount > total_orders
   or (total_orders = 0 and (first_order_date is not null or last_order_date is not null
       or total_revenue <> 0 or total_items_purchased <> 0 or avg_order_value <> 0))
   or (total_orders > 0 and (first_order_date is null or last_order_date is null
       or first_order_date > last_order_date))
```

<a id="code-dbt-tests-assert-gold-order-metrics-sql"></a>

### `dbt/tests/assert_gold_order_metrics.sql`

L1–L9; SHA256 (LF): `3038454642c9cd47f747423215f2c5d9694f89c58d0449155f8f3c22e53d7016`.

SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.

```sql
select cast(order_date as varchar(30)) as entity_id, 'daily' as mart
from {{ ref('gld_sales_summary') }}
where online_orders + offline_orders <> total_orders
   or abs(avg_order_value * total_orders - total_revenue) > 0.10
union all
select cast(customer_id as varchar(30)), 'customer'
from {{ ref('gld_customer_metrics') }}
where orders_with_discount > total_orders
   or abs(avg_order_value * total_orders - total_revenue) > 0.10
```

<a id="code-dbt-tests-assert-gold-product-metrics-sql"></a>

### `dbt/tests/assert_gold_product_metrics.sql`

L1–L9; SHA256 (LF): `09e85c7c813d27f08c447d1c9cfc4706a6e008350f1f73cd4432510394a8fc59`.

SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.

```sql
select product_id
from {{ ref('gld_product_performance') }}
where abs(estimated_profit - (total_revenue - total_quantity_sold * standard_cost)) > 0.01
   or (total_quantity_sold = 0 and avg_selling_price is not null)
   or (total_quantity_sold > 0 and (avg_selling_price is null
       or abs(avg_selling_price * total_quantity_sold - total_revenue) > 0.10))
   or (total_revenue = 0 and estimated_profit_margin_pct is not null)
   or (total_revenue <> 0 and (estimated_profit_margin_pct is null
       or abs(estimated_profit_margin_pct - estimated_profit / nullif(total_revenue, 0) * 100) > 0.01))
```

<a id="code-dbt-tests-assert-gold-revenue-reconciles-sql"></a>

### `dbt/tests/assert_gold_revenue_reconciles.sql`

L1–L11; SHA256 (LF): `251e8142b8f0674096b27b4e94d9c0dd4ad087272e13c370617ff98ed916cd96`.

SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.

```sql
with source_total as (
    select coalesce(sum(line_total), 0) as revenue from {{ ref('slvr_sales_orders') }} where status = 5
), mart_totals as (
    select 'daily' as mart, coalesce(sum(total_revenue), 0) as revenue from {{ ref('gld_sales_summary') }}
    union all
    select 'customer', coalesce(sum(total_revenue), 0) from {{ ref('gld_customer_metrics') }}
    union all
    select 'product', coalesce(sum(total_revenue), 0) from {{ ref('gld_product_performance') }}
)
select m.mart from mart_totals m cross join source_total s
where abs(m.revenue - s.revenue) > 0.01
```

<a id="code-dbt-tests-assert-order-subtotal-reconciles-sql"></a>

### `dbt/tests/assert_order_subtotal_reconciles.sql`

L1–L8; SHA256 (LF): `f0eb701c6558e0922ac901ab52bfdf5e6c88f9349c7020cc260e685a7eb92311`.

SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.

```sql
with totals as (
    select sales_order_id, sum(line_total) as net_revenue
    from {{ ref('slvr_sales_orders') }} group by sales_order_id
)
select h.sales_order_id
from {{ ref('brnz_sales_orders') }} h
left join totals t on h.sales_order_id = t.sales_order_id
where t.sales_order_id is null or abs(h.subtotal - t.net_revenue) > 0.01
```

<a id="code-dbt-tests-assert-sales-line-business-rules-sql"></a>

### `dbt/tests/assert_sales_line_business_rules.sql`

L1–L7; SHA256 (LF): `61bd3980359c329159a918ffa079e693b9d6ebb26a697c89581415213ef4a708`.

SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.

```sql
-- Report invalid input instead of hiding it in a WHERE clause.
select order_detail_id
from {{ ref('slvr_sales_orders') }}
where order_qty <= 0 or unit_price < 0
   or unit_price_discount < 0 or unit_price_discount > 1
   or abs(line_total - unit_price * order_qty * (1 - unit_price_discount)) > 0.01
   or due_date < order_date or ship_date < order_date
```

<a id="code-dbt-tests-generic-date-not-before-sql"></a>

### `dbt/tests/generic/date_not_before.sql`

L1–L11; SHA256 (LF): `7eb5bf78b8a672eeee345329d8e75f51c1016978a055ccde502fd30fa1f7174e`.

Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.

```sql
{% test date_not_before(model, column_name, reference_column, allow_null=false) %}
{# Optional end dates may be NULL; a present end date needs a valid start date. #}
select *
from {{ model }}
where
    {% if not allow_null %} {{ column_name }} is null or {% endif %}
    (
        {{ column_name }} is not null
        and ({{ reference_column }} is null or {{ column_name }} < {{ reference_column }})
    )
{% endtest %}
```

<a id="code-dbt-tests-generic-date-range-sql"></a>

### `dbt/tests/generic/date_range.sql`

L1–L15; SHA256 (LF): `930bad042907bf8aef47d642c1a9186799a47e23c39653046a89663b29cd677a`.

Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.

```sql
{% test date_range(model, column_name, min_date='2000-01-01', max_date=none, allow_null=false) %}
{# max_date omitted means today's UTC date, not an artificial sample-data clock. #}
select *
from {{ model }}
where
    {% if not allow_null %} {{ column_name }} is null or {% endif %}
    (
        {{ column_name }} is not null and (
            cast({{ column_name }} as date) < cast('{{ min_date }}' as date)
            or cast({{ column_name }} as date) >
            {% if max_date is not none %} cast('{{ max_date }}' as date)
            {% else %} cast(getutcdate() as date) {% endif %}
        )
    )
{% endtest %}
```

<a id="code-dbt-tests-generic-not-blank-sql"></a>

### `dbt/tests/generic/not_blank.sql`

L1–L7; SHA256 (LF): `08a5d9e54522b3043dc9b68c8beef7d532e4e1e4a94fb03565874b634254f3eb`.

Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.

```sql
{% test not_blank(model, column_name, allow_null=false) %}
select *
from {{ model }}
where
    {% if not allow_null %} {{ column_name }} is null or {% endif %}
    ({{ column_name }} is not null and len(ltrim(rtrim({{ column_name }}))) = 0)
{% endtest %}
```

<a id="code-dbt-tests-generic-numeric-range-sql"></a>

### `dbt/tests/generic/numeric_range.sql`

L1–L21; SHA256 (LF): `8a8ed01cc3c3de5f6ec949d1662318b2314709f0095e97ea6e7dcf51ba848676`.

Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.

```sql
{% test numeric_range(model, column_name, min_value=none, max_value=none, min_inclusive=true, max_inclusive=true, allow_null=false) %}
{# Return invalid rows: dbt passes only when the result has zero rows. #}
{% if min_value is none and max_value is none %}
    {{ exceptions.raise_compiler_error('numeric_range requires min_value or max_value') }}
{% endif %}
select *
from {{ model }}
where
    {% if not allow_null %} {{ column_name }} is null or {% endif %}
    (
        {{ column_name }} is not null and (
            1 = 0
            {% if min_value is not none %}
            or {{ column_name }} {{ '<' if min_inclusive else '<=' }} {{ min_value }}
            {% endif %}
            {% if max_value is not none %}
            or {{ column_name }} {{ '>' if max_inclusive else '>=' }} {{ max_value }}
            {% endif %}
        )
    )
{% endtest %}
```

<a id="code-dbt-tests-generic-schema-yml"></a>

### `dbt/tests/generic/schema.yml`

L1–L33; SHA256 (LF): `8377702b1efcb1d0fc88e22efb13e910bd162fbbbf6733bd277cd841c2114d62`.

Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.

```yaml
version: 2
macros:
  - name: test_numeric_range
    description: Reject NULL by default and numbers outside configurable inclusive/exclusive limits. Used for positive quantities, nonnegative money and fractional discounts.
    arguments:
      - {name: model, type: Relation, description: Relation supplied by dbt.}
      - {name: column_name, type: string, description: Numeric column to validate.}
      - {name: min_value, type: number, description: Optional lower bound.}
      - {name: max_value, type: number, description: Optional upper bound.}
      - {name: min_inclusive, type: boolean, description: Whether equality to the lower bound is allowed.}
      - {name: max_inclusive, type: boolean, description: Whether equality to the upper bound is allowed.}
      - {name: allow_null, type: boolean, description: Whether NULL is a valid business value.}
  - name: test_date_range
    description: Reject dates before min_date or after max_date (today UTC by default). This validates plausibility and does not claim historical data is fresh.
    arguments:
      - {name: model, type: Relation, description: Relation supplied by dbt.}
      - {name: column_name, type: string, description: Date or datetime column.}
      - {name: min_date, type: string, description: ISO lower bound YYYY-MM-DD.}
      - {name: max_date, type: string, description: Optional ISO upper bound; defaults to today UTC.}
      - {name: allow_null, type: boolean, description: Allow missing optional dates.}
  - name: test_date_not_before
    description: Reject an end date earlier than its reference/start date. A non-NULL end with NULL reference also fails.
    arguments:
      - {name: model, type: Relation, description: Relation supplied by dbt.}
      - {name: column_name, type: string, description: End date column.}
      - {name: reference_column, type: string, description: Start date column.}
      - {name: allow_null, type: boolean, description: Allow optional end dates to be NULL.}
  - name: test_not_blank
    description: Reject empty strings and strings containing only ordinary spaces after trim. NULL fails unless explicitly allowed. Tabs/newlines are outside this test's scope.
    arguments:
      - {name: model, type: Relation, description: Relation supplied by dbt.}
      - {name: column_name, type: string, description: Character column.}
      - {name: allow_null, type: boolean, description: Allow NULL strings.}
```

## Bonus · Advanced Testing

Từ thư mục gốc của repo, chạy `python scripts/ci/test_subtotal_mutations.py`.
Lệnh chỉ cần Python 3 và cũng chạy trong CI khi mở pull request.

Bộ test chạy truy vấn `dbt/tests/assert_order_subtotal_reconciles.sql` trên sáu đơn
hàng mẫu trong SQLite. Đơn có nhiều dòng cộng đúng và hai đơn lệch đúng một xu
phải được chấp nhận. Truy vấn phải trả về đúng mã của ba đơn vi phạm gồm đơn thiếu
chi tiết, đơn có subtotal cao hơn hai xu và đơn có subtotal thấp hơn hai xu.

Sau khi xác nhận truy vấn gốc trả về đúng kết quả, bộ test lần lượt tạo sáu biến
thể SQL trong bộ nhớ. Các biến thể thay đổi phép nối, điều kiện phát hiện thiếu
chi tiết, hàm tính tổng, cách xử lý dấu hoặc ngưỡng sai số. Mỗi biến thể phải chạy
được và cho kết quả khác kỳ vọng. Nếu một biến thể vẫn trả về đúng danh sách, test
báo `mutant survived`. Kiểm thử tích hợp dbt trên SQL Server chạy ở job riêng.
