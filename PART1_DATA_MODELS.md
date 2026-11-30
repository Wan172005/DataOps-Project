# Part 1 — DBT Data Models

Triển khai 7 Bronze, 3 Silver, 3 Gold trên **SQL Server / AdventureWorks2014**.
Đây là dữ liệu mẫu lịch sử, không phải nguồn bán hàng cập nhật trực tiếp.

## Kiến trúc và lineage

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

Mỗi liên kết nguồn/model được khai báo bằng `source()`/`ref()`. `dbt docs generate`
sinh catalog, mô tả từng cột và lineage tương tác trong dbt Docs.

## Grain và phân lớp

| Lớp | Model | Một dòng biểu diễn |
|---|---|---|
| Bronze | `brnz_customers` | Một CustomerID |
| Bronze | `brnz_persons` | Một BusinessEntityID |
| Bronze | `brnz_products` | Một ProductID |
| Bronze | `brnz_product_subcategories` | Một ProductSubcategoryID |
| Bronze | `brnz_product_categories` | Một ProductCategoryID |
| Bronze | `brnz_sales_orders` | Một SalesOrderID (header) |
| Bronze | `brnz_sales_order_details` | Một SalesOrderDetailID (line) |
| Silver | `slvr_customers` | Một khách hàng, join Customer + Person |
| Silver | `slvr_products` | Một sản phẩm, join Product + Subcategory + Category |
| Silver | `slvr_sales_orders` | Một dòng hàng, join Header + Detail |
| Gold | `gld_sales_summary` | Một ngày đặt hàng có đơn đã giao |
| Gold | `gld_customer_metrics` | Một khách hàng, gồm khách chưa mua |
| Gold | `gld_product_performance` | Một sản phẩm, gồm sản phẩm chưa bán |

Bronze là view, chỉ chọn cột, chuẩn hóa tên snake_case, trim chuỗi, đổi chuỗi rỗng
thành NULL và ép kiểu ngày/số tiền; không join hoặc loại bỏ dữ liệu nguồn.
Silver join nhiều Bronze, bổ sung nhãn và quy tắc nghiệp vụ. Dữ liệu sai được test
báo lỗi thay vì âm thầm lọc bỏ. Gold là bảng tổng hợp phục vụ phân tích.
`brnz_example` của bài mẫu được disable; các source `raw.dbo` không đúng AdventureWorks
được bỏ khỏi danh sách source hoạt động.

Schema thực tế đã kiểm chứng với adapter dbt-sqlserver 1.8.7:
`bronze`, `silver`, `gold`. Các bảng nguồn Sales/Person/Production được giữ nguyên.
Chi tiết mọi cột của 13 model nằm trong `dbt/models/<layer>/schema.yml`.

## Định nghĩa chỉ số

- Silver giữ toàn bộ trạng thái đơn. Gold chỉ tính **Status = 5 (Shipped)**.
- Revenue = tổng `SalesOrderDetail.LineTotal`, sau giảm giá, **chưa gồm thuế và vận chuyển**.
- Tổng đơn = `count(distinct sales_order_id)`, không đếm số dòng hàng.
- AOV = doanh thu / số đơn khác nhau. Giá trị trung bình dòng hàng được đặt tên riêng.
- Online/offline orders và orders with discount đều đếm đơn khác nhau.
- Giá bán bình quân sản phẩm = doanh thu / số lượng (bình quân theo số lượng).
- Estimated profit = doanh thu − số lượng × **StandardCost hiện tại**. Không có dữ liệu
  giá vốn lịch sử cho từng giao dịch, nên chỉ số này không được coi là lợi nhuận kế toán.
- Khách chưa mua: chỉ số cộng dồn bằng 0, ngày đầu/cuối NULL. Sản phẩm chưa bán:
  chỉ số cộng dồn bằng 0; giá bán trung bình và tỷ suất lợi nhuận NULL.
- Chỉ số tổng đơn theo sản phẩm không cộng dồn được giữa các sản phẩm vì một đơn có nhiều sản phẩm.
- Tỷ suất lợi nhuận có thể âm; không ép dữ liệu về số dương.

## Hiệu năng

Bronze dùng view tránh nhân bản dữ liệu. Silver/Gold dùng table, tránh lặp join và
aggregation khi truy vấn dashboard. Gold chỉ tổng hợp các cột cần thiết và có unique
nonclustered index trên `order_date`, `customer_id`, `product_id` tương ứng.
Index được tạo lại qua post-hook mỗi lần dbt thay bảng. Không tạo index trên source.
Chưa tuyên bố tăng tốc theo phần trăm khi chưa benchmark trên workload thực tế.

## Chạy trên Ubuntu WSL2

Tại thư mục chứa `docker-compose.yml`:

```bash
cd /mnt/d/DevOps/dbt_airflow_project_windows/dbt_airflow_project
docker compose build sqlserver dbt
docker compose up -d sqlserver dbt
docker compose exec sqlserver bash /tmp/restore_db.sh
docker compose exec dbt dbt deps
docker compose exec dbt dbt debug
docker compose exec dbt dbt compile
docker compose exec dbt dbt build
docker compose exec dbt dbt docs generate
docker compose exec dbt python scripts/verify_part1.py
docker compose exec dbt dbt source freshness
```

