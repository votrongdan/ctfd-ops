# Plugin CTFd Account Provisioning

Plugin tự động tạo tài khoản cho người chơi trong các cuộc thi CTF ngoại tuyến. Quản trị viên tải lên tệp CSV chứa mã và họ tên người chơi. Plugin tạo username và mật khẩu, nhập các tài khoản vào CTFd rồi xuất tài liệu Word chứa thông tin đăng nhập để in.

## Tính năng

- **Chỉ cần tải tệp lên một lần.** Tải danh sách người chơi dạng CSV lên, xem trước, xác nhận rồi tải xuống thông tin đăng nhập.
- **Tạo username tự động.** Chuyển họ tên Unicode, kể cả tên tiếng Việt, thành chuỗi ASCII rồi kết hợp với mã người chơi. Ví dụ, `Nguyễn Văn An` + `P001` → `nguyen_van_an_p001`.
- **Tạo mật khẩu an toàn.** Dùng module `secrets` của Python để sinh mật khẩu an toàn về mặt mật mã và dễ nhập bằng tay.
- **Xử lý username trùng lặp.** Tự động thêm số thứ tự, chẳng hạn `nguyen_van_an_p001` và `nguyen_van_an_p001_1`.
- **Nhập tài khoản bằng cơ chế của CTFd.** Dùng `UserSchema` để kiểm tra dữ liệu và các thao tác cơ sở dữ liệu của CTFd để lưu tài khoản.
- **Xuất thẻ thông tin đăng nhập để in.** Tạo tài liệu Word có các thẻ viền riêng, mỗi thẻ ghi họ tên, username và mật khẩu.
- **Hỗ trợ hai ngôn ngữ.** Giao diện và tài liệu xuất ra có cả tiếng Việt và tiếng Anh.
- **Giới hạn quyền truy cập cho quản trị viên.** Dùng decorator `@admins_only` của CTFd và cơ chế bảo vệ CSRF.

## Yêu cầu

- CTFd 3.x (đã kiểm tra với phiên bản 3.8.6)
- Python 3.11+
- Gói Python bổ sung `python-docx>=1.1.0`

## Cài đặt

1. Sao chép thư mục `ctfd-account-provisioning` vào `CTFd/CTFd/plugins/`.

```bash
cp -r ctfd-account-provisioning /path/to/CTFd/CTFd/plugins/
```

2. Cài đặt các gói phụ thuộc.

```bash
pip install python-docx
```

3. Khởi động lại CTFd để hệ thống tự động nạp plugin.

4. Mở plugin qua **Admin Panel → Plugins → Account Provisioning** hoặc truy cập trực tiếp `/plugins/ctfd-account-provisioning/admin`.

## Định dạng CSV đầu vào

Tệp đầu vào phải có đuôi `.csv` và chứa hai cột **`Player ID`** và **`Name`**. Plugin chấp nhận cả chữ hoa lẫn chữ thường trong tên cột.

| Player ID | Name |
|---|---|
| P001 | Nguyễn Văn An |
| P002 | Trần Thị Bình |
| P003 | Lê Quốc Việt |
| P004 | John Smith |
| P005 | Alice Johnson |

Dùng các lệnh sau để tạo tệp mẫu.

```bash
cd CTFd/plugins/ctfd-account-provisioning
python create_sample.py
```

### Quy tắc kiểm tra dữ liệu

- Tệp `.csv` phải hợp lệ và dùng mã hóa UTF-8, có thể kèm BOM.
- Tệp phải chứa cả hai cột `Player ID` và `Name`.
- Plugin bỏ qua các dòng trống.
- Plugin loại bỏ khoảng trắng ở đầu và cuối mỗi giá trị.
- Plugin báo lỗi nếu dòng có ô `Name` hoặc `Player ID` để trống.
- Plugin báo lỗi nếu một `Player ID` xuất hiện nhiều lần trong cùng tệp.

## Tạo username

