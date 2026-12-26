# CHƯƠNG 3. XÂY DỰNG MÔ HÌNH NHẬN DIỆN VÀ CÀI ĐẶT HỆ THỐNG

## 3.1. Chuẩn bị dữ liệu

### 3.1.1. Thống kê bộ dữ liệu

Đồ án sử dụng bộ dữ liệu PUCPR+ với cách chia chính thức của tác giả: 100 ảnh huấn luyện và 25 ảnh kiểm tra, mọi ảnh có kích thước 1280 × 720. Ba điều kiện thời tiết được phân bố đều ở cả hai tập (Bảng 3.1).

Table: Bảng 3.1. Thống kê bộ dữ liệu PUCPR+ sử dụng trong đồ án {w=34,22,22,22}
| Chỉ tiêu | Tập huấn luyện | Tập kiểm tra | Tổng |
|---|---|---|---|
| Số ảnh | 100 | 25 | 125 |
| Nhiều mây / Mưa / Nắng | 34 / 33 / 33 | 8 / 9 / 8 | 42 / 42 / 41 |
| Số hộp ô tô | 12.941 | 3.920 | 16.861 |
| Số xe mỗi ảnh (nhỏ nhất – trung bình – lớn nhất) | 0 – 129,4 – 331 | 1 – 156,8 – 328 | — |
| Kích thước hộp trung vị (điểm ảnh) | 38 × 41 | 36 × 38 | — |

Hai đặc điểm của dữ liệu ảnh hưởng tới lựa chọn mô hình: (1) **mật độ xe rất cao**, một ảnh có tới hơn 300 xe đứng sát nhau; (2) **xe rất nhỏ**, trung vị chỉ khoảng 38 × 41 điểm ảnh, tức khoảng 0,17% diện tích ảnh. Mật độ xe thay đổi từ gần trống tới gần đầy, giúp mô hình học được cả hai trạng thái của bãi.

### 3.1.2. Chuyển đổi định dạng nhãn

Nhãn gốc của PUCPR+ lưu mỗi xe trên một dòng dạng `x_min y_min x_max y_max nhãn` theo toạ độ điểm ảnh. Ultralytics yêu cầu định dạng YOLO: mỗi dòng `lớp x_tâm y_tâm rộng cao`, các giá trị chuẩn hoá theo kích thước ảnh. Với ảnh rộng W, cao H:

$$ x_tâm = (x_min + x_max) ÷ 2W;   y_tâm = (y_min + y_max) ÷ 2H | (3.1)

$$ rộng = (x_max − x_min) ÷ W;   cao = (y_max − y_min) ÷ H | (3.2)

Script `prepare_pucpr_yolo.py` thực hiện chuyển đổi: đọc danh sách ảnh huấn luyện, kiểm tra từ thư mục `ImageSets` của bộ dữ liệu; cắt toạ độ vượt ra ngoài ảnh; bỏ các hộp suy biến (diện tích bằng 0); gán mọi xe vào lớp duy nhất `car` (lớp 0); sao chép ảnh và ghi nhãn vào cấu trúc thư mục `images/train`, `images/val`, `labels/train`, `labels/val` kèm tệp cấu hình `data.yaml`. Dữ liệu gốc được giữ nguyên.

## 3.2. Huấn luyện mô hình YOLOv8m

### 3.2.1. Quy trình huấn luyện

Quy trình xây dựng mô hình gồm các bước trong Hình 3.1: chuẩn bị dữ liệu, khởi tạo YOLOv8m từ trọng số đã huấn luyện trên COCO, huấn luyện tiếp trên PUCPR+, đánh giá trên tập kiểm tra rồi tích hợp trọng số tốt nhất vào hệ thống.

![Hình 3.1. Quy trình xây dựng mô hình nhận diện ô tô](../hinh/quy_trinh_huan_luyen.png)

### 3.2.2. Cấu hình huấn luyện

Mô hình được huấn luyện bằng thư viện Ultralytics với các tham số trong Bảng 3.2. Kích thước ảnh đầu vào 640 là mặc định của YOLOv8 và cũng là kích thước dùng khi suy luận trong hệ thống. Số epoch 50 đủ để mô hình hội tụ với 100 ảnh huấn luyện (xem mục 3.2.3).

Table: Bảng 3.2. Tham số huấn luyện YOLOv8m {w=32,22,46}
| Tham số | Giá trị | Ý nghĩa |
|---|---|---|
| model | yolov8m.pt | Khởi tạo từ trọng số COCO (học chuyển giao) |
| epochs | 50 | Số lượt duyệt toàn bộ tập huấn luyện |
| imgsz | 640 | Ảnh được co về cạnh dài 640 điểm ảnh |
| batch | 4 | Số ảnh mỗi lần cập nhật trọng số |
| optimizer | auto → AdamW | Với số bước huấn luyện nhỏ (1.250 bước), Ultralytics tự chọn AdamW, tốc độ học 0,002 |
| lrf | 0,01 | Tốc độ học giảm tuyến tính về 1% giá trị ban đầu ở epoch cuối |
| warmup_epochs | 3 | Tăng dần tốc độ học trong 3 epoch đầu |
| box / cls / dfl | 7,5 / 0,5 / 1,5 | Trọng số các thành phần hàm mất mát |
| amp | true | Huấn luyện với độ chính xác hỗn hợp |
| mosaic / close_mosaic | 1,0 / 10 | Ghép 4 ảnh; tắt ở 10 epoch cuối |
| fliplr | 0,5 | Lật ngang ngẫu nhiên |
| hsv_h / hsv_s / hsv_v | 0,015 / 0,7 / 0,4 | Thay đổi sắc độ, độ bão hoà, độ sáng |
| translate / scale | 0,1 / 0,5 | Dịch chuyển, phóng to thu nhỏ ngẫu nhiên |

**Tăng cường dữ liệu** đặc biệt quan trọng khi chỉ có 100 ảnh huấn luyện. Kỹ thuật mosaic ghép bốn ảnh thành một (Hình 3.2), tạo ra những bố cục bãi xe mới ở mỗi epoch; thay đổi độ sáng và màu giúp mô hình chịu được khác biệt giữa trời nắng, mây và mưa. Mosaic được tắt ở 10 epoch cuối để mô hình làm quen lại với ảnh nguyên vẹn như khi sử dụng thực tế.

