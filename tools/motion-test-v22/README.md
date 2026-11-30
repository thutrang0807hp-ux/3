# Motion Studio Test V2.2.1

Công cụ thử nghiệm riêng, dùng lại companion/tài khoản/Flow CLI của SceneForge (.213 trở lên cho bản sửa upload). Không cài bản cập nhật, không sửa file app, không mở hay ghi dự án SceneForge.

## Chạy trên Windows

1. Mở SceneForge đang dùng, giữ app chạy. Tài khoản Flow đã đăng nhập vẫn dùng như cũ.
2. Chạy `SceneForge-Motion-Test-V2.2.1.exe`. Nếu hỏi thư mục, chọn thư mục có `SceneForge.exe` và `runtime/python.exe`. Chỉ dùng Python sẵn có để chạy công cụ; không cài thêm Python/model.
3. Bấm **Kết nối / Tự tìm**. Nếu nhiều companion hoặc không tự tìm được, nhập URL loopback của companion đang dùng. Chọn tài khoản Flow, bấm **Dùng tài khoản này** nếu đổi tài khoản; lựa chọn này dùng chung với app chính.
4. Tải video, chọn mốc đầu/cuối; không tự cắt cảnh. **Dùng nguyên video** chỉ hoạt động khi video trong giới hạn 15 giây.
5. Tải ảnh theo vai trò. **Thêm người** để phân biệt Người 1/Người 2, ghi đối tượng tương ứng trong nguồn (ví dụ người bên trái). Mỗi nhóm nhiều ảnh là nhiều góc của cùng đối tượng.
6. Chọn V1 / V2.2 / Custom, xem và sửa đầy đủ prompt. Bấm **Tạo 1 video thử nghiệm** và xác nhận đúng một lượt có thể dùng credit.
7. Xem đoạn đã gửi và kết quả cạnh nhau, tải kết quả, chấm điểm. Đổi chế độ prompt, giữ nguyên đầu vào, tạo chủ động một lượt mới để so sánh.
8. Bấm **Đóng công cụ** khi xong. Đóng tab trình duyệt không tự tắt server. Không đóng SceneForge giữa lượt.

Có bản ZIP thay thế: giải nén và chạy `START-MOTION-TEST.cmd`. Linux/phát triển: `python server.py`. Máy Windows cần runtime đi kèm SceneForge; công cụ không phân phối/cài runtime mới.

## Lưu trữ và hành vi

- Dữ liệu riêng: `%LOCALAPPDATA%\SceneForge-Motion-Test-V22` (Linux mặc định `~/SceneForge-Motion-Test-V22`). Video nguồn/ảnh nhập, đoạn nguồn thực sự đã gửi, kết quả, prompt đầy đủ, vai trò/đối tượng/mô tả, model/cấu hình, thời gian và đánh giá đều được giữ.
- Không dùng localStorage/dự án SceneForge cho lịch sử. Companion chính vẫn ghi tệp tạm cắt video và nhật ký yêu cầu Flow theo cơ chế vốn có. Tài khoản và hàng đợi Flow dùng chung; không tạo song song với lượt app chính.
- Lượt được lưu trước khi gửi. Mở lại không tự gửi lại. Nếu mất phản hồi/đóng giữa lượt, kết nối lại và dùng **Đọc lại lượt đang xem**. Lượt chưa rõ trên companion phải được kiểm tra trong SceneForge trước lượt mới.
- Không có batch, tự thử lại, fallback ảnh-only, gọi Gemini, phân tích AI/OpenCV hoặc ghép video.
- Lịch sử hiển thị đúng snapshot của từng lượt. Chọn lịch sử không thay đầu vào đang soạn.

## Giới hạn đã xác minh bằng code

