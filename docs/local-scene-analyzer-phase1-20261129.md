# Local Scene Analyzer — giai đoạn 1, .199

Bản cập nhật triển khai OpenCV theo timestamp và tạo prompt bằng code cho chế độ Local CPU. Đây là bản có phạm vi kiểm thử giới hạn; chưa xác nhận phân tích tư thế, bàn tay hoặc ý nghĩa hành động.

## Sử dụng

1. Thoát hẳn SceneForge, chạy EXE .199, chọn đúng thư mục cài đặt từ .62 trở lên.
2. Mở dự án, chọn **Local CPU** trong nguồn phân tích, bấm phân tích video mẫu. Dữ liệu Local cũ cần phân tích lại để có timeline mới.
3. Prompt ảnh dùng V6.1 và R1 gốc; số đo Local chỉ hỗ trợ. Prompt video dùng diễn biến theo từng khoảng thời gian và quỹ đạo vùng có độ tin cậy đủ. Prompt sửa tay được giữ; dùng **Local viết lại** khi chủ động muốn tạo lại.
4. Mở dữ liệu kỹ thuật để tải JSON, xem timestamp, độ tin cậy và phần chưa xác định.

## Thay đổi kỹ thuật

- Lấy mẫu thích ứng 2/6/12 Hz trên proxy, giữ timestamp và độ chính xác theo FPS proxy; nguồn VFR vẫn cần rà.
- Ước lượng chuyển động nền bằng LK/RANSAC với kiểm tra vùng phủ. Tách chuyển động vùng tương đối nền khi nền đủ tin cậy; nếu không, ghi screen-space và chưa tách được camera.
- Tracking ROI kiểm tra xuôi/ngược, có trạng thái mất dấu. Haar có sẵn chỉ tạo vùng ứng viên, không xác nhận danh tính hoặc giải phẫu.
- Timeline lưu vị trí, vận tốc, biến đổi tỷ lệ/xoay biểu kiến, độ tin cậy, trạng thái đầu/cuối, đặc tính ảnh và mẫu xem trước nhỏ. Không coi biến đổi 2D là bằng chứng zoom quang học hay chuyển động 3D.
- Prompt video mô tả khoảng thời gian cụ thể, hướng và đường đi của từng vùng đủ tin cậy. Không gán nhãn vùng thành sản phẩm/người hoặc bịa thao tác khi chưa đo được.
- Chế độ Local không gọi Gemini/OpenAI/Ollama để phân tích hoặc viết lại prompt. Tạo ảnh/video vẫn dùng các bộ kết nối tạo nội dung hiện có theo lựa chọn của người dùng.
- Giữ nguồn phân tích AI tùy chọn, ID/mốc cảnh hiện có, lời thoại, prompt thủ công, lịch sử lượt AI và dữ liệu dự án. CPU mặc định của đường phân tích cũ không chạy thêm analyzer nâng cao.
- Giữ nguyên văn 37 khối V6.1; chỉ bổ sung số đo hỗ trợ vào trường ngữ cảnh động. R1 và pipeline tạo nội dung không đổi.

## Kiểm thử và số đo

Bốn video công khai OpenCV/OpenCV-extra, 8 giây đầu: nhiều người đi bộ toàn thân, người và camera chuyển động/thiếu sáng, đầu–thân trên, che khuất bởi tay/vật. Không dùng video tổng hợp để chứng nhận chất lượng thực tế.

Mỗi bản worker chạy hai lần độc lập, cùng video/proxy. Bao gồm phát hiện cảnh, trích bằng chứng nguồn và phân tích chuyển động; không gồm thời gian tạo proxy chung, OCR/TTS hoặc dịch vụ AI. Trung vị wall-time; RAM là đỉnh cây tiến trình worker+FFmpeg, lấy mẫu 20ms.

| Video | Trước (s) | Sau (s) | RAM sau (MiB) |
|---|---:|---:|---:|
| walking | 1.42 | 2.42 | 213.61 |
| david | 1.24 | 2.33 | 205.36 |
| dudek | 1.70 | 2.31 | 208.02 |
| faceocc2 | 1.40 | 2.85 | 207.16 |

