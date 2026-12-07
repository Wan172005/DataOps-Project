# Bonus Features — Monitoring Dashboard (Grafana) & Interactive Data Lineage Visualization

Tài liệu này hướng dẫn chi tiết kiến trúc, các file đã triển khai và toàn bộ câu lệnh PowerShell để khởi chạy, kiểm chứng và trình diễn **2 tính năng Bonus** trong [4. DATAOPS_PROJECT_REQUIREMENTS.md](4.%20DATAOPS_PROJECT_REQUIREMENTS.md):

1. **Monitoring Dashboard (+5 điểm):** Triển khai **Grafana + Prometheus + Custom Pipeline Metrics Exporter + Airflow PostgreSQL datasource** để giám sát toàn bộ pipeline (Airflow DAG/task, dbt models/tests, SQL Server Medallion row counts, Gold business KPIs, Source Freshness và Prometheus Alert Rules).
2. **Data Lineage Visualization (+5 điểm):** Triển khai **Interactive Data Lineage Explorer** (truy vết tương tác cả **Model-Level** lẫn **Column-Level** xuyên suốt `Sources → Bronze → Silver → Gold`, kèm số dòng live từ SQL Server, trạng thái 125 tests, Raw/Compiled SQL, xuất SVG/Mermaid/JSON và bản HTML offline), kết hợp cùng **dbt Docs** chính thức.

---

## 1. Kiến trúc tổng thể & Cổng dịch vụ

```mermaid
flowchart TB
    subgraph DataLayer["Tầng dữ liệu & chuyển đổi"]
        SQL["SQL Server\nAdventureWorks2014 (:1433)"]
        DBT["dbt Core 1.8.7\n7 Bronze · 3 Silver · 3 Gold · 125 Tests"]
        SQL <--> DBT
    end

    subgraph Orchestration["Tầng điều phối & cảnh báo"]
        AFW["Airflow Webserver (:8080)"]
        AFS["Airflow Scheduler\nDAG: dbt_transform"]
        PG["PostgreSQL\nAirflow Metadata (:5432)"]
        MP["Mailpit SMTP Inbox (:8025)"]
        AFW <--> PG
        AFS <--> PG
        AFS --> SQL
        AFS --> MP
    end

    subgraph Artifacts["Shared dbt Artifacts Volume"]
        VOL[("dbt_shared_artifacts\nmanifest.json · catalog.json · run_results.json")]
        AFS --> VOL
        DBT --> VOL
    end

    subgraph Bonus1["Bonus 1 · Monitoring Dashboard"]
        EXP["Pipeline Metrics Exporter (:9108)\n/metrics · /api/summary"]
        PROM["Prometheus (:9090)\nScrape 15s + 4 Alert Rules"]
        GRAF["Grafana (:3000)\n2 Auto-Provisioned Dashboards"]
        SQL --> EXP
        PG --> EXP
        VOL --> EXP
        EXP --> PROM
        PROM --> GRAF
        PG --> GRAF
    end

    subgraph Bonus2["Bonus 2 · Interactive Data Lineage"]
        LIN["Interactive Lineage Explorer (:8082)\nModel + Column-Level Trace · SVG/Mermaid"]
        DOCS["dbt Docs (tùy chọn :8081)"]
        VOL --> LIN
        EXP -. "Live row counts & freshness" .-> LIN
        VOL --> DOCS
    end
```

### Bảng tổng hợp các dịch vụ & đường dẫn truy cập

