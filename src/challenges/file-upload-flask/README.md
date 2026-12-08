# Template Flask cho challenge tải tệp

Bài mô phỏng va chạm tên tệp trong một kho tài liệu. Khi có hai tài liệu cùng tên, bản mới thay bản cũ. Bản xem trước dùng nội dung của tài liệu `layout.txt` để chọn trạng thái nháp hoặc đã duyệt.

## Chơi trên CTFd

Khởi chạy instance từ trang challenge, mở địa chỉ Whale cấp và đọc gợi ý dưới biểu mẫu. Sau khi tải tệp, mở **Open document preview** để xem trạng thái. Khi được duyệt, bản xem trước hiển thị flag của instance. Chi tiết cho người vận hành nằm trong [lời giải](solution/WRITEUP.md).

## Vận hành

Dockerfile tạo `/app/uploads` cho user `nobody` khi build từ Git. Hai worker dùng chung thư mục này trong từng instance. Các lần upload được ghi vào tệp tạm trước khi thay thế tài liệu. Flask chỉ đọc mã HTML từ `src/templates/`.

Biểu mẫu gửi trường `file` tới `POST /`. Máy chủ nhận tên tệp tối đa 120 ký tự và 255 byte UTF-8, bắt đầu bằng chữ, số hoặc dấu gạch dưới và có thể chứa khoảng trắng, dấu chấm hoặc gạch ngang. Giới hạn toàn bộ request là 2 MiB. `GET /preview` trả văn bản thuần. Whale cấp biến `FLAG` khi instance khởi động.

## Chạy thử trên máy cá nhân

Từ thư mục chứa README này, build một image thử và chạy với flag cục bộ.

```sh
docker build -t template-upload-flask:local .
docker run --rm -p 127.0.0.1:8080:80 -e 'FLAG=flag{local_demo}' template-upload-flask:local
```

Mở [trang tải tài liệu](http://127.0.0.1:8080/) và chọn **Open document preview**. Một container mới hiển thị `Draft`. Khi kiểm tra trên CTFd sau khi cập nhật image, hãy mở instance mới để nhận bản vừa triển khai.
