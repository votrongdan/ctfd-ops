# Hướng dẫn sử dụng và demo

Tài liệu này dành cho quản trị viên, người tạo challenge và người chơi sau khi hệ thống đã chạy. Xem [hướng dẫn cài đặt và chạy](installation.md) nếu chưa triển khai; xem [kiến trúc](architecture.md) để tìm hiểu mã nguồn và [khôi phục phiên bản](rollback.md) khi cần quay lại trước đợt cấu trúc thư mục.

Project bổ sung 5 nhóm tính năng so với CTFd cơ bản: **môi trường và flag riêng theo người dùng**, **nhiều đường truy cập cho một môi trường**, **giám sát phiên đăng nhập**, **cấp phát tài khoản**, và **mẫu challenge**. Môi trường/flag riêng kế thừa từ CTFd-Whale; multi-port mở rộng Whale; hai plugin quản lý tài khoản/phiên và bộ template là phần bổ sung của project.

## 1. Truy cập và vai trò

Với cấu hình demo cục bộ, mở `http://localhost` hoặc `http://localhost:8000`. Nếu chạy trên máy khác, thay `localhost` bằng địa chỉ máy chủ đã cấu hình.

| Vai trò | Công việc | Trang cần dùng |
|---|---|---|
| Người chơi | Đăng nhập, mở challenge, chạy môi trường, nộp flag | `/login`, `/challenges` |
| Quản trị viên | Tạo/sửa challenge | `/admin/challenges` |
| Quản trị viên | Cấu hình Whale | `/plugins/ctfd-whale/admin/settings` |
| Quản trị viên | Xem, gia hạn, hủy môi trường | `/plugins/ctfd-whale/admin/containers` |
| Quản trị viên | Cấp phát tài khoản | `/plugins/ctfd-account-provisioning/admin` |
| Quản trị viên | Theo dõi phiên đăng nhập | `/plugins/ctfd-single-session/admin/sessions` |
| Quản trị viên | Xem sự kiện đăng nhập | `/plugins/ctfd-single-session/admin/events` |
| Quản trị viên | Cấu hình giám sát phiên | `/plugins/ctfd-single-session/admin/settings` |

Các trang quản trị yêu cầu tài khoản admin. Có thể mở từ menu **Plugins → Whale / Account Provisioning / Single Session**. Người tạo challenge cần quyền admin để đăng challenge lên CTFd; người chơi sử dụng tài khoản thường.

## 2. Môi trường và flag riêng theo người dùng

### Người chơi

1. Đăng nhập, mở **Challenges**, chọn một bài loại `dynamic_docker`.
2. Trong **Instance Info**, nhấn **Launch an instance**. Chờ thao tác hoàn tất và đọc thông tin truy cập.
3. Mở **Link to the Challenge** với bài HTTP; với bài TCP, dùng host/port được hiển thị và công cụ phù hợp với bài.
4. Theo dõi **Remaining Time**. Nhấn **Renew this instance** nếu cần gia hạn và vẫn còn lượt.
5. Giải bài trong môi trường của mình, nhập flag vào ô nộp đáp án của challenge và submit khi môi trường còn hoạt động.
6. Nhấn **Destroy this instance** khi xong. Khởi tạo lại sẽ tạo môi trường mới và, với cấu hình flag mặc định, một flag mới.

Whale trả thông tin truy cập sau khi đăng ký tuyến FRP. Dịch vụ trong image có thể vẫn đang khởi động. Nếu lần mở đầu trả 404 hoặc lỗi kết nối, hãy thử lại cùng liên kết sau vài giây. Khi báo lỗi, ghi thời điểm launch, mã phản hồi đầu tiên và thời điểm truy cập thành công để phân biệt thời gian khởi động với lỗi kéo dài.

**Lan Domain** là tên dịch vụ nội bộ của môi trường. Người chơi dùng liên kết HTTP hoặc host/port công khai được cung cấp, không lấy Lan Domain làm địa chỉ web bên ngoài.

