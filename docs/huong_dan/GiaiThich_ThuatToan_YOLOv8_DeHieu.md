[[COVER]]

[[TOC]]

[[MAIN]]

# 1. Đọc tài liệu này thế nào

Tài liệu này giải thích **thuật toán bên trong ba mô hình** của hệ thống TLU Smart Parking, theo cách dễ hiểu nhất có thể: đi theo đúng một ảnh thật từ lúc camera chụp tới lúc hệ thống vẽ ra khung quanh từng chiếc xe, và dừng lại ở mỗi bước để xem máy làm phép tính gì, với con số thật.

Mọi con số trong tài liệu được đo trên chính các tệp trọng số của đồ án, bằng thư viện Ultralytics 8.4.231 đang cài, ngày 23/12/2026. Theo thông tin ghi trong tệp `best.pt`, mô hình ô tô được huấn luyện bằng Ultralytics 8.4.177, hai mô hình biển số bằng 8.4.231. Phần mô tả cách học ở Chương 7 đọc theo mã nguồn bản 8.4.231: nguyên lý của YOLOv8 không đổi giữa hai bản, nhưng một vài chi tiết nhỏ (như cách nới khung xe rất nhỏ ở mục 7.4) có thể khác.

Hai ảnh dùng làm ví dụ xuyên suốt:

- **Ảnh bãi** `1855_Sunny.jpg` (bộ dữ liệu PUCPR+), 1280 × 720 điểm ảnh, có 118 chiếc xe được gán nhãn.
- **Ảnh cổng** `CarLongPlate405.jpg`, 472 × 303 điểm ảnh, xe mang biển 51F-065.32.

Công cụ vẽ lại toàn bộ hình và số liệu: `tools/make_yolo_explainer.py`. Trang minh hoạ tương tác cùng nội dung nằm ở `docs/minh_hoa_yolo/`.

## 1.1. Ba mô hình, một thuật toán

Hệ thống có ba mô hình, nhưng **cả ba dùng chung một thuật toán là YOLOv8**. Chúng chỉ khác nhau ở cỡ mạng (chữ m hay n), dữ liệu đã học và cỡ ảnh đưa vào (Bảng 1.1). Vì vậy, hiểu kỹ một mô hình là hiểu cả ba.

Table: Bảng 1.1. Ba mô hình trong hệ thống {w=22,26,26,26}
| | Tìm ô tô trong bãi | Tìm biển số ở cổng | Đọc ký tự trên biển |
|---|---|---|---|
| Thuật toán | YOLOv8 | YOLOv8 | YOLOv8 |
| Cỡ mạng | **m** (vừa): 25,9 triệu tham số | **n** (nhỏ nhất): 3,1 triệu tham số | **n**: 3,2 triệu tham số |
| Cỡ ảnh đưa vào | 640 | 320 | 256 |
| Số loại vật (lớp) | 1: ô tô | 1: biển số | 30: chữ số và chữ cái |
| Mỗi lần chạy trả về | khung quanh từng xe | khung quanh biển số | khung quanh từng ký tự |

**YOLO** là viết tắt của *You Only Look Once*, “chỉ nhìn một lần”: mạng nhìn cả bức ảnh **một lần duy nhất** và báo ra mọi vật cùng lúc, thay vì dò từng vùng ảnh một. Nhờ vậy nó đủ nhanh để chạy trên máy chỉ có CPU như máy của đồ án.

## 1.2. Hai giai đoạn: học và chạy

Mọi mô hình học máy đều trải qua hai giai đoạn, và tài liệu cũng chia theo hai giai đoạn này:

1. **Giai đoạn học (huấn luyện)**, làm một lần, trước khi dùng. Ta đưa cho máy hàng trăm, hàng nghìn ảnh **đã có người vẽ sẵn khung** quanh từng vật. Máy tự điều chỉnh hàng triệu con số bên trong (gọi là **trọng số**) để mỗi lần đoán ra khung gần với khung người vẽ hơn. Chương 7 giải thích giai đoạn này.
2. **Giai đoạn chạy (suy luận)**, làm mỗi lần có ảnh mới. Không còn ai vẽ khung nữa. Trọng số đã cố định; ảnh đi qua mạng, ra kết quả. Chương 2 đến 6 đi theo giai đoạn này, vì đó là phần hệ thống làm mỗi 10 giây.

Một cách hình dung: giai đoạn học giống một người bảo vệ mới được chỉ cho xem rất nhiều ảnh bãi xe có đánh dấu sẵn “đây là ô tô”; giai đoạn chạy là lúc người đó đứng gác một mình và tự nhận ra xe.

## 1.3. Toàn bộ đường đi của một ảnh

Hình 1.1 tóm tắt sáu bước mà ảnh bãi đi qua trong giai đoạn chạy, với ảnh thật ở mỗi bước. Bảng 1.2 ghi con số tương ứng. Các chương sau giải thích từng bước.

![Hình 1.1. Sáu bước từ ảnh camera tới 121 chiếc xe (ảnh 1855_Sunny.jpg, mô hình YOLOv8m)](../minh_hoa_yolo/img/pdf_toan_luong.png){w=16}

Table: Bảng 1.2. Con số ở từng bước với ảnh bãi {w=8,36,30,26}
| Bước | Việc làm | Kết quả với ảnh bãi | Giải thích ở |
|---|---|---|---|
| 1 | Nhận ảnh từ camera | 1280 × 720 = 921.600 điểm ảnh | Chương 2 |
| 2 | Thu nhỏ giữ tỉ lệ, thêm viền | 640 × 384 điểm ảnh | Chương 3 |
| 3 | Cho ảnh qua mạng: xương sống, cổ, đầu | 23 lớp, 25,9 triệu trọng số | Chương 4 |
| 4 | Mỗi ô của 3 lưới báo điểm và khung | 5.040 ô, mỗi ô 65 con số | Chương 5 |
| 5 | Giữ khung có điểm từ 0,35 trở lên | 768 khung | Chương 6 |
| 6 | Bỏ khung trùng (NMS), đổi về ảnh gốc | 121 chiếc xe | Chương 6 |

# 2. Ảnh trong máy tính

## 2.1. Điểm ảnh

Ảnh trên máy tính không liền mạch như ảnh in trên giấy. Nó là **một tấm lưới gồm rất nhiều ô vuông nhỏ, mỗi ô chỉ có đúng một màu**, giống tranh ghép gạch men hay bảng đèn LED ngoài đường. Mỗi ô đó gọi là một **điểm ảnh** (pixel). Nhìn từ xa ta thấy bức ảnh; phóng to lên thì thấy từng ô (Hình 2.1).

Máy tính không “thấy” màu, nó chỉ lưu số. Mỗi điểm ảnh được lưu bằng **3 số**: lượng màu Đỏ, Lục, Lam, mỗi số từ 0 đến 255:

- (0, 0, 0) là đen; (255, 255, 255) là trắng; (255, 0, 0) là đỏ tươi.
- Điểm A trong Hình 2.1 nằm trên nóc một chiếc xe trắng: (255, 254, 253), gần như trắng tinh.

![Hình 2.1. Một vùng 32 × 32 điểm ảnh quanh một chiếc xe, phóng to 18 lần. A: một điểm ảnh. B: một ô 8 × 8 điểm ảnh (dùng ở Chương 5). Khung vàng: chiếc xe mô hình tìm được](../minh_hoa_yolo/img/bai_diem_anh.png){w=8}

## 2.2. Ảnh là một bảng số

Vậy ảnh bãi 1280 × 720 thực chất là **một bảng số 720 hàng × 1280 cột × 3 màu**, tức 921.600 điểm ảnh và khoảng 2,76 triệu con số. YOLO nhận đúng bảng số này, không có gì khác. Mọi việc nó làm sau đó, kể cả “nhận ra ô tô”, đều là **cộng và nhân các con số**.

Khi tài liệu nói “chiếc xe rộng 17 điểm ảnh”, nghĩa là trên ảnh, chiếc xe chiếm 17 ô ngang. Đó là đơn vị đo trên ảnh, không phải centimet. Càng ít điểm ảnh, càng ít chi tiết để phân biệt xe với nền.

# 3. Bước chuẩn bị: thu nhỏ ảnh

## 3.1. Ba việc làm với ảnh

Trước khi vào mạng, ảnh được chuẩn bị bằng ba việc (Ultralytics gọi chung là *letterbox*):

1. **Thu nhỏ, giữ nguyên tỉ lệ**, sao cho cạnh dài bằng cỡ đã chọn (640 cho ô tô). Tỉ lệ thu nhỏ là:

$$ tỉ lệ = min(640 ÷ rộng, 640 ÷ cao) = min(640 ÷ 1280, 640 ÷ 720) = 0,5 | (3.1)

   Ảnh 1280 × 720 thành 640 × 360. Mỗi khối 2 × 2 điểm ảnh cũ gộp thành 1 điểm mới.
