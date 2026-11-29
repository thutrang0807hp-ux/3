# SceneForge .202 — File/Blob giữa shell và iframe

Triệu chứng: thông báo “Đang đóng · Ghi kho dữ liệu trên máy / Chuẩn bị thay đổi và kiểm tra media”, chờ lâu. Nhãn này chưa chỉ ra file hoặc công việc cụ thể và còn dùng khi flush không phải đóng app.

## Lỗi đã tái hiện

Shell truyền video dưới dạng File vào iframe workflow. Wrapper IndexedDB của iframe kiểm tra `entry[1] instanceof w.Blob`. File thuộc realm cửa sổ cha nên điều kiện này sai, dù vẫn là Blob gốc bất biến hợp lệ. Vì vậy wrapper không giữ được handle gốc làm bằng chứng immutable; lần sau encode phải so byte hoặc tính hash lại. Với video lớn, đọc lại không cần thiết có thể kéo dài bước chuẩn bị.

Đổi sang native Blob getter brand check, không đoán theo tên/size/type. Giữ toàn bộ kiểm tra source path, key, thứ tự và bằng chứng hash đã lưu. File mới khác identity không được dùng hash cũ chỉ vì metadata giống nhau.

## Kiểm thử

Chromium Linux, iframe cùng origin thực, File MP4 587.630 byte được tạo ở parent và ghi IDB trong iframe:

- Fixture xác nhận File thật không phải instance của Blob constructor trong iframe.
- .201: hai lần thay đổi text rồi checkpoint tạo 4 lần gọi Blob.slice để so byte.
- .202: cùng hai lần cập nhật tạo 0 lần đọc slice media lặp.
- Đổi một byte nhưng giữ nguyên tên/size/type/lastModified: cả hai bản đều phát hiện và lưu hash mới, không tái dùng sai hash cũ.
- Kiểm tra lưu/mở lại với nhật ký dirty: video không đổi không reupload, sửa metadata được giữ, baseline không đổi không ghi lại.
- Hồi quy mất phản hồi commit, receipt khi mở lại, gộp dự án khác nhau, xung đột cùng trường, sao lưu trước khôi phục và hai shell khởi động đều qua.

Đây là chứng minh lỗi và số lần đọc, không phải benchmark thời gian đóng trên Windows hay video hàng GB. Chưa có log/profile máy người dùng để khẳng định duy nhất lỗi này gây mọi độ trễ.

## Thông báo và I/O

Nhãn chung đổi thành “Đang lưu”, đúng cả khi flush để chuyển màn hình hoặc lưu trước đóng. Hiển thị đối chiếu byte / hash / ghi tư liệu mới với tên hoặc đường dẫn record và số MB. Không xóa cảnh báo chờ để che việc chưa lưu.

Upload media có giới hạn chờ 120 giây, bao gồm đọc phản hồi JSON. Hết chờ báo chưa xác nhận ghi, giữ dirty/draft, không tự retry hoặc xác nhận thành công. Kiểm tra asset có sẵn dùng giới hạn 30 giây. Lần đầu ghi file mới vẫn cần kiểm tra/ghi thật; bằng chứng immutable chỉ áp dụng sau ghi đã được xác nhận trong phiên.

Payload so .201 chỉ đổi index.html và studio.html. Workflow, prompt V6.1, Local Analyzer và backend Gemini/Flow khớp byte. Có manifest/SHA kiểm tra, bộ cập nhật sao lưu chương trình. Chưa thực thi EXE Windows.

[Kiểm tra iframe](../diagnostics/media-save-v202/cross-realm.json) · [Kiểm tra payload](../diagnostics/media-save-v202/package-verification.json)