![Hình 3.2. Một lô ảnh huấn luyện sau tăng cường dữ liệu (mosaic, đổi màu, co giãn)](../../runs/detect/pucpr_yolov8m/train_batch0.jpg){w=11}

### 3.2.3. Kết quả huấn luyện

Tổng thời gian huấn luyện 50 epoch là khoảng 1,9 giờ. Hình 3.3 cho thấy: trong vài epoch đầu, tốc độ học tăng dần (giai đoạn khởi động) nên mất mát trên tập kiểm tra dao động và mAP giảm tạm thời ở epoch 4; sau đó hàm mất mát định vị hộp (box loss) trên cả tập huấn luyện và tập kiểm tra giảm đều, mất mát trên tập kiểm tra không tăng trở lại nên không có dấu hiệu quá khớp. Nhờ học chuyển giao, mAP@0.5 vượt 0,97 từ epoch 12 và ổn định quanh 0,99 từ epoch 20; mAP@0.5:0.95 tăng chậm hơn, đạt cao nhất 0,643 ở epoch 45, sau khi tắt mosaic ở epoch 41.

![Hình 3.3. Diễn biến hàm mất mát và độ chính xác trong quá trình huấn luyện](../hinh/bieu_do_huan_luyen.png)

Kết quả ở epoch cuối: Precision 0,977, Recall 0,966, mAP@0.5 0,992, mAP@0.5:0.95 0,639. Trọng số tốt nhất (`best.pt`, khoảng 52 MB) được Ultralytics chọn theo chỉ số tổng hợp trên tập kiểm tra và được dùng trong hệ thống. Đánh giá chi tiết được trình bày ở Chương 4.

## 3.3. Sinh vị trí đỗ cho camera

Để xác định trạng thái ô, hệ thống cần biết vùng của từng vị trí đỗ trên ảnh camera. Với camera mới, quản trị viên khai báo vùng ô ở trang Vị trí đỗ. Với camera PUCPR+ có 315 vị trí, vẽ tay mất nhiều công sức, nên đồ án xây dựng công cụ `tools/generate_slots_pucpr.py` **tự sinh vị trí đỗ từ dữ liệu lịch sử**: vì camera cố định, các xe đỗ ở cùng một ô sẽ có hộp bao gần như trùng nhau qua các ảnh. Thuật toán gồm bốn bước:

1. **Gom cụm:** duyệt mọi hộp xe trong 100 ảnh huấn luyện; hộp được đưa vào cụm có tâm (hộp trung bình) trùng với nó nhiều nhất nếu IoU ≥ 0,5, ngược lại tạo cụm mới.
2. **Lọc cụm:** chỉ giữ cụm xuất hiện trong ít nhất 8% số ảnh (8 ảnh), loại bỏ xe đang di chuyển hoặc đỗ tạm. Hai cụm chồng nhau (IoU ≥ 0,3) chỉ giữ một.
3. **Gom hàng:** do phối cảnh camera, các hàng ô bị nghiêng nên không thể cắt theo toạ độ y. Mỗi ô được nối với ô láng giềng gần nhất bên phải (khoảng cách và độ lệch dọc nhỏ); mỗi thành phần liên thông là một hàng. Nhóm dưới 4 ô được gộp vào hàng gần nhất.
4. **Đặt mã:** các hàng được sắp từ trên xuống và đặt tên A, B, C, ...; trong mỗi hàng, ô được đánh số từ trái sang phải (A01, A02, ...). Toạ độ được chuẩn hoá về 0..1 và ghi ra `data/slots_pucpr.json`.

Kết quả thu được **315 vị trí đỗ trong 12 hàng** từ A đến L (Bảng 3.3). Chỉ dữ liệu huấn luyện được dùng, tập kiểm tra được giữ riêng để đánh giá khách quan độ chính xác xác định trạng thái ô ở Chương 4. Khi khởi tạo CSDL, 315 vị trí này được nạp vào khu vực mô phỏng “Khu A – Bãi mô phỏng PUCPR+” gắn với camera CAM-A1.

Table: Bảng 3.3. Số vị trí đỗ của từng hàng sinh từ dữ liệu huấn luyện {w=16,7,7,7,7,7,7,7,7,7,7,7,7}
| Hàng | A | B | C | D | E | F | G | H | I | J | K | L |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Số ô | 24 | 39 | 34 | 34 | 31 | 33 | 30 | 29 | 28 | 13 | 4 | 16 |

![Hình 3.4. Ảnh kết quả nhận diện: khung đỏ là ô có xe, khung xanh là ô trống, hộp vàng là ô tô phát hiện được](../hinh/ket_qua_nhan_dien.jpg)

## 3.4. Cài đặt máy chủ ứng dụng

### 3.4.1. Cấu trúc mã nguồn

Mã nguồn được tổ chức theo các tầng đã thiết kế ở mục 2.3 (Bảng 3.4).

Table: Bảng 3.4. Các mô-đun chính của hệ thống {w=30,70}
| Tệp / thư mục | Nội dung |
|---|---|
| app/config.py | Đọc cấu hình từ biến môi trường, có giá trị mặc định |
| app/database.py, app/models.py | Kết nối CSDL; 12 lớp ORM tương ứng 12 bảng |
| app/auth.py | Băm mật khẩu PBKDF2, tạo và kiểm tra cookie phiên có chữ ký |
| app/detector.py | Nạp mô hình YOLOv8m, suy luận, vẽ kết quả lên ảnh |
| app/occupancy.py | Thuật toán xác định trạng thái vị trí đỗ (độc lập CSDL) |
| app/services.py | Nghiệp vụ: lấy khung hình, xử lý một lần nhận diện, sự kiện, cảnh báo, dọn ảnh |
| app/plate_reader.py, app/plate_text.py | Nạp hai mô hình YOLOv8n, đọc biển số; ghép ký tự thành biển số (độc lập CSDL) |
| app/gate.py | Xử lý ảnh cổng, đối chiếu ô tô, ghi lượt vào/ra, gọi gợi ý chỗ (xe vào) hoặc lập phiếu thu (xe ra), tổng hợp số liệu cổng |
| app/fees.py | Bảng giá mặc định, tính phí theo công thức (2.2), lập phiếu thu khi xe ra, phí tạm tính, thống kê doanh thu |
| app/guide.py | Đọc sơ đồ đường đi, thuật toán Dijkstra, chọn và giữ ô trống gần nhất, chỉ đường bằng lời, số liệu bảng chỉ dẫn |
| app/main.py | Ứng dụng FastAPI: middleware xác thực, các API, vòng giám sát định kỳ |
| app/seed.py | Tạo CSDL, tài khoản quản trị, khu vực, camera, 315 vị trí đỗ, 10 ô tô mẫu cho camera cổng và bảng giá mặc định |
| data/duong_di_pucpr.json | Sơ đồ đường đi trong bãi thử nghiệm: 12 nút, 11 cạnh, gắn 12 hàng ô với 5 làn |
| web/ | Giao diện: app.html, login.html, assets/app.js, assets/app.css, vendor/ |
| tools/ | Sinh vị trí đỗ, huấn luyện và đánh giá mô hình, đo hiệu năng, vẽ sơ đồ, dựng báo cáo |
| tests/ | 45 ca kiểm thử tự động (pytest) |