Một người dùng có tối đa một môi trường do Whale quản lý tại một thời điểm, kể cả khi có nhiều challenge. Nếu mở bài khác và thấy thông báo môi trường đang thuộc bài cũ, quay lại bài được dẫn trong thông báo, hủy môi trường rồi mở bài mới. Yêu cầu tạo môi trường mới sẽ thực hiện dọn môi trường cũ của người dùng.

Các giá trị khởi tạo mặc định là thời hạn **3.600 giây** và tối đa **5 lần gia hạn**; quản trị viên có thể thay đổi trong Whale → **Limits**. Hết hạn hoặc hủy môi trường sẽ làm mất trạng thái làm bài trong môi trường đó. Gia hạn giữ nguyên môi trường và flag hiện tại.

### Quản trị viên và người tạo challenge

- Tạo challenge loại **dynamic_docker**; điền **Docker Image**, cổng chuyển tiếp và giới hạn tài nguyên. Image phải tồn tại trên Docker node chạy challenge hoặc tải được từ registry đã cấu hình.
- Ứng dụng trong image phải nhận flag qua biến môi trường `FLAG` mà Whale truyền vào khi khởi tạo. Không dùng một flag cố định để thay thế cơ chế này.
- Để chấm bằng flag riêng của môi trường, để danh sách **Flags** của challenge trống. Nếu thêm static flag, trình chấm sẽ dùng danh sách flag đó thay cho flag riêng của Whale.
- Mở Whale → **Instances** để xem người dùng, challenge, thời gian, số lần gia hạn; dùng biểu tượng sao chép ở **Access Method** hoặc **Flag**, gia hạn hoặc hủy từng môi trường.

Flag mặc định có dạng `flag{<uuid>}` và được kiểm tra theo đúng người dùng cùng challenge. Flag của người chơi A không được chấp nhận cho người chơi B trong chế độ flag động. Cơ chế này tách môi trường và đáp án; liên kết HTTP/TCP được công bố không tự trở thành trang có xác thực tài khoản CTFd.

## 3. Công bố nhiều đường truy cập đến một môi trường

Với router FRP trong cấu hình Compose của repo, một challenge có thể cung cấp HTTP và TCP, hoặc nhiều dịch vụ HTTP, trong cùng môi trường. Các dịch vụ phải chạy và lắng nghe đúng cổng trong image.

Trong trang tạo/sửa challenge, điền **Frp Redirect Rules (Multi-Port)**. Nếu triển khai bằng ctfcli, đặt trong `extra` của `challenge.yml`:

```yaml
type: dynamic_docker
extra:
  initial: 500
  decay: 100
  minimum: 50
  docker_image: web2ssh-challenge:latest
  redirect_rules: "8080/http,22/direct"
```

| Quy tắc | Kết quả |
|---|---|
| `8080/http` | Một liên kết HTTP qua FRP đến cổng 8080 trong môi trường |
| `22/direct` | Một cổng TCP công khai được cấp phát để chuyển đến cổng 22 |
| `8080/http,8081/http` | Hai liên kết HTTP với hostname riêng, cùng trỏ đến môi trường đó |

Cú pháp là `cổng_trong_container/loại`, ngăn cách bằng dấu phẩy; cổng từ 1 đến 65535, loại là `http` hoặc `direct`. `redirect_rules` có giá trị sẽ ghi đè cách định tuyến bằng `redirect_type` và `redirect_port`. Để trống trường này nếu chỉ dùng cấu hình một cổng cũ.

Whale hiện hiển thị đường TCP dưới dạng `nc HOST PORT`, kể cả khi đó là SSH. Với bài **Web2SSH**, dùng cùng host/port để kết nối:

```bash
ssh ctf@HOST -p PORT
```

Thay `HOST`, `PORT` bằng thông tin của môi trường đang chạy, rồi lấy thông tin đăng nhập SSH theo nội dung bài. Không dùng cổng nội bộ `22` làm cổng công khai nếu giao diện đã cấp một cổng khác.

