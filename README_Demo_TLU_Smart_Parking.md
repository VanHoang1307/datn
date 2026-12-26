# TLU Smart Parking — hướng dẫn chạy (Windows)

Luồng xử lý: **Camera (ảnh/video) → YOLOv8m phát hiện ô tô → xác định trạng thái từng ô đỗ → MySQL (lịch sử, thống kê, cảnh báo) → FastAPI → Dashboard.**

Ở cổng: **ảnh xe → YOLOv8n đọc biển số → đối chiếu danh sách ô tô → xe vào: gợi ý ô trống gần cổng nhất và chỉ đường · xe ra: tính phí theo đối tượng, nhân viên xác nhận đã thu.**

Camera mẫu `CAM-A1` là camera mô phỏng: phát lần lượt 25 ảnh test PUCPR+ (`datasets/PUCPR+_YOLO/images/val`), là những ảnh không dùng để huấn luyện mô hình.

## Chạy demo nhanh
Nhấp đúp **`start_demo.bat`** trong thư mục đồ án. Script sẽ:
1. bật MySQL của XAMPP nếu chưa chạy;
2. tạo/kiểm tra CSDL và dữ liệu mẫu;
3. chạy server, tự nhận diện mỗi 10 giây và mở trình duyệt tại `http://127.0.0.1:8000`.

Dừng: nhấn `Ctrl+C` trong cửa sổ đen, rồi dừng MySQL bằng `D:\xampp\mysql\bin\mysqladmin.exe -u root shutdown` **trước khi tắt máy** (tắt máy khi MySQL còn chạy có thể làm hỏng bảng hệ thống; cách sửa: mục 7.2 của `docs/HuongDan_ChayChuongTrinh.pdf`). Đổi chu kỳ hoặc cổng: chạy `start_demo.ps1 -AutoDetectSeconds 20 -Port 8080`.

**Đăng nhập lần đầu:** tài khoản `admin`, mật khẩu sinh ngẫu nhiên lúc tạo dữ liệu và ghi trong `data/admin_password.txt`. Đăng nhập xong hãy đổi mật khẩu (menu tên người dùng → Đổi mật khẩu) rồi xoá file đó.

## Chạy bằng VS Code
Mở thư mục đồ án bằng VS Code (File → Open Folder), cài tiện ích **Python** của Microsoft, chọn Trust khi được hỏi. Vào **Run and Debug** (Ctrl+Shift+D), chọn **TLU Smart Parking: chạy hệ thống** rồi nhấn **F5**: VS Code tự bật MySQL, tạo dữ liệu, chạy server và mở trình duyệt. Dừng bằng Shift+F5. Cấu hình nằm trong `.vscode/` (chi tiết: `docs/HuongDan_ChayChuongTrinh.docx`, mục 3.2).

## Môi trường trên máy này
- Python: môi trường ảo `D:\venvs\datn` (Python 3.14, PyTorch bản CPU). Đặt ngoài Google Drive để Drive không phải đồng bộ hàng GB thư viện.
- CSDL: MariaDB 10.4 của XAMPP (`D:\xampp`), tương thích MySQL. User `root`, không mật khẩu, cổng 3306, CSDL `tlu_smart_parking`.

### Cài đặt trên máy khác
```powershell
py -3 -m venv D:\venvs\datn
```
```powershell
D:\venvs\datn\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```
```powershell
D:\venvs\datn\Scripts\python.exe -m pip install -r requirements.txt
```
Nếu đặt môi trường ở chỗ khác, đặt biến `TLU_PYTHON` trỏ tới `python.exe` trước khi chạy `start_demo.ps1`.

### Chạy thủ công (không dùng script)
```powershell
D:\venvs\datn\Scripts\python.exe -m app.seed
```
```powershell
$env:TLU_AUTO_DETECT_SECONDS = "10"; D:\venvs\datn\Scripts\python.exe -m uvicorn app.main:app
```
Tài liệu API: `http://127.0.0.1:8000/docs` (đăng nhập trên trang web trước, vì API dùng cookie phiên đăng nhập).