2. **Thêm viền xám** cho chiều cao chia hết cho 32: 360 thành 384, thêm 12 điểm ảnh ở trên và 12 ở dưới. Lý do: bên trong mạng, ảnh bị chia đôi kích thước 5 lần liên tiếp (2⁵ = 32), nên cạnh phải chia hết cho 32. Viền xám là vùng trống, mô hình đã quen bỏ qua.
3. **Chia mọi con số cho 255**, để giá trị nằm trong khoảng 0 tới 1. Mạng học ổn định hơn với số nhỏ.

![Hình 3.1. Ảnh bãi sau khi chuẩn bị: 640 × 384 điểm ảnh, có hai dải viền xám trên và dưới](../minh_hoa_yolo/img/bai_dau_vao.jpg){w=12}

Ba mô hình làm y như nhau, chỉ khác cỡ đích (Bảng 3.1).

Table: Bảng 3.1. Ảnh đưa vào ba mô hình {w=24,24,16,36}
| Mô hình | Ảnh gốc | Tỉ lệ | Ảnh đưa vào mạng |
|---|---|---|---|
| Tìm ô tô (cỡ 640) | 1280 × 720 (ảnh bãi) | 0,5 | 640 × 360, thêm viền thành 640 × 384 |
| Tìm biển số (cỡ 320) | 472 × 303 (ảnh cổng) | ≈ 0,68 | 320 × 205, thêm viền thành 320 × 224 |
| Đọc ký tự (cỡ 256) | 128 × 42 (vùng biển đã cắt) | 2 (phóng to) | 256 × 84, thêm viền thành 256 × 96 |

## 3.2. Vì sao phải thu nhỏ

Ba lý do:

1. **Ít điểm ảnh thì ít phép tính.** Số phép tính của mạng tăng theo số điểm ảnh. Máy của đồ án chỉ có CPU 2 nhân, không có GPU, lại phải chạy cùng lúc trang web, camera bãi và hai mô hình ở cổng.
2. **Mô hình chỉ quen nhìn vật ở cỡ lúc học.** YOLOv8m được huấn luyện trên ảnh cỡ 640; trong lúc học, nó thấy mỗi chiếc xe rộng khoảng 20 điểm ảnh. Đưa ảnh to hơn vào, xe to ra so với những gì mô hình từng thấy, và mô hình nhận ra kém đi. Quy tắc là **chạy ở đúng cỡ đã dùng khi huấn luyện**: 640 cho ô tô, 320 cho biển số, 256 cho ký tự.
3. **Mọi ảnh về cùng một khuôn**, chia hết cho 32 như nói ở trên.

Bảng 3.2 là kết quả đo thật: cho YOLOv8m chạy cùng một ảnh bãi ở bốn cỡ, so với 118 chiếc xe đã gán nhãn. Một khung được tính là “tìm đúng” khi trùng với khung nhãn từ 50% trở lên (độ trùng IoU, mục 6.3).

Table: Bảng 3.2. Cùng một ảnh bãi, chạy YOLOv8m ở bốn cỡ {w=18,22,16,16,14,14}
| Cỡ | Ảnh vào mạng | Số điểm ảnh | Thời gian | Tìm đúng | Sót |
|---|---|---|---|---|---|
| 320 | 320 × 192 | 61 nghìn | 0,18 giây | 103/118 | 15 |
| **640 (đang dùng)** | **640 × 384** | **246 nghìn** | **0,59 giây** | **114/118** | **4** |
| 960 | 960 × 544 | 522 nghìn | 1,38 giây | 113/118 | 5 |
| 1280 (không thu nhỏ) | 1280 × 736 | 942 nghìn | 2,04 giây | 106/118 | 12 |

Để nguyên ảnh (cỡ 1280) thì chậm gấp 3,5 lần mà còn sót nhiều xe hơn. Thu nhỏ quá (cỡ 320) thì xe chỉ còn khoảng 10 điểm ảnh, hai xe sát nhau dễ dính làm một. Cỡ 640 vừa nhanh vừa đúng nhiều nhất. Đây là kết quả trên một ảnh, mỗi cỡ chạy 3 lần lấy trung vị; thời gian phụ thuộc máy đang bận hay rảnh.

# 4. Bên trong mạng: xương sống, cổ, đầu

Mạng YOLOv8 có 23 lớp, chia ba phần:

- **Xương sống** (backbone, lớp 0 tới 9): trích ra các **đặc trưng** của ảnh, từ đơn giản (cạnh, góc) tới phức tạp (bánh xe, kính, cả chiếc xe).
- **Cổ** (neck, lớp 10 tới 21): trộn đặc trưng chi tiết ở tầng nông với đặc trưng tổng quát ở tầng sâu.
- **Đầu** (head, lớp 22): ở mỗi ô của ba lưới, đưa ra điểm tin cậy và khung.

Tất cả các phần đều xây từ một phép tính rất đơn giản, lặp lại hàng tỉ lần: **phép lọc**.

## 4.1. Phép lọc: ví dụ tính bằng tay

Phép lọc (tên chuyên môn: **tích chập**, convolution) làm như sau: lấy một **cửa sổ 3 × 3** điểm ảnh, nhân từng số trong cửa sổ với số ở vị trí tương ứng của một **bộ lọc** 3 × 3, rồi cộng tất cả lại thành một số. Trượt cửa sổ sang điểm ảnh bên cạnh và làm lại, cho tới hết ảnh. Kết quả là một ảnh mới, gọi là **bản đồ đặc trưng**.

Để thấy phép lọc làm được gì, ta tính tay với một bộ lọc đơn giản: **bộ lọc tìm cạnh dọc**, có mỗi hàng là (−1, 0, +1). Nó lấy cột phải trừ cột trái. Để dễ tính, ảnh được đổi sang ảnh xám (mỗi điểm một số, 0 là đen, 255 là trắng). Hình 4.1 phóng to vùng quanh nóc chiếc xe trắng ở Hình 2.1, với hai cửa sổ:

![Hình 4.1. Ảnh xám quanh nóc chiếc xe trắng, phóng to 30 lần. Cửa sổ 1 nằm giữa nóc xe phẳng; cửa sổ 2 nằm trên mép nóc xe, nơi màu đổi từ trắng sang tối](../minh_hoa_yolo/img/pdf_phep_loc.png){w=10}

Table: Bảng 4.1. Áp bộ lọc tìm cạnh dọc vào hai cửa sổ (số thật trên ảnh) {w=18,41,41}
| | Cửa sổ 1: nóc xe phẳng | Cửa sổ 2: mép nóc xe |
|---|---|---|
| Hàng 1 | 253, 253, 253 → −253 + 253 = 0 | 254, 216, 56 → −254 + 56 = −198 |
| Hàng 2 | 253, 253, 254 → −253 + 254 = 1 | 254, 244, 70 → −254 + 70 = −184 |
| Hàng 3 | 253, 253, 255 → −253 + 255 = 2 | 141, 199, 108 → −141 + 108 = −33 |
| **Kết quả** | **0 + 1 + 2 = 3** | **−198 − 184 − 33 = −415** |

Chỗ phẳng cho kết quả gần 0; chỗ có cạnh cho kết quả rất lớn (về độ lớn). Dấu âm chỉ hướng: bên trái sáng, bên phải tối. Trượt bộ lọc khắp ảnh, ta được một ảnh mới **chỉ sáng ở những chỗ có cạnh dọc**. Đó là “đặc trưng cạnh dọc” của ảnh.

Phép lọc thật trong YOLOv8 khác ví dụ ở ba điểm nhỏ:

- Cửa sổ có chiều sâu: lớp đầu tiên lọc cả 3 màu cùng lúc, nên mỗi bộ lọc có 3 × 3 × 3 = 27 số.
- Sau khi cộng, kết quả đi qua một hàm **SiLU**: giữ lại tín hiệu dương, nén tín hiệu âm về gần 0. Hàm này giúp mạng biểu diễn được những quan hệ không thẳng hàng.
- Nhiều lớp trượt cửa sổ **cách 2 điểm ảnh một lần** (bước nhảy 2), nên ảnh ra chỉ còn một nửa chiều rộng và một nửa chiều cao.

## 4.2. Bộ lọc do máy tự học

Trong ví dụ trên, **ta** chọn bộ lọc (−1, 0, +1). Trong YOLOv8, **không ai viết sẵn bộ lọc nào**. Mỗi bộ lọc bắt đầu bằng những con số, rồi được máy tự điều chỉnh trong giai đoạn học (Chương 7), sao cho cuối cùng phát hiện ô tô tốt nhất. Các con số đó chính là **trọng số** của mô hình:

- Lớp đầu tiên của YOLOv8m có 48 bộ lọc, mỗi bộ 27 số: 1.296 trọng số (cộng 96 số chuẩn hoá là 1.392). YOLOv8n chỉ có 16 bộ lọc.
- Toàn bộ YOLOv8m có **25.856.899** trọng số; YOLOv8n có **3.138.003**. Tệp `best.pt` thực chất là nơi cất những con số này.

