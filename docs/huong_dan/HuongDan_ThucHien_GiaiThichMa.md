[[COVER]]

[[TOC]]

[[MAIN]]

# 1. TỔNG QUAN ĐỒ ÁN

## 1.1. Bài toán

Ở bãi đỗ ô tô của Trường Đại học Thủy Lợi, người lái xe phải đi vòng quanh bãi để tìm chỗ trống, còn người quản lý không biết bãi đang còn bao nhiêu chỗ, lúc nào đông nhất. Đồ án xây dựng hệ thống **TLU Smart Parking**: dùng camera quan sát bãi, mô hình học sâu tự phát hiện ô tô trong ảnh, từ đó biết trạng thái (có xe / trống) của từng vị trí đỗ, lưu lại lịch sử, thống kê và cảnh báo khi bãi gần đầy, hiển thị tất cả trên giao diện web.

Các yêu cầu chính theo đề cương (bản sửa đổi ngày 20/12/2026):

- Phát hiện ô tô trong ảnh camera bằng YOLOv8m, xác định trạng thái từng vị trí đỗ.
- Lưu lịch sử nhận diện, sự kiện thay đổi trạng thái của từng ô vào MySQL.
- Dashboard: số chỗ trống, tỷ lệ lấp đầy, ảnh kết quả, biểu đồ (Bootstrap, Chart.js).
- Cảnh báo bãi gần đầy, đầy, lỗi camera.
- Nhận dạng biển số ô tô ở cổng vào/ra, đối chiếu danh sách ô tô, cảnh báo xe lạ.
- Thu phí gửi xe theo đối tượng khi xe ra; nhân viên xác nhận đã thu; thống kê doanh thu.
- Điều hướng người lái tới chỗ trống gần cổng nhất; bảng chỉ dẫn số chỗ trống theo làn.
- Quản lý khu vực, camera, vị trí đỗ, ô tô, tài khoản; đăng nhập và phân quyền.
- Chạy được trên máy tính thông thường, không bắt buộc GPU.

## 1.2. Hướng tiếp cận

Có hai cách phổ biến để biết một ô đỗ có xe hay không:

1. **Phân loại từng ô:** cắt vùng ảnh của từng ô rồi đưa qua một mạng phân loại "có xe / trống". Mỗi khung hình phải chạy mô hình hàng trăm lần (315 ô là 315 lần).
2. **Phát hiện xe rồi gán vào ô:** chạy mô hình phát hiện đối tượng **một lần** cho cả khung hình để lấy hộp bao của mọi ô tô, sau đó dùng hình học đơn giản để biết mỗi xe nằm ở ô nào.

Đồ án chọn cách 2 vì: chỉ cần một lần suy luận cho cả bãi (quan trọng khi chạy trên CPU), tận dụng được YOLOv8 đã huấn luyện sẵn trên COCO, và kết quả phát hiện còn dùng được cho việc khác (đếm cả xe đỗ ngoài ô, vẽ ảnh kết quả). Phần "gán xe vào ô" tách thành một mô-đun thuần Python, kiểm thử và đánh giá độc lập với mô hình.

## 1.3. Công nghệ sử dụng

Table: Bảng 1.1. Công nghệ và lý do lựa chọn {w=24,30,46}
| Thành phần | Công nghệ | Lý do |
|---|---|---|
| Ngôn ngữ | Python 3.12+ (máy phát triển: 3.14) | Hệ sinh thái AI, web đầy đủ; một ngôn ngữ cho cả mô hình và máy chủ |
| Phát hiện ô tô | Ultralytics YOLOv8m, PyTorch bản CPU | Mô hình một giai đoạn, nhanh, chính xác; bản m cân bằng giữa tốc độ và độ chính xác; dễ huấn luyện lại |
| Xử lý ảnh | OpenCV | Đọc ảnh, video, RTSP, webcam; vẽ kết quả |
| Máy chủ web | FastAPI, Uvicorn | REST API nhanh, tự kiểm tra dữ liệu vào bằng Pydantic, tự sinh tài liệu /docs |
| Truy cập CSDL | SQLAlchemy 2, PyMySQL | ORM, tránh viết SQL thủ công, chống SQL injection |
| CSDL | MySQL / MariaDB (XAMPP) | Theo đề cương; phổ biến, dễ cài |
| Giao diện | HTML, JavaScript thuần, Bootstrap 5, Bootstrap Icons, Chart.js | Không cần bước build; thư viện đóng gói sẵn trong web/vendor nên chạy không cần Internet |
| Kiểm thử | pytest, TestClient của FastAPI (httpx) | Kiểm thử tự động cả thuật toán và API |
| Chạy, gỡ lỗi | Visual Studio Code, tiện ích Python | Cấu hình sẵn trong `.vscode/`: chạy máy chủ, gỡ lỗi từng bước, chạy kiểm thử (tài liệu Hướng dẫn chạy chương trình, mục 3.2) |

## 1.4. Kiến trúc hệ thống

![Hình 1.1. Kiến trúc tổng thể của hệ thống](../hinh/kien_truc_he_thong.png)

Hệ thống chia thành các lớp, mỗi lớp nằm trong một file mã nguồn riêng:

- **Nguồn ảnh:** camera mô phỏng từ thư mục ảnh, file video, luồng RTSP hoặc webcam (`services.next_frame`).
- **Mô-đun AI** (`app/detector.py`): nạp YOLOv8m, phát hiện ô tô, vẽ ảnh kết quả.
- **Thuật toán ô đỗ** (`app/occupancy.py`): gán xe vào ô, không phụ thuộc mô hình hay CSDL.
- **Nghiệp vụ** (`app/services.py`): ghép các bước trên, ghi lần nhận diện, sự kiện, cảnh báo.
- **Dữ liệu** (`app/models.py`, `app/database.py`): 12 bảng MySQL qua SQLAlchemy.
- **Cổng vào/ra** (`app/plate_reader.py`, `app/plate_text.py`, `app/gate.py`): đọc biển số ô tô ở cổng bằng hai mô hình YOLOv8n, đối chiếu danh sách ô tô, ghi lượt vào/ra (mục 15.1).
- **Thu phí** (`app/fees.py`): bảng giá theo đối tượng, lập phiếu thu khi xe ra, thống kê doanh thu (mục 15.2).
- **Điều hướng** (`app/guide.py`, `data/duong_di_pucpr.json`): Dijkstra trên sơ đồ đường đi, gợi ý và giữ ô trống gần cổng nhất, bảng chỉ dẫn (mục 15.3).
- **API và bảo mật** (`app/main.py`, `app/auth.py`): REST API, đăng nhập, phân quyền, vòng giám sát định kỳ.
- **Giao diện** (`web/`): trang đăng nhập và ứng dụng một trang (SPA) gọi API.

## 1.5. Cấu trúc thư mục

```
ĐATN/
├── .vscode/                  Cấu hình chạy, gỡ lỗi, kiểm thử bằng VS Code
├── app/                      Máy chủ ứng dụng (Python)
│   ├── config.py             Cấu hình đọc từ biến môi trường
│   ├── database.py           Kết nối MySQL (SQLAlchemy)
│   ├── models.py             12 bảng dữ liệu (ORM)
│   ├── occupancy.py          Thuật toán xác định trạng thái ô
│   ├── detector.py           Bọc YOLOv8m, vẽ ảnh kết quả
│   ├── services.py           Luồng nhận diện, sự kiện, cảnh báo
│   ├── plate_reader.py       Hai YOLOv8n tìm biển số, đọc ký tự
│   ├── plate_text.py         Ghép ký tự thành chuỗi biển số
│   ├── gate.py               Đối chiếu xe, ghi lượt vào/ra
│   ├── fees.py               Bảng giá, tính phí, phiếu thu, doanh thu
│   ├── guide.py              Dijkstra, gợi ý chỗ trống, bảng chỉ dẫn
│   ├── auth.py               Băm mật khẩu, phiên đăng nhập
│   ├── main.py               FastAPI: API, middleware, vòng giám sát
│   └── seed.py               Tạo CSDL và dữ liệu mẫu
├── web/                      Giao diện
│   ├── login.html, app.html  Trang đăng nhập, trang ứng dụng
│   ├── assets/app.js, .css   Mã JavaScript, CSS của ứng dụng
│   └── vendor/               Bootstrap, Bootstrap Icons, Chart.js
├── data/slots_pucpr.json     315 vị trí đỗ (toạ độ chuẩn hoá)
├── data/duong_di_pucpr.json  Sơ đồ đường đi trong bãi (điều hướng)
├── data/demo_cong/           Ảnh camera cổng mô phỏng
├── datasets/                 PUCPR+ gốc (devkit) và bản YOLO
├── runs/detect/pucpr_yolov8m Kết quả huấn luyện, weights/best.pt
├── runs/detect/bien_so_yolov8n, ky_tu_yolov8n   Hai mô hình biển số
├── tools/                    Sinh ô, đánh giá, đo tốc độ, tài liệu
├── tests/                    Kiểm thử tự động (pytest)
├── reports/                  Kết quả đánh giá, kiểm thử (JSON, TXT)
├── docs/                     Báo cáo, slide, video, hình, hướng dẫn
├── media/                    Ảnh kết quả nhận diện (tự sinh)
├── prepare_pucpr_yolo.py     Chuyển nhãn PUCPR+ sang YOLO
├── requirements.txt          Thư viện Python
└── start_demo.bat / .ps1     Khởi động bản demo
```

Một số file cũ từ giai đoạn thử nghiệm ban đầu vẫn còn trong thư mục nhưng hệ thống không dùng: `run_yolo.py`, `parking_api.py`, `web/dashboard*.html`.

# 2. QUÁ TRÌNH THỰC HIỆN

## 2.1. Chín giai đoạn theo đề cương

Table: Bảng 2.1. Các giai đoạn thực hiện và sản phẩm {w=6,15,44,35}
| # | Thời gian | Công việc | Sản phẩm |
|---|---|---|---|
| 1 | 01/10–07/10 | Xác định đề tài, phạm vi, mục tiêu, lập kế hoạch | Đề cương đồ án |
| 2 | 07/10–14/10 | Tìm hiểu YOLOv8m, YOLOv8n (biển số), OpenCV, FastAPI, MySQL; chốt công nghệ | Danh sách công nghệ, kiến trúc (mục 1.3, 1.4) |
| 3 | 14/10–24/10 | Phân tích yêu cầu, khảo sát bài toán quản lý, giám sát, thu phí, chỉ dẫn chỗ đỗ; đặc tả | Use case, luồng xử lý, danh sách chức năng (Chương 2 báo cáo) |
| 4 | 24/10–05/11 | Thiết kế CSDL, kiến trúc, giao diện | ERD 8 bảng (`docs/ERD.md`), sơ đồ thiết kế |
| 5 | 05/11–20/11 | Chuẩn bị dữ liệu, huấn luyện và đánh giá YOLOv8m, huấn luyện YOLOv8n nhận dạng biển số, giao diện cơ bản | `datasets/PUCPR+_YOLO`, `best.pt`, `data/slots_pucpr.json` |
| 6 | 20/11–05/12 | Backend FastAPI, MySQL, REST API, tích hợp YOLOv8m và OpenCV; cổng vào/ra, thu phí, điều hướng | Thư mục `app/`, luồng camera → AI → CSDL |
| 7 | 05/12–15/12 | Tích hợp, Dashboard, trang thu phí, bảng chỉ dẫn, đăng nhập, phân quyền, trang quản lý, demo | Thư mục `web/`, `start_demo.bat` |
| 8 | 15/12–25/12 | Kiểm thử, đánh giá độ chính xác YOLOv8m và nhận dạng biển số, sửa lỗi, tối ưu, đóng gói | `tests/`, `tools/evaluate_*.py`, `reports/`, `docs/BaoCaoKiemThu.md` |
| 9 | 25/12–31/12 | Viết báo cáo, slide, video demo | `docs/BaoCao_*.docx`, slide, video, tài liệu hướng dẫn |

## 2.2. Trình tự làm lại từ đầu

Nếu cần làm lại toàn bộ (hoặc áp dụng cho một bãi đỗ khác), trình tự là:

1. Cài môi trường (xem tài liệu Hướng dẫn cài đặt và chạy chương trình).
2. Chuẩn bị dữ liệu (Chương 3): chép bộ PUCPR+ gốc vào thư mục `datasets/`, chạy `prepare_pucpr_yolo.py` để có bộ dữ liệu định dạng YOLO.
3. Huấn luyện YOLOv8m từ trọng số COCO, được file trọng số `best.pt` (Chương 3).
4. Sinh danh sách vị trí đỗ bằng `generate_slots_pucpr.py`, được `slots_pucpr.json` (Chương 4).
5. Viết thuật toán gán ô và kiểm thử nó (Chương 5), rồi mô-đun nhận diện (Chương 6), luồng nghiệp vụ (Chương 7).
6. Thiết kế CSDL, viết `models.py`, `seed.py` (Chương 8); máy chủ API (Chương 9, 10); giao diện (Chương 11).
7. Viết kiểm thử tự động (Chương 12), đánh giá mô hình và hệ thống (Chương 13).
8. Dựng báo cáo, sơ đồ, biểu đồ, ảnh giao diện, video bằng các công cụ trong `tools/` (Chương 14).