### 3.4.2. Mô-đun nhận diện

Mô-đun `detector.py` nạp YOLOv8m **một lần** khi máy chủ khởi động và dùng chung cho mọi camera. Ngay sau khi nạp, mô hình được chạy thử trên một ảnh trống để khởi tạo bộ nhớ, nhờ đó lần nhận diện đầu tiên không bị chậm. Do mô hình dùng chung giữa các luồng, lời gọi suy luận được bảo vệ bằng khoá. Hàm `detect_cars()` nhận ảnh, gọi mô hình với ngưỡng tin cậy 0,35 và kích thước ảnh 640, trả về danh sách hộp xe kèm độ tin cậy và thời gian suy luận. Hàm `draw_result()` dùng OpenCV vẽ đa giác các ô (đỏ: có xe, xanh: trống) kèm mã ô và hộp các xe lên ảnh.

Nguồn khung hình của camera được trừu tượng hoá trong hàm `next_frame()` theo loại nguồn:

- **image:** một tệp ảnh hoặc một thư mục ảnh, phát lần lượt và lặp vòng; dùng làm camera mô phỏng với ảnh PUCPR+.
- **video:** tệp video, mỗi lần đọc nhảy khoảng 5 giây để mô phỏng thời gian thực.
- **rtsp:** luồng camera IP, ví dụ `rtsp://user:pass@ip:554/stream`.
- **webcam:** camera gắn trực tiếp vào máy theo số hiệu.

Ba loại sau được đọc qua OpenCV `VideoCapture`. Nhờ vậy, khi triển khai với camera thật chỉ cần sửa loại nguồn và địa chỉ của camera trên giao diện.

### 3.4.3. Cài đặt thuật toán xác định trạng thái ô

Thuật toán ở mục 2.4.2 được cài đặt trong hàm `compute_slot_status()` của `occupancy.py`. Hàm nhận danh sách ô (mã và đa giác chuẩn hoá), danh sách xe (hộp và độ tin cậy) và kích thước ảnh, trả về trạng thái từng ô kèm xe được gán:

```
for car_index, (box, conf) in enumerate(cars):
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    best_slot, best_score = None, 0.0
    for slot_index, rect in enumerate(rects):
        score = overlap_ratio(rect, box)          # giao / diện tích ô
        if point_in_polygon(cx, cy, pixel_polys[slot_index]):
            score += 1.0                          # ưu tiên ô chứa tâm xe
        if score > best_score:
            best_slot, best_score = slot_index, score
    if best_slot is not None and best_score >= threshold:
        previous = assigned.get(best_slot)
        if previous is None or conf > previous[1]:
            assigned[best_slot] = (car_index, conf)
```

Hàm không phụ thuộc CSDL hay mô hình, nên được kiểm thử độc lập (8 ca kiểm thử) và được dùng lại nguyên vẹn trong công cụ đánh giá độ chính xác ở Chương 4. Với 315 ô và khoảng 300 xe, thuật toán thực hiện chưa tới 100 nghìn phép so sánh, mất vài mili giây, không đáng kể so với thời gian suy luận.

### 3.4.4. Xử lý một lần nhận diện

Hàm `process_frame()` trong `services.py` hiện thực biểu đồ tuần tự ở Hình 2.4. Trong một giao dịch CSDL, hàm thực hiện:

1. Đọc ảnh, gọi `detect_cars()`, rồi gọi `compute_slot_status()` với danh sách ô đang hoạt động của camera.
2. Vẽ, lưu ảnh kết quả vào `media/` và ghi bản ghi `detection_runs` (số xe, số ô có xe, trống, thời gian suy luận, danh sách hộp).
3. So trạng thái mới với trạng thái hiện tại của từng ô. Nếu khác và đã lặp lại đủ số khung hình xác nhận, cập nhật ô và ghi một sự kiện vào `slot_events`.
4. Cập nhật trạng thái camera (hoạt động, thời điểm khung hình gần nhất), đóng cảnh báo lỗi camera nếu có.
5. Tính tỷ lệ lấp đầy của khu vực và gọi `update_alerts()` để mở hoặc đóng cảnh báo theo biểu đồ trạng thái ở Hình 2.7.
6. Xoá các ảnh kết quả cũ, chỉ giữ 300 ảnh mới nhất mỗi camera để không làm đầy ổ đĩa.

Nếu không đọc được khung hình, hàm `mark_camera_error()` đặt camera sang trạng thái lỗi và mở cảnh báo lỗi camera. Ảnh do người dùng tải lên bị hỏng chỉ trả lỗi 422 cho người dùng, không làm camera chuyển sang lỗi. Mỗi camera có một khoá riêng để vòng giám sát và yêu cầu “Nhận diện ngay” không xử lý cùng một camera đồng thời.

**Vòng giám sát định kỳ** là một tác vụ bất đồng bộ khởi động cùng máy chủ. Sau mỗi chu kỳ `TLU_AUTO_DETECT_SECONDS` giây, tác vụ chạy hàm xử lý tất cả camera đang hoạt động trong một luồng riêng (`asyncio.to_thread`), để việc suy luận tốn thời gian không chặn các yêu cầu API khác. Lỗi của một camera chỉ được ghi nhận cho camera đó, các camera khác vẫn được xử lý.

