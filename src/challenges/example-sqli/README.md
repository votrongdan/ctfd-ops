# Example SQLi - Hospital

Bài 35 là danh bạ bệnh nhân dùng dữ liệu mẫu. Khởi tạo instance trên CTFd và mở liên kết Whale cấp. Tại trang **Patient Search**, nhập tên bệnh nhân rồi chọn **Search** để xem tên và chẩn đoán trong kết quả.

## Kiểm tra vận hành

Image `example-sqli-hospital` phục vụ HTTP ở cổng 80. Gunicorn dùng `--preload` để khởi tạo SQLite tại `/tmp/challenge.db` một lần trước khi tạo bốn worker. Whale truyền `FLAG` của instance khi khởi động.

Trên instance mới, `GET /` phải mở được biểu mẫu. Tìm `John Doe` để kiểm tra đường đọc SQLite. Biểu mẫu gửi `POST /` với trường `patient_name`. Kết quả mong đợi có dòng **John Doe** với chẩn đoán **Flu**.

[Manifest](challenge.yml) · [Cấu hình khởi động](Dockerfile)