# 3. DỮ LIỆU VÀ HUẤN LUYỆN MÔ HÌNH

## 3.1. Bộ dữ liệu PUCPR+

PUCPR+ là bộ ảnh của một bãi đỗ ngoài trời tại Brazil, chụp từ camera cố định trên tầng cao (trích từ bộ PKLot), mỗi ảnh có nhãn hộp bao của từng ô tô. Bộ dữ liệu gốc (devkit) nằm ở `datasets/datasets/PUCPR+_devkit/data`:

Table: Bảng 3.1. Cấu trúc bộ dữ liệu gốc {w=28,72}
| Thư mục | Nội dung |
|---|---|
| `Images/` | 125 ảnh JPG 1280 × 720; tên ảnh có điều kiện thời tiết, ví dụ `1063_Cloudy.jpg` (Sunny, Cloudy, Rainy) |
| `Annotations/` | Mỗi ảnh một file .txt, mỗi dòng một xe: `x_min y_min x_max y_max nhãn` (toạ độ điểm ảnh) |
| `ImageSets/` | `train.txt` (100 ảnh) và `test.txt` (25 ảnh): cách chia chính thức của bộ dữ liệu |

## 3.2. Chuyển nhãn sang định dạng YOLO (prepare_pucpr_yolo.py)

YOLO cần nhãn dạng `lớp cx cy w h`, trong đó tâm và kích thước hộp chia cho kích thước ảnh (giá trị 0..1). Với ảnh rộng W, cao H và hộp gốc (x_min, y_min, x_max, y_max):

$$ cx = (x_min + x_max) / 2W ;  cy = (y_min + y_max) / 2H | (3.1)

$$ w = (x_max − x_min) / W ;  h = (y_max − y_min) / H | (3.2)

Đoạn mã chính (rút gọn):

```
def convert_annotation(annotation_path, image_path):
    with Image.open(image_path) as image:
        image_width, image_height = image.size
    for line in annotation_path.read_text(...).splitlines():
        x_min, y_min, x_max, y_max = map(float, values[:4])
        # cắt hộp vào trong khung ảnh
        x_min = min(max(x_min, 0.0), float(image_width))
        ...
        if x_max <= x_min or y_max <= y_min:
            skipped_boxes += 1      # hộp suy biến, bỏ qua
            continue
        center_x = ((x_min + x_max) / 2) / image_width
        ...
        yolo_rows.append(f"0 {center_x:.6f} {center_y:.6f} "
                         f"{width:.6f} {height:.6f}")
```

Giải thích:

- Mọi đối tượng đều là ô tô nên lớp luôn là `0`; trường nhãn cuối dòng gốc chỉ được đọc để kiểm tra định dạng.
- Hộp vượt ra ngoài ảnh được cắt vào trong khung; hộp không có diện tích bị bỏ qua (YOLO không học được).
- `get_official_split` đọc `ImageSets/train.txt` và `test.txt` để giữ đúng cách chia chính thức: 100 ảnh huấn luyện, 25 ảnh kiểm tra (nếu không có thì tự chia ngẫu nhiên với hạt giống 42).
- Kết quả ghi vào thư mục `datasets/PUCPR+_YOLO`: ảnh trong `images/`, nhãn trong `labels/` (mỗi thư mục chia `train` và `val`), kèm file `data.yaml`. File nguồn không bị sửa.

File `data.yaml` khai báo cho Ultralytics biết dữ liệu ở đâu và có những lớp nào:

```
path: "G:/Drive của tôi/DATN/ĐATN/datasets/PUCPR+_YOLO"
train: images/train
val: images/val
names:
  0: car
```

Dòng `path` là đường dẫn tuyệt đối nên khi chuyển thư mục đồ án sang máy khác phải sửa dòng này (hoặc chạy lại `prepare_pucpr_yolo.py`).

## 3.3. Huấn luyện YOLOv8m

**Học chuyển giao:** thay vì huấn luyện từ đầu (cần hàng chục nghìn ảnh), mô hình được khởi tạo từ `yolov8m.pt` đã học trên COCO (80 lớp, có lớp "car"), rồi huấn luyện tiếp trên 100 ảnh PUCPR+ để thích nghi với góc nhìn từ trên cao và xe nhỏ, dày đặc. Lệnh tương đương (chạy tại thư mục đồ án):

```
yolo detect train model=yolov8m.pt data=datasets/PUCPR+_YOLO/data.yaml
     epochs=50 batch=4 imgsz=640 workers=0 name=pucpr_yolov8m
```

Hoặc trong Python:

```
from ultralytics import YOLO
model = YOLO("yolov8m.pt")
model.train(data="datasets/PUCPR+_YOLO/data.yaml", epochs=50,
            batch=4, imgsz=640, workers=0, name="pucpr_yolov8m")
```

Ultralytics lưu toàn bộ tham số thực tế vào file `args.yaml` trong thư mục kết quả huấn luyện. Các tham số quan trọng:

Table: Bảng 3.2. Tham số huấn luyện chính {w=26,20,54}
| Tham số | Giá trị | Ý nghĩa |
|---|---|---|
| model | yolov8m.pt | Trọng số COCO làm điểm xuất phát |
| epochs | 50 | Số lượt duyệt hết 100 ảnh huấn luyện |
| batch | 4 | Số ảnh mỗi bước cập nhật (nhỏ vì bộ nhớ hạn chế) |
| imgsz | 640 | Ảnh co về cạnh dài 640 điểm ảnh |
| optimizer | auto → AdamW | Ultralytics tự chọn khi số bước huấn luyện ít |
| mosaic, fliplr, hsv | 1,0; 0,5; mặc định | Tăng cường dữ liệu: ghép 4 ảnh, lật ngang, đổi màu sắc độ sáng |
| workers | 0 | Nạp dữ liệu trong tiến trình chính (tránh lỗi đa tiến trình trên Windows) |

![Hình 3.1. Quy trình chuẩn bị dữ liệu và huấn luyện](../hinh/quy_trinh_huan_luyen.png){w=15}

Huấn luyện 50 epoch mất khoảng 1,9 giờ. Sau mỗi epoch, Ultralytics đánh giá trên tập kiểm tra và ghi vào `results.csv`; trọng số tốt nhất theo chỉ số tổng hợp (0,1 × mAP@0.5 + 0,9 × mAP@0.5:0.95) được lưu thành `weights/best.pt` (khoảng 52 MB). Biểu đồ quá trình huấn luyện vẽ bằng `tools/make_charts.py`:

![Hình 3.2. Mất mát và chỉ số trong quá trình huấn luyện](../hinh/bieu_do_huan_luyen.png)

## 3.4. Kết quả mô hình

Đánh giá bằng `tools/evaluate_model.py` trên 25 ảnh kiểm tra: **Precision 0,979; Recall 0,971; mAP@0.5 0,988; mAP@0.5:0.95 0,639**. mAP@0.5 rất cao cho thấy mô hình gần như không bỏ sót và không báo nhầm xe; mAP@0.5:0.95 thấp hơn vì chỉ số này đòi hỏi hộp bao khớp rất sát mép xe, điều khó với xe nhỏ ở xa camera.

Lưu ý trung thực khi trình bày: tập 25 ảnh kiểm tra cũng là tập dùng để chọn `best.pt` trong lúc huấn luyện (do bộ dữ liệu nhỏ, không tách thêm tập validation), nên kết quả có thể lạc quan hơn một chút so với ảnh hoàn toàn mới.

# 4. SINH DANH SÁCH VỊ TRÍ ĐỖ TỰ ĐỘNG

## 4.1. Ý tưởng

Để biết ô nào có xe, hệ thống cần biết trước vùng của từng ô trên khung hình. Với bãi thật, người quản trị khai báo bằng tay (trang Vị trí đỗ). Với PUCPR+, khai báo tay hàng trăm ô rất tốn công, nên đồ án sinh tự động bằng script `generate_slots_pucpr.py` (thư mục `tools/`), dựa trên nhận xét: camera cố định, nên các xe đỗ cùng một chỗ ở những thời điểm khác nhau có hộp bao gần như trùng nhau. Gom các hộp trùng nhau qua nhiều ảnh thì mỗi cụm là một vị trí đỗ.

Chỉ dùng nhãn của **100 ảnh huấn luyện**; 25 ảnh kiểm tra được giữ lại để đánh giá khách quan.

## 4.2. Thuật toán

1. **Gom cụm:** duyệt mọi hộp xe trong 100 ảnh. Hộp được gộp vào cụm có tâm (hộp trung bình) trùng với nó nhiều nhất nếu IoU ≥ 0,5; nếu không, tạo cụm mới.
2. **Lọc cụm hiếm:** chỉ giữ cụm xuất hiện trong ít nhất 8% số ảnh (8 ảnh), loại xe đỗ tạm, xe đi ngang.
3. **Bỏ trùng lặp:** sắp cụm theo diện tích giảm dần, bỏ cụm chồng lên cụm đã giữ với IoU ≥ 0,3.
4. **Gom thành hàng:** do phối cảnh, các hàng ô bị nghiêng nên không cắt theo toạ độ y được. Mỗi ô được nối với ô láng giềng gần nhất bên phải (khoảng cách ngang nhỏ, lệch dọc ít); mỗi thành phần liên thông (dùng cấu trúc union-find) là một hàng. Nhóm dưới 4 ô được gộp vào hàng gần nhất.
5. **Đặt tên:** sắp các hàng từ trên xuống dưới, đặt chữ cái A, B, C..., trong hàng sắp từ trái sang phải: A01, A02..., L16.

Đoạn gom cụm (bước 1):

```
for image_id in train_ids:
    for box in read_boxes(DATA_DIR / "Annotations" / f"{image_id}.txt"):
        best, best_iou = None, IOU_MATCH            # IOU_MATCH = 0.5
        for c in clusters:
            center = [s / c["n"] for s in c["sum"]]  # hộp trung bình
            score = iou(box, center)
            if score >= best_iou:
                best, best_iou = c, score
        if best is None:
            clusters.append({"sum": list(box), "n": 1})
        else:
            best["sum"] = [s + b for s, b in zip(best["sum"], box)]
            best["n"] += 1
```

Mỗi cụm chỉ lưu tổng toạ độ và số hộp, nên tâm cụm luôn là trung bình cộng các hộp đã gộp. Kết quả: **315 vị trí đỗ trong 12 hàng (A đến L)**, ghi vào `data/slots_pucpr.json`:

```
{"source": "PUCPR+ train annotations", "frame_width": 1280,
 "frame_height": 720, "train_images": 100, "min_hits": 8,
 "slots": [{"code": "A01",
            "polygon": [[0.0123, 0.0456], [0.0567, 0.0456],
                        [0.0567, 0.1012], [0.0123, 0.1012]]}, ...]}
```

Toạ độ đa giác được chuẩn hoá theo kích thước khung hình (0..1) nên không phụ thuộc độ phân giải: cùng một danh sách ô dùng được cho ảnh 1280 × 720 hay 640 × 360 của cùng camera.

# 5. THUẬT TOÁN XÁC ĐỊNH TRẠNG THÁI Ô (app/occupancy.py)

## 5.1. Quy tắc gán xe vào ô

Đầu vào: danh sách ô (mã, đa giác chuẩn hoá) và danh sách xe (hộp bao điểm ảnh, độ tin cậy). Với ô s và xe c, gọi R(s) là hình chữ nhật bao đa giác của ô:

$$ overlap(s, c) = diện tích(R(s) ∩ box(c)) / diện tích(R(s)) | (5.1)

$$ score(s, c) = overlap(s, c) + [tâm(c) ∈ đa giác(s)] | (5.2)

trong đó [điều kiện] bằng 1 nếu điều kiện đúng, bằng 0 nếu sai. Quy tắc:

- Mỗi xe được gán cho **tối đa một ô**: ô có điểm cao nhất, và chỉ khi điểm ≥ ngưỡng θ = 0,3 (biến `TLU_SLOT_OVERLAP`).
- Cộng 1 điểm khi tâm xe nằm trong ô giúp ô chứa tâm xe luôn thắng các ô bên cạnh mà xe chỉ đè lên mép.
- Nếu hai xe cùng được gán vào một ô, giữ xe có độ tin cậy cao hơn.
- Ô có xe được gán là "có xe" (occupied), còn lại là "trống" (free).

![Hình 5.1. Minh hoạ gán xe vào ô: tâm xe quyết định ô được chọn](../hinh/minh_hoa_gan_o.png){w=14}

## 5.2. Mã nguồn

