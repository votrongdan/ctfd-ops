# Example XSS - Helpdesk

Bài 37 yêu cầu review một thay đổi giao diện trang tra cứu ticket. Người chơi đọc đoạn JavaScript được đề xuất và chọn cách hiển thị mã ticket dưới dạng văn bản.

## Chơi trên CTFd

1. Khởi tạo instance và mở trang **Ticket Status**. Có thể nhập mã như `TKT-015` rồi chọn **Check** để xem mã đang tra cứu.
2. Chọn **Review the ticket renderer** để mở `/support`. Chỉ ra dòng ghi dữ liệu vào trang và chọn câu lệnh thay thế phù hợp.
3. Chọn **Submit review**. Khi cả hai lựa chọn đúng, biểu mẫu hiển thị flag của instance để nộp lên CTFd.

## Kiểm tra vận hành

Image `example-xss-helpdesk` phục vụ HTTP ở cổng 80. Trang chủ đọc tham số `ticket_id`. Flask chấm hai trường `line` và `fix` ngay khi nhận `POST /support`. Có thể kiểm tra bằng cách chọn một đáp án sai rồi sửa lại trên cùng instance. Đáp án sai đưa ra gợi ý, đáp án đúng hiển thị flag. HTTP 503 sau một review đúng cho biết instance thiếu biến `FLAG`.

[Manifest](challenge.yml) · [Lời giải](solution/WRITEUP.md) · [Kiểm thử biểu mẫu](tests/test_ticket_review.py)
