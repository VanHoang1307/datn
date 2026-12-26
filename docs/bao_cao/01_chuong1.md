# CHƯƠNG 1. TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT

## 1.1. Bài toán bãi đỗ xe thông minh

### 1.1.1. Khái niệm

Hệ thống bãi đỗ xe thông minh (smart parking) là hệ thống sử dụng thiết bị thu thập dữ liệu (cảm biến, camera) kết hợp phần mềm để tự động xác định vị trí còn trống, cung cấp thông tin cho người quản lý, người lái xe và lưu trữ dữ liệu phục vụ thống kê. Thành phần cốt lõi của mọi hệ thống bãi đỗ thông minh là khả năng **xác định trạng thái từng vị trí đỗ** (trống hay có xe) một cách tự động, liên tục và đủ tin cậy.

Đối với một bãi đỗ trong trường đại học, người sử dụng hệ thống chủ yếu là bộ phận quản lý bãi xe và nhân viên trông giữ xe. Họ cần biết nhanh bãi còn bao nhiêu chỗ, khu vực nào sắp đầy, xem lại diễn biến theo thời gian và được cảnh báo khi bãi gần hết chỗ để điều phối. Tại cổng, nhân viên cần biết xe nào vào, ra, xe nào lạ và thu phí đúng mức với các đối tượng phải trả phí; người lái cần được chỉ dẫn tới chỗ trống thay vì tự đi tìm.

### 1.1.2. Các hướng tiếp cận xác định chỗ trống

Có ba nhóm giải pháp chính để xác định tình trạng chỗ đỗ, được so sánh trong Bảng 1.1.

Table: Bảng 1.1. So sánh các hướng tiếp cận xác định chỗ trống {w=18,27,27,28}
| Hướng tiếp cận | Nguyên lý | Ưu điểm | Hạn chế |
|---|---|---|---|
| Cảm biến tại từng ô | Cảm biến siêu âm, từ trường hoặc hồng ngoại gắn ở mỗi vị trí | Chính xác cao, không phụ thuộc ánh sáng | Chi phí tăng theo số ô; cần thi công, cấp nguồn, bảo trì |
| Đếm xe ra/vào | Barrier, vòng từ hoặc camera tại cổng đếm số xe vào và ra | Rẻ, đơn giản | Chỉ biết tổng số chỗ trống, không biết vị trí; sai số tích luỹ |
| Camera và xử lý ảnh | Camera đặt trên cao quan sát cả bãi; thuật toán thị giác máy tính xác định trạng thái từng ô | Một camera bao quát hàng trăm ô; tận dụng camera sẵn có; có hình ảnh để kiểm chứng | Phụ thuộc góc quay, thời tiết, ánh sáng, che khuất; cần tài nguyên tính toán |

Trong hướng dùng camera, có hai cách tổ chức thuật toán:

- **Phân loại từng ô:** cắt vùng ảnh của mỗi vị trí đỗ rồi dùng bộ phân loại (thường là mạng nơ-ron tích chập) để quyết định ô đó trống hay có xe. Các bộ dữ liệu PKLot [4] và CNRPark-EXT [6] được xây dựng cho cách tiếp cận này.
- **Phát hiện đối tượng trên toàn ảnh:** dùng mô hình phát hiện đối tượng tìm tất cả ô tô trong khung hình, sau đó đối chiếu vị trí từng xe với vùng của các ô đỗ (ROI) đã khai báo trước để suy ra trạng thái ô.

Đồ án chọn cách **phát hiện đối tượng rồi đối chiếu với vùng ô**, vì: (1) cùng một lần suy luận vừa đếm được số xe vừa xác định được trạng thái mọi ô; (2) xử lý được trường hợp xe đỗ lệch, đè vạch, vì mỗi xe được gán cho ô phù hợp nhất thay vì chỉ nhìn vùng ảnh cục bộ; (3) mô hình phát hiện không gắn với một bãi cụ thể, khi lắp camera mới chỉ cần khai báo lại vùng ô; (4) hộp bao quanh xe hiển thị trực tiếp trên ảnh kết quả, giúp người quản lý dễ kiểm chứng.

### 1.1.3. Một số nghiên cứu liên quan