```
def compute_slot_status(slots, cars, width, height, threshold=0.3):
    rects = [polygon_to_rect(poly, width, height) for _, poly in slots]
    pixel_polys = [[(p[0] * width, p[1] * height) for p in poly]
                   for _, poly in slots]
    assigned = {}  # chỉ số ô -> (chỉ số xe, độ tin cậy)
    for car_index, (box, conf) in enumerate(cars):
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        best_slot, best_score = None, 0.0
        for slot_index, rect in enumerate(rects):
            score = overlap_ratio(rect, box)
            if point_in_polygon(cx, cy, pixel_polys[slot_index]):
                score += 1.0  # ưu tiên ô chứa tâm xe
            if score > best_score:
                best_slot, best_score = slot_index, score
        if best_slot is not None and best_score >= threshold:
            previous = assigned.get(best_slot)
            if previous is None or conf > previous[1]:
                assigned[best_slot] = (car_index, conf)
    return [SlotResult(code=code, occupied=i in assigned, ...)
            for i, (code, _) in enumerate(slots)]
```

Các hàm phụ trong cùng file:

- `polygon_to_rect`: đổi đa giác chuẩn hoá sang hình chữ nhật bao theo điểm ảnh (nhân x với chiều rộng, y với chiều cao, lấy min, max).
- `point_in_polygon`: thuật toán tia (ray casting): kẻ tia ngang từ điểm sang phải, đếm số lần cắt cạnh đa giác; số lẻ là điểm nằm trong. Dùng được cho mọi đa giác, kể cả ô bị nghiêng do phối cảnh.
- `overlap_ratio`: diện tích giao của hai hình chữ nhật chia cho diện tích ô. Chia cho diện tích **ô** (không phải IoU) vì xe thường to hơn ô trên ảnh; ta quan tâm ô bị che bao nhiêu phần.
- `SlotResult`: dataclass chứa mã ô, có xe hay không, độ tin cậy và chỉ số của xe được gán.

Độ phức tạp O(số xe × số ô), khoảng 300 × 315 phép tính nhỏ mỗi khung hình, mất vài mili giây, không đáng kể so với thời gian chạy mô hình. File này không import CSDL hay mô hình, nên `tests/test_occupancy.py` kiểm thử nó với dữ liệu tự tạo, và `tools/evaluate_slots.py` dùng lại nó để đánh giá.

![Hình 5.2. Lưu đồ xác định trạng thái ô](../hinh/luu_do_xac_dinh_o.png){w=12}

# 6. MÔ-ĐUN NHẬN DIỆN (app/detector.py)

## 6.1. Nạp mô hình một lần, dùng chung

```
_model = None
_lock = threading.Lock()

def get_model():
    global _model
    with _lock:
        if _model is None:
            from ultralytics import YOLO   # import chậm, chỉ nạp khi cần
            path = Path(config.MODEL_PATH)
            if not path.is_file():
                raise FileNotFoundError(...)
            _model = YOLO(str(path), task="detect")
    return _model
```

- Mô hình nạp **lười** (lazy) ở lần dùng đầu tiên rồi giữ trong biến toàn cục, vì nạp mất vài giây và tốn khoảng vài trăm MB bộ nhớ.
- `_lock` đảm bảo hai luồng (vòng giám sát và nút "Nhận diện ngay") không nạp hai lần, và suy luận chạy tuần tự: một mô hình PyTorch dùng chung không an toàn khi nhiều luồng gọi cùng lúc, và trên CPU chạy song song cũng không nhanh hơn.
- `warm_up()` được gọi khi máy chủ khởi động: nạp mô hình và chạy thử một ảnh đen 640 × 640, để lần nhận diện thật đầu tiên không bị chậm.

## 6.2. Đọc ảnh và phát hiện ô tô

```
def read_image(source):
    if isinstance(source, bytes):
        image = cv2.imdecode(np.frombuffer(source, np.uint8),
                             cv2.IMREAD_COLOR)
    else:
        # đọc được đường dẫn có dấu tiếng Việt trên Windows
        image = cv2.imdecode(np.fromfile(str(source), np.uint8),
                             cv2.IMREAD_COLOR)

def detect_cars(image):
    model = get_model()
    with _lock:
        start = time.perf_counter()
        result = model.predict(image, conf=config.DETECT_CONF,
                               imgsz=config.DETECT_IMGSZ,
                               classes=config.DETECT_CLASSES,
                               verbose=False)[0]
        elapsed_ms = (time.perf_counter() - start) * 1000
    cars = [(tuple(float(v) for v in box), float(conf))
            for box, conf in zip(result.boxes.xyxy.tolist(),
                                 result.boxes.conf.tolist())]
    return cars, elapsed_ms
```

- `cv2.imread` không đọc được đường dẫn chứa ký tự Unicode trên Windows (thư mục đồ án nằm trong "Drive của tôi/ĐATN"), nên đọc file thành mảng byte bằng `np.fromfile` rồi giải mã bằng `cv2.imdecode`. Ảnh tải lên (bytes) cũng đi qua cùng đường này.
- `conf=0.35`: bỏ các hộp có độ tin cậy dưới 0,35 (ngưỡng chọn qua đánh giá, Chương 13). `imgsz=640`: kích thước ảnh đưa vào mạng, giống lúc huấn luyện. `classes`: chỉ dùng khi thử mô hình COCO gốc (lọc lớp 2 là "car").
- Kết quả trả về: danh sách `((x1, y1, x2, y2), độ tin cậy)` theo điểm ảnh và thời gian suy luận tính bằng mili giây (lưu vào CSDL, hiện trên Dashboard).

## 6.3. Vẽ và lưu ảnh kết quả

`draw_result` tô mỗi ô một đa giác: đỏ nếu có xe, xanh lá nếu trống (OpenCV dùng thứ tự màu BGR, nên `(60, 60, 220)` là đỏ). Lớp tô được trộn với ảnh gốc theo tỷ lệ 25 : 75 (`cv2.addWeighted`) để vẫn nhìn thấy xe; viền ô và mã ô vẽ rõ nét; hộp xe phát hiện được vẽ viền vàng mảnh. `save_image` mã hoá JPEG chất lượng 85 bằng `cv2.imencode` rồi ghi bằng `tofile` (cùng lý do Unicode như trên).

# 7. LUỒNG NGHIỆP VỤ NHẬN DIỆN (app/services.py)

## 7.1. Tổng quan một lần nhận diện

![Hình 7.1. Biểu đồ tuần tự một lần nhận diện](../hinh/tuan_tu_nhan_dien.png)

Một lần nhận diện của một camera gồm các bước:

1. `next_frame(camera)` lấy khung hình kế tiếp từ nguồn của camera.
2. `process_frame` đọc ảnh, lấy danh sách ô đang sử dụng của camera.
3. Gọi `detector.detect_cars` để có danh sách xe.
4. Gọi `compute_slot_status` để có trạng thái từng ô.
5. Vẽ ảnh kết quả, lưu vào `media/camera_<id>/<thời gian>.jpg`.
6. Ghi một bản ghi `DetectionRun` (số xe, số ô có xe, trống, thời gian suy luận, danh sách hộp).
7. Với từng ô: nếu trạng thái đổi (và đã được xác nhận), ghi `SlotEvent` và cập nhật trạng thái hiện tại của ô.
8. Đóng cảnh báo lỗi camera (nếu có), cập nhật thông tin camera, cập nhật cảnh báo gần đầy, đầy.
9. Lưu giao dịch, dọn ảnh kết quả cũ.

## 7.2. Lấy khung hình: next_frame

```
if camera.source_type == "image":
    source = resolve_source(camera)
    if source.is_dir():
        files = sorted(p for p in source.iterdir()
                       if p.suffix.lower() in IMAGE_EXTENSIONS)
        index = _frame_cursor.get(camera.id, 0) % len(files)
        _frame_cursor[camera.id] = index + 1
        return files[index], files[index].name
    ...
cap = cv2.VideoCapture(target)     # video, rtsp, webcam
if camera.source_type == "video":
    position = _frame_cursor.get(camera.id, 0) % total
    cap.set(cv2.CAP_PROP_POS_FRAMES, position)
    _frame_cursor[camera.id] = position + fps * 5   # nhảy ~5 giây
ok, frame = cap.read()
```

- **Thư mục ảnh** (camera mô phỏng): lần lượt từng ảnh theo tên, lặp vòng. Vị trí đang phát lưu trong từ điển `_frame_cursor` (trong bộ nhớ, nên khởi động lại máy chủ thì phát lại từ ảnh đầu).
- **Video:** mỗi lần đọc một khung hình, sau đó nhảy khoảng 5 giây, mô phỏng camera chụp định kỳ.
- **RTSP, webcam:** mở kết nối, đọc khung hình hiện tại, đóng kết nối.
- Đường dẫn tương đối được tính từ thư mục đồ án (`resolve_source`). Không đọc được thì ném `FileNotFoundError` hoặc `ConnectionError`, nơi gọi sẽ đánh dấu camera lỗi.

## 7.3. Xử lý tuần tự theo camera

```
_camera_locks = defaultdict(threading.Lock)

def process_frame(db, camera, frame, source_name):
    with _camera_locks[camera.id]:
        db.commit()   # đọc được dữ liệu lần chạy trước vừa ghi
        return _process_frame(db, camera, frame, source_name)
```

Vòng giám sát và nút "Nhận diện ngay" có thể chạy cùng lúc cho cùng một camera. Nếu không khoá, hai lần chạy cùng so sánh với trạng thái ô cũ và ghi đè lên nhau, tạo sự kiện trùng hoặc sai. Khoá theo từng camera nên các camera khác nhau không chờ nhau ở bước này.

## 7.4. Ghi sự kiện và chống nhiễu

```
for slot, res in zip(slots, results):
    new_status = "occupied" if res.occupied else "free"
    if not _confirmed(slot, new_status):
        continue
    if slot.current_status != new_status:
        if slot.current_status != "unknown":
            db.add(SlotEvent(slot_id=slot.id, run_id=run.id,
                             event_type="occupied" if res.occupied
                                        else "freed", ...))
        slot.current_status = new_status
        slot.status_updated_at = now
```

- Chỉ ghi sự kiện khi trạng thái **thay đổi**, nên bảng `slot_events` là lịch sử xe vào, xe ra của từng ô, không phình to theo mỗi lần nhận diện.
- Lần đầu ô có trạng thái (từ "unknown") chỉ khởi tạo, không tính là sự kiện, tránh 315 sự kiện giả khi hệ thống mới chạy.
- `_confirmed` chống nhiễu: khi `TLU_SLOT_CONFIRM_FRAMES = N > 1`, ô chỉ đổi trạng thái khi trạng thái mới lặp lại N lần liên tiếp (đếm trong từ điển `_pending`). Với camera video, việc này loại bỏ sai lệch do một xe đi ngang qua hay một khung hình mô hình bỏ sót. Mặc định N = 1 vì camera mô phỏng phát các ảnh rời, cách nhau nhiều giờ.
- Số ô có xe, trống của lần chạy được tính **sau** khi cập nhật, nên luôn khớp với Dashboard.

## 7.5. Cảnh báo có độ trễ (hysteresis)

```
if occupied >= total:
    level = "full"
elif percent >= area.near_full_percent:
    level = "near_full"
elif (any(a.level in ("near_full", "full") for a in open_alerts)
      and percent >= area.near_full_percent - ALERT_HYSTERESIS_PERCENT):
    level = "near_full"   # trong vùng trễ: giữ nguyên cảnh báo
else:
    level = None
for alert in open_alerts:
    if alert.level != level:
        alert.resolved_at = datetime.now()     # đóng cảnh báo cũ
if level and not any(a.level == level for a in open_alerts):
    db.add(Alert(level=level, ...))           # mở cảnh báo mới
```

Nếu đóng cảnh báo ngay khi tỷ lệ xuống dưới ngưỡng, tỷ lệ dao động quanh 85% sẽ làm cảnh báo bật tắt liên tục. Với độ trễ 5%, cảnh báo "gần đầy" mở ở 85% nhưng chỉ đóng khi xuống dưới 80%. Khi bãi đầy, cảnh báo "đầy" thay cho "gần đầy"; có xe ra thì chuyển lại "gần đầy".

![Hình 7.2. Sơ đồ trạng thái cảnh báo](../hinh/trang_thai_canh_bao.png){w=14}

**Lỗi camera:** khi không lấy được khung hình, `mark_camera_error` đặt camera sang trạng thái `error` và mở một cảnh báo `camera_error` (không mở trùng nếu đã có). Lần xử lý thành công kế tiếp tự đóng cảnh báo đó và đặt camera về `active`.

**Dọn ảnh:** `prune_media` chỉ giữ 300 ảnh kết quả mới nhất mỗi camera (`TLU_MEDIA_KEEP`); ảnh cũ bị xoá khỏi đĩa, bản ghi lần nhận diện vẫn giữ nhưng không còn đường dẫn ảnh.

# 8. CƠ SỞ DỮ LIỆU (app/models.py, database.py, seed.py)

## 8.1. Mười hai bảng dữ liệu

![Hình 8.1. Sơ đồ thực thể liên kết (ERD)](../hinh/erd.png)

