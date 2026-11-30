# Motion Studio Test V2.4.2 — Tạo lượt mới

Công cụ thử nghiệm độc lập với dự án/pipeline chính. Dùng companion **.220 trở lên** và tài khoản Flow hiện có. Không cài model, không gọi Gemini để viết prompt.

## Chạy

1. Thoát SceneForge và bản test cũ, cài companion .220 vào thư mục SceneForge hiện dùng.
2. Mở lại SceneForge, chạy `SceneForge-Motion-Test-V2.4.2-Prompt-Retry.exe`. Nếu hỏi thư mục, chọn nơi có SceneForge.exe và runtime/python.exe. EXE test chỉ mượn runtime, không tự sửa app.
3. Kết nối/Tự tìm companion, dùng tài khoản Flow đang chọn; không cần đăng nhập lại nếu phiên còn hợp lệ.
4. Chọn video, mốc đầu/cuối, ảnh theo vai trò. Chế độ mặc định Motion · 2 tin nhắn hiển thị hai prompt ngắn, sửa được. V1/V2.2/Custom cũ giữ để đối chiếu một tin nhắn.
5. Bấm tạo, xác nhận đúng một video có thể tốn credit. Công cụ gắn clip + ảnh một lần, bật Agent, gửi tin 1 phân tích; chờ xong rồi gửi tin 2 trong cùng cuộc trò chuyện, phê duyệt **Approve** cho một video, theo dõi và tải MP4.
6. Xem nguồn/kết quả cạnh nhau, tải kết quả, cắt ghép sau. Bấm Đóng công cụ khi xong.

ZIP thay thế: giải nén, chạy START-MOTION-TEST.cmd. Phát triển: python server.py. Cần giữ companion SceneForge chạy, vì công cụ dùng chung cơ chế tài khoản/profile/CLI của app. Khi cập nhật phải đóng bản test cũ để tránh mở lại phiên đang chạy qua mutex.

## Hành vi đã đổi

- Bản test luôn yêu cầu đường **Agent motion** rõ ràng, không âm thầm fallback từ edit sang Agent sau lỗi hoặc từ clip+ảnh sang chỉ ảnh/prompt.
- Dùng bộ upload, consent, @ picker và tài khoản CLI hiện có. Gắn nguyên liệu trước, chuyển Agent, giữ prompt và kiểm tra lại số lượng/thứ tự/nội dung chip. Nếu thiếu hoặc đổi nguyên liệu thì dừng trước gửi.
- Bộ gửi Agent giữ draft và các chip; không dùng thao tác Ctrl+A/Delete của driver T2V vì thao tác đó sẽ xóa nguyên liệu.
- Dùng settings/gate/baseline/nhận kết quả/download của SDK gốc: model Omni 1.2 Flash, aspect theo nguồn, count 1, hỏi phê duyệt từng lượt. Không bấm Always approve in project. Gate cũ và gate thứ hai không được duyệt thêm. Model/settings được phục hồi sau lượt theo driver gốc.
- **Chấp nhận video kết quả khác thời lượng nguồn** và lưu thời lượng/kích thước thực tế. Ví dụ nguồn 0,8 giây, kết quả 4 giây vẫn được nhận. Không kéo chậm, lặp, đệm nguồn hoặc tự cắt đầu ra.
- Chỉ bỏ chặn khớp thời lượng/tỉ lệ cho yêu cầu Agent được bật cờ riêng của bản test. Luồng edit cũ trong app chính vẫn giữ kiểm tra trước đó.
- Chế độ mới chỉ đổi prompt và bổ sung hai lượt hội thoại; không đổi uploader, account/profile, cách Approve, theo dõi/tải MP4 hoặc quy tắc nhận đầu ra dài hơn nguồn. V2.2 cũ vẫn có thể chọn lại để so sánh.
- Đầu vào vẫn tối đa 128 MB nguồn, đoạn chọn 0,2–15 giây, tối đa 100 MB sau cắt; 1–5 ảnh PNG/JPEG/WebP, 6 MB/ảnh, 24 MB tổng; prompt tối đa 16.000 ký tự. Video nguồn trực tiếp làm chuẩn motion. Không có phân tích OpenCV, tự cắt cảnh hoặc ghép video dài.
- 720p được yêu cầu ở cấu hình chuẩn bị ban đầu; cài đặt Agent của SDK không có điều khiển resolution riêng đã xác minh. Kích thước/thời lượng thực tế của kết quả được backend probe và lưu, không giả định đầu ra là 720p.