Máy Linux cloud, CPU/OpenCL tắt, không có số đo GPU. Chưa chạy benchmark trên Windows hoặc GPU máy người dùng. Không suy ra tốc độ cho mọi video từ bảng này.

Đối chiếu box với annotation công khai cho David/Dudek/Faceocc2 cho IoU tốt nhất trung bình 0,312 / 0,566 / 0,456. Đây là vùng đặc trưng/ROI ứng viên, không phải toàn bộ vật thể hay segmentation; mất dấu và drift còn tồn tại. Không diễn giải tỷ lệ tâm vùng nằm trong annotation thành độ chính xác nhận diện.

Đã qua: API upload thực → FFmpeg → worker → JSON, pause/resume, giữ ID và hai mốc cắt thủ công, từ chối mốc sai không tạo job rác, đường CPU cũ; UI Chromium dùng kết quả worker thực, giữ lời/prompt tay/lượt AI cũ và không gọi provider khi Local viết lại; V6.1 16 tổ hợp vai trò, đủ 37 khối; unit cảnh trống/ngắn, cache xác định và mất dấu do che khuất. Phản hồi nhà cung cấp trong UI test được giả lập; chưa chạy tạo ảnh/video trực tiếp hoặc bộ cài trên Windows.

Chưa chứng nhận riêng cảnh xoay sản phẩm, thao tác mở/đóng nắp, landmark bàn tay và tư thế chính xác hoặc mọi loại góc quay. Cần thêm video thật của các nhóm này để đánh giá tiếp. Phase 1 không xuất landmark giả; HUMAN_POSE/HAND_TRACKING ghi chưa có.

## Giai đoạn 2

Đã thử môi trường MediaPipe 0.10.32 riêng trong thư mục tạm, không đưa vào app. Resolver kéo OpenCV 5.1 và NumPy 2.5, có nguy cơ xung đột bộ OpenCV 4.x hiện có. Import khoảng 1,59s, đỉnh 105,47 MiB; thư viện Linux chiếm khoảng 522 MiB. Không dùng các số này làm số đo Windows hay tổng tải inference.

Hai URL model Hand Landmarker/Pose Lite chính thức bị proxy trả 403. Chưa có model để đo landmark/hiệu năng thực nên **chưa tích hợp MediaPipe** và chưa chứng minh cải thiện. Có script thử nghiệm worker riêng nhận model cục bộ, không tự tải. Không cài Qwen/Ollama/YOLO hoặc model mới.

## Sao lưu và đóng gói

Nhánh `backup-before-local-analyzer-v198` giữ nguồn trước nâng cấp. Bộ cập nhật sao lưu tệp thay đổi vào thư mục `updates/<version>-<GUID>` và hoàn nguyên khi lỗi; không mang theo dữ liệu người dùng, model, môi trường Python hoặc tài khoản.

EXE 52,152,320 byte; tăng 28.160 byte so với .198. Kiểm tra manifest/SHA và payload: chỉ workflow đổi trong các tệp đã có ở .198, thêm sáu module CPU; bộ kết nối native và prompt V6.1 nguyên văn khớp byte. Đây là kiểm tra cấu trúc bộ cài, chưa phải chạy cài đặt Windows.

- [EXE](../downloads/v46-local-scene-phase1/SceneForge-Update-20261129-v46.199-Local-Scene-Phase1.exe)
- [Số đo worker trước/sau](../diagnostics/local-scene-analyzer/real-worker-before-after.json)
- [Prompt Local thực qua UI](../diagnostics/local-scene-analyzer/actual-local-prompts.json)
- [Đối chiếu vùng với annotation](../diagnostics/local-scene-analyzer/real-region-ground-truth-comparison.json)
- [Kiểm tra bộ cài](../diagnostics/local-scene-analyzer/package-verification.json)
- SHA-256: `c4b05b4d9977826e4ce8baa4a8bcb6b88bd2296824fc29039e9e5413d25b3a8f`