| Mã người chơi | Tên hiển thị | Username được tạo |
|---|---|---|
| P001 | Nguyễn Văn An | `nguyen_van_an_p001` |
| P002 | Đặng Thị Hương | `dang_thi_huong_p002` |
| P003 | Trần Quốc Việt | `tran_quoc_viet_p003` |
| P004 | John Smith | `john_smith_p004` |

### Thuật toán

1. Thay `đ` và `Đ` bằng `d` và `D` tương ứng.
2. Chuẩn hóa Unicode theo NFKD rồi loại bỏ các dấu kết hợp.
3. Chuyển tất cả chữ cái thành chữ thường.
4. Thay dấu cách, dấu gạch nối và dấu chấm bằng dấu gạch dưới.
5. Loại bỏ mọi ký tự ngoài tập `[a-z0-9_]`.
6. Gộp các dấu gạch dưới liền nhau thành một dấu.
7. Bỏ dấu gạch dưới ở đầu và cuối chuỗi.
8. Thêm hậu tố `_{safe_player_id}`, trong đó mã người chơi đã được chuẩn hóa theo cùng quy tắc.

Nếu `nguyen_van_an_p001` đã tồn tại trong cơ sở dữ liệu hoặc trong đợt cấp phát hiện tại, plugin thêm số thứ tự như `nguyen_van_an_p001_1`, `nguyen_van_an_p001_2` và tiếp tục theo thứ tự.

## Tạo mật khẩu

- Mỗi mật khẩu dài 10 ký tự và được tạo an toàn về mặt mật mã bằng module `secrets`.
- Mật khẩu có chữ hoa, chữ thường và chữ số.
- Plugin loại bỏ các ký tự dễ nhầm lẫn như `0`, `O`, `1`, `l` và `I` để người chơi dễ nhập bằng tay.
- Mỗi mật khẩu là duy nhất trong đợt cấp phát.

## Sử dụng cơ chế nhập tài khoản của CTFd

Plugin dùng lại logic nhập tài khoản từ CSV có sẵn trong CTFd (`CTFd/utils/csv/load_users_csv()`).

1. Tạo một `dict` có các trường `name`, `email` và `password` cho mỗi người dùng.
2. Truyền dữ liệu vào `UserSchema().load()` để kiểm tra.
3. Nếu dữ liệu hợp lệ, gọi `db.session.add()` rồi `db.session.commit()`.

Model `Users` tự động băm mật khẩu bằng `bcrypt_sha256` thông qua decorator `@validates('password')`.

Plugin tự ghi nhận mã người dùng và kết quả nhập của từng tài khoản để chỉ đưa các tài khoản đã tạo thành công vào tài liệu thông tin đăng nhập. Đây là dữ liệu theo dõi riêng của plugin khi dùng lại logic của `load_users_csv()`.

## Xử lý địa chỉ email

`UserSchema` của CTFd yêu cầu địa chỉ email hợp lệ. Vì các cuộc thi ngoại tuyến thường không dùng địa chỉ email thật, plugin tự tạo địa chỉ dùng để điền vào trường này.

- Địa chỉ có dạng `{username}@{domain}`, chẳng hạn `nguyen_van_an_p001@ctf.local`.
- Có thể đặt tên miền trong bảng cài đặt. Tên miền mặc định là `ctf.local`.
- Địa chỉ được tạo chỉ dùng làm dữ liệu giữ chỗ.

## Tài liệu Word chứa thông tin đăng nhập

Sau khi tạo tài khoản, plugin xuất tệp `.docx` chứa các thẻ thông tin đăng nhập có thể in.

- Mỗi thẻ ghi họ tên người chơi theo nguyên bản Unicode, username và mật khẩu.
- Các thẻ có đường viền để dễ phân biệt.
- Tài liệu dùng phông Calibri để hiển thị dấu tiếng Việt.
- Username hiển thị màu xanh lá và mật khẩu hiển thị màu đỏ, cả hai dùng phông monospace.
- Có thể xuất tài liệu bằng tiếng Việt hoặc tiếng Anh.

## Hỗ trợ tiếng Việt và tiếng Anh