Những lớp đầu thường học ra bộ lọc tìm cạnh, góc, vệt màu. Các lớp sau lọc tiếp trên kết quả của lớp trước, nên tìm được những thứ phức tạp hơn: góc kính xe, bánh xe, rồi cả hình chiếc xe nhìn từ trên cao.

## 4.3. Ảnh co dần, số kênh tăng dần

Mỗi lớp có nhiều bộ lọc, mỗi bộ lọc cho ra một bản đồ đặc trưng. Số bản đồ gọi là số **kênh**: ảnh vào có 3 kênh (đỏ, lục, lam); sau lớp 0 của YOLOv8m có 48 kênh. Qua phần xương sống, **ảnh co lại một nửa sau mỗi bậc, còn số kênh tăng lên** (Hình 4.2): mạng đổi dần “nhiều chi tiết vị trí” lấy “nhiều loại đặc trưng”.

![Hình 4.2. Kích thước bản đồ đặc trưng và số kênh qua phần xương sống, đo trên ảnh bãi 640 × 384 (m: YOLOv8m, n: YOLOv8n)](../minh_hoa_yolo/img/pdf_cac_lop.png){w=16}

Bảng 4.2 liệt kê đủ 23 lớp của YOLOv8m, với kích thước ra đo thật trên ảnh bãi.

Table: Bảng 4.2. 23 lớp của YOLOv8m trên ảnh bãi 640 × 384 {w=8,13,25,22,32}
| Lớp | Loại | Kích thước ra (rộng × cao × kênh) | Số trọng số | Việc làm |
|---|---|---|---|---|
| 0 | Conv | 320 × 192 × 48 | 1.392 | Lọc 3 × 3, bước nhảy 2 |
| 1 | Conv | 160 × 96 × 96 | 41.664 | Lọc, bước nhảy 2 |
| 2 | C2f | 160 × 96 × 96 | 111.360 | Lọc sâu thêm (2 khối) |
| 3 | Conv | 80 × 48 × 192 | 166.272 | Bước nhảy 2 |
| 4 | C2f | 80 × 48 × 192 | 813.312 | 4 khối; giữ lại cho cổ |
| 5 | Conv | 40 × 24 × 384 | 664.320 | Bước nhảy 2 |
| 6 | C2f | 40 × 24 × 384 | 3.248.640 | 4 khối; giữ lại cho cổ |
| 7 | Conv | 20 × 12 × 576 | 1.991.808 | Bước nhảy 2 |
| 8 | C2f | 20 × 12 × 576 | 3.985.920 | 2 khối |
| 9 | SPPF | 20 × 12 × 576 | 831.168 | Gom ngữ cảnh nhiều cỡ vùng |
| 10 | Upsample | 40 × 24 × 576 | 0 | Phóng to gấp đôi |
| 11 | Concat | 40 × 24 × 960 | 0 | Ghép với lớp 6 |
| 12 | C2f | 40 × 24 × 384 | 1.993.728 | Trộn |
| 13 | Upsample | 80 × 48 × 384 | 0 | Phóng to gấp đôi |
| 14 | Concat | 80 × 48 × 576 | 0 | Ghép với lớp 4 |
| 15 | C2f | 80 × 48 × 192 | 517.632 | **Ra lưới ô 8** |
| 16 | Conv | 40 × 24 × 192 | 332.160 | Bước nhảy 2 |
| 17 | Concat | 40 × 24 × 576 | 0 | Ghép với lớp 12 |
| 18 | C2f | 40 × 24 × 384 | 1.846.272 | **Ra lưới ô 16** |
| 19 | Conv | 20 × 12 × 384 | 1.327.872 | Bước nhảy 2 |
| 20 | Concat | 20 × 12 × 960 | 0 | Ghép với lớp 9 |
| 21 | C2f | 20 × 12 × 576 | 4.207.104 | **Ra lưới ô 32** |
| 22 | Detect | 3 lưới | 3.776.275 | Đầu dự đoán |

## 4.4. Ba loại khối của phần xương sống

- **Conv**: một phép lọc như mục 4.1, theo sau là bước chuẩn hoá (đưa các số về cùng một thang) và hàm SiLU. Các khối Conv có bước nhảy 2 làm ảnh co một nửa.
- **C2f**: “lọc sâu thêm mà không mất thông tin”. Khối này chia các kênh làm hai nhánh. Một nhánh đi qua một chuỗi khối lọc nhỏ. Kết quả của mọi khối nhỏ được ghép lại cùng nhánh kia, rồi trộn bằng một phép lọc 1 × 1. Trong phần xương sống, mỗi khối nhỏ còn có **đường tắt** cộng thẳng đầu vào vào đầu ra. Đường tắt giúp mạng sâu vẫn học được, vì thông tin và tín hiệu sửa lỗi luôn có lối đi thẳng. Cũng trong phần xương sống, YOLOv8m lặp khối nhỏ 2, 4, 4, 2 lần; YOLOv8n chỉ 1, 2, 2, 1 lần.
- **SPPF**: “nhìn rộng ra xung quanh”. Ở bản đồ nhỏ nhất (20 × 12), khối này lấy giá trị lớn nhất trong từng vùng 5 × 5, ba lần nối tiếp (tương đương vùng 5, 9 và 13 ô), rồi ghép kết quả lại. Nhờ vậy mỗi vị trí biết được bối cảnh xung quanh nó ở nhiều cỡ: ví dụ “đây là một hàng xe trong bãi”, không chỉ “đây là một mảng trắng”.

## 4.5. Phần cổ: trộn chi tiết với ý nghĩa

Sau phần xương sống có một mâu thuẫn:

- Bản đồ ở tầng nông (lớp 4, cỡ 80 × 48) còn **nhiều chi tiết vị trí**, nhưng mới chỉ biết những thứ đơn giản như cạnh, góc.
- Bản đồ ở tầng sâu (lớp 9, cỡ 20 × 12) **hiểu nhiều** (“chỗ này có dáng ô tô”), nhưng mỗi vị trí phụ trách một vùng 32 × 32 điểm ảnh, quá thô để chỉ ra từng chiếc xe nhỏ.

Phần cổ giải quyết mâu thuẫn bằng hai chiều trộn (cấu trúc PAN-FPN):

1. **Đi xuống** (lớp 10 tới 15): phóng to bản đồ sâu gấp đôi, ghép với bản đồ nông cùng cỡ, rồi lọc trộn. Làm hai lần, ra bản đồ 80 × 48 vừa chi tiết vừa hiểu ý nghĩa. Đây là đầu vào của **lưới ô 8**, lưới làm gần như toàn bộ việc tìm xe trong bãi.
2. **Đi lên** (lớp 16 tới 21): từ bản đồ 80 × 48, lọc với bước nhảy 2 để co lại, ghép với bản đồ cùng cỡ đã có, ra bản đồ 40 × 24 (lưới ô 16) và 20 × 12 (lưới ô 32).

## 4.6. Phần đầu: hai nhánh tách rời

Ở mỗi bản đồ trong ba bản đồ trên, phần đầu có **hai nhánh lọc riêng**:

- **Nhánh phân loại** trả lời “đây là loại vật gì, chắc bao nhiêu”: mỗi loại vật một điểm từ 0 tới 1.
- **Nhánh định vị** trả lời “khung vật ở đâu”: khoảng cách từ ô tới bốn cạnh khung.

Hai câu hỏi cần những đặc trưng khác nhau, nên YOLOv8 tách hai nhánh (thiết kế “đầu tách rời”). Chương 5 giải thích chi tiết hai câu trả lời này.

# 5. Ô lưới và điều mỗi ô báo

## 5.1. Ba lưới ô

Mỗi vị trí trên bản đồ cuối của phần cổ ứng với một **ô vuông** trên ảnh đưa vào. Ô này không phải ô đỗ xe, mà là những ô **tưởng tượng** mà mô hình kẻ lên ảnh, giống giấy kẻ ô ly. Có ba lưới, khác nhau ở cạnh ô (Hình 5.1):

- **Lưới ô 8**: mỗi ô 8 × 8 = 64 điểm ảnh. Ảnh 640 × 384 có 80 × 48 = 3.840 ô. Ô nhỏ nhất, nhiều ô nhất, hợp với vật nhỏ.
- **Lưới ô 16**: mỗi ô 16 × 16 điểm ảnh; 40 × 24 = 960 ô.
- **Lưới ô 32**: mỗi ô 32 × 32 điểm ảnh; 20 × 12 = 240 ô. Ô to nhất, hợp với vật to.

Tổng cộng 3.840 + 960 + 240 = **5.040 ô**. Con số 8 có vì bản đồ ra lưới ô 8 đã qua 3 lần co một nửa (2 × 2 × 2 = 8); tương tự 16 = 2⁴ và 32 = 2⁵.

![Hình 5.1. Cùng một vùng 96 × 96 điểm ảnh quanh chiếc xe trắng, chia theo ba lưới. Ô tô xanh là ô chứa tâm xe ở mỗi lưới; khung vàng là chiếc xe](../minh_hoa_yolo/img/bai_ba_luoi.png){w=16}

