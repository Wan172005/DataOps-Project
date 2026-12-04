# Runbook triển khai dbt trên GitHub Actions

## Chọn môi trường

| Nhánh | GitHub Environment | dbt target | Schema đầu ra |
|---|---|---|---|
| `develop` | `dev` | `dev` | `bronze`, `silver`, `gold` |
| `main` | `prod` | `prod` | `prod_bronze`, `prod_silver`, `prod_gold` |

Runner dựng SQL Server và restore snapshot AdventureWorks2014 cho mỗi job. Database của job kết thúc cùng runner. Artifact trên GitHub giữ log, kết quả dbt và tài liệu. Quy trình rollback dựng lại một release code đã chạy thành công trong lab. [GitHub-hosted runner](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners).

## Triển khai và tìm bằng chứng

1. Mở PR vào `develop` hoặc `main`, đặt tiêu đề như `feat(dbt): update sales metrics`. Vào **Checks**, xem **Validate pull request**, **Python and SQL lint** và hai job **dbt integration**. Chờ các job đạt trước khi merge.
2. Khi merge, mở **Actions → dbt Deployment**. Chọn lượt có đúng branch, commit và môi trường. Một merge tạo push event vào nhánh đích. Push trực tiếp vào nhánh đích cũng kích hoạt workflow.
3. Mở job **Deploy dev** hoặc **Deploy prod**. Trong bước **Validate, deploy and check Gold**, tìm output compile, `PASS=13` của `dbt run`, `PASS=125` của `dbt test` và `Health check passed`.
4. Quay về **Summary** và tải artifact `deployment-dev-1` hoặc `deployment-prod-1`. Đuôi `1` là lần thử đầu. Xem `deployment.md` để ghi Run ID, SHA và trạng thái. Trong thư mục target xem `deploy.log`, `model-results.json`, `test-results.json` và `dbt-docs/`. Khi job dừng sớm, artifact giữ phần log mà job đã ghi được.

Repo dùng môi trường GitHub tên `dev` và `prod`. Nếu repo chưa có nhánh `develop`, người quản lý repo có thể tạo từ `main` đã chứa Part 4, rồi đặt PR học tập vào `develop`.

## Chẩn đoán khi lỗi

| Bước lỗi | Xem ở đâu và kiểm tra gì |
|---|---|
| Start SQL Server and dbt | Mở log của bước build. Kiểm tra lỗi tải image/backup và log `containers.log`. |
| Restore, deps, debug | Trong `deploy.log`, kiểm tra lỗi SQL Server readiness, package hoặc driver/login. |
| Compile hoặc run | Mở dòng lỗi đầu tiên của dbt. Dựa vào tên model trong log để mở SQL ở `dbt/models/`. |
| Test | So tên test trong log với YAML ở thư mục model hoặc SQL trong `dbt/tests/`. `test-results.json` giữ status của từng test đã thực thi. |
| Quyền ghi artifact | dbt ghi file dưới `dbt/target` bằng user của container. Script dọn `run_results.json` trong container để dùng đúng quyền trên runner Linux. |
| Health check | Đối chiếu schema theo bảng trên và các dòng đếm của ba mart Gold. |
| Rollback selection | Kiểm tra Run ID thuộc lượt `push` thành công của **dbt Deployment** trên cùng nhánh. Commit phải là tổ tiên của HEAD. |

Dùng **Re-run failed jobs** khi lỗi hạ tầng tạm thời. Nếu sửa code, đưa bản sửa qua CI trước khi merge và theo dõi lượt mới.

## Theo dõi lịch sử và tỷ lệ thành công

Dùng GitHub CLI đã đăng nhập và chạy trong PowerShell. Thay `main` bằng `develop` để đọc lịch sử dev.

```powershell
gh run list --workflow dbt-deploy.yml --branch main --limit 30 --json databaseId,headSha,event,conclusion,url

$historyJson = gh run list --workflow dbt-deploy.yml --branch main --event push --status completed --limit 30 --json conclusion
if ($LASTEXITCODE -ne 0) { throw 'Không đọc được GitHub Actions history' }
$runs = $historyJson | ConvertFrom-Json
$total = @($runs | Where-Object { $_.conclusion -in @('success','failure','timed_out') }).Count
$passed = @($runs | Where-Object { $_.conclusion -eq 'success' }).Count
if ($total -gt 0) { '{0}/{1} thành công ({2:P1})' -f $passed,$total,($passed / $total) }
else { 'Chưa có lượt deploy hoàn tất trong mẫu đo.' }
```

Ví dụ, 9 lượt thành công và 1 lượt lỗi cho tỷ lệ 90%. Công thức lấy tối đa 30 lượt push đã hoàn tất và tính các trạng thái `success`, `failure`, `timed_out`. Lịch sử Actions hiển thị thêm các lượt bị hủy và các lần rollback chạy thủ công.

## Rollback một release lab

1. Trong **Actions → dbt Deployment**, chọn lượt tự động chạy thành công trên nhánh cần phục hồi. Sao chép số cuối URL `/actions/runs/<RUN_ID>`. Ghi lại SHA trong **Summary**.
2. Chọn **Run workflow**. Chọn lại đúng nhánh và đặt số đó ở `rollback_run_id`, rồi chạy. Có thể dùng PowerShell sau khi thay Run ID và nhánh.

   ```powershell
   $knownGoodRunId = 'THAY_BANG_RUN_ID'
   gh workflow run dbt-deploy.yml --ref main -f "rollback_run_id=$knownGoodRunId"
   ```

3. Mở lượt thủ công. Kỳ vọng **Select release commit** in SHA cũ, bước test và health check đạt, Summary ghi đúng `Deployed SHA` và `Rollback from run`. Tải artifact mới để đối chiếu.
4. Nếu cần thay cả code của nhánh sau sự cố, tạo PR dùng `git revert` cho commit gây lỗi. Với merge commit, xác định parent của nhánh đích trước khi dùng `git revert -m 1 <MERGE_SHA>`. Sau khi PR revert qua CI và được merge, workflow tự triển khai trạng thái code đã phục hồi.

Rollback thủ công cần một lượt push thành công trước đó trên chính nhánh đang chọn. Để học cơ chế từ đầu, có thể dùng Run ID từ lượt deploy đầu tiên thành công và xác nhận lại cùng SHA. [Code xác thực lượt rollback](../scripts/ci/select-release.sh).