Table: Bảng 8.1. Các bảng và cột chính {w=20,30,50}
| Bảng | Vai trò | Cột chính |
|---|---|---|
| users | Tài khoản | username (duy nhất), password_hash, full_name, role (admin/staff), is_active, last_login_at |
| parking_areas | Khu vực bãi đỗ | code (duy nhất), name, description, near_full_percent |
| cameras | Camera | area_id, name, source_type (image/video/rtsp/webcam), source_url, status (active/inactive/error), frame_width, frame_height, last_frame_at |
| parking_slots | Vị trí đỗ | area_id, camera_id, code (duy nhất trong khu), polygon (JSON), is_active, current_status (unknown/free/occupied), status_updated_at |
| vehicles | Ô tô | plate_number (duy nhất), owner_name, owner_type (lecturer/staff/student/guest), phone, brand, color, note |
| detection_runs | Mỗi lần nhận diện | camera_id, captured_at, source_name, result_image, car_count, occupied_count, free_count, inference_ms, model_name, detections (JSON) |
| slot_events | Sự kiện đổi trạng thái ô | slot_id, run_id, event_type (occupied/freed), confidence, occurred_at |
| alerts | Cảnh báo | area_id, level (near_full/full/camera_error), message, occupancy_percent, created_at, resolved_at |
| gate_events | Lượt xe qua cổng | gate, direction (in/out), occurred_at, plate_number, plate_key, status (registered/stranger/unreadable), vehicle_id (SET NULL), plate_confidence, result_image, inference_ms, detections (JSON) |
| fee_rates | Bảng giá theo đối tượng | category (khoá chính: lecturer/staff/student/guest/stranger), is_free, base_hours, base_fee, extra_hour_fee, daily_cap (0: không trần), grace_minutes |
| parking_fees | Phiếu thu | exit_event_id (duy nhất, CASCADE), entry_event_id (SET NULL), plate_number, category, vehicle_id, entered_at, exited_at, minutes, amount, status (unpaid/paid/free), paid_at, collected_by, note |
| slot_suggestions | Gợi ý vị trí đỗ | gate_event_id (duy nhất, có thể rỗng), area_id, slot_id, plate_number, distance, route (JSON), steps (JSON), created_at (giữ chỗ 10 phút từ thời điểm này) |

Một số quyết định thiết kế:

- `polygon` và `detections` lưu dạng JSON: số đỉnh đa giác, số xe thay đổi, không cần bảng riêng.
- `current_status` lưu ngay trên ô để Dashboard đọc nhanh, không phải tính lại từ lịch sử.
- Cảnh báo có `resolved_at`: cảnh báo đang mở là cảnh báo có `resolved_at` rỗng; đóng cảnh báo không xoá mà ghi thời điểm, giữ lại lịch sử.
- Các cột hay lọc theo thời gian (`captured_at`, `occurred_at`, `created_at`) và khoá ngoại hay dùng được đánh chỉ mục (index).

![Hình 8.2. Các bảng thu phí và điều hướng cùng các bảng liên quan](../hinh/erd_thu_phi_dieu_huong.png)

## 8.2. Khai báo bằng SQLAlchemy 2

```
class ParkingSlot(Base):
    __tablename__ = "parking_slots"
    __table_args__ = (UniqueConstraint("area_id", "code"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    area_id: Mapped[int] = mapped_column(
        ForeignKey("parking_areas.id", ondelete="CASCADE"))
    camera_id: Mapped[int | None] = mapped_column(
        ForeignKey("cameras.id", ondelete="SET NULL"))
    code: Mapped[str] = mapped_column(String(20))
    polygon: Mapped[list] = mapped_column(JSON)
    ...
```

Cú pháp `Mapped[...]` của SQLAlchemy 2 vừa khai báo kiểu Python vừa khai báo cột; `Mapped[int | None]` nghĩa là cột cho phép NULL. Quy tắc xoá dây chuyền khai báo ở khoá ngoại:

Table: Bảng 8.2. Quy tắc khi xoá bản ghi cha {w=34,66}
| Xoá | Ảnh hưởng |
|---|---|
| Khu vực | Xoá theo camera, vị trí đỗ, cảnh báo, gợi ý vị trí của khu vực (CASCADE) |
| Camera | Xoá theo các lần nhận diện của camera (CASCADE); vị trí đỗ được giữ, bỏ gắn camera (SET NULL) |
| Vị trí đỗ | Xoá theo sự kiện và gợi ý của ô (CASCADE) |
| Lần nhận diện | Sự kiện vẫn giữ, bỏ liên kết lần nhận diện (SET NULL) |
| Ô tô | Lượt vào/ra và phiếu thu vẫn giữ, bỏ liên kết ô tô (SET NULL) |
| Lượt ra | Xoá theo phiếu thu của lượt đó (CASCADE) |
| Lượt vào | Phiếu thu vẫn giữ, bỏ liên kết lượt vào (SET NULL); xoá theo gợi ý vị trí của lượt (CASCADE) |
| Tài khoản | Phiếu đã thu vẫn giữ, bỏ người thu (SET NULL) |

Bài học khi làm: ban đầu quan hệ `ParkingArea.cameras`, `ParkingArea.slots` không khai báo cách xoá, nên khi xoá khu vực SQLAlchemy tự đặt `area_id = NULL` cho camera và ô (hành vi mặc định) trước khi xoá khu vực, vi phạm ràng buộc NOT NULL và gây lỗi 500. Cách sửa là khai báo `cascade="all, delete", passive_deletes=True` để SQLAlchemy giao việc xoá dây chuyền cho MySQL (`ON DELETE CASCADE`). Ca kiểm thử `test_area_and_slot_validation` kiểm tra lại tình huống này.

## 8.3. Kết nối CSDL (database.py)

```
engine = create_engine(DATABASE_URL, pool_pre_ping=True,
                       pool_recycle=3600)
SessionLocal = sessionmaker(bind=engine, autoflush=False,
                            expire_on_commit=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- `pool_pre_ping`: kiểm tra kết nối trước khi dùng, tránh lỗi "MySQL server has gone away" khi kết nối để lâu.
- `expire_on_commit=False`: đối tượng vẫn đọc được thuộc tính sau khi commit (cần khi trả kết quả về API).
- `get_db` là "dependency" của FastAPI: mỗi request được một phiên làm việc riêng và phiên luôn được đóng, kể cả khi có lỗi.

## 8.4. Dữ liệu mẫu (seed.py)

`python -m app.seed` làm các việc sau và **chạy lại nhiều lần vẫn an toàn** (chỉ thêm phần còn thiếu):

1. `create_database`: kết nối máy chủ MySQL không chỉ định CSDL, chạy `CREATE DATABASE IF NOT EXISTS ... CHARACTER SET utf8mb4` (utf8mb4 để lưu tiếng Việt).
2. `Base.metadata.create_all(engine)`: tạo 12 bảng nếu chưa có.
3. Nếu chưa có tài khoản nào: tạo `admin` với mật khẩu lấy từ `TLU_ADMIN_PASSWORD` hoặc sinh ngẫu nhiên (`secrets.token_urlsafe`), ghi vào `data/admin_password.txt`. Không có mật khẩu mặc định cố định trong mã nguồn.
4. Tạo khu vực `PUCPR` (ngưỡng gần đầy 85%), camera `CAM-A1` nguồn `datasets/PUCPR+_YOLO/images/val`.
5. Đọc `data/slots_pucpr.json`, thêm các ô chưa có (so theo mã ô).
6. Thêm 10 ô tô mẫu (chủ xe hư cấu) khớp ảnh camera cổng mô phỏng, nếu chưa có.
7. `ensure_rates`: thêm bảng giá mặc định của 5 đối tượng nếu chưa có.

# 9. MÁY CHỦ API (app/main.py)

## 9.1. Khởi động và vòng giám sát

```
async def monitor_loop():
    while True:
        await asyncio.to_thread(run_all_cameras)
        await asyncio.sleep(AUTO_DETECT_SECONDS)

def run_all_cameras():
    with SessionLocal() as db:
        for camera in db.scalars(select(Camera).where(
                Camera.status != "inactive")).all():
            try:
                frame, name = services.next_frame(camera)
                services.process_frame(db, camera, frame, name)
            except Exception as error:   # một camera lỗi không
                db.rollback()            # làm dừng cả vòng
                services.mark_camera_error(db, camera, error)

@asynccontextmanager
async def lifespan(_):
    if WARM_UP_MODEL:
        await asyncio.to_thread(services.detector.warm_up)
    task = (asyncio.create_task(monitor_loop())
            if AUTO_DETECT_SECONDS > 0 else None)
    yield
    if task:
        task.cancel()
```

- `lifespan` là cơ chế của FastAPI để chạy mã lúc khởi động (trước `yield`) và lúc tắt (sau `yield`).
- Vòng giám sát là một tác vụ nền asyncio. Việc nhận diện là tính toán nặng, đồng bộ, nên được đẩy sang luồng khác bằng `asyncio.to_thread`; nhờ vậy trong lúc YOLOv8m đang chạy (khoảng 1 giây), máy chủ vẫn trả lời các request khác của giao diện.
- Camera ở trạng thái `inactive` bị bỏ qua; camera `error` vẫn được thử lại mỗi vòng để tự phục hồi.

## 9.2. Middleware xác thực và phân quyền

```
PUBLIC_PATHS = {"/api/auth/login"}
ADMIN_WRITE_PREFIXES = ("/api/areas", "/api/cameras", "/api/slots",
                        "/api/vehicles", "/api/users")

@app.middleware("http")
async def auth_guard(request, call_next):
    path = request.url.path
    if ((path.startswith("/api/") or path.startswith("/media/"))
            and path not in PUBLIC_PATHS):
        user = await asyncio.to_thread(
            auth.user_from_token, request.cookies.get(auth.COOKIE_NAME))
        if user is None:
            return JSONResponse({"detail": "Chưa đăng nhập..."}, 401)
        is_write = request.method in ("POST", "PUT", "PATCH", "DELETE")
        if (is_write and path.startswith(ADMIN_WRITE_PREFIXES)
                and not path.endswith("/detect")
                and user.role != "admin"):
            return JSONResponse({"detail": "Chỉ dành cho QTV"}, 403)
        request.state.user = user
    return await call_next(request)
```

Middleware chạy trước **mọi** request, nên không endpoint nào bị quên kiểm tra đăng nhập. Quy tắc: mọi API và ảnh trong `/media` đều cần đăng nhập (trừ chính API đăng nhập); thao tác ghi vào các danh mục chỉ dành cho quản trị viên, riêng API nhận diện (`/detect`) nhân viên cũng được gọi. Người dùng hợp lệ được gắn vào `request.state.user` để endpoint dùng tiếp (ví dụ API đổi mật khẩu). Middleware còn đặt `Cache-Control: no-cache` cho trang và file tĩnh để trình duyệt luôn lấy giao diện mới sau khi cập nhật.

Hai trang HTML: `/` trả `app.html` nếu đã đăng nhập, ngược lại chuyển về `/login`; `/login` trả `login.html` (đã đăng nhập thì chuyển về `/`). Thư mục `web/` được phục vụ ở `/static`, ảnh kết quả ở `/media`.

## 9.3. CRUD dùng chung: register_crud

Bốn danh mục (khu vực, camera, vị trí đỗ, ô tô) có cùng năm thao tác: liệt kê, xem, thêm, sửa, xoá. Thay vì viết 20 hàm giống nhau, `register_crud` tạo chúng từ tham số:

```
def register_crud(path, model, schema_in, schema_out, tag):
    def list_items(db: Session = Depends(get_db)):
        return db.scalars(select(model).order_by(model.id)).all()
    def create_item(data: schema_in, db: Session = Depends(get_db)):
        item = model(**data.model_dump())
        db.add(item)
        commit_or_409(db)
        return item
    ...   # get_item, update_item, delete_item tương tự
    app.get(path, response_model=list[schema_out], tags=[tag])(list_items)
    app.post(path, response_model=schema_out, status_code=201,
             tags=[tag])(create_item)
    ...

register_crud("/api/areas", ParkingArea, AreaIn, AreaOut, "Khu vực bãi đỗ")
register_crud("/api/cameras", Camera, CameraIn, CameraOut, "Camera")
register_crud("/api/slots", ParkingSlot, SlotIn, SlotOut, "Vị trí đỗ")
register_crud("/api/vehicles", Vehicle, VehicleIn, VehicleOut, "Ô tô")
```

- **Schema Pydantic** `...In` mô tả dữ liệu được phép gửi lên kèm ràng buộc, ví dụ `near_full_percent: int = Field(80, ge=1, le=100)`, `polygon: list[list[float]] = Field(min_length=3)`, `owner_type` khớp mẫu `^(lecturer|staff|student|guest)$`. Dữ liệu sai bị FastAPI từ chối với mã 422 trước khi vào hàm.
- **Schema** `...Out` quyết định các trường trả về; `UserOut` không có `password_hash`, nên mã băm mật khẩu không bao giờ lộ ra API.
- `commit_or_409`: lỗi ràng buộc CSDL (trùng mã, trùng biển số, khoá ngoại không tồn tại) được đổi thành mã 409 với thông báo rõ ràng thay vì lỗi 500.
- Tài khoản (`/api/users`) viết riêng vì có quy tắc riêng: băm mật khẩu, bắt buộc mật khẩu khi tạo mới, không cho tự hạ quyền, tự khoá, tự xoá.

## 9.4. API nhận diện

```
@app.post("/api/cameras/{camera_id}/detect", response_model=RunOut)
def detect_camera(camera_id: int, file: UploadFile | None = File(None),
                  db: Session = Depends(get_db)):
    camera = get_or_404(db, Camera, camera_id)
    if file is not None:                       # ảnh tải lên
        frame = file.file.read(int(MAX_UPLOAD_MB * 1024 * 1024) + 1)
        if len(frame) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(413, "Ảnh vượt quá 15 MB")
        try:
            return services.process_frame(db, camera, frame, file.filename)
        except ValueError as error:            # không phải ảnh
            raise HTTPException(422, ...)
    try:                                       # lấy từ nguồn camera
        frame, name = services.next_frame(camera)
        return services.process_frame(db, camera, frame, name)
    except (FileNotFoundError, ConnectionError, ValueError) as error:
        db.rollback()
        services.mark_camera_error(db, camera, error)
        raise HTTPException(422, str(error))
