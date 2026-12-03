# Part 3 · Điều phối dbt bằng Apache Airflow

Ở Part 1 bạn đã tạo 13 model. Part 2 thêm các phép kiểm tra trên dữ liệu. Trong Part 3, **một lần chạy DAG** sẽ cài package, tạo đủ ba tầng theo thứ tự rồi kiểm tra kết quả. SQL Server giữ dữ liệu nghiệp vụ. PostgreSQL giữ lịch sử chạy của Airflow. Người học có thể nhìn cùng một lần chạy từ ba nơi: bảng Gold trong SQL Server, log của từng task và hộp thư lỗi.

## Chạy hệ thống từ đầu

Mở repo trong VS Code, chọn **Terminal → New Terminal → PowerShell**. Dùng Docker Desktop ở chế độ Linux containers và Docker Compose v2.17 trở lên (build dùng `additional_contexts`). Internet cần cho lần build đầu và tác vụ `dbt deps`.

1. Kiểm tra đang ở thư mục gốc. Chạy từng dòng và dừng ở dòng đầu tiên có lỗi.

   ```powershell
   Test-Path .\docker-compose.yml
   docker version
   docker compose version
   docker compose config --quiet
   ```

   Kỳ vọng lần lượt thấy `True`, phiên bản Client và Server, phiên bản Compose, rồi lệnh cuối thoát 0. Gõ `$LASTEXITCODE` ngay sau một lệnh Docker để xem mã trả về.

2. Khởi động tầng dữ liệu và khôi phục bản sao AdventureWorks. Nếu vừa làm Part 1/2, có thể chạy lại bước này với volume hiện có.

   ```powershell
   docker compose up -d --build sqlserver dbt
   docker compose exec -T sqlserver bash /tmp/restore_db.sh
   docker compose exec -T dbt dbt debug
   ```

   Lần đầu script in `RESTORE DATABASE successfully processed ...`. Khi database đã có, script có thể kết thúc với ít output. `dbt debug` phải báo `All checks passed!`. Nếu lỗi login, kiểm tra kết quả restore trước khi bật DAG.

3. Bật bộ điều phối và hộp thư. Webserver thực hiện migration cho metadata, tạo tài khoản lab và nhận HTTP request. Scheduler dùng LocalExecutor để chạy task ngay trong container scheduler.

   ```powershell
   docker compose up -d --build airflow-webserver airflow-scheduler
   docker compose ps
   docker compose exec -T airflow-scheduler airflow dags list-import-errors
   docker compose exec -T airflow-scheduler airflow dags list
   ```

   Kỳ vọng có 6 service đang chạy, webserver và postgres báo `healthy`, danh sách lỗi import báo `No data found`, danh sách DAG có `dbt_transform`. Scheduler cần một lúc để đọc DAG sau khi khởi động. Nếu thiếu DAG, xem `docker compose logs --tail=50 airflow-scheduler`.

