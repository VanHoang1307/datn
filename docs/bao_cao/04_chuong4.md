# CHƯƠNG 4. KIỂM THỬ VÀ ĐÁNH GIÁ

## 4.1. Môi trường kiểm thử

Toàn bộ kiểm thử và đo đạc được thực hiện trên một máy tính xách tay phổ thông, không có GPU, để đánh giá khả năng triển khai hệ thống với chi phí phần cứng thấp (Bảng 4.1).

Table: Bảng 4.1. Môi trường kiểm thử {w=24,76}
| Thành phần | Cấu hình |
|---|---|
| Phần cứng | Intel Core i5-6300U (2 nhân, 4 luồng, 2,4 GHz), RAM 7,9 GB, không có GPU rời |
| Hệ điều hành | Windows 11 Pro |
| Phần mềm | Python 3.14, PyTorch 2.15 (CPU), Ultralytics 8.4.231, OpenCV 5.1, FastAPI 0.166, SQLAlchemy 2.1 |
| CSDL | MariaDB 10.4.32 (XAMPP), tương thích MySQL |
| Trình duyệt | Google Chrome (kích thước màn hình máy tính và giả lập điện thoại) |
| Dữ liệu | PUCPR+: 25 ảnh kiểm tra (8 nhiều mây, 9 mưa, 8 nắng), 3.920 ô tô; 315 vị trí đỗ |

## 4.2. Kiểm thử chức năng

### 4.2.1. Kiểm thử tự động

Đồ án xây dựng 45 ca kiểm thử tự động bằng pytest, chạy trên một CSDL riêng (`tlu_smart_parking_test`) được tạo lại mỗi lần chạy để không ảnh hưởng dữ liệu thật. Các ca kiểm thử API dùng `TestClient` của FastAPI, gửi yêu cầu HTTP thật qua toàn bộ middleware xác thực. Ca kiểm thử nhận diện chạy mô hình YOLOv8m thật trên ảnh bãi đầy và ảnh bãi trống. Các ca 28–38 thuộc chức năng nhận dạng biển số: thuật toán ghép ký tự được kiểm thử độc lập; nghiệp vụ cổng vào/ra được kiểm thử với kết quả đọc biển số giả lập để kiểm soát chính xác từng tình huống, riêng ca 38 chạy hai mô hình YOLOv8n thật. Các ca 39–42 kiểm thử chức năng thu phí, các ca 43–45 kiểm thử chức năng điều hướng; các ca này dùng lại cách giả lập kết quả đọc biển số và lùi giờ của lượt vào để tạo thời gian gửi xe. Kết quả: **45/45 ca kiểm thử đạt** (Bảng 4.2).