Vì sao xe trong bãi cần lưới ô nhỏ? Vì **mỗi ô chỉ báo được một khung**. Đếm trên 121 xe hệ thống tìm được trong ảnh bãi:

- Ở lưới ô 8, chỉ 1 ô chứa tâm của 2 xe.
- Ở lưới ô 16, 8 ô chứa tâm của 17 xe.
- Ở lưới ô 32, 22 ô chứa tâm của tới 51 xe. Nếu chỉ có lưới này, gần một nửa số xe phải chen chung ô với xe khác.

Thực tế trên ảnh bãi, 702 ô của lưới ô 8 báo có xe (điểm từ 0,35), lưới ô 16 có 66 ô, lưới ô 32 không có ô nào.

## 5.2. Một ô báo những gì

Lấy đúng một ô thật: **hàng 20, cột 47 của lưới ô 8** (ô tô xanh trong Hình 5.2). Ô này phủ các điểm ảnh từ 368 tới 375 theo chiều ngang và từ 152 tới 159 theo chiều dọc; tâm ô ở toạ độ (372, 156). Mô hình cho ô này báo:

- **Điểm tin cậy “ô tô”: 0,84.**
- **Bốn khoảng cách** từ tâm ô tới bốn cạnh khung xe: trái 8, trên 13, phải 9, dưới 10 điểm ảnh.

Ghép bốn khoảng cách lại ta được khung vàng: rộng 8 + 9 = **17**, cao 13 + 10 = **23** điểm ảnh. Công thức:

$$ x₁ = tâm_x − trái;   x₂ = tâm_x + phải |
$$ y₁ = tâm_y − trên;   y₂ = tâm_y + dưới | (5.1)

Với số thật: x₁ = 372 − 8,2 = 363,8; y₁ = 156 − 13,2 = 142,8; x₂ = 372 + 8,8 = 380,8; y₂ = 156 + 9,8 = 165,8.

![Hình 5.2. Trên: ảnh mô hình nhận, kẻ lưới ô 8. Dưới: phóng to khung xanh; ô hàng 20, cột 47 chứa tâm chiếc xe trắng, bốn con số là khoảng cách ô đó báo tới bốn cạnh khung vàng](../minh_hoa_yolo/img/bai_o_luoi.png){w=9.5}

Cách đoán “khoảng cách từ ô tới bốn cạnh” gọi là **không dùng khung mẫu** (anchor-free). Các bản YOLO cũ phải chuẩn bị sẵn vài khung mẫu cho mỗi ô rồi chỉnh khung mẫu; YOLOv8 đoán thẳng bốn khoảng cách, nên không cần ai chọn trước cỡ khung mẫu cho những chiếc xe rất nhỏ.

Mỗi ô của mô hình ô tô xuất ra **65 con số**: 64 số cho bốn khoảng cách (mục 5.3) và 1 điểm cho lớp “ô tô”. Mô hình ký tự có 30 lớp nên mỗi ô xuất 64 + 30 = 94 số. Với ảnh bãi, cả 5.040 ô cùng báo trong một lần chạy: 5.040 × 65 = 327.600 con số.

## 5.3. Bốn khoảng cách được “bỏ phiếu”

YOLOv8 không đoán thẳng một con số cho mỗi khoảng cách. Với mỗi cạnh, ô chia **16 phiếu bầu** cho 16 giá trị 0, 1, 2, …, 15 (đơn vị là cạnh ô, ở lưới ô 8 là 8 điểm ảnh). Khoảng cách là **trung bình có trọng số** của các phiếu, nhân với cạnh ô. Cách làm này tên là DFL (Distribution Focal Loss, theo tên hàm dùng để dạy nó).

Bảng 5.1 là phiếu bầu thật của ô hàng 20, cột 47. Các giá trị từ 4 tới 15 đều nhận 0 phiếu nên không ghi.

Table: Bảng 5.1. Phiếu bầu của ô hàng 20, cột 47 cho bốn cạnh {w=12,11,11,11,11,22,22}
| Cạnh | 0 | 1 | 2 | 3 | Trung bình (đơn vị ô) | × 8 = điểm ảnh |
|---|---|---|---|---|---|---|
| Trái | 0,023 | **0,931** | 0,045 | 0 | 1,023 | 8,2 |
| Trên | 0,001 | 0,351 | **0,646** | 0,002 | 1,650 | 13,2 |
| Phải | 0,005 | **0,884** | 0,110 | 0 | 1,106 | 8,8 |
| Dưới | 0,003 | **0,767** | 0,229 | 0 | 1,228 | 9,8 |

Ví dụ cạnh trên: 0,001 × 0 + 0,351 × 1 + 0,646 × 2 + 0,002 × 3 = 1,650 ô, tức 1,650 × 8 = 13,2 điểm ảnh. Nhờ chia phiếu giữa hai giá trị kề nhau (1 và 2), ô đoán được cả khoảng cách lẻ như 1,65 ô. Độ phân tán của phiếu còn cho biết ô chắc chắn tới đâu: cạnh trái dồn 93% phiếu vào một giá trị, cạnh trên chia 35/65.

Vì giá trị lớn nhất là 15, một ô ở lưới ô 8 với tới tối đa 15 × 8 = 120 điểm ảnh mỗi phía. Vật to hơn thế phải do lưới ô 16 (tới 240 điểm ảnh) hoặc lưới ô 32 (tới 480 điểm ảnh) báo. Đây là một lý do nữa để có ba lưới.

## 5.4. Điểm tin cậy

Điểm tin cậy là một số từ 0 tới 1. Nhánh phân loại tính ra một số bất kỳ, rồi đưa qua hàm **sigmoid** để ép về khoảng 0 tới 1: số càng lớn, điểm càng gần 1. Mỗi lớp có điểm riêng, độc lập với nhau.

Cần hiểu đúng ý nghĩa của điểm này. Lúc học (mục 7.4), ô phụ trách một xe không bị dạy báo 1, mà được dạy báo một số **gần bằng độ trùng giữa khung nó đoán và khung thật**. Vì vậy điểm 0,84 nghĩa là “chắc có xe, và khung đoán khá khớp”. Nó không hẳn là xác suất 84%.

## 5.5. Không chỉ một ô báo một chiếc xe

Chiếc xe trắng phủ khoảng 2 × 3 ô của lưới ô 8. Vì mỗi ô nhìn được cả vùng xung quanh (nhờ các lớp lọc chồng lên nhau và phần cổ), nhiều ô sát nhau cùng “thấy” chiếc xe: **8 ô** của lưới ô 8 cùng báo chiếc xe này với điểm từ 0,35 trở lên. Bước bỏ khung trùng ở Chương 6 chỉ giữ ô báo chắc nhất. Làm sao ô biết mà báo có xe thì Chương 7 giải thích.

# 6. Từ 5.040 ô ra 121 chiếc xe

## 6.1. Bản đồ điểm

Hình 6.1 tô vàng các ô của lưới ô 8 có điểm từ 0,35 trở lên, càng đậm càng chắc. Các ô sáng tụ thành từng cụm, mỗi cụm nằm trên một chiếc xe. Mặt đường, cỏ, cây và viền xám đều có điểm gần 0.

![Hình 6.1. Các ô của lưới ô 8 có điểm “ô tô” từ 0,35 trở lên (702 ô), tô đậm theo điểm](../minh_hoa_yolo/img/pdf_o_sang.png){w=15}

## 6.2. Lọc theo ngưỡng tin cậy

Hệ thống chỉ giữ những ô có điểm từ **ngưỡng tin cậy** trở lên: 0,35 cho ô tô, 0,4 cho biển số, 0,35 cho ký tự. Với ảnh bãi:

- 5.040 ô, trong đó 912 ô có điểm từ 0,1;
- **768 ô có điểm từ 0,35**: mỗi ô cho một khung.

Chọn ngưỡng là đánh đổi giữa sót và thừa. Ảnh bãi có 118 chiếc xe được gán nhãn; số xe hệ thống tìm được (sau bước 6.4) thay đổi theo ngưỡng như Bảng 6.1.

Table: Bảng 6.1. Số xe tìm được theo ngưỡng tin cậy (ảnh có 118 xe được gán nhãn) {w=25,25,50}
| Ngưỡng | Số xe tìm được | Nhận xét |
|---|---|---|
| 0,10 | 129 | Giữ cả khung không chắc: thừa nhiều |
| **0,35 (đang dùng)** | **121** | 114 khung trùng xe thật; 7 thừa, 4 sót |
| 0,80 | 87 | Chỉ giữ khung rất chắc: sót nhiều |

Báo cáo đồ án (Chương 4, Hình 4.4) đã thử các ngưỡng từ 0,25 tới 0,5 trên 25 ảnh kiểm tra. Ngưỡng 0,25 cho tỉ lệ ô đúng cao nhất nhưng sinh thêm khung trùng, làm sai số đếm xe tăng lên 6,6 xe mỗi ảnh. Ngưỡng 0,35 cho F1 gần như cao nhất và sai số đếm xe thấp nhất (3,44), nên được chọn.

## 6.3. Đo độ trùng của hai khung: IoU