- `motion_studio.py` nhận nguồn tối đa 128 MB, đọc bằng FFprobe và cắt bằng FFmpeg. Adapter thử nghiệm giới hạn đoạn 0,2–15 giây; kết quả cắt tối đa 100 MB, tỉ lệ theo nguồn. Không tự kéo dài/đệm video ngắn hoặc chia cảnh.
- `motion_flow.py` gửi **clip cục bộ + 1–5 ảnh PNG/JPEG/WebP theo thứ tự + prompt + model** tới `python -m gflow_cli video edit`, dùng profile/tài khoản hiện tại. Mỗi ảnh tối đa 6 MB, tổng 24 MB; prompt tối đa 16.000 ký tự. Không cắt bớt ảnh tự động.
- Chỉ bật `omni-1.2-flash`, 720p, một kết quả/lượt: đây là model được cấu hình trong đường Motion đang dùng và được SDK edit mapping hỗ trợ. Không quảng cáo các model Omni khác chưa xác minh.
- SDK gốc `gflow_cli 0.108.0` có đường local-file video edit: upload clip/ảnh, attach mentions và quan sát request edit `jIps6`. Không dùng đường edit existing media ID vì ảnh kèm theo đường đó có hạn chế.
- Đây là **video edit theo prompt**, không có bảo đảm provider hỗ trợ Motion Transfer/khóa motion chính xác. Template V2.2 chỉ là yêu cầu tái tạo; chất lượng nhịp, quỹ đạo, bàn tay và nhận diện phải đánh giá bằng video thực tế. Nếu tài khoản/provider không hỗ trợ clip/model/thời lượng, báo lỗi và giữ lịch sử, không chuyển sang R2V/I2V.
- Backend chính chỉ nhận kết quả khớp thời lượng (sai số 0,35 giây) và tỉ lệ. Nếu provider tạo video lệch các điều kiện này, công cụ sẽ không coi đó là kết quả hợp lệ. Giới hạn này được giữ nguyên để không sửa đường chính.

## Prompt

- V1: nội dung motion/visual mặc định hiện có, áp dụng trong bối cảnh test (không có dữ liệu phân tích hoặc lời mới của dự án). Thêm gán mục tiêu từng người; âm thanh giữ nguồn như yêu cầu test. Không phải benchmark byte-for-byte của prompt dự án có lời thoại.
- V2.2: template người dùng cung cấp, sinh cục bộ bằng code. PERSON/OUTFIT/PRODUCT/ENVIRONMENT chỉ có khi vai trò tương ứng có ảnh; ROLE_NOTES chỉ có khi có mô tả. Mapping R1… cùng thứ tự bytes ảnh gửi thực tế. Không gửi placeholder, JSON rỗng, undefined/null.
- Custom: gửi đúng prompt đang thấy. Prompt sửa tay được giữ khi đổi mô tả/đầu vào; **Tạo lại prompt mặc định** là thao tác ghi đè rõ ràng của người dùng.

## Kiểm thử

`python scripts/analysis/check_motion_test_v22.py`: Chromium thật → server công cụ → companion fixture có cookie/header → cắt FFmpeg thật → request clip + 5 ảnh theo đúng bytes/vai trò (hai người) + prompt/model → MP4 → so sánh, lịch sử/đánh giá bền vững; lỗi clip không tạo fallback. Test không gọi Google.

Đường MotionFlow/CLI hiện tại được kiểm tra riêng bằng `check_motion_flow_e2e.py`. Chưa chạy EXE/PowerShell trên Windows hay tạo Flow thật trong môi trường phát triển này. Chưa có kết quả thực tế để kết luận V2.2 tốt hơn V1.

## Sửa upload V2.2.1 / companion .213

Cập nhật companion SceneForge .213 một lần để dùng overlay runtime Motion riêng. SDK/tài khoản/luồng Video mẫu giữ nguyên. Công cụ test vẫn chạy riêng, dùng cùng thư mục lịch sử V2.2 trước đó.

Theo yêu cầu của người dùng, tùy chọn **Tự xác nhận hộp quyền upload đã nhận diện** bật sẵn và được gửi theo từng lượt. Có thể bỏ chọn để xác nhận trực tiếp. Chỉ bấm khi có duy nhất một hộp thoại hiển thị, nội dung nhận diện quyền sử dụng nội dung upload và duy nhất một nút đồng ý/xác nhận đang bật. Không tự xử lý hộp đăng nhập, lỗi, quota, hộp mơ hồ hoặc checkbox chưa rõ.

Hộp chưa nhận diện được sẽ được chụp lại trong thư mục riêng của lượt, cửa sổ được đưa ra trước và chờ tối đa 3 phút để bạn xử lý. Nút **Xem ảnh hộp thoại đang chặn** giúp xem tình trạng thực tế. Đóng/xác nhận hộp thoại tiếp tục chờ cùng phản hồi upload, không chọn lại file hay gửi lại lệnh tạo. Chưa đảm bảo hộp thật trong tài khoản của bạn khớp mẫu đã nhận diện; cần thử trên Flow thật.