Table: Bảng 4.2. Kết quả kiểm thử tự động {w=6,16,66,12}
| # | Nhóm | Ca kiểm thử | Kết quả |
|---|---|---|---|
| 1 | Thuật toán ô | Chuyển đa giác chuẩn hoá sang điểm ảnh | Đạt |
| 2 | Thuật toán ô | Điểm nằm trong / ngoài đa giác | Đạt |
| 3 | Thuật toán ô | Tỷ lệ chồng lấn tính theo diện tích ô | Đạt |
| 4 | Thuật toán ô | Không có xe → mọi ô trống | Đạt |
| 5 | Thuật toán ô | Xe nằm trong ô → ô có xe | Đạt |
| 6 | Thuật toán ô | Xe đè lên 2 ô → chỉ gán cho ô chứa tâm xe | Đạt |
| 7 | Thuật toán ô | Xe chỉ chạm mép ô (dưới ngưỡng) → bỏ qua | Đạt |
| 8 | Thuật toán ô | 2 xe cùng một ô → giữ xe có độ tin cậy cao hơn | Đạt |
| 9 | Bảo mật | Băm mật khẩu có salt ngẫu nhiên; xác thực đúng / sai | Đạt |
| 10 | Bảo mật | Phiên hợp lệ được chấp nhận; phiên bị sửa hoặc giả bị từ chối | Đạt |
| 11 | Bảo mật | Phiên hết hạn bị từ chối | Đạt |
| 12 | Bảo mật | Đổi mật khẩu hoặc khoá tài khoản → phiên cũ mất hiệu lực | Đạt |
| 13 | Đăng nhập | Chưa đăng nhập: trang chủ chuyển về /login | Đạt |
| 14 | Đăng nhập | Chưa đăng nhập: API và ảnh /media trả 401 | Đạt |
| 15 | Đăng nhập | Sai mật khẩu → 401 | Đạt |
| 16 | Đăng nhập | Đăng nhập, xem thông tin, đăng xuất; không lộ mã băm mật khẩu | Đạt |
| 17 | Đăng nhập | Sai 5 lần liên tiếp → lần thứ 6 bị tạm khoá (429) | Đạt |
| 18 | Phân quyền | Nhân viên xem được dữ liệu; không thêm, sửa, xoá, không xem tài khoản (403) | Đạt |
| 19 | Quản lý | Thêm, sửa, xoá ô tô; biển số trùng (409); dữ liệu sai (422) | Đạt |
| 20 | Quản lý | Ngưỡng > 100% (422); mã khu trùng (409); đa giác < 3 điểm (422); khu không tồn tại (409) | Đạt |
| 21 | Tài khoản | Thiếu mật khẩu, tên có dấu (422); quản trị viên tự hạ quyền, tự xoá (400) | Đạt |
| 22 | Tài khoản | Đổi mật khẩu: sai mật khẩu cũ, mật khẩu quá ngắn; mật khẩu cũ không dùng được nữa | Đạt |
| 23 | Nhận diện | Ảnh bãi đầy → 280–320 xe, Dashboard khớp, cảnh báo gần đầy mở, ảnh kết quả xem được; ảnh bãi trống → sinh sự kiện “trống”, cảnh báo tự đóng, thống kê có dữ liệu | Đạt |
| 24 | Nhận diện | Tệp không phải ảnh (422), ảnh quá dung lượng (413); camera không bị đánh dấu lỗi | Đạt |
| 25 | Nhận diện | Nguồn camera hỏng → trạng thái lỗi và cảnh báo; sửa nguồn → cảnh báo tự đóng; chỉ giữ N ảnh mới nhất | Đạt |
| 26 | Cảnh báo | Độ trễ: 86% mở, 82% vẫn giữ, 79% đóng, 84% không mở lại, 100% chuyển sang “đầy” | Đạt |
| 27 | Chống nhiễu | Ô chỉ đổi trạng thái khi trạng thái mới lặp lại đủ số khung hình | Đạt |
| 28 | Biển số | Biển 1 dòng: ghép đúng thứ tự trái sang phải dù mô hình trả ký tự theo thứ tự bất kỳ | Đạt |
| 29 | Biển số | Biển 2 dòng: dòng trên là mã tỉnh và sê-ri (30A, 29D1), dòng dưới là số thứ tự | Đạt |
| 30 | Biển số | Biển 1 dòng chụp nghiêng không bị tách nhầm thành 2 dòng | Đạt |
| 31 | Biển số | Hai hộp trùng vị trí → giữ ký tự có độ tin cậy cao hơn | Đạt |
| 32 | Biển số | Sửa nhầm chữ – số theo vị trí (I → 1 ở mã tỉnh, 8 → B ở sê-ri, D → 0 ở số thứ tự); sê-ri 2 chữ cái giữ nguyên | Đạt |
| 33 | Biển số | Định dạng hiển thị (51G-290.34, 51LD-123.45); chuỗi sai định dạng bị loại | Đạt |
| 34 | Cổng vào/ra | Xe đã đăng ký vào; lúc ra biển đọc lệch 1 ký tự vẫn khớp gần đúng; xe lạ; không đọc được; số lượt trong ngày, xe đang trong bãi; lọc lịch sử; xoá ô tô vẫn giữ lượt vào/ra | Đạt |
| 35 | Cổng vào/ra | Không tải ảnh lên → dùng ảnh camera cổng mô phỏng; thư mục ảnh không tồn tại → 422 | Đạt |
| 36 | Cổng vào/ra | Hướng không hợp lệ, tệp không phải ảnh (422); chưa đăng nhập (401); chưa có mô hình (503) | Đạt |
| 37 | Cổng vào/ra | Khoảng cách chỉnh sửa; biển lệch 1 ký tự với hai ô tô → không đoán, coi là xe lạ | Đạt |
| 38 | Cổng vào/ra | Hai mô hình YOLOv8n thật đọc được biển số đúng định dạng trên ít nhất 80% ảnh camera cổng mẫu | Đạt |
| 39 | Thu phí | Công thức tính phí: miễn phí 10 phút đầu, lượt đầu, giờ vượt làm tròn lên, trần mỗi ngày, sang ngày thứ hai, không có trần, không rõ giờ vào, đối tượng miễn phí | Đạt |
| 40 | Thu phí | Sinh viên vào, 5 giờ sau ra → phiếu 15.000 đ ghép đúng lượt vào; nhân viên xác nhận đã thu; thu lần hai bị từ chối (409); doanh thu, lọc phiếu đúng | Đạt |
| 41 | Thu phí | Giảng viên gửi 9 giờ → miễn phí; xe lạ ra ngay → miễn phí kèm ghi chú; ra không có lượt vào → tính một lượt; không đọc được biển số → không lập phiếu | Đạt |
| 42 | Thu phí | Chỉ quản trị viên sửa bảng giá (nhân viên 403); đối tượng không tồn tại (404); giá âm (422) | Đạt |
| 43 | Điều hướng | Dijkstra trên đồ thị nhỏ: độ dài đường đi đúng, ô gần hơn có đường đi ngắn hơn; hướng rẽ trái, phải, đi thẳng và vị trí ô bên trái, phải đúng | Đạt |
| 44 | Điều hướng | Ba lần gợi ý liên tiếp cho ba ô khác nhau theo thứ tự gần cổng (ô đã gợi ý được giữ chỗ); hết ô → 409; bảng chỉ dẫn đếm đúng theo làn; Dashboard đánh dấu ô giữ chỗ | Đạt |
| 45 | Điều hướng | Xe vào qua cổng được gợi ý ô gần nhất (C20, không phải H05); xe ra không có gợi ý; bãi đầy vẫn ghi lượt vào nhưng không gợi ý | Đạt |

### 4.2.2. Kiểm thử trên giao diện

Các chức năng được kiểm thử thủ công trên trình duyệt với cả tài khoản quản trị viên và nhân viên (Bảng 4.3).

