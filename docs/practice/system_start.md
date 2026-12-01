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
