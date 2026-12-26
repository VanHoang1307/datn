[[COVER]]

[[TOC]]

[[MAIN]]

# 1. Giới thiệu

## 1.1. Mục đích tài liệu

Tài liệu này trả lời hai câu hỏi về chương trình TLU Smart Parking:

- **Chương trình phải cho ra những gì (yêu cầu đầu ra):** với mỗi khung hình camera, mỗi trang giao diện và mỗi API, hệ thống phải tạo ra dữ liệu nào, theo định dạng nào, lưu ở đâu và cần đạt chất lượng ra sao.
- **Chương trình chạy theo trình tự nào (luồng chạy):** từ lúc nhấp đúp `start_demo.bat` tới lúc Dashboard hiển thị số chỗ trống, qua từng hàm trong mã nguồn, kể cả khi có lỗi và khi dừng.

Phần cuối ghi lại **kết quả chạy thật** ngày 20/12/2026: nhật ký khởi động, dữ liệu JSON trả về, ảnh kết quả và ảnh giao diện, kèm bảng đối chiếu với các yêu cầu đầu ra.

## 1.2. Phạm vi và dữ liệu

- Chỉ nhận diện và quản lý **ô tô**; xe máy, xe tải và các loại xe khác nằm ngoài phạm vi đề tài.
- Mô hình **YOLOv8m** được huấn luyện lại (fine-tune) trên bộ dữ liệu công khai PUCPR+: 100 ảnh huấn luyện với 12.941 hộp ô tô, 25 ảnh kiểm tra với 3.920 hộp ô tô. Hệ thống chỉ dùng bộ dữ liệu này, không dùng dữ liệu hay nhãn sinh ra từ mô hình khác. Trọng số kết quả: `runs/detect/pucpr_yolov8m/weights/best.pt`.
- Khu vực demo **Khu A - Bãi mô phỏng PUCPR+** có **315 vị trí đỗ** (khai báo trong `data/slots_pucpr.json`) và một camera mô phỏng **CAM-A1**: mỗi lần nhận diện, camera phát ảnh kế tiếp trong 25 ảnh kiểm tra (`datasets/PUCPR+_YOLO/images/val`), là những ảnh mô hình chưa từng thấy khi huấn luyện.

## 1.3. Đầu vào của chương trình

Table: Bảng 1.1. Các đầu vào của chương trình {w=24,38,38}
| Đầu vào | Nguồn | Ghi chú |
|---|---|---|
| Khung hình camera | Thư mục ảnh, file video, luồng RTSP hoặc webcam (cột `source_type`, `source_url` của camera) | Bản demo: thư mục 25 ảnh kiểm tra PUCPR+, kích thước 1280 x 720 |
| Ảnh do người dùng tải lên | API `POST /api/cameras/{id}/detect` (gửi kèm file ảnh) | Định dạng ảnh thông dụng (JPG, PNG, BMP...); tối đa 15 MB |
| Danh sách vị trí đỗ | Bảng `parking_slots` (nạp từ `data/slots_pucpr.json`) | Mỗi ô là một đa giác, toạ độ chuẩn hoá 0..1 |
| Trọng số mô hình | `runs/detect/pucpr_yolov8m/weights/best.pt` | Đổi bằng biến `TLU_MODEL_PATH` |
| Cấu hình | Biến môi trường `TLU_*` (`app/config.py`) | Ngưỡng tin cậy 0,35; ảnh 640 px; ngưỡng chồng lấn 0,3; chu kỳ 10 giây |
| Thao tác người dùng | Trình duyệt | Đăng nhập, xem, lọc, thêm/sửa/xoá danh mục, bấm "Nhận diện ngay" |

# 2. Yêu cầu đầu ra của chương trình

## 2.1. Các nhóm đầu ra

Table: Bảng 2.1. Các nhóm đầu ra và nơi nhận {w=26,40,34}
| Nhóm đầu ra | Nơi xuất hiện | Ai dùng |
|---|---|---|
| Kết quả một lần nhận diện | Bảng `detection_runs`, ảnh trong `media/`, JSON của API | Dashboard, trang Lịch sử, người kiểm tra |
| Trạng thái từng vị trí đỗ | Bảng `parking_slots` (cột `current_status`) | Sơ đồ ô, số chỗ trống |
| Sự kiện vị trí đỗ | Bảng `slot_events` | Trang Lịch sử, Dashboard |
| Cảnh báo | Bảng `alerts` | Dải cảnh báo trên Dashboard, trang Cảnh báo |
| Giao diện web | Trình duyệt (`web/`) | Quản trị viên, nhân viên bãi xe |
| REST API (JSON) | `http://127.0.0.1:8000/api/...` | Giao diện web, hệ thống khác |
| Báo cáo đánh giá | `reports/*.json`, trang Thống kê | Đánh giá độ chính xác |
| Nhật ký chạy | Cửa sổ máy chủ (console) | Người vận hành |

## 2.2. Đầu ra của một lần nhận diện

Mỗi lần nhận diện (do vòng giám sát tự động, nút "Nhận diện ngay" hoặc ảnh tải lên) phải sinh **đúng một bản ghi** trong bảng `detection_runs` và **một ảnh kết quả**. Bảng 2.2 liệt kê các trường và yêu cầu với từng trường.

