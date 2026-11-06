# Kiến trúc kỹ thuật

Tài liệu này mô tả kiến trúc của **ctfd-ops**. Các đường dẫn bắt đầu bằng `src/` được tính từ thư mục gốc repo. Xem [hướng dẫn cài đặt](installation.md) để triển khai hoặc [hướng dẫn sử dụng](usage.md) để chạy demo.

### Vị trí mã nguồn sau khi sắp xếp

```text
/
├── README.md
├── references/                       # Để trống; .gitkeep chỉ giữ thư mục trong Git
└── src/
    ├── CTFd/                         # App, Dockerfile, docker-compose.yml, conf/
    │   └── CTFd/plugins/             # Whale, monitoring, provisioning
    ├── challenge-templates/          # Mẫu cho người soạn challenge
    ├── challenges/                   # Các challenge demo
    └── docs/                         # Tài liệu của project
```

### Năm nhóm tính năng bổ sung so với CTFd

| Nhóm | Thành phần triển khai |
|---|---|
| Môi trường và flag riêng cho từng người dùng | `ctfd-whale`, kế thừa từ Whale upstream |
| Nhiều đường truy cập vào một môi trường challenge | `redirect_rules`, nhiều HTTP/TCP endpoint trong bản Whale của project |
| Session monitoring | `ctfd-single-session`: theo dõi, cảnh báo và tùy chọn chặn nhiều phiên |
| Account provisioning | `ctfd-account-provisioning`: nhập CSV, tạo tài khoản, xuất phiếu đăng nhập Word |
| Template challenge | `src/challenge-templates/`: mã nguồn, metadata, Dockerfile và lời giải mẫu |

Template challenge là tài nguyên để tạo đề, không phải một plugin độc lập. Năm nhóm trên được so sánh với CTFd nền; môi trường và flag riêng không phải tính năng do project viết mới từ đầu.

---

## 1. Kiến trúc tổng quan

```mermaid
graph TB
    subgraph "Docker Compose Stack"
        NGINX["Nginx :80"]
        CTFD["CTFd :8000"]
        DB["MariaDB :3306"]
        REDIS["Redis :6379"]
        FRPS["FRP Server :7987, :8001, :10000-10100"]
        FRPC["FRP Client :7400"]

        subgraph "CTFd Plugins"
            WHALE["ctfd-whale (modified)"]
            PROV["ctfd-account-provisioning"]
            SSM["ctfd-single-session"]
        end
    end

    subgraph "Dynamic Containers"
        C1["Challenge Container 1"]
        C2["Challenge Container 2"]
        CN["Challenge Container N"]
    end

    USER["Người chơi"] -->|HTTP :80| NGINX
    NGINX -->|proxy| CTFD
    CTFD --- WHALE
    CTFD --- PROV
    CTFD --- SSM
    CTFD -->|pymysql| DB
    CTFD -->|redis| REDIS
    WHALE -->|Docker API| SWARM["Docker Swarm"]
    WHALE -->|Admin API :7400| FRPC
    SWARM --> C1
    SWARM --> C2
    SWARM --> CN
    FRPC -->|:7987| FRPS
    FRPC -.->|ctfd_frp_containers network| C1
    FRPC -.->|ctfd_frp_containers network| C2
    FRPC -.->|ctfd_frp_containers network| CN
    USER -->|HTTP :8001| FRPS
    USER -->|TCP :10000-10100| FRPS
```

### Các component

| Component | Vai trò |
|---|---|
| **Nginx** | Reverse proxy cho CTFd, lắng nghe port 80 |
| **CTFd** | Core platform — quản lý user, challenge, scoring, plugin system |
| **MariaDB** | Lưu dữ liệu CTFd, Whale containers, SSM sessions/events và provisioning jobs đã mã hóa |
| **Redis** | Session cache, Whale port/network pool, SSM heartbeat throttle |
| **FRP Server (frps)** | Nhận traffic từ người chơi, forward tới challenge containers qua frpc |
| **FRP Client (frpc)** | Nhận config từ Whale, tạo tunnel tới challenge containers |
| **Docker Swarm** | Orchestrate challenge containers dưới dạng services |
| **Challenge Containers** | Môi trường cô lập per-user chứa ứng dụng có lỗ hổng |

### Networks

| Network | Driver | Mục đích |
|---|---|---|
| `default` | bridge | Giao tiếp chung (nginx, ctfd, frps) |
| `internal` | bridge (internal) | CTFd ↔ DB, CTFd ↔ Redis (không expose ra ngoài) |
| `frp_connect` | bridge (internal) | CTFd ↔ frpc, frpc ↔ frps |
| `frp_containers` | overlay (internal, attachable) | frpc ↔ challenge containers (subnet `172.2.0.0/16`) |

