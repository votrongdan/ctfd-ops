# Kiểm soát quyền truy cập trong Example IDOR - Bank

Trang **Welcome to Secure Bank** liệt kê số tài khoản và số dư của khách hàng mẫu. Khi bấm vào một tài khoản trong danh sách, trình duyệt gửi số tài khoản tới trang **Account Details** ở `/account`.

Trang chủ lọc các bản ghi theo chủ tài khoản. Trang chi tiết tra cứu theo số tài khoản nhưng thiếu điều kiện kiểm tra chủ sở hữu. Đây là lỗi phân quyền ở mức đối tượng. Liên kết xuất hiện trên giao diện chỉ giúp điều hướng. Quyết định cho phép đọc một bản ghi phải được thực hiện ở máy chủ trong mỗi lần đọc.

Khi đánh giá bản sửa phòng thủ, cần kiểm tra quyền truy cập với hai khách hàng mẫu. Mỗi khách hàng đọc được chi tiết tài khoản của mình và yêu cầu đọc tài khoản thuộc khách hàng khác bị từ chối trước khi trả về số dư hoặc thông tin riêng.

[Giới thiệu bài và cách kiểm tra vận hành](../README.md)