Table: Bảng 4.3. Kết quả kiểm thử chức năng trên giao diện {w=24,60,16}
| Chức năng | Thao tác kiểm thử | Kết quả |
|---|---|---|
| Đăng nhập, đăng xuất | Đăng nhập đúng, sai; đăng xuất; truy cập khi chưa đăng nhập | Đạt |
| Tổng quan | Số liệu, ảnh camera, sơ đồ 315 ô, biểu đồ, sự kiện, cảnh báo; tự làm mới 5 giây | Đạt |
| Nhận diện ngay | Bấm nút → thông báo số xe; số liệu, ảnh, sơ đồ cập nhật | Đạt |
| Lịch sử | Lọc sự kiện theo mã ô, loại sự kiện; xem ảnh từng lần nhận diện | Đạt |
| Thống kê | Biểu đồ theo giờ (24 giờ, 7 ngày, 30 ngày), số xe theo lần, bảng độ chính xác | Đạt |
| Cảnh báo | Cảnh báo gần đầy, đầy, lỗi camera mở và tự đóng đúng | Đạt |
| Quản lý danh mục | Thêm, sửa, xoá, tìm kiếm khu vực, vị trí đỗ, camera, ô tô | Đạt |
| Tài khoản | Xem danh sách tài khoản; thêm tài khoản, đổi mật khẩu (kiểm tra thêm qua API, ca 21, 22) | Đạt |
| Phân quyền | Tài khoản nhân viên không thấy nút thêm, sửa, xoá và mục Tài khoản | Đạt |
| Giao diện hẹp | Màn hình ≤ 960 px và điện thoại: menu thu gọn, không tràn ngang | Đạt |
| Vòng giám sát | Máy chủ chạy với chu kỳ 10 giây, Dashboard tự cập nhật | Đạt |
| Không phụ thuộc Internet | Theo dõi các yêu cầu mạng của trình duyệt: mọi tài nguyên đều tải từ máy chủ hệ thống | Đạt |
| Cổng vào/ra | Cho lần lượt 17 ảnh camera cổng mô phỏng qua cổng: xe đã đăng ký hiện tên, đối tượng chủ xe; xe lạ hiện cảnh báo và nút “Đăng ký ô tô này”; chọn “Xe ra” thì số xe trong bãi giảm đúng | Đạt |
| Cổng vào/ra: dữ liệu lỗi | Tải tệp không phải ảnh → thông báo lỗi, không ghi lượt; ảnh không có biển số (ảnh bãi đỗ) → ghi lượt “Không đọc được” | Đạt |
| Lịch sử lượt vào/ra | Lọc theo biển số, hướng, kết quả; xem ảnh từng lượt; “Đăng ký ô tô này” mở biểu mẫu đã điền sẵn biển số | Đạt |
| Tổng quan: thẻ cổng | Số lượt vào, ra, xe lạ, xe đang trong bãi, tiền đã thu khớp với trang Cổng vào/ra và Thu phí; hiện cảnh báo xe lạ gần nhất | Đạt |
| Xe vào: gợi ý chỗ | Xe vào qua cổng → hiện ô gợi ý, các bước chỉ đường và đường đi trên ảnh bãi; ô gợi ý tô xanh dương trên sơ đồ Dashboard; bãi hết chỗ → báo không còn ô trống | Đạt |
| Xe ra: thu phí | Xe ra → hiện đối tượng, thời gian gửi, số tiền; bấm “Đã thu” → phiếu chuyển trạng thái, số tiền đã thu trong ngày tăng | Đạt |
| Thu phí | Lọc phiếu theo biển số, trạng thái; biểu đồ doanh thu 7 ngày; phí tạm tính của xe trong bãi; quản trị viên sửa bảng giá, nhân viên không thấy nút sửa | Đạt |
| Bảng chỉ dẫn | Số chỗ trống theo làn khớp sơ đồ ô; mũi tên hướng rẽ; nút gợi ý chỗ cho xe tiếp theo; toàn màn hình; tự làm mới 5 giây | Đạt |

## 4.3. Đánh giá mô hình phát hiện ô tô

### 4.3.1. Phương pháp đánh giá

Mô hình được đánh giá trên 25 ảnh kiểm tra bằng chức năng đánh giá của Ultralytics (công cụ `tools/evaluate_model.py`) với ngưỡng tin cậy 0,001 (để tính đủ đường cong Precision–Recall), ngưỡng IoU của NMS 0,6 và kích thước ảnh 640. Một dự đoán được tính là đúng nếu IoU với hộp thật ≥ 0,5.

### 4.3.2. Kết quả

Table: Bảng 4.4. Kết quả phát hiện ô tô trên tập kiểm tra PUCPR+ {w=50,50}
| Chỉ số | Giá trị |
|---|---|
| Precision | 0,979 |
| Recall | 0,971 |
| mAP@0.5 | 0,988 |
| mAP@0.5:0.95 | 0,639 |
| Số hộp ô tô được đánh giá | 3.920 trên 25 ảnh |

Mô hình đạt mAP@0.5 bằng 0,988: gần như mọi ô tô đều được phát hiện với vị trí chính xác ở mức IoU 0,5. mAP@0.5:0.95 bằng 0,639 thấp hơn đáng kể, do với xe chỉ khoảng 38 × 41 điểm ảnh (và chỉ còn khoảng 19 × 21 điểm ảnh sau khi ảnh được co về 640), lệch vài điểm ảnh đã làm IoU giảm mạnh ở các ngưỡng cao như 0,9 hay 0,95. Với bài toán xác định ô đỗ, độ khớp ở mức IoU 0,5 là đủ, vì xe chỉ cần được gán đúng ô.