| Dịch vụ | URL trên máy Windows | Tài khoản mặc định | Vai trò |
|---|---|---|---|
| **Grafana** *(Bonus 1)* | `http://localhost:3000` | `admin` / `admin` | Dashboard giám sát pipeline, data quality & KPIs |
| **Prometheus** *(Bonus 1)* | `http://localhost:9090` | Không cần | Thu thập time-series metrics & đánh giá Alert Rules (`/alerts`, `/targets`) |
| **Pipeline Exporter** *(Bonus 1)* | `http://localhost:9108/metrics` | Không cần | Xuất metrics SQL Server, dbt artifacts & Airflow (`/metrics`, `/api/summary`, `/health`) |
| **Interactive Lineage Explorer** *(Bonus 2)* | `http://localhost:8082` | Không cần | Sơ đồ lineage tương tác Model-Level & Column-Level, inspector SQL/Tests |
| **dbt Docs** *(Bonus 2 - tùy chọn)* | `http://localhost:8081` | Không cần | Tài liệu & DAG graph chính thức của dbt |
| **Airflow UI** *(Part 3)* | `http://localhost:8080` | `admin` / `admin` | Điều phối DAG `dbt_transform` |
| **Mailpit** *(Part 3)* | `http://localhost:8025` | Không cần | Hộp thư nhận email cảnh báo lỗi Airflow |
| **SQL Server** *(Part 1–2)* | `localhost,1433` | `imrandbtnew` / `Imran@12345` | Kho dữ liệu AdventureWorks2014 (Bronze/Silver/Gold) |

---

## 2. Danh sách file đã thêm và chỉnh sửa

| File | Mục đích |
|---|---|
| `monitoring/exporter/Dockerfile` | Build container Python 3.11 + ODBC Driver 18 chạy `exporter.py` |
| `monitoring/exporter/requirements.txt` | Khóa thư viện `prometheus-client`, `psycopg2-binary`, `pyodbc` |
| `monitoring/exporter/exporter.py` | Thu thập metrics live từ SQL Server, dbt artifacts và Airflow PostgreSQL; cung cấp `/metrics`, `/api/summary`, `/health` |
| `monitoring/prometheus/prometheus.yml` | Cấu hình Prometheus scrape `pipeline-exporter:9108` mỗi 15 giây |
| `monitoring/prometheus/alerts.yml` | 4 quy tắc cảnh báo: SQL Server down, PostgreSQL down, dbt test fail/error, tỷ lệ thành công DAG < 80% |
| `monitoring/grafana/provisioning/datasources/datasources.yml` | Tự động khai báo 2 datasource: `Prometheus` và `Airflow PostgreSQL` |
| `monitoring/grafana/provisioning/dashboards/dashboards.yml` | Cấu hình auto-provisioning dashboard folder `DataOps Monitoring` |
| `monitoring/grafana/provisioning/dashboards/dataops-pipeline-overview.json` | Dashboard 1: Tổng quan vận hành (Airflow runs/tasks live, dbt test pass rate, SQL Server status, Gold KPIs, Medallion row counts) |
| `monitoring/grafana/provisioning/dashboards/dataops-warehouse-quality.json` | Dashboard 2: Chuyên sâu dữ liệu & chất lượng (Gold KPIs, thời gian chạy từng model dbt, kênh Online/Offline, Source Freshness Age theo giờ) |
| `lineage/Dockerfile` | Container gọn nhẹ (`python:3.11-slim-bookworm`) chạy web server Lineage Explorer |
| `lineage/build_lineage.py` | Parse `manifest.json`, `catalog.json`, `run_results.json` và SQL dbt để dựng cả **Model-Level** (19 edges) và **Column-Level Lineage** (146 column links cho 125/125 cột); hỗ trợ xuất file HTML offline |
| `lineage/server.py` | HTTP server cổng `8082` phục vụ giao diện tương tác, `/api/lineage`, `POST /api/reload`, `/health` |
| `lineage/static/index.html` | Giao diện web tương tác (không phụ thuộc CDN): Pan/Zoom/Fit, lọc layer, tìm kiếm model/cột, trace `+Node+` / `Upstream` / `Downstream`, **Column-Level Trace**, xem Tests & Raw/Compiled SQL, Export SVG/Mermaid/JSON |
| `airflow/dags/dbt_dag.py` | Bổ sung task cuối `generate_docs` (`dbt docs generate`) sau `dbt_test` để mỗi lần chạy DAG tự động làm mới lineage & metrics |
| `airflow/Dockerfile` | Tạo sẵn thư mục `/opt/airflow/dbt/target` đúng quyền `airflow:root` để chia sẻ volume `dbt_shared_artifacts` |
| `docker-compose.yml` | Thêm 4 service (`pipeline-exporter`, `prometheus`, `grafana`, `lineage-viewer`) và volume `dbt_shared_artifacts`, `prometheus_data`, `grafana_data` |
| `.gitignore` | Bỏ qua thư mục sinh offline `lineage/dist/` |

