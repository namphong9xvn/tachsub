# Hướng dẫn sử dụng (bản 0.1, chưa kiểm thử trên Windows)
## Máy không có quyền admin
Bỏ qua TAO_BO_CAI.bat. Tạo repository Public trên github.com, chọn Add file > Upload files và kéo các file, thư mục vào. Sau đó chọn Add file > Create new file, đặt tên .github/workflows/build.yml, dán nội dung file build.yml.txt, rồi Commit. Vào Actions > build > Run workflow, xong thì tải mục setup.


## Cách nhanh: giải nén vào thư mục ngắn (ví dụ C:\DP), nhấp đúp TAO_BO_CAI.bat, chờ đến khi hiện XONG

## Cách khác: tạo bộ cài bằng GitHub
1. Tạo tài khoản github.com, tạo repository mới (Private).
2. Giải nén ZIP, dùng GitHub Desktop đưa toàn bộ thư mục lên (gồm cả thư mục ẩn .github).
3. Vào tab Actions > build > Run workflow.
4. Khi chạy xong, tải mục "setup", giải nén và chạy DialogueProcessor_Setup.exe (để các file .bin cạnh nó).
Nếu bước nào báo lỗi đỏ, hãy gửi nội dung lỗi cho tôi.

## Thiết lập model AI lần đầu
1. Tạo tài khoản huggingface.co.
2. Mở trang pyannote/segmentation-3.0 và pyannote/speaker-diarization-3.1, chấp nhận điều khoản.
3. Settings > Access Tokens > tạo token quyền Read. Dán vào phần mềm khi được hỏi.
Token được lưu trên máy bạn (không mã hoá).

## Sử dụng
1. Chọn video, chọn SRT tiếng Trung, chọn nơi lưu dự án.
2. Bấm Phân tích giọng nói.
3. Nghe giọng 1, giọng 2, rồi chọn giọng nào là NAM.
4. Kiểm tra các dòng màu vàng; nhấp đúp để nghe, chọn dòng rồi bấm Gán A/B.
5. Bấm Xuất kết quả.

Lỗi được ghi tại %LOCALAPPDATA%\DialogueProcessor\app.log
