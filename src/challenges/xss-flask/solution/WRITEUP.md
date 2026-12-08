# Đánh giá template Greeting

1. Mở dịch vụ lời chào và chọn **Review the earlier implementation**.
2. Flask view đọc tên khách truy cập từ query string. Tên tệp template và giá trị fallback đều là hằng số.
3. Tên xuất hiện trong văn bản của một đoạn HTML. Bỏ filter `safe` để Jinja escape các ký tự có ý nghĩa đặc biệt trong HTML.
4. Chọn **The name read from the query string** và **Remove the safe filter and use HTML autoescaping**. Gửi bản rà soát rồi nộp flag của instance trên CTFd.

Lệnh mẫu gửi hai lựa chọn trên đến biểu mẫu rà soát của instance đang chạy.

```sh
python3 solution/solve.py http://localhost:8080
```