Quản trị viên cần cấu hình đúng **Http Domain Suffix**, **External Http Port**, **Direct IP Address** và dải cổng FRP theo [hướng dẫn cài đặt](installation.md). Khi người chơi truy cập từ máy khác, địa chỉ `127.0.0.1` sẽ chỉ về máy của họ. Nếu sửa image hoặc rules của một challenge đang chạy, hủy rồi khởi tạo lại môi trường để kiểm tra cấu hình mới.

## 4. Session monitoring — giám sát phiên đăng nhập

Mở **Plugins → Single Session**. Đây là phiên đăng nhập CTFd; vòng đời môi trường challenge vẫn do Whale quản lý riêng.

### Chọn chế độ

Trong tab **Settings**, chọn **Operational Mode**, rồi nhấn **Save Settings**:

| Chế độ | Hành vi |
|---|---|
| **Monitoring** | Cho phép nhiều phiên cùng tài khoản; ghi sự kiện **Multiple Sessions** khi phát hiện nhiều phiên hoạt động |
| **Block** | Từ chối lần đăng nhập mới nếu tài khoản đã có phiên hoạt động; ghi sự kiện **Login Blocked** |

Chuyển chế độ **không vô hiệu hóa các phiên đã tồn tại**. Nếu muốn mỗi tài khoản chỉ còn một phiên ngay sau khi chuyển sang Block, admin xử lý các phiên dư trong **Active Sessions**.

- **Event Cooldown (seconds)**: khoảng cách tối thiểu giữa sự kiện trùng loại của cùng người dùng; mặc định 300 giây.
- **Heartbeat Interval (seconds)**: giới hạn tần suất cập nhật **Last Seen** khi người dùng gửi request; mặc định 30 giây. Đây không phải thời gian tự đăng xuất khi không thao tác.

### Theo dõi và xử lý

Tab **Active Sessions** hiển thị **User**, **Login Time**, **Last Seen**:

- **Force Logout**: kết thúc phiên được chọn.
- **Logout All**: kết thúc tất cả phiên của tài khoản đó.

Tab **Security Events** có bộ lọc **Unresolved Only**, **Multiple Sessions**, **Blocked Logins**, **All Events**. Dùng **Show Details** để xem dữ liệu sự kiện, **Resolve** để đánh dấu đã xử lý. Resolve không đăng xuất người dùng và không thay đổi chế độ.

Giao diện hiện tại không hiển thị IP/User-Agent và không có tùy chọn bật theo dõi chúng. Một sự kiện nhiều phiên chỉ là dấu hiệu cần kiểm tra, chẳng hạn người chơi đăng nhập hai trình duyệt; không tự chứng minh việc chia sẻ tài khoản.

### Thử nghiệm đúng cách

1. Giữ admin trong một trình duyệt riêng. Dùng hai profile trình duyệt độc lập cho cùng một tài khoản người chơi; hai tab chung cookie vẫn là cùng phiên.
2. Ở Monitoring, đăng nhập tài khoản đó trên cả hai profile. Admin kiểm tra hai phiên và sự kiện **Multiple Sessions**.
3. Đăng xuất người chơi ở cả hai profile, hoặc dùng **Logout All** của đúng tài khoản thử nghiệm.
4. Chuyển sang Block, đăng nhập profile A trước rồi thử profile B. Lần đăng nhập B bị từ chối khi A còn hoạt động.
5. Đăng xuất A hoặc dùng Force Logout; B có thể đăng nhập lại. Đóng tab trình duyệt không tương đương thao tác đăng xuất.

## 5. Account provisioning — cấp phát tài khoản

### Chuẩn bị CSV

Lưu file `.csv` mã hóa UTF-8 (có thể có BOM), tối đa 5MB, gồm hai cột bắt buộc:

```csv
Player ID,Name
DEMO001,Nguyễn Văn An
DEMO002,Trần Thị Bình
```