Table: Bảng 2.2. Các trường của một lần nhận diện {w=20,30,50}
| Trường | Ý nghĩa | Yêu cầu |
|---|---|---|
| `id` | Mã lần nhận diện | Tự tăng, duy nhất |
| `camera_id` | Camera được xử lý | Phải là camera có thật |
| `captured_at` | Thời điểm xử lý | Giờ máy chủ, chính xác tới micro giây |
| `source_name` | Tên khung hình | Tên ảnh (ví dụ `1854_Sunny.jpg`), tên file tải lên, hoặc `video-HHMMSS.jpg` với video, RTSP, webcam |
| `car_count` | Số ô tô phát hiện được | Bằng số hộp YOLOv8m trả về có độ tin cậy ≥ 0,35 |
| `occupied_count` | Số ô có xe | Đếm theo trạng thái ô **sau khi cập nhật**, khớp với Dashboard |
| `free_count` | Số ô trống | `occupied_count + free_count` = số ô đang hoạt động của camera (315) |
| `inference_ms` | Thời gian suy luận của YOLOv8m | Đơn vị mili giây, làm tròn 1 chữ số thập phân |
| `model_name` | Mô hình đã dùng | Ví dụ `YOLOv8m (pucpr_yolov8m/best.pt)` |
| `result_image` | Ảnh kết quả | Đường dẫn tương đối trong `media/`, dạng `camera_1/YYYYMMDD_HHMMSS_ffffff.jpg` |
| `detections` | Danh sách hộp ô tô | Lưu trong CSDL dạng JSON: `[{"box": [x1, y1, x2, y2], "conf": 0.912}, ...]` (toạ độ điểm ảnh) |

**Yêu cầu với ảnh kết quả:**

- Vẽ mọi vị trí đỗ của camera: ô **có xe màu đỏ**, ô **trống màu xanh lá**, tô mờ bên trong và ghi mã ô (A01, A02...).
- Vẽ hộp bao của từng ô tô phát hiện được bằng **khung màu vàng** mảnh.
- Lưu dạng JPG trong `media/camera_<id>/`. Mỗi camera giữ tối đa 300 ảnh gần nhất (`TLU_MEDIA_KEEP`); ảnh cũ hơn và đường dẫn trong CSDL được dọn tự động để không đầy ổ đĩa.
- Chỉ người đã đăng nhập mới xem được ảnh (đường dẫn `/media/...` cũng được kiểm tra phiên).

**Mẫu đầu ra JSON** của API `POST /api/cameras/1/detect` (lấy từ lần chạy thật ở Chương 4):

```
{
  "id": 826,
  "camera_id": 1,
  "captured_at": "2026-12-20T11:56:57.685562",
  "source_name": "1854_Sunny.jpg",
  "result_image": "camera_1/20261220_115657_685562.jpg",
  "car_count": 290,
  "occupied_count": 282,
  "free_count": 33,
  "inference_ms": 1216.8,
  "model_name": "YOLOv8m (pucpr_yolov8m/best.pt)"
}
```

## 2.3. Trạng thái vị trí đỗ, sự kiện và cảnh báo

**Trạng thái vị trí đỗ.** Mỗi ô có một trong ba trạng thái: `unknown` (chưa xác định, ngay sau khi tạo), `free` (trống), `occupied` (có xe), kèm thời điểm đổi trạng thái gần nhất (`status_updated_at`). Ô được coi là có xe khi có một ô tô được gán vào ô theo thuật toán ở mục 3.5 (tâm xe nằm trong ô, hoặc phần giao chiếm từ 30% diện tích ô; mỗi xe chiếm tối đa một ô).

**Sự kiện vị trí đỗ.** Bảng `slot_events` phải ghi **một dòng cho mỗi lần một ô đổi trạng thái**, không ghi khi trạng thái giữ nguyên:

- `event_type = occupied`: ô chuyển từ trống sang có xe ("Phát hiện ô tô").
- `event_type = freed`: ô chuyển từ có xe sang trống ("Ô đỗ chuyển sang trống").
- Mỗi sự kiện gắn với lần nhận diện gây ra nó (`run_id`) và thời điểm xảy ra.
- Lần xác định đầu tiên (từ `unknown`) chỉ khởi tạo trạng thái, không sinh sự kiện.
- Chống nhiễu: với camera video có thể đặt `TLU_SLOT_CONFIRM_FRAMES = N` để ô chỉ đổi trạng thái khi trạng thái mới lặp lại N khung hình liên tiếp (bản demo N = 1).

**Cảnh báo.** Bảng `alerts` phải phản ánh đúng tình trạng của từng khu vực:

Table: Bảng 2.3. Các mức cảnh báo {w=17,43,40}
| Mức | Điều kiện mở | Điều kiện đóng |
|---|---|---|
| `near_full` (Bãi sắp đầy) | Tỷ lệ lấp đầy ≥ ngưỡng của khu vực (Khu A: 85%; mặc định khi tạo khu mới: 80%) | Tỷ lệ giảm dưới ngưỡng − 5% (độ trễ, tránh bật tắt liên tục) hoặc chuyển sang mức `full` |
| `full` (Bãi đã đầy) | Mọi ô đang hoạt động đều có xe | Còn ít nhất một ô trống |
| `camera_error` (Lỗi camera) | Không đọc được khung hình của camera | Camera xử lý thành công một khung hình |

Mỗi cảnh báo có nội dung đọc được ngay, ví dụ: `Bãi xe sắp đầy: Khu A - Bãi mô phỏng PUCPR+ (282/315 vị trí, 90%)`, cùng tỷ lệ lấp đầy, thời điểm mở và thời điểm đóng (`resolved_at`). Cảnh báo đã đóng vẫn được giữ lại nên bảng cảnh báo đồng thời là lịch sử các giai đoạn bãi gần đầy, đầy, camera lỗi.

## 2.4. Đầu ra trên giao diện web

Table: Bảng 2.4. Nội dung bắt buộc của từng trang giao diện {w=17,63,20}
| Trang | Nội dung phải hiển thị | Cập nhật |
|---|---|---|
| Đăng nhập | Ô tên đăng nhập, mật khẩu; thông báo khi sai mật khẩu hoặc bị tạm khoá | Khi mở trang |
| Tổng quan (Dashboard) | 4 chỉ số: tổng số ô, số ô có xe (đỏ), số ô trống (xanh), tỷ lệ lấp đầy kèm thanh tiến độ và ngưỡng cảnh báo; ảnh kết quả mới nhất kèm nguồn, số ô tô, thời gian suy luận, thời điểm; sơ đồ 315 ô theo hàng A-L; biểu đồ tròn có xe/trống; biểu đồ tỷ lệ lấp đầy 40 lần gần nhất; 8 sự kiện gần nhất; dải cảnh báo đang mở; trạng thái camera; nút "Nhận diện ngay" | Tự làm mới 5 giây |
| Lịch sử | Bảng sự kiện vị trí đỗ (thời gian, ô, loại sự kiện); bảng các lần nhận diện (ảnh thu nhỏ, số xe, số ô có xe/trống, thời gian suy luận); bấm ảnh để xem ảnh lớn | Khi mở trang, khi lọc |
| Thống kê | Tỷ lệ lấp đầy trung bình theo giờ, giờ cao điểm, số xe theo lần nhận diện; kết quả đánh giá độ chính xác (độ chính xác ô, Precision, Recall, F1, theo thời tiết) | Khi mở trang |
| Cảnh báo | Danh sách cảnh báo: mức, nội dung, tỷ lệ, thời điểm mở, thời điểm đóng; số cảnh báo đang mở hiện trên menu | Khi mở trang |
| Quản lý (Khu vực, Vị trí đỗ, Camera, Ô tô, Tài khoản) | Bảng dữ liệu có tìm kiếm; hộp thoại thêm, sửa; xác nhận trước khi xoá. Nhân viên chỉ được xem, quản trị viên được sửa | Sau mỗi thao tác |

Yêu cầu chung: giao diện tiếng Việt; màu thống nhất (đỏ: có xe, xanh: trống, vàng: cảnh báo); dùng được trên máy tính và điện thoại; không cần Internet khi chạy (Bootstrap, Chart.js đóng gói sẵn trong `web/vendor`).

## 2.5. Đầu ra dạng API (JSON)

Mọi API trả về JSON; tài liệu API tự sinh tại `http://127.0.0.1:8000/docs`. Bảng 2.5 tóm tắt đầu ra của các API chính.

Table: Bảng 2.5. Đầu ra của các API chính {w=36,64}
| API | Đầu ra |
|---|---|
| `POST /api/auth/login` | Thông tin người dùng; cookie phiên `tlu_session` (HttpOnly, hiệu lực 12 giờ) |
| `GET /api/dashboard` | `area`, `total_slots`, `occupied_slots`, `available_slots`, `occupancy_percent`, `camera_status`, `last_run`, `slots` (315 ô: mã, có xe hay không), `recent_events` (8 sự kiện), `alerts` (cảnh báo đang mở), `updated_at` |
| `POST /api/cameras/{id}/detect` | Một lần nhận diện (các trường ở Bảng 2.2, trừ `detections`) |
| `GET /api/runs` | Danh sách lần nhận diện, mới nhất trước (lọc theo camera, khu vực; tối đa 500) |
| `GET /api/events` | Danh sách sự kiện: `time`, `slot`, `event_type`, `run_id` |
| `GET /api/stats/occupancy` | Theo từng giờ: `hour`, `runs`, `avg_occupied`, `occupancy_percent` |
| `GET /api/alerts` | Danh sách cảnh báo: `level`, `message`, `occupancy_percent`, `created_at`, `resolved_at` |
| `GET /api/evaluation` | Kết quả đánh giá gần nhất (`reports/evaluation.json`) |
| `GET/POST/PUT/DELETE` danh mục | Bản ghi khu vực, camera, vị trí đỗ, ô tô, tài khoản |