Đường cong Precision–Recall (Hình 4.1) bám sát góc trên bên phải, cho thấy mô hình giữ được Precision cao trên hầu hết dải Recall. Hình 4.2 so sánh nhãn thật và dự đoán trên một số ảnh kiểm tra.

![Hình 4.1. Đường cong Precision – Recall của mô hình trên tập kiểm tra](../../reports/model_val/BoxPR_curve.png){w=12}

![Hình 4.2. Kết quả dự đoán của mô hình trên một số ảnh kiểm tra (kèm độ tin cậy)](../../reports/model_val/val_batch0_pred.jpg){w=14}

**Lưu ý:** tập kiểm tra chính thức của PUCPR+ cũng là tập kiểm định (validation) dùng để chọn trọng số `best.pt` trong quá trình huấn luyện, nên kết quả có thể lạc quan hơn một chút so với dữ liệu hoàn toàn mới. Mặt khác, mô hình không được huấn luyện trên ảnh nào của tập này.

## 4.4. Đánh giá độ chính xác xác định trạng thái vị trí đỗ

### 4.4.1. Phương pháp đánh giá

Độ chính xác của hệ thống được đo ở mức **vị trí đỗ** bằng công cụ `tools/evaluate_slots.py`. Với mỗi ảnh kiểm tra, trạng thái “thật” của 315 ô được tính bằng cách đưa các hộp nhãn gốc qua đúng thuật toán gán ô ở mục 2.4.2; trạng thái “dự đoán” được tính từ các hộp do YOLOv8m phát hiện với ngưỡng tin cậy 0,35. Tổng cộng 25 × 315 = 7.875 lượt ô được so sánh. Ngoài ra, số xe phát hiện được của mỗi ảnh được so với số xe thật để tính sai số đếm MAE và RMSE theo công thức (1.6), (1.7).

### 4.4.2. Kết quả

Table: Bảng 4.5. Độ chính xác xác định trạng thái vị trí đỗ (ngưỡng tin cậy 0,35) {w=50,50}
| Chỉ số | Giá trị |
|---|---|
| Accuracy | 98,67% |
| Precision (ô có xe) | 98,83% |
| Recall (ô có xe) | 98,44% |
| F1 | 0,986 |
| TP / FP / FN / TN | 3.788 / 45 / 60 / 3.982 |
| Sai số đếm xe | MAE 3,44 xe/ảnh; RMSE 4,74 xe/ảnh |

Hệ thống xác định đúng trạng thái 98,67% lượt ô, vượt mục tiêu 95% đặt ra ở yêu cầu phi chức năng. Số lỗi bỏ sót (60 ô có xe bị báo trống) và báo nhầm (45 ô trống bị báo có xe) tương đối cân bằng. Trên một ảnh bãi đầy khoảng 300 xe, sai số đếm trung bình 3,44 xe, tức khoảng 1%.

Kết quả theo điều kiện thời tiết được trình bày ở Bảng 4.6. Hệ thống hoạt động ổn định trong cả ba điều kiện, chênh lệch Accuracy giữa các điều kiện dưới 1%. Trời nhiều mây cho kết quả tốt nhất do ánh sáng đều. Trời nắng có F1 thấp nhất do bóng đổ của cây và xe, cùng các vùng chói trên nóc xe. Trời mưa có sai số đếm xe lớn nhất do mặt đường ướt phản chiếu và hạt mưa làm giảm độ tương phản.

Table: Bảng 4.6. Độ chính xác theo điều kiện thời tiết {w=28,14,18,18,22}
| Thời tiết | Số ảnh | Accuracy | F1 | MAE đếm xe |
|---|---|---|---|---|
| Nhiều mây (Cloudy) | 8 | 99,21% | 0,989 | 2,62 |
| Mưa (Rainy) | 9 | 98,38% | 0,988 | 4,33 |
| Nắng (Sunny) | 8 | 98,45% | 0,981 | 3,25 |
| **Toàn bộ** | **25** | **98,67%** | **0,986** | **3,44** |

### 4.4.3. So sánh với mô hình gốc chưa huấn luyện lại

Để đánh giá hiệu quả của việc huấn luyện lại, cùng quy trình được chạy với mô hình YOLOv8m gốc huấn luyện trên COCO, chỉ lấy lớp “car” (Bảng 4.7, Hình 4.3).

Table: Bảng 4.7. So sánh mô hình YOLOv8m gốc (COCO) và mô hình đã huấn luyện trên PUCPR+ {w=26,12,14,14,11,10,13}
| Mô hình | Ngưỡng | Accuracy | Precision | Recall | F1 | MAE đếm xe |
|---|---|---|---|---|---|---|
| YOLOv8m COCO gốc | 0,25 | 52,91% | 0,986 | 0,037 | 0,071 | 150,8 |
| YOLOv8m COCO gốc | 0,35 | 52,34% | 1,000 | 0,025 | 0,048 | 152,8 |
| YOLOv8m COCO gốc | 0,50 | 51,75% | 1,000 | 0,013 | 0,025 | 154,8 |
| YOLOv8m huấn luyện trên PUCPR+ | 0,25 | 98,82% | 0,984 | 0,993 | 0,988 | 6,6 |
| **YOLOv8m huấn luyện trên PUCPR+** | **0,35** | **98,67%** | **0,988** | **0,984** | **0,986** | **3,4** |
| YOLOv8m huấn luyện trên PUCPR+ | 0,50 | 97,98% | 0,997 | 0,962 | 0,979 | 4,8 |