## Lưu trữ và lỗi

Giữ lịch sử cũ trong `%LOCALAPPDATA%\SceneForge-Motion-Test-V22`. Công cụ không sửa dự án SceneForge. Companion ghi tệp tạm và ledger Flow theo cơ chế vốn có; tài khoản và khóa chạy dùng chung.

Mỗi lượt giữ nguồn, đoạn cắt, ảnh theo vai trò/đối tượng, prompt, cấu hình, kết quả và đánh giá. Không tự thử lại, không tự tạo nhiều lượt. Mất kết nối hoặc kết quả chưa rõ thì chỉ đọc lại trạng thái; không gửi lại lệnh tạo. Không bấm các gate mới ngoài một video đã xác nhận.

Trong thư mục chẩn đoán của lượt trên companion có `agent-state.png` và `agent-state.json` khi cần: snapshot trước gửi hoặc bước bị lỗi, có thể chứa nội dung trang/prompt; chỉ lưu cục bộ. Không mở phiên đăng nhập mới hoặc lấy cookie ra ngoài.

## Kiểm thử và giới hạn

- `check_motion_agent.py`: Chromium thật + settings/gate/baseline/download của SDK pin 0.108.0 với giao diện provider giả lập; giữ chip clip và ảnh đúng thứ tự, giữ lời prompt, Omni 1.2 Flash/x1, Approve một lần, tải MP4, chặn mất ảnh và gate thứ hai. Phần upload chuẩn bị được fixture thay thế, tải kết quả qua HTTP cục bộ. Chạy với SDK/deps trên PYTHONPATH hoặc MOTION_TEST_SDK_SITE.
- `check_motion_agent_result.py`: nguồn 0,8 giây cắt thật, CLI con giả lập trả 4 giây; MotionFlow probe và nhận kết quả; cùng kết quả vẫn bị từ chối trên edit strict. Xác minh bytes nguồn/ảnh và prompt của request.
- `check_motion_test_v22.py`: UI bản test gửi Agent/allow-duration đúng cờ, mapping hai người và các vai trò, lịch sử/đánh giá lưu riêng, lỗi nguồn không fallback.
- `check_motion_flow_e2e.py`: luồng edit cũ, shared ledger/account, CLI con, nhận/duyệt và hàng đợi vẫn qua.

**Chưa chạy bản EXE/PowerShell trên Windows hoặc tạo Flow thật trong phiên tài khoản người dùng.** Chưa thể bảo đảm mọi selector khớp phiên Flow hiện tại hoặc kết luận V2.2 bám motion tốt hơn V1. Agent là tái tạo bằng prompt và nguyên liệu, không phải engine Motion Transfer có khóa chuyển động. Cần đánh giá hành động/tương tác của video thực tế sau khi tạo.

## Hai tin nhắn và thanh tiến độ

Tin 1 yêu cầu đọc video/ảnh, mô tả trạng thái đầu, chuỗi động tác, hướng/nhịp, tương tác tay–đồ, camera và điều chỉnh theo cấu tạo đồ mới. Có mapping R1… theo vai trò/đối tượng thực tế. Chưa tạo video.

Chờ tối đa 120 giây để nhận câu trả lời mới, nội dung ổn định và Agent hết trạng thái bận. Nếu Agent đề nghị tạo/video phát sinh ngay trong lượt phân tích, không Approve hoặc gửi tin tạo tiếp. Giữ bộ chặn request tạo của SDK trong lượt chỉ phân tích. Không tự gửi lại.