---

## 3. Hướng dẫn khởi chạy đầy đủ từ đầu (PowerShell)

Mở thư mục gốc của repo trong VS Code → **Terminal → New Terminal → PowerShell** (yêu cầu Docker Desktop bật chế độ Linux containers).

### Bước 1: Kiểm tra môi trường và cấu hình Docker Compose

```powershell
Test-Path .\docker-compose.yml
docker version
docker compose version
docker compose config --quiet
$LASTEXITCODE
```

**Expected output:** `True`, hiển thị bản Client & Server, Compose v2.17+, và `$LASTEXITCODE` bằng `0`.

### Bước 2: Build và khởi động tầng dữ liệu + khôi phục AdventureWorks2014

```powershell
docker compose up -d --build sqlserver postgres dbt
docker compose exec -T sqlserver bash /tmp/restore_db.sh
docker compose exec -T dbt dbt deps
docker compose exec -T dbt dbt debug
```

**Expected output:** `restore_db.sh` thoát `0`, `dbt debug` hiển thị `Connection test: [OK connection ok]` và `All checks passed!`.

### Bước 3: Sinh catalog/lineage và chạy toàn bộ dbt build (models + 125 tests)

```powershell
docker compose exec -T dbt dbt build
docker compose exec -T dbt dbt docs generate
docker compose exec -T dbt dbt test
```

**Expected output:**
- `dbt build`: `Done. PASS=138 WARN=0 ERROR=0 SKIP=0 TOTAL=138` (13 models + 125 data tests).
- `dbt docs generate`: `Catalog written to /usr/app/dbt/target/catalog.json`.
- `dbt test`: `Done. PASS=125 WARN=0 ERROR=0 SKIP=0 TOTAL=125` (ghi `run_results.json` mới nhất với `which=test`; exporter & lineage-viewer cũng tự động bỏ qua `run_results.json` của `docs generate`).

### Bước 4: Khởi động Airflow, Mailpit, Monitoring Stack (Grafana/Prometheus) và Lineage Viewer

```powershell
docker compose up -d --build mailpit airflow-webserver airflow-scheduler pipeline-exporter prometheus grafana lineage-viewer
docker compose ps
```

**Expected output:** Tất cả 10 service đều ở trạng thái `Up` (`postgres` và `airflow-webserver` có trạng thái `healthy`):
- `sqlserver`, `postgres`, `mailpit`, `airflow-webserver`, `airflow-scheduler`, `dbt`
- `pipeline-exporter`, `prometheus`, `grafana`, `lineage-viewer`

### Bước 5: Kích hoạt và chạy 1 lượt Airflow DAG `dbt_transform`

```powershell
docker compose exec -T airflow-scheduler airflow dags list-import-errors
docker compose exec -T airflow-scheduler airflow dags unpause dbt_transform
docker compose exec -T airflow-scheduler airflow dags trigger dbt_transform
docker compose exec -T airflow-scheduler airflow dags list-runs -d dbt_transform
```

**Expected output:**
- `list-import-errors` in `No data found`.
- DAG `dbt_transform` chạy đủ 6 task tuần tự: `dbt_deps >> run_bronze >> run_silver >> run_gold >> dbt_test >> generate_docs`.
- Chờ khoảng 45–60 giây để trạng thái lượt chạy chuyển sang `success`. Khi hoàn tất, `dbt_shared_artifacts` tự động cập nhật `manifest.json`, `catalog.json`, `run_results.json` cho cả Grafana Exporter và Lineage Viewer.