![Hình 4.3. So sánh mô hình gốc và mô hình đã huấn luyện (ngưỡng tin cậy 0,35)](../hinh/bieu_do_so_sanh_mo_hinh.png){w=14}

Mô hình COCO gốc gần như không phát hiện được ô tô nhìn từ trên cao (Recall chỉ 1–4%): ảnh trong COCO chủ yếu chụp xe ngang tầm mắt, kích thước lớn, trong khi xe trong PUCPR+ rất nhỏ và nhìn từ trên xuống. Accuracy khoảng 52% của mô hình gốc chỉ phản ánh việc nó báo gần như mọi ô là trống, trong khi khoảng một nửa số ô thực sự trống. Sau khi huấn luyện trên PUCPR+, F1 tăng từ 0,048 lên 0,986 và sai số đếm xe giảm từ 152,8 xuống 3,4 xe/ảnh. Kết quả khẳng định **huấn luyện lại trên dữ liệu bãi đỗ là bắt buộc** đối với bài toán này.

### 4.4.4. Lựa chọn ngưỡng tin cậy

Hình 4.4 cho thấy ảnh hưởng của ngưỡng tin cậy. Khi tăng ngưỡng từ 0,25 lên 0,5, Precision tăng nhưng Recall giảm do bỏ sót các xe bị che khuất hoặc trong bóng râm. Ngưỡng 0,25 có Accuracy ô cao nhất nhưng sinh thêm các hộp trùng lặp, làm sai số đếm xe tăng lên 6,6. Ngưỡng **0,35** cho F1 gần như cao nhất và sai số đếm xe thấp nhất (3,44), nên được chọn làm ngưỡng mặc định của hệ thống (biến `TLU_DETECT_CONF`).

![Hình 4.4. Ảnh hưởng của ngưỡng tin cậy tới Precision, Recall, F1 và sai số đếm xe](../hinh/bieu_do_nguong_tin_cay.png){w=15}

## 4.5. Đánh giá hiệu năng

### 4.5.1. Tốc độ suy luận

Tốc độ suy luận được đo bằng công cụ `tools/benchmark_inference.py` trên 12 ảnh kiểm tra, kích thước 640, sau khi chạy khởi động. Đồ án so sánh hai cách chạy mô hình: PyTorch (mặc định) và ONNX Runtime (mô hình xuất sang định dạng ONNX), cả hai đều trên CPU (Bảng 4.8).

Table: Bảng 4.8. Tốc độ suy luận YOLOv8m trên CPU Intel Core i5-6300U {w=22,16,16,16,16,14}
| Cách chạy | Nạp mô hình | Trung bình | Trung vị | p95 | Ảnh/giây |
|---|---|---|---|---|---|
| PyTorch | 415 ms | 862 ms | 859 ms | 930 ms | 1,16 |
| ONNX Runtime | 49 ms | 1.297 ms | 1.275 ms | 1.458 ms | 0,77 |

Trên máy thử nghiệm, ONNX Runtime chậm hơn PyTorch khoảng 1,5 lần, nên hệ thống giữ PyTorch làm mặc định; trên máy khác có thể thử ONNX hoặc OpenVINO chỉ bằng cách đổi biến `TLU_MODEL_PATH`.

### 4.5.2. Thời gian xử lý của hệ thống

Table: Bảng 4.9. Thời gian phản hồi của hệ thống {w=55,45}
| Hạng mục | Kết quả |
|---|---|
| Một lần nhận diện đầy đủ qua API (đọc ảnh, YOLOv8m, gán ô, vẽ, lưu ảnh, ghi CSDL) | 0,9 – 1,4 giây; trung bình 1,26 giây |
| Lần nhận diện đầu tiên sau khi khởi động | Trước tối ưu: khoảng 12 giây; sau khi nạp sẵn mô hình: như các lần sau |
| GET /api/dashboard (315 ô, sự kiện, cảnh báo) | Trung vị 115 ms; p95 166 ms |
| GET /api/events (500 sự kiện) | Trung vị 131 ms; p95 149 ms |
| GET /api/runs (200 lần nhận diện) | Trung vị 39 ms; p95 50 ms |
| GET /api/slots (315 ô) | Trung vị 41 ms; p95 47 ms |
| GET /api/stats/occupancy (30 ngày) | Trung vị 13 ms; p95 28 ms |

Trên CPU 2 nhân, hệ thống xử lý khoảng 1 khung hình/giây cho camera 315 ô, trong đó suy luận YOLOv8m chiếm khoảng 70% thời gian. Với bài toán bãi đỗ, trạng thái ô thay đổi theo phút, nên chu kỳ giám sát 10 giây (mỗi chu kỳ chỉ tốn khoảng 1,3 giây xử lý) là đủ đáp ứng thời gian thực; với chu kỳ này, một máy có thể lần lượt phục vụ tối đa khoảng 7 camera. Các API giao diện đều phản hồi dưới 200 ms, đáp ứng yêu cầu dưới 1 giây.

