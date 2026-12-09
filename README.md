# AdventureWorks DataOps

Pipeline dùng dbt để chuyển dữ liệu AdventureWorks2014 trên SQL Server qua ba tầng Bronze, Silver và Gold. Airflow điều phối các bước xử lý và kiểm tra dữ liệu.

![Luồng dữ liệu từ AdventureWorks đến các mart Gold và quan hệ giữa Airflow, dbt và lineage viewer](docs/architecture.svg)

## Chạy pipeline lần đầu trên Windows

Mở Docker Desktop với WSL2 và Linux containers. Mở PowerShell tại thư mục chứa `docker-compose.yml`. Lần build đầu cần Internet để tải image, package và bản backup AdventureWorks.

```powershell
docker compose up -d --build sqlserver dbt
docker compose exec -T sqlserver bash /tmp/restore_db.sh
docker compose exec -T dbt dbt deps
docker compose exec -T dbt dbt debug --target dev
docker compose exec -T dbt dbt build --target dev
```

Kiểm tra `dbt debug` báo kết nối thành công và phần tổng kết của `dbt build` có `ERROR=0`. Để khởi động lịch chạy và giao diện Airflow, xem [hướng dẫn điều phối](PART3_AIRFLOW_ORCHESTRATION.md).

## Tài liệu

- [Cài đặt trên máy mới](0.%20NEW_COMPUTER_SETUP.md) và [kiểm tra từng bước khởi động](docs/practice/system_start.md).
- [Danh mục model, mức chi tiết của mỗi dòng, chỉ số và lineage](PART1_DATA_MODELS.md).
- [Tổng quan hệ thống](1.%20README.md), [monitoring và lineage](BONUS_MONITORING_AND_LINEAGE.md) và [xử lý sự cố](TROUBLESHOOTING.md).

## API của lineage viewer

Khi dịch vụ `lineage-viewer` đang chạy, mở `http://localhost:8082` để xem đồ thị. Các endpoint dưới đây trả về JSON.

| Phương thức | Đường dẫn | Kết quả |
|---|---|---|
| GET | `/health` | HTTP 200 với `{"status":"ok"}` khi web server phản hồi. |
| GET | `/api/lineage` | Trả về đồ thị đang lưu trong bộ nhớ. Dịch vụ nạp dữ liệu nếu bộ nhớ đệm trống. |
| POST | `/api/reload` | Đọc lại dữ liệu lineage và trả về đồ thị mới. Không cần request body. |

Hai endpoint lineage trả về HTTP 503 với trường `error` nếu không thể nạp đồ thị. Để kiểm tra từ PowerShell, chạy `Invoke-RestMethod http://localhost:8082/api/lineage`.