4. Mở [Airflow](http://localhost:8080), đăng nhập `admin` / `admin` trên lab mới. Từ **DAGs**, bấm tên **dbt_transform**. Tab **Graph** hiển thị quan hệ phụ thuộc. Tab **Grid** có một cột cho mỗi lần chạy. Bấm ô giao giữa task và lần chạy, rồi mở **Logs** để đọc kết quả dbt. Hộp thư [Mailpit](http://localhost:8025) sẽ dùng ở yêu cầu 6.

5. Bật lịch bằng lệnh dưới. Với metadata mới và `catchup=False`, scheduler có thể tạo ngay lượt gần nhất đã đến hạn. Đợi trạng thái kết thúc trước khi chạy các lệnh dbt thủ công cùng ghi vào database này.

   ```powershell
   docker compose exec -T airflow-scheduler airflow dags unpause dbt_transform
   docker compose exec -T airflow-scheduler airflow dags list-runs -d dbt_transform
   ```

   Kỳ vọng `is_paused=False`. Nếu muốn chạy ngay một lượt bình thường, bấm **Trigger DAG** ở góc phải, giữ `demo_quality_failure` tắt, xác nhận **Trigger**. Theo dõi cùng **Run ID** cho tới `success` hoặc `failed`. Lệnh trigger trả về `queued` chỉ xác nhận yêu cầu đã được xếp hàng.

## Requirements trong đề

1. **Create a DAG that runs DBT models in correct order**
2. **Implement proper task dependencies**
3. **Configure scheduling (daily or hourly)**
4. **Add error handling and retry logic**
5. **Include data quality checks in the pipeline**
6. **Send notifications on failure**

### 1. **Create a DAG that runs DBT models in correct order**

**Đã sửa** [airflow/dags/dbt_dag.py](#dag) để chạy năm lệnh riêng. [airflow/Dockerfile](#image) cung cấp dbt 1.8.7 và driver SQL Server. [docker-compose.yml](#compose) kết nối scheduler tới SQL Server và gắn thư mục model, test của repo. dbt dùng các lệnh `ref()` của Part 1 để sắp thứ tự model bên trong từng tầng. [Toàn bộ SQL và lineage Part 1](PART1_DATA_MODELS.md).

**Thực hành.** Sau bước 5, mở **Grid**, chọn một lượt bình thường. Mở lần lượt **Logs** của `run_bronze`, `run_silver`, `run_gold`. Tìm dòng cuối có `PASS=`. Sau đó đọc lại bảng Gold từ service dbt.

```powershell
docker compose exec -T dbt python scripts/inspect_requirement.py P1-G1
```

**Kỳ vọng.** Bronze có `PASS=7` (7 view), Silver có `PASS=3` (3 bảng), Gold có `PASS=3` (3 bảng). Truy vấn SQL của P1-G1 liệt kê `gld_customer_metrics`, `gld_product_performance`, `gld_sales_summary`. Đây là các bảng vừa được DAG tạo trong schema `gold`.

### 2. **Implement proper task dependencies**

**Đã sửa** chuỗi `deps >> bronze >> silver >> gold >> quality` trong [DAG](#dag). Mỗi dấu `>>` tạo một quan hệ cha–con. Ví dụ, Silver cần bảng Bronze và chỉ bắt đầu sau khi task Bronze thành công. Quy tắc mặc định của Airflow là `all_success`.

```powershell
docker compose exec -T airflow-scheduler airflow tasks list dbt_transform --tree
docker compose exec -T airflow-scheduler airflow dags list-runs -d dbt_transform
```

**Kỳ vọng.** Cây lệnh và tab **Graph** đều có cùng năm task. Mức thụt vào biểu thị task phải chờ task phía trên.

```text
dbt_deps
  run_bronze
    run_silver
      run_gold
        dbt_test
```

Để kiểm tra thực thi, chép Run ID thành công từ lệnh thứ hai vào biến dưới, thay toàn bộ nội dung trong dấu nháy. Đọc cột `start_date` và `end_date` của từng task.

```powershell
$runId = 'DAN_RUN_ID_VAO_DAY'
docker compose exec -T airflow-scheduler airflow tasks states-for-dag-run dbt_transform $runId
```

Kỳ vọng đủ 5 dòng `success`; thời điểm bắt đầu của task con bằng hoặc sau thời điểm kết thúc task cha. Nếu một task cha hết retry mà vẫn lỗi, các task sau có thể hiện `upstream_failed` và có 0 lượt thực thi.

### 3. **Configure scheduling (daily or hourly)**

**Đã sửa** lịch cron `0 0 * * *`, ngày bắt đầu UTC, `catchup=False` và `max_active_runs=1` trong [DAG](#dag). Hệ thống chạy hằng ngày lúc **00:00 UTC**, tức **07:00 tại Việt Nam**. Mỗi kỳ kéo dài một ngày. Airflow lên lịch sau khi kỳ kết thúc. Nếu thấy ngày logic hôm qua ở lượt chạy hôm nay, đó là ngày đầu kỳ. Khi vừa bật máy, lượt đã đến hạn có thể bắt đầu muộn.

```powershell
docker compose exec -T airflow-scheduler airflow dags next-execution dbt_transform -n 2
docker compose exec -T airflow-scheduler airflow dags list-runs -d dbt_transform
```

**Kỳ vọng.** Hai mốc logic cách nhau 24 giờ và có đuôi `T00:00:00+00:00`. Tìm Run ID bắt đầu bằng `scheduled__` trong danh sách hoặc chọn **Run Type = scheduled** ở giao diện. `catchup=False` bỏ qua các kỳ cũ khi bật DAG lần đầu. `max_active_runs=1` cho lượt sau chờ trong lúc lượt trước còn ghi các bảng của lab.

### 4. **Add error handling and retry logic**

**Đã sửa** các thuộc tính `retries=1`, `retry_delay=1 phút`, `execution_timeout=30 phút` và lệnh shell `set -e` trong [DAG](#dag). Khi dbt trả mã lỗi, Airflow ghi trạng thái lỗi của lần thử. Scheduler chờ ít nhất một phút trước khi thử lại. Một task có tối đa hai lần thử tự động trong một lượt mới.

**Thực hành.** Đợi lượt bình thường kết thúc. Bấm **Trigger DAG**, bật **demo_quality_failure**, rồi bấm **Trigger**. Ghi lại Run ID của lượt này. Năm task bắt đầu như bình thường. Trong `dbt_test`, sau các test thật, dbt tạo bảng QA riêng từ 12 dòng mẫu của Part 2 và chạy các test cố ý chứa vi phạm. Có thể xem trực tiếp định nghĩa [dữ liệu QA](dbt/models/qa/qa_part2_invalid_rows.sql) và [9 test QA](dbt/models/qa/schema.yml).

**Kỳ vọng.** Grid/log của `dbt_test` chuyển từ `running` sang `up_for_retry`, rồi `running` và `failed`. Nếu bỏ lỡ trạng thái chờ, chọn **Attempt 1** và **Attempt 2** trong Logs. Mỗi lần có bản tóm tắt QA `PASS=1 WARN=0 ERROR=9 SKIP=0 TOTAL=10` (1 model và 9 test lỗi). Bốn task trước vẫn `success`. Lần chạy QA này phải kết thúc `failed`. Đối với lỗi thực tế, đọc lỗi dbt đầu tiên trong Logs, sửa nguyên nhân rồi chọn đúng task và đúng lượt trong Grid → **Clear** để chạy lại. Với bài QA cố ý, tạo lượt mới và tắt tham số để về dữ liệu bình thường.

### 5. **Include data quality checks in the pipeline**

**Đã sửa** task cuối `dbt_test` trong [DAG](#dag) để chạy toàn bộ test đang bật trên các model vừa tạo. [Compose](#compose) gắn cả thư mục `dbt/tests` và `dbt/models`. Part 2 đã cung cấp các khai báo YAML, generic test và singular test; từng định nghĩa có trong [phụ lục code Part 2](PART2_AUTOMATED_TESTING.md).

**Thực hành.** Trong một lượt bình thường, mở log của **dbt_test**, tìm tên `not_null` và `assert_gold_revenue_reconciles`, rồi đọc dòng tổng kết. Khi DAG hoàn tất, chạy độc lập đúng một test đối soát để xem cách thu hẹp phạm vi nếu có lỗi.

```powershell
docker compose exec -T dbt dbt deps
docker compose exec -T dbt dbt test --select assert_gold_revenue_reconciles
```

**Kỳ vọng.** Log Airflow có `PASS=125 WARN=0 ERROR=0 SKIP=0 TOTAL=125`; lệnh chọn riêng có `PASS=1`. Test đối soát cộng doanh thu các đơn đã giao ở Silver rồi so với từng mart Gold. Nếu chênh lệch vượt 0,01 thì câu SELECT trả dòng vi phạm. Có thể đọc [toàn bộ SQL của phép đối soát](dbt/tests/assert_gold_revenue_reconciles.sql).

Độ trễ nguồn là phép đo riêng trong Part 2. Snapshot AdventureWorks2014 có 7 nguồn lịch sử vượt ngưỡng 48 giờ. DAG dùng các test dữ liệu làm điều kiện thành công. Muốn kiểm tra tuổi nguồn, chạy `docker compose exec -T dbt dbt source freshness`; kết quả mong đợi trên snapshot là 7 `ERROR STALE` và mã thoát 1. [Ngưỡng và bằng chứng freshness](PART2_AUTOMATED_TESTING.md#req-p2-f2).

### 6. **Send notifications on failure**

**Đã sửa** `email_on_failure=True`, `email_on_retry=False` và người nhận `dataops@lab.test` trong [DAG](#dag). [Compose](#compose) cấu hình SMTP nội bộ `mailpit:1025`, người gửi `airflow@lab.test` và trang đọc thư tại cổng 8025 của máy đang làm lab.

**Thực hành.** Dùng chính lượt QA ở yêu cầu 4. Mở [hộp thư Mailpit](http://localhost:8025) trước lúc task thử lại. Sau khi task hết retry, tải lại trang, chọn thư có tên `dbt_transform.dbt_test`. Đối chiếu Run ID hoặc thời điểm và task với log lần thử cuối. Để đọc danh sách bằng PowerShell:

```powershell
(Invoke-RestMethod 'http://localhost:8025/api/v1/messages').messages |
    Select-Object Created, Subject, To
```

**Kỳ vọng.** Có một thư mới tới `dataops@lab.test` cho task thất bại cuối cùng của lượt QA. Thử lại tự động không phát thêm thư. Hộp thư có thể chứa cảnh báo từ những lần chạy trước nên hãy đối chiếu tên task và đúng lượt. Mở nội dung thư để xem lỗi, task và liên kết log.

## Bằng chứng, file đã chỉnh và cách tự so sánh

Bản ghi thực hành chứa trạng thái task, số lần thử, thời gian, log tổng kết dbt và thư tương ứng. [Kết quả chạy trên Docker Desktop](docs/evidence/part3_validation.json).

| Run ID quan sát ngày 02/12/2026 | Kết quả trên Docker Desktop |
|---|---|
| `scheduled__2026-12-01T00:00:00+00:00` | Lượt theo lịch kết thúc `success`. Tạo 7/3/3 model theo thứ tự và 125/125 test đạt. |
| `part3_verify_qa` | Bốn task đầu thành công. Cả hai lần chạy task cuối đều bắt 9 vi phạm. Lượt chạy `failed`; có một thư Mailpit chứa đúng Run ID này. |
| `part3_after_qa` | Trigger lại với tham số mặc định, cả 5 task thành công. |

Ở lần dựng đầu tiên trên máy Windows này, scheduler gặp lỗi quyền ghi file log dùng chung với service dbt. Lỗi đã chặn các task con với trạng thái `upstream_failed`. Dockerfile hiện cấp cho scheduler thư mục dbt riêng. Sau khi sửa, mình chạy lại các task của lượt theo lịch nên bộ đếm tích lũy của `dbt_deps` ở lượt đó là 3. Lượt mới `part3_after_qa` cho thấy hành vi từ đầu trên cấu hình cuối.

Mình cũng chạy lại `verify_part2.py` trên cùng SQL Server trong bản sao tạm của project dbt. Cả 22 lệnh kiểm tra của Part 1–2 hoàn tất. Có đủ 13 model và 125 cột có mô tả, 125 test dữ liệu thật đạt, 9 test QA bắt lỗi và cả 7 nguồn lịch sử báo quá hạn. Số liệu lần chạy này nằm ở mục `part1_part2_regression` trong JSON bên trên.

| File | Thay đổi và mục đích |
|---|---|
| `airflow/dags/dbt_dag.py` | Thay DAG mẫu bằng pipeline 5 task, lịch ngày, retry, QA tùy chọn và email. |
| `airflow/Dockerfile` | Dùng Airflow 2.10.5 (Python 3.11, ODBC 18), cài git và dbt từ phiên bản đã khóa tại `dbt/requirements.txt` trong môi trường Python riêng. Tạo thư mục ghi riêng cho dbt của scheduler. |
| `docker-compose.yml` | Dùng chung image cho webserver và scheduler, chờ metadata sẵn sàng, gắn model và test, cấu hình SMTP và Mailpit. |
| `1. README.md`, `2. HANDS_ON_LAB_GUIDE.md` | Chỉ đường từ ví dụ DAG mẫu đến bài đang chạy và thông tin đăng nhập tương ứng. |
| `docs/practice/system_start.md`, `docs/practice/part1_walkthrough.md`, `docs/practice/part2_walkthrough.md` | Chuyển bài thực hành và kiểm tra exit code sang PowerShell, sửa cách truyền biến QA và đường dẫn khởi động. |
| `PART1_DATA_MODELS.md`, `PART2_AUTOMATED_TESTING.md`, `docs/evidence/code_inventory.json` | Sinh lại hai hướng dẫn và dấu vết code từ template bằng script sẵn có `dbt/scripts/build_practice_guides.py`. |
| `PART3_AIRFLOW_ORCHESTRATION.md`, `docs/evidence/part3_validation.json` | Bài thực hành theo 6 dòng Requirements và kết quả đo trên lab. |

Để thấy từng dòng triển khai thay đổi so với mốc cuối Part 2, chạy trong thư mục gốc:

```powershell
git diff 5703e6a -- airflow/dags/dbt_dag.py airflow/Dockerfile docker-compose.yml
```

Thư mục model và test được gắn trực tiếp, nên sửa SQL/YAML ở đó có hiệu lực ở lần chạy kế tiếp. Nếu sửa profile, danh sách package, lockfile hoặc thư viện Python, chạy lại bước build Airflow. Mỗi container có thư mục dbt ghi được riêng. Đọc log của lần chạy DAG ở Airflow; `dbt/target` phía máy Windows thuộc service dbt khi bạn chạy lệnh thủ công.

## Dừng lab

Đợi lượt đang chạy kết thúc, rồi dừng lịch và các service. Volume giữ database và metadata.

```powershell
docker compose exec -T airflow-scheduler airflow dags pause dbt_transform
docker compose stop
```

Lần sau chạy `docker compose up -d`, đợi webserver sẵn sàng, rồi dùng lệnh `unpause` ở bước 5. Nếu chỉ học Part 1/2, bật riêng `sqlserver dbt` theo hai hướng dẫn tương ứng.

## Phụ lục code triển khai Part 3

Ba file dưới đây là toàn bộ code triển khai mới hoặc đã sửa cho sáu yêu cầu. Bấm đường dẫn trong từng yêu cầu để xem khối tương ứng. Codex hỗ trợ triển khai và chạy lab; người thực hành có thể đối chiếu từng kết quả bằng Run ID trên máy của mình.


<a id="dag"></a>

### [airflow/dags/dbt_dag.py](airflow/dags/dbt_dag.py)

```python
from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.models.param import Param
from airflow.operators.bash import BashOperator


with DAG(
    dag_id="dbt_transform",
    description="Build AdventureWorks layers and verify the resulting data",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    schedule="0 0 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "airflow",
        "retries": 1,
        "retry_delay": timedelta(minutes=1),
        "execution_timeout": timedelta(minutes=30),
        "email": ["dataops@lab.test"],
        "email_on_retry": False,
        "email_on_failure": True,
    },
    params={
        "demo_quality_failure": Param(
            False, type="boolean", description="Run the Part 2 invalid-row fixture"
        )
    },
    doc_md="""
### AdventureWorks2014
Daily at 00:00 UTC. The scheduler installs dbt packages, builds Bronze, Silver
and Gold in order, then runs the project's data tests. Open a task's Log to see
the dbt summary. After a final failure, inspect the local Mailpit inbox on port 8025.
Enable demo_quality_failure on a manual run to exercise the isolated QA fixture.
""",
    tags=["dbt", "sqlserver"],
) as dag:

    def dbt_task(task_id, command):
        return BashOperator(
            task_id=task_id,
            cwd="/opt/airflow/dbt",
            bash_command=command,
            do_xcom_push=False,
        )

    deps = dbt_task("dbt_deps", "dbt deps")
    bronze = dbt_task("run_bronze", "dbt run --select path:models/bronze")
    silver = dbt_task("run_silver", "dbt run --select path:models/silver")
    gold = dbt_task("run_gold", "dbt run --select path:models/gold")
    quality = dbt_task(
        "dbt_test",
        """set -e
dbt test
{% if params.demo_quality_failure %}
dbt build --select qa_part2_invalid_rows --vars '{enable_part2_test_lab: true}'
{% endif %}""",
    )

    deps >> bronze >> silver >> gold >> quality
```

<a id="image"></a>

### [airflow/Dockerfile](airflow/Dockerfile)

```dockerfile
FROM apache/airflow:2.10.5-python3.11
USER root
# The official image already registers ODBC Driver 18 for SQL Server.
RUN apt-get update -o Dir::Etc::sourcelist=sources.list.d/debian.sources -o Dir::Etc::sourceparts=- \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
# Isolate dbt's dependencies from the Airflow installation.
COPY --from=dbt_project requirements.txt /tmp/dbt-requirements.txt
RUN python -m venv /opt/dbt-venv \
    && /opt/dbt-venv/bin/pip install --no-cache-dir -r /tmp/dbt-requirements.txt \
    && ln -s /opt/dbt-venv/bin/dbt /usr/local/bin/dbt
# Private writable workspace for dbt packages, artifacts and its log.
RUN install -d -o airflow -g root /opt/airflow/dbt
COPY --from=dbt_project --chown=airflow:root dbt_project.yml profiles.yml packages.yml package-lock.yml /opt/airflow/dbt/
USER airflow
ENV DBT_PROFILES_DIR=/opt/airflow/dbt
```

<a id="compose"></a>

### [docker-compose.yml](docker-compose.yml)

```yaml
x-airflow: &airflow
  image: dataops-lab-airflow:2.10.5
  environment: &airflow-env
    AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://airflow:airflow@postgres/airflow
    AIRFLOW__CORE__EXECUTOR: LocalExecutor
    AIRFLOW__CORE__LOAD_EXAMPLES: 'false'
    AIRFLOW__CORE__FERNET_KEY: 46BKJoQYlPPOexq0OhDZnIlNepKFf87WFwLbfzqDDho=
    AIRFLOW__WEBSERVER__SECRET_KEY: dataops-local-lab
    AIRFLOW__WEBSERVER__WORKERS: '2'
    AIRFLOW__SMTP__SMTP_HOST: mailpit
    AIRFLOW__SMTP__SMTP_PORT: '1025'
    AIRFLOW__SMTP__SMTP_STARTTLS: 'false'
    AIRFLOW__SMTP__SMTP_MAIL_FROM: airflow@lab.test
  volumes:
    - ./airflow/dags:/opt/airflow/dags:ro
    - ./airflow/logs:/opt/airflow/logs
    - ./dbt/models:/opt/airflow/dbt/models:ro
    - ./dbt/tests:/opt/airflow/dbt/tests:ro
  networks:
    - dbt_airflow_network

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

  mailpit:
    image: axllent/mailpit:v1.27.4
    ports:
      - "127.0.0.1:8025:8025"
    networks:
      - dbt_airflow_network

  airflow-webserver:
    <<: *airflow
    build:
      context: ./airflow
      additional_contexts:
        dbt_project: ./dbt
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      <<: *airflow-env
      _AIRFLOW_DB_MIGRATE: 'true'
      _AIRFLOW_WWW_USER_CREATE: 'true'
      _AIRFLOW_WWW_USER_USERNAME: admin
      _AIRFLOW_WWW_USER_PASSWORD: admin
    ports:
      - "127.0.0.1:8080:8080"
    command: webserver
    healthcheck:
      test: ["CMD", "curl", "--fail", "http://localhost:8080/health"]
      interval: 10s
      timeout: 5s
      retries: 12
      start_period: 60s

  airflow-scheduler:
    <<: *airflow
    pull_policy: never
    depends_on:
      airflow-webserver:
        condition: service_healthy
      mailpit:
        condition: service_started
    command: scheduler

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