## 4.6. Đánh giá chức năng nhận dạng biển số

### 4.6.1. Phương pháp đánh giá

Chức năng nhận dạng biển số được đánh giá ở ba mức bằng công cụ `tools/evaluate_plates.py`, kết quả lưu trong `reports/plate_evaluation.json`. Ngưỡng tin cậy giống như khi hệ thống chạy: 0,4 cho mô hình tìm biển số và 0,35 cho mô hình đọc ký tự.

1. **Từng mô hình:** Precision, Recall, mAP trên tập kiểm định. Mô hình tìm biển số được đánh giá trên toàn bộ 1.652 ảnh kiểm định của LP_detection (khi huấn luyện chỉ dùng 400 ảnh); mô hình đọc ký tự trên 648 ảnh biển số Việt Nam của tập kiểm định OCR.
2. **Đọc nguyên biển trên ảnh biển số đã cắt:** mô hình ký tự kết hợp thuật toán ghép ký tự (mục 2.4.5) trên 583 ảnh kiểm định OCR có nhãn đủ ký tự (bỏ các ảnh có nhãn thiếu ký tự). Đáp án là chuỗi ghép từ nhãn ký tự.
3. **Toàn luồng như máy chủ:** ảnh xe ở cổng → tìm biển số → đọc ký tự → chuỗi biển số, trên ảnh kiểm định của LP_detection có đáp án lấy từ nhãn bộ OCR. Chỉ giữ những ảnh mà bản cắt biển số không nằm trong dữ liệu huấn luyện mô hình ký tự, còn 17 ảnh ô tô và 80 ảnh xe máy. Khi xem lại từng ảnh đọc sai, em phát hiện 6 ảnh có đáp án (nhãn bộ OCR) không khớp với biển số nhìn thấy trên ảnh, ví dụ ảnh CarLongPlate757 có nhãn 16G-9160 nhưng biển trên ảnh là 51G-491.60. Đáp án của 6 ảnh này đã được sửa theo ảnh; danh sách ghi trong `reports/plate_evaluation.json`. Vì chỉ ảnh đọc sai được xem lại, các ảnh đọc đúng chưa được kiểm tra đáp án lại.

Ba chỉ số được dùng: **tỷ lệ đọc đúng cả biển** (đúng toàn bộ chuỗi mới tính là đúng); **độ chính xác ký tự**, bằng 1 − khoảng cách chỉnh sửa / độ dài đáp án, lấy trung bình trên các ảnh; và **tỷ lệ đúng định dạng** biển số Việt Nam.

### 4.6.2. Kết quả

Table: Bảng 4.10. Độ chính xác hai mô hình biển số trên tập kiểm định {w=34,16,16,17,17}
| Mô hình | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|---|
| Tìm biển số (1.652 ảnh, 1.667 biển số) | 0,996 | 0,986 | 0,989 | 0,688 |
| Đọc ký tự (648 ảnh, 5.435 ký tự, 30 lớp) | 0,973 | 0,967 | 0,982 | 0,749 |

Table: Bảng 4.11. Độ chính xác đọc biển số {w=40,12,16,16,16}
| Cách đánh giá | Số ảnh | Đúng cả biển | Độ chính xác ký tự | Đúng định dạng |
|---|---|---|---|---|
| Đọc trên ảnh biển số đã cắt | 583 | 91,3% | 98,4% | 98,5% |
| Toàn luồng, ảnh ô tô | 17 | 94,1% (16/17) | 97,8% | 100% |
| Toàn luồng, ảnh xe máy | 80 | 96,3% (77/80) | 99,4% | 100% |

Mô hình tìm biển số gần như không bỏ sót biển (Recall 0,986) và rất ít báo nhầm (Precision 0,996). Khi ghép thành chuỗi, trên 9 trong 10 biển số được đọc đúng hoàn toàn và trên 97% ký tự được đọc đúng. Kết quả trên ảnh đã cắt thấp hơn toàn luồng một chút, một phần vì đáp án lấy thẳng từ nhãn bộ OCR, chưa được soát lại như trên. Thời gian xử lý toàn luồng trung bình **195 ms mỗi ảnh** trên CPU (cả hai mô hình), nhanh hơn nhiều so với một lần nhận diện bãi đỗ bằng YOLOv8m, nên không ảnh hưởng tới vòng giám sát.

Bốn ảnh còn đọc sai ở toàn luồng: hai ảnh xe máy lệch một ký tự (Y đọc thành V; ký tự đầu mờ, 6 đọc thành 3), với xe đã đăng ký thì cơ chế khớp gần đúng (lệch đúng một ký tự với duy nhất một xe, mục 2.4.5) vẫn nhận ra đúng xe; một ảnh xe máy có khung hình bị nhiễu sọc, biển số nhỏ nên mất một ký tự của sê-ri; ảnh ô tô còn lại có thanh chắn barie nằm sát, che một phần biển số, nên sai nhiều ký tự. Khi kiểm thử trên giao diện với 17 ảnh camera cổng mô phỏng, hệ thống đọc đúng 16 biển; ảnh đọc sai là một xe không đăng ký, nên kết quả “Xe lạ” vẫn đúng.

