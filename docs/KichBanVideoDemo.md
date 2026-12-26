# Kịch bản video demo TLU Smart Parking

- **File video:** `docs/video/Demo_TLU_Smart_Parking.mp4` (1600 × 900, 12 khung hình/giây, H.264, 4 phút 1 giây, 75 MB, không có tiếng).
- **Phụ đề:** `docs/video/phu_de.srt`, cùng nội dung với dòng chú thích đã in trên video.
- **Cách tạo:** quay tự động bằng `tools/make_demo_video.py`: Chrome không giao diện thao tác theo kịch bản dưới đây, con trỏ chuột và chú thích được vẽ thêm khi dựng video.

## Bối cảnh khi quay

- Quay ngày 21/12/2026 trên laptop Intel Core i5-6300U, không GPU, với vòng tự động **tắt** để thứ tự ảnh của camera mô phỏng cố định. Máy chủ dùng để quay chạy trên một bản sao của cơ sở dữ liệu, nên dữ liệu chính không đổi.
- Camera mô phỏng CAM-A1 phát lần lượt 25 ảnh kiểm tra PUCPR+. Trước khi quay, script nhận diện liên tiếp tới ảnh `669_Rainy.jpg` (225/315 ô có xe), nên lần bấm "Nhận diện ngay" trong video ra ảnh `670_Rainy.jpg` (302/315 ô có xe, 96%) và cảnh báo "Bãi sắp đầy" mở ngay trong video.
- Ảnh xe ở cổng lấy trong `data/demo_cong`. Xe ra là xe của sinh viên (51G-102.09) đã vào từ tối hôm trước; số tiền trong video do hệ thống tính từ thời gian gửi thật.
- Thời gian suy luận hiện trong video (khoảng 1,4 giây) dài hơn số đo ở Chương 4 (862 ms) vì trình duyệt quay màn hình chạy cùng lúc trên CPU 2 nhân.
- Ô tô `29A-999.99` được thêm rồi xoá ngay trong video.

## Các cảnh

