<!--
Nội dung báo cáo đồ án, viết bằng Markdown rút gọn. Dựng file Word bằng:
    python tools/build_report.py
Các file NN_*.md được ghép theo thứ tự tên. Ảnh lấy từ docs/hinh/.
-->
[[COVER]]

# LỜI CAM ĐOAN

Em xin cam đoan đồ án tốt nghiệp “Xây dựng hệ thống TLU Smart Parking” là kết quả thực hiện của em dưới sự hướng dẫn của ThS. Nguyễn Văn Nam. Các số liệu, kết quả kiểm thử và đánh giá trình bày trong báo cáo được đo trực tiếp trên hệ thống đã xây dựng, trung thực và có thể kiểm chứng lại bằng các công cụ đi kèm mã nguồn. Bộ dữ liệu, thư viện và tài liệu tham khảo của tác giả khác đều được ghi rõ nguồn.

Trong quá trình thực hiện, em có sử dụng công cụ trợ lý trí tuệ nhân tạo để hỗ trợ lập trình và soạn thảo tài liệu; em đã kiểm tra, chạy thử toàn bộ nội dung và chịu trách nhiệm về kết quả của đồ án.

[[SIGN]]

# LỜI CẢM ƠN

Em xin chân thành cảm ơn ThS. Nguyễn Văn Nam, giảng viên hướng dẫn, đã định hướng đề tài, góp ý và theo sát em trong suốt quá trình thực hiện đồ án.

Em xin cảm ơn các thầy cô Khoa Công nghệ Thông tin, Trường Đại học Thủy lợi đã truyền đạt kiến thức nền tảng về phân tích thiết kế hệ thống thông tin, cơ sở dữ liệu, lập trình và trí tuệ nhân tạo trong những năm học vừa qua, giúp em có đủ hành trang để hoàn thành đề tài này.

Cuối cùng, em xin cảm ơn gia đình và bạn bè đã luôn động viên, tạo điều kiện để em tập trung học tập và nghiên cứu.

Do thời gian và kinh nghiệm còn hạn chế, đồ án không tránh khỏi thiếu sót. Em rất mong nhận được ý kiến đóng góp của các thầy cô để hoàn thiện hơn.

[[TOC]]

[[LIST_FIGURES]]

[[LIST_TABLES]]

# DANH MỤC TỪ VIẾT TẮT

Table: {w=20,40,40}
| Từ viết tắt | Tiếng Anh | Ý nghĩa |
|---|---|---|
| AI | Artificial Intelligence | Trí tuệ nhân tạo |
| ALPR | Automatic License Plate Recognition | Nhận dạng biển số tự động |
| API | Application Programming Interface | Giao diện lập trình ứng dụng |
| CNN | Convolutional Neural Network | Mạng nơ-ron tích chập |
| COCO | Common Objects in Context | Bộ dữ liệu ảnh 80 lớp đối tượng |
| CPU / GPU | Central / Graphics Processing Unit | Bộ xử lý trung tâm / đồ hoạ |
| CRUD | Create, Read, Update, Delete | Thêm, xem, sửa, xoá |
| CSDL | — | Cơ sở dữ liệu |
| ERD | Entity Relationship Diagram | Sơ đồ quan hệ thực thể |
| FN / FP | False Negative / False Positive | Bỏ sót / báo nhầm |
| HMAC | Hash-based Message Authentication Code | Mã xác thực thông điệp dựa trên hàm băm |
| IoU | Intersection over Union | Tỷ lệ giao trên hợp của hai vùng |
| JSON | JavaScript Object Notation | Định dạng trao đổi dữ liệu |
| MAE / RMSE | Mean Absolute Error / Root Mean Squared Error | Sai số tuyệt đối trung bình / sai số căn quân phương |
| mAP | mean Average Precision | Độ chính xác trung bình |
| NMS | Non-Maximum Suppression | Loại bỏ hộp trùng lặp |
| OCR | Optical Character Recognition | Nhận dạng ký tự quang học |
| ORM | Object Relational Mapping | Ánh xạ đối tượng – quan hệ |
| PBKDF2 | Password-Based Key Derivation Function 2 | Hàm dẫn xuất khoá từ mật khẩu |
| PGI | Parking Guidance and Information | Hệ thống chỉ dẫn chỗ đỗ |
| REST | Representational State Transfer | Kiểu kiến trúc dịch vụ web |
| ROI | Region of Interest | Vùng quan tâm (vùng ô đỗ trên ảnh) |
| RTSP | Real Time Streaming Protocol | Giao thức truyền luồng video thời gian thực |
| SPA | Single Page Application | Ứng dụng web một trang |
| TLU | Thuyloi University | Trường Đại học Thủy lợi |
| TP / TN | True Positive / True Negative | Dự đoán đúng có xe / đúng trống |
| YOLO | You Only Look Once | Họ mô hình phát hiện đối tượng một giai đoạn |

