# MediaPipe giai đoạn 2 — kết quả thử nghiệm 2026-11-29

Đã mở được nguồn model chính thức sau khi owner thêm storage.googleapis.com vào allowlist của môi trường. Đã tải Hand Landmarker và Pose Lite, tổng 13.596.851 byte, kiểm tra bundle .task và ghi SHA-256. Đây là thử nghiệm riêng, **chưa tích hợp vào SceneForge, chưa phát hành EXE có MediaPipe**.

## Thử thật và tài nguyên

MediaPipe 0.10.32 trong thư mục runtime riêng, OpenCV 5.1, NumPy 2.5.5; không sửa venv/requirements của app. CPU delegate, OpenCL tắt, OpenCV/BLAS giới hạn hai thread; số thread nội bộ MediaPipe chưa đo độc lập. Mỗi video dùng 8 giây đầu, lấy mẫu 6 Hz, hai model chạy lần lượt trong cùng tiến trình. Một lượt/clip trên Linux cloud, gồm import/decode/inference; không phải số đo Windows hay so sánh throughput app hoàn chỉnh.

| Video thực | Mẫu có ước lượng tay | Mẫu có ước lượng pose | Wall (s) | RAM đỉnh (MiB) |
|---|---:|---:|---:|---:|
| walking | 0/48 | 0/48 | 1.32 | 192.6 |
| david | 3/48 | 48/48 | 1.30 | 197.8 |
| dudek | 0/48 | 48/48 | 1.32 | 200.3 |
| faceocc2 | 0/48 | 48/48 | 1.28 | 191.9 |

Các video OpenCV/OpenCV-extra: vtest nhiều người nhỏ trong toàn cảnh; David người/thân trên trong thiếu sáng và camera thay đổi; Dudek thân trên/đầu; Faceocc2 đầu/vai với che khuất bằng sách. Không dùng video dựng từ ảnh tĩnh để nhận là kiểm thử chuyển động thật.

Số mẫu có kết quả **không phải độ chính xác**. Sau khi vẽ landmark lên frame thật:

- Pose có các điểm mặt/vai hữu ích trong cảnh thân trên; điều này không xác nhận toàn bộ 33 khớp hoặc tư thế cơ thể ngoài khung.
- Toàn cảnh vtest không nhận được pose của người nhỏ.
- Tay không phát hiện ở ba video, và ba mẫu David có ước lượng tay trên vùng trán không thấy bàn tay tương ứng. Đây là ví dụ false positive được rà bằng mắt, chưa phải tỷ lệ lỗi tổng quát.
- Score handedness chỉ nói về phân loại trái/phải của ứng viên, không chứng minh ứng viên thật là tay. Không dùng score này như độ chính xác phát hiện.
- Có điểm pose không đáng tin khi sách che mặt. Không biến vị trí dự đoán thành sự kiện/tư thế đã xác nhận.

[Frame với landmark đã lọc in-frame/visibility 0,5](../diagnostics/mediapipe-phase2/real-video-overlays.jpg). Màu xanh: pose, đỏ: hand. Lọc visibility 0,5 vẫn không loại hết điểm sai.

## Kiểm tra model tay với fixture chính thức

Đã chạy trên thumb_up.jpg và đối chiếu thumb_up_landmarks.pbtxt của mediapipe-assets: đủ 21 điểm, sai khác XY lớn nhất so tham chiếu khoảng 0,0000078, trong tolerance 0,03 của test chính thức. Đây là regression một ảnh bàn tay rõ, **không phải ground truth con người cho mọi tư thế, không chứng minh tracking video hoặc tay đang cầm sản phẩm**.

## Tương thích

Có wheel Windows amd64 MediaPipe 0.10.32 (~10,2 MB) cho thử tương thích tải gói, nhưng chưa chạy inference trên Windows. Metadata yêu cầu opencv-contrib-python, numpy, matplotlib, sounddevice, flatbuffers và absl-py. Runtime Linux thử riêng trước đó khoảng 522 MiB; không lấy số đó làm kích thước Windows. MediaPipe kéo cv2 khác constraint OpenCV >=4.10,<5 của app và các distribution cv2 có thể đè nhau; không cài chung vào venv hiện tại. Nếu được tích hợp sau này phải dùng worker/interpreter riêng, tải khi phân tích, không chạy khi khởi động/đóng/lưu dự án.

## Quyết định

**Chưa đủ bằng chứng để tích hợp mặc định theo điều kiện owner đã duyệt.** Landmark bổ sung được hình học ở một số cảnh, nhưng chưa xác nhận tay với sản phẩm, tracking qua che khuất hoặc độ chính xác prompt hành động; còn false positive. Không tăng độ tự tin giả hay ghi “mở nắp” từ các điểm này. Chưa đổi prompt ảnh V6.1, Local OpenCV, pipeline video hoặc luồng lưu của .202.

Bước cần tiếp theo là một đoạn video mẫu thật có thao tác sản phẩm/tay như nguồn đang dùng (khoảng 5–10 giây) để rà các mốc khớp tay, mất dấu, tư thế đầu/cuối và prompt. Cần đánh giá cả cảnh toàn nếu muốn chứng nhận loại đó. Không cần Qwen, Ollama, YOLO hoặc model lớn.

## Chạy lại thử nghiệm

Dùng interpreter/environment riêng; không chạy pip cài MediaPipe vào app. Cung cấp model và video cục bộ, script không tự tải:

```sh
python scripts/analysis/probe_mediapipe_worker.py --video VIDEO --hand-model HAND.task --pose-model POSE_LITE.task --max-seconds 8 --sample-hz 6 --output probe.json
python scripts/analysis/check_mediapipe_reference_image.py --model HAND.task --image thumb_up.jpg --expected thumb_up_landmarks.pbtxt --output reference.json
```

Worker lưu timestamp, raw landmark ước lượng, handedness, độ nhìn thấy/presence khi model có, nguồn timestamp CFR và các trường chưa xác định. Không tự gán identity, người sở hữu bàn tay hoặc ý nghĩa hành động. Model/ảnh tham chiếu có hash/provenance trong báo cáo; binary model giữ ngoài repo/app.

- [Model, dependency và quyết định](../diagnostics/mediapipe-phase2/model-runtime-decision.json)
- [Số đo bốn video](../diagnostics/mediapipe-phase2/real-video-results.json)
- [Mẫu tọa độ theo thời gian](../diagnostics/mediapipe-phase2/sample-estimates.json)
- [Regression ảnh tay](../diagnostics/mediapipe-phase2/hand-reference-regression.json)