## Cấu hình (biến môi trường, đều có giá trị mặc định)
| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `TLU_DATABASE_URL` | `mysql+pymysql://root:@127.0.0.1:3306/tlu_smart_parking` | Chuỗi kết nối CSDL |
| `TLU_AUTO_DETECT_SECONDS` | `0` (tắt) | Chu kỳ tự lấy khung hình và nhận diện |
| `TLU_MODEL_PATH` | `runs/detect/pucpr_yolov8m/weights/best.pt` | Trọng số mô hình (.pt hoặc .onnx) |
| `TLU_DETECT_CONF` | `0.35` | Ngưỡng tin cậy (chọn theo đánh giá, xem báo cáo kiểm thử) |
| `TLU_DETECT_CLASSES` | trống | Lọc lớp, ví dụ `2` khi dùng mô hình COCO gốc |
| `TLU_SLOT_OVERLAP` | `0.30` | Tỷ lệ chồng lấn tối thiểu để gán xe vào ô |
| `TLU_SLOT_CONFIRM_FRAMES` | `1` | Số khung hình liên tiếp để xác nhận ô đổi trạng thái (camera video nên đặt 2–3) |
| `TLU_ALERT_HYSTERESIS` | `5` | Độ trễ (%) trước khi đóng cảnh báo gần đầy |
| `TLU_MEDIA_KEEP` | `300` | Số ảnh kết quả giữ lại cho mỗi camera |
| `TLU_MAX_UPLOAD_MB` | `15` | Dung lượng tối đa của ảnh tải lên |
| `TLU_WARM_UP` | `1` | Nạp sẵn mô hình khi khởi động server |
| `TLU_PLATE_MODEL`, `TLU_CHAR_MODEL` | `runs/detect/bien_so_yolov8n/...`, `runs/detect/ky_tu_yolov8n/...` | Trọng số 2 mô hình nhận diện biển số |
| `TLU_PLATE_CONF`, `TLU_CHAR_CONF` | `0.4`, `0.35` | Ngưỡng tin cậy phát hiện biển số / ký tự |
| `TLU_GATE_DEMO_DIR` | `data/demo_cong` | Ảnh camera cổng mô phỏng (dùng khi không tải ảnh lên) |
| `TLU_PLATE_DATA` | `D:\datn_data\bien_so` | Thư mục bộ dữ liệu biển số (chỉ cần khi huấn luyện lại) |
| `TLU_GUIDE_GRAPH` | `data/duong_di_pucpr.json` | Sơ đồ đường đi trong bãi (nút, cạnh, làn) dùng để điều hướng |
| `TLU_GUIDE_AREA` | `PUCPR` | Khu vực bãi đỗ mà cổng dẫn vào |
| `TLU_GUIDE_HOLD_MINUTES` | `10` | Thời gian giữ ô đã gợi ý (phút) |

## Giao diện web (Bootstrap 5 + Chart.js)
- **Tổng quan:** số vị trí, đang dùng, còn trống, tỷ lệ lấp đầy; ảnh camera kèm kết quả nhận diện; sơ đồ 315 ô theo hàng (xanh lá = trống, đỏ = có xe, xanh dương = đang giữ cho xe vừa vào); biểu đồ; sự kiện gần đây; cảnh báo; nút “Nhận diện ngay”. Tự làm mới mỗi 5 giây.
- **Cổng vào/ra:** chọn hướng xe (vào/ra), tải ảnh xe ở cổng hoặc dùng ảnh camera mô phỏng → đọc biển số, đối chiếu danh sách ô tô (khớp gần đúng khi lệch 1 ký tự), ghi lượt vào/ra; **cảnh báo xe lạ** (biển số chưa đăng ký) kèm nút đăng ký nhanh; xe vào được **gợi ý ô trống** kèm các bước chỉ đường và đường đi vẽ trên ảnh bãi; xe ra có **phiếu thu** và nút “Đã thu”; số lượt vào/ra, xe lạ trong ngày và số xe đang trong bãi.
- **Thu phí:** tiền đã thu, chờ thu trong ngày; danh sách phiếu (lọc theo biển số, trạng thái); doanh thu 7 ngày; bảng giá theo đối tượng (giảng viên, cán bộ miễn phí; sinh viên, khách, xe lạ theo giờ, có trần mỗi ngày; quản trị viên sửa); xe đang trong bãi kèm phí tạm tính.
- **Bảng chỉ dẫn:** màn hình đặt ở cổng: số chỗ trống từng làn kèm mũi tên hướng rẽ, ô gợi ý cho xe tiếp theo, đường đi trên ảnh bãi; chế độ toàn màn hình, tự làm mới mỗi 5 giây.
- **Lịch sử:** sự kiện từng ô (lọc theo mã ô, loại sự kiện), các lần nhận diện kèm ảnh, lượt xe vào/ra (lọc theo biển số, hướng, kết quả).
- **Thống kê:** tỷ lệ lấp đầy theo giờ (24 giờ / 7 ngày / 30 ngày), số xe theo từng lần nhận diện, bảng độ chính xác mô hình.
- **Cảnh báo:** lịch sử cảnh báo gần đầy/đầy/lỗi camera.
- **Quản lý:** khu vực, vị trí đỗ, camera, ô tô, tài khoản (thêm/sửa/xoá, tìm kiếm).
- **Phân quyền:** `admin` toàn quyền; `staff` (nhân viên bãi xe) chỉ xem, được bấm nhận diện, cho xe qua cổng và xác nhận đã thu tiền; không sửa danh mục, bảng giá.
- Bootstrap 5.3.3, Bootstrap Icons 1.11.3 và Chart.js 4.4.1 nằm sẵn trong `web/vendor/` (giấy phép MIT, tải từ npm, đã kiểm tra checksum sha512), nên **demo chạy được không cần Internet**.

