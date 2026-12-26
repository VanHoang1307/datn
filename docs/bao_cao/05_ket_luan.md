# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. Kết quả đạt được

Đồ án đã hoàn thành mục tiêu xây dựng hệ thống TLU Smart Parking: một hệ thống quản lý và giám sát bãi đỗ ô tô ứng dụng mô hình YOLOv8m để tự động phát hiện ô tô và xác định trạng thái từng vị trí đỗ từ hình ảnh camera, kèm nhận dạng biển số tại cổng, thu phí gửi xe và điều hướng người lái tới chỗ trống. Các kết quả chính gồm:

- **Về mô hình nhận diện:** huấn luyện YOLOv8m bằng học chuyển giao trên bộ dữ liệu PUCPR+, đạt mAP@0.5 bằng 0,988 trên tập kiểm tra. Khi kết hợp với thuật toán gán ô đề xuất, hệ thống xác định đúng 98,67% trạng thái vị trí đỗ (F1 = 0,986), sai số đếm xe 3,44 xe/ảnh, ổn định trong điều kiện trời nắng, nhiều mây và mưa. So với mô hình gốc, F1 tăng từ 0,048 lên 0,986.
- **Về thuật toán:** đề xuất cách gán xe vào ô theo điểm chồng lấn tính trên diện tích ô, ưu tiên ô chứa tâm xe, mỗi xe chiếm tối đa một ô; công cụ tự sinh 315 vị trí đỗ từ dữ liệu lịch sử của camera cố định; cơ chế chống nhiễu bằng số khung hình xác nhận và cảnh báo có độ trễ.
- **Về hệ thống phần mềm:** xây dựng hoàn chỉnh máy chủ FastAPI, CSDL MySQL 12 bảng, giao diện web đáp ứng trên máy tính và điện thoại, có xác thực và phân quyền; hệ thống chạy được trên máy tính phổ thông không có GPU (khoảng 1,3 giây cho mỗi lần nhận diện) và không phụ thuộc Internet.
- **Về kiểm thử:** 45 ca kiểm thử tự động đều đạt; các công cụ đánh giá mô hình, đánh giá hệ thống và đo hiệu năng cho phép tái lập toàn bộ số liệu trong báo cáo.
- **Về nhận dạng biển số:** tự huấn luyện hai mô hình YOLOv8n trên dữ liệu biển số Việt Nam công khai, một mô hình tìm biển số (mAP@0.5 bằng 0,989) và một mô hình đọc ký tự (mAP@0.5 bằng 0,982); hệ thống đọc đúng cả biển 16/17 ảnh ô tô và 77/80 ảnh xe máy chưa dùng khi huấn luyện, khoảng 0,2 giây mỗi ảnh trên CPU. Trang Cổng vào/ra đối chiếu biển số với danh sách ô tô, ghi lượt vào/ra và cảnh báo xe lạ trên Dashboard.
- **Về thu phí và điều hướng:** phiếu thu được lập tự động khi xe ra theo bảng giá của năm đối tượng (giảng viên, cán bộ nhân viên miễn phí), có thời gian miễn phí ban đầu, làm tròn giờ vượt và trần mỗi ngày; nhân viên xác nhận thu tiền, quản trị viên sửa bảng giá, theo dõi doanh thu. Khi xe vào, hệ thống chọn ô trống gần cổng nhất theo đường đi thực tế trong bãi bằng thuật toán Dijkstra, giữ ô cho xe 10 phút, vẽ đường đi và chỉ đường bằng lời; bảng chỉ dẫn hiển thị số chỗ trống theo từng làn kèm hướng rẽ.

Bảng KL.1 đối chiếu các chức năng đề ra trong đề cương sửa đổi với kết quả thực hiện.

