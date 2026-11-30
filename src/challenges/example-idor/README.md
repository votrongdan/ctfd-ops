# Example IDOR - Bank

Bài 34 có giao diện ngân hàng mô phỏng. Sau khi khởi tạo instance trong CTFd, mở liên kết HTTP do Whale cấp. Trang **Welcome to Secure Bank** ở `/` liệt kê các tài khoản của người dùng mẫu. Chọn một liên kết trong danh sách để mở **Account Details**, rồi chọn **Back to Dashboard** để quay lại.

## Kiểm tra vận hành

Image `example-idor-bank` phục vụ HTTP ở cổng 80. Gunicorn dùng `--preload` để khởi tạo SQLite tại `/tmp/bank.db` một lần trước khi tạo bốn worker. Whale truyền `FLAG` của instance khi khởi động.

Để kiểm tra bản cập nhật, dùng một instance mới. Xác nhận trang chủ hiển thị danh sách và một tài khoản trong danh sách mở được trang chi tiết với HTTP 200. Hai bước này kiểm tra cả việc khởi động ứng dụng và đọc dữ liệu SQLite.

[Manifest](challenge.yml) · [Cấu hình khởi động](Dockerfile) · [Phân tích quyền truy cập](solution/WRITEUP.md)