## API chính
| Nhóm | Endpoint |
|---|---|
| Khu vực, camera, vị trí đỗ, ô tô (CRUD) | `/api/areas`, `/api/cameras`, `/api/slots`, `/api/vehicles` |
| Nhận diện 1 khung hình (hoặc tải ảnh lên) | `POST /api/cameras/{id}/detect` |
| Lịch sử nhận diện / sự kiện ô đỗ | `GET /api/runs`, `GET /api/events` |
| Thống kê theo giờ | `GET /api/stats/occupancy?area_id=1&hours=24` |
| Cảnh báo gần đầy / đầy / lỗi camera | `GET /api/alerts` |
| Số liệu Dashboard | `GET /api/dashboard` |
| Đăng nhập / đăng xuất / đổi mật khẩu | `POST /api/auth/login`, `/api/auth/logout`, `/api/auth/password`, `GET /api/auth/me` |
| Tài khoản (chỉ admin) | `/api/users` |
| Kết quả đánh giá mô hình | `GET /api/evaluation`, `GET /api/evaluation/plates` |
| Camera cổng: đọc biển số, ghi lượt vào/ra (form: `direction`=in/out, `file` tuỳ chọn) | `POST /api/gate/recognize` |
| Lượt xe vào/ra (lọc `status`, `direction`, `q`) / tổng hợp trong ngày | `GET /api/gate/events`, `GET /api/gate/summary` |
| Phiếu thu, xác nhận đã thu, thống kê doanh thu | `GET /api/fees`, `POST /api/fees/{id}/pay`, `GET /api/fees/summary` |
| Bảng giá theo đối tượng (sửa: chỉ admin) | `GET /api/fees/rates`, `PUT /api/fees/rates/{đối tượng}` |
| Bảng chỉ dẫn / gợi ý ô cho xe tiếp theo | `GET /api/guide/board`, `POST /api/guide/suggest` |

Ảnh kết quả (ô đỏ = có xe, ô xanh = trống, viền vàng = xe phát hiện) lưu trong `media/`, xem qua `/media/...`.

## Kiểm thử và đánh giá
| Lệnh | Kết quả |
|---|---|
| `python -m pytest -v` | Test tự động (CSDL riêng `tlu_smart_parking_test`) → `reports/pytest_result.txt` |
| `python tools/evaluate_model.py` | Precision, Recall, mAP của YOLOv8m → `reports/model_metrics.json`, biểu đồ trong `reports/model_val/` |
| `python tools/evaluate_slots.py` | Độ chính xác trạng thái ô, theo thời tiết → `reports/evaluation.json` |
| `python tools/evaluate_slots.py --compare` | So sánh COCO gốc với fine-tune, 3 ngưỡng → `reports/model_comparison.json` |
| `python tools/benchmark_inference.py` | Tốc độ PyTorch so với ONNX → `reports/benchmark.json` |
| `python tools/train_plates.py bien_so` rồi `ky_tu` | Huấn luyện 2 mô hình YOLOv8n nhận diện biển số (CPU, mỗi mô hình khoảng 2–3 giờ) → `runs/detect/bien_so_yolov8n`, `ky_tu_yolov8n` |
| `python tools/evaluate_plates.py` | Độ chính xác tìm biển số, đọc ký tự, toàn luồng ảnh cổng → `reports/plate_evaluation.json` |
| `python tools/ve_duong_di.py` | Vẽ sơ đồ đường đi trong bãi và đường đi mẫu lên ảnh camera → `docs/hinh/so_do_duong_di.png` |

(Dùng `D:\venvs\datn\Scripts\python.exe` thay cho `python`.) Báo cáo đầy đủ: **`docs/BaoCaoKiemThu.md`**.