Table: Bảng KL.1. Đối chiếu chức năng trong đề cương và kết quả thực hiện {w=6,40,40,14}
| # | Chức năng trong đề cương | Cách thực hiện | Kết quả |
|---|---|---|---|
| 1 | Đăng nhập, quản lý tài khoản người dùng | Cookie phiên có chữ ký, PBKDF2; vai trò quản trị viên, nhân viên | Hoàn thành |
| 2 | Quản lý khu vực bãi đỗ | Trang Khu vực; ngưỡng cảnh báo riêng từng khu | Hoàn thành |
| 3 | Quản lý vị trí đỗ | Trang Vị trí đỗ; vùng ô dạng đa giác; công cụ tự sinh ô | Hoàn thành |
| 4 | Quản lý camera giám sát | Nguồn thư mục ảnh, video, RTSP, webcam | Hoàn thành |
| 5 | Tiếp nhận hình ảnh, video từ camera | Đọc khung hình theo loại nguồn; tải ảnh lên qua API | Hoàn thành |
| 6 | Phát hiện ô tô bằng YOLOv8m | Mô hình huấn luyện trên PUCPR+, mAP@0.5 = 0,988 | Hoàn thành |
| 7 | Xác định trạng thái từng vị trí đỗ | Thuật toán gán ô, Accuracy 98,67% | Hoàn thành |
| 8 | Hiển thị trạng thái theo thời gian thực | Vòng giám sát định kỳ; Dashboard tự làm mới 5 giây | Hoàn thành |
| 9 | Theo dõi số chỗ trống, đang sử dụng | Thẻ chỉ số và sơ đồ ô trên Dashboard | Hoàn thành |
| 10 | Quản lý thông tin ô tô | Trang Ô tô: thêm, sửa, xoá, tìm kiếm | Hoàn thành |
| 11 | Lưu lịch sử | Bảng lần nhận diện kèm ảnh, bảng sự kiện vị trí đỗ | Hoàn thành |
| 12 | Thống kê tình trạng sử dụng | Lấp đầy theo giờ, giờ cao điểm, số xe theo lần | Hoàn thành |
| 13 | Biểu đồ trên Dashboard | Chart.js: biểu đồ tròn, đường, cột | Hoàn thành |
| 14 | Cảnh báo khi bãi gần đầy hoặc đầy | Ba mức, có độ trễ, tự đóng; cảnh báo lỗi camera | Hoàn thành |
| 15 | Đánh giá độ chính xác của hệ thống | Công cụ đánh giá; bảng kết quả trên trang Thống kê | Hoàn thành |
| 16 | Nhận dạng biển số tại cổng vào/ra | Hai mô hình YOLOv8n tự huấn luyện; đối chiếu danh sách ô tô; ghi lượt vào/ra, cảnh báo xe lạ | Hoàn thành, thử nghiệm với ảnh mẫu |
| 17 | Thu phí gửi xe | Bảng giá theo đối tượng; phiếu thu tự động khi xe ra; xác nhận thu tiền; doanh thu | Hoàn thành, chưa kết nối thanh toán điện tử |
| 18 | Điều hướng người lái tới chỗ trống | Dijkstra trên sơ đồ đường đi; gợi ý, giữ chỗ, chỉ đường; bảng chỉ dẫn theo làn | Hoàn thành, hiển thị trên màn hình web |

## 2. Hạn chế

- Hệ thống mới được thử nghiệm trên dữ liệu của một camera (PUCPR+), chưa thử nghiệm với camera thực tế tại Trường Đại học Thủy lợi. Góc nhìn, độ cao camera và loại xe ở Việt Nam có thể khác, cần thu thập thêm dữ liệu để huấn luyện tiếp.
- Tập kiểm tra chính thức của PUCPR+ cũng được dùng làm tập kiểm định khi chọn trọng số tốt nhất, nên kết quả có thể lạc quan hơn một chút so với dữ liệu hoàn toàn mới. Bộ dữ liệu cũng chỉ có 125 ảnh.
- Vùng vị trí đỗ với camera mới phải được khai báo bằng toạ độ; chưa có công cụ vẽ vùng ô trực tiếp trên ảnh camera.
- Trên CPU, tốc độ khoảng 1 khung hình/giây; giám sát nhiều camera cùng lúc cần GPU hoặc tăng chu kỳ giám sát.
- Chức năng nhận dạng biển số mới được thử trên ảnh mẫu của bộ dữ liệu công khai, chưa thử với camera cổng thật. Hệ thống gợi ý ô cho từng xe nhưng chưa xác nhận được xe có đỗ đúng ô được gợi ý hay không.
- Thu phí mới ghi nhận việc thu tiền mặt, chưa kết nối thanh toán điện tử (QR, thẻ); số tiền phụ thuộc vào việc đọc đúng biển số cả lúc vào và lúc ra. Bảng giá mặc định chỉ để minh hoạ.
- Sơ đồ đường đi được khai báo thủ công cho một camera; khoảng cách đo bằng điểm ảnh, chịu ảnh hưởng của phối cảnh. Bảng chỉ dẫn là trang web, chưa điều khiển biển báo điện tử thật trong bãi. Hệ thống chưa hỗ trợ HTTPS (mới phù hợp dùng trong mạng nội bộ).