Khi có lỗi, API trả mã HTTP thống nhất kèm thông báo tiếng Việt trong trường `detail`: 401 (chưa đăng nhập hoặc phiên hết hạn), 403 (không đủ quyền), 404 (không tìm thấy), 409 (trùng dữ liệu, tham chiếu sai), 413 (ảnh quá 15 MB), 422 (dữ liệu hoặc ảnh không hợp lệ, camera không đọc được), 429 (sai mật khẩu 5 lần trong 5 phút).

## 2.6. Đầu ra của công cụ đánh giá và của quá trình huấn luyện

Table: Bảng 2.6. Đầu ra của các công cụ {w=32,68}
| Công cụ | Đầu ra |
|---|---|
| Huấn luyện YOLOv8m (Ultralytics) | `runs/detect/pucpr_yolov8m/`: trọng số `weights/best.pt`, tham số `args.yaml`, chỉ số theo epoch `results.csv`, biểu đồ, ma trận nhầm lẫn, ảnh dự đoán mẫu |
| `tools/evaluate_model.py` | `reports/model_metrics.json`: Precision, Recall, mAP@0.5, mAP@0.5:0.95 trên 25 ảnh kiểm tra |
| `tools/evaluate_slots.py` | `reports/evaluation.json`: độ chính xác trạng thái ô, Precision, Recall, F1, ma trận nhầm lẫn, sai số đếm xe, kết quả theo thời tiết; hiển thị trên trang Thống kê |
| `tools/benchmark_inference.py` | `reports/benchmark.json`: thời gian nạp mô hình, thời gian suy luận trung bình, trung vị, p95 |
| `pytest` | 27 ca kiểm thử tự động: đạt hoặc không đạt từng ca |

## 2.7. Yêu cầu chất lượng của đầu ra

Table: Bảng 2.7. Chỉ tiêu chất lượng của đầu ra {w=24,38,38}
| Chỉ tiêu | Yêu cầu | Kết quả đo |
|---|---|---|
| Độ chính xác trạng thái ô | Trên 95% (25 ảnh kiểm tra, 315 ô mỗi ảnh) | 98,67%; F1 = 0,986 |
| Chất lượng phát hiện ô tô | mAP@0.5 cao, đủ cho bài toán đếm chỗ | Precision 0,979; Recall 0,971; mAP@0.5 0,988 |
| Sai số đếm xe | Nhỏ so với khoảng 157 xe mỗi ảnh | Trung bình 3,44 xe mỗi ảnh |
| Thời gian một lần nhận diện | Vài giây trên máy không có GPU, nhỏ hơn chu kỳ giám sát 10 giây | Trung bình 1,26 giây khi máy rảnh (đo trong báo cáo); ngày 20/12/2026: 0,9 – 24 giây, trung bình 7 giây do máy thiếu RAM (mục 4.1) |
| Thời gian phản hồi giao diện | Dưới 1 giây | `GET /api/dashboard`: trung vị 115 ms |
| Tính nhất quán | Số liệu Dashboard, lần nhận diện và sơ đồ ô khớp nhau | `occupied_count` tính sau khi cập nhật ô; khoá riêng cho từng camera |
| Bảo mật | Không có đầu ra nào lộ ra khi chưa đăng nhập | Mọi API, ảnh `/media` trả 401 khi chưa đăng nhập |

# 3. Luồng chạy của chương trình

## 3.1. Sơ đồ luồng chạy tổng thể

Chương trình chạy qua bốn giai đoạn (Hình 3.1): script khởi động chuẩn bị MySQL và dữ liệu; máy chủ FastAPI nạp mô hình và tạo vòng giám sát; sau đó **hai luồng chạy song song** cùng ghi, đọc một CSDL: vòng giám sát tự nhận diện định kỳ, và người dùng thao tác qua trình duyệt; cuối cùng là dừng máy chủ.

![Hình 3.1. Luồng chạy tổng thể của chương trình TLU Smart Parking](../hinh/luong_chay_tong_the.png){w=16}

## 3.2. Giai đoạn 1: Khởi động

Người dùng nhấp đúp `start_demo.bat` (hoặc nhấn F5 trong VS Code với cấu hình "TLU Smart Parking: chạy hệ thống"). Script `start_demo.ps1` lần lượt:

1. **Tìm Python của môi trường đồ án** (`D:\venvs\datn\Scripts\python.exe`, đổi bằng biến `TLU_PYTHON`). Không thấy thì báo lỗi và dừng.
2. **Kiểm tra MySQL** ở cổng 3306. Nếu chưa chạy, tìm XAMPP ở `D:\xampp` hoặc `C:\xampp`, bật `mysqld.exe` ở chế độ ẩn và chờ tối đa 30 giây. MySQL được bật với tuỳ chọn `--innodb-buffer-pool-load-at-startup=0` (không nạp lại bộ đệm cũ), vì MariaDB 10.4 của XAMPP có lúc dừng đột ngột ở bước nạp bộ đệm (lỗi "Failing assertion: slot" trong `D:\xampp\mysql\data\mysql_error.log`); tuỳ chọn này không làm thay đổi dữ liệu.
3. **Chạy `python -m app.seed`** (`app/seed.py`): tạo CSDL `tlu_smart_parking` nếu chưa có, tạo 8 bảng, tạo tài khoản `admin` lần đầu (mật khẩu ngẫu nhiên ghi vào `data/admin_password.txt`), tạo Khu A, camera CAM-A1 và nạp 315 vị trí đỗ từ `data/slots_pucpr.json`. Chạy lại nhiều lần không tạo trùng dữ liệu.
4. **Mở trình duyệt** (tác vụ nền chờ tới khi trang `/login` trả lời rồi mới mở) và **chạy máy chủ** `uvicorn app.main:app --host 127.0.0.1 --port 8000` với biến `TLU_AUTO_DETECT_SECONDS = 10`.