Tên trong bảng là khóa Compose. Với Compose project `ctfd`, tên mạng Docker thực tế là `ctfd_default`, `ctfd_internal`, `ctfd_frp_connect`, `ctfd_frp_containers`. Cấu hình Whale `docker_auto_connect_network` phải khớp tên mạng thực tế `ctfd_frp_containers`; đổi vị trí thư mục không được làm lệch tên project/mạng này. FRPS dùng cổng `7987` trong mạng Compose; cổng này không được publish ra host trong cấu hình hiện tại.

---

## 2. CTFd Core

CTFd là framework nền tảng, cung cấp:
- Quản lý user, team, challenge, flag, scoring
- Plugin system: plugins đặt trong `src/CTFd/CTFd/plugins/`, mỗi plugin có `load(app)` entry point
- REST API (`CTFd_API_v1`)
- Web UI (Jinja2 templates)

Dockerfile sử dụng multi-stage build. Stage build cài dependencies (bao gồm `requirements.txt` của từng plugin). Stage release chạy Gunicorn với user `ctfd` (UID 1001).

Entry point (`src/CTFd/docker-entrypoint.sh`): chờ database, chạy `flask db upgrade` (migration) rồi khởi động Gunicorn.

Các plugin dùng chung `src/CTFd/CTFd/plugins/_lifecycle.py`: khóa liên tiến trình bằng MariaDB/MySQL `GET_LOCK`, PostgreSQL advisory lock hoặc file lock cho SQLite; khóa được giải phóng khi kết nối/tiến trình kết thúc. Helper `additive_upgrade()` áp dụng migration bổ sung cột theo cách có thể chạy lại. Khóa này phối hợp thao tác giữa worker; transaction của từng nghiệp vụ vẫn do caller quản lý.

---

## 3. CTFd-Whale Plugin

### 3.1. Cấu trúc module

Đường dẫn: `src/CTFd/CTFd/plugins/ctfd-whale/`.

```text
ctfd-whale/
├── __init__.py          # Plugin load, blueprint, APScheduler
├── models.py            # WhaleConfig, WhaleRedirectTemplate, DynamicDockerChallenge, WhaleContainer
├── api.py               # REST API endpoints (user + admin)
├── challenge_type.py    # DynamicValueDockerChallenge class, flag validation
├── decorators.py        # challenge_visible, frequency_limited
└── utils/
    ├── docker.py        # Docker Swarm service creation/removal
    ├── control.py       # ControlUtil: add/remove/renew container
    ├── db.py            # DBContainer, DBRedirectTemplate queries
    ├── cache.py         # CacheProvider (Redis + Filesystem fallback)
    ├── setup.py         # Default configs, redirect templates
    ├── checks.py        # Health checks
    ├── redirects.py     # Parse rules, subdomain riêng cho từng HTTP port
    └── routers/
        ├── __init__.py  # Router factory (singleton)
        ├── base.py      # BaseRouter interface
        ├── frp.py       # FrpRouter implementation
        └── trp.py       # TrpRouter (alternative TLS router)
```

### 3.2. Model layer

**`DynamicDockerChallenge`** — kế thừa `DynamicChallenge` (dynamic scoring):
- `docker_image`: tên Docker image (string hoặc JSON cho grouped containers)
- `redirect_type`: loại redirect (`http` hoặc `direct`) — dùng cho single-port
- `redirect_port`: port bên trong container — dùng cho single-port
- `redirect_rules`: chuỗi multi-port rules (ví dụ: `"8080/http,22/direct"`) — **modification của project**
- `memory_limit`, `cpu_limit`: resource limits

**`WhaleContainer`** — lưu trạng thái container đang chạy:
- `user_id`, `challenge_id`: gắn container với user và challenge
- `uuid`: identifier duy nhất
- `flag`: per-user flag (sinh khi tạo container)
- `port`: allocated host port (single-port)
- `ports`: JSON mapping `{"container_port": host_port}` cho các rule TCP (multi-port) — **modification của project**
- `start_time`, `renew_count`, `status` (`0`: đang tạo, `1`: hoạt động, `-1`: cần dọn dẹp lại)

**`WhaleRedirectTemplate`** — template Jinja2 cho FRP config và access URL:
- `key`: loại redirect (`http`, `direct`)
- `frp_template`: template FRP config
- `access_template`: template hiển thị cho user

