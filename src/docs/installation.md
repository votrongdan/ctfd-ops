# Hướng dẫn Cài đặt và Triển khai

Tài liệu này hướng dẫn cài đặt và triển khai hoàn chỉnh hệ thống ctfd-ops. Mục tiêu là người có kiến thức Linux và Docker cơ bản có thể sao chép kho mã nguồn và dựng hệ thống.

Các đường dẫn bắt đầu bằng `src/` được tính từ **thư mục gốc kho mã nguồn** (nơi có `README.md`). Mỗi đoạn có lệnh `cd` sẽ ghi rõ thư mục bắt đầu; các lệnh Docker Compose vận hành hệ thống chạy trong `src/CTFd/` với project name `ctfd`.

- [Hướng dẫn sử dụng và demo 5 tính năng](usage.md)
- [Sao lưu và quay lại phiên bản trước](rollback.md)
- [Hướng dẫn dùng template challenge](../challenge-templates/README.md)

Nếu đang dùng bản demo đã cấu hình, bắt đầu từ mục 5; không cần khởi tạo lại Swarm, tài khoản admin hay challenge.

---

## 1. Yêu cầu hệ thống

### Phần mềm bắt buộc

| Thành phần | Yêu cầu |
|---|---|
| Hệ điều hành | Linux (Ubuntu 20.04+ / Debian 11+ khuyến nghị) |
| Docker Engine | Phiên bản hỗ trợ Docker Swarm |
| Docker Compose | Plugin v2, gọi bằng `docker compose` |
| Git | Sao chép kho mã nguồn |

### Phần mềm tùy chọn để triển khai challenge

| Thành phần | Mục đích |
|---|---|
| Python 3.x | Chạy ctfcli |
| pip | Cài đặt ctfcli |
| ctfcli | Triển khai challenge lên CTFd |

### Các cổng sử dụng

| Cổng | Dịch vụ | Mô tả |
|---|---|---|
| 80 | Nginx | Reverse proxy cho CTFd (giao diện web) |
| 8000 | CTFd | Máy chủ ứng dụng, có thể truy cập trực tiếp |
| 8001 | FRP Server | HTTP vhost cho container của challenge (HTTP redirect) |
| 10000-10100 | FRP Server | Dải cổng cho container của challenge (direct/TCP redirect) |

> **Lưu ý**: Các port trên được cấu hình trong `docker-compose.yml`. Port 80 và 8000 dành cho giao diện CTFd. Port 8001 và 10000-10100 dùng để chuyển lưu lượng tới container của challenge qua FRP.

---

## 2. Chuẩn bị môi trường

### 2.1. Cài đặt Docker