## 3.3. Giai đoạn 2: Máy chủ khởi động

Khi uvicorn nạp `app/main.py`, FastAPI gắn thư mục giao diện `web/` vào đường dẫn `/static` và thư mục ảnh kết quả `media/` vào `/media`, rồi chạy hàm `lifespan()`:

1. **Nạp sẵn mô hình** (`services.detector.warm_up()`): đọc `best.pt` một lần, dùng chung cho mọi camera, và chạy thử một ảnh để lần nhận diện đầu tiên không bị chậm (trước khi tối ưu, lần đầu mất khoảng 12 giây).
2. **Tạo tác vụ nền** `monitor_loop()` nếu chu kỳ lớn hơn 0.
3. Bắt đầu nhận yêu cầu HTTP. Nhật ký in dòng `Application startup complete` và `Uvicorn running on http://127.0.0.1:8000`.

## 3.4. Luồng vòng giám sát tự động

`monitor_loop()` lặp vô hạn: chạy `run_all_cameras()` trong một luồng phụ (để máy chủ vẫn trả lời trình duyệt trong lúc YOLOv8m chạy), rồi chờ 10 giây. `run_all_cameras()`:

1. Mở một phiên CSDL, lấy các camera có trạng thái khác `inactive`.
2. Với từng camera: `services.next_frame(camera)` lấy khung hình kế tiếp:
  - Nguồn `image`: thư mục ảnh thì lấy ảnh tiếp theo theo thứ tự tên, hết thì quay lại ảnh đầu (camera mô phỏng); một file ảnh thì luôn dùng file đó.
  - Nguồn `video`: đọc một khung hình bằng OpenCV, lần sau nhảy khoảng 5 giây video.
  - Nguồn `rtsp`, `webcam`: đọc khung hình hiện tại bằng OpenCV.
3. Gọi `services.process_frame()` (mục 3.5).
4. Nếu camera lỗi: huỷ giao dịch dở dang, gọi `mark_camera_error()` (đặt camera sang trạng thái `error`, mở cảnh báo `camera_error` nếu chưa có) và **tiếp tục với camera khác**; một camera lỗi không làm dừng vòng giám sát.

## 3.5. Luồng xử lý một khung hình

`process_frame()` trong `app/services.py` là hàm trung tâm, dùng chung cho vòng giám sát, nút "Nhận diện ngay" và ảnh tải lên. Mỗi camera có một khoá riêng, nên tại mỗi thời điểm chỉ một luồng xử lý một camera, và trạng thái ô luôn được đọc lại mới nhất từ CSDL. Các bước:

1. **Đọc ảnh** (`detector.read_image`), lấy chiều rộng, chiều cao.
2. **Lấy danh sách ô** đang hoạt động của camera, sắp theo mã ô.
3. **Phát hiện ô tô** (`detector.detect_cars`): YOLOv8m dự đoán với ảnh 640 px, độ tin cậy ≥ 0,35; trả về danh sách hộp `[x1, y1, x2, y2]` kèm độ tin cậy và thời gian suy luận.
4. **Xác định trạng thái ô** (`occupancy.compute_slot_status`): với mỗi xe và mỗi ô, điểm = diện tích giao ÷ diện tích ô, cộng 1 nếu tâm xe nằm trong ô; xe được gán vào ô có điểm cao nhất nếu điểm ≥ 0,3; một ô nhiều xe thì giữ xe tin cậy nhất.
5. **Vẽ và lưu ảnh kết quả** vào `media/camera_<id>/` (ô đỏ, ô xanh, hộp vàng).
6. **Tạo bản ghi lần nhận diện** trong `detection_runs`, kèm danh sách hộp ô tô.
7. **Cập nhật từng ô:** trạng thái mới khác trạng thái cũ (và đủ số khung hình xác nhận) thì cập nhật ô và ghi sự kiện `occupied` hoặc `freed`.
8. **Đếm lại** số ô có xe, số ô trống sau cập nhật và ghi vào lần nhận diện.
9. **Cập nhật camera** (trạng thái `active`, thời điểm khung hình cuối, kích thước ảnh), đóng cảnh báo lỗi camera nếu đang mở.
10. **Cập nhật cảnh báo khu vực** (`update_alerts`): tính tỷ lệ lấp đầy, mở hoặc đóng cảnh báo `near_full`, `full` theo Bảng 2.3.
11. **Ghi CSDL** (commit) trong một giao dịch, rồi **dọn ảnh cũ** quá 300 ảnh mỗi camera.