Model vẫn cung cấp `frp_config`/`user_access` từ template. Router FRP hiện tại dựng config và chuỗi truy cập trực tiếp trong `FrpRouter.reload()`/`access()`; không nên giả định sửa template sẽ thay mọi đường hiển thị của router này.

### 3.3. Challenge type

Class `DynamicValueDockerChallenge` (file `challenge_type.py`) đăng ký challenge type `dynamic_docker` với CTFd.

Method `attempt()` xử lý flag validation:
1. Kiểm tra static flags trong CTFd trước (nếu có)
2. Nếu không có static flag, tìm `WhaleContainer` của user cho challenge hiện tại
3. Query giới hạn theo cả `user_id` và `challenge_id`, rồi so sánh submission đã bỏ khoảng trắng hai đầu với `container.flag`
4. Nếu không còn bản ghi instance thì từ chối flag động; tạo lại instance sẽ sinh flag mới

---

## 4. FRP Network Layer

FRP (Fast Reverse Proxy) tạo tunnel từ bên ngoài tới challenge containers trong Docker overlay network.

```mermaid
graph LR
    USER["Người chơi"] -->|"HTTP :8001 hoặc TCP :10000-10100"| FRPS["FRP Server"]
    FRPS -->|tunnel :7987| FRPC["FRP Client"]
    FRPC -->|overlay network| CC["Challenge Container<br/>user_id-uuid"]
```

### Redirect types

- **`http`**: FRP tạo HTTP vhost. Với template subdomain mặc định, endpoint HTTP đầu tiên là `http://<uuid>.<domain_suffix>:<http_port>/`; HTTP port tiếp theo dùng `<uuid>-p<container_port>` để tránh trùng hostname
- **`direct`**: FRP tạo TCP tunnel. Người chơi truy cập qua `nc <ip> <allocated_port>`

### Cách Whale quản lý FRP

Whale gửi config qua FRP Client Admin API; frpc tiếp nhận và reload cấu hình:
1. Đọc `whale:frp_config_template`; nếu chưa có phần `[common]`, gọi `GET /api/config` và lưu làm template
2. `PUT /api/config` — ghi toàn bộ config mới (common + tất cả rules)
3. `GET /api/reload` — reload frpc

Mỗi lần register/unregister container, Whale **rebuild toàn bộ config** từ database (method `FrpRouter.reload()`) dưới khóa `whale-routing`. Khi đăng ký, router thêm instance đang tạo vào config; khi xóa, router loại instance đó trước khi trả port về pool.

---

## 5. Workflow: Challenge Container Creation

```mermaid
sequenceDiagram
    participant U as Người chơi
    participant API as Whale API
    participant CTRL as ControlUtil
    participant DB as Database
    participant DK as DockerUtils
    participant FRP as FrpRouter

    U->>API: POST /api/v1/plugins/ctfd-whale/container?challenge_id=X
    API->>API: Kiểm tra auth, challenge visible, frequency limit
    API->>CTRL: try_remove_container(user_id) (xóa container cũ nếu có)
    API->>CTRL: try_add_container(user_id, challenge_id)
    CTRL->>CTRL: Acquire lifecycle_lock("whale-routing")
    CTRL->>DB: Kiểm tra instance cũ đã dọn và giới hạn container
    CTRL->>DB: create_container_record(user_id, challenge_id)
    Note over DB: Sinh UUID, flag (Jinja2), lưu status=0
    CTRL->>DK: add_container(container)
    DK->>DK: Chọn node (label matching)
    DK-->>DK: docker.services.create()<br/>env=FLAG, network=ctfd_frp_containers
    CTRL->>FRP: register(container)
    FRP->>FRP: Allocate host port (từ Redis pool)
    FRP->>DB: Lưu port/ports vào WhaleContainer
    FRP->>FRP: reload() — rebuild toàn bộ FRP config
    FRP-->>FRP: PUT /api/config + GET /api/reload
    CTRL->>DB: status=1, commit
    CTRL-->>API: success
    API-->>U: Container created

    U->>API: GET /api/v1/plugins/ctfd-whale/container?challenge_id=X
    API-->>U: user_access URL, remaining_time
```

### Chi tiết từng bước

