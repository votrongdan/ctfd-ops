# Plugin CTFd Single Session Monitor

Plugin này cho phép quản trị viên giám sát các phiên đăng nhập và giới hạn mỗi tài khoản CTFd chỉ có một phiên hoạt động tại một thời điểm để ngăn chia sẻ tài khoản trong cuộc thi CTF.

## Tính năng

- **Monitoring Mode** là chế độ giám sát mặc định. Plugin cho phép đăng nhập đồng thời và ghi nhận các lần phát hiện nhiều phiên. Quản trị viên có thể xem nhật ký để nhận biết dấu hiệu chia sẻ tài khoản mà người chơi vẫn tiếp tục sử dụng hệ thống.
- **Block Mode** giới hạn mỗi tài khoản ở một phiên hoạt động. Plugin từ chối lần đăng nhập trên thiết bị thứ hai nếu phiên trên thiết bị thứ nhất vẫn hoạt động.
- **Admin Dashboard** cung cấp các thao tác quản trị sau.
  - Xem tất cả phiên người dùng đang hoạt động, kèm địa chỉ IP và User-Agent.
  - Xem và xử lý sự kiện bảo mật, chẳng hạn phát hiện nhiều phiên hoặc chặn đăng nhập.
  - Buộc đăng xuất từng phiên hoặc tất cả phiên đăng nhập của một người dùng.
- **Xử lý race condition.** Plugin dùng cơ chế khóa ở tầng cơ sở dữ liệu, chẳng hạn `SELECT FOR UPDATE`, để xử lý an toàn các lượt đăng nhập đồng thời trên cơ sở dữ liệu có hỗ trợ như MySQL hoặc PostgreSQL.

## Cài đặt

Plugin có sẵn trong thư mục `CTFd/CTFd/plugins/ctfd-single-session/` của [ctfd-ops](https://github.com/votrongdan/ctfd-ops).

1.  Để cài vào một instance CTFd khác, clone `ctfd-ops` rồi sao chép thư mục plugin vào thư mục `CTFd/plugins` của instance đó.
    ```bash
    git clone https://github.com/votrongdan/ctfd-ops.git
    cp -r ctfd-ops/CTFd/CTFd/plugins/ctfd-single-session /path/to/CTFd/CTFd/plugins/
    ```
2.  Khởi động lại instance CTFd để hệ thống nạp plugin.

## Cấu hình

Trong giao diện quản trị CTFd, mở menu **Whale/Plugins** hoặc chọn mục tương ứng trong **Admin Menu** nếu plugin đã đăng ký ở đó. Quản trị viên cũng có thể mở trực tiếp `/plugins/ctfd-single-session/admin/settings`.

- **Operational Mode** cho phép chọn Monitoring Mode (mặc định) hoặc Block Mode. Khi chuyển sang Block Mode, chế độ này áp dụng ngay cho các lần đăng nhập mới.
- **Event Cooldown** đặt thời gian tối thiểu giữa hai sự kiện trùng lặp của cùng một người dùng. Giá trị mặc định là 300 giây (5 phút).
- **Heartbeat Interval** đặt khoảng thời gian giữa các lần cập nhật mốc `last seen` của phiên. Giá trị mặc định là 30 giây.
- **Track IP Addresses** bật hoặc tắt ghi nhận địa chỉ IP gắn với phiên.
- **Track User Agent** bật hoặc tắt ghi nhận User-Agent của trình duyệt gắn với phiên.

## Kiến trúc và khả năng tương thích

Plugin theo dõi các phiên đang hoạt động qua bộ nhớ đệm của CTFd (Redis hoặc Filesystem) và bảng riêng `ssm_sessions` trong cơ sở dữ liệu. Cơ chế này hoạt động độc lập với Python global state và tương thích với kiến trúc multi-worker như Gunicorn.

Phạm vi giám sát chỉ gồm các phiên đăng nhập tương tác trên trình duyệt. Các request dùng API token kích hoạt luồng đăng nhập riêng cho từng request.