Số ảnh ô tô có đáp án độc lập còn ít (17 ảnh), nên kết quả trên ô tô chỉ mang tính tham khảo. Bộ dữ liệu là ảnh chụp ở các bãi xe khác, chưa phải camera cổng của Trường; khi triển khai thật cần thu thập thêm ảnh tại cổng để đánh giá lại và huấn luyện tiếp.

## 4.7. Đánh giá chức năng thu phí và điều hướng

### 4.7.1. Thu phí

Tính đúng số tiền được kiểm tra bằng ca kiểm thử 39 với bảng giá của sinh viên (10.000 đ cho 4 giờ đầu, thêm 5.000 đ mỗi giờ, tối đa 30.000 đ mỗi 24 giờ, miễn phí 10 phút đầu). Bảng 4.12 cho thấy các mốc thời gian quan trọng đều cho kết quả đúng như công thức (2.2), kể cả các trường hợp biên: đúng 4 giờ vẫn là lượt đầu, quá 1 phút được làm tròn lên một giờ, gửi sang ngày thứ hai thì trần được nhân đôi.

Table: Bảng 4.12. Số tiền tính được với bảng giá sinh viên {w=34,22,44}
| Thời gian gửi | Số tiền | Giải thích |
|---|---|---|
| 5 phút | 0 đ | Trong 10 phút miễn phí |
| 11 phút | 10.000 đ | Lượt đầu |
| 4 giờ (240 phút) | 10.000 đ | Vẫn trong lượt đầu |
| 4 giờ 1 phút | 15.000 đ | Lượt đầu + 1 giờ (làm tròn lên) |
| 6 giờ 30 phút | 25.000 đ | Lượt đầu + 3 giờ |
| 20 giờ (1.200 phút) | 30.000 đ | Chạm trần 30.000 đ của ngày đầu |
| 30 giờ (1.800 phút) | 60.000 đ | Sang ngày thứ hai: trần 2 × 30.000 đ |
| Không rõ giờ vào | 10.000 đ | Tính một lượt, ghi chú để nhân viên kiểm tra |

Luồng nghiệp vụ được kiểm thử qua API (ca 40, 41): phiếu được lập đúng lúc xe ra, ghép đúng lượt vào, không thể xác nhận thu hai lần, doanh thu trong ngày tăng đúng số tiền đã thu. Khi kiểm thử trên giao diện với ảnh camera cổng mô phỏng, một xe lạ vào rồi ra sau 4 giờ 14 phút được tính 40.000 đ (30.000 đ lượt đầu và 10.000 đ cho giờ vượt), một xe lạ ra mà không có lượt vào được tính một lượt 30.000 đ kèm ghi chú “không rõ giờ vào”. Độ đúng của phí phụ thuộc vào việc đọc đúng biển số cả lúc vào và lúc ra: nếu lúc vào không đọc được biển số, hệ thống chỉ tính được một lượt; cơ chế khớp gần đúng (mục 2.4.5) giảm bớt trường hợp này với xe đã đăng ký.

### 4.7.2. Điều hướng

Thuật toán tìm đường được kiểm thử trên một đồ thị nhỏ có đáp án tính tay (ca 43) và trên sơ đồ thật của bãi thử nghiệm (ca 44, 45). Trên sơ đồ thật, ô gần cổng nhất theo đường đi là L14, L15 (187 điểm ảnh), xa nhất là C01 (1.624 điểm ảnh). Khoảng cách theo đường đi khác đáng kể so với khoảng cách theo đường chim bay: ô I28 nằm gần cổng nhất trên ảnh (74 điểm ảnh) nhưng xe phải đi hết lối vào rồi rẽ vào đường trục mới tới được, nên chỉ đứng thứ 7 theo đường đi (276 điểm ảnh); ô C20 cách cổng 804 điểm ảnh theo đường chim bay nhưng đường đi dài 1.055 điểm ảnh. Lấy ngẫu nhiên 20.000 cặp ô, 3,7% số cặp có thứ tự xa – gần bị đảo ngược nếu dùng đường chim bay; các cặp này tập trung ở những ô gần cổng, đúng là nơi gợi ý thường rơi vào khi bãi còn nhiều chỗ.

Cơ chế giữ chỗ được kiểm tra bằng cách cho nhiều xe vào liên tiếp khi camera chưa kịp cập nhật: ba lần gợi ý cho ba ô khác nhau (I27, G10, A05) theo đúng thứ tự gần cổng, lần thứ tư báo hết chỗ vì mọi ô trống đều đang được giữ (ca 44). Các bước chỉ đường bằng lời được so với đường vẽ trên ảnh cho các ô ở cả năm làn; hướng rẽ và vị trí ô bên trái, bên phải đều khớp. Thời gian tính đường đi tới toàn bộ 315 ô khoảng 7 ms, nên gợi ý và bảng chỉ dẫn được tính lại theo trạng thái ô mới nhất mà không cần lưu tạm.

Hạn chế: khoảng cách đo bằng điểm ảnh trên ảnh camera, chịu ảnh hưởng của phối cảnh (các làn ở xa camera bị co ngắn), nên chỉ dùng để so sánh xa – gần, chưa quy đổi ra mét; sơ đồ đường đi được khai báo thủ công cho một camera; hệ thống chưa biết xe có đỗ đúng ô được gợi ý hay không, chỉ biết ô đó đã có xe.

## 4.8. Các lỗi phát hiện và khắc phục