1. **User request**: POST tới `/api/v1/plugins/ctfd-whale/container`
2. **Decorators**: `@authed_only`, `@challenge_visible`, `@frequency_limited` (cooldown 5 giây, Redis lock)
3. **Remove old**: Xóa container cũ của user (mỗi user chỉ có 1 container)
4. **Lifecycle lock**: Khóa `whale-routing` tuần tự hóa tạo/xóa instance, cấp port và reload FRP; Redis vẫn phục vụ pool và giới hạn tần suất request
5. **DB record**: Tạo `WhaleContainer` với UUID, flag và `status=0`, lưu trước khi gọi Docker
6. **Docker**: Tạo Swarm service với env `FLAG=<generated_flag>`, attach vào mạng được cấu hình là `ctfd_frp_containers`
7. **Router register**: Cấp từng TCP port, commit reservation vào DB, rebuild FRP config; chỉ sau khi thành công mới chuyển `status=1`
8. **Cleanup on error**: Đánh dấu `status=-1` và thử dọn. Nếu FRP/Docker chưa dọn được, giữ bản ghi cùng reservation để lần sau tiếp tục; không trả port khi route cũ còn có thể hoạt động

### Container destruction

Container bị destroy khi:
- Người chơi nhấn **Destroy this instance** (DELETE API)
- Container hết timeout (APScheduler kiểm tra mỗi 10 giây)
- Admin xóa thủ công
- Lần tạo/xóa trước bị gián đoạn, để lại trạng thái `0` hoặc `-1` cho scheduler xử lý lại

Flow: `Router.unregister()` (reload FRP không còn route của instance, xóa reservation trong DB rồi trả port) → `DockerUtils.remove_container()` (remove Swarm service) → xóa bản ghi và commit. Nếu dọn thất bại sau các lần thử, giữ `status=-1`.

---

## 6. Multi-Port Support (Modification của project)

### 6.1. Tổng quan

Đây là modification chính của project đối với CTFd-Whale upstream. Cho phép một challenge expose nhiều port với các redirect type khác nhau.

### 6.2. Cấu hình

Trong `challenge.yml`, đặt `redirect_rules` dưới `extra`; trong CTFd admin, dùng trường **Frp Redirect Rules (Multi-Port)**. Phần hỗ trợ nhiều cổng nằm trong router **FRP**; router TRP không đọc danh sách `redirect_rules`.

```yaml
extra:
  redirect_rules: "8080/http,22/direct"
```

`utils/redirects.py` chuẩn hóa số port, loại bỏ rule trùng và chỉ chấp nhận port `1..65535` với loại `http` hoặc `direct`. Nhiều HTTP rule có hostname riêng; nhiều TCP rule có host port riêng.

### 6.3. Flow chi tiết

```mermaid
sequenceDiagram
    participant CTRL as ControlUtil
    participant FRP as FrpRouter
    participant CACHE as CacheProvider
    participant DB as Database
    participant FRPC as FRP Client API

    CTRL->>FRP: register(container)
    FRP->>FRP: Parse redirect_rules: ["8080/http", "22/direct"]

    loop Mỗi rule
        FRP->>FRP: Split port/type
        alt type == "direct"
            FRP->>CACHE: get_available_port()
            CACHE-->>FRP: host_port (ví dụ: 10042)
            FRP->>DB: container.ports["22"] = 10042, commit reservation
        else type == "http"
            Note over FRP: Không cần allocate port
        end
    end

    FRP->>FRP: reload(include=container)

    Note over FRP: Rebuild config cho TẤT CẢ alive containers

    loop Mỗi alive container
        alt Có redirect_rules
            loop Mỗi rule
                FRP->>FRP: Tạo FrpRule với tên unique:<br/>"{type}_{user_id}_{uuid}_{port}"
                alt direct
                    FRP->>FRP: remote_port = container.ports[port]
                else http
                    FRP->>FRP: subdomain = http_subdomain(container, port)
                end
            end
        else Single port (backward compatible)
            FRP->>FRP: Tạo FrpRule bình thường
        end
    end

    FRP->>FRPC: PUT /api/config (common + all rules)
    FRP->>FRPC: GET /api/reload
```

### 6.4. Access URL rendering

Khi user GET container info, `FrpRouter.access()` render access strings:
- `direct` rule: `nc <frp_direct_ip> <allocated_port>`
- `http` rule: `<a href="http://<subdomain>.<domain>:<port>/">Link to the Challenge (<container_port>)</a>`

Nhiều access strings được nối bằng `<br>` và hiển thị trên giao diện challenge.

### 6.5. Cleanup

`FrpRouter.unregister()` reload FRP config, loại instance đang xóa trước. Sau khi reload thành công, router xóa reservation khỏi DB rồi trả các port trong `container.ports` và `container.port` về pool. Pool có thể được dựng lại từ các reservation còn lưu trong database khi khởi tạo.

### 6.6. Backward compatibility

