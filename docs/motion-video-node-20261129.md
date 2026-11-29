# Motion Studio: node video thống nhất với Video mẫu · .207

Luồng hiện tại: video nguồn → phân tích/chia cảnh → ảnh theo vai trò → duyệt bộ ảnh → cắt clip và chuẩn bị prompt → tải gói clip/ảnh/prompt → chỉnh clip trên Flow bằng tài khoản đã chọn → nhập kết quả → xem và duyệt → ghép/xuất. Đây là chỉnh clip nguồn, khác đường tạo từ một ảnh đầu của Video mẫu. Chưa có transport tự gửi video-edit lên Flow; giữ chặn gửi nhầm sang I2V.

Node Video · Motion Studio nay có lưới 3 cột thay danh sách dài, số clip/đã duyệt, lọc Tất cả/Chưa chuẩn bị/Đã chuẩn bị/Cần duyệt/Đã duyệt/Lỗi. Công cụ dọn clip và giải thích luồng nằm trong mục mở rộng.

Bấm cảnh mở cửa sổ chi tiết: clip nguồn hoặc kết quả bên trái, trạng thái và prompt Việt/Anh bên phải; có Cảnh trước/Cảnh sau, phiên bản, Video mẫu, xem/duyệt, chuẩn bị clip, tải gói, mở Flow và nhập kết quả. Mở cảnh không tự cắt clip hoặc gửi AI. Viết lại prompt và nhận lượt viết chưa rõ vẫn là thao tác riêng. Sửa prompt làm kết quả cũ cần rà lại; không tự duyệt. Giữ lịch sử các phiên bản và kiểm tra thời lượng/tỉ lệ khi nhập.

## Nguồn bản đang chạy

Các commit .203–.206 chỉ thêm EXE, không cập nhật đầy đủ mã nguồn. Mã Motion Studio của .206 được đọc từ tài nguyên SceneForgePatch.zip trong EXE sau kiểm tra checksum. workflow.html và scripts/ui/motion_studio.js trong commit này bao gồm mã thực sự đã phát hành .206 trước khi sửa giao diện. Các sửa nhập video, xem video nguồn, local request và compact draft của .206 được giữ.

Builder .207 dùng toàn bộ payload .206 đã xác minh, thay duy nhất app/dist/web-demo/workflow.html. Toàn bộ 79 tệp khác giữ nguyên từng byte; installer giữ cơ chế kiểm tra phiên bản/sao lưu/khôi phục. Không dựng lại .206 từ mã backend cũ trong repo. Dùng launcher chung đã kiểm tra không đổi mã thực thi.

## Kiểm tra

- Chromium: 28 clip, 3 cột, cuộn trong lưới, lọc trạng thái, mở/chuyển cảnh không gửi job, giữ prompt sửa tay, chọn phiên bản, quay lại Video mẫu.
- Chromium: duyệt bộ ảnh, cắt clip đúng mốc, cập nhật prompt Việt/Anh, ảnh AI chưa tự duyệt, nhập hai phiên bản video thực và duyệt trước khi sang ghép.
- Đối chiếu mã workflow ngoài module Motion Studio và CSS mới giống nguyên bản .206.
- Tài nguyên EXE/manifest/checksum được đọc lại xác minh sau đóng gói.

Chưa chạy installer Windows hoặc chỉnh video Flow thật. Không bổ sung đường tự gửi tạo/chỉnh video trong bản UI này.

Thoát hẳn SceneForge, chạy gói .207, chọn thư mục có SceneForge.exe rồi mở lại. Gói gộp nhận từ .62 trở lên và giữ dữ liệu đã lưu.
