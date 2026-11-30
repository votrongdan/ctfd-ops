# Hướng Dẫn Sử Dụng Challenge Templates

Người ra đề dùng các template trong thư mục này để tạo và kiểm thử challenge chạy trên CTFd-Whale. Bảng cuối tài liệu dẫn đến README của từng mẫu và các bài đang dùng trên CTFd.

Template nằm ở `src/challenge-templates/`, challenge đã tùy biến nằm ở `src/challenges/`. Các lệnh có đường dẫn `src/...` dưới đây bắt đầu từ thư mục gốc repository. Trước khi deploy, hoàn thành [hướng dẫn cài đặt](../docs/installation.md); xem thêm [hướng dẫn sử dụng và demo](../docs/usage.md) và [cách sao lưu, hoàn tác](../docs/rollback.md).

## 1. Định nghĩa Challenge Template

Challenge Template là các mẫu định nghĩa cấu trúc cơ sở của một bài thử thách.

- **Template** đi kèm mã nguồn, Dockerfile và cấu hình để build thử cục bộ. Khi dùng làm đề riêng, cần sao chép và tùy biến tên, nội dung, image trước khi đưa vào cuộc thi.
- **Thử thách hoàn chỉnh** được hình thành thông qua việc nhân bản (clone/copy) thư mục template. Sau đó, người tạo đề (Challenge Author) sẽ tiến hành tùy biến (customize) mã nguồn, cấu hình và mô tả để tạo ra một bài thi mang tính đặc thù.

## 2. Cấu trúc chuẩn của một Template

Các template Flask có sẵn dùng cấu trúc sau; template khác có thể bổ sung `entrypoint.sh` hoặc `schema.sql` nếu cần:

```text
template-name/
├── challenge.yml    # Tệp siêu dữ liệu (Metadata) cấu hình cho ctfcli và CTFd
├── Dockerfile       # Khai báo môi trường đóng gói container
├── README.md        # Tài liệu hướng dẫn cục bộ cho template
├── solution/        # Lời giải và script kiểm chứng cho người ra đề
└── src/             # Thư mục chứa mã nguồn ứng dụng (PHP, Python, JS...)
```

## 3. Chức năng chi tiết của từng thành phần

- **`challenge.yml`**: Khai báo các thông tin siêu dữ liệu (tên bài, mô tả, điểm số, thẻ phân loại) nhằm phục vụ quá trình triển khai qua công cụ `ctfcli`. Tệp này bắt buộc phải định nghĩa loại thử thách là `dynamic_docker` nhằm cấp quyền cho plugin Whale thực hiện quản lý vòng đời container động (per-user).
- **`Dockerfile`**: Khai báo môi trường vận hành của ứng dụng. Tệp định nghĩa các gói phụ thuộc (như Python, PHP, MariaDB, các thư viện liên quan) và xác định cổng mạng được Expose ra bên ngoài (thông thường là cổng 80).
- **`entrypoint.sh` (nếu có)**: Kịch bản khởi tạo dịch vụ, tiếp nhận cờ từ biến môi trường `$FLAG` (do Whale truyền vào), và chạy tiến trình chính. Các template Flask hiện tại có thể khởi tạo trực tiếp trong Python.
- **`schema.sql` (nếu có)**: Chứa các tập lệnh SQL để thiết lập cấu trúc bảng và chèn dữ liệu khởi tạo.
- **`src/`** chứa ứng dụng mà người chơi mở qua Whale. Ví dụ, mẫu upload có kho tài liệu và trang xem trước, còn mẫu XSS có giao diện review mã và bộ chấm câu trả lời.

## 4. Hướng dẫn Tùy biến (Customization)

Trong vai trò là người tạo đề, việc chỉnh sửa các tệp tin trong template sẽ dẫn đến các thay đổi tương ứng đối với ứng dụng:

- **Thay đổi `challenge.yml`**: Cập nhật thông tin hiển thị trên giao diện CTFd. Cần thực thi lệnh `ctf challenge sync <thư-mục-challenge>` từ `src/challenges/` để đồng bộ các cập nhật này lên máy chủ. Việc thay đổi cấu hình Docker image tại đây cũng sẽ tác động trực tiếp đến tiến trình cấp phát của Whale.
- **Thay đổi `Dockerfile`, `entrypoint.sh` hoặc `schema.sql`**: Tác động đến môi trường hệ thống bên trong container. Bất kỳ thay đổi nào tại các tệp này đều bắt buộc phải đóng gói lại Docker Image (`docker build`).
- Khi sửa giao diện, luật chơi hoặc bộ chấm trong **`src/`**, hãy build lại image và cập nhật README, writeup nếu cách chơi thay đổi.
- **Thay đổi cấu hình cổng dịch vụ**: Nếu dịch vụ trong image đổi cổng lắng nghe, quản trị viên phải cập nhật `redirect_port` hoặc `redirect_rules` bên trong `challenge.yml` tương ứng để Whale có thể định tuyến (route) lưu lượng truy cập chính xác.

**Phân loại mức độ ảnh hưởng của tùy biến**:
- Sửa đổi Application/Docker: Yêu cầu thực thi lệnh rebuild image.
- Cập nhật thông tin thử thách: Yêu cầu đồng bộ CTFd bằng `ctf challenge sync`.
- Cập nhật cờ (Flag): Hệ thống Whale cấp cờ động qua biến môi trường `$FLAG` cho từng instance. Template đọc biến này và đưa vào vị trí phù hợp với bài thi (cơ sở dữ liệu, file hoặc bộ nhớ); không dùng cờ cố định cho instance thực tế.

## 5. Quy trình tạo mới thử thách (Workflow)