Phần này chỉ cần SQL Server và dbt; Airflow/PostgreSQL sẽ được sử dụng cho orchestration.
`restore_db.sh` đợi SQL Server sẵn sàng, restore khi database chưa tồn tại và tạo user
dbt của bài lab; không ghi đè database hiện có. Credentials mặc định chỉ dành cho lab.
Có thể override kết nối bằng `DBT_SQLSERVER_HOST`, `DBT_SQLSERVER_DRIVER`,
`DBT_SQLSERVER_USER`, `DBT_SQLSERVER_PASSWORD` trong môi trường container dbt.
Host mặc định là service `sqlserver`, hoạt động cả Docker Desktop lẫn Docker Engine trong WSL.

Mở dbt Docs trên cổng 8081 (dùng terminal khác, Ctrl+C để dừng):

```bash
docker compose run --rm --no-deps -p 8081:8081 dbt dbt docs serve --host 0.0.0.0 --port 8081
```

Truy cập http://localhost:8081 và mở lineage graph. Cổng 8080 dành cho Airflow.

## Freshness và dữ liệu lịch sử

Tất cả 7 bảng nguồn dùng `ModifiedDate`, warn sau 24 giờ, error sau 48 giờ.
Đây là ngưỡng giả định cho nguồn cập nhật hằng ngày. `ModifiedDate` là thời điểm
thay đổi dữ liệu nghiệp vụ, **không phải thời điểm restore/ingest**; nó chỉ là proxy
freshness khi bộ dữ liệu không có cột ingestion timestamp.

AdventureWorks2014 là snapshot cũ, nên `dbt source freshness` dự kiến báo **ERROR**
về độ cũ và trả exit code khác 0. Đây là cảnh báo chất lượng nguồn hợp lệ, không phải
lỗi SQL model. Không đổi timestamp nguồn, không dùng GETDATE() giả làm thời điểm
nạp và không nới ngưỡng nhiều năm chỉ để biến kết quả thành PASS.
Kết quả ở `dbt/target/sources.json`; test/model build được kiểm tra riêng.
Khi có ingestion thật, bổ sung timestamp nạp dữ liệu và xác định SLA với nguồn.

## Kiểm chứng

Kết quả kiểm thử ngày **30/11/2026** trên Docker Engine trong Ubuntu WSL2:

- `dbt debug`, compile, build và docs generate thành công.
- **13 model + 43 data tests: PASS=56, WARN=0, ERROR=0, SKIP=0**.
- Catalog SQL Server xác nhận **125/125 cột** có mô tả; đủ 3 unique index Gold.
- Silver fact có **121.317 dòng hàng**, khớp số dòng nguồn, không mất/nhân bản dòng.
- Gold khớp source: **31.465 đơn**, **274.914 đơn vị sản phẩm**,
  **109.846.381,399888** doanh thu thuần; **27.659 online / 3.806 offline**.
- Gold daily có 1.124 dòng; customer có 19.820 dòng; product có 504 dòng.
- **7/7 freshness checks báo ERROR STALE**, không có lỗi truy vấn;
  đây là kết quả hợp lệ đối với snapshot lịch sử, không được tính là freshness PASS.

Bằng chứng: `dbt/artifacts/part1_validation.json`, `part1-build.log`,
`part1-sources.json`, `part1-freshness.log`; catalog và lineage ở `dbt/target/`.

`dbt build` chạy model theo dependency và các test khóa chính, quan hệ, giá trị cho
phép; đồng thời kiểm tra giá/quantity/discount/ngày, đối soát subtotal header với line,
doanh thu giữa Silver và cả 3 mart, và phép tính số đơn/AOV.
Đây là các test hỗ trợ Part 1; chưa thay thế toàn bộ yêu cầu custom generic tests của Part 2.

`scripts/verify_part1.py` kiểm tra dữ liệu thật: số dòng, độ phủ mô tả cột so với
catalog SQL Server, index Gold và các chỉ số đối chiếu trực tiếp với source.
Kết quả lưu ở `dbt/artifacts/part1_validation.json`.

## Xử lý lỗi thường gặp

- `Login failed`: chạy restore script và kiểm tra biến môi trường credentials.
- `Data source name not found`: image dbt dùng ODBC Driver 18, cần rebuild dbt sau khi đổi Dockerfile.
- Không resolve `host.docker.internal` trong WSL: dùng hostname service `sqlserver` như profile hiện tại.
- `Connection refused`: kiểm tra `docker compose logs sqlserver` và SQL Server readiness.
- Freshness ERROR với ngày lịch sử: xem giải thích trên; không sửa dữ liệu nguồn để che cảnh báo.
- Test đối soát fail: đọc SQL đã compile trong target/compiled và rows lỗi; không tắt test để bỏ qua sai lệch.

## Tài liệu tham khảo và công khai AI

- [dbt source freshness](https://docs.getdbt.com/reference/resource-configs/freshness) (project dùng cú pháp dbt 1.8).
- [Microsoft SQL Server containers và mssql-tools18](https://learn.microsoft.com/sql/linux/quickstart-install-connect-docker).
- [dbt-sqlserver adapter](https://github.com/dbt-msft/dbt-sqlserver).

Phần triển khai này được hỗ trợ bởi AI (Codex) để rà soát SQL, viết model, test,
tài liệu và kiểm chứng. Thành viên nhóm cần đọc, hiểu và giải thích được kết quả
theo yêu cầu Academic Integrity của đề bài.