![Hình 3.2. Lưu đồ xử lý một khung hình và xác định trạng thái ô](../hinh/luu_do_xac_dinh_o.png){w=11.5}

![Hình 3.3. Biểu đồ tuần tự nhận diện một khung hình](../hinh/tuan_tu_nhan_dien.png)

## 3.6. Luồng đăng nhập và phân quyền

1. Người dùng mở `http://127.0.0.1:8000`. Chưa đăng nhập thì trang `/` chuyển hướng sang `/login`.
2. Người dùng nhập tên đăng nhập, mật khẩu; trang gọi `POST /api/auth/login`. Máy chủ so mật khẩu với mã băm PBKDF2-HMAC-SHA256 trong bảng `users`. Sai 5 lần trong 5 phút với cùng tên đăng nhập thì trả 429 và tạm khoá tên đó.
3. Đúng mật khẩu: máy chủ đặt cookie `tlu_session` (mã người dùng, hạn 12 giờ, chữ ký HMAC-SHA256), ghi thời điểm đăng nhập; trình duyệt chuyển sang ứng dụng chính.
4. Với **mọi** yêu cầu tới `/api/...` và `/media/...` (trừ API đăng nhập), middleware `auth_guard` kiểm tra cookie: không hợp lệ hoặc hết hạn thì trả 401; tài khoản nhân viên gửi yêu cầu thêm, sửa, xoá danh mục thì trả 403 (riêng nhận diện được phép với mọi tài khoản).
5. Đăng xuất (`POST /api/auth/logout`) xoá cookie; đổi mật khẩu hoặc khoá tài khoản làm mọi phiên cũ mất hiệu lực, vì khoá ký phiên gắn với mã băm mật khẩu.

## 3.7. Luồng hiển thị Dashboard và nhận diện thủ công

1. Ứng dụng web (`web/app.html`, `web/assets/app.js`) là ứng dụng một trang: khi mở, gọi `/api/auth/me` để biết người dùng và vai trò, rồi hiển thị trang theo phần sau dấu `#` của địa chỉ (mặc định `#dashboard`).
2. Trang Tổng quan gọi `GET /api/dashboard?area_id=...` và `GET /api/runs?area_id=...&limit=40`, vẽ 4 chỉ số, ảnh kết quả, sơ đồ ô, biểu đồ, sự kiện, cảnh báo; sau đó **tự gọi lại mỗi 5 giây**. Vì vòng giám sát ghi kết quả mới vào CSDL mỗi chu kỳ, Dashboard cập nhật mà người dùng không phải tải lại trang.
3. Bấm **"Nhận diện ngay"**: trình duyệt gọi `POST /api/cameras/{id}/detect` không kèm ảnh; máy chủ lấy khung hình kế tiếp của camera và chạy `process_frame()` như vòng giám sát, rồi Dashboard làm mới ngay.
4. **Tải ảnh lên**: gửi file ảnh tới cùng API dạng multipart (trường `file`). Giao diện web chỉ có nút "Nhận diện ngay"; muốn tải ảnh thì dùng trang tài liệu API `http://127.0.0.1:8000/docs` (mục Nhận diện → Try it out) hoặc một chương trình khác. Máy chủ đọc tối đa 15 MB (quá thì trả 413), ảnh không đọc được thì trả 422; ảnh hợp lệ được xử lý như một khung hình của camera đó.
5. Các trang Lịch sử, Thống kê, Cảnh báo, Quản lý đọc dữ liệu qua các API ở Bảng 2.5 khi mở trang hoặc khi người dùng lọc, thêm, sửa, xoá.

## 3.8. Xử lý lỗi trong khi chạy

Table: Bảng 3.1. Các tình huống lỗi và cách chương trình xử lý {w=30,70}
| Tình huống | Cách xử lý |
|---|---|
| Không tìm thấy Python, XAMPP | Script báo lỗi rõ ràng, chờ nhấn Enter rồi thoát |
| MySQL không bật được trong 30 giây | Script báo "MySQL không khởi động được"; xem `D:\xampp\mysql\data\mysql_error.log` |
| Camera không đọc được (mất file, mất kết nối) | Camera chuyển trạng thái `error`, mở cảnh báo lỗi camera; vòng giám sát vẫn chạy với camera khác; tự đóng cảnh báo khi camera đọc lại được |
| Vòng giám sát và người dùng nhận diện cùng lúc | Khoá theo camera: xử lý lần lượt, không ghi đè trạng thái ô |
| Ảnh tải lên quá lớn hoặc không phải ảnh | Trả 413 hoặc 422, không đánh dấu camera lỗi |
| Phiên hết hạn | API trả 401, giao diện quay về trang đăng nhập |
| Thêm dữ liệu trùng (mã ô, biển số...) | Trả 409 kèm thông báo, không ghi vào CSDL |

## 3.9. Dừng chương trình