```

Hàm được khai báo `def` (không phải `async def`) nên FastAPI tự chạy nó trong luồng phụ, không chặn máy chủ. Chỉ đọc tối đa 15 MB + 1 byte để biết file có vượt giới hạn hay không mà không đọc hết file lớn vào bộ nhớ. Ảnh tải lên bị lỗi là lỗi của người dùng nên không đánh dấu camera lỗi; ngược lại không lấy được khung hình từ nguồn thì camera bị đánh dấu lỗi.

## 9.5. Lịch sử, thống kê, Dashboard

Thống kê tỷ lệ lấp đầy theo giờ dùng hàm `DATE_FORMAT` của MySQL để gom các lần nhận diện theo giờ:

```
bucket = func.date_format(DetectionRun.captured_at, "%Y-%m-%d %H:00")
rows = db.execute(
    select(bucket.label("hour"),
           func.avg(DetectionRun.occupied_count).label("occupied"),
           func.avg(DetectionRun.occupied_count
                    + DetectionRun.free_count).label("total"),
           func.count().label("runs"))
    .join(Camera).where(Camera.area_id == area_id,
                        DetectionRun.captured_at >= since)
    .group_by(bucket).order_by(bucket)).all()
```

API `/api/dashboard` gom trong **một** lần gọi mọi thứ trang Tổng quan cần: khu vực, tổng số ô, số có xe, trống, tỷ lệ, trạng thái camera, lần nhận diện mới nhất (kèm đường dẫn ảnh), trạng thái 315 ô, 8 sự kiện gần nhất, cảnh báo đang mở. Giao diện chỉ cần gọi API này (cùng `/api/runs` cho biểu đồ) mỗi 5 giây.

Table: Bảng 9.1. Danh sách API {w=12,38,50}
| Phương thức | Đường dẫn | Chức năng |
|---|---|---|
| POST | /api/auth/login, /api/auth/logout | Đăng nhập (đặt cookie), đăng xuất |
| GET | /api/auth/me | Thông tin người đang đăng nhập |
| POST | /api/auth/password | Đổi mật khẩu |
| GET, POST, PUT, DELETE | /api/users[/{id}] | Quản lý tài khoản (chỉ quản trị viên) |
| GET, POST, PUT, DELETE | /api/areas, /api/cameras, /api/slots, /api/vehicles [/{id}] | Quản lý danh mục |
| POST | /api/cameras/{id}/detect | Nhận diện một khung hình (có thể kèm ảnh tải lên) |
| GET | /api/runs | Các lần nhận diện (lọc theo camera, khu vực) |
| GET | /api/events | Sự kiện đổi trạng thái ô |
| GET | /api/stats/occupancy | Tỷ lệ lấp đầy trung bình theo giờ |
| GET | /api/alerts | Cảnh báo (mặc định chỉ cảnh báo đang mở) |
| GET | /api/dashboard | Số liệu tổng hợp cho trang Tổng quan |
| GET | /api/evaluation | Kết quả đánh giá độ chính xác (đọc reports/evaluation.json) |
| POST | /api/gate/recognize | Đọc biển số một ảnh ở cổng, ghi lượt vào/ra; xe vào kèm ô gợi ý, xe ra kèm phiếu thu |
| GET | /api/gate/events, /api/gate/summary | Lượt vào/ra (lọc theo kết quả, hướng, biển số); tổng hợp trong ngày |
| GET | /api/fees, /api/fees/summary | Phiếu thu (lọc); tiền đã thu, chờ thu, doanh thu theo ngày, xe trong bãi |
| POST | /api/fees/{id}/pay | Xác nhận đã thu tiền một phiếu |
| GET, PUT | /api/fees/rates[/{đối tượng}] | Bảng giá; sửa chỉ quản trị viên |
| GET | /api/guide/board | Dữ liệu bảng chỉ dẫn: chỗ trống theo làn, ô gợi ý tiếp theo |
| POST | /api/guide/suggest | Gợi ý và giữ một ô cho xe tiếp theo |

# 10. BẢO MẬT (app/auth.py)

## 10.1. Lưu mật khẩu

```
PBKDF2_ROUNDS = 240_000

def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                 salt.encode(), PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt}${digest.hex()}"

def verify_password(password, stored):
    _, rounds, salt, expected = stored.split("$")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                 salt.encode(), int(rounds))
    return hmac.compare_digest(digest.hex(), expected)
```

- Không lưu mật khẩu gốc mà lưu kết quả băm PBKDF2-SHA256 lặp 240.000 lần: kẻ lấy được CSDL cũng rất khó dò ngược mật khẩu.
- Mỗi mật khẩu có **salt** ngẫu nhiên riêng, nên hai người cùng mật khẩu vẫn có mã băm khác nhau.
- Chuỗi lưu ghi cả số vòng lặp, sau này tăng số vòng mà mật khẩu cũ vẫn kiểm tra được.
- `hmac.compare_digest` so sánh trong thời gian không đổi, tránh tấn công đo thời gian.
- Chỉ dùng thư viện chuẩn của Python (`hashlib`, `hmac`, `secrets`).

## 10.2. Phiên đăng nhập

```
def _sign(payload, password_hash):
    return hmac.new(secret_key() + password_hash.encode(),
                    payload.encode(), hashlib.sha256).hexdigest()

def make_token(user):
    payload = f"{user.id}:{int(time.time()) + SESSION_HOURS * 3600}"
    raw = f"{payload}:{_sign(payload, user.password_hash)}"
    return base64.urlsafe_b64encode(raw.encode()).decode()
```

Token là chuỗi `mã người dùng : hạn dùng : chữ ký HMAC`, mã hoá base64, đặt trong cookie `tlu_session` với cờ `HttpOnly` (JavaScript không đọc được, giảm rủi ro bị đánh cắp qua XSS) và `SameSite=Lax` (hạn chế gửi kèm từ trang khác). `user_from_token` giải mã, kiểm tra hạn dùng, đọc người dùng từ CSDL, kiểm tra tài khoản còn hoạt động và chữ ký khớp.

Điểm đáng chú ý: khoá ký gồm khoá bí mật của hệ thống **cộng với mã băm mật khẩu hiện tại** của người dùng. Khi đổi mật khẩu, mã băm đổi nên mọi token cũ tự sai chữ ký, tức mọi phiên cũ bị đăng xuất mà không cần bảng lưu phiên. Khoá tài khoản (`is_active = false`) cũng làm phiên mất hiệu lực ngay. Khoá bí mật lấy từ `TLU_SECRET_KEY` hoặc tự sinh một lần vào `data/secret_key.txt`.

## 10.3. Các biện pháp khác

- **Chống dò mật khẩu:** mỗi tên đăng nhập sai quá 5 lần trong 5 phút bị từ chối (mã 429) đến hết 5 phút, tính từ lần sai đầu tiên trong cửa sổ. Bộ đếm `_failed_logins` nằm trong bộ nhớ.
- **Phân quyền** ở middleware (mục 9.2) và trong các API tài khoản.
- **Kiểm tra dữ liệu vào** bằng Pydantic (kiểu, độ dài, khoảng giá trị, mẫu ký tự).
- **SQL injection:** mọi truy vấn qua ORM, tham số được truyền riêng, không ghép chuỗi SQL.
- **XSS:** giao diện thoát ký tự đặc biệt bằng hàm `esc()` trước khi chèn dữ liệu vào HTML.
- **Ảnh kết quả** cũng cần đăng nhập mới xem được (`/media` đi qua middleware).

# 11. GIAO DIỆN WEB (web/)

## 11.1. Các file

Table: Bảng 11.1. File giao diện {w=28,72}
| File | Nội dung |
|---|---|
| `login.html` | Trang đăng nhập: form gọi `POST /api/auth/login`, thành công thì chuyển về `/` |
| `app.html` | Khung ứng dụng: thanh điều hướng, thanh trên (đồng hồ, người dùng), vùng nội dung `#view`, các hộp thoại (form thêm/sửa, xem ảnh, đổi mật khẩu) |
| `assets/app.js` | Toàn bộ logic: gọi API, vẽ các trang, biểu đồ, form (khoảng 1.100 dòng) |
| `assets/app.css` | Màu sắc, bố cục, sơ đồ ô, giao diện điện thoại |
| `vendor/` | Bootstrap 5, Bootstrap Icons, Chart.js (đóng gói sẵn, không cần CDN) |

## 11.2. Ứng dụng một trang (SPA) điều hướng bằng hash

```
const PAGES = {
  dashboard: ['Tổng quan', renderDashboard],
  history: ['Lịch sử', renderHistory],
  stats: ['Thống kê', renderStats],
  alerts: ['Cảnh báo', renderAlerts],
  areas: ['Khu vực bãi đỗ', (v) => renderCrud(v, 'areas')],
  ...
};
async function route() {
  clearInterval(state.timer);                       // dừng làm mới
  Object.values(state.charts).forEach((c) => c.destroy());
  const key = PAGES[location.hash.slice(1)]
    ? location.hash.slice(1) : 'dashboard';
  const [title, render] = PAGES[key];
  await render($('#view'));
}
window.addEventListener('hashchange', route);
```

Mỗi mục trên thanh điều hướng là một liên kết `#dashboard`, `#history`... Khi phần sau dấu `#` đổi, trình duyệt không tải lại trang mà phát sự kiện `hashchange`; hàm `route` xoá trang cũ (dừng bộ hẹn giờ, huỷ biểu đồ để không rò bộ nhớ) và gọi hàm vẽ trang mới. Máy chủ chỉ cần trả một file `app.html`.

## 11.3. Hàm gọi API

```
async function api(path, options = {}) {
  const opts = { ...options, headers: { ...(options.headers || {}) } };
  if (opts.body && !(opts.body instanceof FormData)) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(opts.body);
  }
  const response = await fetch(path, opts);
  if (response.status === 401) {
    location.href = '/login';            // hết phiên -> đăng nhập lại
    throw new Error('Phiên đăng nhập đã hết hạn');
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(errorText(data) || `Lỗi ${response.status}`);
  return data;
}
```

Mọi lời gọi API đi qua hàm này: tự đổi đối tượng sang JSON, cookie phiên được trình duyệt tự gửi kèm, hết phiên thì chuyển về trang đăng nhập, lỗi từ máy chủ (kể cả lỗi kiểm tra dữ liệu 422 của FastAPI) được đổi thành câu thông báo để hiện lên form hoặc thông báo nổi (toast).

## 11.4. Trang Tổng quan

`renderDashboard` dựng khung trang, tạo hai biểu đồ Chart.js (tròn và đường) rồi gọi `refreshDashboard` mỗi 5 giây. `refreshDashboard` gọi song song `/api/dashboard` và `/api/runs` bằng `Promise.all`, sau đó cập nhật số liệu, thanh tiến độ (đổi màu vàng, đỏ theo ngưỡng), ảnh kết quả (chỉ thay ảnh khi có ảnh mới, tránh nhấp nháy), sơ đồ ô và biểu đồ. Biểu đồ cập nhật bằng `chart.update('none')` (không hiệu ứng) để trang không giật mỗi lần làm mới. Sơ đồ ô nhóm ô theo hàng bằng cách bỏ phần số trong mã ô (`A12` → hàng `A`), mỗi ô là một ô vuông nhỏ tô màu theo trạng thái.

Nút "Nhận diện ngay" gọi `POST /api/cameras/{id}/detect` cho mọi camera đang hoạt động của khu vực rồi làm mới trang.

## 11.5. Trang quản lý sinh từ cấu hình

Năm trang quản lý không viết riêng mà mô tả bằng đối tượng cấu hình `RESOURCES`; ba hàm dùng chung `renderCrud`, `openForm`, `submitForm` đọc cấu hình để vẽ bảng, form và gửi dữ liệu:

```
vehicles: {
  title: 'Ô tô', endpoint: '/api/vehicles', noun: 'ô tô',
  columns: [['plate_number', 'Biển số'], ['owner_name', 'Chủ xe'],
            ['owner_type', 'Đối tượng', (v) => esc(OWNER_TYPES[v] ?? v)],
            ...],
  fields: [
    { name: 'plate_number', label: 'Biển số', required: true },
    { name: 'owner_type', label: 'Đối tượng', type: 'select',
      options: () => Object.entries(OWNER_TYPES), default: 'staff' },
    ...],
},
```

- `columns`: các cột của bảng, mỗi cột là tên trường, tiêu đề và hàm định dạng (tuỳ chọn).
- `fields`: các ô nhập của form, hỗ trợ kiểu chữ, số, chọn (select), hộp kiểm, đoạn văn, JSON (cho đa giác ô đỗ), mật khẩu.
- `renderCrud` tải dữ liệu, vẽ bảng, ô tìm kiếm lọc ngay trên trình duyệt, nút sửa, xoá (xoá có hộp xác nhận); `submitForm` gom giá trị form, kiểm tra trường bắt buộc, gửi `POST` (thêm) hoặc `PUT` (sửa).
- Thêm một danh mục mới chỉ cần thêm một mục vào `RESOURCES` và một dòng `register_crud` ở máy chủ.

Tài khoản nhân viên không thấy nút thêm, sửa, xoá và các phần tử có lớp `admin-only`; dù vậy, quyền thật sự được kiểm tra ở máy chủ (mục 9.2), giao diện chỉ ẩn bớt cho gọn.

## 11.6. Giao diện điện thoại

CSS dùng media query: khi màn hình hẹp hơn 960 px, thanh điều hướng ẩn sang trái và trượt ra khi bấm nút menu (`#menuToggle` bật tắt lớp `open`). Các thẻ số liệu và biểu đồ dùng lưới co giãn của Bootstrap nên tự xếp thành một cột trên điện thoại.

# 12. KIỂM THỬ TỰ ĐỘNG (tests/)

## 12.1. Cấu hình kiểm thử (conftest.py)

```
os.environ["TLU_DATABASE_URL"] = ".../tlu_smart_parking_test?..."
os.environ["TLU_MEDIA_DIR"] = tempfile.mkdtemp(prefix="tlu_test_media_")
os.environ["TLU_SECRET_KEY"] = secrets.token_hex(16)
os.environ["TLU_WARM_UP"] = "0"
os.environ["TLU_MEDIA_KEEP"] = "3"
from app import auth, main, seed      # import SAU khi đặt biến
```

- Biến môi trường phải đặt **trước** khi import `app`, vì `config.py` đọc biến lúc import. Nhờ vậy kiểm thử dùng CSDL riêng `tlu_smart_parking_test`, thư mục ảnh tạm, khoá bí mật và mật khẩu ngẫu nhiên, không đụng tới dữ liệu demo.
- Fixture `database` (phạm vi cả phiên) xoá và tạo lại các bảng, thêm tài khoản admin, staff, khu `TEST` với camera và 315 ô thật của PUCPR+.
- Fixture `anon`, `staff`, `admin` là các `TestClient` (khách chưa đăng nhập, nhân viên, quản trị viên) gọi API như trình duyệt, kèm cookie phiên.

## 12.2. Các nhóm ca kiểm thử

Table: Bảng 12.1. Nhóm kiểm thử {w=26,10,64}
| File | Số ca | Nội dung |
|---|---|---|
| test_occupancy.py | 8 | Thuật toán gán ô: đổi toạ độ, điểm trong đa giác, tỷ lệ chồng lấn, xe giữa hai ô, xe chạm mép, hai xe một ô |
| test_auth.py | 4 | Băm mật khẩu, token hợp lệ, token giả, token hết hạn, đổi mật khẩu làm token cũ mất hiệu lực |
| test_api.py | 10 | Đăng nhập, đăng xuất, giới hạn đăng nhập sai, phân quyền nhân viên, CRUD ô tô, kiểm tra dữ liệu khu vực và ô (kèm xoá khu vực), quy tắc tài khoản, đổi mật khẩu |
| test_plate_text.py | 6 | Ghép ký tự thành biển số: biển 1 dòng, 2 dòng, chụp nghiêng, hộp trùng, sửa nhầm chữ – số, định dạng |
| test_gate.py | 5 | Cổng vào/ra: xe đăng ký, khớp gần đúng, xe lạ, không đọc được, camera cổng mô phỏng, lỗi đầu vào, hai mô hình YOLOv8n thật |
| test_fees.py | 4 | Thu phí: công thức, phiếu thu khi xe ra, xác nhận đã thu, miễn phí, không có lượt vào, phân quyền bảng giá |
| test_guide.py | 3 | Điều hướng: Dijkstra và chỉ đường, giữ chỗ, bảng chỉ dẫn, gợi ý khi xe vào, bãi đầy |
| test_detection.py | 5 | Nhận diện thật bằng YOLOv8m: ảnh bãi kín rồi bãi trống (sự kiện, cảnh báo mở và đóng), ảnh tải lên sai định dạng hoặc quá lớn, camera lỗi và tự phục hồi, dọn ảnh cũ, độ trễ cảnh báo, xác nhận nhiều khung hình |

Ví dụ một ca kiểm thử:

```
def test_staff_can_read_but_not_modify(staff):
    assert staff.get("/api/slots").status_code == 200
    assert staff.delete("/api/slots/1").status_code == 403
    ...
```

Chạy riêng một file: `python -m pytest tests/test_auth.py -v`; một ca: thêm `-k tên_ca`. Ca mới là một hàm `test_...` trong `tests/`, nhận fixture làm tham số, kiểm tra bằng `assert`.

# 13. ĐÁNH GIÁ MÔ HÌNH VÀ HỆ THỐNG

## 13.1. Đánh giá mô hình (tools/evaluate_model.py)

Gọi `model.val()` của Ultralytics trên 25 ảnh kiểm tra với `conf=0.001`, `iou=0.6` (cấu hình chuẩn để tính mAP, xét cả hộp độ tin cậy thấp). Kết quả ghi vào `reports/model_metrics.json`, các biểu đồ PR, F1, ma trận nhầm lẫn chép vào `reports/model_val/`.

## 13.2. Đánh giá trạng thái ô (tools/evaluate_slots.py)

Ý tưởng: với mỗi ảnh kiểm tra, tính trạng thái 315 ô **hai lần** bằng cùng hàm `compute_slot_status`: một lần với hộp do YOLOv8m phát hiện, một lần với hộp nhãn gốc (coi là đáp án). So sánh hai kết quả theo từng ô:

```
expected = compute_slot_status(slots, truth, w, h, threshold)
predicted = compute_slot_status(slots, cars, w, h, threshold)
for e, p in zip(expected, predicted):
    c["TP" if p.occupied and e.occupied else
      "FP" if p.occupied else
      "FN" if e.occupied else "TN"] += 1
```

Với lớp "có xe" là lớp dương:

$$ Accuracy = (TP + TN) / (TP + TN + FP + FN) | (13.1)

$$ Precision = TP / (TP + FP) ;  Recall = TP / (TP + FN) | (13.2)

$$ F1 = 2 × Precision × Recall / (Precision + Recall) | (13.3)

Ngoài ra tính sai số đếm xe MAE (trung bình trị tuyệt đối của số xe phát hiện trừ số xe nhãn) và RMSE, chia kết quả theo thời tiết (lấy từ tên ảnh).

Table: Bảng 13.1. Kết quả trên 25 ảnh kiểm tra (7.875 lượt ô) {w=34,30,36}
| Chỉ số | Giá trị | Ghi chú |
|---|---|---|
| Accuracy trạng thái ô | 98,67% | TP 3.788; TN 3.982; FP 45; FN 60 |
| Precision / Recall / F1 | 0,988 / 0,984 / 0,986 | Lớp "có xe" |
| MAE / RMSE đếm xe | 3,44 / 4,74 xe | Bãi có tới khoảng 300 xe |
| Accuracy theo thời tiết | Mây 99,21%<br>Mưa 98,38%<br>Nắng 98,45% | 8 ảnh mây, 9 ảnh mưa, 8 ảnh nắng |

## 13.3. So sánh với mô hình chưa huấn luyện, chọn ngưỡng

`evaluate_slots.py --compare` chạy cả YOLOv8m COCO gốc (lọc lớp car) và mô hình đã huấn luyện ở ba ngưỡng tin cậy:

Table: Bảng 13.2. So sánh mô hình và ngưỡng tin cậy {w=34,12,18,14,22}
| Mô hình | Ngưỡng | Accuracy ô | F1 | MAE đếm xe |
|---|---|---|---|---|
| COCO gốc | 0,25 | 52,91% | 0,071 | 150,8 |
| COCO gốc | 0,35 | 52,34% | 0,048 | 152,8 |
| COCO gốc | 0,50 | 51,75% | 0,025 | 154,8 |
| Đã huấn luyện | 0,25 | 98,82% | 0,988 | 6,6 |
| Đã huấn luyện | 0,35 | 98,67% | 0,986 | 3,44 |
| Đã huấn luyện | 0,50 | 97,98% | 0,979 | 4,8 |

![Hình 13.1. So sánh mô hình COCO gốc và mô hình đã huấn luyện](../hinh/bieu_do_so_sanh_mo_hinh.png){w=14}

Mô hình COCO gốc gần như không nhận ra xe nhìn từ trên cao (Recall chỉ 2,5% ở ngưỡng 0,35), chứng minh việc huấn luyện lại là cần thiết. Với mô hình đã huấn luyện, ngưỡng 0,25 cho Accuracy cao hơn một chút nhưng đếm thừa xe nhiều (MAE 6,6); ngưỡng 0,35 cân bằng nhất (MAE thấp nhất, F1 gần như cao nhất) nên được chọn làm mặc định.

![Hình 13.2. Ảnh hưởng của ngưỡng tin cậy](../hinh/bieu_do_nguong_tin_cay.png){w=14}

## 13.4. Tốc độ (tools/benchmark_inference.py)

Đo trên Intel Core i5-6300U (không GPU), ảnh 640: PyTorch trung bình **862 ms** mỗi ảnh; bản ONNX Runtime chậm hơn (1.297 ms) trên CPU này nên hệ thống giữ PyTorch. Cả một lần nhận diện (đọc ảnh, suy luận, gán ô, vẽ, lưu ảnh, ghi CSDL) khoảng 1,3 giây, đủ cho chu kỳ giám sát 10 giây.

# 14. CÔNG CỤ LÀM TÀI LIỆU (tools/)

Mọi hình, bảng số liệu, báo cáo, slide, video của đồ án đều sinh bằng mã, chạy lại được khi dữ liệu thay đổi:

Table: Bảng 14.1. Các công cụ {w=37,63}
| Công cụ | Cách làm |
|---|---|
| `build_report.py` | Đọc các file markdown `docs/bao_cao/NN_*.md`, tự dựng file Word (định dạng OOXML) theo quy định trình bày: khổ A4, Times New Roman 13, lề 3-2 cm, bìa, mục lục, danh mục hình, bảng, công thức, khối mã, chú thích. Sau đó điều khiển Microsoft Word (COM) để cập nhật mục lục, số trang và xuất PDF |
| `build_guides.py` | Dùng lại `build_report.py` để dựng hai tài liệu hướng dẫn này từ `docs/huong_dan/*.md` |
| `gom_ban_giao.py` | Gom sản phẩm vào một thư mục bàn giao và nén mã nguồn thành file zip; tự kiểm tra không đưa file mật khẩu, khoá bí mật vào gói |
| `make_diagrams.py` | Vẽ sơ đồ use case, kiến trúc, ERD, tuần tự, trạng thái, lưu đồ bằng SVG (sửa được), rồi dùng Chrome không giao diện xuất PNG độ phân giải cao |
| `make_charts.py` | Vẽ biểu đồ huấn luyện, so sánh mô hình, ngưỡng bằng matplotlib từ `results.csv` và `reports/*.json` |
| `ve_duong_di.py` | Vẽ sơ đồ đường đi trong bãi (nút, cạnh, làn) và đường đi mẫu tới một ô lên ảnh camera bằng matplotlib |
| `cdp_browser.py` | Thư viện nhỏ điều khiển Chrome/Edge qua giao thức DevTools (CDP): mở trang, chạy JavaScript, chụp ảnh, quay màn hình |
| `capture_ui.py` | Đăng nhập vào hệ thống đang chạy và chụp ảnh từng màn hình cho báo cáo (`docs/hinh/giao_dien/`) |
| `make_demo_video.py` | Diễn kịch bản thao tác trên giao diện (di chuột, bấm, gõ), ghi lại bằng screencast của Chrome, thêm con trỏ, chú thích, màn hình mở đầu, kết thúc, xuất MP4 và phụ đề SRT |
| `nen_video.ps1` | Nén video MP4 về bitrate mong muốn bằng bộ mã hoá có sẵn của Windows (WinRT MediaTranscoder) |
| `evaluate_model.py`<br>`evaluate_slots.py`<br>`benchmark_inference.py` | Đánh giá, đo tốc độ (Chương 13) |
| `generate_slots_pucpr.py` | Sinh vị trí đỗ (Chương 4) |

