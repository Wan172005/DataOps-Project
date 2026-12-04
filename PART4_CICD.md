# Part 4 · CI/CD cho AdventureWorks bằng GitHub Actions

CI chạy kiểm tra khi bạn mở hoặc cập nhật Pull Request. Sau khi code được merge, CD dựng SQL Server từ snapshot AdventureWorks2014, cài dbt package, chạy model và test, rồi lưu kết quả trên GitHub. `develop` dùng target `dev`, `main` dùng `prod`. Mỗi runner có một SQL Server riêng cho lượt chạy.

```text
Pull Request → kiểm tra PR + lint + compile → dbt run → dbt test → dbt Docs
Merge vào develop/main → chọn target → kiểm tra → run → test → kiểm tra Gold → lưu log
```

## Chuẩn bị và chạy lần đầu

1. Mở Docker Desktop ở chế độ Linux containers. Trong PowerShell tại thư mục gốc repo, chạy các lệnh dưới đây. Nếu Airflow đang chạy một DAG cùng database, đợi lượt đó kết thúc trước khi chạy lab thủ công.

   ```powershell
   Test-Path .\docker-compose.yml
   docker version
   docker compose up -d --build sqlserver dbt
   ```

   Hai service `sqlserver` và `dbt` phải hiện `Up` khi chạy `docker compose ps`. Lần đầu cần Internet để tải backup và image.

2. Dùng Git Bash đi kèm Git for Windows để chạy đúng script của GitHub runner. Biến MSYS giữ nguyên đường dẫn Linux truyền vào container Docker.

   ```powershell
   $env:MSYS_NO_PATHCONV = '1'
   $gitBash = 'C:\Program Files\Git\bin\bash.exe'
   & $gitBash scripts/ci/run-dbt-lab.sh dev
   & $gitBash scripts/ci/run-dbt-lab.sh prod
   ```

   Nếu Git được cài ở thư mục khác, thay đường dẫn `$gitBash`. Chạy từng target và xem kết quả trước khi chạy target tiếp theo. Mỗi target có `PASS=13` model, `PASS=125` test và ba mart có dữ liệu. File kết quả nằm trong `part4-artifacts/dev/` và `part4-artifacts/prod/`.

3. Để học CI trên GitHub, mở PR từ nhánh feature vào `main` hoặc `develop`. Xem **Checks**. Sau khi PR qua CI và được merge, xem **Actions → dbt Deployment**. Hướng dẫn dưới đây cho từng bước cụ thể. Lệnh chạy local kiểm chứng cùng phần dbt và SQL Server. Tab Actions còn kiểm chứng sự kiện PR, merge, giao diện, artifact và lịch sử.

## Requirements của đề

### A1 · **DBT model compilation workflow**

CI gọi script chạy `dbt compile` cho cả hai target, sau `dbt debug`. [Workflow CI](.github/workflows/dbt-ci.yml) · [Lệnh dbt](scripts/ci/run-dbt-lab.sh).

Trong PR vào **Checks → dbt integration (dev) → Compile, build, test and generate dbt Docs**. Tìm `Running with dbt=1.8.7` và `Found 13 models`. Bước compile kết thúc thành công và `dbt run` bắt đầu ngay sau đó.

### A2 · **DBT test execution on pull requests**

Sự kiện `pull_request` chạy `dbt test` trên database thật đã restore và các model vừa tạo. [Workflow CI](.github/workflows/dbt-ci.yml) · [Lệnh dbt](scripts/ci/run-dbt-lab.sh).

Mở PR vào `main` hoặc `develop`. Xem hai job integration. Mỗi job phải có `PASS=125 WARN=0 ERROR=0 SKIP=0 TOTAL=125`. So `test-results.json` với log để biết tên và trạng thái từng test.

### A3 · **Python code linting (flake8, black)**