Toàn bộ logic kiểm tra `container.challenge.redirect_rules` trước. Nếu field này trống/null, flow cũ qua `redirect_type` + `redirect_port` + `container.port` (single port) được sử dụng. Không ảnh hưởng challenge đã tồn tại.

---

## 7. Per-User Flag

> Đây là tính năng có sẵn của CTFd-Whale upstream.

### Tạo flag

Flag được sinh trong `WhaleContainer.__init__()` (file `models.py`):

```python
self.flag = Template(get_config(
    'whale:template_chall_flag', '{{ "flag{"+uuid.uuid4()|string+"}" }}'
)).render(container=self, uuid=uuid, random=random, get_config=get_config)
```

Template mặc định: `flag{<random-uuid>}`. Admin có thể tùy chỉnh template trong Whale settings.

### Truyền vào container

Flag được truyền qua biến môi trường `FLAG` khi tạo Docker Swarm service (file `docker.py`):

```python
env={'FLAG': container.flag}
```

Challenge application đọc `os.environ['FLAG']` và sử dụng (ví dụ: lưu vào database, render trên page).

### Validation

File `challenge_type.py`, method `attempt()`:
1. Nếu challenge có static flags (Flags table) → kiểm tra static flags trước
2. Nếu không có static flag → tìm WhaleContainer của user cho challenge_id hiện tại
3. So sánh submission đã `.strip()` với `container.flag` (exact match). Muốn dùng flag riêng phải để danh sách static flags rỗng; thêm static flag sẽ chuyển sang nhánh kiểm tra static

---

## 8. Account Provisioning Plugin

### 8.1. Kiến trúc

Đường dẫn: `src/CTFd/CTFd/plugins/ctfd-account-provisioning/`.

```text
ctfd-account-provisioning/
├── __init__.py                    # Plugin load
├── config.py                      # Default configs
├── routes.py                      # Blueprint: upload, provision, download
├── models.py                      # ProvisioningJob model (encrypted DB storage)
├── services/
│   ├── csv_parser.py              # Parse CSV (Player ID + Name)
│   ├── username_generator.py      # Unicode → ASCII username
│   ├── password_generator.py      # Secure password generation
│   ├── participant_validator.py   # Validation + email generation
│   ├── ctfd_import_adapter.py     # CTFd UserSchema import
│   ├── document_generator.py     # Word .docx generation
│   ├── provisioning_service.py   # Orchestrator
│   └── storage.py                # Encrypted DB persistence (ProvisioningJob)
├── i18n/                          # EN + VI translations
├── templates/                     # Admin UI
└── assets/                        # CSS/JS
```

### 8.2. Workflow

```mermaid
flowchart TD
    A["Admin upload CSV"] --> B["csv_parser.py<br/>Parse Player ID + Name"]
    B -->|Error| ERR["Trả về lỗi"]
    B -->|Success| C["username_generator.py<br/>Normalize Unicode → ASCII<br/>Format: name_playerid"]
    C --> D["password_generator.py<br/>10 chars, secure, no ambiguous"]
    D --> E["participant_validator.py<br/>Tạo email, validate"]
    E --> F["Mã hóa preview và lưu DB<br/>Gắn owner admin + TTL<br/>Trả token cho client"]
    F --> G["Admin xem preview,<br/>nhấn Confirm"]
    G --> H["ctfd_import_adapter.py<br/>UserSchema.load() → db.session.add()"]
    H -->|Savepoint cho từng user| I{"Thành công?"}
    I -->|Yes| J["ImportSuccess<br/>(name, username, email, password, user_id)"]
    I -->|No| K["ImportFailure<br/>(errors từ UserSchema)"]
    J --> L["Commit chung tài khoản + kết quả mã hóa<br/>state=complete; retry dùng lại kết quả"]
    K --> L
    L --> M["Admin yêu cầu download"]
    M --> N["Tạo .docx lần đầu, lưu mã hóa trong job<br/>Tải lại được đến khi hết TTL"]
```

### 8.3. Chi tiết implementation

**CSV Parser** (`csv_parser.py`): Yêu cầu 2 cột header: "Player ID" và "Name" (case-insensitive). Sử dụng `csv.reader` với encoding `utf-8-sig`.

**Username Generator** (`username_generator.py`):
1. Thay `đ/Đ` → `d/D` (Vietnamese special)
2. NFKD normalization → remove combining marks
3. Lowercase, replace spaces/hyphens → underscore
4. Remove non-alphanumeric
5. Kết hợp: `{normalized_name}_{safe_player_id}`
6. Kiểm tra trùng với existing DB usernames