Slide bảo vệ là một bộ slide HTML, mã nguồn trong thư mục `docs/slides/`, đã xuất ra PDF. Lời thuyết trình từng slide nằm trong file `LoiThoai_ThuyetTrinh.md` cùng thư mục `docs/`.

# 15. CỔNG VÀO/RA, THU PHÍ VÀ ĐIỀU HƯỚNG

## 15.1. Nhận dạng biển số ở cổng vào/ra

Đề cương sửa đổi (ngày 20/12/2026) đưa nhận dạng biển số, thu phí và điều hướng vào phạm vi đề tài. Luồng xử lý một ảnh ở cổng:

```
ảnh xe ở cổng → YOLOv8n tìm biển số → cắt vùng biển
  → YOLOv8n tìm ký tự → ghép chuỗi → đối chiếu bảng vehicles
  → ghi một dòng gate_events (+ ảnh kết quả)
  → xe vào: guide.suggest (mục 15.3)
  → xe ra:  fees.create_for_exit (mục 15.2)
```

**Dữ liệu và huấn luyện** (`tools/train_plates.py`): dữ liệu công khai của repo `trungdinh22/License-Plate-Recognition`, giải nén vào `TLU_PLATE_DATA` (mặc định `D:\datn_data\bien_so`). Bộ LP_detection có nhãn vùng biển số trên ảnh xe; bộ OCR có nhãn từng ký tự trên ảnh biển số, 30 lớp `123456789ABCDEFGHKLMNPSTUVXYZ0` (thứ tự lớp đã kiểm tra bằng cách vẽ nhãn lên ảnh). Vì huấn luyện trên CPU, công cụ chọn cố định một phần ảnh (ưu tiên ô tô, giữ một phần xe máy để có biển 2 dòng). Mô hình biển số: ảnh 320 px, 15 epoch, có lật ngang; mô hình ký tự: ảnh 256 px, 20 epoch, **không lật ngang** (lật làm đổi hình dạng chữ, số). Khởi tạo từ `yolov8n.pt`, kết quả ở `runs/detect/bien_so_yolov8n` và `runs/detect/ky_tu_yolov8n`.

**Đọc biển số** (`app/plate_reader.py`, hàm `read_plates`): nạp hai mô hình một lần, khoá dùng chung để suy luận tuần tự. Tìm tối đa 3 biển (ngưỡng `TLU_PLATE_CONF` = 0,4), nới vùng cắt 6% theo chiều ngang và 12% theo chiều dọc để không mất nét chữ sát viền, rồi tìm ký tự (ngưỡng `TLU_CHAR_CONF` = 0,35, NMS không phân lớp để hai lớp không cùng nằm một chỗ). Hàm `best` chọn biển để ghi lượt: ưu tiên chuỗi đúng định dạng, sau đó độ tin cậy cao nhất.

**Ghép ký tự** (`app/plate_text.py`, không phụ thuộc mô hình hay CSDL nên kiểm thử độc lập):

1. `remove_duplicates`: hai hộp chồng nhau (IoU ≥ 0,6) thì giữ ký tự tin cậy hơn.
2. `split_lines`: sắp theo tâm dọc; khoảng cách dọc lớn nhất giữa hai ký tự liền nhau lớn hơn nửa chiều cao ký tự thì là biển 2 dòng. Mỗi dòng đọc từ trái sang phải. Cách này không tách nhầm biển 1 dòng chụp nghiêng.
3. `correct`: sửa nhầm chữ/số theo vị trí trong biển Việt Nam: ký tự 1–2 (mã tỉnh) và từ ký tự 5 trở đi (số thứ tự) phải là số (D, O → 0; B → 8…), ký tự 3 (sê-ri) phải là chữ (8 → B, 0 → D…); ký tự 4 giữ nguyên vì có thể là chữ hoặc số.
4. `display`: định dạng `51G-290.34`, `29D1-635.16`; biểu thức `^(\d{2})([A-Z]{1,2}\d??)(\d{4,5})$` kiểm tra đúng định dạng (sê-ri lấy ngắn nhất để `51G29034` không bị tách thành sê-ri “G2”).

**Đối chiếu và ghi lượt** (`app/gate.py`):

- `find_vehicle`: so biển đã chuẩn hoá (bỏ gạch, chấm) với bảng `vehicles`. Không khớp chính xác thì chấp nhận xe **duy nhất** lệch đúng 1 ký tự (khoảng cách chỉnh sửa Levenshtein bằng 1), để xe của cán bộ không bị báo nhầm là xe lạ khi mô hình đọc sai một ký tự. Có từ hai xe cùng lệch 1 ký tự thì không đoán, coi là xe lạ.
- `process_gate`: trạng thái `registered` (đã đăng ký), `stranger` (xe lạ) hoặc `unreadable` (không thấy biển, hoặc chuỗi sai định dạng). Cột `plate_key` lưu biển số chuẩn hoá **của ô tô khớp được** (không phải chuỗi đọc được), để lượt vào và lượt ra của cùng một xe ghép đúng với nhau dù một lần đọc lệch 1 ký tự.
- `vehicles_inside`: xe đang trong bãi = các `plate_key` có lượt gần nhất là “vào”. `summary` đếm lượt trong ngày theo hướng, trạng thái, kèm xe lạ gần nhất.
- Camera cổng mô phỏng: `next_demo_frame` lần lượt lấy ảnh trong `data/demo_cong/` (17 ảnh val của LP_detection, không dùng khi huấn luyện; đáp án trong `dap_an.csv`).

**API và giao diện:** `POST /api/gate/recognize` (form `direction` = in/out, `file` tuỳ chọn: không gửi ảnh thì dùng camera mô phỏng; nhân viên bãi xe cũng được dùng), `GET /api/gate/events` (lọc `status`, `direction`, `q`), `GET /api/gate/summary`. Trang `#gate` trong `app.js` hiển thị ảnh kết quả có khung biển số, kết quả đối chiếu, nút “Đăng ký ô tô này” cho xe lạ (mở sẵn hộp thoại Thêm ô tô với biển số đã đọc) và danh sách lượt; Dashboard có thẻ Cổng vào/ra và dải cảnh báo xe lạ hiện trong 15 phút.

**Đánh giá** (`tools/evaluate_plates.py` → `reports/plate_evaluation.json`): mAP@0.5 của mô hình biển số 0,989, mô hình ký tự 0,982; toàn luồng đọc đúng cả biển 16/17 ảnh ô tô và 77/80 ảnh xe máy chưa dùng khi huấn luyện, khoảng 0,2 giây mỗi ảnh trên CPU. Đáp án lấy từ nhãn bộ OCR; 6 nhãn sai so với ảnh đã được sửa theo ảnh (danh sách trong `SUA_DAP_AN` của công cụ). Kiểm thử tự động: ca 28–38 trong `tests/test_plate_text.py`, `tests/test_gate.py`.

## 15.2. Thu phí gửi xe (app/fees.py)

Phiếu thu được lập ngay khi ghi một lượt ra, trong cùng giao dịch CSDL với lượt ra (`gate.process_gate` gọi `fees.create_for_exit` trước `commit`):

```
lượt ra (đọc được biển số)
  → đối tượng = owner_type của ô tô khớp được, xe lạ là "stranger"
  → find_entry: lượt gần nhất trước đó của cùng plate_key;
    nếu là lượt vào thì lấy giờ vào
  → minutes = số phút từ giờ vào tới giờ ra (không có lượt vào: None)
  → compute_fee(bảng giá của đối tượng, minutes)
  → ghi một dòng parking_fees
```

Hàm tính tiền là một hàm thuần, chỉ dùng số nguyên (đồng):

```
def compute_fee(rate, minutes):
    if rate.is_free:
        return 0
    if minutes is None:                 # không rõ giờ vào: tính một lượt
        return rate.base_fee
    if minutes <= rate.grace_minutes:   # ra trong vài phút đầu
        return 0
    extra_hours = max(0, ceil((minutes - rate.base_hours * 60) / 60))
    amount = rate.base_fee + extra_hours * rate.extra_hour_fee
    if rate.daily_cap > 0:              # trần cho mỗi 24 giờ
        days = max(1, ceil(minutes / (24 * 60)))
        amount = min(amount, rate.daily_cap * days)
    return amount
```

Các điểm cần lưu ý:

- **Bảng giá** (`fee_rates`) có một dòng cho mỗi đối tượng: `lecturer`, `staff`, `student`, `guest`, `stranger`. `ensure_rates` thêm các dòng còn thiếu từ `DEFAULT_RATES` (được gọi trong `seed.py` và khi tính phí), nên CSDL cũ nâng cấp lên vẫn chạy. Phiếu lưu lại `category` và số tiền tại thời điểm lập, nên sửa bảng giá không làm đổi phiếu cũ.
- **Trạng thái phiếu:** `unpaid` (chờ thu), `free` (0 đồng: đối tượng miễn phí hoặc ra trong thời gian miễn phí, có ghi chú), `paid` (đã thu, lưu `paid_at` và `collected_by`). `POST /api/fees/{id}/pay` chỉ nhận phiếu `unpaid`, phiếu khác trả 409, nên không thể thu hai lần.
- **Phân quyền:** nhân viên và quản trị viên đều xem phiếu, xác nhận đã thu; chỉ quản trị viên `PUT /api/fees/rates/{đối tượng}` (nhân viên nhận 403; đối tượng lạ 404; số âm 422 do schema Pydantic `Field(ge=0)`).
- **Thống kê** (`summary`): tiền đã thu, số phiếu đã thu hôm nay; tiền và số phiếu chờ thu; doanh thu từng ngày theo `paid_at` (ngày thu tiền, không phải ngày xe ra); danh sách xe đang trong bãi kèm `quote` (phí tạm tính nếu ra ngay). Dashboard đọc thêm `fee_today` từ `gate.summary`.
- **Giao diện** (`renderFees` trong app.js): bốn thẻ số liệu, bảng phiếu (lọc ngay trên trình duyệt), biểu đồ cột doanh thu, bảng giá (nút sửa dùng lại `openForm` với cấu hình `rates` trong `RESOURCES`), bảng xe trong bãi; tự làm mới mỗi 10 giây. Kết quả xe ra trên trang Cổng vào/ra có khối phiếu thu với nút **Đã thu** (`payFee`).

Ca kiểm thử: `tests/test_fees.py` (ca 39–42): công thức ở các mốc biên, luồng vào – ra – thu tiền qua API, đối tượng miễn phí, ra trong 10 phút đầu, ra không có lượt vào, không đọc được biển số, phân quyền sửa bảng giá. Thời gian gửi được tạo bằng cách lùi `occurred_at` của lượt vào trong CSDL kiểm thử.

## 15.3. Điều hướng tới chỗ trống (app/guide.py)

**Sơ đồ đường đi** (`data/duong_di_pucpr.json`): đồ thị vô hướng khai báo tay trên ảnh camera, toạ độ chuẩn hoá như vùng ô: nút `CONG` (cổng chính), `SC` (cuối lối vào), `S1`–`S5` trên đường trục bên phải, `W1`–`W5` ở đầu trái các làn; 11 cạnh có tên (`lối vào`, `đường trục bên phải`, `làn A–B–C`, `làn D–E`, `làn F–G`, `làn H–I`, `làn J–K–L`); `rows` gắn mỗi hàng ô với hai đầu làn phục vụ hàng đó. `tools/ve_duong_di.py` vẽ sơ đồ này lên ảnh để kiểm tra (Hình 2.9 của báo cáo).

**Tìm đường** (lớp `Router`):

```
Router(graph):
    trọng số cạnh = độ dài đoạn thẳng (điểm ảnh, khung 1280×720)
    _dijkstra(CONG) → cost[nút], prev[nút]    (heapq, chạy một lần)
route(mã ô, đa giác):
    c = tâm ô;  (a, b) = hai đầu làn của hàng ô
    f = chiếu c lên đoạn ab (kẹp trong đoạn)
    v = đầu làn trong {a, b} có cost[v] + |v f| nhỏ hơn
    độ dài = cost[v] + |v f| + |f c|
    đường đi = path_to(v) + [f, c]
```

Hàng ô không có trong `rows` được tính theo đường thẳng từ cổng, để hệ thống vẫn gợi ý được khi sơ đồ chưa khai báo đủ.

**Chỉ đường bằng lời** (`turn`, `directions`): đi dọc dãy điểm, mỗi khi tên cạnh đổi thì xét ba điểm p (trước), q (chỗ rẽ), r (sau). Tích có hướng `(q − p) × (r − q)` tính trên toạ độ điểm ảnh: góc lệch dưới 30° là “Đi thẳng”; vì trục y của ảnh hướng xuống nên tích dương là “Rẽ phải”, âm là “Rẽ trái”. Bước cuối xét tâm ô nằm bên nào của hướng đi trên làn: “Ô C20 ở bên trái (hàng C)”.

**Gợi ý và giữ chỗ** (`suggest`):