Nhấn **Ctrl+C** trong cửa sổ máy chủ (hoặc Shift+F5 trong VS Code): uvicorn huỷ tác vụ vòng giám sát và tắt máy chủ. MySQL vẫn chạy để lần sau khởi động nhanh hơn; muốn tắt thì dùng XAMPP Control Panel hoặc tác vụ "Dừng MySQL" trong VS Code (Terminal → Run Task). Dữ liệu (lần nhận diện, sự kiện, cảnh báo) vẫn nằm trong CSDL cho lần chạy sau.

# 4. Kết quả chạy thực tế

## 4.1. Môi trường chạy

- Thời điểm: sáng 20/12/2026, chạy bằng `start_demo.ps1` (chu kỳ tự nhận diện 10 giây).
- Máy: Windows 11, CPU Intel Core i5-6300U, RAM 8 GB, không có GPU; Python 3.14 (`D:\venvs\datn`); MariaDB 10.4 của XAMPP.
- Dữ liệu: CSDL đã có từ các lần chạy trước (315 ô, khoảng 800 lần nhận diện).
- Ghi chú: lần bật đầu tiên trong ngày, MariaDB dừng đột ngột ở bước nạp lại bộ đệm cũ. Sau khi sao lưu thư mục dữ liệu và bật lại MySQL **không nạp bộ đệm cũ**, CSDL mở bình thường (kiểm tra `CHECK TABLE` các bảng chính đều OK). Tuỳ chọn này đã được đưa vào `start_demo.ps1` (mục 3.2).
- Trong lúc chạy, máy chỉ còn 250 – 670 MB RAM trống (8 GB): nhiều chương trình khác đang mở, cùng lúc còn chạy công cụ chụp ảnh giao diện và bộ kiểm thử tự động. Vì vậy thời gian suy luận của 61 lần nhận diện trong buổi chạy dao động 0,9 – 24 giây, trung bình khoảng 7 giây; chỉ 10 lần dưới 2 giây (ví dụ lần 826: 1,2 giây). Khi máy rảnh, kết quả đo trong báo cáo là trung bình 1,26 giây. Kết quả nhận diện (số xe, trạng thái ô) không phụ thuộc tốc độ máy.
- Bộ kiểm thử tự động (`pytest`, CSDL kiểm thử riêng `tlu_smart_parking_test`) chạy cùng buổi: **27/27 ca đạt** trong 111 giây.

## 4.2. Nhật ký khởi động

```
MySQL đã sẵn sàng.
Đã tạo/kiểm tra các bảng: users, parking_areas, cameras, parking_slots,
    vehicles, detection_runs, slot_events, alerts
Khu vực 'Khu A - Bãi mô phỏng PUCPR+' (id=1), camera CAM-A1 (id=1),
    thêm 0 vị trí đỗ (tổng 315).
Server: http://127.0.0.1:8000  (tự nhận diện mỗi 10 giây). Nhấn Ctrl+C để dừng.
INFO:     Started server process [19108]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     127.0.0.1:60970 - "GET / HTTP/1.1" 307 Temporary Redirect
INFO:     127.0.0.1:60970 - "GET /login HTTP/1.1" 200 OK
```

Kiểm tra khi **chưa đăng nhập**: `GET /` trả 307 (chuyển sang trang đăng nhập), `GET /login` trả 200, `GET /api/dashboard` trả **401**, đúng yêu cầu bảo mật.

## 4.3. Đầu ra của các lần nhận diện tự động

Vòng giám sát lần lượt xử lý các ảnh kiểm tra. Bảng 4.1 là 5 lần nhận diện tự động đầu tiên sau khi khởi động (lấy từ `GET /api/runs`). Các ảnh "Cloudy" này chụp buổi sáng sớm, bãi gần như trống; ảnh `1068_Cloudy.jpg` không có xe nào và chương trình trả về đúng 0 ô tô, 315 ô trống.

Table: Bảng 4.1. Năm lần nhận diện tự động đầu tiên (ngày 20/12/2026) {w=10,22,13,12,13,13,17}
| Mã | Ảnh nguồn | Giờ | Số ô tô | Ô có xe | Ô trống | Suy luận (ms) |
|---|---|---|---|---|---|---|
| 782 | 1064_Cloudy.jpg | 11:43:17 | 7 | 7 | 308 | 3.498 |
| 783 | 1065_Cloudy.jpg | 11:43:52 | 1 | 1 | 314 | 10.756 |
| 784 | 1066_Cloudy.jpg | 11:44:15 | 8 | 8 | 307 | 6.460 |
| 785 | 1067_Cloudy.jpg | 11:44:51 | 13 | 13 | 302 | 20.511 |
| 786 | 1068_Cloudy.jpg | 11:45:18 | 0 | 0 | 315 | 21.542 |

Thời gian suy luận ở bảng trên lớn vì máy đang thiếu RAM (mục 4.1). Truy vấn CSDL cho thấy cả 61 lần nhận diện trong buổi chạy đều thoả `Ô có xe + Ô trống = 315`.

## 4.4. Đầu ra của một lần nhận diện ảnh tải lên

Để có một khung hình bãi đông xe, ảnh kiểm tra `1854_Sunny.jpg` được tải lên qua chức năng nhận diện ảnh (`POST /api/cameras/1/detect`). Kết quả (lần nhận diện số 826, JSON ở mục 2.2):