Bộ dữ liệu PKLot [4] gồm hơn 12 nghìn ảnh của hai bãi đỗ tại Brazil, chụp từ ba góc camera trong các điều kiện nắng, mây và mưa, với trạng thái từng ô được gán nhãn; nhóm tác giả dùng các đặc trưng kết cấu ảnh kết hợp bộ phân loại SVM để xác định trạng thái ô. Amato và cộng sự [6] đề xuất dùng mạng CNN gọn nhẹ chạy trực tiếp trên camera thông minh để phân loại từng ô. Hsieh và cộng sự [5] bổ sung nhãn hộp bao cho từng ô tô trên một phần ảnh của PKLot, tạo thành bộ dữ liệu PUCPR+ phục vụ bài toán phát hiện và đếm xe. Gần đây, nhiều nghiên cứu áp dụng trực tiếp các phiên bản YOLO (từ YOLOv8 tới YOLOv11) để phát hiện xe trong bãi đỗ, kết hợp với việc chọn vùng ô đỗ trên ảnh để suy ra trạng thái từng ô [9], [14]. Các kết quả này cho thấy hướng tiếp cận phát hiện đối tượng bằng YOLO kết hợp vùng ô là phù hợp với bài toán của đồ án.

### 1.1.4. Nhận dạng biển số tự động

Nhận dạng biển số tự động (Automatic License Plate Recognition – ALPR) gồm ba bước: phát hiện vùng biển số trên ảnh, tách các ký tự trên biển và nhận dạng từng ký tự. Cách làm truyền thống dùng xử lý ảnh (tìm cạnh, nhị phân hoá, phân tích thành phần liên thông) để tách ký tự rồi dùng bộ phân loại hoặc thư viện OCR để đọc; cách này nhạy với ánh sáng, góc chụp và biển bẩn. Các hệ thống dùng học sâu thường giải hai bước sau bằng một mô hình phát hiện đối tượng: mỗi ký tự được coi là một đối tượng có lớp riêng (0–9, A–Z), mô hình trả về hộp bao và lớp của từng ký tự, sau đó ký tự được sắp theo vị trí để ghép thành chuỗi [26]. Đồ án theo cách này với hai mô hình YOLOv8n: một mô hình tìm vùng biển, một mô hình tìm ký tự trên vùng biển đã cắt.

Biển số ô tô Việt Nam có một dòng (biển dài) hoặc hai dòng (biển vuông), gồm 2 số mã tỉnh, sê-ri 1–2 chữ cái (có thể kèm 1 chữ số) và 4–5 chữ số thứ tự, ví dụ 51G-290.34. Cấu trúc cố định này cho phép sửa các nhầm lẫn chữ – số thường gặp (O và 0, B và 8...) theo vị trí ký tự và kiểm tra chuỗi đọc được có đúng định dạng hay không.

### 1.1.5. Thu phí gửi xe

Bãi đỗ thu phí thường dùng một hoặc kết hợp các cách tính: theo lượt (một mức giá cho mỗi lần gửi), theo thời gian (theo giờ, thường có giá riêng cho khoảng thời gian đầu) và theo tháng (vé tháng). Để tránh số tiền quá lớn khi xe gửi lâu, nhiều nơi đặt mức trần cho mỗi ngày; để không thu tiền xe vào nhầm rồi quay ra ngay, có thể miễn phí trong vài phút đầu. Với bãi xe của trường, giảng viên và cán bộ nhân viên thường được miễn phí, còn sinh viên và khách trả phí theo mức khác nhau. Khi đã nhận dạng được biển số ở cả lượt vào và lượt ra, thời gian gửi xe được tính tự động bằng hiệu hai thời điểm, nhờ đó không cần phát vé giấy hoặc thẻ từ.

### 1.1.6. Điều hướng tới chỗ trống và bài toán đường đi ngắn nhất

Hệ thống chỉ dẫn chỗ đỗ (Parking Guidance and Information – PGI) giúp người lái tìm chỗ nhanh, giảm thời gian đi vòng trong bãi. Có hai mức chỉ dẫn: (1) bảng chỉ dẫn đặt ở lối vào và các ngã rẽ, cho biết số chỗ trống của từng khu, từng làn kèm mũi tên hướng đi; (2) gợi ý một vị trí cụ thể cho từng xe kèm đường đi tới vị trí đó. Cả hai đều cần biết trạng thái từng ô – đúng là kết quả mà phần nhận diện ô tô bằng camera của đồ án cung cấp.