- Nhãn, nút và thông báo trong giao diện quản trị hỗ trợ cả hai ngôn ngữ.
- Nhãn trong tài liệu thông tin đăng nhập cũng hỗ trợ cả hai ngôn ngữ.
- Có thể chọn ngôn ngữ trong bảng cài đặt.
- Các tệp bản dịch là `i18n/en.py` và `i18n/vi.py`.

## Bảo mật

| Biện pháp | Cách triển khai |
|---|---|
| Phân quyền | Dùng `@admins_only` trên mọi route |
| CSRF | Dùng nonce trong biểu mẫu và header `CSRF-Token` cho AJAX |
| Kiểm tra tệp | Kiểm tra đuôi tệp và định dạng CSV |
| Lưu mật khẩu | Băm bằng `bcrypt_sha256` theo cơ chế của CTFd |
| Nhật ký | Loại trừ mật khẩu khỏi nhật ký |
| Mật khẩu dạng văn bản thuần | Chỉ tồn tại trong bộ nhớ khi xử lý request |
| Dữ liệu tạm | Lưu trong cơ sở dữ liệu dưới dạng mã hóa Fernet và tự dọn dẹp khi hết TTL |
| Dung lượng tệp | Giới hạn tải lên 5 MB |

## Kiểm thử

Chạy `pytest` từ thư mục gốc của CTFd.

```bash
# Kiểm thử bộ tạo username và mật khẩu độc lập với CTFd
pytest CTFd/plugins/ctfd-account-provisioning/tests/test_username_generator.py -v
pytest CTFd/plugins/ctfd-account-provisioning/tests/test_password_generator.py -v

# Kiểm thử bộ phân tích CSV
pytest CTFd/plugins/ctfd-account-provisioning/tests/test_csv_parser.py -v

# Kiểm thử bộ tạo tài liệu
pytest CTFd/plugins/ctfd-account-provisioning/tests/test_document_generator.py -v

# Kiểm thử adapter nhập tài khoản bằng mocking
pytest CTFd/plugins/ctfd-account-provisioning/tests/test_ctfd_import_adapter.py -v

# Chạy toàn bộ kiểm thử
pytest CTFd/plugins/ctfd-account-provisioning/tests/ -v
```

## Cấu trúc thư mục

```
ctfd-account-provisioning/
├── __init__.py                  # Điểm vào của plugin
├── config.py                    # Cài đặt mặc định
├── models.py                    # Model ProvisioningJob lưu dữ liệu đã mã hóa
├── routes.py                    # Route quản trị để tải lên, xem trước, cấp phát và tải xuống
├── create_sample.py             # Tạo tệp CSV mẫu
├── requirements.txt             # Các gói Python phụ thuộc
├── README.md                    # Tệp hướng dẫn này
├── services/
│   ├── __init__.py
│   ├── csv_parser.py            # Phân tích đầu vào .csv chứa Player ID và Name
│   ├── username_generator.py    # Tạo username ASCII từ Unicode
│   ├── password_generator.py    # Tạo mật khẩu ngẫu nhiên an toàn
│   ├── participant_validator.py # Tổng hợp và kiểm tra dữ liệu
│   ├── ctfd_import_adapter.py   # Nhập tài khoản qua UserSchema của CTFd
│   ├── provisioning_service.py  # Điều phối quy trình cấp phát
│   ├── document_generator.py    # Tạo tệp .docx chứa thông tin đăng nhập
│   └── storage.py               # Lưu dữ liệu mã hóa trong cơ sở dữ liệu bằng Fernet và TTL
├── i18n/
│   ├── __init__.py              # Dịch vụ bản địa hóa
│   ├── en.py                    # Chuỗi tiếng Anh
│   └── vi.py                    # Chuỗi tiếng Việt
├── templates/
│   └── account_provisioning.html
├── assets/
│   └── provisioning.js
├── sample/
│   └── sample_players.csv       # Tệp do create_sample.py tạo
└── tests/
    ├── __init__.py
    ├── test_csv_parser.py
    ├── test_username_generator.py
    ├── test_password_generator.py
    ├── test_ctfd_import_adapter.py
    └── test_document_generator.py
```

## Giấy phép

Dùng cùng giấy phép với CTFd.