Black kiểm tra định dạng và flake8 kiểm tra các lỗi Python trong `airflow/dags` và `scripts/ci`. DAG cũ được căn lại đúng Black. [Workflow CI](.github/workflows/dbt-ci.yml) · [Phiên bản tool](requirements-ci.txt) · [flake8](.flake8) · [DAG](airflow/dags/dbt_dag.py).

Mở **Python and SQL lint → Check Python with Black and flake8**. Kỳ vọng Black báo các file giữ nguyên và flake8 thoát 0. Trên nhánh thực hành, đổi thụt dòng hoặc thêm import thừa rồi đọc thông báo, sau đó sửa lại.

### A4 · **SQL linting (sqlfluff)**

SQLFluff kiểm tra thư mục model và test với T-SQL, Jinja có builtin dbt, luật chữ hoa/thường cho keyword, dòng kết thúc, DISTINCT dư với GROUP BY và hàm thay NULL nhất quán. [Workflow CI](.github/workflows/dbt-ci.yml) · [Cấu hình SQLFluff](.sqlfluff).

Mở **Python and SQL lint → Lint SQL with SQLFluff**. Kỳ vọng `All Finished!` và job xanh. Nếu lỗi, đọc mã rule kèm file và dòng. Bước compile sau đó xác nhận dbt xử lý được template với adapter thật.

### A5 · **Pull request validation (title format, file size, conflicts)**

Script kiểm tra tiêu đề Conventional Commits, giới hạn 5 MiB mỗi file mới/sửa và kiểm tra khả năng merge cùng marker xung đột. [Workflow CI](.github/workflows/dbt-ci.yml) · [Script kiểm tra PR](scripts/ci/check-pr.sh).

Mở PR với tiêu đề `feat(dbt): update sales metrics`, vào **Validate pull request**. Kỳ vọng `PR checks passed`. Thử sửa tiêu đề thành `update stuff`, xem job báo lỗi rồi trả lại tiêu đề hợp lệ để event `edited` kiểm tra lại. PR có xung đột thật hiện cảnh báo ở tab **Conversation** và GitHub có thể chưa lên lịch workflow PR cho tới khi xử lý xong.

### A6 · **Automated documentation generation**

Script gọi `dbt docs generate` sau khi test và health check đạt, rồi tải ba file lên artifact. [Lệnh sinh docs](scripts/ci/run-dbt-lab.sh) · [Tải artifact](.github/workflows/dbt-ci.yml).

Mở **Summary → Artifacts**, tải `ci-dev-1` và giải nén. Kiểm tra `dev/dbt-docs/index.html`, `manifest.json`, `catalog.json`. Chạy `python -m http.server 8081 --directory '<đường dẫn tới dev/dbt-docs>'` rồi mở `http://localhost:8081` để xem model, cột và lineage.

### B1 · **Workflow triggers automatically on merge to `develop` or `main` branches**

GitHub gửi push event cho nhánh đích sau khi merge. Workflow lắng nghe cả hai nhánh. [Trigger CD](.github/workflows/dbt-deploy.yml).

Merge một PR đã đạt trên nhánh có Part 4, mở **Actions → dbt Deployment**. Kỳ vọng lượt mới có event `push`, branch đúng và SHA của nhánh đích.

### B2 · **Automatically installs DBT dependencies (`dbt deps`)**

Script cài package từ lockfile sau khi restore nguồn. [Lệnh `dbt deps`](scripts/ci/run-dbt-lab.sh) · [Lockfile](dbt/package-lock.yml).

Mở log **Validate, deploy and check Gold**. Kỳ vọng có `Installed from version 1.1.1` cho `dbt_utils`.

### B3 · **Automatically runs DBT models (`dbt run`)**

Script chạy `dbt run --target` theo nhánh đã chọn. dbt tự sắp model theo `ref()`. [Lệnh `dbt run`](scripts/ci/run-dbt-lab.sh).

Đọc phần run trong `deploy.log`. Kỳ vọng `PASS=13 WARN=0 ERROR=0 SKIP=0 TOTAL=13`. Mở `model-results.json` để lần theo từng model.