Để biết hai khung có phải cùng một xe không, ta đo **độ trùng IoU** (Intersection over Union): diện tích phần chung chia cho diện tích phần gộp của hai khung.

$$ IoU(A, B) = S_chung ÷ (S_A + S_B − S_chung) | (6.1)

trong đó S_A, S_B là diện tích hai khung, S_chung là diện tích phần chung.

IoU bằng 0 khi hai khung không chạm nhau, bằng 1 khi trùng khít. Ví dụ với hai khung thật của chiếc xe trắng (toạ độ trên ảnh 640 × 384):

- Khung A (điểm 0,84): từ (363,8; 142,8) tới (380,8; 165,8), rộng 17,0, cao 23,0, diện tích 391,0.
- Khung B (điểm 0,826): từ (363,9; 142,9) tới (380,9; 165,7), rộng 17,0, cao 22,8, diện tích 387,6.
- Phần chung: rộng 380,8 − 363,9 = 16,9; cao 165,7 − 142,9 = 22,8; diện tích 385,3.
- IoU = 385,3 ÷ (391,0 + 387,6 − 385,3) = 385,3 ÷ 393,3 ≈ 0,98.

Hai khung gần như trùng khít, nên chắc chắn là cùng một xe.

## 6.4. Bỏ khung trùng: NMS

Như mục 5.5, mỗi chiếc xe được nhiều ô cùng báo, nên có nhiều khung gần trùng nhau. Thuật toán **NMS** (Non-Maximum Suppression, “chỉ giữ cái lớn nhất”) giữ lại đúng một khung cho mỗi xe:

1. Sắp các khung theo điểm tin cậy, cao trước.
2. Lấy khung điểm cao nhất, đưa vào kết quả.
3. Bỏ mọi khung còn lại có IoU với khung vừa lấy **lớn hơn 0,5**.
4. Lặp lại bước 2 và 3 với các khung còn lại, cho tới khi hết.

Bảng 6.2 là các khung thật chồng lên chiếc xe trắng. Khung 0,84 được lấy trước; mọi khung khác có IoU với nó từ 0,94 tới 0,98, vượt 0,5, nên bị bỏ hết.

Table: Bảng 6.2. Tám khung điểm cao nhất chồng lên chiếc xe trắng {w=12,40,16,32}
| Thứ tự | Khung (x₁, y₁, x₂, y₂) trên ảnh 640 × 384 | Điểm | IoU với khung 0,84 → quyết định |
|---|---|---|---|
| 1 | 363,8; 142,8; 380,8; 165,8 | 0,840 | Giữ |
| 2 | 363,9; 142,9; 380,9; 165,7 | 0,826 | 0,980 → bỏ |
| 3 | 364,0; 143,0; 381,4; 165,9 | 0,802 | 0,942 → bỏ |
| 4 | 363,9; 142,9; 381,4; 165,8 | 0,752 | 0,956 → bỏ |
| 5 | 363,9; 143,0; 380,8; 166,0 | 0,752 | 0,977 → bỏ |
| 6 | 364,0; 143,3; 380,8; 166,0 | 0,643 | 0,959 → bỏ |
| 7 | 363,5; 143,0; 380,6; 165,8 | 0,587 | 0,963 → bỏ |
| 8 | 363,3; 142,9; 380,6; 165,8 | 0,557 | 0,956 → bỏ |

Hình 6.2 cho thấy kết quả trên một vùng gồm 9 chiếc xe: 70 khung trước NMS (6 tới 10 khung mỗi xe, chồng khít lên nhau), 9 khung sau NMS. Với cả ảnh, NMS biến **768 khung thành 121 chiếc xe**.

![Hình 6.2. Một vùng 160 × 96 điểm ảnh. Trái: 70 khung có điểm từ 0,35, nhãn xanh ghi số khung trên mỗi xe. Phải: sau NMS còn 9 khung, nhãn ghi điểm của khung được giữ](../minh_hoa_yolo/img/pdf_nms.png){w=16}

**NMS có làm mất xe đỗ sát nhau không?** Không, với ngưỡng 0,5. Hai xe thật đỗ cạnh nhau chỉ chồng lên nhau một chút: trong 118 xe được gán nhãn của ảnh bãi, hai xe chồng nhau nhiều nhất có IoU 0,175, còn xa mới tới 0,5. Một lưu ý: NMS chỉ so các khung **cùng lớp**. Riêng mô hình ký tự bật chế độ so mọi lớp (mục 8.2).

## 6.5. Đổi toạ độ về ảnh gốc

Toạ độ đến giờ vẫn tính trên ảnh đã thu nhỏ 640 × 384. Hệ thống đổi ngược về ảnh gốc 1280 × 720 bằng cách trừ viền rồi chia cho tỉ lệ (mục 3.1):

$$ x_gốc = (x − viền_trái) ÷ tỉ lệ;   y_gốc = (y − viền_trên) ÷ tỉ lệ | (6.2)

Với chiếc xe trắng (tỉ lệ 0,5; viền trái 0; viền trên 12):

- x₁ = (363,8 − 0) ÷ 0,5 = 727,6;  y₁ = (142,8 − 12) ÷ 0,5 = 261,6;
- x₂ = (380,8 − 0) ÷ 0,5 = 761,6;  y₂ = (165,8 − 12) ÷ 0,5 = 307,6.

Hệ thống trả về đúng khung (727,6; 261,6; 761,7; 307,7), sai khác 0,1 do làm tròn khi in.

## 6.6. Kết quả

Đến đây phần việc của mô hình kết thúc: 121 khung, mỗi khung kèm điểm tin cậy. Phần còn lại là thuật toán của hệ thống, không phải của mô hình (xem tài liệu “Giải thích mô hình, nghiệp vụ và thuật toán”, Chương 5): gán từng xe vào ô đỗ phù hợp nhất, chống nhiễu qua nhiều khung hình, rồi vẽ kết quả (Hình 6.3).

![Hình 6.3. Kết quả cuối cùng do hệ thống vẽ: 121 khung xe và 119/315 ô đỗ có xe](../minh_hoa_yolo/img/bai_ket_qua.jpg){w=15}

# 7. Giai đoạn học: mô hình biết bằng cách nào

Các chương trước nói “ô hàng 20, cột 47 báo điểm 0,84”. Câu hỏi tự nhiên là: **làm sao ô đó biết chỗ nó có xe?** Câu trả lời: không ai lập trình điều đó. Mô hình **học** từ ảnh có nhãn, bằng cách lặp đi lặp lại năm việc: đoán, giao việc, đo lỗi, sửa trọng số, rồi đoán lại.

## 7.1. Dữ liệu có nhãn

Mỗi ảnh huấn luyện đi kèm một tệp nhãn do người làm. Mỗi dòng của tệp là một chiếc xe, gồm năm số: lớp, rồi tâm x, tâm y, rộng, cao, tất cả chia theo kích thước ảnh nên nằm trong khoảng 0 tới 1. Ví dụ dòng nhãn của chiếc xe trắng:

```
0 0.583594 0.397917 0.023438 0.059722
```

Đổi ra điểm ảnh trên ảnh gốc 1280 × 720: tâm x = 0,583594 × 1280 ≈ 747; tâm y = 0,397917 × 720 ≈ 286,5; rộng = 0,023438 × 1280 = 30; cao = 0,059722 × 720 = 43. Khung nhãn là (732, 265) tới (762, 308). Khung mô hình đoán ở mục 6.5 trùng với khung nhãn này ở mức IoU 0,79: khung người vẽ hơi nhỏ hơn khung mô hình đoán.

Table: Bảng 7.1. Dữ liệu huấn luyện của ba mô hình {w=22,26,26,26}
| | Tìm ô tô | Tìm biển số | Đọc ký tự |
|---|---|---|---|
| Bộ dữ liệu | PUCPR+ | LP_detection | OCR biển số |
| Ảnh huấn luyện | 100 ảnh, 12.941 xe | 2.618 ảnh, 2.795 biển | 2.542 ảnh, 21.265 ký tự |
| Ảnh kiểm định | 25 ảnh | tách riêng trong bộ dữ liệu | tách riêng trong bộ dữ liệu |

## 7.2. Bắt đầu từ một mô hình đã biết nhìn

Mô hình không học từ con số trắng. Nó bắt đầu từ trọng số Ultralytics đã huấn luyện sẵn trên bộ ảnh COCO (khoảng 118 nghìn ảnh, 80 loại vật). Những lớp đầu của mô hình đó đã biết tìm cạnh, góc, hình khối, là những thứ dùng được cho mọi loại ảnh. Việc của đồ án là dạy tiếp cho nó nhận ra **ô tô nhìn từ trên cao, rất nhỏ**. Cách làm này gọi là **học chuyển giao**.

Học tiếp là bắt buộc: YOLOv8m gốc chỉ tìm được 2,5% số xe trong ảnh bãi (Recall 0,025), vì ảnh COCO chủ yếu chụp xe ngang tầm mắt và to.

## 7.3. Một bước học gồm năm việc