| Thời điểm | Cảnh | Thao tác trên màn hình | Lời thuyết minh gợi ý |
|---|---|---|---|
| 0:00 – 0:04 | Mở đầu | Thẻ tiêu đề: tên đề tài, sinh viên, giảng viên hướng dẫn | Em xin giới thiệu video demo hệ thống TLU Smart Parking. |
| 0:04 – 0:14 | Đăng nhập | Gõ tên đăng nhập `admin`, mật khẩu (ẩn), bấm Đăng nhập | Người dùng đăng nhập bằng tài khoản quản trị; hệ thống có hai vai trò là quản trị viên và nhân viên bãi xe. |
| 0:14 – 0:21 | Tổng quan | Rê chuột qua các thẻ chỉ số: 315 ô, 225 có xe, 90 trống, 71% | Màn hình Tổng quan cho biết tổng số ô, số ô có xe, ô trống và tỷ lệ lấp đầy so với ngưỡng cảnh báo. |
| 0:21 – 0:31 | Nhận diện ngay | Bấm "Nhận diện ngay", nút chuyển "Đang nhận diện...", số liệu đổi theo | Hệ thống lấy khung hình mới từ camera, YOLOv8m phát hiện ô tô, thuật toán gán xe vào ô cập nhật trạng thái 315 ô. Bãi tăng lên 302 ô có xe, 96%, nên cảnh báo sắp đầy được mở ngay. |
| 0:31 – 0:35 | Ảnh kết quả | Con trỏ chỉ vào ảnh camera đã vẽ khung | Khung đỏ là ô có xe, khung xanh là ô trống, hộp vàng là ô tô mô hình phát hiện được. |
| 0:35 – 0:49 | Biểu đồ, sơ đồ ô | Cuộn xuống biểu đồ và sơ đồ 315 ô | Phía dưới là diễn biến tỷ lệ lấp đầy qua các lần nhận diện và sơ đồ 315 ô theo 12 hàng A đến L; ô xanh dương là ô đang giữ cho xe vừa vào cổng. |
| 0:49 – 0:59 | Xe vào: đọc biển số | Mở Cổng vào/ra, chọn ảnh xe, bấm "Nhận diện ảnh đã chọn" | Khi xe tới cổng, hai mô hình YOLOv8n lần lượt tìm vùng biển số và đọc từng ký tự. |
| 0:59 – 1:05 | Đối chiếu biển số | Con trỏ chỉ vào biển số và thông tin chủ xe | Biển số khớp với danh sách ô tô đã đăng ký nên hiện chủ xe và đối tượng; xe không có trong danh sách sẽ bị cảnh báo là xe lạ. |
| 1:05 – 1:26 | Điều hướng | Khung điều hướng: ô được gợi ý, các bước chỉ đường, đường đi vẽ trên ảnh bãi | Hệ thống tìm ô trống gần cổng nhất theo đường đi bằng thuật toán Dijkstra, chỉ đường từng bước và giữ ô này 10 phút. |
| 1:26 – 1:41 | Xe ra: tính phí | Chọn "Xe ra", chọn ảnh xe của sinh viên, bấm nhận diện; hiện thời gian gửi và số tiền | Khi xe ra, hệ thống tìm lượt vào gần nhất của cùng biển số và tính phí theo đối tượng, thời gian gửi. Xe của sinh viên này đã gửi qua đêm nên phí bằng mức trần 30.000 đồng một ngày. |
| 1:41 – 1:47 | Xác nhận đã thu | Bấm "Đã thu", phiếu chuyển trạng thái | Nhân viên thu tiền rồi xác nhận; phiếu ghi người thu, giờ thu và không thể thu hai lần. |
| 1:47 – 1:54 | Trang Thu phí | Mở Thu phí: các thẻ tổng hợp, danh sách phiếu, bảng giá | Trang Thu phí tổng hợp tiền đã thu trong ngày, phiếu chờ thu, doanh thu 7 ngày và bảng giá theo năm đối tượng. |
| 1:54 – 2:02 | Xe đang trong bãi | Cuộn xuống bảng xe đang trong bãi | Với mỗi xe đang trong bãi, hệ thống tính sẵn số tiền phải trả nếu ra lúc này. |
| 2:02 – 2:08 | Bảng chỉ dẫn | Mở Bảng chỉ dẫn: chỗ trống từng làn, ô mời xe tiếp theo | Bảng chỉ dẫn dành cho màn hình đặt ở cổng: số chỗ trống theo từng làn, ô mời xe tiếp theo và đường đi. |
| 2:08 – 2:18 | Gợi ý cho xe tiếp theo | Bấm "Gợi ý chỗ cho xe tiếp theo", ô mời đổi sang ô khác | Ô vừa gợi ý được giữ lại nên xe sau được mời vào ô khác, tránh hai xe cùng tới một chỗ. |
| 2:18 – 2:30 | Lịch sử sự kiện | Mở Lịch sử, gõ mã ô vào ô lọc | Mỗi lần một ô đổi trạng thái được ghi thành sự kiện, có thể lọc theo mã ô. |
| 2:30 – 2:39 | Lần nhận diện | Chuyển thẻ Lần nhận diện, mở ảnh kết quả, đóng lại | Mỗi lần nhận diện lưu số xe, thời gian suy luận và ảnh kết quả để kiểm chứng. |
| 2:39 – 2:45 | Lượt xe vào/ra | Chuyển thẻ Lượt xe vào/ra | Mọi lượt qua cổng đều được lưu kèm ảnh, biển số, kết quả đối chiếu, ô gợi ý hoặc phí. |
| 2:45 – 2:57 | Thống kê | Mở Thống kê, cuộn xuống phần đánh giá | Trang Thống kê cho tỷ lệ lấp đầy theo giờ, giờ cao điểm và kết quả đánh giá độ chính xác của các mô hình. |
| 2:57 – 3:03 | Cảnh báo | Mở Cảnh báo: danh sách cảnh báo | Cảnh báo mở khi tỷ lệ vượt 85% và chỉ đóng khi giảm dưới 80% để không bật tắt liên tục. |
| 3:03 – 3:15 | Quản lý vị trí đỗ | Gõ "C1" vào ô tìm kiếm, mở form sửa một ô, đóng | Quản trị viên quản lý vị trí đỗ: mã ô, vùng ô trên ảnh và trạng thái hoạt động. |
| 3:15 – 3:36 | Thêm ô tô | Bấm Thêm ô tô, nhập thông tin, Lưu; tìm lại xe vừa thêm | Thêm một ô tô mới; dữ liệu được kiểm tra rồi lưu vào cơ sở dữ liệu. |
| 3:36 – 3:42 | Xoá ô tô | Bấm Xoá, đồng ý ở hộp thoại xác nhận | Thao tác xoá luôn hỏi xác nhận trước. |
| 3:42 – 3:51 | Camera, khu vực | Mở Camera rồi Khu vực bãi đỗ | Camera có thể là thư mục ảnh, video, camera IP qua RTSP hoặc webcam; mỗi khu vực có ngưỡng cảnh báo riêng. |
| 3:51 – 3:58 | Điện thoại | Giao diện 390 × 844: Tổng quan, mở và đóng menu | Giao diện đáp ứng, dùng được trên điện thoại. |
| 3:58 – 4:01 | Kết thúc | Thẻ cảm ơn | Em xin cảm ơn thầy cô đã theo dõi. |

## Thêm lời thuyết minh (tuỳ chọn)

Video không có tiếng. Nếu cần lồng tiếng, có thể dùng Clipchamp (có sẵn trên Windows 11): nhập `Demo_TLU_Smart_Parking.mp4`, ghi âm theo cột "Lời thuyết minh gợi ý" ở trên, rồi xuất lại MP4. Khi chiếu bằng VLC, đặt `phu_de.srt` cùng thư mục và cùng tên với video (hoặc kéo thả vào cửa sổ VLC) để hiện phụ đề.

## Quay lại video

1. Dừng chương trình đang chạy, rồi bật lại với vòng tự động tắt: `.\start_demo.bat -AutoDetectSeconds 0`
2. Nếu đã đổi mật khẩu admin, đặt mật khẩu hiện tại cho lần quay (chỉ có tác dụng trong cửa sổ PowerShell đó): `$env:TLU_ADMIN_PASSWORD = "mật khẩu hiện tại"`. Chưa đổi thì script tự đọc `data/admin_password.txt`.
3. Chạy `D:\venvs\datn\Scripts\python.exe tools\make_demo_video.py` (khoảng 10 phút, không dùng máy cho việc nặng khác). Kết quả ghi đè `docs/video/Demo_TLU_Smart_Parking.mp4` và `phu_de.srt`.
4. Chỉ dựng lại (đổi chú thích, thẻ mở đầu) mà không quay lại: thêm tham số `--dung-lai`.

Khi quay, script cho một xe vào và một xe ra ở cổng, đánh dấu một phiếu đã thu; các lượt này được ghi vào cơ sở dữ liệu đang dùng. Nếu mọi xe đã đăng ký đều đang trong bãi, script cho một xe miễn phí ra trước. Mật khẩu chỉ hiện dạng dấu chấm trong video.
