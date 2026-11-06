# Khôi phục bản chạy trước khi chuyển sang `src/`

Mốc `backup/pre-src-layout-20261105` trỏ đến commit **`7d456cd`**. Tại mốc này, trang chủ và trang đăng nhập trả HTTP 200, ứng dụng đọc được database và nạp cả Whale, Account Provisioning lẫn Single Session. Commit chuyển thư mục là `103b60f`, trên nhánh `codex/restructure-src-docs`. Nhánh `main` tại thời điểm chuyển vẫn ở mốc cũ.

## Những gì đã được lưu trên máy demo

Thư mục `.backups/pre-src-layout-20261105/` nằm ở gốc repo, chỉ chủ sở hữu được truy cập và Git bỏ qua. Bên trong có:

- `repository.bundle`: lịch sử Git để lấy lại mã nguồn ngay cả khi mất tag hoặc không truy cập được remote.
- `database.sql`: bản xuất MariaDB trước khi chuyển; `ctfd-secret-key` và `account-provisioning-key`: bản sao hai khóa đang dùng.
- `baseline.txt`, `containers.json`, `tracked-sha256.json`: mốc Git, thông tin container/mount và checksum file trước khi chuyển.

Dữ liệu đang dùng, gồm MariaDB, Redis, log, upload và khóa cấp phát tài khoản, vẫn nằm trong `src/CTFd/.data/`. Khóa session của CTFd nằm ở `src/CTFd/.ctfd_secret_key`. Git không quản lý các file này. Backup SQL không chứa nội dung file upload; giữ cả `.data/` nếu cần khôi phục đầy đủ bản demo. Backup cục bộ không đi theo khi clone repo.

## Chỉ lấy lại mã nguồn (không dừng demo)

Chạy từ **gốc repo**. Lệnh dưới tạo một thư mục bên cạnh repo; chọn tên khác nếu tên đó đã tồn tại:

```bash
git worktree add --detach ../ctfd-before-src backup/pre-src-layout-20261105
git -C ../ctfd-before-src rev-parse --short HEAD   # 7d456cd
docker compose -p ctfd -f ../ctfd-before-src/CTFd/docker-compose.yml config --quiet
```

Nếu chỉ còn file bundle, dùng **thay cho** `git worktree add`:

```bash
git clone --branch main .backups/pre-src-layout-20261105/repository.bundle ../ctfd-before-src
git -C ../ctfd-before-src rev-parse --short HEAD   # 7d456cd
```

Cả hai cách đều để nguyên checkout và nhánh mới. Có thể xem, so sánh hoặc tạo một nhánh sửa lỗi trong bản cũ mà không tác động đến stack đang chạy.

## Chạy lại bản cũ bằng dữ liệu hiện tại

Các bước sau dành cho máy demo đã chuyển thư mục. Tạo checkout cũ như trên, xác nhận đúng `7d456cd`, kiểm tra còn đủ dung lượng cho một bản sao `.data/`, và thu hồi các instance challenge không còn cần qua **Whale → Instances**. Dùng cùng Docker Engine, Swarm, project name `ctfd` và các image đã có trên máy. Chỉ chạy một trong hai checkout tại một thời điểm vì cả hai dùng cùng cổng.

Từ **gốc repo mới**, chạy cả khối. Đoạn này dừng nếu checkout đích không đúng hoặc đã có dữ liệu; không sao chép file MariaDB trong lúc database còn chạy:

```bash
(
  set -eu
  old=../ctfd-before-src
  test "$(git -C "$old" rev-parse HEAD)" = '7d456cdf8a61d3b9e1c14ca36d4f5119806e97e3'
  test ! -e "$old/CTFd/.data" && test ! -e "$old/CTFd/.ctfd_secret_key" || exit 1
  docker compose -p ctfd -f src/CTFd/docker-compose.yml stop
  sudo cp -a src/CTFd/.data src/CTFd/.ctfd_secret_key "$old/CTFd/"
  if [ -f src/CTFd/.env ]; then sudo cp -a src/CTFd/.env "$old/CTFd/"; fi
  docker compose -p ctfd -f "$old/CTFd/docker-compose.yml" up -d --no-build --pull never --force-recreate
)
```

`sudo cp -a` giữ owner, quyền và ACL cho dữ liệu MariaDB cũng như khóa session. Các file cấu hình được Git quản lý đã có sẵn trong checkout cũ. Nếu bạn đã thay đổi cấu hình cục bộ sau mốc backup, đối chiếu chúng trước khi khởi động.

Kiểm tra dịch vụ và trang đăng nhập sau khi Gunicorn sẵn sàng:

```bash
docker compose -p ctfd -f ../ctfd-before-src/CTFd/docker-compose.yml ps -a
curl -fsS -o /dev/null -w 'login HTTP %{http_code}\n' http://localhost/login
```

Nếu bước sao chép hoặc khởi động không thành công, dữ liệu gốc vẫn nằm nguyên ở `src/CTFd/`. Để chạy lại bản mới với **dữ liệu tại lúc dừng nó**:

```bash
docker compose -p ctfd -f ../ctfd-before-src/CTFd/docker-compose.yml stop
docker compose -p ctfd -f src/CTFd/docker-compose.yml up -d --no-build --pull never --force-recreate
```

Hai checkout có bản dữ liệu riêng kể từ lúc sao chép. Nếu cần giữ thay đổi phát sinh trong bản cũ, sao lưu dữ liệu đó trước khi quay lại bản mới. Nếu cần dựng trên máy khác, dùng [hướng dẫn cài đặt](installation.md) để chuẩn bị image, Swarm và cấu hình máy đó.

`git revert` có thể tạo commit đảo ngược phần tài liệu hoặc cấu trúc trong lịch sử Git. Nó không hoàn tác dữ liệu bị ignore và không đổi đường dẫn bind mount của Docker. Với bản demo đang chạy, cách dùng checkout riêng ở trên giữ cả hai phiên bản để có thể đổi lại.