## 3. Hướng phát triển

- Lắp đặt thử nghiệm với camera thực tế tại bãi đỗ của Trường; thu thập, gán nhãn dữ liệu riêng và huấn luyện tiếp mô hình, đánh giá trên tập kiểm tra độc lập.
- Xây dựng công cụ vẽ vùng vị trí đỗ trực tiếp trên ảnh camera bằng chuột; tự động đề xuất vùng ô từ lịch sử nhận diện như công cụ đã làm với PUCPR+.
- Lắp camera cổng thật cho chức năng nhận diện biển số, đọc biển số trên luồng video (chọn khung hình rõ nhất của mỗi xe), bổ sung dữ liệu biển số chụp ở cổng của Trường để huấn luyện tiếp; đối chiếu ô được gợi ý với ô mà xe thực sự đỗ vào.
- Tăng tốc suy luận bằng GPU, OpenVINO hoặc lượng tử hoá mô hình; thử các mô hình mới hơn như YOLOv11.
- Kết nối thu phí với thanh toán điện tử (mã QR ngân hàng), hỗ trợ vé tháng cho cán bộ, sinh viên; xuất báo cáo doanh thu.
- Công cụ vẽ sơ đồ đường đi trên ảnh camera bằng chuột; quy đổi khoảng cách ra mét bằng phép biến đổi phối cảnh; điều hướng qua nhiều khu vực, nhiều camera; hiển thị bảng chỉ dẫn trên biển LED thật hoặc ứng dụng di động của người lái.
- Gửi cảnh báo qua email hoặc ứng dụng nhắn tin; triển khai với HTTPS.

# TÀI LIỆU THAM KHẢO

[1] J. Redmon, S. Divvala, R. Girshick, A. Farhadi, “You Only Look Once: Unified, Real-Time Object Detection,” in *Proc. IEEE Conference on Computer Vision and Pattern Recognition (CVPR)*, 2016, pp. 779–788.

[2] G. Jocher, A. Chaurasia, J. Qiu, “Ultralytics YOLOv8,” 2023. [Online]. Available: https://github.com/ultralytics/ultralytics

[3] Ultralytics, “YOLOv8 – Ultralytics YOLO Docs.” [Online]. Available: https://docs.ultralytics.com/models/yolov8

[4] P. R. L. de Almeida, L. S. Oliveira, A. S. Britto Jr., E. J. Silva Jr., A. L. Koerich, “PKLot – A robust dataset for parking lot classification,” *Expert Systems with Applications*, vol. 42, no. 11, pp. 4937–4949, 2015.

[5] M.-R. Hsieh, Y.-L. Lin, W. H. Hsu, “Drone-based Object Counting by Spatially Regularized Regional Proposal Network,” in *Proc. IEEE International Conference on Computer Vision (ICCV)*, 2017, pp. 4145–4153.

[6] G. Amato, F. Carrara, F. Falchi, C. Gennaro, C. Meghini, C. Vairo, “Deep learning for decentralized parking lot occupancy detection,” *Expert Systems with Applications*, vol. 72, pp. 327–334, 2017.

[7] T.-Y. Lin et al., “Microsoft COCO: Common Objects in Context,” in *Proc. European Conference on Computer Vision (ECCV)*, 2014, pp. 740–755.

