# Greeting Service — rà soát cách hiển thị tên

Người chơi nhập tên ở trang chủ, mở **Review the earlier implementation** rồi đối chiếu đoạn mã Flask với template HTML của phiên bản cũ. Bài yêu cầu xác định giá trị do người dùng cung cấp và chọn cách hiển thị giá trị đó thành văn bản trong lời chào.

Trang chủ dùng `GET /?name=…`. Trang `/report` hiển thị hai đoạn mã và chấm hai lựa chọn ngay khi người chơi gửi form. Khi cả hai câu đúng, ứng dụng hiển thị giá trị `FLAG` do Whale cấp cho instance để người chơi nộp lên CTFd.

## Tùy chỉnh template

- `src/templates/index.html` hiển thị lời chào hiện tại với HTML autoescaping của Jinja.
- `src/templates/report.html` chứa ví dụ lịch sử dưới dạng văn bản, câu hỏi và lựa chọn.
- `src/app.py` chấm câu trả lời và xử lý trường hợp thiếu flag. Nếu đổi nội dung hoặc giá trị của lựa chọn, cập nhật bộ chấm và thư mục `solution/` tương ứng.

Image chạy Flask với Gunicorn trên cổng 80. Mỗi lượt rà soát chỉ xử lý một request POST trong instance. [Lời giải mẫu](solution/WRITEUP.md)

## Chạy thử trên máy cá nhân

Từ thư mục chứa README này, dùng tag và flag riêng cho bản thử.

```sh
docker build -t template-xss-flask:local .
docker run --rm -p 127.0.0.1:8080:80 -e 'FLAG=flag{local_demo}' template-xss-flask:local
```

Mở [trang chào](http://127.0.0.1:8080/), nhập tên rồi làm bài rà soát. Đáp án sai nhận phản hồi ngay tại biểu mẫu. Nếu cả hai đáp án đúng nhưng thiếu `FLAG`, ứng dụng trả HTTP 503. Sau khi cập nhật image trên CTFd, mở instance mới để kiểm tra hai bước này.