---

## 4. Kiểm chứng Bonus 1 — Monitoring Dashboard (Grafana + Prometheus)

### 4.1. Kiểm tra Pipeline Metrics Exporter bằng PowerShell

```powershell
# Kiểm tra health
Invoke-RestMethod http://localhost:9108/health

# Xem JSON summary (row counts, Gold KPIs, dbt tests, Airflow status)
Invoke-RestMethod http://localhost:9108/api/summary | ConvertTo-Json -Depth 5

# Xem các Prometheus metrics đang xuất
(Invoke-WebRequest http://localhost:9108/metrics).Content -split "`n" |
    Select-String -Pattern '^dataops_' | Select-Object -First 30
```

**Expected output:**
- `sqlserver_up: true`, `airflow_postgres_up: true`
- `model_row_counts` có đủ 13 model (ví dụ: `gld_sales_summary: 1124`, `gld_customer_metrics: 19820`, `gld_product_performance: 504`, `slvr_sales_orders: 121317`).
- `dbt.test_pass_rate: 100.0`, `dbt.test_counts.pass: 125`.
- Các metric `dataops_sqlserver_up 1.0`, `dataops_dbt_test_pass_rate 100.0`, `dataops_gold_kpi{metric="total_net_revenue"}`, `dataops_model_row_count{...}`, `dataops_source_freshness_age_hours{...}`, `dataops_airflow_dag_runs_total{...}`.

### 4.2. Kiểm tra Prometheus Targets & Alert Rules

```powershell
# Kiểm tra scrape target đang UP
(Invoke-RestMethod http://localhost:9090/api/v1/targets).data.activeTargets |
    Select-Object @{n='Job';e={$_.labels.job}}, health, lastScrape

# Kiểm tra 4 Alert Rules đã nạp thành công
(Invoke-RestMethod http://localhost:9090/api/v1/rules).data.groups.rules |
    Select-Object name, state, query
```

**Expected output:**
- Cả 2 job `prometheus` và `dataops-pipeline-exporter` đều có `health = up`.
- Có đủ 4 alert rules: `DataOpsSqlServerDown`, `DataOpsAirflowPostgresDown`, `DataOpsDbtTestFailure`, `DataOpsAirflowDagSuccessRateLow` (trạng thái `inactive` khi hệ thống bình thường).
- Mở trình duyệt `http://localhost:9090/targets` và `http://localhost:9090/alerts` để xem giao diện trực quan.

### 4.3. Kiểm tra Grafana API & mở 2 Dashboard tự động

```powershell
# Kiểm tra Grafana health
Invoke-RestMethod http://localhost:3000/api/health

# Liệt kê datasources & dashboards đã auto-provision
$cred = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("admin:admin"))
$headers = @{ Authorization = "Basic $cred" }
Invoke-RestMethod -Uri http://localhost:3000/api/datasources -Headers $headers |
    Select-Object name, type, uid, url
Invoke-RestMethod -Uri http://localhost:3000/api/search -Headers $headers |
    Select-Object title, uid, type, folderTitle
```

**Expected output:**
- 2 Datasources: `Prometheus` (`prometheus`) và `Airflow PostgreSQL` (`airflow-postgres`).
- 2 Dashboards trong folder `DataOps Monitoring`:
  1. **DataOps Pipeline Overview** (`http://localhost:3000/d/dataops-pipeline-overview`) — cũng là trang Home mặc định khi đăng nhập `http://localhost:3000` (`admin` / `admin`).
  2. **Data Warehouse & Quality Deep-Dive** (`http://localhost:3000/d/dataops-warehouse-quality`).

### 4.4. Kịch bản Demo Giám sát lỗi & Cảnh báo trực tiếp (Live Failure Demo)

1. Mở Airflow (`http://localhost:8080`) → chọn DAG `dbt_transform` → bấm **Trigger DAG w/ config** → bật `demo_quality_failure = true` → **Trigger** (hoặc chạy bằng PowerShell):

```powershell
docker compose exec -T airflow-scheduler airflow dags trigger dbt_transform --conf '{"demo_quality_failure": true}'
```

2. Quan sát cùng lúc trên 3 màn hình:
   - **Grafana (`http://localhost:3000`):** Bảng *Recent Airflow DAG Runs* và *Recent Airflow Task Executions & Retries* hiển thị `dbt_test` chuyển `RETRYING` → `FAILED`, tỷ lệ *Airflow Success Rate* cập nhật theo thời gian thực, biểu đồ *dbt Test Results Breakdown* phản ánh trạng thái test.
   - **Prometheus Alerts (`http://localhost:9090/alerts`):** Rule `DataOpsDbtTestFailure` chuyển sang `pending` / `firing` khi `run_results.json` có test fail.
   - **Mailpit (`http://localhost:8025`):** Nhận email cảnh báo lỗi chi tiết sau khi hết retry.
3. Sau khi demo xong, chạy lại một lượt bình thường (`demo_quality_failure = false`) để toàn bộ dashboard và alert trở lại trạng thái xanh:

```powershell
docker compose exec -T airflow-scheduler airflow dags trigger dbt_transform
```

---

## 5. Kiểm chứng Bonus 2 — Interactive Data Lineage Visualization

### 5.1. Kiểm tra API của Interactive Lineage Explorer bằng PowerShell

```powershell
# Kiểm tra health
Invoke-RestMethod http://localhost:8082/health

# Xem thống kê toàn bộ đồ thị lineage (sources, models, model edges, column edges, tests)
(Invoke-RestMethod http://localhost:8082/api/lineage).stats | ConvertTo-Json

# Làm mới artifacts nóng (sau khi chạy lại dbt hoặc Airflow mà không cần restart container)
(Invoke-RestMethod -Method Post http://localhost:8082/api/reload).artifact_sources | ConvertTo-Json
```

**Expected output:**
- `sources: 7`, `bronze: 7`, `silver: 3`, `gold: 3`, `edges: 19`, `column_edges: 146`, `total_tests: 125`, `passed_tests: 125`.
- `live_exporter: true` (hiển thị số dòng trực tiếp từ SQL Server trên từng card model).

### 5.2. Trải nghiệm các tính năng tương tác trên trình duyệt (`http://localhost:8082`)

1. **Điều hướng đồ thị (Model-Level Lineage):**
   - Dùng **con lăn chuột** để phóng to/thu nhỏ, **kéo nền** để di chuyển (pan), bấm **Fit** để căn giữa toàn bộ 4 tầng Medallion (`SOURCES → BRONZE → SILVER → GOLD`).
   - Bật/tắt từng tầng bằng các nút lọc **Source / Bronze / Silver / Gold** hoặc gõ từ khóa vào ô tìm kiếm (hỗ trợ tìm cả tên model lẫn tên cột, ví dụ `line_total` hoặc `estimated_profit`).
2. **Truy vết phụ thuộc Upstream / Downstream:**
   - Click vào bất kỳ node nào (ví dụ `slvr_sales_orders` hoặc `gld_product_performance`).
   - Chuyển qua lại giữa 3 chế độ **+Node+** (cả 2 chiều), **Upstream** (nguồn gốc dữ liệu) và **Downstream** (tác động xuôi dòng). Các nhánh không liên quan sẽ tự làm mờ.
3. **Truy vết cấp độ cột (Column-Level Lineage Trace):**
   - Click vào `gld_product_performance` → ở panel bên phải tab **Columns & Lineage**, click vào cột `estimated_profit_margin_pct` (hoặc chọn `gld_sales_summary` → click `total_revenue`).
   - Đồ thị tự động tô xanh nét đứt đường truyền dữ liệu của riêng cột đó và hiện banner chuỗi biến đổi đầy đủ:
     `Sales.SalesOrderDetail.LineTotal → brnz_sales_order_details.line_total → slvr_sales_orders.line_total → gld_sales_summary.total_revenue`
   - Kèm theo công thức SQL trực tiếp (`= sum(line_total)`), kiểu dữ liệu từ catalog và badge test từng cột.
4. **Kiểm tra Data Quality Tests & SQL:**
   - Chuyển sang tab **Tests** để xem tất cả generic & singular tests gắn với model cùng trạng thái `PASS` / `FAIL`.
   - Chuyển sang tab **SQL** để chuyển đổi giữa **Raw SQL** (chứa `ref()`/`source()`) và **Compiled SQL** (T-SQL thực thi trên SQL Server).
5. **Xuất sơ đồ & tích hợp công cụ:**
   - Bấm **Export SVG** để tải sơ đồ vector sắc nét đưa vào báo cáo/slide.
   - Bấm **Mermaid** để copy mã Mermaid flowchart; bấm **JSON** để tải metadata lineage.
   - Bấm **Reload** sau mỗi lần chỉnh model dbt để cập nhật sơ đồ ngay lập tức.

### 5.3. Xuất file HTML tương tác độc lập (Offline — không cần Docker)

Dùng khi cần gửi file kèm bài nộp hoặc mở demo nhanh trên máy không chạy Docker:

```powershell
python lineage/build_lineage.py --json-out lineage/dist/lineage.json --output lineage/dist/index.html
Start-Process .\lineage\dist\index.html
```

**Expected output:** Tạo `lineage/dist/index.html` (đã nhúng toàn bộ dữ liệu lineage, không cần server hay Internet) và mở trực tiếp trên trình duyệt mặc định.

### 5.4. Chạy song song dbt Docs chính thức (tùy chọn, cổng `8081`)

Nếu muốn đối chiếu song song với giao diện lineage mặc định của dbt Docs:

```powershell
docker compose exec -T dbt dbt docs generate
docker compose run --rm --no-deps -p 8081:8081 dbt dbt docs serve --host 0.0.0.0 --port 8081
```

Mở `http://localhost:8081`, bấm biểu tượng **View Lineage Graph** ở góc dưới bên phải để xem DAG graph gốc của dbt (nhấn `Ctrl+C` để tắt khi xong).

---

## 6. Dừng hệ thống & Xử lý sự cố thường gặp

### Dừng toàn bộ stack (giữ nguyên dữ liệu volume)

```powershell
docker compose exec -T airflow-scheduler airflow dags pause dbt_transform
docker compose stop
```

Khởi động lại nhanh lần sau:

```powershell
docker compose up -d
```

### Troubleshooting

| Triệu chứng | Nguyên nhân & Cách xử lý |
|---|---|
| `lineage-viewer` báo `Could not locate dbt manifest.json` | Chưa chạy `dbt docs generate` hoặc chưa chạy lượt Airflow nào. Chạy `docker compose exec -T dbt dbt docs generate` rồi bấm **Reload** trên giao diện `http://localhost:8082`. |
| Grafana báo `No data` ở các panel SQL Server / Row Counts | Chưa restore DB hoặc chưa chạy `dbt build`. Chạy lại Bước 2 và Bước 3, chờ tối đa 15 giây (chu kỳ scrape Prometheus) rồi refresh Grafana. |
| Panel *Recent Airflow DAG Runs* trong Grafana rỗng | Chưa unpause/trigger DAG `dbt_transform` trên PostgreSQL mới. Chạy lệnh ở Bước 5 để tạo ít nhất 1 lượt chạy. |
| Prometheus target `dataops-pipeline-exporter` báo `DOWN` | Kiểm tra log container: `docker compose logs --tail=50 pipeline-exporter`. |
| Lỗi xung đột cổng `3000`, `9090`, `9108` hoặc `8082` | Kiểm tra tiến trình đang dùng cổng bằng `Get-NetTCPConnection -LocalPort 3000` (thay số cổng tương ứng) rồi dừng tiến trình xung đột hoặc đổi cổng host bên trái trong `docker-compose.yml`. |
