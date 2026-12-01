# Motion Studio Test V2.4.13

Tắt app/test, cài companion .228 vào đúng thư mục app, mở lại SceneForge rồi chạy test 2.4.13. ZIP thay thế: giải nén và chạy START-MOTION-TEST.cmd.

Prompt Motion khung mới: “Lệnh tạo video (thực hiện tạo ngay)”, xem video để phân tích bối cảnh/góc máy/chuyển động, phân tích ngoại hình sản phẩm trong ảnh, ghép phân vai R1…Rn/target/ghi chú. Kết thúc bằng yêu cầu gọi generate_video_with_references, chỉ đính kèm R1/R2 làm image references, không đính kèm file video vào tool. Nếu chỉ có một ảnh thì danh sách là R1. Khi có R3 trở đi, chúng vẫn ở chat để Agent tham khảo/phân tích; prompt không đưa chúng vào danh sách tool. Tên tool và lựa chọn đầu vào ở bước Agent là yêu cầu trong prompt, chưa có xác minh tool nội bộ Flow đã tuân thủ. App vẫn upload video vào chat làm nguồn phân tích, không đổi luồng uploader.

Chạy nền, không hiện cửa sổ Chrome được bật mặc định. Test truyền headless/headed qua từng request, companion đặt GFLOW_CLI_BROWSER_VISIBILITY để SDK chọn launch thực tế; bỏ thao tác bring-to-front/restore-window trong headless. Không chỉ thu nhỏ cửa sổ. Không tự chuyển sang headed hoặc tự gửi lại khi lỗi. Ô bật/tắt cho phép hiện trình duyệt khi người dùng cần kiểm tra. Không đóng ứng dụng khác hoặc thay cửa sổ Flow người dùng mở thủ công. Tính năng này chỉ áp dụng trình duyệt của các lượt Motion mới; không dọn cửa sổ cũ đã mở.

SDK cho phép chọn headless rõ ràng, nhưng UI video edit headless chưa được upstream bảo đảm như đường auto mặc định. Chưa chạy Windows/Flow thật; không khẳng định headless luôn qua đăng nhập/upload của Google. Nếu cần thao tác hộp thoại trên web, tắt lựa chọn chạy nền trước lượt mới. Giữ phiên tài khoản, khung hình 9:16/16:9, x1, không đọc model, duyệt đúng một video 12 credit, Dừng/Hủy và queue.

Kiểm thử: Settings/FlowApiClient thật nhận headless/headed, foreground không gọi cửa sổ ở headless; env tới child CLI; toàn bộ Agent fixture chạy headless; UI prompt đúng lệnh tool, map R1…Rn/notes và bật/tắt trình duyệt; dừng/queue/download giả lập vẫn hoạt động. Chưa thử Flow thật/Windows.