1. **Đoán.** Lấy một lô 4 ảnh (mô hình ô tô; hai mô hình biển số dùng lô 16 ảnh), cho qua mạng như giai đoạn chạy. Lúc học, ảnh của mô hình ô tô được đưa về khung vuông 640 × 640, nên mỗi ảnh có 80 × 80 + 40 × 40 + 20 × 20 = 8.400 ô báo điểm và khung.
2. **Giao việc** (mục 7.4): với mỗi chiếc xe trong nhãn, chọn những ô phải chịu trách nhiệm báo xe đó, và đặt điểm mục tiêu cho từng ô.
3. **Đo lỗi** (mục 7.5): so điều các ô báo với điều chúng phải báo, gộp thành một con số lỗi.
4. **Sửa trọng số** (mục 7.6): chỉnh từng trọng số một chút theo hướng làm lỗi giảm.
5. **Lặp lại** với lô ảnh tiếp theo.

## 7.4. Giao ô phụ trách cho từng xe

Đây là bước trả lời trực tiếp câu hỏi “ô nào phải báo xe nào”. Ultralytics dùng bộ giao việc tên **TaskAlignedAssigner**, làm như sau với từng chiếc xe trong nhãn:

1. **Ứng viên**: mọi ô, ở cả ba lưới, có **tâm nằm bên trong khung nhãn** của xe. Ở bản 8.4.231, xe có cạnh nhỏ hơn 16 điểm ảnh được nới tạm khung ra 16 điểm ảnh ở bước này, để luôn có ứng viên.
2. **Chấm điểm khớp** cho từng ứng viên, dựa trên chính điều ô đó đang đoán:

$$ điểm khớp = √s × u⁶ | (7.1)

   trong đó s là điểm “ô tô” ô đang báo, u là độ trùng CIoU giữa khung ô đoán và khung nhãn. CIoU là IoU có trừ thêm phần phạt khi tâm hai khung lệch nhau và khi tỉ lệ rộng/cao khác nhau. Số mũ 6 làm cho độ khớp của khung quan trọng hơn hẳn điểm.
3. **Chọn tối đa 10 ứng viên** có điểm khớp cao nhất. Nếu một ô được hai xe cùng chọn, ô đó thuộc về xe mà khung nó đoán trùng nhiều hơn.
4. **Đặt điểm mục tiêu**: ô được chọn phải báo một điểm tỉ lệ với điểm khớp của nó; ô khớp nhất phải báo đúng bằng độ trùng cao nhất đạt được với xe đó. Mọi ô không được chọn phải báo **0**.

Nhờ cách giao việc này, ô đang đoán khung tốt nhất được dạy báo điểm cao nhất. Lần sau nó càng đoán tốt hơn và càng được dạy báo cao hơn: một vòng tự củng cố. Đó là lý do lúc chạy, điểm cao luôn rơi vào những ô nằm giữa xe.

Hình 7.1 chạy đúng bộ giao việc này (mã của bản 8.4.231, cùng thông số dùng khi huấn luyện: tối đa 10 ô, số mũ 0,5 và 6) trên ảnh bãi, với các khung nhãn thật và điều mô hình đã học xong đang đoán:

- **Bên trái, lúc học**: số trong ô là điểm mà ô đó **bị bắt phải báo**. Với chiếc xe trắng (khung nhãn 15 × 21 điểm ảnh trên ảnh 640 × 384), có 6 ô của lưới ô 8 và 1 ô của lưới ô 16 được giao, với điểm mục tiêu từ 0,68 tới 0,82. Các ô khác phải báo 0.
- **Bên phải, lúc chạy**: không có nhãn, số trong ô là điểm ô **tự báo**. Các ô nằm trên xe tự báo điểm cao, ô mặt đường báo 0. Ô viền xanh (hàng 20, cột 47) được dạy báo 0,75 và tự báo 0,84.

![Hình 7.1. Cùng một vùng của lưới ô 8. Trái: lúc học, khung nhãn do người vẽ (xanh lá) và điểm mỗi ô phải báo. Phải: lúc chạy, điểm mỗi ô tự báo và khung tìm được (vàng)](../minh_hoa_yolo/img/bai_hoc_va_chay.png){w=16}

Trên cả ảnh bãi, bộ giao việc giao 757 ô của lưới ô 8 cho các xe; lúc chạy, 702 ô của lưới ô 8 tự báo điểm từ 0,35. Hai con số xấp xỉ nhau: mô hình đã học được gần đúng điều nó được dạy.

## 7.5. Đo lỗi

Lỗi của một lô ảnh là tổng có trọng số của ba phần:

$$ Lỗi = 7,5 × L_khung + 0,5 × L_điểm + 1,5 × L_phiếu | (7.2)

- **L_điểm** (entropy chéo nhị phân): so điểm mỗi ô báo với điểm mục tiêu, tính trên **mọi ô** (8.400 ô mỗi ảnh). Phần này dạy ô trên xe báo cao, và dạy hàng nghìn ô mặt đường báo 0.
- **L_khung** = 1 − CIoU: khung ô đoán lệch khung nhãn bao nhiêu. Chỉ tính cho các ô được giao.
- **L_phiếu** (DFL): dạy 16 phiếu bầu ở mục 5.3 dồn vào hai giá trị kề khoảng cách đúng. Ví dụ khoảng cách đúng là 1,6 ô thì 40% phiếu nên ở giá trị 1 và 60% ở giá trị 2. Chỉ tính cho các ô được giao.

Các hệ số 7,5; 0,5 và 1,5 là mặc định của Ultralytics, đồ án giữ nguyên. Lỗi bằng 0 nghĩa là mọi ô báo đúng như được dạy; thực tế lỗi giảm dần chứ không về 0 (Bảng 7.2).

## 7.6. Sửa trọng số

Mỗi trọng số trong 25,9 triệu trọng số góp một chút vào lỗi. Thuật toán **lan truyền ngược** tính được, với từng trọng số, nếu tăng nó lên một chút thì lỗi tăng hay giảm và nhiều bao nhiêu (gọi là **độ dốc** hay gradient). Sau đó mỗi trọng số được dịch một bước nhỏ **ngược chiều độ dốc**, để lỗi giảm. Giống người đi xuống núi trong sương mù: không thấy chân núi, nhưng cảm được chỗ đang đứng dốc về phía nào và bước một bước nhỏ về phía đó.

Thông số thật của mô hình ô tô:

- Bộ tối ưu **AdamW** do Ultralytics tự chọn (chế độ `optimizer: auto`). Độ lớn mỗi bước sửa (**tốc độ học**) tăng dần từ 0 trong vài epoch đầu (giai đoạn khởi động) lên 0,002, rồi giảm đều; ở epoch cuối chỉ còn khoảng 0,00006, để cuối quá trình chỉ tinh chỉnh nhẹ.
- Sau giai đoạn khởi động, Ultralytics cộng dồn lỗi của khoảng **64 ảnh** (16 lô 4 ảnh) rồi mới sửa trọng số một lần, để mỗi lần sửa dựa trên đủ nhiều ví dụ. Hai mô hình biển số dùng lô 16 ảnh nên cộng dồn 4 lô.

## 7.7. Tăng cường dữ liệu

100 ảnh là ít. Để mô hình không học thuộc lòng, mỗi lần đưa vào, ảnh được biến đổi ngẫu nhiên, nên không lần nào giống lần nào:

- **Ghép 4 ảnh thành 1** (mosaic): xe xuất hiện ở đủ vị trí, đủ bối cảnh. Tắt ở 10 epoch cuối để mô hình quen lại ảnh nguyên vẹn.
- **Lật ngang** với xác suất 50%. Riêng mô hình ký tự không lật, vì lật làm chữ thành hình khác.
- **Đổi màu sắc, độ bão hoà, độ sáng**: giả lập nắng, râm, chiều tối.
- **Dịch chuyển** tới 10% và **co giãn** tới 50%: xe to nhỏ khác nhau.

## 7.8. Mô hình giỏi dần qua các epoch

Một **epoch** là một lượt học hết toàn bộ ảnh huấn luyện. Mô hình ô tô học 50 epoch: mỗi ảnh được nhìn 50 lần, mỗi lần một biến đổi khác. Sau mỗi epoch, Ultralytics kiểm tra mô hình trên 25 ảnh kiểm định mà nó không được học (Bảng 7.2).

Table: Bảng 7.2. Mô hình ô tô qua các epoch (theo tệp results.csv của lần huấn luyện) {w=11,12,12,14,14,16,21}
| Epoch | Lỗi khung | Lỗi điểm | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|---|---|---|
| 1 | 1,898 | 1,956 | 0,679 | 0,918 | 0,858 | 0,482 |
| 2 | 1,762 | 0,947 | 0,749 | 0,939 | 0,899 | 0,450 |
| 5 | 1,705 | 0,863 | 0,820 | 0,930 | 0,910 | 0,463 |
| 10 | 1,533 | 0,696 | 0,899 | 0,950 | 0,944 | 0,526 |
| 20 | 1,414 | 0,580 | 0,965 | 0,971 | 0,991 | 0,617 |
| 30 | 1,349 | 0,530 | 0,978 | 0,962 | 0,983 | 0,613 |
| 40 | 1,302 | 0,501 | 0,978 | 0,963 | 0,992 | 0,632 |
| 50 | 1,256 | 0,543 | 0,977 | 0,966 | 0,992 | 0,639 |