[[MAIN]]

# MỞ ĐẦU

## 1. Lý do chọn đề tài

Số lượng ô tô cá nhân tăng nhanh khiến nhu cầu đỗ xe tại các cơ quan, trường học ngày càng lớn. Ở một bãi đỗ có hàng trăm vị trí, người lái thường phải đi vòng nhiều lần mới tìm được chỗ trống, còn người quản lý chủ yếu dựa vào quan sát trực tiếp nên khó nắm được tình trạng bãi xe theo thời gian thực và không có số liệu để thống kê, lập kế hoạch. Tại cổng, việc ghi nhận xe ra vào, nhận biết xe lạ và thu phí gửi xe đều làm thủ công, vừa chậm vừa dễ sai sót.

Các giải pháp bãi đỗ thông minh dùng cảm biến đặt tại từng ô có độ chính xác cao nhưng chi phí tăng theo số lượng ô, cần thi công và bảo trì. Trong khi đó, camera giám sát đã phổ biến và một camera đặt trên cao có thể bao quát hàng trăm vị trí. Nhờ sự phát triển của học sâu, đặc biệt là các mô hình phát hiện đối tượng thời gian thực họ YOLO, việc tự động phát hiện ô tô từ hình ảnh camera để xác định chỗ trống đã trở nên khả thi với chi phí phần cứng thấp.

Xuất phát từ thực tế đó, em chọn đề tài **“Xây dựng hệ thống TLU Smart Parking”**: xây dựng hệ thống quản lý và giám sát bãi đỗ ô tô cho Trường Đại học Thủy lợi, ứng dụng mô hình YOLOv8m để phát hiện ô tô và xác định trạng thái từng vị trí đỗ từ hình ảnh camera; nhận dạng biển số ô tô tại cổng để tự động ghi lượt vào/ra và tính phí gửi xe; đồng thời điều hướng người lái tới chỗ trống gần nhất.

## 2. Mục tiêu của đề tài

- Phát triển hệ thống có khả năng tự động phát hiện ô tô và xác định trạng thái các vị trí đỗ (trống hoặc có xe) từ hình ảnh hoặc video camera.
- Huấn luyện và đánh giá mô hình YOLOv8m cho bài toán phát hiện ô tô trong bãi đỗ.
- Xây dựng các chức năng quản lý khu vực bãi đỗ, vị trí đỗ, camera giám sát, thông tin ô tô và tài khoản người dùng.
- Hiển thị trực quan số vị trí trống, số vị trí đang sử dụng và tình trạng tổng thể của bãi đỗ trên Dashboard; lưu lịch sử, thống kê và cảnh báo khi bãi gần đầy hoặc đã đầy.
- Nhận dạng biển số ô tô tại cổng vào/ra bằng hai mô hình YOLOv8n tự huấn luyện, đối chiếu với danh sách ô tô đã đăng ký và cảnh báo xe lạ.
- Tính phí gửi xe theo đối tượng khi xe ra (giảng viên, cán bộ nhân viên miễn phí; sinh viên, khách và xe lạ tính theo lượt và theo giờ), ghi nhận thu tiền và thống kê doanh thu.
- Điều hướng người lái tới chỗ trống: gợi ý vị trí trống gần cổng nhất cho xe vừa vào, vẽ đường đi trên sơ đồ bãi và hiển thị bảng chỉ dẫn số chỗ trống theo từng làn.
- Kiểm thử, đánh giá độ chính xác của mô hình và hiệu năng của toàn hệ thống; thiết kế để có thể mở rộng thêm khu vực, vị trí đỗ và camera.

## 3. Đối tượng và phạm vi nghiên cứu

**Đối tượng nghiên cứu:** bài toán phát hiện ô tô và xác định trạng thái vị trí đỗ từ ảnh camera cố định nhìn từ trên cao; mô hình phát hiện đối tượng YOLOv8m; bài toán nhận dạng biển số bằng mô hình YOLOv8n; bài toán tìm đường đi ngắn nhất trên đồ thị (thuật toán Dijkstra) phục vụ điều hướng; các công nghệ xây dựng ứng dụng web quản lý (FastAPI, MySQL, Bootstrap, Chart.js).

**Phạm vi:**