### B4 · **Automatically executes data quality tests (`dbt test`)**

Test chạy sau khi tạo model. Script giữ mã lỗi và lưu kết quả test để chẩn đoán. [Lệnh `dbt test`](scripts/ci/run-dbt-lab.sh).

Đọc phần test trong `deploy.log`. Kỳ vọng `PASS=125`. Nếu có test lỗi, job chuyển đỏ và `test-results.json` ghi tên test vi phạm nếu dbt sinh được file đó.

### B5 · **Shows clear success/failure status in GitHub Actions**

Job giữ mã thoát từ bước dbt và hiển thị trạng thái trên GitHub Actions. [Workflow CD](.github/workflows/dbt-deploy.yml) · [Chọn release](scripts/ci/select-release.sh).

Mở **Actions → dbt Deployment → Summary**. Kỳ vọng biểu tượng xanh trên lượt đạt. Có thể nhập `abc` vào `rollback_run_id` để kiểm tra đường lỗi có kiểm soát. Bước chọn release sẽ báo lỗi và phần build không chạy.

### B6 · **Generates deployment logs**

Script ghi stdout/stderr vào `deploy.log`. Job thu thêm log container và file tổng kết. [Script ghi log](scripts/ci/run-dbt-lab.sh) · [Bước gom log](.github/workflows/dbt-deploy.yml).

Tải artifact `deployment-prod-1` hoặc `deployment-dev-1`. Xem `containers.log`, `deployment.md` và `<target>/deploy.log`; nếu lỗi xảy ra trước khi chạy script, đọc job log và những file đã được thu.

### B7 · **Environment-specific deployments (dev vs prod with different targets)**

`develop` dùng GitHub Environment và dbt target `dev`, `main` dùng `prod`. Prod dùng schema đầu ra riêng và hai luồng dbt mặc định. [Ánh xạ nhánh](.github/workflows/dbt-deploy.yml) · [Targets](dbt/profiles.yml) · [Schema model](dbt/dbt_project.yml).

So log hai job matrix của CI hoặc hai lượt deploy theo nhánh. Kỳ vọng dev truy vấn `[gold]` và prod truy vấn `[prod_gold]`; các tầng Bronze và Silver của prod cũng có tiền tố `prod_`.

### B8 · **Deployment notifications (GitHub Actions output, comments, or Slack)**

Bước `Record status and logs` ghi thông báo vào GitHub Actions Step Summary kể cả khi bước trước lỗi. [Thông báo CD](.github/workflows/dbt-deploy.yml).

Xem **Summary** của một lần deploy. Kỳ vọng có `Status`, `Ref`, `Deployed SHA`, `Workflow run` và `Rollback from run`. So `deployment.md` trong artifact với thông báo.

### B9 · **Deployment status badges in README**

README gắn badge CD cho cả `main` và `develop`. [Badge triển khai](1.%20README.md).

Mở `1. README.md` trên GitHub, bấm badge để mở workflow. Sau khi có lượt deploy thành công trên mỗi nhánh, badge tương ứng hiển thị `passing`. Trước lượt đầu, có thể hiển thị `no status`.

### B10 · **Rollback capability (manual or automated)**