- Phát hiện **290 ô tô**; **282/315 ô có xe**, **33 ô trống**; tỷ lệ lấp đầy **90%**.
- Thời gian suy luận **1.216,8 ms**.
- Vì 90% ≥ ngưỡng 85% của Khu A, chương trình mở cảnh báo: `Bãi xe sắp đầy: Khu A - Bãi mô phỏng PUCPR+ (282/315 vị trí, 90%)`.
- Các ô đổi trạng thái so với lần trước được ghi thành sự kiện, ví dụ `L16 – freed – 11:56:57 – lần nhận diện 826`.

![Hình 4.1. Ảnh kết quả của lần nhận diện số 826: ô đỏ có xe, ô xanh trống, khung vàng là ô tô phát hiện được](../hinh/chay_thu/anh_ket_qua.jpg)

![Hình 4.2. Trang Tổng quan ngay sau lần nhận diện số 826 (282/315 ô có xe, cảnh báo bãi sắp đầy)](../hinh/chay_thu/dashboard.png)

Một phần đầu ra `GET /api/dashboard` tại thời điểm đó:

```
{
  "area": {"id": 1, "code": "PUCPR", "name": "Khu A - Bãi mô phỏng PUCPR+",
           "near_full_percent": 85},
  "total_slots": 315, "occupied_slots": 282, "available_slots": 33,
  "occupancy_percent": 90,
  "camera_status": [{"id": 1, "name": "CAM-A1", "status": "active"}],
  "data_mode": "live", "updated_at": "2026-12-20T11:56:57+07:00",
  "slots": [{"id": "A01", "occupied": false, "status": "free"},
            {"id": "A02", "occupied": true, "status": "occupied"}, ...],
  "alerts": [{"level": "near_full", "occupancy_percent": 89.5,
              "message": "Bãi xe sắp đầy: Khu A - Bãi mô phỏng PUCPR+
                          (282/315 vị trí, 90%)",
              "created_at": "2026-12-20T11:56:43", "resolved_at": null}]
}
```

## 4.5. Lịch sử, thống kê và cảnh báo

![Hình 4.3. Trang Lịch sử: các sự kiện vị trí đỗ ghi được khi chạy](../hinh/chay_thu/lich_su_su_kien.png)

![Hình 4.4. Trang Cảnh báo: các lần mở, đóng cảnh báo bãi sắp đầy](../hinh/chay_thu/canh_bao.png)

Thống kê theo giờ (`GET /api/stats/occupancy`) cho khung giờ 11:00 ngày 20/12/2026: 47 lần nhận diện, trung bình 145,5 ô có xe, tỷ lệ lấp đầy trung bình 46,2%. Cảnh báo bãi sắp đầy được mở khi khung hình đông xe và **tự đóng** (có `resolved_at`) khi vòng giám sát chuyển sang ảnh bãi vắng, đúng cơ chế ở Bảng 2.3.

![Hình 4.5. Trang Thống kê và kết quả đánh giá độ chính xác](../hinh/chay_thu/thong_ke.png){w=13}

## 4.6. Đối chiếu yêu cầu đầu ra với kết quả chạy

Table: Bảng 4.2. Đối chiếu yêu cầu đầu ra với kết quả chạy ngày 20/12/2026 {w=34,50,16}
| Yêu cầu | Kết quả quan sát | Đánh giá |
|---|---|---|
| Mỗi lần nhận diện sinh một bản ghi và một ảnh kết quả | 61 lần nhận diện (mã 781 – 841) đều có bản ghi; ảnh kết quả có trong `media/camera_1/` | Đạt |
| Số ô có xe + số ô trống = 315 | Đúng ở cả 61 lần nhận diện | Đạt |
| Ảnh kết quả: ô đỏ/xanh, hộp vàng, mã ô | Đúng như Hình 4.1 | Đạt |
| Sự kiện chỉ ghi khi ô đổi trạng thái | Sự kiện `freed` gắn với lần 826 cho các ô vừa trống | Đạt |
| Cảnh báo gần đầy mở ở ≥ 85%, tự đóng khi giảm | Mở ở 90% (282/315); đóng khi chuyển sang ảnh bãi vắng | Đạt |
| Dashboard hiển thị đủ chỉ số, ảnh, sơ đồ, biểu đồ, cảnh báo; tự làm mới | Đúng như Hình 4.2; số liệu đổi theo từng lần nhận diện | Đạt |
| Không có dữ liệu khi chưa đăng nhập | `/api/dashboard` trả 401 | Đạt |
| Thời gian một lần nhận diện nhỏ hơn chu kỳ 10 giây | Trung bình 7 giây, cao nhất 24 giây khi máy thiếu RAM; 1,2 giây ở lần 826; 1,26 giây khi máy rảnh (báo cáo) | Đạt một phần: phụ thuộc RAM trống của máy |
| Độ chính xác trạng thái ô trên 95% | 98,67% (`reports/evaluation.json`, hiển thị ở trang Thống kê) | Đạt |
| Các chức năng chạy đúng sau thay đổi | `pytest`: 27/27 ca kiểm thử tự động đạt | Đạt |