Cách đọc bảng:

- **Lỗi** (tính trên ảnh huấn luyện) giảm dần: mô hình báo ngày càng gần điều nó được dạy.
- **Precision**: trong các khung mô hình báo, bao nhiêu phần là xe thật. **Recall**: trong các xe thật, mô hình tìm được bao nhiêu phần.
- **mAP@0.5**: điểm tổng hợp của Precision và Recall ở mọi ngưỡng tin cậy, coi khung là đúng khi IoU từ 0,5. **mAP@0.5:0.95** khắt khe hơn: lấy trung bình ở 10 ngưỡng IoU từ 0,5 tới 0,95, nên đòi khung phải khớp rất sát.
- Ngay epoch 1, mAP@0.5 đã đạt 0,858 nhờ học chuyển giao. Từ epoch 20, kết quả gần như đứng yên: mô hình đã học gần hết những gì 100 ảnh có thể dạy. Thỉnh thoảng có epoch kém đi một chút (như epoch 3, mAP@0.5 0,788), là dao động bình thường khi trọng số còn đang đổi nhiều.

Các số trong bảng do Ultralytics đo lúc huấn luyện với ngưỡng tin cậy rất thấp, nên khác một chút so với số đánh giá trong báo cáo (ngưỡng 0,35; Precision 0,979, Recall 0,971, mAP@0.5 0,988 trên cùng 25 ảnh).

Hai mô hình biển số đi theo cùng quy trình. Mô hình đọc ký tự xuất phát thấp hơn vì phải học 30 lớp mới (mAP@0.5 0,447 ở epoch 1), nhưng tăng rất nhanh: 0,932 ở epoch 3 và 0,982 ở epoch 20.

## 7.9. Chọn trọng số tốt nhất

Sau mỗi epoch, Ultralytics ghi lại trọng số nếu điểm **mAP@0.5:0.95** trên tập kiểm định là cao nhất từ trước tới giờ. Tệp `best.pt` hệ thống dùng là trọng số của epoch tốt nhất:

- mô hình ô tô: epoch 45 (mAP@0.5:0.95 = 0,643);
- mô hình biển số: epoch 13 (0,697);
- mô hình ký tự: epoch 20 (0,749).

Thời gian học trên CPU của máy đồ án: khoảng 1,9 giờ (ô tô), 2,1 giờ (biển số) và 1,8 giờ (ký tự).

**Giới hạn cần biết.** Mô hình ô tô học từ 100 ảnh của cùng một camera trong bộ PUCPR+, nên rất giỏi với góc nhìn đó. Lắp camera ở góc khác hẳn (thấp hơn, nghiêng hơn) thì nên gán nhãn thêm vài chục ảnh của camera mới và huấn luyện tiếp.

# 8. Hai mô hình YOLOv8n đọc biển số

Đọc biển số dùng **hai lần** đúng thuật toán đã giải thích, nối tiếp nhau.

## 8.1. Mô hình thứ nhất: tìm biển số

Ảnh camera cổng 472 × 303 điểm ảnh được thu nhỏ về 320 × 224 (mục 3.1). Ba lưới có 40 × 28 + 20 × 14 + 10 × 7 = **1.470 ô**. Với ảnh ví dụ, 9 ô (đều ở lưới ô 8) báo biển số với điểm từ 0,1; sau ngưỡng 0,4 và NMS còn đúng **1 biển số**.

![Hình 8.1. Ảnh camera cổng CarLongPlate405.jpg, 472 × 303 điểm ảnh](../minh_hoa_yolo/img/cong_goc.jpg){w=8}

## 8.2. Mô hình thứ hai: tìm từng ký tự

1. **Cắt vùng biển**: lấy khung biển số, nới thêm mỗi bên 6% chiều rộng và 12% chiều cao để không mất nét chữ sát viền, được vùng 128 × 42 điểm ảnh.
2. **Phóng to** vùng này lên 256 × 84 (tỉ lệ 2), thêm viền thành 256 × 96. Ba lưới có 32 × 12 + 16 × 6 + 8 × 3 = **504 ô**.
3. **Mỗi ô báo 30 điểm**, mỗi ký tự một điểm, cộng bốn khoảng cách. Ô chọn ký tự có điểm cao nhất.
4. **Lọc và bỏ trùng**: 77 khung có điểm từ 0,1; 70 khung từ ngưỡng 0,35; sau NMS còn **8 ký tự**. Ở mô hình này NMS so **mọi lớp với nhau** (chế độ `agnostic_nms`): nếu cùng một chỗ có khung “8” và khung “B” chồng nhau, chỉ khung điểm cao hơn được giữ, vì một chỗ trên biển chỉ có một ký tự.

![Hình 8.2. Ảnh biển số đưa vào mô hình ký tự (256 × 96, phóng to 4 lần). Số xanh trên khung: thứ tự đọc; dưới khung: ký tự và điểm tin cậy](../minh_hoa_yolo/img/pdf_ky_tu.png){w=15}

Ký tự trong ảnh này cao khoảng 35 điểm ảnh, gần gấp đôi một chiếc xe trong ảnh bãi (khoảng 21 điểm ảnh), lại đứng thưa và rõ nét. Đó là lý do mô hình nhỏ YOLOv8n đã đủ (Chương 9).

## 8.3. Ghép ký tự thành chuỗi

Mô hình chỉ trả về 8 khung ký tự, **không theo thứ tự nào**. Phần ghép chuỗi là thuật toán của hệ thống (`app/plate_text.py`), không phải của mô hình:

1. Bỏ ký tự trùng chỗ (hai khung có IoU từ 0,6).
2. Chia dòng theo chiều dọc: biển này chỉ có một dòng, vì khoảng cách dọc giữa các ký tự nhỏ hơn nửa chiều cao ký tự.
3. Sắp từ trái sang phải: 5, 1, F, 0, 6, 5, 3, 2 → chuỗi **51F06532**.
4. Kiểm tra định dạng biển Việt Nam: 2 số (51), sê-ri (F), 5 số (06532). Hợp lệ.
5. Hiển thị **51F-065.32**. Độ tin cậy của cả biển là độ tin cậy **thấp nhất** trong các ký tự: 0,82 (chữ số 1), vì biển chỉ đáng tin bằng ký tự yếu nhất của nó.

# 9. YOLOv8m và YOLOv8n khác nhau ở đâu

## 9.1. Cùng kiến trúc, khác độ rộng và độ sâu

YOLOv8n và YOLOv8m có **đúng cùng 23 lớp**, cùng cách nối, cùng ba lưới, cùng cách học. Chúng chỉ khác hai hệ số:

- **Độ rộng**: số bộ lọc (số kênh) mỗi lớp. YOLOv8m có số kênh gấp 3 lần YOLOv8n ở lớp đầu (48 so với 16) và khoảng 2,25 lần ở lớp cuối (576 so với 256).
- **Độ sâu**: số lần lặp khối nhỏ trong mỗi khối C2f. Ở phần xương sống, YOLOv8m lặp 2, 4, 4, 2 lần; YOLOv8n lặp 1, 2, 2, 1 lần.

Table: Bảng 9.1. Số trọng số theo từng phần (đếm trên tệp của đồ án) {w=28,24,24,24}
| Phần | YOLOv8n (mô hình biển số) | YOLOv8m (mô hình ô tô) | m gấp n |
|---|---|---|---|
| Xương sống (lớp 0–9) | 1.272.656 | 11.855.856 | 9,3 lần |
| Cổ (lớp 10–21) | 986.880 | 10.224.768 | 10,4 lần |
| Đầu (lớp 22) | 878.467 | 3.776.275 | 4,3 lần |
| **Tổng** | **3.138.003** | **25.856.899** | **8,2 lần** |
| Phép tính mỗi ảnh 640 | 8,9 tỉ | 79,1 tỉ | 8,9 lần |

Nhiều bộ lọc hơn nghĩa là mỗi lớp tìm được nhiều loại đặc trưng hơn; lặp nhiều hơn nghĩa là mỗi đặc trưng được lọc kỹ hơn. Đổi lại, YOLOv8m tính nhiều gấp gần 9 lần.

## 9.2. Vì sao chọn m cho bãi, n cho biển số