Tin 2 yêu cầu tạo đúng một video mới theo phân tích trong cùng cuộc trò chuyện. Tận dụng nguyên liệu đã gửi, không upload lại; kiểm tra câu phân tích vẫn trong cùng project/chat. Nếu Flow còn giữ chip trong draft thì tiếp tục kiểm tra chip, nếu draft đã được gửi và trống thì dùng ngữ cảnh tin 1 đã xác nhận. Không chuyển sang một cuộc chat mới hoặc bỏ ngữ cảnh video.

Lịch sử giữ nguyên văn hai prompt và phần trả lời phân tích. Backend lưu analysis-prompt.txt, motion-analysis.txt trong thư mục chẩn đoán của lượt. V1/V2.2/Custom không tự đổi thành hai lượt.

Thanh tiến độ gồm 6 bước: chuẩn bị → upload/gắn → phân tích → gửi tạo → Flow xử lý → tải/kiểm tra. Có thời gian đã chờ và tuổi của lần đọc trạng thái gần nhất. Đây là bước của app, không phải % GPU/render Flow; không đọc được trạng thái sẽ hiện rõ sau 10 giây.

Kiểm thử mới xác minh hai tin cùng chat, không upload lại, không Approve ở tin 1, chỉ một Approve ở tin 2, lưu phân tích và vẫn tải MP4 qua SDK. Giao diện kiểm tra prompt sửa tay và tiến độ hoàn tất. Chưa có thử nghiệm chất lượng video thực tế với prompt mới; không khẳng định bám hành động tốt hơn.

## Bản prompt thử lại 2.4.1

Chỉ thay prompt mặc định của Motion · 2 tin nhắn. Bỏ câu cho phép đầu ra dài hơn nguồn. Nêu rõ Omni 1.2 Flash, giữ cấu hình đang chọn, không tự tăng chất lượng/thời lượng. Prompt yêu cầu chỉ báo lại nếu cần vượt 12 credit. Đây là chỉ dẫn cho Agent, **không phải trần credit cưỡng chế trong SDK**; chưa xác minh mức giá thực tế sau thay đổi.

Giữ companion .219; không cần cài cập nhật app. Đóng test cũ rồi mở EXE 2.4.1. Prompt sửa tay và các chế độ V1/V2.2/Custom không bị tự ghi đè. Để thử khung mới, dùng chế độ mặc định Motion · 2 tin nhắn hoặc Tạo lại prompt mặc định.

Upload, mapping, hai lượt Agent, phê duyệt, nhận video, thanh tiến độ và lịch sử giữ nguyên. Backend vẫn nhận file đầu ra khác thời lượng nguồn theo chính sách trước đó; thay đổi này bỏ lời yêu cầu kéo dài trong prompt, không tự cắt kết quả. Chưa kiểm thử tạo/giá/video thực tế trên Flow.

## 2.4.2 — Lượt cũ chưa rõ giữ hàng đợi

Companion .220 bổ sung quyền tạo lượt mới cho lịch sử test. Khi Tạo bị chặn, bản test hiện danh sách lượt cũ và nút **Tạo lượt mới, giữ lịch sử cũ**. Người dùng xác nhận rõ lượt cũ có thể đã tạo video/tốn credit và đồng ý một lượt mới dùng đầu vào đang chọn. Không tự mở khóa khi chưa xác nhận.

Backend kiểm tra cùng tài khoản, phòng, trạng thái unknown và không có tác vụ đang chạy. Ghi dấu allow-new riêng, giữ nguyên trạng thái unknown/kết quả/diagnostics của lượt cũ, không tuyên bố chưa tính phí hoặc chưa có video. Không gửi lại request ID cũ. Sau xác nhận và hàng đợi trống, bản test chỉ tạo một request mới. Nếu còn lượt khác hoặc có tác vụ đang chạy thật, vẫn hiện rõ để xử lý, không tự bỏ qua. Chỉ mở các lượt thuộc lịch sử test, không tự sửa lượt ở dự án khác.

Đã kiểm thử UI bị chặn không gửi job; nút mới sau xác nhận gửi đúng một job. Ledger giữ unknown/diagnostics, kiểm tra tài khoản/active/thiếu xác nhận và idempotency đều qua. Chưa chạy Flow thật/Windows. Luồng upload/Agent/prompt/nhận video giữ nguyên bản 2.4.1.