Tên cột không phân biệt chữ hoa/thường. `Player ID` và `Name` không được trống; Player ID không được trùng trong cùng file. Dòng rỗng được bỏ qua. Dùng dấu phẩy phân cột; nếu tên chứa dấu phẩy thì đặt giá trị đó trong dấu ngoặc kép theo định dạng CSV.

### Tải CSV lên, xem trước và tạo tài khoản

1. Mở **Plugins → Account Provisioning**.
2. Chọn CSV, nhấn **Upload & Preview**. Bước này chuẩn bị dữ liệu, chưa tạo tài khoản người chơi.
3. Kiểm tra **Username**, **Email**, **Password**, **Status** và số hàng **Valid / Invalid**. Ví dụ tên trên sinh username dạng `nguyen_van_an_demo001`.
4. Nếu cần sửa, nhấn **Cancel**, sửa CSV rồi tải lại. Nếu tiếp tục, nhấn **Create Accounts**, xác nhận số tài khoản; các hàng hợp lệ được đưa vào bước tạo.
5. Đọc bảng kết quả. Nếu có hàng thất bại, xem lỗi và chỉ sửa/tạo lại những người chưa được tạo.
6. Nhấn **Download Credentials (Word)** để tải `player_credentials.docx`, chứa tên gốc, username và password của những tài khoản tạo thành công.

Username được chuẩn hóa từ tên và Player ID; khi trùng username có sẵn, plugin thêm hậu tố. Mật khẩu mặc định dài 10 ký tự. Tên gốc có dấu được giữ trong phiếu Word, còn tên tài khoản CTFd là username đã sinh.

Giao diện hiện tại gửi domain email giả lập `ctf.local` và ngôn ngữ `en`; không có ô chọn domain/ngôn ngữ. Không có email thông báo tự động. Có thể mở trang với `?lang=vi` để đổi nhãn phía máy chủ sang tiếng Việt, nhưng luồng JavaScript hiện tại vẫn tạo tài liệu Word tiếng Anh.

### Tải lại và xử lý gián đoạn

Preview hết hạn sau **1 giờ** theo mặc định. Sau khi tạo tài khoản, kết quả được lưu mã hóa để chính admin đã tạo có thể tải lại trong **24 giờ** theo mặc định. Khi quay lại trang plugin, xem mục **Recover credential documents**; thời điểm hết hạn hiển thị theo UTC. Các TTL này có thể được thay đổi bằng cấu hình hệ thống.

Nếu tải Word lỗi hoặc đóng trang sau khi tạo, kiểm tra mục tải lại và danh sách **Admin → Users** trước khi upload lại CSV. Upload lại là một đợt cấp phát mới và có thể sinh thêm tài khoản với hậu tố; không dùng thao tác này chỉ để tải lại thông tin đăng nhập. File Word chứa mật khẩu sử dụng được, nên chỉ phát cho đúng người chơi và không đưa vào Git.

## 6. Tạo challenge từ template

Template là thư mục mã nguồn để sao chép, tùy chỉnh và triển khai; không có trình tạo template trực tiếp trong giao diện CTFd. Năm mẫu nằm ở `src/challenge-templates/`:

| Thư mục | Nội dung |
|---|---|
| `sqli-flask-sqlite` | SQL Injection với Flask/SQLite |
| `xss-flask` | Rà soát mã hiển thị và phòng ngừa XSS |
| `idor-flask` | IDOR / Broken Access Control |
| `ssti-flask` | Server-Side Template Injection |
| `file-upload-flask` | Mô phỏng thay tài liệu qua chức năng tải lên |

Đọc [hướng dẫn template](../challenge-templates/README.md) và README/`solution/` trong từng mẫu để biết phần nào cần tùy chỉnh. Những bài trong `src/challenges/` là các challenge cụ thể; thay đổi bản sao không tự sửa template gốc.

### Sao chép và build

Các lệnh trong khối sau bắt đầu từ **thư mục gốc repo**. Chọn tên thư mục mới chưa tồn tại:

```bash
cp -r src/challenge-templates/sqli-flask-sqlite src/challenges/my-demo-sqli
```

Sửa `src/challenges/my-demo-sqli/challenge.yml`: đặt tên bài riêng, mô tả, category, điểm và `extra.docker_image: my-demo-sqli:latest`; giữ `type: dynamic_docker`, `redirect_type: http`, `redirect_port: 80` nếu chưa đổi cổng của mẫu. Chọn `state: hidden` trong lúc chuẩn bị, chuyển sang `visible` khi muốn người chơi thấy bài. Sửa mã ứng dụng trong thư mục `src/` của challenge nếu cần, rồi build từ gốc repo:

```bash
docker build -t my-demo-sqli:latest src/challenges/my-demo-sqli
```

Có thể thử riêng bằng một container có tên rõ ràng và cổng máy chủ chưa bị dùng:

```bash
docker run --rm -d --name my-demo-sqli-local \
  -p 127.0.0.1:18080:80 \
  -e FLAG='flag{local_demo_only}' my-demo-sqli:latest
```

Mở `http://localhost:18080`, kiểm tra ứng dụng và lời giải. Sau khi xong:

```bash
docker stop my-demo-sqli-local
```

Flag test chỉ dùng cho container cục bộ này. Khi Whale chạy bài, nó tự truyền flag riêng. Với Swarm nhiều node, image cần sẵn sàng trên các node được chọn hoặc được cung cấp qua registry.

### Đăng challenge bằng ctfcli

Gói cài đặt tên **ctfcli**, nhưng executable là **`ctf`**. Xem phần ctfcli trong [hướng dẫn cài đặt](installation.md) để chuẩn bị công cụ và cấu hình.

Từ gốc repo, chuyển vào thư mục chứa cấu hình sự kiện:

```bash
cd src/challenges
```

Khi thiết lập máy mới, sao chép `.ctf/config.example` thành `.ctf/config` nếu chưa có cấu hình cục bộ. Dùng URL của máy chủ và Access Token của **admin demo của bạn** (tạo tại **Settings → Access Tokens**, `/settings`); xem cách đặt thông tin xác thực trong [hướng dẫn cài đặt](installation.md). Nếu tạo workspace mới chưa có thư mục `.ctf/`, dùng `ctf init --no-git` để khởi tạo mà không tự commit token. Không chia sẻ hoặc commit token vào Git.

Cài bài lên CTFd từ `src/challenges/`. Khi truyền trực tiếp đường dẫn file, không cần thêm bài vào danh sách trong `.ctf/config`:

```bash
ctf challenge install my-demo-sqli/challenge.yml
```

Sau khi sửa metadata hoặc chuyển `state` sang `visible`:

```bash
ctf challenge sync my-demo-sqli/challenge.yml
```

`install`/`sync` đăng metadata lên CTFd; các bước trên build Docker image riêng trước đó. Sửa mã nguồn, Dockerfile hoặc dependency thì build lại image; sửa `challenge.yml` thì sync. Môi trường đang chạy giữ image cũ đến khi bị hủy và khởi tạo lại. Kiểm tra bài trong **Admin → Challenges**, rồi đăng nhập bằng người chơi để thử toàn bộ vòng đời.

## 7. Kịch bản demo đủ 5 nhóm tính năng

Chuẩn bị một tài khoản admin và hai profile trình duyệt độc lập cho hai người chơi A/B. Dùng tài khoản A/B tạo ở bước 1; nếu đã có tài khoản demo thì dùng lại và không nhập cùng CSV lần nữa. Đối với thử nhiều session của cùng tài khoản, dùng thêm profile riêng theo mục 4. Không dùng cùng phiên admin làm người chơi.

