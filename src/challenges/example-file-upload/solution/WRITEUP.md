# Xem trước tài liệu

Khởi chạy instance từ trang challenge trên CTFd. Biểu mẫu tải lên nhận tệp qua trường `resume`. Ban đầu, bản xem trước hiển thị trạng thái **Draft**.

1. Create a plain text file named `layout.txt` containing the single line `APPROVED`.
2. Upload it from the form, then open **Open document preview**.
3. The approved preview contains the flag for this instance. Submit that value on CTFd before closing the instance.

The helper automates these two instance requests. Pass the URL shown by Whale.

```sh
python3 solution/solve.py "$INSTANCE_URL"
```