## Kết quả chính
- YOLOv8m fine-tune trên PUCPR+ (tập test 25 ảnh, 3.920 xe): Precision 0,979; Recall 0,971; mAP@0.5 0,988; mAP@0.5:0.95 0,639.
- Trạng thái ô đỗ (25 ảnh × 315 ô): Accuracy 98,67%; F1 0,986; sai số đếm xe MAE 3,44 xe/ảnh.
- Mô hình COCO gốc chỉ đạt F1 0,048 (ngưỡng 0,35; Recall 2,5%) trên cùng dữ liệu, nên việc fine-tune là cần thiết.
- Tốc độ trên CPU i5-6300U: khoảng 0,86 giây/ảnh; một lần nhận diện đầy đủ qua API khoảng 1,3 giây; Dashboard phản hồi khoảng 115 ms.
- Nhận dạng biển số ở cổng vào/ra bằng hai YOLOv8n tự huấn luyện (tìm biển số mAP@0.5 0,989; đọc ký tự mAP@0.5 0,982); đọc đúng cả biển 16/17 ảnh ô tô và 77/80 ảnh xe máy dùng để đánh giá; khoảng 0,2 giây/ảnh trên CPU (`tools/evaluate_plates.py`).
- Thu phí theo đối tượng, lập phiếu thu ngay khi xe ra; điều hướng bằng Dijkstra trên sơ đồ 12 nút, tính đường đi tới cả 315 ô khoảng 7 ms; ô gần cổng nhất theo đường thẳng (I28) chỉ đứng thứ 7 theo đường đi.
- 45/45 ca kiểm thử tự động đạt (`reports/pytest_result.txt`).

## Tài liệu đồ án
| File | Nội dung |
|---|---|
| `docs/BaoCao_DATN_NguyenVanHoang.docx`, `.pdf` | Báo cáo đồ án (106 trang). Nội dung nguồn ở `docs/bao_cao/*.md`; dựng lại bằng `python tools/build_report.py` (cần Microsoft Word để cập nhật mục lục và xuất PDF; `--no-word` chỉ tạo file .docx) |
| `docs/Slide_BaoVe_TLU_Smart_Parking.pdf` | Slide bảo vệ, 28 trang, dùng được khi không có mạng |
| `docs/LoiThoai_ThuyetTrinh.md` | Lời thoại từng slide, khoảng 20 phút chưa tính demo |
| `docs/slides/` | Mã nguồn slide (HTML/CSS). Ảnh trong slide chỉ hiện trên bản trực tuyến: https://claude.ai/artifact/JPHrhHQn8SWDTywXsYpZoa |
| `docs/video/Demo_TLU_Smart_Parking.mp4`, `phu_de.srt` | Video demo khoảng 4 phút, không tiếng, có chú thích. Kịch bản và lời thuyết minh gợi ý: `docs/KichBanVideoDemo.md`; quay lại bằng `python tools/make_demo_video.py` |
| `docs/hinh/` | Hình trong báo cáo: sơ đồ (`tools/make_diagrams.py`), biểu đồ (`tools/make_charts.py`), ảnh giao diện (`tools/capture_ui.py`) |

## Cấu trúc thư mục
- `.vscode/` — cấu hình chạy, gỡ lỗi, kiểm thử bằng VS Code.
- `app/` — backend: `models.py` (12 bảng), `occupancy.py` (gán xe vào ô), `detector.py` (YOLOv8m + OpenCV), `services.py` (luồng camera → AI → CSDL, cảnh báo), `plate_reader.py` (2 mô hình YOLOv8n đọc biển số), `plate_text.py` (ghép ký tự thành biển số Việt Nam), `gate.py` (camera cổng: đối chiếu ô tô, lượt vào/ra, xe lạ), `fees.py` (bảng giá, tính phí, phiếu thu, doanh thu), `guide.py` (sơ đồ đường đi, Dijkstra, gợi ý và giữ chỗ, bảng chỉ dẫn), `auth.py` (đăng nhập), `main.py` (REST API), `seed.py` (dữ liệu ban đầu, ô tô mẫu, bảng giá mặc định).
- `web/` — giao diện: `login.html`, `app.html`, `assets/app.js`, `assets/app.css`, thư viện `vendor/`.
- `tests/` — kiểm thử tự động. `tools/` — sinh vị trí đỗ, đánh giá, đo hiệu năng, dựng báo cáo, hình và video demo.
- `docs/ERD.md` — thiết kế CSDL. `docs/BaoCaoKiemThu.md` — báo cáo kiểm thử. `reports/` — số liệu đánh giá.
- `data/slots_pucpr.json` — 315 vị trí đỗ sinh từ nhãn tập huấn luyện. `data/duong_di_pucpr.json` — sơ đồ đường đi trong bãi. `data/demo_cong/` — 17 ảnh camera cổng mẫu (chưa dùng khi huấn luyện) kèm đáp án `dap_an.csv`, nguồn `NGUON.txt`.
- `parking_api.py`, `run_yolo.py`, `web/dashboard*.html` — bản demo cũ, không còn dùng.