Để chọn ô “gần nhất”, bãi được mô hình hoá thành **đồ thị có trọng số**: mỗi nút là một điểm trên đường xe chạy (cổng, ngã ba giữa đường trục và các làn, đầu làn), mỗi cạnh là một đoạn đường nối hai nút với trọng số là độ dài đoạn đó. Khoảng cách từ cổng tới một ô là độ dài đường đi ngắn nhất trên đồ thị cộng đoạn từ làn tới ô, không phải khoảng cách đường chim bay – hai ô nằm sát nhau trên ảnh có thể cách xa nhau nếu thuộc hai làn khác nhau. Thuật toán **Dijkstra** [27] tìm đường đi ngắn nhất từ một nút nguồn tới mọi nút của đồ thị có trọng số không âm: mỗi bước lấy ra nút chưa xét có khoảng cách tạm thời nhỏ nhất, coi khoảng cách đó là chính thức, rồi cập nhật khoảng cách của các nút kề. Dùng hàng đợi ưu tiên, độ phức tạp là O((|V| + |E|) log |V|); với bãi đỗ chỉ có vài chục nút, thời gian tính là không đáng kể nên có thể tính lại sau mỗi lần trạng thái ô thay đổi.

## 1.2. Bài toán phát hiện đối tượng

### 1.2.1. Phát biểu bài toán

Phát hiện đối tượng (object detection) là bài toán xác định trong một ảnh **có những đối tượng nào và chúng nằm ở đâu**. Với mỗi đối tượng tìm được, mô hình trả về: hộp bao (bounding box) dạng toạ độ (x₁, y₁, x₂, y₂), lớp của đối tượng và độ tin cậy (confidence) trong khoảng 0–1. Trong đồ án, chỉ có một lớp đối tượng là ô tô.

Mức độ trùng khớp giữa hộp dự đoán A và hộp thật B được đo bằng chỉ số IoU (Intersection over Union):

$$ IoU(A, B) = diện tích (A ∩ B) ÷ diện tích (A ∪ B) | (1.1)

Một dự đoán được xem là đúng nếu IoU với một hộp thật cùng lớp vượt ngưỡng cho trước (thường là 0,5). Do mô hình thường sinh nhiều hộp chồng lên nhau cho cùng một đối tượng, bước hậu xử lý **NMS (Non-Maximum Suppression)** giữ lại hộp có độ tin cậy cao nhất và loại các hộp có IoU lớn với nó.

Các mô hình phát hiện đối tượng dựa trên học sâu chia thành hai nhóm: **hai giai đoạn** (như Faster R-CNN [8]: sinh vùng đề xuất rồi phân loại từng vùng, chính xác nhưng chậm) và **một giai đoạn** (như SSD, YOLO: dự đoán trực tiếp hộp và lớp trong một lần lan truyền, nhanh, phù hợp xử lý thời gian thực).

### 1.2.2. Mạng nơ-ron tích chập và học chuyển giao

Mạng nơ-ron tích chập (CNN) là nền tảng của các mô hình thị giác máy tính hiện đại. Các lớp tích chập trượt bộ lọc trên ảnh để trích xuất đặc trưng; các lớp đầu học đặc trưng đơn giản (cạnh, góc, màu), các lớp sâu hơn kết hợp chúng thành đặc trưng phức tạp (bánh xe, kính, hình dáng xe). Huấn luyện một mạng sâu từ đầu cần hàng trăm nghìn ảnh có nhãn.

**Học chuyển giao (transfer learning)** khắc phục hạn chế này: mô hình được khởi tạo từ trọng số đã huấn luyện trên tập dữ liệu lớn như COCO [7] (khoảng 118 nghìn ảnh huấn luyện, 80 lớp đối tượng), sau đó huấn luyện tiếp (fine-tune) trên dữ liệu của bài toán cụ thể [13]. Các đặc trưng tổng quát đã học được tái sử dụng, nên mô hình hội tụ nhanh và đạt độ chính xác cao chỉ với vài trăm ảnh. Đồ án áp dụng cách này với 100 ảnh huấn luyện của PUCPR+.

### 1.2.3. Họ mô hình YOLO

YOLO (You Only Look Once) do Redmon và cộng sự công bố năm 2016 [1] xem phát hiện đối tượng như một bài toán hồi quy duy nhất: ảnh được chia thành lưới, mỗi ô lưới dự đoán trực tiếp các hộp bao và xác suất lớp, toàn bộ chỉ qua một lần lan truyền của mạng. Nhờ đó YOLO nhanh hơn nhiều so với các mô hình hai giai đoạn cùng thời. Các phiên bản tiếp theo lần lượt cải tiến xương sống trích đặc trưng, dự đoán đa tỉ lệ để phát hiện tốt vật thể nhỏ, kỹ thuật tăng cường dữ liệu và hàm mất mát. Từ YOLOv5, Ultralytics cài đặt mô hình trên PyTorch với bộ công cụ huấn luyện, đánh giá và triển khai thống nhất; YOLOv8 [2] ra đời năm 2023 trong hệ sinh thái này.

### 1.2.4. Kiến trúc YOLOv8