**Password Generator** (`password_generator.py`): `secrets` module, loại bỏ ký tự dễ nhầm (0, O, 1, l, I), đảm bảo có uppercase + lowercase + digit.

**Import Adapter** (`ctfd_import_adapter.py`): Sử dụng `UserSchema().load()` và đặt `verified=True`, `hidden=False`. Luồng provisioning gọi `import_users(..., commit=False)`: mỗi user có savepoint để ghi nhận lỗi riêng, sau đó **một transaction commit cả tài khoản thành công và kết quả job đã mã hóa**. Nếu worker chết trước commit, transaction rollback; nếu đã commit, xác nhận lại cùng token trả kết quả đã lưu mà không tạo tài khoản lần nữa. Chế độ `commit=True` của adapter vẫn tồn tại nhưng không phải luồng xác nhận trên giao diện.

**Document Generator** (`document_generator.py`): Tạo file Word (.docx) bằng `python-docx`. Mỗi account là 1 table card với header, name, username, password, note. File chỉ được tạo khi download lần đầu; lỗi render không làm mất kết quả tạo tài khoản. Lần tải tiếp theo dùng lại nội dung đã mã hóa trong job và trả stream mới.

**Storage**: Preview, kết quả tài khoản và document output lưu trong bảng `account_provisioning_jobs` dưới dạng encrypted blob (Fernet). Token được tra bằng SHA-256 cùng `owner_id`, vì vậy admin chỉ đọc job của mình. Encryption key độc lập với cookie `SECRET_KEY`: được tự sinh tại `UPLOAD_FOLDER/.account-provisioning.key`, hoặc đặt bằng config/biến môi trường `ACCOUNT_PROVISIONING_KEY`. Trong Compose hiện tại, file key nằm trên host tại `src/CTFd/.data/CTFd/uploads/.account-provisioning.key`.

Preview có TTL mặc định 1 giờ; kết quả hoàn tất và tài liệu có TTL mặc định 24 giờ. Cleanup chạy khi truy cập nghiệp vụ (upload, xác nhận, tải hoặc danh sách khôi phục), không phải một timer xóa đúng giây hết hạn. Tải tài liệu không tiêu thụ token. Dữ liệu phục hồi tồn tại qua restart nếu giữ database và encryption key; tài khoản đã tạo vẫn tồn tại sau khi job hết TTL.

---

## 9. Single Session Monitor Plugin

### 9.1. Kiến trúc

Đường dẫn: `src/CTFd/CTFd/plugins/ctfd-single-session/`.

```text
ctfd-single-session/
├── __init__.py              # Plugin load
├── config.py                # Constants, defaults
├── models.py                # SSMSession, SSMEvent
├── session_tracker.py       # Session lifecycle
├── session_interface.py     # Theo dõi thời điểm CTFd thực sự lưu session
├── hooks.py                 # Monkey-patch login/logout, before_request
├── event_service.py         # Security events with cooldown
├── routes.py                # Admin blueprint (HTML + JSON API)
├── templates/               # Admin UI (sessions, events, settings)
└── assets/                  # CSS/JS
```

### 9.2. Database models

**`SSMSession`** (`ssm_sessions`):
- `user_id`, `session_hash` (SHA-256 của session ID), `cache_key`
- `lifecycle` (hash của SECRET_KEY), `pending_until` (reservation chờ lưu session)
- `created_at`, `last_seen_at`, `is_active`
- Index: `(user_id, is_active)` cho query nhanh

**`SSMEvent`** (`ssm_events`):
- `user_id`, `username`, `event_type` (`multiple_sessions` hoặc `login_blocked`)
- `session_count`, `sessions_info` (JSON)
- `resolved`, `resolved_at`, `resolved_by`

Plugin không lưu/hiển thị địa chỉ IP hoặc User-Agent. `sessions_info` chứa thời điểm tạo và lần hoạt động gần nhất, không xác định thiết bị. Đây là giám sát **phiên đăng nhập CTFd**, không ghi lại thao tác bên trong container challenge. API-token requests được bỏ qua trong login tracking và heartbeat.

### 9.3. Monitoring Mode flow

