# Part 1 — DBT Data Models: thực hành từng requirement

Tài liệu này ghi lại **đã sửa code ở đâu, sửa để làm gì và cách kiểm chứng trên hệ thống**.
Đọc phần khởi động một lần, sau đó thực hành từng mục **P1-B1 → P1-G4**.
Các tiêu đề in đậm giữ nguyên từng dòng Requirements của Part 1 trong đề.

**Phạm vi:** 7 bảng nguồn → 7 Bronze view → 3 Silver table → 3 Gold mart.
Source AdventureWorks2014 được giữ nguyên. Code mẫu trước đây có join ngay trong Bronze,
tính AOV theo dòng hàng và có nguy cơ đếm trùng đơn; triển khai Part 1 đã sửa những điểm này.
Commit hoàn thành Part 1 ban đầu: `47841ce`. Tài liệu đang mô tả **code hiện tại**,
bao gồm test được bổ sung ở Part 2; không nhầm số test lịch sử 43 với số test hiện tại 125.

## Mục lục theo từng dòng Requirements

- [P1-B1 — **Extract at least 3 source tables from AdventureWorks**](#req-p1-b1)
- [P1-B2 — **Implement basic data cleaning and standardization**](#req-p1-b2)
- [P1-B3 — **Add source freshness checks**](#req-p1-b3)
- [P1-B4 — **Document all columns**](#req-p1-b4)
- [P1-S1 — **Create at least 2 silver models**](#req-p1-s1)
- [P1-S2 — **Implement business logic transformations**](#req-p1-s2)
- [P1-S3 — **Join multiple bronze models**](#req-p1-s3)
- [P1-S4 — **Add appropriate tests**](#req-p1-s4)
- [P1-G1 — **Create at least 2 business-ready mart models**](#req-p1-g1)
- [P1-G2 — **Implement aggregations and metrics**](#req-p1-g2)
- [P1-G3 — **Optimize for query performance**](#req-p1-g3)
- [P1-G4 — **Ensure models are analysis-ready**](#req-p1-g4)

## Bắt đầu từ đâu? Đọc phần này trước khi chạy requirement

**Mục tiêu:** mở đúng terminal, bật hai service cần cho Part 1/2, kiểm tra kết nối,
rồi chạy lệnh của từng requirement bên dưới. Hai Part này chạy **SQL Server + dbt**;
Airflow và PostgreSQL thuộc phần điều phối sau. Chạy `docker compose up -d` không
chỉ định service sẽ bật cả Airflow, chưa cần cho các bài này.

1. Từ PowerShell/Windows Terminal, mở Ubuntu và **giữ terminal này mở**:

   ```powershell
   wsl -d Ubuntu
   ```

   Expected output: prompt Linux, ví dụ `quang172@...:~$`. Từ bước 2 trở đi,
   mọi command ghi `bash` đều chạy **trong Ubuntu**, không dán trực tiếp vào PowerShell.
   Docker Engine của máy này nằm trong WSL; đóng phiên hoặc tắt WSL có thể làm service dừng.

2. Vào thư mục chứa Compose, kiểm tra Docker:

   ```bash
   cd /mnt/d/DevOps/dbt_airflow_project_windows/dbt_airflow_project
   pwd
   docker version
   docker compose version
   ```

   Expected: `pwd` đúng đường dẫn trên; `docker version` có **Client và Server**;
   Compose in phiên bản. Nếu project được đặt ở chỗ khác, thay đường dẫn `cd`.
   Đây là Docker Engine trong WSL2, khác cấu hình Docker Desktop nêu trong đề;
   cần thống nhất với giảng viên về cấu hình máy thực hành.

3. Build image lần đầu hoặc sau khi đổi Dockerfile/requirements:

   ```bash
   docker compose build sqlserver dbt
   ```

   Expected: hai image `dbt_airflow_project-sqlserver` và `dbt_airflow_project-dbt`
   được build, exit code 0. Lần đầu cần Internet để lấy image, package và backup
   AdventureWorks2014 chính thức; lần sau Docker có thể dùng cache.
   Không cần `--no-cache` cho mỗi lần sửa SQL vì thư mục `dbt/` được bind mount.

4. Bật service và kiểm tra:

   ```bash
   docker compose up -d sqlserver dbt
   docker compose ps
   ```

   Expected: hai dòng `sqlserver` và `dbt` có trạng thái **Up**. SQL Server expose
   cổng 1433. Không có web UI của dbt ở bước này.

5. Chuẩn bị database và user dbt:

   ```bash
   docker compose exec -T sqlserver bash /tmp/restore_db.sh
   ```

   Expected: lần đầu có `RESTORE DATABASE successfully processed ...`.
   Nếu database/user đã tồn tại thì có thể **không in gì** và vẫn exit 0.
   Script chờ SQL Server sẵn sàng tối đa 120 giây, không ghi đè database có sẵn.

6. Cài package và kiểm tra kết nối:

   ```bash
   docker compose exec -T dbt dbt deps
   docker compose exec -T dbt dbt debug
   ```

   Expected: `dbt_utils` phiên bản 1.1.1 được cài; debug có
   `Connection test: [OK connection ok]` và `All checks passed!`.
   Thông báo có phiên bản dbt mới không phải lỗi; bài này dùng core/adapter 1.8.7.

7. Tạo dữ liệu và chạy mọi test đang bật:

   ```bash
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

   ```bash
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

Sau một command, xem exit code ngay trong Ubuntu bằng:

```bash
echo $?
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
- Trong Ubuntu, bật dbt Docs ở terminal thứ hai:

  ```bash
  cd /mnt/d/DevOps/dbt_airflow_project_windows/dbt_airflow_project
  docker compose exec -T dbt dbt docs generate
  docker compose run --rm --no-deps -p 8081:8081 dbt dbt docs serve --host 0.0.0.0 --port 8081
  ```

  Expected: trình duyệt Windows mở `http://localhost:8081`, thấy project và các
  nhóm source/model. Chọn model để xem Columns/Tests; mở graph để xem lineage.
  Giữ lệnh serve chạy; Ctrl+C chỉ dừng web Docs, không xóa database.

## Dừng hệ thống và xử lý lỗi

```bash
docker compose stop sqlserver dbt
```

Lần sau dùng `docker compose up -d sqlserver dbt`. Volume giữ database.
Không cần `docker compose down -v`: tùy chọn `-v` xóa volume/database của bài.

| Triệu chứng | Cách xử lý trên hệ thống |
|---|---|
| `service "dbt" is not running` | `docker compose up -d sqlserver dbt`, giữ terminal Ubuntu mở, chạy lại command. |
| `Cannot connect to the Docker daemon` | Kiểm tra `docker version`; nếu daemon chưa chạy: `sudo systemctl start docker`. |
| `Login failed` | Chạy `restore_db.sh`, rồi `dbt debug`; kiểm tra profile và biến môi trường trong container. |
| Không tìm thấy model/table | Chạy `dbt build` trước `dbt test`/SQL đọc bảng. |
| Cổng 1433 đã dùng | Xem `ss -ltnp 'sport = :1433'`; cần xử lý xung đột trước khi bật SQL Server. |
| Test FAIL | Mở log trong `dbt/artifacts/`, chạy SQL compiled hoặc failure query để tìm dòng lỗi. |
| Freshness STALE | Đọc chính sách snapshot lịch sử; không đổi ModifiedDate chỉ để PASS. |
| Không biết code test ở đâu | Xem file/line và toàn bộ source ở phụ lục của Part tương ứng. |

Các tài khoản/mật khẩu trên là giá trị mặc định của môi trường lab trong repo.
Ảnh chụp kết quả dbt Docs/VS Code có thể dùng bổ sung vào báo cáo; bằng chứng máy
đọc được đã nằm trong JSON, không cần tự suy đoán từ màu xanh/đỏ trên màn hình.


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

| File (bấm để đọc toàn bộ code) | Mục đích |
|---|---|
| [dbt/.dockerignore](#code-dbt-dockerignore) | Part 1 loại target/logs/packages/cache khỏi build context. |
| [dbt/Dockerfile](#code-dbt-dockerfile) | Part 1 dùng Python 3.11/Debian 12 và cài ODBC 18, dbt 1.8.7 để chạy được trong WSL. |
| [dbt/dbt_project.yml](#code-dbt-dbt-project-yml) | Cấu hình đường dẫn và materialization/schema; Part 2 chỉ dọn whitespace cuối dòng, không đổi logic. |
| [dbt/models/bronze/brnz_customers.sql](#code-dbt-models-bronze-brnz-customers-sql) | Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable. |
| [dbt/models/bronze/brnz_example.sql](#code-dbt-models-bronze-brnz-example-sql) | Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable. |
| [dbt/models/bronze/brnz_persons.sql](#code-dbt-models-bronze-brnz-persons-sql) | Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable. |
| [dbt/models/bronze/brnz_product_categories.sql](#code-dbt-models-bronze-brnz-product-categories-sql) | Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable. |
| [dbt/models/bronze/brnz_product_subcategories.sql](#code-dbt-models-bronze-brnz-product-subcategories-sql) | Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable. |
| [dbt/models/bronze/brnz_products.sql](#code-dbt-models-bronze-brnz-products-sql) | Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable. |
| [dbt/models/bronze/brnz_sales_order_details.sql](#code-dbt-models-bronze-brnz-sales-order-details-sql) | Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable. |
| [dbt/models/bronze/brnz_sales_orders.sql](#code-dbt-models-bronze-brnz-sales-orders-sql) | Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable. |
| [dbt/models/bronze/schema.yml](#code-dbt-models-bronze-schema-yml) | Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation. |
| [dbt/models/bronze/src_adventureworks.yml](#code-dbt-models-bronze-src-adventureworks-yml) | 7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot. |
| [dbt/models/gold/gld_customer_metrics.sql](#code-dbt-models-gold-gld-customer-metrics-sql) | Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook. |
| [dbt/models/gold/gld_product_performance.sql](#code-dbt-models-gold-gld-product-performance-sql) | Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook. |
| [dbt/models/gold/gld_sales_summary.sql](#code-dbt-models-gold-gld-sales-summary-sql) | Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook. |
| [dbt/models/gold/schema.yml](#code-dbt-models-gold-schema-yml) | Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation. |
| [dbt/models/qa/qa_part2_invalid_rows.sql](#code-dbt-models-qa-qa-part2-invalid-rows-sql) | Part 2 thêm 12 case QA và 9 test cố ý FAIL; disabled trong pipeline mặc định. |
| [dbt/models/qa/schema.yml](#code-dbt-models-qa-schema-yml) | Part 2 thêm 12 case QA và 9 test cố ý FAIL; disabled trong pipeline mặc định. |
| [dbt/models/silver/schema.yml](#code-dbt-models-silver-schema-yml) | Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation. |
| [dbt/models/silver/slvr_customers.sql](#code-dbt-models-silver-slvr-customers-sql) | Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả. |
| [dbt/models/silver/slvr_products.sql](#code-dbt-models-silver-slvr-products-sql) | Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả. |
| [dbt/models/silver/slvr_sales_orders.sql](#code-dbt-models-silver-slvr-sales-orders-sql) | Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả. |
| [dbt/models/sources.yml](#code-dbt-models-sources-yml) | Part 1 bỏ nguồn raw.dbo không đúng schema; nguồn thật chỉ khai báo một chỗ. |
| [dbt/package-lock.yml](#code-dbt-package-lock-yml) | Khóa phiên bản package dbt đã resolve. |
| [dbt/packages.yml](#code-dbt-packages-yml) | Khai báo dbt_utils của code nền; dbt deps cài package này. |
| [dbt/profiles.yml](#code-dbt-profiles-yml) | Part 1 sửa hostname sqlserver và ODBC 18; thông tin kết nối có thể override bằng environment. |
| [dbt/requirements.txt](#code-dbt-requirements-txt) | Part 1 đồng bộ core/adapter 1.8.7, pyodbc 5.1.0 và dotenv. |
| [dbt/scripts/build_practice_guides.py](#code-dbt-scripts-build-practice-guides-py) | Part 2 sinh hai guide, file/line/hash inventory và chép toàn bộ code thật vào phụ lục. |
| [dbt/scripts/configure_part2_tests.py](#code-dbt-scripts-configure-part2-tests-py) | Part 2 thêm khai báo YAML/SLA có thể chạy lại, giữ description và không tạo duplicate test. |
| [dbt/scripts/inspect_requirement.py](#code-dbt-scripts-inspect-requirement-py) | Part 2 thêm command đọc SQL/artifact theo ID requirement cho người mới thực hành. |
| [dbt/scripts/verify_part1.py](#code-dbt-scripts-verify-part1-py) | Part 1 đối chiếu catalog/cột, số dòng, Gold metrics với source và index thật. |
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
| [docker-compose.yml](#code-docker-compose-yml) | Cấu hình nền được cung cấp; dùng hai service sqlserver/dbt, không sửa file này trong Part 1/2. |
| [sqlserver/Dockerfile](#code-sqlserver-dockerfile) | Part 1 chuẩn bị backup AdventureWorks trong image SQL Server 2019. |
| [sqlserver/download_backup.py](#code-sqlserver-download-backup-py) | Part 1 tải backup chính thức theo range nhỏ, có retry/timeout/kiểm tra độ dài. |
| [sqlserver/restore_db.sh](#code-sqlserver-restore-db-sh) | Part 1 chờ readiness, restore nếu chưa có và tạo user lab; giữ database có sẵn. |

Template tài liệu: `docs/practice/system_start.md`, `part1_walkthrough.md`,
`part2_walkthrough.md`. Kết quả/command: `dbt/artifacts/part2_validation.json`.
Inventory file/dòng/hash: `docs/evidence/code_inventory.json`.
Diff code Part 2 so với commit Part 1 `47841ce`: `docs/evidence/part2-code.patch`.

Mỗi requirement dưới đây trỏ đến các khối **toàn bộ file, không dùng dấu `...` rút gọn**
ở phụ lục cuối tài liệu. Phụ lục ghi đường dẫn, số dòng và SHA256 của bản code đã đọc.
Code tham số test tùy chỉnh được giải thích sâu hơn trong [Part 2](PART2_AUTOMATED_TESTING.md).

<a id="req-p1-b1"></a>

## P1-B1 — **Extract at least 3 source tables from AdventureWorks**

**Hiểu yêu cầu:** phải đọc tối thiểu 3 bảng thật của AdventureWorks; không phải tạo
3 bản sao từ cùng một bảng. Mỗi model Bronze ở đây giữ đúng grain của một bảng nguồn.

**Đã thực hiện:** khai báo source đúng schema Sales/Person/Production, dùng `source()`
trong 7 file Bronze và SELECT rõ các cột cần dùng. Nguồn `raw.dbo` sai trong mẫu đã
được bỏ khỏi danh sách hoạt động; `brnz_example` được disable để không đếm ví dụ thừa.

**File/code làm bằng chứng:**

- [dbt/models/bronze/src_adventureworks.yml — L1–L191](#code-dbt-models-bronze-src-adventureworks-yml): 7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot.
- [dbt/models/bronze/brnz_customers.sql — L1–L8](#code-dbt-models-bronze-brnz-customers-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_example.sql — L1–L3](#code-dbt-models-bronze-brnz-example-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_persons.sql — L1–L7](#code-dbt-models-bronze-brnz-persons-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_product_categories.sql — L1–L5](#code-dbt-models-bronze-brnz-product-categories-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_product_subcategories.sql — L1–L6](#code-dbt-models-bronze-brnz-product-subcategories-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_products.sql — L1–L13](#code-dbt-models-bronze-brnz-products-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_sales_order_details.sql — L1–L10](#code-dbt-models-bronze-brnz-sales-order-details-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_sales_orders.sql — L1–L12](#code-dbt-models-bronze-brnz-sales-orders-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/sources.yml — L1–L3](#code-dbt-models-sources-yml): Part 1 bỏ nguồn raw.dbo không đúng schema; nguồn thật chỉ khai báo một chỗ.

**Chạy và kiểm chứng** (sau phần khởi động):

```bash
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

<a id="req-p1-b2"></a>

## P1-B2 — **Implement basic data cleaning and standardization**

**Hiểu yêu cầu:** cùng một ý nghĩa dữ liệu cần tên/kiểu thống nhất, chuỗi không có
khoảng trắng thừa. NULL vẫn biểu diễn thiếu dữ liệu, không tự biến mọi NULL thành 0.

**Đã thực hiện:** tên cột snake_case; `nullif(ltrim(rtrim(...)), '')` cho chuỗi;
`cast(... as date/datetime2/decimal/int)` cho ngày/số. Ví dụ Product.Name thành
`product_name`; UnitPriceDiscount giữ nghĩa **tỷ lệ**, không đổi thành số tiền.

**File/code làm bằng chứng:**

- [dbt/models/bronze/brnz_customers.sql — L1–L8](#code-dbt-models-bronze-brnz-customers-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_example.sql — L1–L3](#code-dbt-models-bronze-brnz-example-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_persons.sql — L1–L7](#code-dbt-models-bronze-brnz-persons-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_product_categories.sql — L1–L5](#code-dbt-models-bronze-brnz-product-categories-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_product_subcategories.sql — L1–L6](#code-dbt-models-bronze-brnz-product-subcategories-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_products.sql — L1–L13](#code-dbt-models-bronze-brnz-products-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_sales_order_details.sql — L1–L10](#code-dbt-models-bronze-brnz-sales-order-details-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.
- [dbt/models/bronze/brnz_sales_orders.sql — L1–L12](#code-dbt-models-bronze-brnz-sales-orders-sql): Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.

```bash
docker compose exec -T dbt dbt run --select path:models/bronze
docker compose exec -T dbt python scripts/inspect_requirement.py P1-B2
docker compose exec -T dbt dbt test --select test_name:not_blank
```

**Expected output:** `dirty_nonnull_product_names = 0`; nhóm not_blank có
`PASS=9 WARN=0 ERROR=0 SKIP=0 TOTAL=9`. Mở `bronze.brnz_products` trong VS Code: thấy `product_id`,
`product_name`, `standard_cost` thay vì tên cột nguồn không chuẩn hóa.
Test not_blank được Part 2 bổ sung để việc làm sạch tiếp tục được kiểm tra tự động.

<a id="req-p1-b3"></a>

## P1-B3 — **Add source freshness checks**

**Hiểu yêu cầu:** hỏi "dữ liệu nguồn đã được cập nhật gần đây chưa?", không hỏi
"model vừa chạy xong chưa?". Restore database hôm nay không làm ModifiedDate thành hôm nay.

**Đã thực hiện:** 7 source table kế thừa `loaded_at_field: ModifiedDate`, warn 24 giờ,
error 48 giờ. Part 2 bổ sung metadata giải thích SLA và snapshot lịch sử.

**File/code làm bằng chứng:**

- [dbt/models/bronze/src_adventureworks.yml — L1–L191](#code-dbt-models-bronze-src-adventureworks-yml): 7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot.
- [dbt/scripts/verify_part2.py — L1–L144](#code-dbt-scripts-verify-part2-py): Part 2 chạy build, từng nhóm test, freshness, QA lỗi mẫu và kiểm chứng lại Part 1; lưu evidence.

```bash
docker compose exec -T dbt dbt source freshness
echo $?
docker compose exec -T dbt python scripts/inspect_requirement.py P1-B3
```

**Expected output:** 7 dòng `ERROR STALE`, exit code **1**, JSON có `source_count: 7`
và `stale_count: 7`. Đây là bằng chứng check đã chạy và phát hiện nguồn cũ; **không phải
7 freshness PASS**. Xem chính sách chi tiết ở P2-F1/F2/F3. Nếu gặp `runtime error`
hoặc lỗi login, đó là vấn đề khác cần sửa, không được coi là stale đúng dự kiến.

<a id="req-p1-b4"></a>

## P1-B4 — **Document all columns**

**Hiểu yêu cầu:** người mới phải biết mỗi cột có nghĩa gì, đơn vị gì và NULL có hợp lệ
hay không; chỉ ghi tên model chưa đủ.

**Đã thực hiện:** mô tả đủ 125 cột đầu ra của 13 model trong 3 `schema.yml`;
mô tả các cột nguồn được sử dụng trong `src_adventureworks.yml`. Script đối chiếu
tên cột **thật trong catalog SQL Server** với khai báo có description, không chỉ đếm YAML.

**File/code làm bằng chứng:**

- [dbt/models/bronze/schema.yml — L1–L253](#code-dbt-models-bronze-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/silver/schema.yml — L1–L246](#code-dbt-models-silver-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/gold/schema.yml — L1–L216](#code-dbt-models-gold-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/models/bronze/src_adventureworks.yml — L1–L191](#code-dbt-models-bronze-src-adventureworks-yml): 7 bảng nguồn đúng schema; ModifiedDate, ngưỡng 24/48 giờ và metadata SLA/snapshot.
- [dbt/scripts/verify_part1.py — L1–L103](#code-dbt-scripts-verify-part1-py): Part 1 đối chiếu catalog/cột, số dòng, Gold metrics với source và index thật.

```bash
docker compose exec -T dbt dbt docs generate
docker compose exec -T dbt python scripts/verify_part1.py
docker compose exec -T dbt python scripts/inspect_requirement.py P1-B4
```

**Expected output:** `Catalog written to .../target/catalog.json`; verification
`status: pass`; inspector `model_count: 13`, `documented_columns: 125`.
Mở dbt Docs theo hướng dẫn chung → chọn `slvr_sales_orders` → Columns, đọc
`unit_price_discount`, `line_total`, `effective_unit_price`; mở graph để thấy parent Bronze.
Danh sách grain và ý nghĩa cột cũng nằm nguyên trong source YAML ở phụ lục.

<a id="req-p1-s1"></a>

## P1-S1 — **Create at least 2 silver models**

**Hiểu yêu cầu:** Silver là dữ liệu đã ghép và có ý nghĩa nghiệp vụ, không chỉ đổi tên Bronze.

**Đã thực hiện:** `slvr_customers` một dòng/khách; `slvr_products` một dòng/sản phẩm;
`slvr_sales_orders` một dòng hàng (`order_detail_id`). Silver materialize thành table.

**File/code làm bằng chứng:**

- [dbt/models/silver/slvr_customers.sql — L1–L15](#code-dbt-models-silver-slvr-customers-sql): Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.
- [dbt/models/silver/slvr_products.sql — L1–L20](#code-dbt-models-silver-slvr-products-sql): Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.
- [dbt/models/silver/slvr_sales_orders.sql — L1–L24](#code-dbt-models-silver-slvr-sales-orders-sql): Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.
- [dbt/dbt_project.yml — L1–L29](#code-dbt-dbt-project-yml): Cấu hình đường dẫn và materialization/schema; Part 2 chỉ dọn whitespace cuối dòng, không đổi logic.

```bash
docker compose exec -T dbt dbt run --select path:models/silver
docker compose exec -T dbt python scripts/inspect_requirement.py P1-S1
```

**Expected output:** `PASS=3 ERROR=0`; SQL trả 3 tên model trên. Cần chạy Bronze trước
(phần khởi động đã `dbt build`). Nếu bắt đầu từ database chưa có Bronze, dùng
`dbt run --select +slvr_customers +slvr_products +slvr_sales_orders` để lấy cả parent.

<a id="req-p1-s2"></a>

## P1-S2 — **Implement business logic transformations**

**Đã thực hiện và lý do:**

- Khách có StoreID dùng nhãn `Store <id>`, không gán tên người giả cho cửa hàng.
- Product thiếu phân loại dùng `Uncategorized`, màu thiếu dùng `N/A` để dashboard có nhãn rõ.
- Dòng hàng có `order_channel`, `gross_amount`, `discount_amount`,
  `effective_unit_price`, `has_discount`. Ví dụ giá 100, số lượng 2, discount 0.10:
  gross=200, net=180, discount_amount=20, effective_unit_price=90.
- Giữ mọi status ở Silver. Dòng sai không bị WHERE âm thầm loại đi; test phải phát hiện.

**File/code làm bằng chứng:**

- [dbt/models/silver/slvr_customers.sql — L1–L15](#code-dbt-models-silver-slvr-customers-sql): Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.
- [dbt/models/silver/slvr_products.sql — L1–L20](#code-dbt-models-silver-slvr-products-sql): Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.
- [dbt/models/silver/slvr_sales_orders.sql — L1–L24](#code-dbt-models-silver-slvr-sales-orders-sql): Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.

```bash
docker compose exec -T dbt dbt run --select path:models/silver
docker compose exec -T dbt python scripts/inspect_requirement.py P1-S2
docker compose exec -T dbt dbt test --select assert_sales_line_business_rules
```

**Expected output:** SQL in 5 dòng có `has_discount = 1`; `gross_amount - line_total`
khớp `discount_amount`; `effective_unit_price * order_qty` xấp xỉ line_total theo
độ chính xác decimal. Test `PASS=1 ERROR=0`. Có thể dùng máy tính kiểm tra một dòng
SQL in ra, không cần tự tin rằng công thức đúng chỉ vì tên cột trông hợp lý.

<a id="req-p1-s3"></a>

## P1-S3 — **Join multiple bronze models**

**Đã thực hiện:** Customer LEFT JOIN Person; Product LEFT JOIN Subcategory LEFT JOIN
Category; Header INNER JOIN Detail. LEFT JOIN giữ khách/sản phẩm thiếu thông tin tùy chọn.
Header và detail ghép theo `sales_order_id`, nhưng grain đầu ra là **dòng hàng**.

**File/code làm bằng chứng:**

- [dbt/models/silver/slvr_customers.sql — L1–L15](#code-dbt-models-silver-slvr-customers-sql): Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.
- [dbt/models/silver/slvr_products.sql — L1–L20](#code-dbt-models-silver-slvr-products-sql): Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.
- [dbt/models/silver/slvr_sales_orders.sql — L1–L24](#code-dbt-models-silver-slvr-sales-orders-sql): Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.

```bash
docker compose exec -T dbt dbt compile --select path:models/silver
docker compose exec -T dbt python scripts/inspect_requirement.py P1-S3
```

**Expected output:** compile exit 0; `source_lines = bronze_join_lines = silver_lines = 121317`.
Mở `dbt/target/compiled/dbt_sqlserver_project/models/silver/slvr_sales_orders.sql`:
`ref()` đã thành quan hệ SQL Server thật. Trong graph dbt Docs, Silver sales có hai
parent Bronze, customer có hai parent, product có ba parent.

<a id="req-p1-s4"></a>

## P1-S4 — **Add appropriate tests**

**Đã thực hiện:** test PK theo đúng grain; FK tới parent có trong pipeline;
accepted_values cho kênh/status; kiểm tra quantity, giá, discount, ngày và subtotal.
Không đặt unique cho `slvr_sales_orders.sales_order_id` vì một đơn có nhiều dòng.
Part 2 bổ sung generic tests; các declaration hiện tại và code test đều có ở phụ lục.

**File/code làm bằng chứng:**

- [dbt/models/silver/schema.yml — L1–L246](#code-dbt-models-silver-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/tests/generic/date_not_before.sql — L1–L11](#code-dbt-tests-generic-date-not-before-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/date_range.sql — L1–L15](#code-dbt-tests-generic-date-range-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/not_blank.sql — L1–L7](#code-dbt-tests-generic-not-blank-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/numeric_range.sql — L1–L21](#code-dbt-tests-generic-numeric-range-sql): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/generic/schema.yml — L1–L33](#code-dbt-tests-generic-schema-yml): Part 2 thêm khuôn generic test tái sử dụng hoặc tài liệu macro/arguments.
- [dbt/tests/assert_gold_customer_activity.sql — L1–L7](#code-dbt-tests-assert-gold-customer-activity-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_order_metrics.sql — L1–L9](#code-dbt-tests-assert-gold-order-metrics-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_product_metrics.sql — L1–L9](#code-dbt-tests-assert-gold-product-metrics-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_revenue_reconciles.sql — L1–L11](#code-dbt-tests-assert-gold-revenue-reconciles-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_order_subtotal_reconciles.sql — L1–L8](#code-dbt-tests-assert-order-subtotal-reconciles-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_sales_line_business_rules.sql — L1–L7](#code-dbt-tests-assert-sales-line-business-rules-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.

```bash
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

<a id="req-p1-g1"></a>

## P1-G1 — **Create at least 2 business-ready mart models**

**Đã thực hiện:** 3 mart có grain rõ ràng: `gld_sales_summary` theo ngày đặt hàng,
`gld_customer_metrics` theo khách, `gld_product_performance` theo sản phẩm.
Chỉ lấy đơn **status=5 (Shipped)** trong các tổng hợp bán hàng.

**File/code làm bằng chứng:**

- [dbt/models/gold/gld_customer_metrics.sql — L1–L28](#code-dbt-models-gold-gld-customer-metrics-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/gld_product_performance.sql — L1–L30](#code-dbt-models-gold-gld-product-performance-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/gld_sales_summary.sql — L1–L16](#code-dbt-models-gold-gld-sales-summary-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/schema.yml — L1–L216](#code-dbt-models-gold-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.

```bash
docker compose exec -T dbt dbt run --select path:models/gold
docker compose exec -T dbt python scripts/inspect_requirement.py P1-G1
```

**Expected output:** `PASS=3 ERROR=0`; SQL trả đúng 3 mart. `part1_validation.json`
có 1.124 dòng daily, 19.820 dòng customer, 504 dòng product.

<a id="req-p1-g2"></a>

## P1-G2 — **Implement aggregations and metrics**

**Đã thực hiện:** doanh thu thuần tổng từ `LineTotal`, chưa tax/freight; đếm đơn
`count(distinct sales_order_id)`; AOV=net revenue/số đơn; online/offline và đơn giảm
giá đếm distinct. Giá bán sản phẩm bình quân theo số lượng, không AVG giá từng dòng.
Lợi nhuận được đặt tên **estimated_profit**, vì chỉ có StandardCost hiện tại.

**File/code làm bằng chứng:**

- [dbt/models/gold/gld_customer_metrics.sql — L1–L28](#code-dbt-models-gold-gld-customer-metrics-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/gld_product_performance.sql — L1–L30](#code-dbt-models-gold-gld-product-performance-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/gld_sales_summary.sql — L1–L16](#code-dbt-models-gold-gld-sales-summary-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/tests/assert_gold_customer_activity.sql — L1–L7](#code-dbt-tests-assert-gold-customer-activity-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_order_metrics.sql — L1–L9](#code-dbt-tests-assert-gold-order-metrics-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_product_metrics.sql — L1–L9](#code-dbt-tests-assert-gold-product-metrics-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_revenue_reconciles.sql — L1–L11](#code-dbt-tests-assert-gold-revenue-reconciles-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_order_subtotal_reconciles.sql — L1–L8](#code-dbt-tests-assert-order-subtotal-reconciles-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_sales_line_business_rules.sql — L1–L7](#code-dbt-tests-assert-sales-line-business-rules-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/scripts/verify_part1.py — L1–L103](#code-dbt-scripts-verify-part1-py): Part 1 đối chiếu catalog/cột, số dòng, Gold metrics với source và index thật.

```bash
docker compose exec -T dbt python scripts/inspect_requirement.py P1-G2
docker compose exec -T dbt dbt test --select assert_gold_revenue_reconciles assert_gold_order_metrics assert_gold_product_metrics
```

**Expected output:** `total_orders: 31465`, `units: 274914`,
`revenue: "109846381.399888"`, `online_orders: 27659`, `offline_orders: 3806`;
3 test `PASS=3 ERROR=0`. Script `verify_part1.py` còn tính lại cùng chỉ số từ bảng
**nguồn** Header JOIN Detail để tránh hai mart cùng sai mà vẫn khớp nhau.

<a id="req-p1-g3"></a>

## P1-G3 — **Optimize for query performance**

**Hiểu yêu cầu:** dashboard không nên mỗi lần chạy lại toàn bộ join nguồn và aggregation.

**Đã thực hiện:** Bronze view; Silver và Gold table; tổng hợp sớm ở đúng grain;
3 post-hook tạo unique nonclustered index trên khóa tra cứu của từng mart.
Index được tạo lại sau mỗi lần dbt thay bảng; không tạo index hay sửa source.

**File/code làm bằng chứng:**

- [dbt/dbt_project.yml — L1–L29](#code-dbt-dbt-project-yml): Cấu hình đường dẫn và materialization/schema; Part 2 chỉ dọn whitespace cuối dòng, không đổi logic.
- [dbt/models/gold/gld_customer_metrics.sql — L1–L28](#code-dbt-models-gold-gld-customer-metrics-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/gld_product_performance.sql — L1–L30](#code-dbt-models-gold-gld-product-performance-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/gld_sales_summary.sql — L1–L16](#code-dbt-models-gold-gld-sales-summary-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.

```bash
docker compose exec -T dbt dbt run --select path:models/gold
docker compose exec -T dbt python scripts/inspect_requirement.py P1-G3
```

**Expected output:** 3 dòng index `ix_gld_sales_summary_date`, `ix_gld_customer_metrics_id`,
`ix_gld_product_performance_id`; `is_unique: true` ở mỗi dòng. Chạy lại hai command
lần nữa vẫn `PASS=3`, không lỗi "index already exists". Đây là bằng chứng cấu hình
tối ưu và khả năng chạy lại; **chưa tuyên bố nhanh hơn X%** khi chưa benchmark workload.

<a id="req-p1-g4"></a>

## P1-G4 — **Ensure models are analysis-ready**

**Đã thực hiện:** cột có tên/đơn vị rõ; khách chưa mua và sản phẩm chưa bán được giữ
nhờ LEFT JOIN; tổng cộng dồn của nhóm chưa bán là 0; ngày hoặc tỷ lệ không xác định
là NULL. `nullif` ngăn chia 0. Không ép estimated_profit âm thành 0 vì đó là thông tin.
Không cộng `total_orders` theo sản phẩm để suy ra tổng đơn toàn công ty: cùng đơn có thể có nhiều sản phẩm.

**File/code làm bằng chứng:**

- [dbt/models/gold/gld_customer_metrics.sql — L1–L28](#code-dbt-models-gold-gld-customer-metrics-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/gld_product_performance.sql — L1–L30](#code-dbt-models-gold-gld-product-performance-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/gld_sales_summary.sql — L1–L16](#code-dbt-models-gold-gld-sales-summary-sql): Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.
- [dbt/models/gold/schema.yml — L1–L216](#code-dbt-models-gold-schema-yml): Description đầy đủ từng cột; Part 2 bổ sung PK/FK/domain và custom test invocation.
- [dbt/tests/assert_gold_customer_activity.sql — L1–L7](#code-dbt-tests-assert-gold-customer-activity-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_order_metrics.sql — L1–L9](#code-dbt-tests-assert-gold-order-metrics-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_product_metrics.sql — L1–L9](#code-dbt-tests-assert-gold-product-metrics-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_gold_revenue_reconciles.sql — L1–L11](#code-dbt-tests-assert-gold-revenue-reconciles-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_order_subtotal_reconciles.sql — L1–L8](#code-dbt-tests-assert-order-subtotal-reconciles-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/tests/assert_sales_line_business_rules.sql — L1–L7](#code-dbt-tests-assert-sales-line-business-rules-sql): SELECT trả dòng vi phạm quy tắc nghiệp vụ; 4 test cũ tái dùng, 2 test customer/product mới ở Part 2.
- [dbt/scripts/verify_part1.py — L1–L103](#code-dbt-scripts-verify-part1-py): Part 1 đối chiếu catalog/cột, số dòng, Gold metrics với source và index thật.

```bash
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

## Phụ lục — toàn bộ code và bằng chứng file/dòng

Các khối dưới được chép nguyên từ working tree đã kiểm chứng (chuẩn hóa LF ở cuối file).

L1 là dòng đầu trong mỗi khối; so SHA256 với inventory nếu muốn kiểm tra file có đổi sau khi sinh guide.

Code YAML gọi generic test và file SQL định nghĩa test đều được đưa đầy đủ, không chỉ trích một ví dụ.

<a id="code-dbt-dockerignore"></a>

### `dbt/.dockerignore`

L1–L4; SHA256 (LF): `ccff88db6a175070a2c3efc1f75fd82ca0937adfdfda93b4f1380211f1a770aa`.

Part 1 loại target/logs/packages/cache khỏi build context.

```text
target/
logs/
dbt_packages/
__pycache__/
```

<a id="code-dbt-dockerfile"></a>

### `dbt/Dockerfile`

L1–L15; SHA256 (LF): `3eac65296565b3838a5fd9f60d9e54794362d8bc4784d59bf2a968303621e7ed`.

Part 1 dùng Python 3.11/Debian 12 và cài ODBC 18, dbt 1.8.7 để chạy được trong WSL.

```dockerfile
FROM python:3.11-slim-bookworm
WORKDIR /usr/app/dbt
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates gnupg git unixodbc \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /etc/apt/keyrings/microsoft.gpg \
    && echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/microsoft.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ENV DBT_PROFILES_DIR=/usr/app/dbt
COPY . .
# Install dbt packages at runtime; Compose bind-mounts the project directory.
```

<a id="code-dbt-dbt-project-yml"></a>

### `dbt/dbt_project.yml`

L1–L29; SHA256 (LF): `50d9d727d0727735481b78b369c6db89cc1a3e40129e9c34a80c66358b8a9deb`.

Cấu hình đường dẫn và materialization/schema; Part 2 chỉ dọn whitespace cuối dòng, không đổi logic.

```yaml
name: 'dbt_sqlserver_project'
version: '1.0.0'
config-version: 2

profile: 'dbt_airflow_project'

model-paths: ["models"]
analysis-paths: ["analyses"]
test-paths: ["tests"]
seed-paths: ["seeds"]
macro-paths: ["macros"]
snapshot-paths: ["snapshots"]

target-path: "target"
clean-targets:
  - "target"
  - "dbt_packages"

models:
  dbt_sqlserver_project:
    bronze:
      +materialized: view
      +schema: bronze
    silver:
      +materialized: table
      +schema: silver
    gold:
      +materialized: table
      +schema: gold
```

<a id="code-dbt-models-bronze-brnz-customers-sql"></a>

### `dbt/models/bronze/brnz_customers.sql`

L1–L8; SHA256 (LF): `0f49b9295c07f8ddf93f8b3764228e3a0d045d9305b69c1fd77d20c80457ff68`.

Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.

```sql
select
    CustomerID as customer_id,
    PersonID as person_id,
    StoreID as store_id,
    TerritoryID as territory_id,
    nullif(ltrim(rtrim(AccountNumber)), '') as account_number,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks', 'Customer') }}
```

<a id="code-dbt-models-bronze-brnz-example-sql"></a>

### `dbt/models/bronze/brnz_example.sql`

L1–L3; SHA256 (LF): `bda6a6c247d460b93fbdcbe392140fdd2f7122dfd36ad0a5cf2faed83d0ace92`.

Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.

```sql
{{ config(enabled=false) }}
-- Retired tutorial example; Part 1 uses the documented Bronze models.
select 1 as id
```

<a id="code-dbt-models-bronze-brnz-persons-sql"></a>

### `dbt/models/bronze/brnz_persons.sql`

L1–L7; SHA256 (LF): `f93529e6128ecaf6e43aee9dce9ee1a575d48da1e3cb3934fe29c1ee1670bed2`.

Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.

```sql
select
    BusinessEntityID as person_id,
    nullif(ltrim(rtrim(FirstName)), '') as first_name,
    nullif(ltrim(rtrim(LastName)), '') as last_name,
    EmailPromotion as email_promotion,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks_person', 'Person') }}
```

<a id="code-dbt-models-bronze-brnz-product-categories-sql"></a>

### `dbt/models/bronze/brnz_product_categories.sql`

L1–L5; SHA256 (LF): `931cf8574bf9c3373ebe9bcea33be3f33daa7fab7fc8927088f748bf10edc3c9`.

Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.

```sql
select
    ProductCategoryID as category_id,
    nullif(ltrim(rtrim(Name)), '') as category_name,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks_production', 'ProductCategory') }}
```

<a id="code-dbt-models-bronze-brnz-product-subcategories-sql"></a>

### `dbt/models/bronze/brnz_product_subcategories.sql`

L1–L6; SHA256 (LF): `75e46765f81057368f2843ab2e8c961e52c14e3585b7bcf0aa4c9bd130a42bf4`.

Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.

```sql
select
    ProductSubcategoryID as subcategory_id,
    ProductCategoryID as category_id,
    nullif(ltrim(rtrim(Name)), '') as subcategory_name,
    cast(ModifiedDate as datetime2) as last_modified_date
from {{ source('adventureworks_production', 'ProductSubcategory') }}
```

<a id="code-dbt-models-bronze-brnz-products-sql"></a>

### `dbt/models/bronze/brnz_products.sql`

L1–L13; SHA256 (LF): `0d8edd48923f4965905ed6692b38363ccaeb3dfe932aac0c6b88ce9636107edc`.

Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.

```sql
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
```

<a id="code-dbt-models-bronze-brnz-sales-order-details-sql"></a>

### `dbt/models/bronze/brnz_sales_order_details.sql`

L1–L10; SHA256 (LF): `2d1837dd74ddce3ee2074250e94dc62cd1560494c1cb07f5e4a125f0aa498b4b`.

Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.

```sql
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
```

<a id="code-dbt-models-bronze-brnz-sales-orders-sql"></a>

### `dbt/models/bronze/brnz_sales_orders.sql`

L1–L12; SHA256 (LF): `052d5f82d78d384f01e70f326b930e576f0b28ce6e56ce9f1261879447dc0017`.

Bronze: đọc một source, đặt tên/kiểu cột và làm sạch chuỗi; example được disable.

```sql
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
```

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

<a id="code-dbt-models-gold-gld-customer-metrics-sql"></a>

### `dbt/models/gold/gld_customer_metrics.sql`

L1–L28; SHA256 (LF): `a606631970f952b204821e79227127d619d0f73ef07fdc204759e08601057158`.

Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.

```sql
{{ config(post_hook="create unique nonclustered index ix_gld_customer_metrics_id on {{ this }} (customer_id)") }}
with customer_sales as (
    select
        customer_id,
        count(distinct sales_order_id) as total_orders,
        sum(line_total) as total_revenue,
        sum(cast(order_qty as bigint)) as total_items_purchased,
        min(order_date) as first_order_date,
        max(order_date) as last_order_date,
        count(distinct case when has_discount = 1 then sales_order_id end) as orders_with_discount
    from {{ ref('slvr_sales_orders') }}
    where status = 5
    group by customer_id
)
select
    c.customer_id,
    c.full_name,
    c.customer_type,
    c.territory_id,
    coalesce(s.total_orders, 0) as total_orders,
    coalesce(s.total_revenue, 0) as total_revenue,
    cast(coalesce(s.total_revenue / nullif(s.total_orders, 0), 0) as decimal(19,6)) as avg_order_value,
    coalesce(s.total_items_purchased, 0) as total_items_purchased,
    s.first_order_date,
    s.last_order_date,
    coalesce(s.orders_with_discount, 0) as orders_with_discount
from {{ ref('slvr_customers') }} c
left join customer_sales s on c.customer_id = s.customer_id
```

<a id="code-dbt-models-gold-gld-product-performance-sql"></a>

### `dbt/models/gold/gld_product_performance.sql`

L1–L30; SHA256 (LF): `2651ee647b5eaa8437c9351353957e0923862c47d9e13f1b8fdebefcb889295c`.

Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.

```sql
{{ config(post_hook="create unique nonclustered index ix_gld_product_performance_id on {{ this }} (product_id)") }}
with product_sales as (
    select
        product_id,
        count(distinct sales_order_id) as total_orders,
        sum(cast(order_qty as bigint)) as total_quantity_sold,
        sum(line_total) as total_revenue
    from {{ ref('slvr_sales_orders') }}
    where status = 5
    group by product_id
), metrics as (
    select
        p.product_id,
        p.product_name,
        p.category_name,
        p.subcategory_name,
        p.color,
        p.list_price,
        p.standard_cost,
        coalesce(s.total_orders, 0) as total_orders,
        coalesce(s.total_quantity_sold, 0) as total_quantity_sold,
        coalesce(s.total_revenue, 0) as total_revenue,
        cast(s.total_revenue / nullif(s.total_quantity_sold, 0) as decimal(19,6)) as avg_selling_price,
        coalesce(s.total_revenue, 0) - coalesce(s.total_quantity_sold, 0) * p.standard_cost as estimated_profit
    from {{ ref('slvr_products') }} p
    left join product_sales s on p.product_id = s.product_id
)
select *,
    cast(estimated_profit / nullif(total_revenue, 0) * 100 as decimal(19,4)) as estimated_profit_margin_pct
from metrics
```

<a id="code-dbt-models-gold-gld-sales-summary-sql"></a>

### `dbt/models/gold/gld_sales_summary.sql`

L1–L16; SHA256 (LF): `7fa3c923cc419a5a2c01beecbdb20c20e070b9db62aa737cf23d66db64d04ac9`.

Gold: tổng hợp shipped sales, xử lý NULL/mẫu số 0 và tạo index qua post-hook.

```sql
{{ config(post_hook="create unique nonclustered index ix_gld_sales_summary_date on {{ this }} (order_date)") }}
select
    order_date,
    count(distinct sales_order_id) as total_orders,
    count(distinct customer_id) as unique_customers,
    sum(cast(order_qty as bigint)) as total_items_sold,
    sum(line_total) as total_revenue,
    cast(sum(line_total) / nullif(count(distinct sales_order_id), 0) as decimal(19,6)) as avg_order_value,
    avg(line_total) as avg_order_line_value,
    count(distinct case when order_channel = 'Online' then sales_order_id end) as online_orders,
    count(distinct case when order_channel = 'Offline' then sales_order_id end) as offline_orders,
    sum(case when has_discount = 1 then line_total else 0 end) as discounted_revenue,
    sum(discount_amount) as total_discount_amount
from {{ ref('slvr_sales_orders') }}
where status = 5
group by order_date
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

<a id="code-dbt-models-silver-slvr-customers-sql"></a>

### `dbt/models/silver/slvr_customers.sql`

L1–L15; SHA256 (LF): `9d57cda08571ddc692f7999326d8e0143fa0977212c424e4c1073e7c9f769872`.

Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.

```sql
select
    c.customer_id,
    c.account_number,
    coalesce(p.first_name, 'Unknown') as first_name,
    coalesce(p.last_name, 'Unknown') as last_name,
    case when c.store_id is not null then concat('Store ', c.store_id)
         else concat(coalesce(p.first_name, 'Unknown'), ' ', coalesce(p.last_name, 'Unknown')) end as full_name,
    case when c.store_id is not null then 'Store' else 'Individual' end as customer_type,
    p.email_promotion,
    c.store_id,
    c.territory_id,
    case when p.last_modified_date > c.last_modified_date then p.last_modified_date
         else c.last_modified_date end as last_modified_date
from {{ ref('brnz_customers') }} c
left join {{ ref('brnz_persons') }} p on c.person_id = p.person_id
```

<a id="code-dbt-models-silver-slvr-products-sql"></a>

### `dbt/models/silver/slvr_products.sql`

L1–L20; SHA256 (LF): `671f8423ea6360415df9cb81563c0e9e679a3c5a42d7a7364d96ff9b58555622`.

Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.

```sql
select
    p.product_id,
    p.product_name,
    p.product_number,
    coalesce(p.color, 'N/A') as color,
    p.standard_cost,
    p.list_price,
    p.subcategory_id,
    coalesce(s.subcategory_name, 'Uncategorized') as subcategory_name,
    s.category_id,
    coalesce(c.category_name, 'Uncategorized') as category_name,
    p.sell_start_date,
    p.sell_end_date,
    case when p.discontinued_date is not null then 1 else 0 end as is_discontinued,
    (select max(v.modified_at) from (values
        (p.last_modified_date), (s.last_modified_date), (c.last_modified_date)
    ) v(modified_at)) as last_modified_date
from {{ ref('brnz_products') }} p
left join {{ ref('brnz_product_subcategories') }} s on p.subcategory_id = s.subcategory_id
left join {{ ref('brnz_product_categories') }} c on s.category_id = c.category_id
```

<a id="code-dbt-models-silver-slvr-sales-orders-sql"></a>

### `dbt/models/silver/slvr_sales_orders.sql`

L1–L24; SHA256 (LF): `0f39d2a0893b0ea19d383c158ed9e88bbddff72c93b1f2eba3011d2158e1e0db`.

Silver: join các Bronze và tạo cột nghiệp vụ ở grain đã mô tả.

```sql
-- Grain: one order line. Keep all statuses; marts explicitly select shipped sales.
select
    h.sales_order_id,
    d.order_detail_id,
    h.order_date,
    h.due_date,
    h.ship_date,
    h.status,
    case when h.online_order_flag = 1 then 'Online' else 'Offline' end as order_channel,
    h.customer_id,
    h.territory_id,
    d.product_id,
    d.order_qty,
    d.unit_price,
    d.unit_price_discount,
    d.line_total,
    cast(d.unit_price * d.order_qty as decimal(19,6)) as gross_amount,
    cast(d.unit_price * d.order_qty - d.line_total as decimal(19,6)) as discount_amount,
    cast(d.line_total / nullif(d.order_qty, 0) as decimal(19,6)) as effective_unit_price,
    case when d.unit_price_discount > 0 then 1 else 0 end as has_discount,
    case when d.last_modified_date > h.last_modified_date then d.last_modified_date
         else h.last_modified_date end as last_modified_date
from {{ ref('brnz_sales_orders') }} h
inner join {{ ref('brnz_sales_order_details') }} d on h.sales_order_id = d.sales_order_id
```

<a id="code-dbt-models-sources-yml"></a>

### `dbt/models/sources.yml`

L1–L3; SHA256 (LF): `230b503e49cd80099e2e61abb6d1c432e79950ecaa67c7a7e4dfe539d23a9fee`.

Part 1 bỏ nguồn raw.dbo không đúng schema; nguồn thật chỉ khai báo một chỗ.

```yaml
# Sources are declared once in bronze/src_adventureworks.yml.
version: 2
sources: []
```

<a id="code-dbt-package-lock-yml"></a>

### `dbt/package-lock.yml`

L1–L4; SHA256 (LF): `c3b209cf204c24a1b43c6b3d8edd5dfabf0dc4972f0488d45fa8b6c57bcebff1`.

Khóa phiên bản package dbt đã resolve.

```yaml
packages:
  - package: dbt-labs/dbt_utils
    version: 1.1.1
sha1_hash: a158c48c59c2bb7d729d2a4e215aabe5bb4f3353
```

<a id="code-dbt-packages-yml"></a>

### `dbt/packages.yml`

L1–L3; SHA256 (LF): `a7d065d82e3881d0ba8984d4933ff5e72ab7c5a85225fd8803758e5cb17f6a10`.

Khai báo dbt_utils của code nền; dbt deps cài package này.

```yaml
packages:
  - package: dbt-labs/dbt_utils
    version: 1.1.1
```

<a id="code-dbt-profiles-yml"></a>

### `dbt/profiles.yml`

L1–L18; SHA256 (LF): `4ca8c6d4e9d29a8e38aa736089b9f3f6bca737e7af34c8d58293895c203e1927`.

Part 1 sửa hostname sqlserver và ODBC 18; thông tin kết nối có thể override bằng environment.

```yaml
dbt_airflow_project:
  target: dev
  outputs:
    dev:
      type: sqlserver
      driver: "{{ env_var('DBT_SQLSERVER_DRIVER', 'ODBC Driver 18 for SQL Server') }}"
      server: "{{ env_var('DBT_SQLSERVER_HOST', 'sqlserver') }}"
      port: 1433
      database: AdventureWorks2014
      schema: dbo
      user: "{{ env_var('DBT_SQLSERVER_USER', 'imrandbtnew') }}"
      password: "{{ env_var('DBT_SQLSERVER_PASSWORD', 'Imran@12345') }}"
      windows_login: false
      encrypt: true
      trust_cert: true
      threads: 4
      login_timeout: 30
      query_timeout: 300
```

<a id="code-dbt-requirements-txt"></a>

### `dbt/requirements.txt`

L1–L4; SHA256 (LF): `a540e72fda627053c46d03f2e044b693476100f5d210af2fe82c38ef9914abc8`.

Part 1 đồng bộ core/adapter 1.8.7, pyodbc 5.1.0 và dotenv.

```text
dbt-core==1.8.7
dbt-sqlserver==1.8.7
pyodbc==5.1.0
python-dotenv==1.0.0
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

<a id="code-dbt-scripts-verify-part1-py"></a>

### `dbt/scripts/verify_part1.py`

L1–L103; SHA256 (LF): `5c15bbe8ce4b996020ad0639af20858c6b0f84decb3e14fee6f5177d02efd961`.

Part 1 đối chiếu catalog/cột, số dòng, Gold metrics với source và index thật.

```python
"""Verify Part 1 against the live database and dbt-generated catalog."""
import json
import os
from decimal import Decimal
from pathlib import Path

import pyodbc

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / 'target/manifest.json').read_text())
catalog = json.loads((ROOT / 'target/catalog.json').read_text())
nodes = {key: node for key, node in manifest['nodes'].items()
         if node['resource_type'] == 'model' and node['package_name'] == 'dbt_sqlserver_project'}
assert len(nodes) == 13, f'Expected 13 models, got {len(nodes)}'
coverage = {}
for key, node in nodes.items():
    actual = {col.lower() for col in catalog['nodes'][key]['columns']}
    documented = {name.lower() for name, col in node['columns'].items() if col.get('description')}
    assert actual == documented, f"Column documentation mismatch: {node['name']}: {actual ^ documented}"
    assert node.get('description'), f"Missing model description: {node['name']}"
    coverage[node['name']] = len(actual)

def odbc_value(value):
    return '{' + value.replace('}', '}}') + '}'

settings = {
    'DRIVER': os.getenv('DBT_SQLSERVER_DRIVER', 'ODBC Driver 18 for SQL Server'),
    'SERVER': os.getenv('DBT_SQLSERVER_HOST', 'sqlserver'),
    'DATABASE': 'AdventureWorks2014',
    'UID': os.getenv('DBT_SQLSERVER_USER', 'imrandbtnew'),
    'PWD': os.getenv('DBT_SQLSERVER_PASSWORD', 'Imran@12345'),
    'Encrypt': 'yes', 'TrustServerCertificate': 'yes',
}
conn = pyodbc.connect(';'.join(k + '=' + odbc_value(v) for k, v in settings.items()))
cursor = conn.cursor()

def rows(sql):
    cursor.execute(sql)
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

counts = {}
for key, node in nodes.items():
    schema = node['schema'].replace(']', ']]')
    alias = node['alias'].replace(']', ']]')
    counts[node['name']] = rows(f'SELECT COUNT_BIG(*) AS row_count FROM [{schema}].[{alias}]')[0]['row_count']
    assert counts[node['name']] > 0, f"Empty model: {node['name']}"

source_grains = {
    'brnz_customers': 'Sales.Customer', 'brnz_persons': 'Person.Person',
    'brnz_products': 'Production.Product',
    'brnz_product_subcategories': 'Production.ProductSubcategory',
    'brnz_product_categories': 'Production.ProductCategory',
    'brnz_sales_orders': 'Sales.SalesOrderHeader',
    'brnz_sales_order_details': 'Sales.SalesOrderDetail',
    'slvr_customers': 'Sales.Customer', 'slvr_products': 'Production.Product',
    'slvr_sales_orders': 'Sales.SalesOrderDetail',
    'gld_customer_metrics': 'Sales.Customer', 'gld_product_performance': 'Production.Product',
}
for model, source in source_grains.items():
    source_count = rows(f'SELECT COUNT_BIG(*) AS row_count FROM {source}')[0]['row_count']
    assert counts[model] == source_count, f'Lost or duplicated rows in {model}: {counts[model]} vs {source_count}'

expected = rows('''
    SELECT COUNT(DISTINCT h.SalesOrderID) AS orders,
           COUNT(DISTINCT CASE WHEN h.OnlineOrderFlag=1 THEN h.SalesOrderID END) AS online_orders,
           COUNT(DISTINCT CASE WHEN h.OnlineOrderFlag=0 THEN h.SalesOrderID END) AS offline_orders,
           SUM(CAST(d.OrderQty AS bigint)) AS units,
           SUM(CAST(d.LineTotal AS decimal(19,6))) AS revenue
    FROM Sales.SalesOrderHeader h
    JOIN Sales.SalesOrderDetail d ON h.SalesOrderID=d.SalesOrderID
    WHERE h.Status=5
''')[0]
actual = rows('''
    SELECT SUM(total_orders) AS orders, SUM(total_items_sold) AS units,
           SUM(online_orders) AS online_orders, SUM(offline_orders) AS offline_orders,
           SUM(total_revenue) AS revenue FROM gold.gld_sales_summary
''')[0]
assert expected['orders'] == actual['orders'], (expected, actual)
assert expected['units'] == actual['units'], (expected, actual)
assert expected['online_orders'] == actual['online_orders'], (expected, actual)
assert expected['offline_orders'] == actual['offline_orders'], (expected, actual)
assert abs(expected['revenue'] - actual['revenue']) <= Decimal('0.01'), (expected, actual)
indexes = rows('''
    SELECT t.name AS model, i.name AS index_name, i.is_unique
    FROM sys.indexes i JOIN sys.tables t ON i.object_id=t.object_id
    JOIN sys.schemas s ON t.schema_id=s.schema_id
    WHERE s.name='gold' AND i.name LIKE 'ix_gld_%' AND i.is_unique=1
''')
assert len(indexes) == 3, f'Expected 3 unique Gold indexes: {indexes}'
source_dates = rows('''
    SELECT 'Sales.SalesOrderHeader' AS source, MIN(OrderDate) AS first_order,
           MAX(OrderDate) AS last_order, MAX(ModifiedDate) AS last_modified
    FROM Sales.SalesOrderHeader
''')
report = {'status':'pass','model_count':len(nodes),'documented_columns':coverage,
          'row_counts':counts,'source_metrics':expected,'gold_daily_metrics':actual,
          'gold_indexes':indexes,'source_dates':source_dates}
output = ROOT / 'artifacts/part1_validation.json'
output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps(report, indent=2, default=str) + '\n')
print(json.dumps(report, indent=2, default=str))
conn.close()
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

<a id="code-docker-compose-yml"></a>

### `docker-compose.yml`

L1–L95; SHA256 (LF): `9caad36dc1bfca08d12818a309475dc780c953b4d3e53a00a7d1f8f531910033`.

Cấu hình nền được cung cấp; dùng hai service sqlserver/dbt, không sửa file này trong Part 1/2.

```yaml
services:
  sqlserver:
    build:
      context: ./sqlserver
      dockerfile: Dockerfile
    environment:
      - ACCEPT_EULA=Y
      - SA_PASSWORD=YourStrong@Passw0rd
      - MSSQL_PID=Express
    ports:
      - "1433:1433"
    volumes:
      - sqlserver_data:/var/opt/mssql
    networks:
      - dbt_airflow_network

  postgres:
    image: postgres:13
    environment:
      - POSTGRES_USER=airflow
      - POSTGRES_PASSWORD=airflow
      - POSTGRES_DB=airflow
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "airflow"]
      interval: 5s
      retries: 5
    networks:
      - dbt_airflow_network

  airflow-webserver:
    build:
      context: ./airflow
      dockerfile: Dockerfile
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      - AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=postgresql+psycopg2://airflow:airflow@postgres/airflow
      - AIRFLOW__CORE__EXECUTOR=LocalExecutor
      - AIRFLOW__CORE__LOAD_EXAMPLES=False
      - AIRFLOW__CORE__FERNET_KEY=46BKJoQYlPPOexq0OhDZnIlNepKFf87WFwLbfzqDDho=
    volumes:
      - ./airflow/dags:/opt/airflow/dags
      - ./airflow/logs:/opt/airflow/logs
      - ./airflow/plugins:/opt/airflow/plugins
      - ./dbt:/opt/airflow/dbt
      - /var/run/docker.sock:/var/run/docker.sock
    ports:
      - "8080:8080"
    command: bash -c "airflow db init && airflow users create --username admin --firstname Admin --lastname User --role Admin --email admin@example.com --password admin && airflow webserver"
    networks:
      - dbt_airflow_network

  airflow-scheduler:
    build:
      context: ./airflow
      dockerfile: Dockerfile
    depends_on:
      - airflow-webserver
    environment:
      - AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=postgresql+psycopg2://airflow:airflow@postgres/airflow
      - AIRFLOW__CORE__EXECUTOR=LocalExecutor
      - AIRFLOW__CORE__LOAD_EXAMPLES=False
      - AIRFLOW__CORE__FERNET_KEY=46BKJoQYlPPOexq0OhDZnIlNepKFf87WFwLbfzqDDho=
    volumes:
      - ./airflow/dags:/opt/airflow/dags
      - ./airflow/logs:/opt/airflow/logs
      - ./airflow/plugins:/opt/airflow/plugins
      - ./dbt:/opt/airflow/dbt
      - /var/run/docker.sock:/var/run/docker.sock
    command: airflow scheduler
    networks:
      - dbt_airflow_network

  dbt:
    build:
      context: ./dbt
      dockerfile: Dockerfile
    depends_on:
      - sqlserver
    volumes:
      - ./dbt:/usr/app/dbt
    command: tail -f /dev/null  # Keep container running
    networks:
      - dbt_airflow_network

volumes:
  sqlserver_data:
  postgres_data:

networks:
  dbt_airflow_network:
    driver: bridge
```

<a id="code-sqlserver-dockerfile"></a>

### `sqlserver/Dockerfile`

L1–L13; SHA256 (LF): `2046558f7b4f5fb509575ea02d51eb968f04369db5653d71cd913c4774adbc15`.

Part 1 chuẩn bị backup AdventureWorks trong image SQL Server 2019.

```dockerfile
FROM python:3.11-slim-bookworm AS backup
# Small ranges avoid long stalled transfers; no dependencies are installed in SQL Server.
COPY download_backup.py /tmp/download_backup.py
RUN python /tmp/download_backup.py

FROM mcr.microsoft.com/mssql/server:2019-latest
USER root
# Current SQL Server 2019 images include mssql-tools18.
COPY --from=backup --chown=mssql:root /tmp/AdventureWorks2014.bak /tmp/AdventureWorks2014.bak
COPY --chown=mssql:root restore_db.sh /tmp/restore_db.sh
RUN chmod 644 /tmp/AdventureWorks2014.bak && chmod +x /tmp/restore_db.sh
USER mssql
CMD ["/opt/mssql/bin/sqlservr"]
```

<a id="code-sqlserver-download-backup-py"></a>

### `sqlserver/download_backup.py`

L1–L51; SHA256 (LF): `0f4b84932ed05a6d32c6baa49160d5af55db0b8cb89f0556bbf54b5760aa552f`.

Part 1 tải backup chính thức theo range nhỏ, có retry/timeout/kiểm tra độ dài.

```python
"""Download the official AdventureWorks backup in bounded, retryable ranges."""
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import urllib.request
from pathlib import Path

URL = 'https://github.com/microsoft/sql-server-samples/releases/download/adventureworks/AdventureWorks2014.bak'
destination = Path('/tmp/AdventureWorks2014.bak')
with urllib.request.urlopen(urllib.request.Request(URL + '?download=1', method='HEAD'), timeout=30) as head:
    asset_url = head.url
    total = int(head.headers['Content-Length'])
chunk_size = 256 * 1024

def download_range(start):
    end = min(start + chunk_size, total) - 1
    for attempt in range(3):
        try:
            request = urllib.request.Request(asset_url + f'&part={start}&attempt={attempt}', headers={'Range': f'bytes={start}-{end}'})
            started = time.monotonic()
            with urllib.request.urlopen(request, timeout=20) as response:
                if response.status != 206 or not response.headers.get('Content-Range', '').startswith(f'bytes {start}-{end}/'):
                    raise RuntimeError('Server did not honor the requested backup range')
                data = bytearray()
                while piece := response.read1(65536):
                    data.extend(piece)
                    if time.monotonic() - started > 40:
                        raise TimeoutError('Backup range exceeded 40 seconds')
            if len(data) != end - start + 1:
                raise RuntimeError('Incomplete backup range')
            return start, data
        except Exception as error:
            print(f'Range {start}-{end}, attempt {attempt + 1}: {error}', flush=True)
            if attempt == 2:
                raise
            time.sleep(2)

with destination.open('wb') as output, ThreadPoolExecutor(max_workers=6) as pool:
    output.truncate(total)
    futures = [pool.submit(download_range, start) for start in range(0, total, chunk_size)]
    downloaded = 0
    for future in as_completed(futures):
        start, data = future.result()
        output.seek(start)
        output.write(data)
        downloaded += len(data)
        print(f'Downloaded {downloaded}/{total} bytes', flush=True)
if destination.stat().st_size != total:
    raise RuntimeError('Backup length mismatch')
with destination.open('rb') as backup:
    print('Backup SHA256:', hashlib.file_digest(backup, 'sha256').hexdigest())
```

<a id="code-sqlserver-restore-db-sh"></a>

### `sqlserver/restore_db.sh`

L1–L33; SHA256 (LF): `539c5e0446b600af59174afdc65d28ea0e88ef64766fd28ceea71595ed92554b`.

Part 1 chờ readiness, restore nếu chưa có và tạo user lab; giữ database có sẵn.

```bash
#!/usr/bin/env bash
set -euo pipefail
export SQLCMDPASSWORD="${MSSQL_SA_PASSWORD:-${SA_PASSWORD:?SA password is required}}"
sqlcmd=/opt/mssql-tools18/bin/sqlcmd
[[ -x "$sqlcmd" ]] || sqlcmd=/opt/mssql-tools/bin/sqlcmd
ready=false
for attempt in {1..60}; do
    if "$sqlcmd" -S localhost -U sa -C -b -Q 'SELECT 1' >/dev/null 2>&1; then
        ready=true
        break
    fi
    sleep 2
done
if [[ "$ready" != true ]]; then
    echo 'SQL Server was not ready within 120 seconds.' >&2
    exit 1
fi
# Preserve existing databases on rerun.
"$sqlcmd" -S localhost -U sa -C -b -Q "
IF DB_ID('AdventureWorks2014') IS NULL
BEGIN
    RESTORE DATABASE AdventureWorks2014 FROM DISK = '/tmp/AdventureWorks2014.bak'
    WITH MOVE 'AdventureWorks2014_Data' TO '/var/opt/mssql/data/AdventureWorks2014.mdf',
         MOVE 'AdventureWorks2014_Log' TO '/var/opt/mssql/data/AdventureWorks2014_log.ldf';
END;
IF NOT EXISTS (SELECT 1 FROM sys.sql_logins WHERE name = 'imrandbtnew')
    CREATE LOGIN imrandbtnew WITH PASSWORD = 'Imran@12345';
"
"$sqlcmd" -S localhost -U sa -C -b -d AdventureWorks2014 -Q "
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'imrandbtnew')
    CREATE USER imrandbtnew FOR LOGIN imrandbtnew;
ALTER ROLE db_owner ADD MEMBER imrandbtnew;
"
```
