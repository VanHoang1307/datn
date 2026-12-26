# Báo cáo kiểm thử và đánh giá — TLU Smart Parking (giai đoạn 8)

Ngày kiểm thử: 09/12/2026; bổ sung thu phí, điều hướng ngày 20/12/2026. Số liệu gốc nằm trong `reports/` và có thể sinh lại bằng các lệnh ở cuối tài liệu.

## 1. Môi trường kiểm thử

| Thành phần | Cấu hình |
|---|---|
| Máy | Intel Core i5-6300U (2 nhân, 4 luồng, 2,4 GHz), RAM 7,9 GB, không có GPU NVIDIA |
| Hệ điều hành | Windows 11 Pro |
| Phần mềm | Python 3.14, PyTorch 2.15 (CPU), Ultralytics 8.4.231, OpenCV 5.1, FastAPI 0.166, SQLAlchemy 2.1 |
| CSDL | MariaDB 10.4.32 (XAMPP), tương thích MySQL |
| Dữ liệu | PUCPR+: 100 ảnh huấn luyện, 25 ảnh test (8 Cloudy, 8 Sunny, 9 Rainy), 1280×720; 315 vị trí đỗ |

## 2. Kiểm thử tự động (pytest)

Chạy bằng `python -m pytest -v` trên CSDL riêng `tlu_smart_parking_test` (tạo lại mỗi lần chạy). **Kết quả: 45/45 test đạt** (`reports/pytest_result.txt`, 47 giây). Ca 28–38: nhận dạng biển số tại cổng; ca 39–42: thu phí; ca 43–45: điều hướng tới chỗ trống.

