# Signature Gen

Launch the challenge in CTFd and open its Whale URL. The form previews a corporate signature using a small set of named mail-merge fields. Preview `{{ display_name }}` to see one field expand, then inspect the form's HTML for the legacy field name. Preview `{{ verification_stamp }}` to see the flag for this instance. Submit that value in CTFd while the instance is running.

The reference client performs the preview step. From this challenge directory run `python3 solution/solve.py INSTANCE_URL` with the URL displayed by Whale.

Bản mô phỏng chỉ thay thế các trường có tên mà challenge hỗ trợ trong một lượt rồi escape kết quả để hiển thị. Các trường không xác định và biểu thức tùy ý được hiển thị dưới dạng văn bản. Whale cấp mã xác thực qua `FLAG`. Yêu cầu mã xác thực trả về HTTP 503 nếu thiếu giá trị này.
