# Motion Studio tự gửi và nhận Flow · .208

Motion Studio nay dùng tài khoản Flow được chọn trong Cài đặt và cùng SimpleFlow gate/task registry/RequestLedger với Video mẫu. Người dùng duyệt bộ ảnh, mở cảnh, bấm **Tạo video trên Flow · Omni Flash**, xác nhận một lượt có thể dùng credit. App cắt clip, gửi clip nguồn + 1–5 ảnh theo vai trò + prompt tới CLI `video edit`, theo dõi và tự nhập tệp kết quả vào đúng cảnh. Không tự duyệt kết quả; người dùng xem/duyệt rồi ghép. Tải gói và nhập tay vẫn dùng được.

## Kịch bản

Motion Studio dùng chung bảng Kịch bản và bảng thông tin sản phẩm/AI viết Lời mới với Video mẫu. Thay đổi mới nối Lời mới của từng clip vào prompt chỉnh video, dùng bộ chia lời hiện có, không thay bằng lời gốc của video mẫu. `makePrompt` và gói thủ công cũng dùng prompt đầy đủ đó. Phần audio override ghi rõ lời mới thay lời nói nguồn; khi không có lời mới thì giữ âm thanh nguồn khi được hỗ trợ. Sửa kịch bản/tham khảo/prompt làm input signature thay đổi và kết quả cũ cần rà lại. Không thay mốc hoặc xóa bản gốc. Prompt đầy đủ có thể xem trong cửa sổ cảnh.

## CLI và runtime

CLI 0.98 đang phục vụ Video mẫu không có video-edit. Dùng nguyên gói upstream `ffroliva/gflow-cli` 0.108.0, commit `18ae7f69346eadee23a32fb9450325c92aae0967`; không sửa mã SDK, ghi checksum và MIT license dưới vendor/motion-edit. Đã kiểm tra CLI thật `--version` và `video edit --help`.

Runtime Motion Studio là bản sao riêng của runtime portable đã được kiểm tra checksum, thay riêng SDK bằng wheel mới; không cập nhật SDK 0.98 của Video mẫu, không tải model/API key, không xuất cookie. Giữ các phụ thuộc Playwright 1.61 và MCP 2 sẵn có trong portable. Dùng cùng profile đã chọn thông qua cơ chế profile alias hiện có. CLI gốc tự mở browser/project, upload clip/ảnh, xác nhận chế độ video-edit, gửi, chờ và tải. Không gọi I2V/R2V thay thế.

Lệnh production có dạng `python -m gflow_cli video edit --profile ... --model omni-1.2-flash --aspect ... --resolution 720p --project-name ... --out-dir ... --json --ref ... -- source-clip.mp4 prompt`. Vai trò ảnh/đường dẫn được cố định theo thứ tự; backend đối chiếu SHA-256 trước khi gửi. Một lượt, không tự retry generation. UI có trạng thái không giả phần trăm, đọc lại và dừng trong app.

## Biên và lỗi

- Dùng chung một khóa Flow nên Motion Studio và Video mẫu không chiếm cùng profile đồng thời; bảng tài khoản cũng giữ cơ chế busy hiện có.
- Kiểm tra room/scene/part/source, ảnh PNG/JPEG/WebP, tối đa 5 ảnh; request ID lặp không gửi lại và ID khác nội dung bị từ chối.
- Chỉ nhập khi CLI trả đúng `video edit`, thành công, ID media/project hợp lệ, tệp trong output của request và ffprobe xác nhận đúng thời lượng/tỉ lệ nguồn.
- Lỗi có bằng chứng `charged: no` được ghi failed + submitted=false, cho phép tạo lượt mới; không khóa thành unknown. Lỗi sau khi có thể đã gửi vẫn giữ unknown, không tự gửi lại. Hủy chỉ dừng task/process app sở hữu; không khẳng định hủy/hoàn credit trên Flow.
- Kết quả sau khi đầu vào đổi giữ ở backend, không áp nhầm. Clip nhận về chưa tự approved. Đổi phòng không nhập nhầm; quay lại có thể đọc receipt cũ. Mục cho phép lượt mới là thao tác có xác nhận, giữ lịch sử cũ.
- Dừng tự polling unknown/missing hoặc lỗi tải tệp để người dùng đọc/đối soát, tránh ghi bộ nhớ liên tục khi đã dừng.

## Kiểm tra

`check_motion_flow_e2e.py`: Chromium thật từ nút Tạo → upload/cắt MP4 thật → MotionFlow/SimpleFlow ledger/gate thật → child process theo giao thức CLI edit → MP4 + ffprobe thật → tự nhập vào cảnh. Đối chiếu prompt có Lời mới, không dùng nguyên lời mẫu, byte/hash/thứ tự ảnh. Chặn request lặp/cảnh/phòng sai, kiểm tra shared busy và cancellation, no-charge reauth không khóa tạo mới; thay lời làm đổi signature/prompt nhưng giữ clip cũ. Provider là giả lập.

Kiểm tra hồi quy: gallery 28 cảnh, bộ lọc/chuyển cảnh/phiên bản, cắt/gói thủ công, sửa prompt, nhập và duyệt, kiểm tra runtime tách riêng/cache/phụ thuộc. Upstream CLI help/version smoke test thành công. Upstream pytest chưa chạy do thiếu thư viện dev `av`; không tính là test đạt.

Chưa chạy installer Windows hoặc chỉnh video thật trên tài khoản Google. Không khẳng định độ giống chuyển động, chất lượng tiếng hay giá credit qua kiểm thử giả lập.

## Gói .208

Dựa trên payload .207, giữ byte của các tệp không thay. Overlay workflow, server đăng ký service, status Motion Studio, hai module mới và wheel/license/metadata. Dùng launcher chung đã kiểm tra và manifest/checksum. Thoát hẳn app trước cập nhật, chọn thư mục có SceneForge.exe, mở lại và tạo một clip. Nhận từ .62 trở lên; giữ dự án, tài khoản và runtime Video mẫu.