1. `held_slot_ids`: các ô đã được gợi ý trong `TLU_GUIDE_HOLD_MINUTES` phút gần nhất (mặc định 10), lấy từ bảng `slot_suggestions` theo `created_at`; không cần cột trạng thái riêng hay tác vụ dọn dẹp, giữ chỗ tự hết hạn theo thời gian.
2. `plan`: các ô `is_active`, `current_status = "free"` của khu vực cổng (`TLU_GUIDE_AREA`), trừ ô đang giữ, sắp theo (độ dài đường đi, mã ô).
3. Lấy ô đầu tiên, sinh các bước chỉ đường, ghi một dòng `slot_suggestions` (ô, biển số, độ dài, dãy điểm `route`, `steps`). Không còn ô: trả `None`, API trả 409.

`suggest` được gọi từ `gate.process_gate` cho mọi lượt vào (kể cả xe lạ, xe không đọc được biển số thì không có lượt nên không gợi ý) và từ `POST /api/guide/suggest` (nút trên bảng chỉ dẫn). Đường đi được tính lại mỗi lần (khoảng 7 ms cho 315 ô) nên luôn dùng trạng thái ô mới nhất do vòng giám sát cập nhật.

**Bảng chỉ dẫn** (`board`, `GET /api/guide/board`): với mỗi làn, đếm ô trống và ô đang giữ, độ dài và chuỗi hướng rẽ từ cổng tới đầu làn gần nhất, sắp làn từ gần tới xa; kèm ô gợi ý cho xe tiếp theo (chưa giữ chỗ), các gợi ý gần đây, các nút và cạnh của sơ đồ, ảnh kết quả nhận diện mới nhất để vẽ đường đi lên đó. Trang `#guide` (`renderGuide`, `drawBoard`) vẽ bảng nền tối, mũi tên theo `TURN_ICON`, đường đi bằng SVG đè lên ảnh camera mới nhất (`guideFrameHtml`), tự làm mới mỗi 5 giây; Dashboard tô xanh dương các ô có `held = true`.

Ca kiểm thử: `tests/test_guide.py` (ca 43–45): Dijkstra và chỉ đường trên đồ thị nhỏ tính tay; ba lần gợi ý liên tiếp cho ba ô khác nhau đúng thứ tự gần cổng, lần thứ tư 409; bảng chỉ dẫn đếm đúng theo làn; xe vào qua cổng được gợi ý ô gần nhất, bãi đầy vẫn ghi lượt vào nhưng không gợi ý.

# 16. MỞ RỘNG VÀ TUỲ BIẾN

## 16.1. Áp dụng cho bãi đỗ thật của trường

1. **Thu thập ảnh:** đặt camera cố định trên cao, chụp vài trăm ảnh ở nhiều thời điểm (sáng, chiều, mưa, bãi vắng, bãi đông).
2. **Gán nhãn:** vẽ hộp quanh từng ô tô bằng công cụ gán nhãn hỗ trợ định dạng YOLO (ví dụ LabelImg, CVAT, Roboflow), lớp duy nhất `car`.
3. **Tạo bộ dữ liệu** dạng `images/{train,val}`, `labels/{train,val}` và `data.yaml` như mục 3.2.
4. **Huấn luyện tiếp** từ `best.pt` hiện có (thay vì `yolov8m.pt`), vì mô hình đã quen bãi đỗ nhìn từ trên cao (lệnh ở cuối mục này).
5. **Đánh giá** bằng `model.val()`; đặt `TLU_MODEL_PATH` trỏ tới trọng số mới.
6. **Khai báo camera** (nguồn RTSP) và **vị trí đỗ** của camera trong giao diện; nếu có nhiều ảnh đã gán nhãn, có thể sửa `generate_slots_pucpr.py` để sinh ô tự động như Chương 4.
7. Đặt biến `TLU_SLOT_CONFIRM_FRAMES` bằng 2 hoặc 3 và chọn chu kỳ giám sát phù hợp.

Lệnh huấn luyện tiếp (bước 4), với `data.yaml` của bộ dữ liệu mới:

```
yolo detect train model=runs/detect/pucpr_yolov8m/weights/best.pt
     data=datasets/BaiTLU/data.yaml epochs=50 imgsz=640 batch=4
```

## 16.2. Các thay đổi thường gặp

Table: Bảng 16.1. Muốn thay đổi thì sửa ở đâu {w=34,66}
| Muốn | Sửa ở đâu |
|---|---|
| Đổi ngưỡng tin cậy, ngưỡng gán ô | Biến `TLU_DETECT_CONF`, `TLU_SLOT_OVERLAP` (không cần sửa mã) |
| Đổi ngưỡng cảnh báo gần đầy | Trang Khu vực bãi đỗ trên giao diện |
| Thêm cột cho một bảng | Thêm thuộc tính trong `app/models.py`, thêm trường vào schema `...In`/`...Out` trong `main.py`, thêm vào `columns`/`fields` trong `RESOURCES` (app.js). Bảng đã tồn tại thì phải thêm cột bằng lệnh `ALTER TABLE` vì `create_all` không sửa bảng cũ |
| Thêm danh mục mới | Lớp ORM mới, hai schema, một dòng `register_crud`, một mục `RESOURCES`, một mục `PAGES` và liên kết trên thanh điều hướng trong `app.html` |
| Thêm trang mới | Hàm `renderTenTrang(view)` trong app.js, thêm vào `PAGES` và thanh điều hướng |
| Dùng mô hình ONNX | Xuất `yolo export model=best.pt format=onnx`, đặt `TLU_MODEL_PATH` tới file .onnx |
| Gửi cảnh báo qua email, Telegram | Gọi dịch vụ gửi tin trong `update_alerts` (services.py) ngay khi tạo `Alert` mới |
| Đổi bảng giá gửi xe | Trang Thu phí (quản trị viên); giá mặc định khi tạo CSDL mới ở `DEFAULT_RATES` (fees.py) |
| Đổi thời gian giữ ô đã gợi ý | Biến `TLU_GUIDE_HOLD_MINUTES` |
| Điều hướng cho bãi khác | Khai báo sơ đồ đường đi JSON như `data/duong_di_pucpr.json`, đặt `TLU_GUIDE_GRAPH`, `TLU_GUIDE_AREA` |



# 17. HỎI ĐÁP KHI BẢO VỆ

Phần này gom các câu hỏi hội đồng hay hỏi với dạng đề tài này, kèm ý trả lời dựa trên đúng những gì đồ án đã làm.

**Vì sao dùng YOLOv8m mà không dùng bản n, s hay l, x?** Bản m cân bằng giữa độ chính xác và tốc độ. Xe trong PUCPR+ nhỏ, dày đặc nên bản n, s dễ bỏ sót; bản l, x chậm hơn nhiều trên CPU. Với m, một lần suy luận khoảng 0,86 giây trên laptop không GPU, đủ cho chu kỳ 10 giây.

**Vì sao không dùng thẳng mô hình COCO?** Đã thử: ở ngưỡng 0,35, mô hình COCO chỉ nhận ra khoảng 2,5% số xe trong ảnh nhìn từ trên cao (F1 0,048), vì COCO chủ yếu là ảnh chụp ngang. Sau huấn luyện trên 100 ảnh PUCPR+, F1 trạng thái ô đạt 0,986.

**Làm sao biết xe đỗ ở ô nào?** Mỗi ô là một đa giác trên khung hình. Xe được gán cho ô chứa tâm xe hoặc ô bị hộp xe che nhiều nhất (ít nhất 30% diện tích ô); mỗi xe một ô, mỗi ô giữ xe tin cậy nhất (Chương 5).

**Vị trí 315 ô lấy ở đâu?** Sinh tự động từ nhãn của 100 ảnh huấn luyện bằng gom cụm hộp xe theo IoU (Chương 4); không dùng ảnh kiểm tra nên đánh giá vẫn khách quan. Với bãi thật, quản trị viên khai báo trên giao diện.

**Độ chính xác 98,67% có đáng tin không?** Đây là độ chính xác trạng thái ô trên 25 ảnh kiểm tra không dùng để huấn luyện, so với trạng thái tính từ nhãn gốc. Hạn chế: 25 ảnh này cũng dùng để chọn `best.pt` khi huấn luyện, và chỉ có một góc camera, nên cần thêm dữ liệu từ bãi thật để khẳng định.

**Xe đi ngang qua, bị che một phần thì sao?** Với camera video có thể bật xác nhận nhiều khung hình (`TLU_SLOT_CONFIRM_FRAMES`): ô chỉ đổi trạng thái khi trạng thái mới lặp lại liên tiếp. Che khuất nặng (cây, xe lớn) vẫn là hạn chế của cách tiếp cận một camera.

**Hệ thống chịu tải thế nào khi có nhiều camera?** Mỗi lần nhận diện khoảng 1,3 giây trên CPU và các camera chạy lần lượt trong một vòng, nên một máy CPU phục vụ được vài camera với chu kỳ 10 giây. Nhiều camera hơn thì dùng GPU, tăng chu kỳ hoặc chạy nhiều máy nhận diện.

**Bảo mật đăng nhập ra sao?** Mật khẩu băm PBKDF2 có salt; phiên là token ký HMAC trong cookie HttpOnly, đổi mật khẩu thì mọi phiên cũ mất hiệu lực; giới hạn 5 lần sai trong 5 phút; phân quyền kiểm tra ở máy chủ cho mọi API (Chương 10).

**Tại sao cảnh báo không bật tắt liên tục khi bãi ở quanh ngưỡng?** Nhờ độ trễ 5%: mở ở 85%, chỉ đóng khi dưới 80% (mục 7.5).

**Kiểm thử những gì?** 45 ca kiểm thử tự động bằng pytest trên CSDL riêng: thuật toán gán ô, bảo mật, phân quyền, quản lý dữ liệu, nhận diện thật bằng YOLOv8m, cảnh báo, camera lỗi; 11 ca cho nhận dạng biển số (ghép ký tự, đối chiếu xe, lượt vào/ra, hai mô hình YOLOv8n thật); 4 ca thu phí và 3 ca điều hướng; cộng các công cụ đánh giá độ chính xác và tốc độ (Chương 12, 13).

**Biển số, thu phí, điều hướng có trong đề cương không?** Có, trong đề cương sửa đổi ngày 20/12/2026 (bản gốc ghi không bao gồm ba chức năng này). Biển số dùng hai mô hình YOLOv8n tự huấn luyện trên dữ liệu công khai (mục 15.1); thu phí và điều hướng dùng lại kết quả đọc biển số và trạng thái ô do camera bãi cập nhật (mục 15.2, 15.3).

**Phí được tính thế nào?** Theo bảng giá của đối tượng: giảng viên, cán bộ nhân viên miễn phí; sinh viên, khách, xe lạ trả giá lượt đầu cho vài giờ đầu, thêm tiền mỗi giờ vượt (làm tròn lên), có trần mỗi 24 giờ và miễn phí nếu ra trong 10 phút đầu. Thời gian gửi là hiệu giữa lượt ra và lượt vào gần nhất của cùng biển số; không thấy lượt vào thì tính một lượt và ghi chú. Bảng giá mặc định chỉ để minh hoạ, quản trị viên sửa trên giao diện.

**Vì sao dùng Dijkstra mà không lấy ô gần cổng nhất theo đường thẳng?** Xe phải chạy theo lối đi, không đi xuyên qua hàng xe. Trên sơ đồ bãi thử nghiệm, ô I28 gần cổng nhất theo đường thẳng (74 điểm ảnh) nhưng phải đi hết lối vào và đường trục mới tới, nên chỉ đứng thứ 7 theo đường đi. Đồ thị nhỏ (12 nút) nên Dijkstra tính tới cả 315 ô chỉ mất khoảng 7 ms.

**Hai xe vào liên tiếp có bị gợi ý cùng một ô không?** Không: ô đã gợi ý được giữ 10 phút, các lần gợi ý sau bỏ qua ô đó; khi camera thấy ô đã có xe thì ô không còn trống nữa.

**Đọc sai một ký tự thì sao?** Nếu biển đọc được lệch đúng 1 ký tự với duy nhất một ô tô đã đăng ký thì vẫn nhận là xe đó (ghi chú “khớp gần đúng”); lượt vào/ra lưu biển số của xe đã đăng ký nên vẫn ghép đúng lượt ra với lượt vào.

**Hạn chế và hướng phát triển?** Mới thử trên dữ liệu công khai một góc camera; nhận dạng biển số mới thử trên ảnh mẫu, chưa có camera cổng thật; chưa biết xe có đỗ đúng ô được gợi ý không; thu phí mới ghi nhận tiền mặt, chưa có thanh toán điện tử; sơ đồ đường đi khai báo tay, khoảng cách tính bằng điểm ảnh. Hướng tiếp: thu thập dữ liệu bãi TLU để huấn luyện thêm, đọc biển số trên video cổng thật, thanh toán QR và vé tháng, công cụ vẽ sơ đồ đường đi, bảng LED hoặc ứng dụng cho người lái, chạy trên GPU hoặc thiết bị biên.