### 3.4.5. Cài đặt API và bảo mật

Các API danh mục (khu vực, camera, vị trí đỗ, ô tô) có cùng năm thao tác: danh sách, xem, thêm, sửa, xoá. Hàm `register_crud()` sinh cả năm API cho một bảng từ lớp ORM và lớp kiểm tra dữ liệu Pydantic tương ứng, giúp tránh lặp mã. Lỗi vi phạm ràng buộc CSDL (trùng mã, tham chiếu không tồn tại) được chuyển thành mã 409 kèm thông báo. Pydantic kiểm tra dữ liệu vào: ngưỡng cảnh báo trong khoảng 1–100, đa giác ít nhất 3 điểm với toạ độ trong 0..1, tên đăng nhập không dấu, mật khẩu tối thiểu 8 ký tự.

Middleware `auth_guard` chạy trước mọi yêu cầu: đọc và kiểm tra cookie phiên; nếu chưa đăng nhập thì chuyển trang về `/login` (với trang web) hoặc trả 401 (với API và ảnh); với các phương thức thêm, sửa, xoá và API tài khoản thì yêu cầu vai trò quản trị viên, ngược lại trả 403. Middleware cũng gắn tiêu đề `Cache-Control: no-cache` cho trang và tệp tĩnh để trình duyệt luôn dùng giao diện mới nhất sau khi cập nhật.

Khi khởi tạo lần đầu, `seed.py` tạo tài khoản quản trị với mật khẩu ngẫu nhiên (hoặc lấy từ biến môi trường `TLU_ADMIN_PASSWORD`) và ghi vào tệp `data/admin_password.txt` trên máy chủ. Khoá ký phiên được sinh ngẫu nhiên và lưu ở `data/secret_key.txt`. Cả hai tệp không được đưa vào mã nguồn chia sẻ.

### 3.4.6. Cấu hình hệ thống

Mọi tham số vận hành được đọc từ biến môi trường, có giá trị mặc định phù hợp máy phát triển (Bảng 3.5). Nhờ vậy có thể thay CSDL, mô hình, ngưỡng nhận diện mà không sửa mã nguồn.

Table: Bảng 3.5. Các biến cấu hình chính {w=42,16,42}
| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| TLU_DATABASE_URL | MySQL cục bộ | Chuỗi kết nối CSDL |
| TLU_MODEL_PATH | best.pt đã huấn luyện | Tệp trọng số mô hình (.pt hoặc .onnx) |
| TLU_DETECT_CONF | 0,35 | Ngưỡng tin cậy khi phát hiện xe |
| TLU_DETECT_IMGSZ | 640 | Kích thước ảnh khi suy luận |
| TLU_SLOT_OVERLAP | 0,30 | Ngưỡng điểm chồng lấn để gán xe vào ô |
| TLU_SLOT_CONFIRM_FRAMES | 1 | Số khung hình xác nhận trước khi đổi trạng thái ô |
| TLU_ALERT_HYSTERESIS | 5 | Độ trễ đóng cảnh báo gần đầy (%) |
| TLU_AUTO_DETECT_SECONDS | 0 (tắt) | Chu kỳ vòng giám sát (giây) |
| TLU_MEDIA_KEEP | 300 | Số ảnh kết quả giữ lại mỗi camera |
| TLU_MAX_UPLOAD_MB | 15 | Dung lượng ảnh tải lên tối đa (MB) |
| TLU_PLATE_MODEL, TLU_CHAR_MODEL | best.pt đã huấn luyện | Trọng số mô hình tìm biển số, đọc ký tự |
| TLU_PLATE_CONF, TLU_CHAR_CONF | 0,40; 0,35 | Ngưỡng tin cậy tìm biển số, ký tự |
| TLU_GATE_DEMO_DIR | data/demo_cong | Thư mục ảnh camera cổng mô phỏng |
| TLU_GUIDE_GRAPH | data/duong_di_pucpr.json | Tệp sơ đồ đường đi trong bãi |
| TLU_GUIDE_AREA | PUCPR | Mã khu vực mà cổng dẫn vào |
| TLU_GUIDE_HOLD_MINUTES | 10 | Thời gian giữ ô đã gợi ý cho một xe (phút) |

## 3.5. Cài đặt giao diện

Giao diện là một ứng dụng một trang viết bằng HTML, CSS và JavaScript thuần, sử dụng Bootstrap 5 cho bố cục và Chart.js cho biểu đồ. Mỗi mục trên thanh điều hướng là một “trang” được vẽ lại bằng JavaScript từ dữ liệu API, không tải lại toàn bộ trình duyệt. Các con số được định dạng theo kiểu Việt Nam (dấu phẩy thập phân, dấu chấm phân cách hàng nghìn). Phần dưới trình bày các màn hình chính.

**Màn hình đăng nhập** (Hình 3.5) là màn hình duy nhất truy cập được khi chưa đăng nhập.

![Hình 3.5. Màn hình đăng nhập](../hinh/giao_dien/dang_nhap.png){w=14}

**Màn hình Tổng quan (Dashboard)** (Hình 3.6) là màn hình làm việc chính. Hàng trên cùng hiển thị tổng số vị trí, số ô có xe, số ô trống, tỷ lệ lấp đầy kèm thanh tiến độ đổi màu khi vượt ngưỡng. Bên trái là ảnh kết quả nhận diện mới nhất của camera kèm số xe, thời gian suy luận và thời điểm cập nhật; nút “Nhận diện ngay” yêu cầu nhận diện tức thì. Bên phải là biểu đồ tròn tình trạng sử dụng, biểu đồ đường diễn biến tỷ lệ lấp đầy, các cảnh báo đang mở và sự kiện mới nhất. Phía dưới là sơ đồ 315 ô theo 12 hàng (Hình 3.7), di chuột vào một ô để xem mã ô và thời điểm đổi trạng thái. Trang tự làm mới mỗi 5 giây.

![Hình 3.6. Màn hình Tổng quan (Dashboard)](../hinh/giao_dien/dashboard.png)

![Hình 3.7. Sơ đồ trạng thái các vị trí đỗ trên Dashboard](../hinh/giao_dien/dashboard_so_do_o.png)