Trong quá trình phát triển và kiểm thử, các lỗi trong Bảng 4.13 đã được phát hiện và khắc phục. Các lỗi về logic nghiệp vụ (4, 6, 7, 10, 14, 15) được bổ sung ca kiểm thử tự động tương ứng (ca 25, 24, 26, 17, 33, 34) để tránh lặp lại.

Table: Bảng 4.13. Các lỗi phát hiện và cách khắc phục {w=5,38,17,40}
| # | Lỗi | Phát hiện bởi | Cách khắc phục |
|---|---|---|---|
| 1 | API thêm, sửa không đọc được dữ liệu JSON | Gọi thử API | Bỏ khai báo hoãn kiểu dữ liệu để FastAPI nhận đúng lớp Pydantic |
| 2 | Vòng giám sát và “Nhận diện ngay” chạy song song làm trạng thái ô lệch với lần nhận diện | Thử trên giao diện | Khoá theo từng camera; đọc lại trạng thái ô mới nhất trong mỗi lần xử lý |
| 3 | Giao diện tràn ngang trên màn hình hẹp | Thử trên giao diện | Cho phép cột nội dung co lại |
| 4 | Cảnh báo lỗi camera không tự đóng nếu quản trị viên đã đặt lại trạng thái camera | Kiểm thử tự động | Mỗi lần xử lý thành công đều đóng cảnh báo lỗi còn mở của camera |
| 5 | Camera thứ hai trong cùng khu vực bị lỗi thì không có cảnh báo | Rà soát mã nguồn | Kiểm tra cảnh báo lỗi theo từng camera thay vì theo khu vực |
| 6 | Ảnh tải lên bị hỏng làm camera chuyển sang trạng thái lỗi | Rà soát mã nguồn | Tách lỗi dữ liệu vào (422, 413) khỏi lỗi camera; giới hạn 15 MB |
| 7 | Cảnh báo gần đầy bật, tắt liên tục quanh ngưỡng | Quan sát khi chạy | Độ trễ 5%: chỉ đóng khi giảm dưới ngưỡng − 5% |
| 8 | Ảnh kết quả tăng mãi (khoảng 260 KB mỗi lần) có thể làm đầy ổ đĩa | Quan sát khi chạy | Chỉ giữ 300 ảnh mới nhất mỗi camera |
| 9 | Lần nhận diện đầu tiên chậm khoảng 12 giây | Đo hiệu năng | Nạp và chạy thử mô hình khi khởi động máy chủ |
| 10 | Có thể dò mật khẩu không giới hạn | Rà soát bảo mật | Tạm khoá 5 phút sau 5 lần sai với mỗi tên đăng nhập |
| 11 | Tệp cấu hình bộ dữ liệu còn đường dẫn của máy cũ | Chạy đánh giá | Cập nhật đường dẫn |
| 12 | Giao diện phụ thuộc CDN: mất Internet thì vỡ giao diện | Rà soát đóng gói | Đóng gói Bootstrap, Bootstrap Icons, Chart.js vào web/vendor |
| 13 | Sau khi cập nhật, trình duyệt vẫn dùng giao diện cũ trong bộ nhớ đệm | Thử trên trình duyệt | Gửi tiêu đề Cache-Control: no-cache cho trang và tệp tĩnh |
| 14 | Biển số 51G29034 bị tách sai thành sê-ri “G2” và số “9034” | Kiểm thử tự động | Ưu tiên sê-ri ngắn khi tách; biển 2 dòng dùng độ dài dòng trên để tách sê-ri |
| 15 | Lúc ra, biển bị đọc lệch 1 ký tự nên xe vẫn bị tính là đang trong bãi | Rà soát mã nguồn | Lượt vào/ra lưu biển số chuẩn hoá của ô tô khớp được, không lưu chuỗi đọc được |
| 16 | Khi bảng sự kiện ô lên khoảng 300 nghìn dòng, Dashboard phải chờ 17–38 giây vì cơ sở dữ liệu sắp xếp toàn bộ sự kiện để lấy 8 dòng mới nhất | Quay video demo | Buộc thứ tự đọc bảng (STRAIGHT_JOIN) để đọc theo chỉ mục thời gian từ mới đến cũ và dừng khi đủ số dòng; Dashboard còn khoảng 20–140 ms |

## 4.9. Kết luận chương 4

Hệ thống vượt qua toàn bộ 45 ca kiểm thử tự động và các kiểm thử chức năng trên giao diện. Mô hình YOLOv8m sau huấn luyện đạt mAP@0.5 bằng 0,988; hệ thống xác định đúng 98,67% trạng thái vị trí đỗ (F1 = 0,986), ổn định trong cả ba điều kiện thời tiết, với sai số đếm xe khoảng 1%. So với mô hình gốc, việc huấn luyện lại trên dữ liệu bãi đỗ nâng F1 từ 0,048 lên 0,986. Trên một CPU phổ thông, mỗi lần nhận diện mất khoảng 1,3 giây, đáp ứng yêu cầu giám sát bãi đỗ. Chức năng nhận dạng biển số dùng hai mô hình YOLOv8n tự huấn luyện (mAP@0.5 0,989 và 0,982), đọc đúng cả biển 16/17 ảnh ô tô và 77/80 ảnh xe máy chưa dùng khi huấn luyện, khoảng 0,2 giây mỗi ảnh trên CPU; kết quả này mới trên ảnh của bộ dữ liệu công khai.
