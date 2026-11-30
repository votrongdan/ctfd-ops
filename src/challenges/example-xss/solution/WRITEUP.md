# Example XSS – Helpdesk

Trên trang tra cứu ticket, chọn **Review the ticket renderer**. Đoạn mã được hiển thị để đọc. Dòng 1 lấy mã ticket từ URL, dòng 2 tìm phần tử trên trang, dòng 3 gán mã ticket vào `innerHTML`.

Chọn **Line 3** và **`status.textContent = id;`**. Thuộc tính `textContent` giữ giá trị dưới dạng văn bản, kể cả khi mã ticket chứa dấu ngoặc góc. Sau khi gửi review, sao chép flag của instance sang CTFd.

Có thể kiểm tra cùng biểu mẫu từ dòng lệnh bằng `python3 solution/solve.py URL_CUA_INSTANCE`.