YOLOv8 gồm ba phần chính [2], [3]:

- **Backbone (xương sống):** mạng tích chập dựa trên CSPDarknet với khối C2f, trích xuất đặc trưng ở nhiều độ phân giải; khối SPPF ở cuối tổng hợp ngữ cảnh ở nhiều kích thước vùng.
- **Neck (cổ):** cấu trúc PAN-FPN kết hợp đặc trưng từ các tầng nông (giàu chi tiết, tốt cho vật thể nhỏ) và tầng sâu (giàu ngữ nghĩa), tạo ba bản đồ đặc trưng với bước nhảy 8, 16, 32 điểm ảnh.
- **Head (đầu dự đoán):** dạng **tách rời** (decoupled) với hai nhánh riêng cho phân loại và hồi quy hộp, và **không dùng anchor** (anchor-free): mỗi điểm trên bản đồ đặc trưng dự đoán trực tiếp khoảng cách từ nó tới bốn cạnh của hộp.

Khi huấn luyện, YOLOv8 dùng bộ gán nhãn TaskAlignedAssigner [12] để chọn các điểm dự đoán dương; hàm mất mát gồm thành phần phân loại (Binary Cross-Entropy), thành phần định vị hộp (CIoU [11]) và Distribution Focal Loss [10]. YOLOv8 có 5 kích thước với cùng kiến trúc, khác nhau ở độ sâu và độ rộng mạng (Bảng 1.2).

Table: Bảng 1.2. Các kích thước mô hình YOLOv8 (theo công bố của Ultralytics trên COCO, ảnh 640) {w=22,22,22,34}
| Mô hình | Số tham số (triệu) | GFLOPs | mAP@0.5:0.95 (COCO) |
|---|---|---|---|
| YOLOv8n | 3,2 | 8,7 | 37,3 |
| YOLOv8s | 11,2 | 28,6 | 44,9 |
| **YOLOv8m** | **25,9** | **78,9** | **50,2** |
| YOLOv8l | 43,7 | 165,2 | 52,9 |
| YOLOv8x | 68,2 | 257,8 | 53,9 |

Đề cương chọn **YOLOv8m** vì cân bằng giữa độ chính xác và tốc độ. Ô tô trong ảnh bãi đỗ nhìn từ trên cao rất nhỏ (trung vị khoảng 38 × 41 điểm ảnh trên ảnh 1280 × 720) và đứng sát nhau, đòi hỏi mô hình đủ năng lực; trong khi bài toán giám sát bãi đỗ chỉ cần cập nhật vài giây một lần, nên tốc độ khoảng 1 ảnh/giây trên CPU của YOLOv8m (xem Chương 4) là chấp nhận được.

### 1.2.5. Các độ đo đánh giá

Với bài toán phát hiện, mỗi dự đoán và mỗi đối tượng thật được phân thành: **TP** (dự đoán đúng), **FP** (báo nhầm, không có đối tượng thật tương ứng), **FN** (bỏ sót đối tượng thật). Với bài toán xác định trạng thái ô, mỗi lượt ô được so với trạng thái thật: TP là ô có xe dự đoán có xe, TN là ô trống dự đoán trống, FP là ô trống bị dự đoán có xe, FN là ô có xe bị dự đoán trống. Từ đó:

$$ Precision = TP ÷ (TP + FP) | (1.2)

$$ Recall = TP ÷ (TP + FN) | (1.3)

$$ F1 = 2 × Precision × Recall ÷ (Precision + Recall) | (1.4)

$$ Accuracy = (TP + TN) ÷ (TP + TN + FP + FN) | (1.5)

**AP (Average Precision)** là diện tích dưới đường cong Precision–Recall khi thay đổi ngưỡng tin cậy; **mAP@0.5** là AP trung bình trên các lớp với ngưỡng IoU 0,5, còn **mAP@0.5:0.95** lấy trung bình AP ở 10 ngưỡng IoU từ 0,5 đến 0,95 (bước 0,05), phản ánh cả độ khớp của hộp. Để đánh giá khả năng đếm xe trên N ảnh, với yᵢ là số xe thật và ŷᵢ là số xe dự đoán của ảnh i:

$$ MAE = (1/N) × Σ |ŷᵢ − yᵢ| | (1.6)

$$ RMSE = √[(1/N) × Σ (ŷᵢ − yᵢ)²] | (1.7)

## 1.3. Bộ dữ liệu PUCPR+