- Hệ thống chỉ nhận diện và quản lý **ô tô**; xe máy, xe tải và các loại phương tiện khác nằm ngoài phạm vi.
- Dữ liệu thử nghiệm là bộ dữ liệu công khai PUCPR+ (bãi đỗ ngoài trời, camera cố định), được dùng như một camera mô phỏng. Hệ thống được thiết kế để thay bằng camera thật (luồng RTSP, webcam, tệp video) chỉ bằng cấu hình, không phụ thuộc vào việc kết nối trực tiếp với hệ thống camera của Trường.
- Theo đề cương sửa đổi (ngày 20/12/2026), phạm vi đề tài gồm cả ba chức năng **nhận dạng biển số tại cổng, thu phí gửi xe và điều hướng người lái tới chỗ trống**. Nhận dạng biển số dùng hai mô hình YOLOv8n tự huấn luyện trên bộ dữ liệu biển số Việt Nam công khai, được thử nghiệm với ảnh mẫu tại cổng (mục 3.6). Phí được tính tự động khi xe ra theo bảng giá của từng đối tượng; hệ thống ghi nhận việc nhân viên đã thu tiền, không kết nối cổng thanh toán điện tử (mục 3.7). Điều hướng dựa trên sơ đồ đường đi khai báo trên ảnh camera của bãi thử nghiệm và được hiển thị trên màn hình web (bảng chỉ dẫn), không điều khiển biển báo điện tử thật (mục 3.8).

## 4. Phương pháp thực hiện

- **Nghiên cứu tài liệu:** tìm hiểu các hướng tiếp cận bãi đỗ thông minh, kiến trúc YOLOv8, các bộ dữ liệu bãi đỗ và tài liệu của các công nghệ sử dụng.
- **Phân tích, thiết kế hệ thống:** xác định yêu cầu, mô hình hoá bằng biểu đồ phân rã chức năng, use case, tuần tự, sơ đồ quan hệ thực thể.
- **Thực nghiệm:** huấn luyện YOLOv8m bằng học chuyển giao trên PUCPR+ và hai mô hình YOLOv8n nhận dạng biển số, đánh giá định lượng bằng Precision, Recall, F1, mAP, sai số đếm xe; so sánh với mô hình gốc và các ngưỡng tin cậy khác nhau.
- **Phát triển phần mềm theo kế hoạch 9 giai đoạn** của đề cương, kiểm thử tự động bằng pytest và kiểm thử chức năng trên giao diện.

## 5. Kết quả đạt được

Đồ án đã xây dựng hoàn chỉnh hệ thống TLU Smart Parking gồm máy chủ FastAPI, cơ sở dữ liệu MySQL 12 bảng, mô-đun nhận diện YOLOv8m, mô-đun nhận dạng biển số YOLOv8n và giao diện web quản trị. Mô hình YOLOv8m sau huấn luyện đạt mAP@0.5 bằng 0,988 trên tập kiểm tra; độ chính xác xác định trạng thái 315 vị trí đỗ đạt 98,67% (F1 = 0,986), sai số đếm xe trung bình 3,44 xe/ảnh. Toàn bộ 45 ca kiểm thử tự động đều đạt. Chức năng nhận dạng biển số ở cổng vào/ra dùng hai mô hình YOLOv8n tự huấn luyện, đọc đúng cả biển 16/17 ảnh ô tô và 77/80 ảnh xe máy dùng để đánh giá. Khi xe ra, hệ thống tự lập phiếu thu theo bảng giá của đối tượng; khi xe vào, hệ thống gợi ý ô trống gần cổng nhất kèm đường đi và cập nhật bảng chỉ dẫn số chỗ trống theo làn.

## 6. Bố cục báo cáo

Ngoài phần mở đầu, kết luận, tài liệu tham khảo và phụ lục, báo cáo gồm 4 chương:

- **Chương 1. Tổng quan và cơ sở lý thuyết:** bài toán bãi đỗ thông minh (kèm nhận dạng biển số, thu phí, điều hướng), bài toán phát hiện đối tượng, mô hình YOLOv8, bộ dữ liệu PUCPR+ và các công nghệ sử dụng.
- **Chương 2. Phân tích và thiết kế hệ thống:** yêu cầu, use case, kiến trúc, thiết kế xử lý (nhận diện, đọc biển số, tính phí, điều hướng), cơ sở dữ liệu, giao diện và API.
- **Chương 3. Xây dựng mô hình nhận diện và cài đặt hệ thống:** chuẩn bị dữ liệu, huấn luyện YOLOv8m, sinh vị trí đỗ, cài đặt backend, giao diện, các chức năng nhận dạng biển số, thu phí, điều hướng và đóng gói.
- **Chương 4. Kiểm thử và đánh giá:** kiểm thử chức năng, đánh giá độ chính xác của mô hình, hiệu năng, đánh giá nhận dạng biển số, thu phí, điều hướng và các lỗi đã khắc phục.