Nếu chưa có Docker, cài đặt theo [hướng dẫn chính thức](https://docs.docker.com/engine/install/), bao gồm plugin Docker Compose.

Kiểm tra Docker đã hoạt động:

```bash
docker --version
docker compose version
```

### 2.2. Khởi tạo Docker Swarm

CTFd-Whale sử dụng Docker Swarm để điều phối container của challenge. Đây là bước **bắt buộc**.

```bash
docker info --format '{{.Swarm.LocalNodeState}}'
# Chỉ chạy lệnh dưới nếu Swarm chưa hoạt động:
docker swarm init
```

Gắn label cho node (Whale sử dụng label để chọn node khi tạo container):

```bash
docker node update --label-add "name=linux-1" "$(docker info --format '{{.Swarm.NodeID}}')"
```

> **Giải thích**: Whale cấu hình mặc định tìm node với label `name=linux-1`. Giá trị này phải khớp với config `whale:docker_swarm_nodes` trong CTFd (mặc định: `linux-1`).

### 2.3. Kiểm tra Docker socket

Container CTFd cần truy cập Docker socket để quản lý container của challenge:

```bash
ls -la /var/run/docker.sock
```

Ghi nhận GID sở hữu Docker socket:

```bash
stat -c '%g' /var/run/docker.sock
```

> **Quan trọng**: `src/CTFd/docker-compose.yml` cấu hình `group_add: ["973"]`. Nếu GID của socket trên hệ thống khác `973`, sửa `group_add` thành GID vừa kiểm tra. Đây là GID cần thiết để container CTFd có quyền truy cập Docker socket.

---

## 3. Sao chép kho mã nguồn

```bash
git clone https://github.com/votrongdan/Ultimate-CTF-Platform.git
cd Ultimate-CTF-Platform
```

Hướng dẫn áp dụng cho phiên bản có thư mục `src/CTFd/`. Trên máy demo, bản này nằm ở nhánh local `codex/restructure-src-docs`; mở terminal tại repo hiện có, không cần clone lại. Bản sao từ GitHub chỉ có cấu trúc mới sau khi các commit cấu trúc lại được đưa lên remote. Mã nguồn CTFd nằm ở `src/CTFd/`, template ở `src/challenge-templates/`, challenge ở `src/challenges/`; hướng dẫn nằm ở `src/docs/`. Thư mục `references/` dành sẵn cho tài liệu tham khảo và hiện để trống.

---

## 4. Cấu hình

### 4.1. Docker Compose

File: `src/CTFd/docker-compose.yml`

Các biến môi trường chính (service `ctfd`):

| Biến | Mặc định | Mô tả |
|---|---|---|
| `DATABASE_URL` | `mysql+pymysql://ctfd:ctfd@db/ctfd` | Chuỗi kết nối tới MariaDB |
| `REDIS_URL` | `redis://cache:6379` | Chuỗi kết nối tới Redis |
| `WORKERS` | `1` | Số Gunicorn workers (khuyến nghị giữ 1 cho Whale) |
| `REVERSE_PROXY` | `true` | Cho CTFd biết đang chạy sau reverse proxy |
| `SECRET_KEY` | Đọc `.ctfd_secret_key` nếu có; nếu không thì tự sinh | Khóa bảo mật dùng cho session. Giữ khóa cố định để phiên đăng nhập tồn tại qua restart |

Compose bind-mount mã nguồn ở chế độ chỉ đọc. Nếu dựng mới và chưa có `.ctfd_secret_key`, cấu hình `SECRET_KEY` cố định hoặc tạo file khóa trong `src/CTFd/` với quyền đọc cho user chạy CTFd (UID 1001). Giữ khóa đang có khi nâng cấp; xem [hướng dẫn sao lưu](rollback.md).

**Thông tin đăng nhập MariaDB** (service `db`):

```yaml
environment:
  - MARIADB_ROOT_PASSWORD=ctfd
  - MARIADB_USER=ctfd
  - MARIADB_PASSWORD=ctfd
  - MARIADB_DATABASE=ctfd
```

> **Cảnh báo**: Mật khẩu mặc định là `ctfd`. Khi triển khai production, **bắt buộc** đổi mật khẩu trong cả service `db` và biến `DATABASE_URL` của service `ctfd`.

**Docker GID** (service `ctfd`):

```yaml
group_add:
  - "973"  # ← Thay bằng GID thực tế của group docker trên hệ thống
```

### 4.2. FRP (Fast Reverse Proxy)

FRP chuyển lưu lượng từ bên ngoài tới container của challenge.

**FRP Server** — File: `src/CTFd/conf/frp/frps.ini`

```ini
[common]
bind_port = 7987
vhost_http_port = 8001
token = your_token        # ← THAY ĐỔI token này
subdomain_host = 127.0.0.1.nip.io
```

| Tham số | Mô tả |
|---|---|
| `bind_port` | Port giao tiếp giữa frps và frpc |
| `vhost_http_port` | Port cho HTTP vhost (challenge HTTP redirect) |
| `token` | Token xác thực giữa frps và frpc. **Phải giống nhau** ở cả 2 file |
| `subdomain_host` | Hậu tố tên miền cho challenge dùng HTTP. `127.0.0.1.nip.io` phù hợp cho môi trường phát triển |

**FRP Client** — File: `src/CTFd/conf/frp/frpc.ini`

```ini
[common]
token = your_token        # ← THAY ĐỔI, phải giống frps.ini
server_addr = frps
server_port = 7987
admin_addr = 0.0.0.0
admin_port = 7400
```

| Tham số | Mô tả |
|---|---|
| `server_addr` | Hostname của frps (trong Docker Compose network, dùng tên service `frps`) |
| `admin_addr` / `admin_port` | API endpoint để Whale quản lý FRP rules |

> **Quan trọng**: Token trong `frpc.ini` và `frps.ini` **phải giống nhau**. Giá trị mặc định `your_token` là giá trị giữ chỗ. Hãy thay bằng một chuỗi khác.

### 4.3. Nginx

File: `src/CTFd/conf/nginx/http.conf`

Cấu hình mặc định chuyển toàn bộ lưu lượng từ cổng 80 tới CTFd (:8000). Thường không cần sửa đổi trừ khi cần thêm HTTPS.

---

## 5. Khởi động hệ thống

Từ thư mục gốc kho mã nguồn:

```bash
cd src/CTFd
docker compose -p ctfd config --quiet
docker compose -p ctfd up -d
```

Lần đầu, Compose build image CTFd nếu chưa có image phù hợp. Sau khi đổi dependency hoặc Dockerfile, dùng lệnh rebuild ở mục 5.1. Project name `ctfd` giữ tên network như `ctfd_frp_containers`; nếu triển khai đang dùng tên khác, giữ nguyên tên đó và cập nhật cấu hình Whale tương ứng.

Kiểm tra các service đang chạy:

```bash
docker compose -p ctfd ps -a
```

Kết quả mong đợi: cả sáu service ở trạng thái `Up`:

- `ctfd`
- `nginx`
- `db`
- `cache`
- `frps`
- `frpc`

> **Lưu ý**: Lần đầu khởi động, service `permissions` sẽ thoát sau khi đặt quyền cho volume. Service `ctfd` sẽ chạy database migration tự động qua `flask db upgrade`.

Xem log nếu có lỗi:

```bash
docker compose -p ctfd logs --tail=100 ctfd frpc frps
curl -I http://localhost:8000/login
curl -I http://localhost/login
```

Hai URL phải trả phản hồi HTTP của CTFd (trang đăng nhập hoặc chuyển hướng tới trang thiết lập nếu chưa cấu hình), không phải lỗi `502`/`500`.

### 5.1. Chạy lại, dừng và build lại

Các lệnh sau chạy **trong `src/CTFd/`**:

| Thao tác | Lệnh |
|---|---|
| Chạy lại hệ thống | `docker compose -p ctfd up -d` |
| Dừng các service Compose, giữ container/network/dữ liệu | `docker compose -p ctfd stop` |
| Khởi động lại service CTFd sau khi sửa Python | `docker compose -p ctfd restart ctfd` |
| Build lại sau khi sửa dependency hoặc Dockerfile | `docker compose -p ctfd build ctfd` rồi `docker compose -p ctfd up -d` |
| Áp dụng đường dẫn bind mount mới sau khi chuyển repo | `docker compose -p ctfd up -d --force-recreate` |
| Xem log gần nhất | `docker compose -p ctfd logs --tail=100 ctfd` |

`stop` chỉ dừng stack Compose; instance challenge được Whale tạo bằng Docker Swarm vẫn là service riêng. Trước khi dừng demo, dùng **Destroy this instance** hoặc trang **Whale → Instances** để thu hồi instance không còn dùng.

Dữ liệu nằm trong `src/CTFd/.data/`; Git không lưu thư mục này hay `.ctfd_secret_key`. Khi cần quay lại cấu trúc cũ, làm theo [rollback.md](rollback.md), bao gồm việc đổi lại vị trí dữ liệu và tạo lại bind mount.

---

## 6. Cấu hình CTFd (Setup Wizard)

### 6.1. Lần đầu truy cập

Mở trình duyệt tại `http://localhost` (hoặc `http://<server-ip>`).

CTFd sẽ hiển thị Setup Wizard. Điền thông tin:
- **Event Name**: Tên cuộc thi
- **Admin Username / Email / Password**: Tài khoản admin

Hoàn tất các bước thiết lập để vào trang quản trị.

### 6.2. Cấu hình Whale

Truy cập **Admin Panel → Plugins → Whale** (hoặc URL: `/plugins/ctfd-whale/admin/settings`).

Các giá trị cần đặt cho bản Compose đi kèm (không phải tất cả đều là mặc định của plugin):

| Tab / trường trên giao diện | Giá trị cho bản demo cục bộ | Mô tả |
|---|---|---|
| Docker → API URL | `unix:///var/run/docker.sock` | Đường dẫn tới Docker socket |
| Docker → Swarm Nodes | `linux-1` | Tên label node (phải khớp với label đã gắn ở bước 2.2) |
| Docker → Auto Connect Network | `ctfd_frp_containers` | Tên Docker network cho challenge containers |
| Router → Router type | `frp` | Backend dùng trong bản Compose này |
| Router → API URL | `http://frpc:7400` | URL tới FRP client admin API |
| Router → Http Domain Suffix | `127.0.0.1.nip.io` | Hậu tố tên miền của challenge dùng HTTP |
| Router → External Http Port | `8001` | Khớp `vhost_http_port` và port được publish bởi frps |
| Router → Direct IP Address | `127.0.0.1` | IP hiển thị cho người chơi khi dùng direct/TCP redirect |
| Router → Direct Minimum Port | `10000` | Cổng đầu dải |
| Router → Direct Maximum Port | `10100` | Cổng cuối dải |
| Limits → Docker Container Timeout | `3600` | Thời gian sống container (giây) |

> **Lưu ý về Auto Connect Network**: Với project `ctfd` và network key `frp_containers`, tên đầy đủ là **`ctfd_frp_containers`** (dấu gạch dưới). Kiểm tra tên chính xác:
>
> ```bash
> docker network inspect ctfd_frp_containers --format '{{.Name}}'
> ```
>
> Sửa giá trị "Auto Connect Network" cho khớp.

Nhấn **Submit** để lưu từng nhóm cấu hình, tải lại trang và xử lý các lỗi kết nối được hiển thị. Plugin có thể khởi tạo `External Http Port` thành `8080`; phải đổi thành `8001` cho bản Compose này. Nếu người chơi truy cập từ máy khác, đổi `127.0.0.1` và domain suffix sang IP/domain của máy chủ mà người chơi truy cập được; đồng thời sửa `subdomain_host` trong `frps.ini`.

---

## 7. Triển khai challenge thử nghiệm

### 7.1. Build Docker image

Từ **thư mục gốc kho mã nguồn**, chọn challenge SQLi mẫu:

```bash
cd src/challenges/sqli-flask-sqlite
docker build -t template-sqli-flask-sqlite:latest .
```

Kiểm tra image đã build:

```bash
docker image ls | grep sqli
```

### 7.2. Kiểm tra cục bộ (tùy chọn)

```bash
docker run --rm -d --name ctfd-sqli-local-test -p 127.0.0.1:8080:80 -e FLAG="flag{test_flag}" template-sqli-flask-sqlite:latest
```

Truy cập `http://localhost:8080` để kiểm tra challenge hoạt động. Dừng container sau khi kiểm tra:

```bash
docker stop ctfd-sqli-local-test
```

<a id="73-deploy-qua-ctfcli"></a>

### 7.3. Triển khai qua ctfcli

Cài gói `ctfcli` nếu chưa có; tên lệnh của gói là **`ctf`**. Có thể dùng môi trường ảo riêng:

```bash
python3 -m venv "$HOME/.venvs/ctfd-ctfcli"
. "$HOME/.venvs/ctfd-ctfcli/bin/activate"
python -m pip install ctfcli
ctf --help
```

Từ **thư mục gốc kho mã nguồn**, khởi tạo sự kiện nếu chưa có `.ctf/config`:

```bash
cd src/challenges
ctf init --no-git
# Nhập CTFd URL: http://localhost:8000
# Đăng nhập bằng tài khoản admin, lấy token tại Settings → Access Tokens (/settings)
```

Nếu `src/challenges/.ctf/config` đã có, kiểm tra `url` và thay `access_token` bằng token của tài khoản admin trên instance của bạn; không chạy lại `ctf init` hoặc dùng token của một bản demo khác. Không chia sẻ token trong tài liệu hay commit mới.

Triển khai challenge:

```bash
# Chạy trong src/challenges/
ctf challenge install sqli-flask-sqlite
```

Hoặc nếu challenge đã tồn tại, đồng bộ lại:

```bash
ctf challenge sync sqli-flask-sqlite
```

Image đã build ở mục 7.1 phải khớp `extra.docker_image` trong `challenge.yml`. Đối với Swarm nhiều node, image phải có sẵn trên mọi node có thể được chọn, hoặc được push lên registry mà các node truy cập được.

### 7.4. Kiểm tra per-user container

1. Đăng nhập CTFd bằng tài khoản người chơi (không phải admin)
2. Mở challenge vừa triển khai
3. Nhấn **Launch an instance**
4. Chờ container khởi tạo đến khi URL hoặc lệnh kết nối xuất hiện
5. Truy cập challenge qua URL hoặc lệnh trên giao diện

### 7.5. Kiểm tra flag

1. Khai thác lỗ hổng trong challenge để lấy flag
2. Nộp flag trên CTFd
3. Với **Challenges → Flag Template** mặc định của Whale, flag có dạng `flag{<uuid>}` và khác nhau giữa các instance. Tài khoản A không được chấp nhận flag của instance tài khoản B.

### 7.6. Kiểm tra port mapping

Kiểm tra cổng đã cấp trên trang quản trị:

**Admin → Plugins → Whale → Instances** (hoặc `/plugins/ctfd-whale/admin/containers`)

Danh sách hiển thị user, challenge, thời điểm tạo và số lần gia hạn. Dùng biểu tượng **Access Method** để sao chép thông tin truy cập đã cấp cho instance.

---

## 8. Triển khai challenge nhiều cổng (Multi-Port)

### 8.1. Cấu hình redirect_rules

Trong `challenge.yml`, thay `redirect_type` và `redirect_port` bằng `redirect_rules`:

```yaml
extra:
  initial: 500
  decay: 100
  minimum: 50
  docker_image: my-multiport-challenge:latest
  # Thay vì:
  #   redirect_type: http
  #   redirect_port: 80
  # Sử dụng:
  redirect_rules: "8080/http,22/direct"
```

Cú pháp: `<container_port>/<redirect_type>` phân cách bằng dấu phẩy.

- `8080/http`: Định tuyến lưu lượng HTTP. Whale tạo HTTP proxy qua FRP vhost.
- `22/direct`: Định tuyến lưu lượng TCP. Whale cấp một host port ngẫu nhiên trong dải 10000-10100.

### 8.2. Kiểm tra multi-port

Sau khi người chơi khởi tạo instance, giao diện challenge sẽ hiển thị **nhiều đường truy cập**:

- Liên kết HTTP cho cổng 8080
- Lệnh `nc <ip> <port>` cho cổng 22

Với dịch vụ SSH, dùng host/port trong dòng `nc` để chạy `ssh ctf@<ip> -p <port>`. Xem [ví dụ Web2SSH](../challenges/web2ssh/README.md) và [quy trình demo](usage.md).

Trong **Whale → Instances**, sao chép **Access Method** của instance và kiểm tra cả liên kết HTTP lẫn dòng TCP.

---

## 9. Cấp phát tài khoản (Account Provisioning)

### 9.1. Truy cập plugin

**Admin → Plugins → Account Provisioning** (hoặc `/plugins/ctfd-account-provisioning/admin`)

### 9.2. Chuẩn bị file CSV

Tạo file CSV với 2 cột bắt buộc (tên cột không phân biệt hoa thường):

```csv
Player ID,Name
P001,Nguyễn Văn An
P002,Trần Thị Bình
P003,John Smith
```

- **Player ID**: Mã định danh duy nhất cho mỗi người chơi (ví dụ: mã sinh viên)
- **Name**: Tên hiển thị (hỗ trợ Unicode/tiếng Việt)

Plugin có script tạo file CSV mẫu: `src/CTFd/CTFd/plugins/ctfd-account-provisioning/create_sample.py`.

### 9.3. Tải CSV lên và tạo tài khoản

1. Chọn file CSV. Giao diện hiện tại dùng email domain `ctf.local`
2. Nhấn **Upload & Preview** / **Tải lên & Xem trước** — plugin hiển thị bản xem trước với username và password đã sinh
3. Kiểm tra username trong bản xem trước. Username có dạng `nguyen_van_an_p001`
4. Nhấn **Create Accounts** / **Tạo Tài Khoản** để tạo tài khoản

### 9.4. Tải thông tin đăng nhập

Sau khi tạo tài khoản thành công, nhấn **Download Credentials (Word)** / **Tải Về Thông Tin Đăng Nhập (Word)** để tải file `.docx` chứa các phiếu thông tin đăng nhập để in và phát cho người chơi.

---

## 10. Giám sát phiên đăng nhập (Session Monitoring)

### 10.1. Cấu hình

**Admin → Plugins → Single Session** → Settings (hoặc `/plugins/ctfd-single-session/admin/settings`)

| Cấu hình | Mô tả |
|---|---|
| Mode | `monitoring` (cho phép nhiều session, cảnh báo) hoặc `block` (chặn đăng nhập khi đã có phiên hoạt động) |
| Event Cooldown | Thời gian tối thiểu giữa hai sự kiện cùng loại của cùng người dùng (giây, mặc định: 300) |
| Heartbeat Interval | Tần suất cập nhật last_seen (giây, mặc định: 30) |

### 10.2. Sử dụng

- **Active Sessions**: Xem danh sách phiên đang hoạt động. Có thể buộc đăng xuất từng phiên hoặc tất cả phiên của một người dùng.
- **Security Events**: Xem và đánh dấu đã xử lý các sự kiện bảo mật (`multiple_sessions`, `login_blocked`).

---

## 11. Khắc phục sự cố

Các lệnh `docker compose` trong mục này chạy trong `src/CTFd/`.

### Lỗi kết nối Docker

**Triệu chứng**: Trang cấu hình Whale hiển thị lỗi "Unable to connect to Docker API".

**Giải pháp**:
- Kiểm tra Docker socket được mount: `docker compose exec ctfd ls -la /var/run/docker.sock`
- Kiểm tra GID trong `group_add` khớp với group docker trên host
- Kiểm tra Docker Swarm đã được khởi tạo: `docker info | grep Swarm`

### Lỗi kết nối FRP

**Triệu chứng**: Trang cấu hình Whale hiển thị lỗi "Unable to access frpc admin api".

**Giải pháp**:
- Kiểm tra frpc đang chạy: `docker compose ps frpc`
- Kiểm tra token giống nhau trong `frpc.ini` và `frps.ini`
- Xem log: `docker compose logs frpc`
- Kiểm tra FRP API URL trong Whale settings (mặc định: `http://frpc:7400`)

### Không tạo được container

**Triệu chứng**: Người chơi nhấn **Launch an instance** và nhận lỗi "Container creation failed".

**Giải pháp**:
- Kiểm tra Docker image tồn tại: `docker image ls | grep <image-name>`
- Kiểm tra Swarm node có label đúng: `docker node inspect $(docker node ls -q) | grep -A2 Labels`
- Kiểm tra Auto Connect Network trong Whale settings khớp với tên network thực tế: `docker network ls | grep containers`
- Xem log CTFd: `docker compose logs ctfd | tail -50`

### Hết cổng khả dụng

**Triệu chứng**: Lỗi "No available ports. Please wait for a few minutes."

**Giải pháp**:
- Mở rộng dải cổng trong Whale settings (Direct Port Minimum / Maximum)
- Mở rộng dải cổng trong `docker-compose.yml` (service `frps`, mục `ports`)
- Kiểm tra container cũ đã được dọn: **Admin → Plugins → Whale → Instances**

### Challenge không truy cập được

**Triệu chứng**: Container tạo thành công nhưng người chơi không truy cập được.

**Giải pháp**:
- **HTTP redirect**: Kiểm tra `subdomain_host` trong `frps.ini` và FRP HTTP Domain Suffix trong Whale settings
- **Direct redirect**: Kiểm tra port range được expose trong `docker-compose.yml` (service `frps`)
- Kiểm tra ứng dụng trong container bind vào `0.0.0.0` (không phải `127.0.0.1`)
- Kiểm tra `redirect_port` trong `challenge.yml` khớp với cổng mà dịch vụ bên trong image thực sự lắng nghe; nếu dùng `redirect_rules`, kiểm tra từng rule