**Màn hình Lịch sử** có hai thẻ: sự kiện vị trí đỗ (Hình 3.8), lọc được theo mã ô và loại sự kiện; và các lần nhận diện, bấm vào một lần để xem ảnh kết quả (Hình 3.9).

![Hình 3.8. Màn hình Lịch sử – sự kiện vị trí đỗ](../hinh/giao_dien/lich_su_su_kien.png)

![Hình 3.9. Xem ảnh kết quả của một lần nhận diện](../hinh/giao_dien/xem_anh_ket_qua.png)

**Màn hình Thống kê** (Hình 3.10) hiển thị tỷ lệ lấp đầy trung bình theo giờ trong 24 giờ, 7 ngày hoặc 30 ngày, giờ cao điểm và giờ vắng nhất; biểu đồ số xe qua các lần nhận diện; và bảng kết quả đánh giá độ chính xác của hệ thống nhận diện. **Màn hình Cảnh báo** (Hình 3.11) liệt kê các cảnh báo gần đầy, đầy, lỗi camera cùng thời điểm mở và tự đóng.

![Hình 3.10. Màn hình Thống kê](../hinh/giao_dien/thong_ke.png){w=13}

![Hình 3.11. Màn hình Cảnh báo](../hinh/giao_dien/canh_bao.png)

**Các màn hình quản lý** (khu vực, vị trí đỗ, camera, ô tô, tài khoản) có cùng bố cục: bảng danh sách có ô tìm kiếm, nút Thêm, và nút Sửa, Xoá trên từng dòng. Thêm và sửa dùng hộp thoại; xoá luôn hỏi xác nhận (Hình 3.12 – 3.15).

![Hình 3.12. Màn hình Quản lý vị trí đỗ](../hinh/giao_dien/quan_ly_vi_tri.png)

![Hình 3.13. Hộp thoại sửa vị trí đỗ](../hinh/giao_dien/form_sua_vi_tri.png)

![Hình 3.14. Màn hình Quản lý camera](../hinh/giao_dien/quan_ly_camera.png)

![Hình 3.15. Hộp thoại thêm thông tin ô tô](../hinh/giao_dien/form_them_o_to.png)

Giao diện có bố cục đáp ứng: trên điện thoại, thanh điều hướng thu vào nút menu, các thẻ chỉ số và biểu đồ xếp thành một cột (Hình 3.16).

![Hình 3.16. Giao diện trên điện thoại: Dashboard (trái) và menu điều hướng (phải)](../hinh/giao_dien/dien_thoai.png){w=10}

## 3.6. Cài đặt chức năng nhận dạng biển số tại cổng vào/ra

Mục này trình bày phần cài đặt chức năng nhận dạng biển số đã thiết kế ở mục 2.4.5: chuẩn bị dữ liệu, huấn luyện hai mô hình YOLOv8n, cài đặt mô-đun đọc biển số, xử lý lượt xe qua cổng và giao diện.

### 3.6.1. Dữ liệu biển số

Đồ án sử dụng hai bộ dữ liệu biển số xe Việt Nam công khai, đã gán nhãn theo định dạng YOLO [24]. Bộ LP_detection gồm ảnh xe (ô tô, xe máy) với nhãn hộp bao vùng biển số, một lớp. Bộ OCR gồm ảnh biển số đã cắt với nhãn hộp bao từng ký tự, 30 lớp: 10 chữ số và 20 chữ cái dùng trên biển số Việt Nam (A, B, C, D, E, F, G, H, K, L, M, N, P, S, T, U, V, X, Y, Z). Trước khi huấn luyện, thứ tự lớp của bộ OCR được kiểm tra lại bằng cách vẽ nhãn lên ảnh.

Vì huấn luyện trên CPU, đồ án dùng một phần tập huấn luyện, chọn cố định theo hạt giống ngẫu nhiên trong script `tools/train_plates.py` (Bảng 3.6). Với LP_detection, giữ toàn bộ ảnh ô tô biển dài gốc và ảnh biển quân đội, ngoại giao; lấy 900 trong 3.101 ảnh ô tô biển dài được sinh thêm, và 400 ảnh xe máy để mô hình vẫn gặp biển số hai dòng. Với OCR, bỏ 643 ảnh biển số nước ngoài (nhóm `iwt`), giữ toàn bộ biển số Việt Nam. Trong lúc huấn luyện, mô hình tìm biển số được kiểm định trên 400 ảnh chọn ngẫu nhiên từ tập kiểm định để rút ngắn thời gian; đánh giá cuối cùng ở Chương 4 dùng toàn bộ 1.652 ảnh.

Table: Bảng 3.6. Dữ liệu biển số sử dụng trong đồ án {w=40,32,28}
| Nhóm ảnh | Tập huấn luyện (dùng / có) | Tập kiểm định |
|---|---|---|
| LP_detection: ô tô biển dài (gốc và sinh thêm) | 1.707 / 3.908 ảnh | 997 ảnh |
| LP_detection: biển quân đội, ngoại giao (kèm biến thể) | 511 / 511 ảnh | 109 ảnh |
| LP_detection: xe máy (biển hai dòng) | 400 / 2.188 ảnh | 546 ảnh |
| LP_detection: cộng | 2.618 / 6.607 ảnh, 2.795 biển số | 1.652 ảnh, 1.667 biển số |
| OCR: biển số Việt Nam | 2.542 ảnh, 21.265 ký tự | 648 ảnh, 5.435 ký tự |

### 3.6.2. Huấn luyện hai mô hình YOLOv8n

Cả hai mô hình được khởi tạo từ trọng số YOLOv8n huấn luyện trên COCO và huấn luyện bằng Ultralytics trên CPU với các tham số trong Bảng 3.7. Đồ án chọn YOLOv8n thay vì YOLOv8m vì biển số và ký tự là đối tượng lớn, rõ nét so với ô tô nhỏ trong ảnh bãi đỗ, trong khi mỗi lượt xe qua cổng cần hai lần suy luận. Kích thước ảnh đầu vào nhỏ (320 và 256) phù hợp kích thước đối tượng và rút ngắn thời gian huấn luyện. Ảnh ký tự không được lật ngang vì lật làm thay đổi hình dạng chữ và số. Ultralytics tự chọn bộ tối ưu AdamW vì số bước huấn luyện nhỏ.

