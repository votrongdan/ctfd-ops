# Example SSTI - Signature Gen

Bài 36 mô phỏng việc trộn các trường có tên vào chữ ký email. Mục tiêu là tìm trường xác minh cũ và nộp giá trị trường đó trong instance của mình.

## Chơi trên CTFd

1. Khởi tạo instance và mở liên kết Whale đến trang **Corporate Signature Generator**.
2. Nhập `Xin chào {{ display_name }}` vào **Your signature** và chọn **Preview**. Bản xem trước sẽ hiển thị `Xin chào Guest`.
3. Dùng gợi ý của biểu mẫu để tìm trường xác minh. Nộp giá trị hiện ra trong bản xem trước lên CTFd trước khi hủy instance.

## Kiểm tra vận hành

Image `example-ssti-signature` phục vụ HTTP ở cổng 80. `GET /` hiển thị biểu mẫu, còn `POST /` nhận trường `signature_text`. Ứng dụng thay thế các trường đã biết một lần rồi hiển thị kết quả dưới dạng văn bản. Whale cấp giá trị trường xác minh qua biến `FLAG`. Nếu biến này trống, yêu cầu xem trường xác minh trả HTTP 503.

[Manifest](challenge.yml) · [Lời giải](solution/WRITEUP.md) · [Kiểm thử bản xem trước](tests/test_signature.py)