`workflow_dispatch` nhận Run ID thường của deploy thành công cùng nhánh và dựng lại release tại SHA đã xác minh. [Workflow CD](.github/workflows/dbt-deploy.yml) · [Kiểm tra SHA](scripts/ci/select-release.sh) · [Runbook rollback](docs/DEPLOYMENT_RUNBOOK.md#rollback-một-release-lab).

Làm theo mục rollback của runbook. Kỳ vọng **Select release commit** in SHA cũ và Summary có `Rollback from run` trùng Run ID đã nhập. Chọn Run ID ở nhánh khác hoặc của CI phải bị từ chối.

### B11 · **Pre-deployment validation checks**

Sau khi tải package, `dbt debug` xác minh kết nối và `dbt compile` biên dịch model trước `dbt run`. [Thứ tự kiểm tra](scripts/ci/run-dbt-lab.sh).

Trong log kiểm tra `All checks passed!` xuất hiện trước bước compile và run. Nếu debug hoặc compile thất bại, `set -euo pipefail` giữ job lỗi và dừng trước khi ghi model.

### B12 · **Post-deployment health checks**

Sau `dbt test`, script Python đối chiếu toàn bộ test bật với artifact và đếm dữ liệu trên ba mart đúng schema. [Health check](scripts/ci/check-gold.py) · [Lệnh gọi](scripts/ci/run-dbt-lab.sh).

Trong log tìm `Health check passed for dev: 125 tests and 3 Gold marts` hoặc `for prod`. Trên snapshot hiện tại số dòng theo thứ tự mart ngày, khách, sản phẩm là 1124, 19820 và 504.

### C1 · **Document deployment process in README**

README chỉ rõ nhánh và quy trình xem CI/CD. [README](1.%20README.md).

Mở `1. README.md` và lần theo liên kết từ Part 4 tới quy trình triển khai, workflow và runbook.

### C2 · **Create deployment runbook**

Runbook ghi thao tác triển khai, xem log, xử lý lỗi, thống kê và phục hồi. [Runbook](docs/DEPLOYMENT_RUNBOOK.md).

Mở runbook rồi dùng bảng chẩn đoán để tìm log tương ứng với bước lỗi trong một lượt chạy.

### C3 · **Track deployment history**

GitHub lưu lịch sử theo workflow, nhánh và môi trường. Summary và artifact ghi SHA thực triển khai kể cả rollback. [Lịch sử triển khai](docs/DEPLOYMENT_RUNBOOK.md#theo-dõi-lịch-sử-và-tỷ-lệ-thành-công) · [Workflow CD](.github/workflows/dbt-deploy.yml).

Chạy `gh run list --workflow dbt-deploy.yml --branch main --limit 10` trong PowerShell. Kỳ vọng mỗi dòng có trạng thái, branch, event và Run ID. Mở từng Summary để kiểm tra SHA thực chạy.

### C4 · **Monitor deployment success rates**

Runbook tính tỷ lệ triển khai tự động thành công từ các lượt đã hoàn tất. [Công thức và lệnh thực tế](docs/DEPLOYMENT_RUNBOOK.md#theo-dõi-lịch-sử-và-tỷ-lệ-thành-công).

Chạy đoạn PowerShell mục **Theo dõi lịch sử và tỷ lệ thành công**. Kỳ vọng dạng `9/10 thành công (90%)` nếu 9 trong 10 lượt thành công. Khi mẫu đo rỗng, script in thông báo tương ứng.

### C5 · **Document rollback procedures**

Runbook chỉ cách lấy Run ID thành công, chạy lại release, kiểm tra SHA và phục hồi code nhánh bằng PR revert khi cần. [Quy trình rollback](docs/DEPLOYMENT_RUNBOOK.md#rollback-một-release-lab) · [Script kiểm tra](scripts/ci/select-release.sh).

So SHA trong Summary của lượt rollback với SHA của lượt làm mốc. Sau đó đọc trạng thái test và health check của lượt mới.

## Xem toàn bộ code đã thay đổi

Các mục trên trỏ trực tiếp đến file nguồn đầy đủ. Xem diff với nền Part 3 trên nhánh feature để biết chính xác dòng nào thay đổi.

```powershell
git diff origin/main...HEAD -- .github/workflows scripts/ci .flake8 .sqlfluff requirements-ci.txt dbt/profiles.yml dbt/dbt_project.yml airflow/dags/dbt_dag.py
```

Nếu `main` đã nhận Part 4, thay `origin/main` trong lệnh bằng `38e187e` và dùng `git diff 38e187e HEAD -- ...` với cùng danh sách đường dẫn. `.gitignore` thêm `part4-artifacts/` để các file kết quả sinh từ lab nằm ngoài commit. [Quy trình vận hành](docs/DEPLOYMENT_RUNBOOK.md).