Table: Bảng 3.7. Tham số huấn luyện hai mô hình biển số {w=28,36,36}
| Tham số | Mô hình tìm biển số | Mô hình đọc ký tự |
|---|---|---|
| model | yolov8n.pt (COCO) | yolov8n.pt (COCO) |
| Số lớp | 1 | 30 |
| imgsz | 320 | 256 |
| epochs / patience | 15 / 5 | 20 / 5 |
| batch | 16 | 16 |
| optimizer | auto → AdamW, tốc độ học 0,002 | auto → AdamW, tốc độ học 0,000294 |
| fliplr | 0,5 | 0 (không lật) |
| Tăng cường khác | Mặc định Ultralytics (mosaic, đổi màu, co giãn, dịch chuyển) | Như mô hình tìm biển số |
| Thời gian huấn luyện | khoảng 2,1 giờ | khoảng 1,8 giờ |

### 3.6.3. Kết quả huấn luyện

Hình 3.17 cho thấy cả hai mô hình hội tụ nhanh nhờ học chuyển giao. Mô hình tìm biển số đạt mAP@0.5 bằng 0,97 ngay sau epoch đầu; chỉ số giảm tạm thời ở epoch 3, trong giai đoạn khởi động tốc độ học, rồi ổn định trên 0,98 từ epoch 4; các epoch sau chủ yếu cải thiện độ khớp của hộp bao (mAP@0.5:0.95 tăng từ 0,62 lên 0,695). Mô hình đọc ký tự có 30 lớp nên khởi đầu thấp hơn (mAP@0.5 bằng 0,45 sau epoch đầu), vượt 0,93 từ epoch 3 và ổn định quanh 0,98 từ epoch 11. Kết quả ở epoch cuối trên tập kiểm định dùng khi huấn luyện được tóm tắt trong Bảng 3.8; trọng số tốt nhất (`best.pt`, khoảng 6 MB mỗi mô hình) được dùng trong hệ thống.

![Hình 3.17. Diễn biến mAP khi huấn luyện hai mô hình biển số](../hinh/bieu_do_huan_luyen_bien_so.png)

Table: Bảng 3.8. Kết quả huấn luyện hai mô hình biển số (epoch cuối) {w=28,18,18,18,18}
| Mô hình | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|---|
| Tìm biển số (15 epoch) | 0,988 | 0,987 | 0,990 | 0,695 |
| Đọc ký tự (20 epoch) | 0,973 | 0,966 | 0,982 | 0,749 |

### 3.6.4. Cài đặt mô-đun đọc biển số và xử lý lượt qua cổng

Chức năng được cài đặt trong ba mô-đun, tách khỏi luồng nhận diện ô tô:

- `app/plate_reader.py` nạp hai mô hình một lần, ở lần gọi đầu tiên, nên không làm chậm việc khởi động máy chủ. Hàm `read_plates` tìm tối đa ba biển số trên ảnh (ngưỡng tin cậy 0,4), nới vùng cắt mỗi biển thêm 6% chiều rộng và 12% chiều cao để không mất nét chữ sát viền, chạy mô hình ký tự trên vùng cắt (ngưỡng 0,35) rồi ghép chuỗi. Hàm `best` chọn biển dùng để ghi lượt: ưu tiên chuỗi đúng định dạng, sau đó độ tin cậy cao nhất.
- `app/plate_text.py` cài đặt thuật toán ghép ký tự đã trình bày ở mục 2.4.5: bỏ khung trùng (IoU ≥ 0,6), tách dòng khi khoảng cách dọc vượt nửa chiều cao ký tự, đọc từ trái sang phải, sửa nhầm lẫn theo vị trí và kiểm tra định dạng. Chuỗi được hiển thị theo mẫu quen thuộc, ví dụ `30A-123.45`. Mô-đun này không phụ thuộc mô hình nên được kiểm thử độc lập bằng dữ liệu giả lập.
- `app/gate.py` xử lý một lượt xe: đọc biển số, đối chiếu bảng `vehicles` (khớp đúng, hoặc khoảng cách Levenshtein bằng 1 với duy nhất một xe), xác định trạng thái “đã đăng ký”, “xe lạ” hoặc “không đọc được”, lưu ảnh kết quả có vẽ khung biển số và ghi một dòng `gate_events`. Với lượt khớp gần đúng, khoá ghép lượt (`plate_key`) lấy theo biển số đã đăng ký, để lượt vào và lượt ra của cùng một xe luôn ghép đúng với nhau. Xe đang trong bãi là các biển số có lượt gần nhất là “vào”. Sau khi ghi lượt, `gate.py` gọi mô-đun điều hướng (lượt vào) hoặc mô-đun thu phí (lượt ra), trong cùng một giao dịch CSDL (mục 3.7, 3.8).

Ba API phục vụ chức năng: `POST /api/gate/recognize` nhận ảnh tải lên (hoặc lấy ảnh kế tiếp của camera cổng mô phỏng trong `data/demo_cong`) cùng chiều vào/ra; `GET /api/gate/events` trả danh sách lượt, lọc theo trạng thái, chiều và biển số; `GET /api/gate/summary` trả số lượt trong ngày, số xe lạ và danh sách xe đang trong bãi cho Dashboard. Cả nhân viên và quản trị viên đều dùng được các API này. Nếu chưa có trọng số mô hình biển số, API trả mã 503 kèm hướng dẫn huấn luyện, phần còn lại của hệ thống vẫn hoạt động bình thường.

### 3.6.5. Giao diện Cổng vào/ra

**Màn hình Cổng vào/ra** (Hình 3.18) cho phép chọn chiều xe (vào hoặc ra), tải ảnh từ máy hoặc dùng ảnh camera cổng mô phỏng. Kết quả hiển thị ảnh có khung biển số, chuỗi biển số đọc được, độ tin cậy, thời gian xử lý và thông tin chủ xe nếu là xe đã đăng ký. Với xe vào, kết quả còn có ô được gợi ý, các bước chỉ đường và đường đi vẽ trên ảnh bãi (mục 3.8); với xe ra là phiếu thu phí (mục 3.7). Bên dưới là danh sách xe đang trong bãi và các lượt gần nhất. Khi gặp xe lạ, trang hiện cảnh báo nổi bật (Hình 3.19); cảnh báo này cũng xuất hiện trên Dashboard trong 15 phút.