Để triển khai một thử thách mới, bắt đầu tại **thư mục gốc repository**. Công cụ `ctf` phải được cài và `src/challenges/.ctf/config` phải trỏ đến CTFd của bạn như [mục 7.3 trong hướng dẫn cài đặt](../docs/installation.md#73-deploy-qua-ctfcli).

Ví dụ sau tạo một bài review mã từ mẫu `xss-flask`.

1. Sao chép mẫu và vào thư mục của bài mới.

   ```sh
   cp -r src/challenge-templates/xss-flask src/challenges/my-greeting-review
   cd src/challenges/my-greeting-review
   ```

2. Trong `challenge.yml`, đặt tên bài mới ở `name` và đặt `extra.docker_image` thành `my-greeting-review:latest`. Nếu sửa câu hỏi trong `src/templates/report.html`, cập nhật đáp án trong `src/app.py` và hướng dẫn trong `solution/`.

3. Build và chạy thử ở cổng 8080 của máy cục bộ.

   ```sh
   docker build -t my-greeting-review:latest .
   docker run --rm -d --name my-greeting-review-test -p 127.0.0.1:8080:80 \
     -e 'FLAG=flag{test_local_flag}' my-greeting-review:latest
   ```

   Mở `http://localhost:8080/report`. Gửi một câu trả lời sai để kiểm tra phản hồi, rồi gửi đáp án đúng và đối chiếu flag hiển thị với giá trị thử. Kết thúc bằng `docker stop my-greeting-review-test`.

4. Khi các node chạy Whale đã có image, quay về thư mục sự kiện và tạo challenge trên CTFd.

   ```sh
   cd ..
   ctf challenge install my-greeting-review/challenge.yml
   ```

   Với bài đã cài, dùng `ctf challenge sync my-greeting-review/challenge.yml` khi sửa metadata. Mở instance mới từ CTFd để kiểm tra URL, biểu mẫu và việc nộp flag do Whale cấp.

## 6. Môi trường Docker và Runtime

- **Image và Container**: Docker image chỉ cần được đóng gói (build) một lần. Khi có yêu cầu từ phía người dùng, CTFd-Whale sẽ dựa vào image này để khởi tạo các Container (môi trường runtime) riêng biệt.
- **Xử lý Cổng mạng (Port)**: Ứng dụng phải lắng nghe trên cổng khớp cấu hình redirect. HTTP đi qua hostname riêng trên port HTTP của FRP; kiểu `direct` được cấp một port ngoài trong dải đã cấu hình. `EXPOSE` chỉ mô tả cổng trong image, không tự publish ra host.
- **Entrypoint**: Cần đảm bảo tiến trình trong container không bị đóng (exit) ngay sau khi khởi động. Kịch bản entrypoint phải chạy tiến trình web server dưới dạng process foreground (ví dụ: `apache2-foreground` hoặc `node app.js`).

## 7. Tích hợp ctfcli

Gói cài đặt tên là `ctfcli`, executable là **`ctf`**. Sự hiện diện của tệp `challenge.yml` là điều kiện bắt buộc; chạy các lệnh dưới từ `src/challenges/`:

- `ctf challenge add <thư-mục>`: Đăng ký thư mục thử thách với cấu hình sự kiện hiện tại.
- `ctf challenge install <thư-mục>`: Tạo challenge trên CTFd với tên, cấu hình dynamic docker và điểm.
- `ctf challenge sync <thư-mục>`: Đồng bộ challenge đã cài.

## 8. Tích hợp CTFd-Whale

CTFd-Whale đảm nhận nhiệm vụ quản lý vòng đời runtime của container.
- Whale tự động khởi tạo cờ riêng cho instance và kiểm tra bài nộp theo tài khoản. Template tiếp nhận cờ này từ biến môi trường `$FLAG` và xử lý.
- Mỗi người chơi có container và filesystem riêng. Đây là tách biệt môi trường thực thi; URL/cổng đã publish không tự có xác thực người truy cập. Nếu challenge cần xác thực, tác giả phải triển khai trong ứng dụng.
- Người tạo đề không cần phải thực hiện cấp phát port, quản lý network hay vòng đời container. Hệ thống Whale sẽ xử lý tự động toàn bộ quy trình này.

## 9. Cấu hình Đa Dịch Vụ (Multi-Port Configuration)

CTFd-Whale hỗ trợ việc expose và định tuyến lưu lượng (routing) đến nhiều dịch vụ chạy trên nhiều port bên trong cùng một container.

Để thiết lập tính năng này, quản trị viên sử dụng cấu hình `redirect_rules` thay cho `redirect_type` và `redirect_port` trong tệp `challenge.yml`. Cú pháp như sau:

```yaml
extra:
  # Cấu hình redirect_rules cho đa cổng (Multi-port):
  redirect_rules: "8080/http,22/direct"
```

- `8080/http`: Chỉ định hệ thống xử lý cổng 8080 dưới dạng HTTP traffic. Whale sẽ tạo ra một HTTP Proxy (thường thông qua domain) để người chơi có thể truy cập qua liên kết trên giao diện.
- `22/direct`: Chỉ định định tuyến TCP tới cổng 22. Whale cấp một port ngoài trong dải cấu hình (demo mặc định `10000–10100`, ví dụ `10023`) và FRP forward vào cổng 22. Giao diện có thể hiển thị `nc <host> 10023`; với SSH dùng `ssh ctf@<host> -p 10023`.

## 10. Tiêu chuẩn phát triển (Best practices)

Trong quá trình tùy biến hoặc thiết kế một template mới, cần tuân thủ các quy tắc sau:
- **Đề cao sự tối giản**: Lược bỏ các thiết kế dư thừa (over-engineer). Cấu trúc mã nguồn càng tinh gọn, việc bảo trì càng dễ dàng.
- **Nghiêm cấm Hardcode Flag**: Không lưu trữ cờ dưới định dạng plaintext (`flag{...}`) trong mã nguồn hoặc tệp SQL. Toàn bộ logic phải xử lý thông qua biến `$FLAG`.
- **Đảm bảo tính tái lập (Reproducibility)**: Cố định phiên bản base image và dependency; ghi lại image digest khi cần tái lập chính xác môi trường.
- **Khai báo thư viện đầy đủ**: Sử dụng `requirements.txt` đối với Python hoặc `package.json` đối với Node.js.
- **Kiểm thử cục bộ**: Cần đảm bảo container hoạt động trơn tru tại local trước khi sử dụng ctfcli để đẩy lên hệ thống thực tế.
- **Ghi chú (Documentation) nội tuyến**: Nên sử dụng các khối bình luận trong source code (ví dụ: `// VULNERABILITY: ...`) để làm nổi bật dòng mã chứa lỗ hổng.

## 11. Xử lý sự cố (Troubleshooting)

- **Lỗi biên dịch Docker (Build fail)**: Kiểm tra lại cú pháp tệp `Dockerfile` hoặc đối chiếu xem các dependency có bị lỗi phiên bản không.
- **Container tự đóng ngay sau khi khởi tạo**: Nguyên nhân thường do web server lỗi khởi động, hoặc dịch vụ cơ sở dữ liệu chưa sẵn sàng. Kiểm tra log thông qua lệnh `docker logs <container_id>`.
- **Dịch vụ không tiếp nhận port**: Cần đảm bảo ứng dụng (Flask, Express, Apache) thực hiện bind vào địa chỉ `0.0.0.0:80` (chứ không phải `127.0.0.1:80`).
- **Database không phản hồi**: Nếu template dùng MariaDB/MySQL riêng, chờ database báo sẵn sàng trước khi chạy lệnh khởi tạo schema; không dựa vào một khoảng `sleep` cố định.
- **Lỗi đồng bộ ctfcli**: Thường do cú pháp YAML bên trong tệp `challenge.yml` không hợp lệ. Vui lòng đối chiếu các thụt lề (indentation).
- **Thử thách chạy được cục bộ nhưng lỗi trên Whale**: Kiểm tra `redirect_port` hoặc từng mục trong `redirect_rules` trong `challenge.yml` khớp với cổng thực tế của ứng dụng.

## 12. Hướng dẫn tạo Template mới (Development Guideline)

Quy trình chuẩn khi triển khai một Template mới cho một loại lỗ hổng khác (ví dụ: Command Injection):

1. **Lỗ hổng trọng tâm**: Bài thử thách cần tập trung vào 1 nhóm lỗ hổng duy nhất ở cấp độ cơ sở.
2. **Độ khó tiêu chuẩn**: Template chỉ nên dừng ở mức độ Dễ/Trung bình. Người tạo đề có thể tự nâng cấp độ khó thông qua các cơ chế WAF hoặc Regex Filter sau này.
3. **Tối thiểu hóa Dependencies**: Chỉ tiến hành cài đặt các công cụ thực sự cần thiết.
4. **Mã nguồn tường minh**: Logic mã nguồn cần được viết gọn gàng, có kèm bình luận ở các phân đoạn xử lý dữ liệu đầu vào.
5. **Tuân thủ cấu trúc**: Bắt buộc phải tích hợp đầy đủ tệp `challenge.yml`, `Dockerfile` và nghiêm cấm việc lập trình cứng giá trị cờ.
6. **Kiểm duyệt độc lập**: Lưu template mới trong `src/challenge-templates/` và kiểm tra bằng `docker build`, `docker run` trước khi deploy qua Whale.

## 13. Danh sách Template có sẵn (Python/Flask)

Số trong bảng là ID trên CTFd của dự án. README của template mô tả phần người ra đề có thể tùy chỉnh. README của challenge mô tả ứng dụng người chơi thực sự mở.

| Chủ đề | Template cho người ra đề | Bản template trên CTFd | Bài ví dụ trên CTFd |
|---|---|---|---|
| Upload tài liệu | [Mẫu kho tài liệu](file-upload-flask/README.md) | [39 · File Upload Flask Template](../challenges/file-upload-flask/README.md) | [33 · Example Upload - Resume](../challenges/example-file-upload/README.md) |
| Kiểm soát truy cập | [Mẫu IDOR](idor-flask/README.md) | [41 · IDOR Flask Template](../challenges/idor-flask/README.md) | [34 · Example IDOR - Bank](../challenges/example-idor/README.md) |
| Truy vấn SQLite | [Mẫu SQLi](sqli-flask-sqlite/README.md) | [47 · SQLi Flask Template](../challenges/sqli-flask-sqlite/README.md) | [35 · Example SQLi - Hospital](../challenges/example-sqli/README.md) |
| Template phía máy chủ | [Mẫu SSTI](ssti-flask/README.md) | [48 · SSTI Flask Template](../challenges/ssti-flask/README.md) | [36 · Example SSTI - Signature Gen](../challenges/example-ssti/README.md) |
| Review mã hiển thị | [Mẫu review lời chào](xss-flask/README.md) | [51 · XSS Flask Template](../challenges/xss-flask/README.md) | [37 · Example XSS - Helpdesk](../challenges/example-xss/README.md) |

Bài 36 mô phỏng việc thay trường trong chữ ký. Bài 37 yêu cầu review JavaScript ở trang ticket, còn bài 51 dùng template Jinja của trang lời chào. Bài 49 là challenge độc lập có hai tuyến HTTP và một tuyến SSH. [49 · Trinity Recon](../challenges/trinity_recon/README.md)