Table: Bảng 9.2. Lý do chọn cỡ mô hình {w=22,39,39}
| | Ô tô trong bãi → YOLOv8m | Biển số, ký tự → YOLOv8n |
|---|---|---|
| Vật cần tìm | Rất nhỏ (khoảng 17 × 23 điểm ảnh trên ảnh đưa vào), 100–300 xe đứng sát nhau | To, rõ, thưa (ký tự cao khoảng 35 điểm ảnh); một biển mỗi ảnh |
| Cái giá của một lỗi | Sót một xe là báo sai một ô, có thể dẫn người lái tới ô đã có xe | Đọc sai thì nhân viên xem lại; độ chính xác đã gần tối đa (mAP@0.5 0,989 và 0,982) |
| Yêu cầu tốc độ | Chạy 10 giây một lần, trạng thái bãi đổi theo phút | Xe đang chờ ở cổng, mỗi lượt chạy hai mô hình liền nhau |
| Thời gian đo (23/12/2026, máy đang chạy ứng dụng) | YOLOv8m ảnh bãi: khoảng 1,16 giây (YOLOv8n: 0,19 giây) | Hai bước YOLOv8n: khoảng 0,23 giây (nếu dùng YOLOv8m: khoảng 0,87 giây) |

Tóm lại: ở bãi xe, độ chính xác quan trọng hơn tốc độ và vật rất khó, nên dùng mô hình lớn hơn; ở cổng thì ngược lại.

Đồ án chưa huấn luyện thử YOLOv8n trên PUCPR+ để so độ chính xác trực tiếp với YOLOv8m. Lựa chọn dựa trên đặc điểm dữ liệu, số liệu công bố của Ultralytics trên COCO, yêu cầu của đề cương và kết quả đạt được. So sánh trực tiếp là một hướng phát triển.

# 10. Tóm tắt và câu hỏi thường gặp

## 10.1. Tóm tắt trong năm câu

1. Ảnh là một bảng số; ảnh được thu nhỏ về cỡ lúc học (640 cho bãi xe) để chạy nhanh và đúng.
2. Mạng gồm hàng chục lớp phép lọc. Các bộ lọc do máy tự học, đi từ cạnh, góc tới hình chiếc xe; ảnh co dần, số kênh tăng dần.
3. Phần cổ trộn chi tiết với ý nghĩa, tạo ba lưới ô 8, 16 và 32. Mỗi ô báo điểm tin cậy và bốn khoảng cách tới cạnh khung.
4. Giữ khung có điểm từ ngưỡng (0,35), bỏ khung trùng bằng NMS (IoU lớn hơn 0,5), đổi toạ độ về ảnh gốc: từ 5.040 ô ra 121 xe.
5. Mô hình biết “ô nào có xe” vì đã học từ ảnh có nhãn: ô có tâm nằm trong xe và đoán khớp nhất được dạy báo cao, mọi ô khác được dạy báo 0. Lỗi được giảm dần bằng cách chỉnh hàng triệu trọng số qua 50 epoch.

## 10.2. Câu hỏi thường gặp khi bảo vệ

**Hỏi: YOLO là gì, vì sao gọi là một giai đoạn?** Đáp: You Only Look Once. Mạng nhìn cả ảnh một lần và mọi ô cùng báo khung trong lần đó, không có bước đề xuất vùng riêng như các mô hình hai giai đoạn (Faster R-CNN). Vì vậy nhanh, chạy được trên CPU.

**Hỏi: “Không dùng khung mẫu” (anchor-free) là gì?** Đáp: mỗi ô đoán thẳng bốn khoảng cách tới bốn cạnh khung, thay vì chỉnh vài khung mẫu có sẵn. Không phải chọn trước cỡ khung mẫu, hợp với xe rất nhỏ như trong ảnh bãi.

**Hỏi: Vì sao có ba lưới ô?** Đáp: lưới ô 8 dành cho vật nhỏ và vật đứng sát nhau; lưới ô 16 và 32 cho vật to (một ô lưới 8 chỉ với tới 120 điểm ảnh mỗi phía). Ở ảnh bãi, lưới ô 8 làm gần như toàn bộ việc.

**Hỏi: Điểm tin cậy 0,84 có phải xác suất 84% không?** Đáp: không hẳn. Lúc học, ô được dạy báo một số gần bằng độ trùng giữa khung nó đoán và khung thật. Điểm cao nghĩa là vừa chắc có xe, vừa khung khớp.

**Hỏi: Vì sao ngưỡng 0,35?** Đáp: đã thử các ngưỡng từ 0,25 tới 0,5 trên 25 ảnh kiểm tra. Ngưỡng 0,35 cho F1 gần như cao nhất và sai số đếm xe thấp nhất (3,44 xe mỗi ảnh). Ngưỡng thấp hơn thì thừa khung trùng, cao hơn thì sót xe (Bảng 6.1).

**Hỏi: NMS ngưỡng 0,5 có xoá nhầm xe đỗ sát nhau không?** Đáp: không. Hai xe thật trong ảnh bãi chồng nhau nhiều nhất chỉ IoU 0,175; các khung trùng của cùng một xe chồng nhau 0,94 tới 0,98.

**Hỏi: Vì sao chỉ 100 ảnh mà mô hình đúng tới 98,67% trạng thái ô?** Đáp: ba lý do. Mỗi ảnh có khoảng 130 xe, tổng cộng 12.941 xe để học. Mô hình bắt đầu từ trọng số COCO đã biết nhìn (học chuyển giao). Mỗi ảnh được biến đổi ngẫu nhiên ở mỗi lần học (tăng cường dữ liệu). Đổi lại, mô hình quen với góc nhìn camera của PUCPR+.

**Hỏi: Mô hình có “hiểu” ô tô là gì không?** Đáp: không. Nó chỉ học được những mẫu con số (cạnh, màu, hình khối) hay đi cùng với những khung người đã vẽ. Vì vậy nó cần dữ liệu giống với ảnh lúc chạy.

**Hỏi: mAP@0.5 và mAP@0.5:0.95 khác nhau thế nào?** Đáp: mAP@0.5 coi khung đúng khi trùng khung thật từ 50%; mAP@0.5:0.95 lấy trung bình ở 10 mức trùng từ 50% tới 95%, nên khắt khe hơn về độ khớp. Ultralytics chọn `best.pt` theo mAP@0.5:0.95.

**Hỏi: Epoch, lô (batch), tốc độ học là gì?** Đáp: epoch là một lượt học hết ảnh huấn luyện; lô là số ảnh đưa vào cùng lúc (4 với mô hình ô tô); tốc độ học là độ lớn mỗi bước sửa trọng số (tăng dần lên 0,002 trong vài epoch đầu, rồi giảm dần).

# Phụ lục. Bảng thuật ngữ

Table: Bảng P.1. Thuật ngữ dùng trong tài liệu {w=32,68}
| Thuật ngữ | Nghĩa trong tài liệu này |
|---|---|
| Điểm ảnh (pixel) | Ô vuông nhỏ nhất của ảnh, một màu, lưu bằng 3 số Đỏ, Lục, Lam từ 0 tới 255 |
| Letterbox | Thu nhỏ giữ tỉ lệ rồi thêm viền cho đủ khuôn |
| Phép lọc, tích chập | Nhân cửa sổ điểm ảnh với bộ lọc rồi cộng lại; trượt khắp ảnh |
| Bộ lọc, trọng số | Các con số mô hình tự học; YOLOv8m có 25,9 triệu, YOLOv8n có 3,1 triệu |
| Bản đồ đặc trưng, kênh | Ảnh kết quả của một bộ lọc; số kênh là số bản đồ ở một lớp |
| Bước nhảy | Số điểm ảnh cửa sổ dịch mỗi lần; bước nhảy 2 làm ảnh co một nửa |
| Xương sống, cổ, đầu | Ba phần của mạng: trích đặc trưng, trộn đặc trưng, dự đoán |
| Ô lưới 8, 16, 32 | Ô vuông tưởng tượng cạnh 8, 16, 32 điểm ảnh; mỗi ô báo một khung |
| Điểm tin cậy | Số 0 tới 1 ô báo cho mỗi lớp; càng cao càng chắc và khung càng khớp |
| DFL | Cách đoán khoảng cách bằng 16 phiếu bầu, lấy trung bình có trọng số |
| Ngưỡng tin cậy | Điểm tối thiểu để giữ một khung (0,35 ô tô; 0,4 biển số; 0,35 ký tự) |
| IoU | Độ trùng của hai khung: phần chung chia phần gộp |
| NMS | Giữ khung điểm cao nhất, bỏ các khung trùng nó quá 0,5 |
| Nhãn | Khung do người vẽ sẵn trên ảnh huấn luyện |
| Học chuyển giao | Bắt đầu học từ mô hình đã huấn luyện trên bộ ảnh lớn (COCO) |
| Bộ giao việc (TaskAlignedAssigner) | Chọn những ô phải báo mỗi vật thật và điểm mục tiêu của chúng |
| Lỗi (hàm mất mát) | Con số đo mô hình báo sai bao nhiêu so với điều được dạy |
| Lan truyền ngược, độ dốc | Cách tính mỗi trọng số nên tăng hay giảm để lỗi giảm |
| Epoch, lô | Một lượt học hết ảnh; số ảnh đưa vào cùng lúc |
| Precision, Recall | Tỉ lệ khung báo ra là đúng; tỉ lệ vật thật được tìm thấy |
| mAP | Điểm tổng hợp độ chính xác của mô hình phát hiện vật |
