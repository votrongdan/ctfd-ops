# Trinity Recon

Trinity Recon là bài Web số 49 trên CTFd của dự án. Một instance cung cấp ba điểm truy cập. Các số trong bảng là cổng **bên trong container**. Khi chơi, dùng đúng URL và cổng ngoài Whale hiển thị cho instance của mình.

| Dịch vụ | Tuyến Whale | Người chơi làm gì |
|---|---|---|
| Trang gợi ý | `8080/http` | Mở liên kết có nhãn **(8080)** để đọc chỉ dẫn. |
| Kho bàn giao | `8081/http` | Mở liên kết có nhãn **(8081)** và tải tệp bàn giao cho instance hiện tại. |
| Phiên SSH chỉ đọc | `22/direct` | Dùng thông tin trong tệp bàn giao để đăng nhập qua host và cổng TCP Whale cấp. Phiên hiển thị flag rồi kết thúc. |

Nộp flag trên CTFd khi instance còn chạy. Mỗi container mới tự tạo mật khẩu và khóa máy chủ SSH riêng. Khởi động lại cùng container giữ nguyên cả hai. Nếu hủy instance rồi mở lại, hãy dùng bộ liên kết và tệp bàn giao của lần mới.

## Kiểm tra dịch vụ

Từ thư mục challenge, đặt `WEB_URL` và `ARCHIVE_URL` thành hai URL đầy đủ trong giao diện Whale. Đặt `SSH_HOST` và `SSH_PORT` theo dòng TCP của cùng instance, rồi chạy lệnh dưới đây.

```sh
python3 solve.py --web-url "$WEB_URL" --archive-url "$ARCHIVE_URL" \
  --ssh-host "$SSH_HOST" --ssh-port "$SSH_PORT"
```

Script đọc trang gợi ý, gửi `HEAD` cho tệp bàn giao và đọc banner SSH. Mã thoát 0 nghĩa là cả ba dịch vụ đã phản hồi đúng. Để kiểm tra cả khâu chấm điểm, hoàn thành phiên SSH và nộp flag bằng tài khoản QA.

## Ghi chú cho người ra đề

- Khai báo cả ba tuyến trong `extra.redirect_rules`. Hai dịch vụ HTTP dùng hai URL riêng. [Manifest của bài](challenge.yml)
- Whale truyền `FLAG` khi tạo instance. Khi chạy thử ngoài Whale, cần đặt biến này. Entrypoint dừng ngay nếu thiếu giá trị. [Khởi tạo container](entrypoint.sh)
- Archive phục vụ tệp bàn giao tạo lúc khởi động với `Cache-Control: private, no-store`. Phiên SSH chỉ cho đọc kết quả của bài và tắt chuyển tiếp kết nối. [Cấu hình SSH](sshd_config)
- Khi phát hành, cập nhật image, mô tả và các tuyến trong cùng đợt. Bản chính ghim image vào tag phiên bản. Đối chiếu tag trong cấu hình triển khai với image đã kiểm thử, rồi mở một instance mới để kiểm tra.