```mermaid
sequenceDiagram
    participant U as User
    participant AUTH as CTFd Auth
    participant HOOK as wrapped_login_user
    participant ST as SessionTracker
    participant ES as EventService

    U->>AUTH: POST /login (credentials)
    AUTH->>AUTH: Validate credentials
    AUTH->>HOOK: login_user(user)
    HOOK->>HOOK: Call original login_user
    HOOK->>ST: register_session(user_id, session_id)
    ST->>ST: Hash session ID (SHA-256)
    ST-->>ST: INSERT SSMSession, lifecycle trong DB<br/>pending_until = now + 60s
    HOOK->>ST: get_active_sessions(user_id)
    ST-->>HOOK: [session1, session2, ...]

    alt Nhiều hơn 1 active session
        HOOK->>ES: create_multi_session_event(user_id, sessions)
        ES->>ES: Kiểm tra cooldown (300s default)
        alt Không trong cooldown
            ES-->>ES: INSERT SSMEvent (type=multiple_sessions)
        end
    end
    Note over AUTH,ST: TrackedSessionInterface xác nhận sau khi CTFd lưu session<br/>Xóa pending_until; lỗi lưu thì vô hiệu hóa reservation
```

### 9.4. Block Mode flow

```mermaid
sequenceDiagram
    participant U as User
    participant GATE as ssm_block_mode_gate
    participant ST as SessionTracker
    participant ES as EventService
    participant AUTH as CTFd Auth

    U->>GATE: POST /login
    GATE->>GATE: Validate credentials (same logic as CTFd)

    alt Credentials invalid
        GATE-->>AUTH: return None (let CTFd handle)
    else Credentials valid
        GATE->>ST: has_active_session(user_id)
        alt Có active session
            GATE->>ES: create_login_blocked_event(user_id)
            GATE-->>U: Render login.html với error message
        else Không có active session
            GATE-->>AUTH: return None (proceed)
            AUTH->>AUTH: wrapped_login_user → register_session_atomic
            Note over AUTH: lifecycle_lock theo user<br/>Kiểm tra lần nữa trước khi tạo reservation
        end
    end
```

### 9.5. Session validation

`SessionTracker.is_session_valid()` kiểm tra trạng thái hoạt động, lifecycle và trạng thái lưu session:

1. **Trạng thái**: bản ghi đã bị force logout/đánh dấu inactive không hợp lệ.
2. **App lifecycle**: `record.lifecycle` phải khớp hash `SECRET_KEY` hiện tại (có fallback cho record cũ). Restart giữ cùng key không tự làm mất phiên; đổi key làm cookie cũ không hợp lệ.
3. **Session thực tế**: session trong cache phải deserialize được và thuộc đúng `user_id`; một request đã mở phiên hợp lệ trước khi cache hết TTL vẫn được phép hoàn thành theo chính sách của CTFd.
4. **Reservation**: login mới có tối đa 60 giây chờ session được lưu. `TrackedSessionInterface.save_session()` kiểm tra lại dưới khóa theo user, gọi session interface gốc, rồi hoàn tất reservation. Nếu đã bị thu hồi hoặc lưu thất bại thì không công bố thêm một phiên hợp lệ.

Plugin không áp hạn cứng theo `created_at + PERMANENT_SESSION_LIFETIME`; TTL của session vẫn do CTFd/cache quản lý. Record legacy chỉ được chấp nhận bù lifecycle khi request chứng minh cookie/session tương ứng còn hợp lệ.

### 9.6. Heartbeat

`ssm_session_heartbeat` (before_request): cập nhật `last_seen_at` với throttle qua Redis key `ssm:hb:{sid_hash}` (mặc định 30 giây).

### 9.7. Admin actions

- Force logout session: xóa cache key + mark `is_active=False`
- Force logout all sessions of user
- Resolve security event

---

## 10. Challenge Templates

### 10.1. Cấu trúc

Templates nằm trong `src/challenge-templates/`. Mỗi template là một thư mục chứa:

```
template-name/
├── challenge.yml    # Metadata cho ctfcli (type: dynamic_docker)
├── Dockerfile       # Build environment
├── src/             # Source code ứng dụng (chứa lỗ hổng)
├── README.md        # Hướng dẫn cho challenge author
└── solution/        # Writeup + solve script
```

### 10.2. Quan hệ giữa các component

```mermaid
flowchart LR
    TMPL["Challenge Template<br/>(blueprint)"]
    -->|"cp -r"| CHAL["Mã nguồn challenge<br/>đã tùy chỉnh"]
    CHAL -->|"docker build"| IMG["Docker Image"]
    CHAL -->|"ctf challenge install"| CTFD["CTFd<br/>(metadata)"]
    IMG -->|"Whale runtime"| CONT["Per-user Container"]
    CTFD -.->|"docker_image ref"| CONT
```

### 10.3. Workflow

Các bước sau bắt đầu từ thư mục gốc repo. Cài gói `ctfcli` và cấu hình công cụ `ctf` theo [hướng dẫn cài đặt](installation.md) trước khi đăng challenge:

1. Copy template: `cp -r src/challenge-templates/sqli-flask-sqlite src/challenges/my-sqli`.
2. Sửa `src/challenges/my-sqli/challenge.yml`: tên, mô tả, `extra.docker_image: my-sqli:latest` và các redirect port/rule.
3. Sửa ứng dụng trong `src/challenges/my-sqli/src/` cùng lời giải tương ứng.
4. Build image: `docker build -t my-sqli:latest src/challenges/my-sqli`.
5. Từ gốc repo, chạy `cd src/challenges` rồi `ctf challenge install my-sqli/challenge.yml`. Khi cập nhật metadata của bài đã cài, chạy `ctf challenge sync my-sqli/challenge.yml` từ cùng thư mục.
6. Whale lấy `docker_image` đã lưu trong CTFd để tạo instance khi người dùng bấm **Launch an instance**. Image phải có trên node chạy challenge hoặc registry mà node truy cập được; import metadata không tự build image.

### 10.4. Flag injection

Ứng dụng template đọc `$FLAG` do Whale truyền vào (ví dụ: insert vào database, render trên page ẩn). Một số template có flag mặc định để chạy độc lập khi thiếu biến môi trường; đó không phải flag per-user khi chạy qua Whale. Giữ đường đọc `$FLAG` và không thêm static flag vào metadata nếu cần kiểm tra flag riêng.

---

## 11. Database Schema (Custom models)

### Whale models (bảng do Whale tạo)

| Bảng | Mô tả |
|---|---|
| `whale_config` | Model key-value còn được giữ trong plugin; cấu hình runtime được đọc/ghi qua CTFd `get_config`/`set_config` với prefix `whale:` |
| `whale_redirect_template` | FRP/access templates (http, direct) |
| `dynamic_docker_challenge` | Extends dynamic_challenge (docker_image, redirect_type, redirect_port, redirect_rules, ...) |
| `whale_container` | Instance đang tạo/hoạt động/chờ dọn (user_id, challenge_id, uuid, flag, port, ports, status, start_time, ...) |

### SSM models (bảng do Single Session Monitor tạo)

| Bảng | Mô tả |
|---|---|
| `ssm_sessions` | Session lifecycle (user_id, session_hash, cache_key, lifecycle, pending_until, is_active, last_seen_at) |
| `ssm_events` | Security events (event_type, session_count, resolved) |

### Account Provisioning models

| Bảng | Mô tả |
|---|---|
| `account_provisioning_jobs` | Encrypted provisioning job data (token_hash, owner_id, payload, expires_at) |

Plugin sử dụng CTFd `Users` model qua `UserSchema` để tạo user accounts, và lưu preview/kết quả/document tạm thời trong bảng riêng với encryption (Fernet), owner và TTL.

---

## 12. Infrastructure

### Docker Compose services

File: `src/CTFd/docker-compose.yml`. Các đường bind mount được giải quyết tương đối với thư mục `src/CTFd/`. CTFd cũng publish trực tiếp cổng `8000` trên host; Nginx cung cấp cổng `80`.

```yaml
services:
  ctfd:        # Python/Flask app, mount Docker socket
  nginx:       # Reverse proxy (:80 → ctfd:8000)
  db:          # MariaDB 10.11
  cache:       # Redis 4
  frps:        # FRP server (expose :8001, :10000-10100)
  frpc:        # FRP client (admin API :7400)
  permissions: # Alpine init container (chown volumes, exits)
```

### Volume mounts

| Mount | Mục đích |
|---|---|
| `src/CTFd/.data/CTFd/logs` | CTFd log files |
| `src/CTFd/.data/CTFd/uploads` | CTFd uploads và key mã hóa provisioning |
| `src/CTFd/.data/mysql` | MariaDB data |
| `src/CTFd/.data/redis` | Redis data |
| `/var/run/docker.sock` | Docker API socket (mounted vào CTFd container) |
| `src/CTFd/conf/frp` | FRP config files |
| `src/CTFd/conf/nginx/http.conf` | Nginx config |
| `src/CTFd/` → `/opt/CTFd:ro` | CTFd source code (read-only) |

### Workers

`WORKERS=1` trong `src/CTFd/docker-compose.yml`. Whale sử dụng file lock (`/tmp/ctfd_whale.lock`) để chọn worker chạy APScheduler trong container CTFd (auto-clean instance hết hạn hoặc chưa dọn xong mỗi 10 giây). Các thao tác vòng đời của Whale, SSM và provisioning còn được phối hợp qua `lifecycle_lock` nói trên.