[8] S. Ren, K. He, R. Girshick, J. Sun, “Faster R-CNN: Towards Real-Time Object Detection with Region Proposal Networks,” in *Advances in Neural Information Processing Systems (NeurIPS)*, 2015.

[9] “Smart Parking with Pixel-Wise ROI Selection for Vehicle Detection Using YOLOv8, YOLOv9, YOLOv10, and YOLOv11,” arXiv:2412.01983, 2024. [Online]. Available: https://arxiv.org/abs/2412.01983

[10] X. Li et al., “Generalized Focal Loss: Learning Qualified and Distributed Bounding Boxes for Dense Object Detection,” in *Advances in Neural Information Processing Systems (NeurIPS)*, 2020.

[11] Z. Zheng, P. Wang, W. Liu, J. Li, R. Ye, D. Ren, “Distance-IoU Loss: Faster and Better Learning for Bounding Box Regression,” in *Proc. AAAI Conference on Artificial Intelligence*, 2020, pp. 12993–13000.

[12] C. Feng, Y. Zhong, Y. Gao, M. R. Scott, W. Huang, “TOOD: Task-aligned One-stage Object Detection,” in *Proc. IEEE/CVF International Conference on Computer Vision (ICCV)*, 2021, pp. 3490–3499.

[13] S. J. Pan, Q. Yang, “A Survey on Transfer Learning,” *IEEE Transactions on Knowledge and Data Engineering*, vol. 22, no. 10, pp. 1345–1359, 2010.

[14] “Smart Parking System – Vehicle Detection and Parking Space Occupancy Detection using Computer Vision” (tài liệu tham khảo trong đề cương đồ án).

[15] PyTorch, “PyTorch Documentation.” [Online]. Available: https://docs.pytorch.org/

[16] OpenCV, “OpenCV Documentation.” [Online]. Available: https://docs.opencv.org/

[17] S. Ramírez, “FastAPI Documentation.” [Online]. Available: https://fastapi.tiangolo.com/

[18] SQLAlchemy, “SQLAlchemy 2.1 Documentation.” [Online]. Available: https://docs.sqlalchemy.org/

[19] Oracle, “MySQL 8.4 Reference Manual.” [Online]. Available: https://dev.mysql.com/doc/refman/8.4/en/

[20] Bootstrap, “Bootstrap Documentation.” [Online]. Available: https://getbootstrap.com/docs/

[21] Chart.js, “Chart.js Documentation.” [Online]. Available: https://www.chartjs.org/docs/

[22] K. Moriarty, B. Kaliski, A. Rusch, “PKCS #5: Password-Based Cryptography Specification Version 2.1,” RFC 8018, IETF, 2017.

[23] H. Krawczyk, M. Bellare, R. Canetti, “HMAC: Keyed-Hashing for Message Authentication,” RFC 2104, IETF, 1997.

[24] trungdinh22, “License-Plate-Recognition: bộ dữ liệu LP_detection và OCR biển số xe Việt Nam,” GitHub. [Online]. Available: https://github.com/trungdinh22/License-Plate-Recognition

[25] V. I. Levenshtein, “Binary codes capable of correcting deletions, insertions, and reversals,” *Soviet Physics Doklady*, vol. 10, no. 8, pp. 707–710, 1966.

[26] R. Laroca et al., “A Robust Real-Time Automatic License Plate Recognition Based on the YOLO Detector,” in *Proc. International Joint Conference on Neural Networks (IJCNN)*, 2018, pp. 1–10.

[27] E. W. Dijkstra, “A note on two problems in connexion with graphs,” *Numerische Mathematik*, vol. 1, pp. 269–271, 1959.

# PHỤ LỤC

## Phụ lục A. Hướng dẫn cài đặt và chạy hệ thống

**Yêu cầu:** máy Windows 10/11, Python 3.12 trở lên, MySQL 8 hoặc MariaDB (có thể dùng XAMPP), khoảng 3 GB dung lượng trống cho thư viện. Không bắt buộc có GPU.

**Bước 1. Tạo môi trường Python và cài thư viện** (chạy trong PowerShell tại thư mục đồ án):