PUCPR+ [5] được xây dựng từ phần ảnh PUCPR của bộ dữ liệu PKLot [4]: ảnh chụp một bãi đỗ ngoài trời tại Đại học Công giáo Giáo hoàng Paraná (Brazil) từ camera cố định đặt trên tầng cao của toà nhà, độ phân giải 1280 × 720, trong ba điều kiện thời tiết nắng (Sunny), nhiều mây (Cloudy) và mưa (Rainy). Mỗi ô tô trong ảnh được gán nhãn bằng một hộp bao. Bộ dữ liệu có sẵn cách chia chính thức 100 ảnh huấn luyện và 25 ảnh kiểm tra.

PUCPR+ phù hợp với đồ án vì mô phỏng sát tình huống thực tế: một camera cố định trên cao quan sát toàn bộ bãi đỗ hàng trăm chỗ, mật độ xe thay đổi từ gần trống đến gần đầy, có che khuất bởi cây và ảnh hưởng của thời tiết. Thống kê chi tiết được trình bày ở mục 3.1.

![Hình 1.1. Một số ảnh trong tập kiểm tra PUCPR+ kèm nhãn ô tô (Ultralytics ghép ảnh)](../../reports/model_val/val_batch0_labels.jpg){w=14}

## 1.4. Công nghệ sử dụng

Hệ thống được xây dựng hoàn toàn bằng các công nghệ mã nguồn mở theo đúng đề cương (Bảng 1.3), dựa trên tài liệu chính thức của từng công nghệ [3], [15]–[21].

Table: Bảng 1.3. Công nghệ và phiên bản sử dụng {w=24,14,62}
| Công nghệ | Phiên bản | Vai trò trong hệ thống |
|---|---|---|
| Python | 3.14 | Ngôn ngữ lập trình toàn bộ backend, mô-đun AI và công cụ |
| FastAPI, Uvicorn | 0.166, 0.56 | Xây dựng REST API bất đồng bộ, tự sinh tài liệu OpenAPI; Uvicorn là máy chủ ASGI |
| SQLAlchemy, PyMySQL | 2.1, 1.2 | ORM ánh xạ 12 bảng dữ liệu; trình điều khiển kết nối MySQL |
| MySQL (MariaDB) | 10.4 (XAMPP) | Hệ quản trị CSDL quan hệ lưu dữ liệu bãi đỗ, lịch sử, cảnh báo |
| Ultralytics | 8.4 | Huấn luyện, đánh giá và suy luận YOLOv8m (ô tô) và YOLOv8n (biển số, ký tự) |
| PyTorch | 2.15 (bản CPU) | Framework học sâu chạy mô hình |
| OpenCV | 5.1 | Đọc ảnh, video, luồng RTSP, webcam; vẽ kết quả lên ảnh |
| HTML, CSS, JavaScript | — | Giao diện web dạng ứng dụng một trang (SPA) |
| Bootstrap, Bootstrap Icons | 5.3.3, 1.11.3 | Bố cục giao diện đáp ứng (responsive), thành phần giao diện, biểu tượng |
| Chart.js | 4.4.1 | Vẽ biểu đồ trên Dashboard và trang thống kê |
| pytest, httpx | 9.2, 0.29 | Kiểm thử tự động API và thuật toán |

**FastAPI** được chọn vì hiệu năng cao (chạy trên ASGI), khai báo kiểu dữ liệu bằng Pydantic giúp tự kiểm tra dữ liệu vào và tự sinh tài liệu API tại `/docs`. **SQLAlchemy** giúp mã nguồn không phụ thuộc vào một hệ quản trị CSDL cụ thể; hệ thống chạy với MariaDB 10.4 (tương thích MySQL) trên máy thử nghiệm và có thể chuyển sang MySQL 8 chỉ bằng chuỗi kết nối. **Ultralytics** cung cấp giao diện thống nhất để huấn luyện, đánh giá, suy luận và xuất mô hình sang các định dạng khác như ONNX. Các thư viện giao diện (Bootstrap, Chart.js) được đóng gói kèm hệ thống nên giao diện hoạt động cả khi không có Internet.

## 1.5. Kết luận chương 1

Chương 1 đã trình bày bài toán bãi đỗ thông minh và lý do chọn hướng tiếp cận phát hiện ô tô bằng camera kết hợp vùng ô đỗ; các bài toán nhận dạng biển số, thu phí gửi xe, điều hướng tới chỗ trống và thuật toán Dijkstra; cơ sở lý thuyết về phát hiện đối tượng, học chuyển giao, kiến trúc YOLOv8 và các độ đo đánh giá; bộ dữ liệu PUCPR+ và các công nghệ sử dụng. Đây là cơ sở để phân tích, thiết kế hệ thống ở Chương 2.
