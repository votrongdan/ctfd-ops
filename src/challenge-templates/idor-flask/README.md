# Template cho challenge IDOR

## 1. Mục đích
Template mô phỏng lỗ hổng Insecure Direct Object Reference (IDOR) - Broken Access Control. Người dùng có thể truy cập tài nguyên của người khác chỉ bằng cách thay đổi identifier (ở đây là tham số `id`).

## 2. Lỗ hổng
Lỗ hổng nằm ở hàm `view_note` trong `app.py`. Mặc dù query DB lấy `note` dựa vào `id`, ứng dụng không kiểm tra xem `note` đó có thuộc quyền sở hữu của người dùng hiện tại (vd: `current_user_id`) hay không.
Đoạn mã:
`cursor.execute("SELECT title, content FROM notes WHERE id = ?", (note_id,))`

## 3. Cấu trúc
- `challenge.yml`: Metadata.
- `Dockerfile`: Môi trường Python.
- `src/app.py`: Logic ứng dụng và query.
- `src/templates/`: Giao diện hiển thị danh sách note và chi tiết note.
- `solution/`: Solve script và writeup.

## 4. Các file
- **`app.py`**: Điểm tạo ra lỗi authorization. 
- **`index.html`**: Liệt kê các note của current user.
- **`note.html`**: Hiển thị note detail (chứa cờ nếu là note của admin).

## 5. Ảnh hưởng của các tùy chỉnh

### Giao diện (UI)
- Có thể thay đổi màu sắc, phông chữ và văn bản trong `index.html` và `note.html`.

### Nội dung challenge
- Có thể đổi dữ liệu mẫu, chẳng hạn dùng hóa đơn hoặc hồ sơ nhân viên thay cho ghi chú.
- Trong `init_db()`, có thể tùy chỉnh các dòng `INSERT INTO`.

### Đoạn mã chứa lỗ hổng
- **Cẩn thận**: Nếu bạn thêm đoạn kiểm tra `WHERE id = ? AND user_id = ?`, lỗ hổng IDOR sẽ biến mất và bài lab không thể giải.

### Route và tham số
- Tham số `?id=X` được dùng để khai thác. Nếu đổi thành mã hash UUID ngẫu nhiên thì đây sẽ trở thành IDOR nhưng khó đoán (Insecure Object Reference nhưng không Direct đoán được), có thể yêu cầu rò rỉ ID từ nơi khác. 

### FLAG
- Đọc từ `$FLAG` ở lúc khởi tạo db và gán cho `user_id = 1` (Admin). Không thay thế bằng flag cứng.

### Triển khai

Manifest dùng image `template-idor-flask` và chuyển HTTP đến cổng 80. Khi container khởi động, Gunicorn dùng `--preload` để chạy `init_db()` một lần trước khi tạo bốn worker. Các worker mở kết nối riêng đến cùng tệp `/tmp/challenge.db` trong instance. Whale truyền `FLAG` lúc khởi động.

Để kiểm tra sau khi cập nhật image, mở instance mới qua CTFd, vào trang chủ rồi chọn một ghi chú trong danh sách. Trang chi tiết hiển thị tiêu đề đã chọn và nội dung ghi chú.