| # | Nhóm | Ca kiểm thử | Kết quả |
|---|---|---|---|
| 1 | Thuật toán ô đỗ | Chuyển đa giác chuẩn hoá sang pixel | Đạt |
| 2 | Thuật toán ô đỗ | Điểm nằm trong/ngoài đa giác | Đạt |
| 3 | Thuật toán ô đỗ | Tỷ lệ chồng lấn tính theo diện tích ô | Đạt |
| 4 | Thuật toán ô đỗ | Không có xe → mọi ô trống | Đạt |
| 5 | Thuật toán ô đỗ | Xe nằm trong ô → ô có xe | Đạt |
| 6 | Thuật toán ô đỗ | Xe đè lên 2 ô → chỉ gán cho 1 ô (ô chứa tâm xe) | Đạt |
| 7 | Thuật toán ô đỗ | Xe chỉ chạm mép ô (dưới ngưỡng) → bỏ qua | Đạt |
| 8 | Thuật toán ô đỗ | 2 xe cùng ô → giữ độ tin cậy cao hơn | Đạt |
| 9 | Bảo mật | Băm mật khẩu có salt ngẫu nhiên, xác thực đúng/sai | Đạt |
| 10 | Bảo mật | Token hợp lệ; token bị sửa/giả bị từ chối | Đạt |
| 11 | Bảo mật | Token hết hạn bị từ chối | Đạt |
| 12 | Bảo mật | Đổi mật khẩu hoặc khoá tài khoản → token cũ mất hiệu lực | Đạt |
| 13 | Đăng nhập | Chưa đăng nhập: trang chủ chuyển về /login | Đạt |
| 14 | Đăng nhập | Chưa đăng nhập: API và ảnh /media trả 401 | Đạt |
| 15 | Đăng nhập | Sai mật khẩu → 401 | Đạt |
| 16 | Đăng nhập | Đăng nhập, xem thông tin, đăng xuất; không lộ mã băm mật khẩu | Đạt |
| 17 | Đăng nhập | Sai 5 lần liên tiếp → lần 6 bị khoá tạm (429) | Đạt |
| 18 | Phân quyền | Nhân viên xem được, không thêm/sửa/xoá, không xem tài khoản (403) | Đạt |
| 19 | Quản lý | Thêm/sửa/xoá ô tô; biển số trùng (409); dữ liệu sai (422) | Đạt |
| 20 | Quản lý | Ngưỡng >100% (422); mã khu trùng (409); đa giác <3 điểm (422); khu không tồn tại (409); xoá khu vực xoá theo camera và vị trí đỗ | Đạt |
| 21 | Tài khoản | Thiếu mật khẩu, tên có dấu (422); admin tự hạ quyền/tự xoá (400) | Đạt |
| 22 | Tài khoản | Đổi mật khẩu: sai mật khẩu cũ, mật khẩu ngắn, mật khẩu cũ không dùng được nữa | Đạt |
| 23 | Nhận diện | Ảnh bãi kín → 280–320 xe; Dashboard khớp; cảnh báo gần đầy mở; ảnh kết quả xem được. Ảnh bãi trống → sinh sự kiện “trống”, cảnh báo tự đóng; thống kê có dữ liệu | Đạt |
| 24 | Nhận diện | File không phải ảnh (422), ảnh quá dung lượng (413); camera không bị đánh dấu lỗi | Đạt |
| 25 | Nhận diện | Nguồn camera hỏng → trạng thái lỗi + cảnh báo; sửa nguồn → tự đóng cảnh báo; chỉ giữ N ảnh mới nhất | Đạt |
| 26 | Cảnh báo | Độ trễ: 86% mở, 82% vẫn giữ, 79% đóng, 84% không mở lại, 100% chuyển “đầy” | Đạt |
| 27 | Chống nhiễu | Ô chỉ đổi trạng thái khi trạng thái mới lặp lại đủ số khung hình | Đạt |
| 28 | Biển số | Biển 1 dòng: ghép đúng thứ tự trái → phải dù ký tự trả về lộn xộn | Đạt |
| 29 | Biển số | Biển 2 dòng: dòng trên là mã tỉnh + sê-ri (30A, 29D1), dòng dưới là số thứ tự | Đạt |
| 30 | Biển số | Biển 1 dòng chụp nghiêng không bị tách nhầm thành 2 dòng | Đạt |
| 31 | Biển số | Hai hộp trùng vị trí → giữ ký tự tin cậy hơn | Đạt |
| 32 | Biển số | Sửa nhầm chữ/số theo vị trí (I→1 ở mã tỉnh, 8→B ở sê-ri, D→0 ở số thứ tự); sê-ri 2 chữ giữ nguyên | Đạt |
| 33 | Biển số | Định dạng hiển thị (51G-290.34, 51LD-123.45); chuỗi sai định dạng bị loại | Đạt |
| 34 | Cổng vào/ra | Xe đăng ký vào; ra với biển đọc lệch 1 ký tự vẫn khớp gần đúng; xe lạ; không đọc được; số liệu trong ngày, xe trong bãi; lọc lịch sử; xoá ô tô vẫn giữ lượt | Đạt |
| 35 | Cổng vào/ra | Không tải ảnh → dùng camera cổng mô phỏng; thư mục ảnh không tồn tại → 422 | Đạt |
| 36 | Cổng vào/ra | Hướng sai, file không phải ảnh (422); chưa đăng nhập (401); chưa có mô hình (503) | Đạt |
| 37 | Cổng vào/ra | Khoảng cách chỉnh sửa; lệch 1 ký tự với 2 ô tô → coi là xe lạ | Đạt |
| 38 | Cổng vào/ra | Mô hình YOLOv8n thật đọc được biển số đúng định dạng trên ≥ 80% ảnh cổng mẫu | Đạt |
| 39 | Thu phí | Công thức: miễn phí 10 phút đầu, lượt đầu, giờ vượt làm tròn lên, trần mỗi ngày, sang ngày thứ hai, không trần, không rõ giờ vào, đối tượng miễn phí | Đạt |
| 40 | Thu phí | Sinh viên vào, 5 giờ sau ra → phiếu 15.000 đ ghép đúng lượt vào; nhân viên xác nhận đã thu; thu lần hai → 409; doanh thu, lọc phiếu đúng | Đạt |
| 41 | Thu phí | Giảng viên gửi 9 giờ → miễn phí; xe lạ ra ngay → miễn phí kèm ghi chú; ra không có lượt vào → một lượt; không đọc được biển số → không lập phiếu | Đạt |
| 42 | Thu phí | Chỉ quản trị viên sửa bảng giá (nhân viên 403); đối tượng không tồn tại 404; giá âm 422 | Đạt |
| 43 | Điều hướng | Dijkstra trên đồ thị nhỏ: độ dài đúng, ô gần có đường ngắn hơn; rẽ trái/phải/đi thẳng, ô bên trái/phải đúng | Đạt |
| 44 | Điều hướng | Ba lần gợi ý liên tiếp → ba ô khác nhau theo thứ tự gần cổng (giữ chỗ); hết ô → 409; bảng chỉ dẫn đếm đúng theo làn; Dashboard đánh dấu ô giữ chỗ | Đạt |
| 45 | Điều hướng | Xe vào qua cổng được gợi ý ô gần nhất (C20, không phải H05); xe ra không gợi ý; bãi đầy vẫn ghi lượt vào, không gợi ý | Đạt |