```
py -3 -m venv D:\venvs\datn
D:\venvs\datn\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
D:\venvs\datn\Scripts\python.exe -m pip install -r requirements.txt
```

**Bước 2. Chạy bản demo:** nhấp đúp tệp `start_demo.bat`. Script tự bật MySQL của XAMPP (nếu chưa chạy), tạo CSDL `tlu_smart_parking` và dữ liệu mẫu, chạy máy chủ tại `http://127.0.0.1:8000` với chu kỳ giám sát 10 giây và mở trình duyệt. Lần chạy đầu tiên, mật khẩu tài khoản `admin` được sinh ngẫu nhiên và ghi vào tệp `data/admin_password.txt`; nên đổi mật khẩu sau khi đăng nhập.

**Dừng hệ thống:** nhấn `Ctrl+C` trong cửa sổ dòng lệnh, rồi dừng MySQL bằng lệnh `D:\xampp\mysql\bin\mysqladmin.exe -u root shutdown` trước khi tắt máy, tránh làm hỏng bảng hệ thống của MySQL.

**Chạy thủ công** (không dùng script):

```
D:\venvs\datn\Scripts\python.exe -m app.seed
$env:TLU_AUTO_DETECT_SECONDS = "10"
D:\venvs\datn\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

**Kiểm thử và đánh giá:**

```
D:\venvs\datn\Scripts\python.exe -m pytest -v
D:\venvs\datn\Scripts\python.exe tools\evaluate_model.py
D:\venvs\datn\Scripts\python.exe tools\evaluate_slots.py --compare
D:\venvs\datn\Scripts\python.exe tools\benchmark_inference.py
```

**Kết nối camera thật:** đăng nhập bằng tài khoản quản trị viên, vào trang Camera, thêm camera với loại nguồn `rtsp` và địa chỉ luồng, ví dụ `rtsp://user:matkhau@192.168.1.10:554/stream1`; sau đó khai báo các vị trí đỗ của camera ở trang Vị trí đỗ.

## Phụ lục B. Cấu trúc thư mục mã nguồn

```
DATN/
├── app/                  Máy chủ ứng dụng (FastAPI)
│   ├── main.py           API, middleware xác thực, vòng giám sát
│   ├── services.py       Nghiệp vụ nhận diện, sự kiện, cảnh báo
│   ├── detector.py       Mô-đun YOLOv8m
│   ├── occupancy.py      Thuật toán xác định trạng thái ô
│   ├── plate_reader.py   Hai mô hình YOLOv8n đọc biển số
│   ├── plate_text.py     Ghép ký tự thành biển số
│   ├── gate.py           Cổng vào/ra, đối chiếu ô tô, xe lạ
│   ├── fees.py           Bảng giá, tính phí, phiếu thu
│   ├── guide.py          Sơ đồ đường đi, Dijkstra, gợi ý chỗ
│   ├── models.py         12 lớp ORM
│   ├── auth.py           Băm mật khẩu, phiên đăng nhập
│   ├── config.py         Cấu hình
│   ├── database.py       Kết nối CSDL
│   └── seed.py           Khởi tạo CSDL và dữ liệu mẫu
├── web/                  Giao diện (HTML, CSS, JavaScript, vendor/)
├── data/                 slots_pucpr.json (315 vị trí đỗ), duong_di_pucpr.json (sơ đồ đường đi),
│                         demo_cong/ (ảnh camera cổng mẫu)
├── datasets/             Bộ dữ liệu PUCPR+ (gốc và định dạng YOLO)
├── runs/detect/          Kết quả huấn luyện, trọng số best.pt (YOLOv8m ô tô, 2 × YOLOv8n biển số)
├── media/                Ảnh kết quả nhận diện
├── tools/                Công cụ: sinh ô, đánh giá, đo hiệu năng, báo cáo
├── tests/                45 ca kiểm thử tự động
├── reports/              Kết quả đánh giá, kiểm thử
├── docs/                 Báo cáo, sơ đồ, hình ảnh
├── prepare_pucpr_yolo.py Chuyển nhãn PUCPR+ sang định dạng YOLO
├── requirements.txt      Danh sách thư viện
└── start_demo.bat        Khởi động bản demo
```
