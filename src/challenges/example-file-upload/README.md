# Example Upload - Resume

Bài 33 mô phỏng cổng nhận hồ sơ xin việc. Mục tiêu là tìm hiểu cách trang xem trước chọn bố cục của hồ sơ đã tải lên.

## Chơi trên CTFd

1. Khởi tạo instance, mở liên kết Whale cấp và chọn **Open document preview**. Trên instance mới, trang `/preview` hiển thị `Draft`.
2. Quay lại **Job Application**, đọc gợi ý dưới biểu mẫu và gửi tài liệu bằng **Submit Application**.
3. Mở lại bản xem trước. Khi trạng thái chuyển thành `Approved`, nộp flag bên dưới trạng thái lên CTFd trong lúc instance còn chạy.

## Kiểm tra vận hành

Manifest dùng image `example-upload-resume` và chuyển tiếp HTTP vào cổng 80. Biểu mẫu gửi `POST /` dạng multipart với trường `resume`. Giới hạn 2 MiB áp dụng cho toàn bộ request. Mỗi instance lưu tài liệu riêng. Khi kiểm tra, có thể tải tệp `cv.txt` lên để xác nhận biểu mẫu nhận hồ sơ và bản xem trước vẫn hiển thị `Draft`. HTTP 503 ở bước xem bản đã duyệt cho biết instance thiếu biến `FLAG`.

[Manifest](challenge.yml) · [Lời giải và cách kiểm tra bản đã duyệt](solution/WRITEUP.md)