| Bước | Người thực hiện | Thao tác và kết quả cần quan sát |
|---|---|---|
| 1 | Admin | Tải CSV của A và B lên, xem trước, tạo tài khoản và tải tệp Word: minh họa cấp phát tài khoản |
| 2 | Người tạo challenge | Sao chép một mẫu, đặt tên/image riêng, build và install/sync: minh họa quy trình dùng template |
| 3 | A và B | Cùng mở bài đã triển khai, mỗi người **Launch an instance**: hai môi trường được liệt kê riêng trong Whale → **Instances** |
| 4 | Admin/A/B | So sánh flag của hai môi trường; nộp flag của A bằng B phải sai, nộp đúng flag của mỗi người được chấp nhận khi bài dùng flag động |
| 5 | A | Hủy môi trường bài trước, mở bài Web2SSH đã được triển khai với `8080/http,22/direct`; truy cập HTTP và SSH bằng thông tin cùng môi trường: minh họa nhiều đường truy cập |
| 6 | Admin và A | Thử Monitoring rồi Block bằng hai profile dùng cùng tài khoản A, kiểm tra Active Sessions/Security Events, Force Logout và Resolve |
| 7 | Admin/người chơi | Hủy các môi trường demo, đăng xuất profile thử và trả chế độ session về lựa chọn mong muốn |

Đây là các bước demo cần thực hiện, không phải bản ghi khẳng định tất cả thao tác đã được chạy. Nếu Web2SSH chưa có trên CTFd, build image từ `src/challenges/web2ssh`, rồi install theo workflow tương tự; cấu hình thực tế nằm trong [challenge.yml của Web2SSH](../challenges/web2ssh/challenge.yml).

## 8. Tra cứu lỗi thường gặp

| Hiện tượng | Kiểm tra hoặc xử lý |
|---|---|
| Không thấy nút tạo môi trường | Challenge phải là `dynamic_docker`; kiểm tra quyền xem bài và thời gian mở cuộc thi |
| Môi trường đang thuộc challenge khác | Quay về bài được dẫn trong thông báo, hủy môi trường rồi mở bài mới |
| `Container creation failed` | Admin kiểm tra image, Swarm node/label, Docker socket, network và FRP theo hướng dẫn cài đặt |
| Không kết nối được qua HTTP hoặc SSH | Kiểm tra host công khai, cổng FRP, cổng bên trong image và service đã khởi động; không dùng `127.0.0.1` của máy chủ cho người chơi ở máy khác |
| `No available ports` | Admin kiểm tra môi trường đang chiếm cổng và dải cổng direct; hủy môi trường demo không còn cần |
| `Max renewal count exceed` | Đã hết lượt gia hạn; lưu tiến độ cần thiết rồi hủy/tạo lại nếu muốn tiếp tục |
| Flag đúng nhưng không được chấp nhận | Kiểm tra đúng tài khoản, đúng challenge và đúng môi trường hiện tại; đã tạo lại môi trường thì flag cũ không còn là flag hiện tại; admin kiểm tra danh sách static Flags |
| Block từ chối dù đã đóng tab | Đăng xuất phiên cũ hoặc nhờ admin Force Logout; đóng tab không kết thúc phiên |
| Không xuất hiện sự kiện trùng ngay | Kiểm tra hai profile có cookie độc lập và Event Cooldown; không chỉ mở hai tab |
| CSV lỗi hoặc không có hàng hợp lệ | Kiểm tra UTF-8, dấu phẩy, hai header bắt buộc, ô trống và Player ID trùng |
| Preview/Word không còn tải được | Kiểm tra cùng admin tạo đợt cấp phát và TTL; nếu tài khoản đã tạo thì không upload lại chỉ để lấy Word |

Để xem log, bắt đầu từ gốc repo:

```bash
cd src/CTFd
docker compose ps
docker compose logs --tail=100 ctfd frpc frps
```

Các bước khởi động, cấu hình mạng và khắc phục hạ tầng nằm trong [installation.md](installation.md). Nếu cần hoàn tác thay đổi cấu trúc repo, dùng [rollback.md](rollback.md) thay vì tự xóa thư mục hoặc reset dữ liệu.
