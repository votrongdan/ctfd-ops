# ctfd-ops

## Giới thiệu

ctfd-ops là một nền tảng tổ chức cuộc thi Capture The Flag (CTF) hoàn chỉnh, được xây dựng dựa trên [CTFd](https://github.com/CTFd/CTFd) và plugin [CTFd-Whale](https://github.com/frankli0324/ctfd-whale).

- [Cài đặt, cấu hình và chạy hệ thống](src/docs/installation.md)
- [Hướng dẫn sử dụng và demo 5 nhóm tính năng](src/docs/usage.md)
- [Tài liệu kiến trúc](src/docs/architecture.md)
- [Quay lại bản trước khi chuyển thư mục](src/docs/rollback.md)

### Vấn đề cần giải quyết

Khi tổ chức một cuộc thi CTF ở quy mô lớn (ví dụ: trong trường đại học hoặc sự kiện nội bộ), organizer gặp phải nhiều vấn đề mà CTFd và Whale gốc chưa giải quyết đầy đủ:

- **Tạo tài khoản hàng loạt**: CTFd không có workflow tự động để tạo hàng chục/hàng trăm tài khoản người chơi từ danh sách sinh viên, đồng thời phát credential cho từng người.
- **Giám sát session**: Không có cơ chế phát hiện hoặc chặn việc chia sẻ tài khoản (nhiều người dùng cùng một account).
- **Challenge multi-port**: Bài có cả web và SSH cần hai đường truy cập đến cùng một container. Whale gốc chỉ công bố một cổng cho mỗi môi trường.
- **Challenge templates**: Không có bộ mẫu chuẩn để challenge author nhanh chóng tạo challenge mới theo các loại lỗ hổng web phổ biến.

Project này mở rộng CTFd + Whale bằng cách thêm các plugin tùy chỉnh và sửa đổi Whale để giải quyết các vấn đề trên.

---

## Kiến trúc tổng quan

```
┌─────────────────────────────────────────────────────────────┐
│                        Nginx (:80)                          │
│                     Reverse Proxy                           │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│                      CTFd (:8000)                           │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────┐ │
│  │  CTFd-Whale  │  │  Account     │  │  Single Session   │ │
│  │  (modified)  │  │  Provisioning│  │  Monitor          │ │
│  └──────┬───────┘  └──────────────┘  └───────────────────┘ │
└─────────┼───────────────────────────────────────────────────┘
          │
   ┌──────▼──────┐     ┌──────────┐     ┌──────────────────┐
   │   Docker    │     │  FRP     │     │   Challenge      │
   │   Swarm     │◄───►│  (frps + │◄───►│   Containers     │
   │   Engine    │     │   frpc)  │     │   (per-user)     │
   └─────────────┘     └──────────┘     └──────────────────┘
          │
   ┌──────▼──────┐     ┌──────────┐
   │  MariaDB    │     │  Redis   │
   │  (database) │     │  (cache) │
   └─────────────┘     └──────────┘
```

---

## Technology Stack

| Thành phần | Công nghệ |
|---|---|
| Core Platform | CTFd (Python 3.11, Flask, Gunicorn) |
| Database | MariaDB 10.11 |
| Cache | Redis 4 |
| Container Orchestration | Docker Swarm |
| Reverse Proxy (CTFd) | Nginx |
| Reverse Proxy (Challenge containers) | FRP (frps + frpc) |
| Challenge Deployment | ctfcli |
| Containerization | Docker (multi-stage build) |

---

## Tính năng mở rộng

### 1. Môi trường và flag riêng cho từng người chơi

Khi người chơi chọn **Launch an instance**, CTFd-Whale tạo một Docker Swarm service riêng và truyền flag vào biến môi trường `FLAG`. Mỗi người chỉ có một môi trường tại một thời điểm. Với challenge dùng flag động, hệ thống chỉ chấp nhận flag của môi trường thuộc đúng người đang nộp và đúng challenge. Đây là khả năng kế thừa từ Whale; bản này bổ sung kiểm tra challenge khi chấm flag.

---

### 2. Multi-Port / Multi-Service Challenge *(Modification của Whale)*

**Vấn đề**: CTFd-Whale gốc chỉ hỗ trợ expose một port duy nhất cho mỗi challenge container (thông qua `redirect_type` + `redirect_port`). Điều này ngăn việc triển khai các challenge phức tạp có nhiều dịch vụ (ví dụ: HTTP trên port 8080 và SSH trên port 22 trong cùng một container).

**Giải pháp của project**: Mở rộng Whale bằng cách thêm field `redirect_rules` vào model `DynamicDockerChallenge` và field `ports` (JSON) vào model `WhaleContainer`. Khi `redirect_rules` được cấu hình, Whale sẽ:

- Parse danh sách rules (ví dụ: `"8080/http,22/direct"`)
- Allocate host port riêng cho mỗi direct rule
- Tạo FRP rule riêng cho từng port
- Render nhiều access URL/command cho người chơi

Backward compatibility được giữ nguyên: nếu `redirect_rules` trống, flow cũ (`redirect_type` + `redirect_port`) vẫn hoạt động bình thường.

**Lợi ích**: Challenge author có thể thiết kế challenge chạy nhiều dịch vụ trong cùng một container. Admin không cần cấu hình thủ công. Người chơi thấy nhiều access point trên giao diện.

**Files liên quan**: `models.py` (WhaleContainer.ports, redirect_rules), `utils/routers/frp.py` (FrpRouter.register/unregister/reload/access)

---

### 3. Session Monitoring *(Custom plugin — do project tự phát triển)*

**Vấn đề**: Trong CTF nội bộ, việc chia sẻ tài khoản (nhiều người dùng cùng 1 account) là hành vi gian lận phổ biến. CTFd không có cơ chế phát hiện hoặc ngăn chặn điều này.

**Giải pháp của project**: Plugin `ctfd-single-session` giám sát session đăng nhập với 2 chế độ:

- **Monitoring mode**: Cho phép nhiều session đồng thời nhưng tạo security event khi phát hiện. Admin thấy cảnh báo trên dashboard.
- **Block mode**: Chỉ cho phép 1 session active tại một thời điểm. Login mới bị từ chối khi đã có session đang hoạt động.

Plugin hoạt động bằng cách monkey-patch `login_user`/`logout_user` của CTFd để theo dõi session mà không cần sửa CTFd core. Dữ liệu session được lưu trong các bảng riêng trong database của CTFd (bảng `ssm_sessions`, `ssm_events`) và được reconcile với cache để xác định session thực sự active.

**Lợi ích**: Admin phát hiện gian lận chia sẻ tài khoản. Có thể force logout session hoặc toàn bộ session của một user. Security events có cooldown tránh flood.

**Files liên quan**: `src/CTFd/CTFd/plugins/ctfd-single-session/`

---

### 4. Account Provisioning *(Custom plugin — do project tự phát triển)*

**Vấn đề**: Khi tổ chức CTF nội bộ (ví dụ: cho lớp học hoặc sự kiện với danh sách người chơi cố định), admin phải tạo tay từng tài khoản. CTFd có chức năng import CSV nhưng không sinh username/password tự động và không xuất credential để phát cho người chơi.

**Giải pháp của project**: Plugin `ctfd-account-provisioning` cung cấp workflow hoàn chỉnh:

1. Admin upload file CSV chứa 2 cột: **Player ID** và **Name**
2. Plugin tự động sinh username (chuẩn hóa tên Unicode/tiếng Việt sang ASCII, kết hợp Player ID), password (10 ký tự, cryptographically secure), và email placeholder
3. Admin xem preview và xác nhận
4. Plugin tạo tài khoản trong CTFd (sử dụng cùng `UserSchema` mà CTFd dùng)
5. Admin tải về file `.docx` chứa credential cards để in và phát cho người chơi

**Lợi ích**: Giảm thời gian chuẩn bị từ hàng giờ xuống vài phút. Hỗ trợ tên tiếng Việt. Output credential dạng Word sẵn sàng in. Giao diện hiện tại xuất phiếu Word bằng tiếng Anh.

**Files liên quan**: `src/CTFd/CTFd/plugins/ctfd-account-provisioning/`

---

### 5. Challenge Templates *(Custom — do project tự phát triển)*

**Vấn đề**: Tạo challenge web containerized từ đầu tốn nhiều thời gian. Challenge author phải tự thiết lập Dockerfile, cấu hình flag injection, tương thích với Whale và ctfcli.

**Giải pháp của project**: Cung cấp 5 template sẵn sàng (Python/Flask) cho các loại lỗ hổng web phổ biến:

| Template | Loại lỗ hổng |
|---|---|
| `sqli-flask-sqlite` | SQL Injection |
| `xss-flask` | Review mã hiển thị và phòng ngừa XSS |
| `idor-flask` | IDOR / Broken Access Control |
| `ssti-flask` | Server-Side Template Injection |
| `file-upload-flask` | Mô phỏng thay tài liệu qua upload |

Mỗi template bao gồm: `challenge.yml` (metadata cho ctfcli), `Dockerfile`, `src/` (source code ứng dụng), `README.md`, và `solution/` (writeup + solve script).

Template là blueprint — challenge author copy thư mục, sửa source code, build Docker image, rồi deploy qua ctfcli. Flag không được hardcode; template đọc flag từ biến môi trường `$FLAG` do Whale inject.

**Lợi ích**: Giảm thời gian tạo challenge mới. Đảm bảo cấu trúc chuẩn và tương thích với Whale + ctfcli. Có solution/writeup đi kèm.

**Files liên quan**: [src/challenge-templates/](src/challenge-templates/README.md)

---

## Cấu trúc repository

```text
├── README.md
├── references/             # Dành cho tài liệu tham khảo; hiện để trống
└── src/
    ├── CTFd/               # Ứng dụng, plugin, Dockerfile và docker-compose.yml
    ├── challenge-templates/ # Các mẫu để tạo challenge mới
    ├── challenges/         # Các challenge demo và cấu hình ctfcli
    └── docs/               # Hướng dẫn cài đặt, sử dụng, kiến trúc và khôi phục
```

## Chạy bản demo đã cấu hình

Từ thư mục gốc repo:

```bash
docker compose -p ctfd -f src/CTFd/docker-compose.yml up -d
```

Mở [CTFd qua Nginx](http://localhost). Nếu dựng lần đầu, làm theo [hướng dẫn cài đặt](src/docs/installation.md) để chuẩn bị Swarm, Docker socket và FRP trước. Khi hệ thống đã chạy, dùng [hướng dẫn demo](src/docs/usage.md) để thử từng tính năng với tài khoản quản trị và người chơi.