![Hình 3.18. Màn hình Cổng vào/ra: xe đã đăng ký vào bãi, kèm ô gợi ý và đường đi](../hinh/giao_dien/cong_vao_ra.png)

![Hình 3.19. Cảnh báo xe lạ tại cổng](../hinh/giao_dien/cong_xe_la.png)

Dashboard có thêm thẻ tóm tắt cổng: số lượt vào, ra, số xe lạ trong ngày, số xe đang trong bãi và số tiền đã thu (Hình 3.20). Màn hình Lịch sử có thêm thẻ “Lượt vào/ra” để tra cứu theo biển số, trạng thái và chiều (Hình 3.21).

![Hình 3.20. Thẻ tóm tắt cổng vào/ra trên Dashboard](../hinh/giao_dien/dashboard_cong.png)

![Hình 3.21. Lịch sử lượt xe qua cổng](../hinh/giao_dien/lich_su_cong.png)

## 3.7. Cài đặt chức năng thu phí

### 3.7.1. Mô-đun tính phí

Chức năng được cài đặt trong mô-đun `app/fees.py`, gồm các phần:

- Bảng giá mặc định của năm đối tượng (mục 2.4.6). Hàm `ensure_rates` tạo các dòng còn thiếu trong bảng `fee_rates` khi khởi tạo dữ liệu hoặc lần đầu cần tính phí, nên CSDL đã có từ trước không phải nhập bảng giá thủ công.
- Hàm `compute_fee(rate, minutes)` cài đặt công thức (2.2). Mọi số tiền là số nguyên (đồng), giờ vượt và số ngày được làm tròn lên bằng phép chia nguyên, nên không có sai số làm tròn của số thực.
- Hàm `create_for_exit` được `gate.py` gọi ngay sau khi ghi một lượt ra đọc được biển số, trong cùng giao dịch CSDL với lượt ra: xác định đối tượng theo chủ ô tô khớp được (không khớp là xe lạ), tìm lượt gần nhất trước đó của cùng khoá biển số; nếu lượt đó là “vào” thì lấy làm giờ vào và tính số phút đã gửi. Phiếu thu được tạo với trạng thái “chờ thu”, hoặc “miễn phí” kèm ghi chú khi số tiền bằng 0. Nhờ dùng khoá biển số chuẩn hoá của ô tô khớp được (mục 3.6.4), lượt ra đọc lệch một ký tự vẫn ghép đúng với lượt vào.
- Hàm `quote` tính phí tạm tính cho xe đang trong bãi; hàm `summary` tổng hợp số tiền đã thu và số phiếu chờ thu trong ngày, số lượt miễn phí, doanh thu từng ngày theo thời điểm thu và danh sách xe đang trong bãi kèm phí tạm tính.

Năm API phục vụ chức năng (Bảng 2.27): xem danh sách phiếu thu có lọc; xác nhận đã thu một phiếu, dành cho cả nhân viên và quản trị viên, từ chối với lỗi 409 nếu phiếu đã thu hoặc miễn phí; xem số liệu tổng hợp; xem và sửa bảng giá. Chỉ quản trị viên được sửa bảng giá; các giá trị phải là số nguyên không âm (sai trả lỗi 422). Phiếu đã lập giữ nguyên số tiền khi bảng giá thay đổi.

### 3.7.2. Giao diện thu phí

Khi chọn chiều “Xe ra” trên màn hình Cổng vào/ra, kết quả nhận dạng có thêm phần thu phí (Hình 3.22): đối tượng, giờ vào, thời gian gửi, số tiền cần thu và nút “Đã thu”. Nhân viên thu tiền rồi bấm nút, phiếu chuyển sang trạng thái đã thu.

![Hình 3.22. Kết quả xe ra tại cổng kèm phiếu thu phí](../hinh/giao_dien/cong_xe_ra.png)

**Màn hình Thu phí** (Hình 3.23) có bốn thẻ số liệu: số tiền đã thu hôm nay, số tiền và số phiếu chờ thu, số lượt miễn phí, số xe đang trong bãi kèm tổng phí tạm tính. Bảng phiếu thu lọc được theo biển số và trạng thái; phiếu chờ thu được tô vàng và có nút “Đã thu”, phiếu đã thu ghi tên người thu và giờ thu. Bên phải là biểu đồ doanh thu 7 ngày và bảng giá theo đối tượng; quản trị viên bấm biểu tượng bút chì để sửa giá trong hộp thoại. Phía dưới là danh sách xe đang trong bãi với phí tạm tính nếu ra ngay lúc đó. Trang tự làm mới mỗi 10 giây. Trên Dashboard, thẻ tóm tắt cổng có thêm số tiền đã thu trong ngày.

![Hình 3.23. Màn hình Thu phí](../hinh/giao_dien/thu_phi.png)

## 3.8. Cài đặt chức năng điều hướng

### 3.8.1. Sơ đồ đường đi và mô-đun điều hướng

Sơ đồ đường đi của bãi thử nghiệm được khai báo trong tệp `data/duong_di_pucpr.json`: khung hình 1280×720, 12 nút (cổng chính, 5 điểm trên đường trục, 5 đầu làn phía trái và nút nối lối vào), 11 cạnh có tên và bảng gắn 12 hàng ô với 5 làn (Hình 2.9). Toạ độ nút được xác định bằng cách đặt lên ảnh camera cùng với vùng 315 ô; công cụ `tools/ve_duong_di.py` vẽ sơ đồ và đường đi mẫu lên ảnh để kiểm tra bằng mắt rằng mỗi làn chạy đúng giữa hai hàng ô nó phục vụ.

Mô-đun `app/guide.py` gồm:

- Lớp `Router`: đọc đồ thị, tính trọng số cạnh bằng khoảng cách điểm ảnh, chạy thuật toán Dijkstra một lần từ cổng bằng hàng đợi ưu tiên (`heapq`) và lưu nút liền trước của mỗi nút để truy vết đường đi. Hàm `route` cài đặt công thức (2.3): chiếu tâm ô lên đoạn làn (điểm chiếu được giới hạn trong đoạn), chọn đầu làn cho tổng độ dài nhỏ nhất và trả về độ dài, dãy điểm của đường đi cùng tên các cạnh đã đi. Ô thuộc hàng chưa gắn làn được tính theo đường thẳng từ cổng để hệ thống vẫn hoạt động khi sơ đồ chưa đầy đủ.
- Hàm `suggest`: lấy các ô đang hoạt động có trạng thái trống, bỏ các ô đã được gợi ý trong 10 phút gần nhất (đang giữ chỗ), sắp theo độ dài đường đi rồi chọn ô đầu tiên; sinh các bước chỉ đường bằng lời (hàm `directions` và `turn`, mục 2.4.7) và lưu một dòng `slot_suggestions`. Hàm được `gate.py` gọi khi ghi lượt vào, trong cùng giao dịch CSDL, và được API `POST /api/guide/suggest` gọi khi nhân viên bấm gợi ý trên bảng chỉ dẫn; bãi hết chỗ thì API trả lỗi 409.
- Hàm `board`: đếm số ô trống, số ô đang giữ chỗ theo từng làn, tính độ dài và chuỗi hướng rẽ từ cổng tới đầu làn gần nhất, sắp các làn từ gần tới xa; kèm ô gợi ý cho xe tiếp theo và các gợi ý gần đây. API `GET /api/dashboard` cũng trả danh sách ô đang giữ chỗ để tô màu trên sơ đồ ô.

Đường đi được tính lại mỗi lần gợi ý, nên luôn dùng trạng thái ô mới nhất do vòng giám sát cập nhật. Với 315 ô, việc dựng đồ thị, chạy Dijkstra và tính đường đi tới mọi ô mất khoảng 7 ms trên CPU thử nghiệm, không đáng kể so với một lần nhận dạng biển số. Vị trí cổng, khu vực mà cổng dẫn vào và thời gian giữ chỗ được cấu hình qua biến môi trường (Bảng 3.5).

### 3.8.2. Giao diện điều hướng

Với lượt vào, kết quả trên màn hình Cổng vào/ra hiển thị ô được gợi ý, các bước chỉ đường và đường đi vẽ trên ảnh bãi (Hình 3.18). **Màn hình Bảng chỉ dẫn** (Hình 3.24) được thiết kế để đặt ở cổng cho người lái xem: nền tối, chữ lớn, có chế độ toàn màn hình. Phía trên là tổng số chỗ trống và ô mời xe tiếp theo vào; bên trái là danh sách làn từ gần tới xa với số chỗ trống và mũi tên hướng rẽ, làn hết chỗ được làm mờ và ghi “HẾT”; bên phải là đường đi tới ô gợi ý vẽ trên ảnh camera kèm các bước chỉ đường; phía dưới là các gợi ý gần đây, ghi chú “(đã có xe)” khi camera đã thấy xe đỗ vào ô. Nút “Gợi ý chỗ cho xe tiếp theo” dùng cho xe vào mà không qua camera cổng. Bảng tự làm mới mỗi 5 giây. Trên sơ đồ ô của Dashboard, ô đang giữ chỗ được tô màu xanh dương.

![Hình 3.24. Màn hình Bảng chỉ dẫn chỗ trống](../hinh/giao_dien/bang_chi_dan.png)

## 3.9. Đóng gói và triển khai

Hệ thống chạy trên một máy Windows có Python và MySQL (hoặc MariaDB trong XAMPP). Các thư viện Python được liệt kê với phiên bản cố định trong `requirements.txt`. Các thư viện giao diện (Bootstrap, Bootstrap Icons, Chart.js) được đóng gói sẵn trong `web/vendor/`, nên hệ thống hoạt động trong mạng nội bộ không có Internet.

Tệp `start_demo.bat` khởi động bản demo bằng một lần nhấp đúp. Script thực hiện: (1) kiểm tra MySQL, nếu chưa chạy thì tự bật MySQL của XAMPP; (2) tạo CSDL và dữ liệu mẫu nếu chưa có (khu vực, camera, 315 vị trí đỗ, tài khoản quản trị, bảng giá mặc định); (3) chạy máy chủ FastAPI với vòng giám sát chu kỳ 10 giây; (4) mở trình duyệt tới trang đăng nhập. Hướng dẫn cài đặt chi tiết được trình bày ở Phụ lục A.

Để triển khai với camera thật tại Trường, quản trị viên thực hiện: thêm khu vực; thêm camera với loại nguồn RTSP và địa chỉ luồng; khai báo vùng các vị trí đỗ trên ảnh của camera đó; đặt chu kỳ giám sát và số khung hình xác nhận phù hợp (2–3 với camera video); khai báo sơ đồ đường đi của bãi trong một tệp JSON như mục 3.8.1 và trỏ biến `TLU_GUIDE_GRAPH` tới tệp đó; chỉnh bảng giá trên trang Thu phí theo quy định của Trường. Nếu góc nhìn camera khác nhiều so với PUCPR+, cần thu thập và gán nhãn thêm ảnh từ camera mới để huấn luyện tiếp mô hình theo đúng quy trình ở mục 3.2.

## 3.10. Kết luận chương 3

Chương 3 đã trình bày việc chuẩn bị dữ liệu PUCPR+, huấn luyện YOLOv8m bằng học chuyển giao, xây dựng công cụ tự sinh 315 vị trí đỗ từ dữ liệu huấn luyện, cài đặt máy chủ ứng dụng với các mô-đun nhận diện, xác định trạng thái ô, xử lý nghiệp vụ, API và bảo mật, cài đặt giao diện web và đóng gói hệ thống. Chương cũng trình bày ba chức năng ở cổng và trong bãi: nhận dạng biển số bằng hai mô hình YOLOv8n tự huấn luyện trên dữ liệu biển số Việt Nam công khai, kèm mô-đun ghép ký tự, đối chiếu xe đăng ký và giao diện Cổng vào/ra; thu phí theo bảng giá của từng đối tượng với phiếu thu lập tự động khi xe ra; điều hướng tới ô trống gần nhất bằng thuật toán Dijkstra trên sơ đồ đường đi, kèm bảng chỉ dẫn theo làn. Chương 4 trình bày kết quả kiểm thử và đánh giá hệ thống.