## 3. Kiểm thử chức năng trên giao diện (thủ công)

Thực hiện trên trình duyệt với tài khoản quản trị và nhân viên.

| Chức năng | Thao tác | Kết quả |
|---|---|---|
| Đăng nhập / đăng xuất | Đăng nhập đúng, sai; đăng xuất | Đạt |
| Tổng quan | Số liệu, ảnh camera, sơ đồ 315 ô, biểu đồ, sự kiện, cảnh báo; tự làm mới 5 giây | Đạt |
| Nhận diện ngay | Bấm nút → thông báo số xe, số liệu cập nhật | Đạt |
| Lịch sử | Lọc sự kiện theo mã ô và loại; xem ảnh từng lần nhận diện | Đạt |
| Thống kê | Biểu đồ theo giờ (24 giờ/7 ngày/30 ngày), số xe theo lần, bảng độ chính xác | Đạt |
| Quản lý khu vực, ô đỗ, camera, ô tô | Thêm, sửa, xoá, tìm kiếm | Đạt |
| Tài khoản | Danh sách tài khoản; tạo nhân viên và đổi mật khẩu kiểm tra qua API (test #21, #22) | Đạt |
| Phân quyền nhân viên | Không thấy nút thêm/sửa/xoá và mục Tài khoản | Đạt |
| Giao diện hẹp (≤ 960 px) | Menu thu gọn, không tràn ngang | Đạt (sau khi sửa lỗi 3, mục 6) |
| Vòng tự nhận diện | Server chạy với chu kỳ 10–20 giây, Dashboard cập nhật | Đạt |
| Cổng vào/ra | Cho lần lượt 17 ảnh camera cổng mô phỏng qua cổng: xe đã đăng ký hiện tên, đối tượng chủ xe; xe lạ hiện cảnh báo và nút “Đăng ký ô tô này”; chọn “Xe ra” thì số xe trong bãi giảm đúng | Đạt |
| Cổng vào/ra: dữ liệu lỗi | Tải tệp không phải ảnh → thông báo lỗi, không ghi lượt; ảnh không có biển số (ảnh bãi đỗ) → ghi lượt “Không đọc được” | Đạt |
| Lịch sử cổng | Lọc theo trạng thái (xe lạ, không đọc được), hướng ra, tìm theo biển số | Đạt |
| Tổng quan: thẻ cổng | Số lượt vào, ra, xe lạ, xe đang trong bãi, tiền đã thu khớp với trang Cổng vào/ra và Thu phí; hiện cảnh báo xe lạ gần nhất | Đạt |
| Xe vào: gợi ý chỗ | Xe vào qua cổng → ô gợi ý, các bước chỉ đường, đường đi trên ảnh bãi; ô gợi ý tô xanh dương trên sơ đồ Dashboard; bãi hết chỗ → báo không còn ô trống | Đạt |
| Xe ra: thu phí | Xe lạ gửi 4 giờ 14 phút → 40.000 đ; xe lạ gửi 5 giờ 9 phút → 50.000 đ; ra không có lượt vào → 30.000 đ kèm ghi chú; bấm “Đã thu” → phiếu đổi trạng thái, tiền đã thu trong ngày tăng | Đạt |
| Thu phí | Lọc phiếu theo biển số, trạng thái; biểu đồ doanh thu 7 ngày; phí tạm tính của xe trong bãi; quản trị viên sửa bảng giá, nhân viên không thấy nút sửa | Đạt |
| Bảng chỉ dẫn | Số chỗ trống theo làn khớp sơ đồ ô; mũi tên hướng rẽ; nút gợi ý chỗ cho xe tiếp theo; toàn màn hình; tự làm mới 5 giây | Đạt |
| Không lỗi JavaScript | Theo dõi bảng điều khiển trình duyệt khi mở các trang Cổng vào/ra, Thu phí, Bảng chỉ dẫn, Tổng quan: không có lỗi | Đạt |

## 4. Đánh giá mô hình YOLOv8m

### 4.1. Phát hiện ô tô (Ultralytics val, tập test PUCPR+)

| Chỉ số | Giá trị |
|---|---|
| Precision | 0,979 |
| Recall | 0,971 |
| mAP@0.5 | 0,988 |
| mAP@0.5:0.95 | 0,639 |
| Số hộp xe | 3.920 trên 25 ảnh |

Biểu đồ PR, F1, confusion matrix: `reports/model_val/`. Lưu ý: tập test chính thức của PUCPR+ cũng là tập validation dùng để chọn `best.pt` khi huấn luyện, nên kết quả có thể lạc quan hơn một chút so với dữ liệu hoàn toàn mới.

### 4.2. Xác định trạng thái ô đỗ (25 ảnh × 315 ô = 7.875 lượt ô)

Trạng thái “đúng” được tính từ hộp nhãn gốc bằng cùng thuật toán gán ô. Ngưỡng tin cậy 0,35.

| Chỉ số | Giá trị |
|---|---|
| Accuracy | 98,67% |
| Precision (có xe) | 98,83% |
| Recall (có xe) | 98,44% |
| F1 | 0,986 |
| Ma trận nhầm lẫn | TP 3.788 · FP 45 · FN 60 · TN 3.982 |
| Sai số đếm xe | MAE 3,44 · RMSE 4,74 xe/ảnh |

Theo điều kiện thời tiết:

| Thời tiết | Số ảnh | Accuracy | F1 | MAE đếm xe |
|---|---|---|---|---|
| Nhiều mây (Cloudy) | 8 | 99,21% | 0,989 | 2,62 |
| Mưa (Rainy) | 9 | 98,38% | 0,988 | 4,33 |
| Nắng (Sunny) | 8 | 98,45% | 0,981 | 3,25 |

Trời nắng có F1 thấp nhất do bóng đổ và vùng chói; trời mưa đếm sai nhiều hơn do mặt đường phản chiếu.

### 4.3. So sánh mô hình gốc và mô hình fine-tune

| Mô hình | Ngưỡng | Accuracy ô | Precision | Recall | F1 | MAE đếm xe |
|---|---|---|---|---|---|---|
| YOLOv8m COCO gốc (lớp car) | 0,25 | 52,91% | 0,986 | 0,037 | 0,071 | 150,8 |
| YOLOv8m COCO gốc (lớp car) | 0,35 | 52,34% | 1,000 | 0,025 | 0,048 | 152,8 |
| YOLOv8m COCO gốc (lớp car) | 0,50 | 51,75% | 1,000 | 0,013 | 0,025 | 154,8 |
| YOLOv8m fine-tune PUCPR+ | 0,25 | 98,82% | 0,984 | 0,993 | 0,988 | 6,6 |
| **YOLOv8m fine-tune PUCPR+** | **0,35** | **98,67%** | **0,988** | **0,984** | **0,986** | **3,4** |
| YOLOv8m fine-tune PUCPR+ | 0,50 | 97,98% | 0,997 | 0,962 | 0,979 | 4,8 |

Nhận xét:
- Mô hình COCO gốc gần như không phát hiện được ô tô khi nhìn từ trên cao (recall 1–4%), vì COCO chủ yếu chụp xe ngang tầm mắt và xe trong ảnh PUCPR+ rất nhỏ. **Fine-tune trên PUCPR+ là bắt buộc** với bài toán này.
- Ngưỡng 0,25 có accuracy ô cao hơn một chút nhưng sinh thêm hộp trùng (MAE 6,6). Ngưỡng 0,5 bỏ sót xe (recall 0,962). **Chọn 0,35** vì cân bằng nhất, đếm xe chính xác nhất.

### 4.4. Nhận dạng biển số (`tools/evaluate_plates.py`)

Ngưỡng tin cậy như khi chạy: 0,4 (tìm biển số), 0,35 (đọc ký tự). Kết quả đầy đủ: `reports/plate_evaluation.json`.

| Mô hình | Dữ liệu | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|---|---|
| YOLOv8n tìm biển số | LP_detection val, 1.652 ảnh, 1.667 biển | 0,996 | 0,986 | 0,989 | 0,688 |
| YOLOv8n đọc ký tự (30 lớp) | OCR val, 648 ảnh, 5.435 ký tự | 0,973 | 0,967 | 0,982 | 0,749 |

| Đọc nguyên biển | Số ảnh | Đúng cả biển | Độ chính xác ký tự | Đúng định dạng |
|---|---|---|---|---|
| Trên ảnh biển số đã cắt (OCR val) | 583 | 91,3% | 98,4% | 98,5% |
| Toàn luồng, ảnh ô tô (LP_detection val) | 17 | 94,1% (16/17) | 97,8% | 100% |
| Toàn luồng, ảnh xe máy (LP_detection val) | 80 | 96,3% (77/80) | 99,4% | 100% |

Ghi chú:
- Toàn luồng chỉ dùng ảnh mà bản cắt biển số không có trong dữ liệu huấn luyện mô hình ký tự. Đáp án lấy từ nhãn bộ OCR; 6 ảnh đọc sai có nhãn không khớp với biển trên ảnh đã được sửa theo ảnh (danh sách trong `label_corrections` của file JSON). Ảnh đọc đúng chưa được soát lại đáp án.
- 4 ảnh còn sai: Y đọc thành V; ký tự đầu mờ (6 thành 3); khung hình nhiễu sọc, biển nhỏ, mất một ký tự sê-ri; ô tô có thanh chắn barie che một phần biển.
- Kiểm thử trên giao diện với 17 ảnh camera cổng mô phỏng: đọc đúng 16 biển; ảnh sai là xe không đăng ký nên kết quả “Xe lạ” vẫn đúng.

### 4.5. Thu phí và điều hướng

- **Thu phí:** số tiền theo bảng giá sinh viên (10.000 đ / 4 giờ đầu, +5.000 đ/giờ, trần 30.000 đ/24 giờ, miễn phí 10 phút đầu): 5 phút → 0 đ; 11 phút → 10.000 đ; 4 giờ → 10.000 đ; 4 giờ 1 phút → 15.000 đ; 6 giờ 30 phút → 25.000 đ; 20 giờ → 30.000 đ (trần); 30 giờ → 60.000 đ (trần 2 ngày); không rõ giờ vào → 10.000 đ. Đúng như công thức (2.2) của báo cáo.
- **Điều hướng** trên sơ đồ bãi PUCPR+ (12 nút, 11 cạnh, 315 ô): ô gần cổng nhất theo đường đi là L14, L15 (187 điểm ảnh), xa nhất C01 (1.624). Ô I28 gần cổng nhất theo đường thẳng (74 điểm ảnh) nhưng đứng thứ 7 theo đường đi (276); 3,7% trong 20.000 cặp ô ngẫu nhiên bị đảo thứ tự xa – gần nếu dùng đường thẳng. Tính đường đi tới cả 315 ô khoảng 7 ms. Chỉ đường bằng lời khớp đường vẽ trên ảnh ở cả 5 làn.

## 5. Hiệu năng

| Hạng mục | Kết quả |
|---|---|
| Suy luận YOLOv8m, PyTorch CPU, imgsz 640 | trung bình 862 ms/ảnh (≈ 1,16 ảnh/giây) |
| Suy luận YOLOv8m, ONNX Runtime CPU | trung bình 1.297 ms/ảnh (chậm hơn 1,5 lần) |
| Một lần nhận diện đầy đủ qua API (đọc ảnh, YOLO, vẽ, lưu ảnh, ghi CSDL) | 0,9–1,4 giây; trung bình 1,26 giây trên 5 lần |
| Lần nhận diện đầu tiên | Trước tối ưu: ~12 giây (nạp mô hình). Sau tối ưu: nạp sẵn khi khởi động server |
| `GET /api/dashboard` (315 ô, sự kiện, cảnh báo) | trung vị 115 ms, p95 166 ms (40 lần) |
| `GET /api/events` (500 sự kiện) | trung vị 131 ms |
| `GET /api/runs` (200 lần) | trung vị 39 ms |
| `GET /api/stats/occupancy` (30 ngày) | trung vị 13 ms |
| Đọc biển số toàn luồng (2 mô hình YOLOv8n, CPU) | trung bình 195 ms/ảnh |
| Tìm đường tới 315 ô (Dijkstra + chiếu lên làn) | khoảng 7 ms |

Kết luận: trên CPU 2 nhân, hệ thống xử lý được khoảng 1 khung hình/giây cho camera 315 ô, đủ cho bài toán bãi đỗ (trạng thái ô thay đổi theo phút). Với chu kỳ tự nhận diện 10 giây, mỗi chu kỳ chỉ mất khoảng 1,3 giây xử lý. ONNX Runtime không nhanh hơn PyTorch trên máy thử nên hệ thống giữ PyTorch; có thể dùng ONNX hoặc OpenVINO bằng biến `TLU_MODEL_PATH` khi triển khai trên máy khác.

## 6. Lỗi phát hiện và đã sửa

| # | Lỗi | Phát hiện bởi | Cách sửa |
|---|---|---|---|
| 1 | API thêm/sửa (POST/PUT) không đọc được dữ liệu JSON | Gọi API thử (giai đoạn 6) | Bỏ `from __future__ import annotations` để FastAPI nhận đúng kiểu dữ liệu |
| 2 | Vòng tự nhận diện và nút “Nhận diện ngay” chạy song song làm trạng thái ô trong CSDL lệch với lần nhận diện | Thử trên giao diện | Khoá theo từng camera + đọc lại trạng thái ô mới nhất trong mỗi lần xử lý |
| 3 | Giao diện bị tràn ngang ở màn hình hẹp | Thử trên giao diện | Cho phép cột nội dung co (`min-width: 0`) |
| 4 | Cảnh báo lỗi camera không tự đóng nếu admin đã đặt lại trạng thái camera | Test tự động #25 | Mỗi lần xử lý ảnh thành công đều đóng cảnh báo lỗi còn mở của camera đó |
| 5 | Kiểm tra cảnh báo lỗi camera theo khu vực: camera thứ hai trong cùng khu bị lỗi thì không có cảnh báo | Rà soát code | Kiểm tra theo từng camera |
| 6 | Ảnh người dùng tải lên bị hỏng lại làm camera chuyển sang “lỗi” | Rà soát code | Tách lỗi đầu vào (422/413) khỏi lỗi camera; giới hạn 15 MB |
| 7 | Cảnh báo “gần đầy” bật/tắt liên tục quanh ngưỡng | Quan sát khi chạy | Độ trễ 5%: chỉ đóng khi giảm dưới (ngưỡng − 5%) |
| 8 | Ảnh kết quả tăng mãi (~260 KB/lần) có thể làm đầy Google Drive | Quan sát khi chạy | Chỉ giữ 300 ảnh mới nhất mỗi camera (`TLU_MEDIA_KEEP`) |
| 9 | Lần nhận diện đầu tiên chậm ~12 giây | Đo hiệu năng | Nạp và chạy thử mô hình khi khởi động server |
| 10 | Có thể dò mật khẩu không giới hạn | Rà soát bảo mật | Khoá 5 phút sau 5 lần sai cho mỗi tên đăng nhập |
| 11 | `data.yaml` của dataset còn đường dẫn máy cũ, không đánh giá/huấn luyện lại được | Chạy đánh giá | Cập nhật đường dẫn mới |
| 12 | Giao diện phụ thuộc CDN: mất Internet thì vỡ giao diện | Rà soát đóng gói | Đưa Bootstrap, Bootstrap Icons, Chart.js vào `web/vendor/` (kiểm tra checksum npm); đã xác nhận trang không gọi ra ngoài |
| 13 | Sau khi cập nhật, trình duyệt vẫn dùng trang giao diện cũ trong bộ nhớ đệm | Thử trên trình duyệt | Gửi `Cache-Control: no-cache` cho trang và file tĩnh (trình duyệt hỏi lại, server trả 304 nếu không đổi) |
| 14 | Biển số 51G29034 bị tách sai thành sê-ri “G2” và số “9034” | Kiểm thử tự động | Ưu tiên sê-ri ngắn khi tách; biển 2 dòng dùng độ dài dòng trên để tách sê-ri |
| 15 | Lúc ra, biển bị đọc lệch 1 ký tự nên xe vẫn bị tính là đang trong bãi | Rà soát mã nguồn | Lượt vào/ra lưu biển số chuẩn hoá của ô tô khớp được, không lưu chuỗi đọc được |
| 16 | Khi bảng `slot_events` lên khoảng 300 nghìn dòng, API Dashboard mất 17–38 giây: MariaDB sắp xếp toàn bộ sự kiện để lấy 8 dòng mới nhất | Quay video demo | Thêm gợi ý `STRAIGHT_JOIN` cho truy vấn sự kiện và lần nhận diện gần nhất để đọc theo chỉ mục từ mới đến cũ, dừng khi đủ số dòng; Dashboard còn khoảng 20–140 ms |

## 7. Hạn chế còn lại

- Dữ liệu thử chỉ từ 1 camera (PUCPR+); chưa thử trên camera thật tại TLU. Vị trí ô được sinh từ nhãn tập huấn luyện; với camera mới cần vẽ lại vùng ô (sửa ở trang Vị trí đỗ).
- Tập test cũng là tập validation khi huấn luyện (xem 4.1).
- Tốc độ trên CPU khoảng 1 khung hình/giây; nhiều camera cần GPU hoặc tăng chu kỳ nhận diện.
- Chưa có HTTPS (chỉ dùng trong mạng nội bộ).
- Nhận dạng biển số mới thử trên ảnh của bộ dữ liệu công khai, chưa có camera cổng thật; số ảnh ô tô có đáp án độc lập còn ít (17 ảnh). Hệ thống chưa biết xe có đỗ đúng ô được gợi ý không.
- Thu phí mới ghi nhận thu tiền mặt, chưa có thanh toán điện tử; bảng giá mặc định chỉ để minh hoạ.
- Sơ đồ đường đi khai báo tay cho một camera; khoảng cách tính bằng điểm ảnh, chịu ảnh hưởng phối cảnh.
- Camera mô phỏng phát xen kẽ ảnh bãi đầy và bãi trống, nên số liệu thống kê theo giờ của bản demo không phản ánh bãi xe thật.

## 8. Lệnh sinh lại kết quả

```powershell
D:\venvs\datn\Scripts\python.exe -m pytest -v
```
```powershell
D:\venvs\datn\Scripts\python.exe tools\evaluate_model.py
```
```powershell
D:\venvs\datn\Scripts\python.exe tools\evaluate_slots.py
```
```powershell
D:\venvs\datn\Scripts\python.exe tools\evaluate_slots.py --compare
```
```powershell
D:\venvs\datn\Scripts\python.exe tools\benchmark_inference.py
```
```powershell
D:\venvs\datn\Scripts\python.exe tools\evaluate_plates.py
```
