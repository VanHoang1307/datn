[[COVER]]

[[TOC]]

[[MAIN]]

# 1. Giới thiệu

Tài liệu này giải thích bốn nội dung của hệ thống TLU Smart Parking mà hội đồng thường hỏi khi bảo vệ:

1. **Nghiệp vụ của bài toán:** các bên tham gia, các quy trình từ lúc xe vào cổng tới lúc xe ra và trả phí, các quy tắc nghiệp vụ và cách xử lý tình huống ngoại lệ (Chương 2).
2. **Lý do dùng YOLOv8, cụ thể là YOLOv8m cho ô tô trong bãi và YOLOv8n cho biển số** (Chương 3).
3. **Công thức tính tiền gửi xe** kèm ví dụ tính từng bước (Chương 4).
4. **Từng thuật toán trong hệ thống:** mục đích, đầu vào, đầu ra, các bước, công thức, ví dụ và vị trí trong mã nguồn (Chương 5).

Số liệu đánh giá lấy từ Chương 4 của báo cáo và các tệp `reports/*.json`. Các ví dụ tính tiền, tính đường đi và đọc biển số được chạy bằng chính mã nguồn của hệ thống, nên khớp với kết quả chương trình. Máy thử nghiệm dùng CPU Intel Core i5-6300U (2 nhân), không có GPU.

Hệ thống giải bốn bài toán con, tóm tắt trong Bảng 1.1.

Table: Bảng 1.1. Bốn bài toán con và kỹ thuật sử dụng {w=20,46,34}
| Bài toán con | Kỹ thuật chính | Mô-đun mã nguồn |
|---|---|---|
| Giám sát chỗ trống | YOLOv8m phát hiện ô tô; gán xe vào vùng ô đỗ; chống nhiễu; cảnh báo có độ trễ | `app/detector.py`, `app/occupancy.py`, `app/services.py` |
| Nhận dạng biển số tại cổng | Hai mô hình YOLOv8n (tìm biển số, tìm ký tự); ghép ký tự thành chuỗi; đối chiếu bằng khoảng cách Levenshtein | `app/plate_reader.py`, `app/plate_text.py`, `app/gate.py` |
| Thu phí gửi xe | Bảng giá theo đối tượng; tính theo thời gian gửi, có thời gian miễn phí ban đầu và mức trần | `app/fees.py` |
| Điều hướng tới chỗ trống | Đồ thị đường đi trong bãi; thuật toán Dijkstra; chiếu điểm lên đoạn thẳng; tích có hướng để xác định hướng rẽ | `app/guide.py` |

# 2. Nghiệp vụ của bài toán

## 2.1. Bối cảnh và mục tiêu

Bãi đỗ ô tô trong khuôn viên trường phục vụ giảng viên, cán bộ nhân viên, sinh viên và khách. Việc trông giữ hiện làm thủ công, nên gặp bốn khó khăn:

- Không biết tức thời bãi còn bao nhiêu chỗ và chỗ trống nằm ở đâu; không có số liệu để biết giờ cao điểm; khi bãi gần đầy không có cảnh báo trước.
- Ghi xe ra vào và nhận biết xe lạ đều dựa vào quan sát của nhân viên.
- Thu phí gửi xe phải phát vé hoặc ghi giờ bằng tay, dễ sai và khó thống kê doanh thu.
- Người lái vào bãi phải tự đi vòng tìm chỗ trống.

Hệ thống đặt ra bốn mục tiêu tương ứng: (1) camera và YOLOv8m tự xác định trạng thái từng ô; (2) camera cổng đọc biển số để tự ghi lượt vào, ra và cảnh báo xe lạ; (3) tự tính phí khi xe ra theo đối tượng và thời gian gửi; (4) chỉ cho người lái ô trống gần nhất và đường đi tới đó.

## 2.2. Các bên tham gia

Table: Bảng 2.1. Các bên tham gia và vai trò {w=18,46,36}
| Bên tham gia | Vai trò trong nghiệp vụ | Quyền trên hệ thống |
|---|---|---|
| Quản trị viên | Quản lý bãi: khai báo khu vực, camera, vị trí đỗ, danh sách ô tô, tài khoản, bảng giá gửi xe; theo dõi doanh thu | Toàn bộ quyền của nhân viên, thêm quyền thêm, sửa, xoá danh mục và sửa bảng giá |
| Nhân viên bãi xe | Trực cổng: xử lý lượt vào, ra; thu tiền và xác nhận đã thu; kiểm tra xe lạ và các lượt không đọc được biển số; theo dõi Dashboard, cảnh báo | Xem mọi trang; yêu cầu nhận diện ngay; nhận dạng biển số ở cổng; bấm “Đã thu”. Không được sửa danh mục và bảng giá |
| Người lái xe | Vào cổng, xem ô được gợi ý, đỗ xe; ra cổng và trả phí | Không dùng tài khoản; xem Bảng chỉ dẫn trên màn hình đặt ở cổng (nhân viên đăng nhập và mở sẵn trang này) |
| Camera bãi | Cung cấp khung hình toàn bãi để xác định ô trống | Tác nhân hệ thống |
| Camera cổng | Cung cấp ảnh ô tô đi qua cổng để đọc biển số | Tác nhân hệ thống |

Người gửi xe được chia thành năm **đối tượng**. Đối tượng quyết định mức phí và được xác định từ biển số (Bảng 2.2).

Table: Bảng 2.2. Các đối tượng gửi xe {w=20,46,34}
| Đối tượng | Cách hệ thống xác định | Phí theo bảng giá mặc định |
|---|---|---|
| Giảng viên | Biển số có trong danh sách ô tô, trường “đối tượng” là giảng viên | Miễn phí |
| Cán bộ, nhân viên | Biển số có trong danh sách, đối tượng là cán bộ, nhân viên | Miễn phí |
| Sinh viên | Biển số có trong danh sách, đối tượng là sinh viên | 10.000 đ cho 4 giờ đầu, thêm 5.000 đ mỗi giờ, tối đa 30.000 đ mỗi 24 giờ |
| Khách đăng ký | Biển số có trong danh sách, đối tượng là khách | 25.000 đ cho 4 giờ đầu, thêm 10.000 đ mỗi giờ, tối đa 100.000 đ mỗi 24 giờ |
| Xe lạ | Biển số không có trong danh sách ô tô | 30.000 đ cho 4 giờ đầu, thêm 10.000 đ mỗi giờ, tối đa 120.000 đ mỗi 24 giờ |

Mọi đối tượng trả phí đều được miễn nếu ra trong 10 phút đầu. Bảng giá chỉ để minh hoạ; quản trị viên sửa được trên trang Thu phí.

![Hình 2.1. Biểu đồ use case tổng quát](../hinh/usecase_tong_quat.png){w=15.5}

## 2.3. Quy trình nghiệp vụ tổng thể

Hình 2.2 mô tả vòng đời của một lượt gửi xe. Hệ thống có hai luồng chạy song song:

- **Luồng giám sát bãi** (cột giữa) chạy liên tục: cứ mỗi chu kỳ (10 giây khi chạy bằng `start_demo`), camera bãi chụp một khung hình, YOLOv8m tìm ô tô và hệ thống cập nhật trạng thái 315 ô. Luồng này không phụ thuộc từng lượt xe.
- **Luồng cổng** (cột trái và phải) chạy mỗi khi có xe qua cổng: đọc biển số, ghi lượt; xe vào thì được gợi ý chỗ, xe ra thì được tính phí.

Hai luồng gặp nhau ở hai chỗ: **điều hướng** dùng trạng thái ô do luồng giám sát cập nhật để chọn ô trống; **thu phí** ghép lượt ra với lượt vào của cùng biển số để tính thời gian gửi.

![Hình 2.2. Vòng đời một lượt gửi xe](../hinh/vong_doi_luot_gui_xe.png)

## 2.4. Các quy trình chi tiết

### 2.4.1. QT01 – Khai báo và chuẩn bị (quản trị viên)

1. Khai báo **khu vực** bãi đỗ và ngưỡng cảnh báo gần đầy (khu thử nghiệm đặt 85%).
2. Khai báo **camera** của khu vực: loại nguồn (thư mục ảnh, tệp video, camera IP qua RTSP, webcam) và địa chỉ nguồn.
3. Khai báo **vị trí đỗ**: mã ô và vùng ô là một đa giác trên ảnh camera, toạ độ chuẩn hoá 0..1. Bãi thử nghiệm có 315 ô được sinh tự động từ dữ liệu (mục 5.3).
4. Nhập **danh sách ô tô** đăng ký: biển số, chủ xe, đối tượng, hãng, màu.
5. Kiểm tra **bảng giá** gửi xe theo đối tượng.
6. Tạo **tài khoản** cho nhân viên.
7. Khai báo **sơ đồ đường đi** của bãi (tệp `data/duong_di_pucpr.json`): các điểm giao, các làn xe và làn phục vụ từng hàng ô (mục 5.12).

### 2.4.2. QT02 – Giám sát chỗ trống (hệ thống tự chạy)

1. Lấy khung hình kế tiếp của mỗi camera đang hoạt động.
2. YOLOv8m phát hiện mọi ô tô trong khung hình (độ tin cậy ≥ 0,35).
3. Gán mỗi ô tô vào ô đỗ phù hợp nhất; ô có xe được gán là “có xe”, còn lại là “trống” (mục 5.4).
4. Ô nào đổi trạng thái thì ghi một **sự kiện** “ô tô vào chỗ” hoặc “ô chuyển sang trống”.
5. Lưu **lần nhận diện** kèm ảnh kết quả có tô màu ô (đỏ: có xe, xanh: trống) và hộp ô tô.
6. Tính tỷ lệ lấp đầy và cập nhật cảnh báo (QT03).

Người dùng có thể bấm **Nhận diện ngay** hoặc tải ảnh lên để chạy ngay một lần ngoài chu kỳ. Hệ thống xử lý tuần tự theo từng camera nên hai yêu cầu cùng lúc không ghi đè trạng thái của nhau.

### 2.4.3. QT03 – Cảnh báo (hệ thống tự chạy)

- **Gần đầy:** mở khi tỷ lệ lấp đầy đạt ngưỡng của khu; chỉ đóng khi tỷ lệ giảm dưới ngưỡng trừ 5% (mục 5.6).
- **Đầy:** mở khi mọi ô đều có xe.
- **Lỗi camera:** mở khi không đọc được khung hình; tự đóng khi camera xử lý được khung hình trở lại. Một camera lỗi không làm dừng các camera khác.

Mỗi cảnh báo lưu thời điểm mở và thời điểm đóng, nên bảng cảnh báo đồng thời là lịch sử các giai đoạn bãi gần đầy, đầy.

### 2.4.4. QT04 – Xe vào cổng

1. Nhân viên chọn chiều **Xe vào** trên trang Cổng vào/ra; camera cổng cung cấp ảnh (tải ảnh lên hoặc lấy ảnh mẫu kế tiếp).
2. Hệ thống đọc biển số bằng hai mô hình YOLOv8n (mục 5.7, 5.8).
3. Đối chiếu biển số với danh sách ô tô (mục 5.9). Kết quả là một trong ba trạng thái:
  - **Xe đã đăng ký:** khớp đúng, hoặc lệch đúng một ký tự với duy nhất một xe (có ghi chú).
  - **Xe lạ:** biển số đúng định dạng nhưng không có trong danh sách. Trang hiện cảnh báo nổi bật; cảnh báo cũng hiện trên Dashboard trong 15 phút. Xe vẫn được vào.
  - **Không đọc được:** không thấy biển số hoặc chuỗi đọc được sai định dạng. Nhân viên kiểm tra bằng mắt.
4. Ghi **lượt vào**: thời điểm, biển số, ô tô khớp được, độ tin cậy, ảnh kết quả.
5. **Gợi ý chỗ:** chọn ô trống có đường đi ngắn nhất từ cổng, bỏ qua các ô đang giữ chỗ; giữ ô vừa gợi ý trong 10 phút (mục 5.12).
6. Hiện ô được gợi ý, đường đi vẽ trên ảnh bãi và các bước chỉ đường bằng lời, ví dụ: “Từ cổng chính đi theo lối vào → Rẽ phải vào đường trục bên phải → Rẽ trái vào làn A–B–C → Ô C20 ở bên trái (hàng C)”.

Bước 4 và 5 nằm trong cùng một giao dịch CSDL: lượt vào và gợi ý cùng được lưu hoặc cùng không được lưu.

### 2.4.5. QT05 – Hướng dẫn người lái đỗ xe

- **Bảng chỉ dẫn** được mở trên màn hình đặt ở cổng: tổng số chỗ trống, ô mời xe tiếp theo vào, danh sách làn xếp từ gần tới xa với số chỗ trống và mũi tên hướng rẽ; làn hết chỗ được làm mờ và ghi “HẾT”. Bảng tự làm mới mỗi 5 giây.
- Xe vào mà không qua camera cổng: nhân viên bấm **Gợi ý chỗ cho xe tiếp theo** trên Bảng chỉ dẫn.
- Người lái đỗ xe; ở chu kỳ giám sát kế tiếp, ô chuyển sang “có xe” nên không còn được gợi ý. Nếu người lái đỗ ô khác, ô đó cũng chuyển “có xe”, còn ô được gợi ý tự hết giữ chỗ sau 10 phút.

### 2.4.6. QT06 – Xe ra cổng và thu phí

1. Nhân viên chọn chiều **Xe ra**; hệ thống đọc biển số và đối chiếu như lúc vào.
2. Ghi **lượt ra**, rồi tìm lượt gần nhất trước đó của cùng biển số. Nếu lượt đó là lượt vào thì lấy làm giờ vào.
3. **Tính phí** theo bảng giá của đối tượng và thời gian gửi (Chương 4).
4. Lập **phiếu thu** ngay trong giao dịch ghi lượt ra: trạng thái “Chờ thu” nếu số tiền lớn hơn 0, ngược lại “Miễn phí” kèm ghi chú.
5. Nhân viên thu tiền rồi bấm **Đã thu**: phiếu chuyển sang “Đã thu”, lưu người thu và thời điểm thu. Phiếu đã thu hoặc miễn phí không thể xác nhận thu lần nữa (lỗi 409).
6. Doanh thu trong ngày tăng đúng số tiền vừa thu; Dashboard và trang Thu phí cập nhật.

### 2.4.7. QT07 – Theo dõi và thống kê

- **Dashboard** tự làm mới mỗi 5 giây: số ô, số ô có xe, số ô trống, tỷ lệ lấp đầy, sơ đồ 315 ô (ô đang giữ chỗ tô xanh dương), ảnh kết quả mới nhất, cảnh báo, thẻ tóm tắt cổng (lượt vào, ra, xe lạ, xe đang trong bãi, tiền đã thu hôm nay).
- **Lịch sử:** các lần nhận diện, sự kiện thay đổi trạng thái ô, lượt vào/ra; lọc theo thời gian, biển số, trạng thái.
- **Thống kê:** tỷ lệ lấp đầy trung bình theo giờ, giờ cao điểm, giờ vắng nhất (mục 5.14).
- **Thu phí:** tiền đã thu hôm nay, phiếu chờ thu, số lượt miễn phí, doanh thu 7 ngày, xe đang trong bãi kèm phí tạm tính; trang tự làm mới mỗi 10 giây.

## 2.5. Quy tắc nghiệp vụ

Table: Bảng 2.3. Quy tắc nghiệp vụ {w=9,71,20}
| Mã | Quy tắc | Áp dụng ở |
|---|---|---|
| QT-01 | Mỗi ô tô chỉ được tính cho một ô đỗ; ô có xe khi có ít nhất một ô tô được gán | Giám sát |
| QT-02 | Ô chỉ đổi trạng thái khi trạng thái mới lặp lại N khung hình liên tiếp (camera ảnh tĩnh: N = 1; camera video nên đặt 2–3) | Giám sát |
| QT-03 | Cảnh báo gần đầy mở khi tỷ lệ lấp đầy ≥ ngưỡng của khu, đóng khi tỷ lệ < ngưỡng − 5%; cảnh báo đầy khi mọi ô có xe | Cảnh báo |
| QT-04 | Camera lỗi không làm dừng hệ thống; cảnh báo lỗi camera tự đóng khi camera chạy lại | Cảnh báo |
| QT-05 | Biển số đọc được phải đúng định dạng biển số Việt Nam; sai định dạng thì ghi “Không đọc được” | Cổng |
| QT-06 | Khớp đúng biển số: xe đã đăng ký. Lệch đúng 1 ký tự với duy nhất 1 xe: khớp gần đúng, vẫn là xe đã đăng ký. Còn lại: xe lạ | Cổng |
| QT-07 | Xe lạ vẫn được vào; hệ thống cảnh báo để nhân viên kiểm tra | Cổng |
| QT-08 | Một xe đang trong bãi khi lượt gần nhất của biển số đó là lượt vào | Cổng |
| QT-09 | Mỗi lượt vào được gợi ý ô trống có đường đi từ cổng ngắn nhất; bằng nhau thì chọn theo mã ô | Điều hướng |
| QT-10 | Ô vừa gợi ý được giữ chỗ 10 phút; ô đang giữ chỗ không được gợi ý cho xe khác | Điều hướng |
| QT-11 | Không còn ô trống chưa giữ chỗ thì báo hết chỗ, không gợi ý | Điều hướng |
| QT-12 | Phí tính theo đối tượng của chủ xe; biển số không có trong danh sách dùng giá “xe lạ” | Thu phí |
| QT-13 | Đối tượng trả phí ra trong g phút đầu (mặc định 10) được miễn phí | Thu phí |
| QT-14 | Lượt đầu h₀ giờ giá P₀; mỗi giờ vượt (làm tròn lên) giá p; không vượt trần C cho mỗi 24 giờ | Thu phí |
| QT-15 | Không tìm thấy lượt vào: thu một lượt P₀, ghi chú để nhân viên kiểm tra | Thu phí |
| QT-16 | Lượt ra không đọc được biển số: không lập phiếu, nhân viên thu thủ công | Thu phí |
| QT-17 | Chỉ phiếu “Chờ thu” mới được xác nhận “Đã thu”; mỗi phiếu thu một lần | Thu phí |
| QT-18 | Sửa bảng giá không làm thay đổi số tiền của phiếu đã lập; chỉ quản trị viên được sửa bảng giá | Thu phí |
| QT-19 | Doanh thu tính theo thời điểm thu tiền, không theo thời điểm xe ra | Thống kê |
| QT-20 | Mọi trang và API yêu cầu đăng nhập; sai mật khẩu 5 lần trong 5 phút thì tạm khoá đăng nhập tên đó | Bảo mật |

## 2.6. Trạng thái của các đối tượng nghiệp vụ

Table: Bảng 2.4. Trạng thái và cách chuyển trạng thái {w=16,36,48}
| Đối tượng | Trạng thái | Chuyển trạng thái |
|---|---|---|
| Vị trí đỗ | Chưa rõ, Trống, Có xe; ô trống vừa được gợi ý thì “đang giữ chỗ” | Camera bãi cập nhật trống / có xe; giữ chỗ do gợi ý tạo ra, tự hết sau 10 phút |
| Lượt qua cổng | Xe đã đăng ký, Xe lạ, Không đọc được; chiều vào hoặc ra | Xác định một lần khi ghi lượt, không đổi sau đó |
| Phiếu thu | Chờ thu, Đã thu, Miễn phí | Lập khi xe ra; “Chờ thu” chuyển “Đã thu” khi nhân viên bấm |
| Cảnh báo | Đang mở, Đã đóng; mức gần đầy, đầy, lỗi camera | Tự mở, tự đóng theo tỷ lệ lấp đầy và trạng thái camera |
| Camera | Hoạt động, Lỗi, Ngừng hoạt động | Lỗi khi không đọc được khung hình; hoạt động lại khi xử lý được; quản trị viên đặt ngừng hoạt động |

## 2.7. Dữ liệu nghiệp vụ

Table: Bảng 2.5. Mười hai bảng dữ liệu {w=29,71}
| Bảng | Nội dung |
|---|---|
| `users` | Tài khoản, vai trò (quản trị viên, nhân viên), mật khẩu đã băm |
| `parking_areas` | Khu vực bãi đỗ, ngưỡng cảnh báo gần đầy |
| `cameras` | Camera của khu vực, loại nguồn, địa chỉ nguồn, trạng thái |
| `parking_slots` | Vị trí đỗ: mã ô, vùng ô (đa giác), camera quan sát, trạng thái hiện tại |
| `detection_runs` | Mỗi lần nhận diện: thời điểm, số xe, số ô có xe, số ô trống, thời gian suy luận, ảnh kết quả |
| `slot_events` | Sự kiện ô đổi trạng thái (có xe / trống) |
| `alerts` | Cảnh báo gần đầy, đầy, lỗi camera; thời điểm mở, đóng |
| `vehicles` | Ô tô đăng ký: biển số, chủ xe, đối tượng, hãng, màu |
| `gate_events` | Lượt qua cổng: chiều, biển số đọc được, khoá ghép lượt, trạng thái, ô tô khớp được, ảnh |
| `fee_rates` | Bảng giá theo đối tượng |
| `parking_fees` | Phiếu thu: lượt ra, lượt vào, thời gian gửi, số tiền, trạng thái, người thu, giờ thu |
| `slot_suggestions` | Gợi ý chỗ: lượt vào, ô được gợi ý, độ dài đường đi, đường đi, các bước chỉ đường |

## 2.8. Tình huống ngoại lệ

Table: Bảng 2.6. Tình huống ngoại lệ và cách xử lý {w=26,44,30}
| Tình huống | Hệ thống xử lý | Nhân viên làm gì |
|---|---|---|
| Không thấy biển số, hoặc chuỗi đọc được sai định dạng | Ghi lượt “Không đọc được”; không ghép lượt, không lập phiếu | Kiểm tra bằng mắt; thu phí thủ công khi xe ra |
| Đọc sai 1 ký tự biển số của xe đã đăng ký | Khớp gần đúng, ghi chú “lệch 1 ký tự”; lượt được ghép theo biển số đã đăng ký | Không cần làm gì |
| Xe lạ | Cảnh báo nổi bật; vẫn ghi lượt, vẫn gợi ý chỗ; tính phí theo giá xe lạ | Kiểm tra, hướng dẫn |
| Xe ra mà không có lượt vào | Thu một lượt P₀, ghi chú trên phiếu | Kiểm tra lại |
| Hai xe vào liên tiếp trước khi camera bãi kịp cập nhật | Nhờ giữ chỗ, mỗi xe được gợi ý một ô khác nhau | Không cần làm gì |
| Bãi hết chỗ | Không gợi ý, báo hết chỗ; Bảng chỉ dẫn ghi “HẾT” | Điều phối sang khu khác |
| Camera bãi lỗi | Mở cảnh báo lỗi camera; các camera khác vẫn chạy | Kiểm tra camera |
| Người lái không đỗ đúng ô gợi ý | Ô thực tế đỗ chuyển “có xe” ở chu kỳ kế tiếp; ô gợi ý tự hết giữ chỗ sau 10 phút | Không cần làm gì |

# 3. Lý do chọn YOLOv8, YOLOv8m và YOLOv8n

## 3.1. Ba nhiệm vụ nhận diện trong hệ thống

Hệ thống dùng ba mô hình phát hiện đối tượng. Ba nhiệm vụ khác nhau rõ rệt về kích thước đối tượng và yêu cầu tốc độ (Bảng 3.1), nên kích thước mô hình được chọn khác nhau.

Table: Bảng 3.1. Đặc điểm của ba nhiệm vụ nhận diện {w=19,27,27,27}
| Tiêu chí | Phát hiện ô tô trong bãi | Tìm biển số | Đọc ký tự |
|---|---|---|---|
| Ảnh đầu vào | Toàn cảnh bãi 1280 × 720 từ camera trên cao | Ảnh ô tô ở cổng | Vùng biển số đã cắt |
| Đối tượng | Ô tô rất nhỏ (trung vị 38 × 41 điểm ảnh), sát nhau, tới hơn 300 xe mỗi ảnh | Một biển số, lớn và rõ | 7–9 ký tự, lớn và rõ |
| Số lớp | 1 (ô tô) | 1 (biển số) | 30 (10 chữ số, 20 chữ cái) |
| Tần suất chạy | Một lần mỗi chu kỳ 10 giây | Một lần mỗi lượt xe | Một lần mỗi biển số |
| Yêu cầu chính | Chính xác: bỏ sót một xe là sai một ô | Nhanh: xe đang chờ ở cổng | Nhanh |
| Mô hình chọn | **YOLOv8m**, ảnh 640 | **YOLOv8n**, ảnh 320 | **YOLOv8n**, ảnh 256 |

## 3.2. Vì sao dùng mô hình phát hiện đối tượng

**Với bài toán chỗ trống.** Có ba cách xác định chỗ trống: cảm biến ở từng ô (chính xác nhưng chi phí tăng theo số ô, phải thi công), đếm xe ở cổng (rẻ nhưng chỉ biết tổng số chỗ, không biết vị trí) và camera kết hợp xử lý ảnh (một camera bao quát hàng trăm ô). Đồ án chọn camera. Trong cách dùng camera lại có hai hướng: phân loại vùng ảnh của từng ô (trống hay có xe), hoặc phát hiện mọi ô tô rồi đối chiếu vị trí xe với vùng ô. Đồ án chọn hướng thứ hai vì:

1. Một lần suy luận vừa đếm được số xe vừa xác định được trạng thái mọi ô.
2. Xe đỗ lệch, đè vạch vẫn được gán đúng ô, vì mỗi xe được gán cho ô phù hợp nhất thay vì chỉ nhìn vùng ảnh cục bộ của từng ô.
3. Mô hình phát hiện ô tô không gắn với một bãi cụ thể: lắp camera mới chỉ cần khai báo lại vùng ô.
4. Hộp bao ô tô vẽ trên ảnh kết quả giúp người quản lý kiểm chứng bằng mắt.

**Với bài toán biển số.** Cách truyền thống dùng xử lý ảnh (tìm cạnh, nhị phân hoá) để tách ký tự rồi nhận dạng bằng thư viện OCR; cách này nhạy với ánh sáng, góc chụp, biển bẩn và khó xử lý biển hai dòng. Đồ án coi **biển số là một đối tượng và mỗi ký tự cũng là một đối tượng**: mô hình thứ nhất tìm biển, mô hình thứ hai tìm từng ký tự kèm vị trí và lớp. Vị trí của ký tự cho phép tự sắp xếp thành một hoặc hai dòng và sửa lỗi theo vị trí (mục 5.8).

## 3.3. Vì sao chọn họ YOLO

Mô hình phát hiện đối tượng dùng học sâu chia hai nhóm:

- **Hai giai đoạn** (ví dụ Faster R-CNN): sinh các vùng đề xuất rồi phân loại từng vùng. Chính xác nhưng chậm, thường cần GPU.
- **Một giai đoạn** (SSD, YOLO): dự đoán trực tiếp hộp bao và lớp trong một lần lan truyền qua mạng, nên nhanh.

Máy chạy hệ thống chỉ có CPU 2 nhân và phải xử lý cả camera bãi lẫn camera cổng, nên đồ án chọn nhóm một giai đoạn. YOLO là họ mô hình một giai đoạn phổ biến nhất, được nhiều nghiên cứu bãi đỗ thông minh sử dụng.

## 3.4. Vì sao chọn YOLOv8

1. **Kiến trúc phù hợp với đối tượng nhỏ, dày đặc.** YOLOv8 dự đoán ở ba tỉ lệ (bước nhảy 8, 16, 32 điểm ảnh); tầng bước nhảy 8 giữ được chi tiết của xe nhỏ. Đầu dự đoán **không dùng anchor** (anchor-free): mỗi điểm dự đoán trực tiếp khoảng cách tới bốn cạnh hộp, không phải thiết kế trước các hộp mẫu cho kích thước xe nhỏ như các phiên bản dùng anchor. Đầu dự đoán **tách rời** hai nhánh phân loại và định vị.
2. **Một bộ công cụ cho cả ba mô hình.** Thư viện Ultralytics cung cấp cùng một cách gọi cho huấn luyện (`train`), đánh giá (`val`), suy luận (`predict`) và xuất mô hình (`export`), kèm trọng số đã huấn luyện trên COCO để học chuyển giao. Ba mô hình của đồ án dùng chung một thư viện, một quy trình huấn luyện và một cách triển khai.
3. **Chạy được trên CPU**, xuất được sang ONNX, OpenVINO khi cần tăng tốc trên máy khác.
4. **Ổn định, tài liệu đầy đủ.** YOLOv8 ra mắt năm 2023, đã được dùng rộng rãi, có nhiều tài liệu và nghiên cứu áp dụng cho bãi đỗ.
5. **Đề cương đã duyệt chỉ định YOLOv8m** cho bài toán phát hiện ô tô.

Đã có các phiên bản mới hơn trong cùng hệ sinh thái Ultralytics. Với kết quả hiện tại (đúng 98,67% trạng thái ô), đổi phiên bản không phải việc ưu tiên. Hệ thống đọc đường dẫn trọng số từ biến môi trường `TLU_MODEL_PATH`, nên có thể thay sang mô hình khác cùng giao diện Ultralytics mà không sửa mã.

## 3.5. Các kích thước của YOLOv8

YOLOv8 có năm kích thước cùng kiến trúc, chỉ khác hệ số độ sâu (số khối lặp) và hệ số độ rộng (số kênh). Chữ “n” là nano, “m” là medium (Bảng 3.2).

Table: Bảng 3.2. Các kích thước YOLOv8 (theo công bố của Ultralytics trên COCO, ảnh 640) {w=18,14,14,18,14,22}
| Mô hình | Hệ số độ sâu | Hệ số độ rộng | Số tham số (triệu) | GFLOPs | mAP@0.5:0.95 (COCO) |
|---|---|---|---|---|---|
| YOLOv8n | 0,33 | 0,25 | 3,2 | 8,7 | 37,3 |
| YOLOv8s | 0,33 | 0,50 | 11,2 | 28,6 | 44,9 |
| **YOLOv8m** | **0,67** | **0,75** | **25,9** | **78,9** | **50,2** |
| YOLOv8l | 1,00 | 1,00 | 43,7 | 165,2 | 52,9 |
| YOLOv8x | 1,00 | 1,25 | 68,2 | 257,8 | 53,9 |

GFLOPs là số tỉ phép tính dấu phẩy động cho một ảnh, tỉ lệ với thời gian chạy trên CPU. YOLOv8m tính nhiều gấp khoảng 9 lần YOLOv8n nhưng chính xác hơn 12,9 điểm mAP trên COCO; YOLOv8l, YOLOv8x chỉ thêm 2,7–3,7 điểm nhưng tính nhiều gấp 2–3 lần YOLOv8m.

## 3.6. Vì sao dùng YOLOv8m để phát hiện ô tô trong bãi

1. **Đối tượng rất nhỏ và dày đặc.** Ô tô trong ảnh bãi có trung vị 38 × 41 điểm ảnh, tức khoảng 0,17% diện tích ảnh; sau khi ảnh co về 640 điểm ảnh, mỗi xe chỉ còn khoảng 19 × 21 điểm ảnh. Một ảnh có tới hơn 300 xe đứng sát nhau. Mô hình cần đủ năng lực để tách các xe nhỏ sát nhau; YOLOv8n là mô hình nhỏ nhất, kém nhất ở loại đối tượng này.
2. **Mỗi lỗi phát hiện là một lỗi nghiệp vụ.** Bỏ sót một xe thì một ô có xe bị báo trống, điều hướng có thể đưa người lái tới ô đã có xe. Ưu tiên ở đây là độ chính xác.
3. **Tốc độ của YOLOv8m vẫn đủ.** Suy luận trung bình 0,86 giây mỗi ảnh trên CPU thử nghiệm; cả một lần nhận diện qua API (đọc ảnh, suy luận, gán ô, vẽ, ghi CSDL) trung bình 1,26 giây, trong khi chu kỳ giám sát là 10 giây và trạng thái bãi thay đổi theo phút.
4. **Mô hình lớn hơn không đáng.** YOLOv8l, YOLOv8x chậm gấp 2–3 lần mà chỉ chính xác hơn vài điểm trên COCO.
5. **Kết quả đạt được vượt yêu cầu.** Trên 25 ảnh kiểm tra của PUCPR+: Precision 0,979, Recall 0,971, mAP@0.5 0,988; độ chính xác trạng thái ô 98,67% (F1 0,986), vượt mục tiêu 95%.

Bảng 3.3 cho thấy **mô hình phải được huấn luyện lại** trên ảnh bãi đỗ: YOLOv8m gốc (huấn luyện trên COCO) gần như không phát hiện được ô tô nhìn từ trên cao, vì ảnh COCO chủ yếu chụp xe ngang tầm mắt, kích thước lớn.

Table: Bảng 3.3. YOLOv8m gốc và YOLOv8m đã huấn luyện trên PUCPR+ (ngưỡng tin cậy 0,35) {w=34,16,14,14,10,12}
| Mô hình | Accuracy ô | Precision | Recall | F1 | MAE đếm xe |
|---|---|---|---|---|---|
| YOLOv8m gốc (COCO, lớp car) | 52,34% | 1,000 | 0,025 | 0,048 | 152,8 |
| **YOLOv8m huấn luyện trên PUCPR+** | **98,67%** | **0,988** | **0,984** | **0,986** | **3,4** |

![Hình 3.1. So sánh mô hình gốc và mô hình đã huấn luyện](../hinh/bieu_do_so_sanh_mo_hinh.png){w=14}

**Giới hạn của lập luận.** Đồ án chưa huấn luyện thử YOLOv8n hay YOLOv8s trên PUCPR+ để so sánh độ chính xác trực tiếp; việc chọn YOLOv8m dựa trên đặc điểm dữ liệu, số liệu công bố trên COCO, yêu cầu của đề cương và kết quả đạt được. Về tốc độ, đo nhanh trên cùng một ảnh bãi ngày 23/12/2026: YOLOv8n mất khoảng 0,19 giây, YOLOv8m khoảng 1,16 giây (máy đang chạy ứng dụng nên chậm hơn số đo trong báo cáo). So sánh độ chính xác của n, s, m trên PUCPR+ là một hướng phát triển.

## 3.7. Vì sao dùng YOLOv8n để tìm biển số và đọc ký tự

1. **Đối tượng lớn, rõ.** Mỗi ảnh xe ở cổng chỉ có một biển số. Trên ảnh 256 điểm ảnh đưa vào mô hình thứ hai, mỗi ký tự cao khoảng 35 điểm ảnh, gần gấp đôi một chiếc xe trong ảnh bãi (khoảng 21 điểm ảnh), và các ký tự đứng thưa, tách bạch. Mô hình nhỏ đủ năng lực, và ảnh đầu vào nhỏ (320 và 256 điểm ảnh) vẫn giữ đủ nét.
2. **Độ chính xác đã gần mức tối đa.** Trên tập kiểm định, mô hình tìm biển số đạt Precision 0,996, Recall 0,986, mAP@0.5 0,989; mô hình đọc ký tự đạt mAP@0.5 0,982 với 30 lớp. Toàn luồng đọc đúng cả biển 94,1% ảnh ô tô (16/17) và 96,3% ảnh xe máy (77/80). Mô hình lớn hơn còn rất ít chỗ để cải thiện.
3. **Mỗi lượt xe cần hai lần suy luận, và xe đang chờ ở cổng.** Thời gian ở cổng quan trọng hơn ở camera bãi. Bảng 3.4 so sánh tốc độ đo nhanh trên máy thử nghiệm.
4. **Không tranh tài nguyên với camera bãi.** Mô hình ô tô và hai mô hình biển số chạy trên cùng một CPU 2 nhân; mô hình nhỏ giúp lượt xe ở cổng không làm chậm vòng giám sát.
5. **Huấn luyện được trên CPU.** Hai mô hình YOLOv8n huấn luyện mất khoảng 2,1 giờ và 1,8 giờ. YOLOv8m có khối lượng tính toán mỗi ảnh gấp khoảng 9 lần, nên trên CPU sẽ mất nhiều lần thời gian đó.
6. **Nhẹ, dễ triển khai.** Mỗi tệp trọng số YOLOv8n khoảng 6,5 MB, so với 52 MB của YOLOv8m; phù hợp nếu sau này đặt xử lý ngay tại máy tính ở cổng.

Table: Bảng 3.4. YOLOv8n (đang dùng) và YOLOv8m (nếu thay) ở hai bước đọc biển số {w=24,38,38}
| Bước | YOLOv8n | YOLOv8m |
|---|---|---|
| Tìm biển số (ảnh 320) | 3,1 triệu tham số; 2,2 GFLOPs; ≈ 0,17 giây | 25,9 triệu tham số; 19,8 GFLOPs; ≈ 0,41 giây |
| Đọc ký tự (ảnh 256) | 3,2 triệu tham số; 1,4 GFLOPs; ≈ 0,06 giây | 25,9 triệu tham số; 12,7 GFLOPs; ≈ 0,46 giây |
| Cộng hai bước | ≈ 0,23 giây (báo cáo đo toàn luồng: 0,195 giây) | ≈ 0,87 giây |

Số tham số và GFLOPs được đếm trên chính các tệp trọng số của đồ án. Thời gian là trung vị 6 lần chạy, đo ngày 23/12/2026 khi máy đang chạy ứng dụng nên dao động khoảng ±20%; chỉ dùng để so sánh tương đối. Với YOLOv8m, mô hình gốc COCO được dùng để đo, vì tốc độ chỉ phụ thuộc kiến trúc và kích thước ảnh, không phụ thuộc trọng số.

## 3.8. Vì sao không dùng thư viện nhận dạng ký tự có sẵn

Có thể đọc chữ trên biển số bằng thư viện OCR tổng quát. Đồ án không chọn cách này vì:

- OCR tổng quát đọc theo dòng văn bản, cần tiền xử lý riêng để tách biển hai dòng và làm thẳng ảnh; mô hình phát hiện ký tự trả về vị trí từng ký tự nên tự chia dòng được.
- Mô hình được huấn luyện trên biển số Việt Nam (đúng phông chữ, đúng 30 ký tự dùng trên biển), không phải chữ in nói chung.
- Dùng lại toàn bộ bộ công cụ YOLOv8 đã dùng cho ô tô: cùng thư viện, cùng cách huấn luyện, cùng độ đo đánh giá (mAP), không thêm phụ thuộc.
- Mỗi ký tự có độ tin cậy riêng, dùng để chọn khi hai lớp cùng nằm một chỗ và để báo độ tin cậy của cả biển.

## 3.9. Tóm tắt ba mô hình

Table: Bảng 3.5. Ba mô hình trong hệ thống {w=19,27,27,27}
| Tiêu chí | Phát hiện ô tô | Tìm biển số | Đọc ký tự |
|---|---|---|---|
| Mô hình | YOLOv8m (COCO → PUCPR+) | YOLOv8n (COCO → LP_detection) | YOLOv8n (COCO → OCR biển số) |
| Dữ liệu huấn luyện | 100 ảnh, 12.941 xe | 2.618 ảnh, 2.795 biển số | 2.542 ảnh, 21.265 ký tự |
| Ảnh vào, số lớp | 640; 1 lớp | 320; 1 lớp | 256; 30 lớp |
| Huấn luyện | 50 epoch, khoảng 1,9 giờ | 15 epoch, khoảng 2,1 giờ | 20 epoch, khoảng 1,8 giờ |
| Ngưỡng tin cậy | 0,35 | 0,4 | 0,35 |
| Kết quả chính | mAP@0.5 0,988; đúng 98,67% trạng thái ô | Precision 0,996; Recall 0,986 | mAP@0.5 0,982; đọc đúng cả biển 94–96% |
| Thời gian chạy | ≈ 0,86 giây mỗi ảnh | ≈ 0,2 giây cả hai bước | (tính chung với tìm biển số) |
| Tệp trọng số | `runs/detect/pucpr_yolov8m/weights/best.pt` (52 MB) | `runs/detect/bien_so_yolov8n/weights/best.pt` (6,5 MB) | `runs/detect/ky_tu_yolov8n/weights/best.pt` (6,5 MB) |

# 4. Công thức tính tiền gửi xe

## 4.1. Nguyên tắc

- Phí được tính **khi xe ra**, cho **một lượt gửi**: từ lượt vào gần nhất tới lượt ra của cùng biển số.
- Mức phí phụ thuộc **đối tượng** của chủ xe (Bảng 2.2) và **thời gian gửi**.
- Mỗi đối tượng có một dòng trong bảng giá (bảng `fee_rates`). Quản trị viên sửa được bảng giá; phiếu đã lập không đổi theo.
- Mọi số tiền là số nguyên (đồng); việc làm tròn dùng phép chia nguyên, không có sai số của số thực.

Mã nguồn: hàm `compute_fee` trong `app/fees.py`.

## 4.2. Các tham số của bảng giá

Table: Bảng 4.1. Tham số của công thức tính phí {w=12,24,64}
| Ký hiệu | Trường trong CSDL | Ý nghĩa |
|---|---|---|
| — | `is_free` | Đối tượng được miễn phí hoàn toàn (giảng viên, cán bộ nhân viên) |
| h₀ | `base_hours` | Số giờ của lượt đầu |
| P₀ | `base_fee` | Giá lượt đầu (đồng) |
| p | `extra_hour_fee` | Giá mỗi giờ vượt sau lượt đầu (đồng) |
| C | `daily_cap` | Trần cho mỗi 24 giờ (đồng); 0 là không có trần |
| g | `grace_minutes` | Số phút miễn phí ban đầu |
| t | (tính khi xe ra) | Thời gian gửi, tính bằng số phút trọn |

## 4.3. Công thức

Thời gian gửi t là hiệu giữa thời điểm ra và thời điểm vào, lấy số phút trọn (bỏ phần giây lẻ):

$$ t = ⌊(thời điểm ra − thời điểm vào) ÷ 60 giây⌋ | (4.1)

Số giờ vượt k là phần thời gian vượt quá lượt đầu, làm tròn **lên** theo giờ; nếu chưa hết lượt đầu thì k = 0:

$$ k = ⌈max(0, t − 60 × h₀) ÷ 60⌉ | (4.2)

Số ngày n dùng để tính trần là số khoảng 24 giờ đã bắt đầu, tối thiểu là 1:

$$ n = max(1, ⌈t ÷ 1440⌉) | (4.3)

Số tiền phải trả:

$$ phí(t) = min( P₀ + k × p ;  C × n ) | (4.4)

Công thức (4.4) áp dụng khi C > 0; khi C = 0 thì phí(t) = P₀ + k × p. Ngoài ra có ba trường hợp đặc biệt, được kiểm tra trước công thức:

- Đối tượng được miễn phí: phí = 0.
- Không rõ giờ vào (không tìm thấy lượt vào): phí = P₀.
- Ra trong thời gian miễn phí ban đầu, tức t ≤ g: phí = 0.

## 4.4. Thuật toán tính phí

```
hàm tinh_phi(bang_gia, t):              # t = số phút gửi, hoặc "không rõ"
    nếu bang_gia.mien_phi:  trả về 0
    nếu t không rõ:         trả về P0          # tính một lượt
    nếu t ≤ g:              trả về 0           # ra trong g phút đầu
    k = ⌈max(0, t − 60·h0) / 60⌉              # số giờ vượt, làm tròn lên
    phi = P0 + k·p
    nếu C > 0:
        n = max(1, ⌈t / 1440⌉)                # số ngày đã bắt đầu
        phi = min(phi, C·n)
    trả về phi
```

Thứ tự kiểm tra có chủ ý: đối tượng miễn phí đứng đầu nên giảng viên luôn trả 0 đồng, kể cả khi không rõ giờ vào; “không rõ giờ vào” đứng trước thời gian miễn phí vì khi không có giờ vào thì không biết xe đã gửi bao lâu.

## 4.5. Bảng giá mặc định

Table: Bảng 4.2. Bảng giá mặc định {w=22,12,10,14,14,16,12}
| Đối tượng | Miễn phí | h₀ (giờ) | P₀ (đ) | p (đ/giờ) | C (đ/24 giờ) | g (phút) |
|---|---|---|---|---|---|---|
| Giảng viên | Có | — | — | — | — | — |
| Cán bộ, nhân viên | Có | — | — | — | — | — |
| Sinh viên | Không | 4 | 10.000 | 5.000 | 30.000 | 10 |
| Khách đăng ký | Không | 4 | 25.000 | 10.000 | 100.000 | 10 |
| Xe lạ | Không | 4 | 30.000 | 10.000 | 120.000 | 10 |

## 4.6. Ví dụ tính từng bước

**Ví dụ 1. Sinh viên gửi 6 giờ 30 phút** (t = 390 phút).

- Không miễn phí; t = 390 > g = 10.
- k = ⌈max(0, 390 − 240) ÷ 60⌉ = ⌈2,5⌉ = 3 giờ vượt.
- P₀ + k × p = 10.000 + 3 × 5.000 = 25.000 đ.
- n = ⌈390 ÷ 1440⌉ = 1; trần C × n = 30.000 đ.
- Phí = min(25.000; 30.000) = **25.000 đ**.

**Ví dụ 2. Xe lạ gửi 4 giờ 14 phút** (t = 254 phút; ví dụ đã kiểm thử trên giao diện).

- k = ⌈(254 − 240) ÷ 60⌉ = ⌈0,23⌉ = 1: chỉ quá 14 phút vẫn tính thêm 1 giờ.
- P₀ + k × p = 30.000 + 1 × 10.000 = 40.000 đ; trần 120.000 đ.
- Phí = **40.000 đ**.

**Ví dụ 3. Khách đăng ký gửi 20 giờ** (t = 1.200 phút).

- k = ⌈(1.200 − 240) ÷ 60⌉ = 16; P₀ + k × p = 25.000 + 16 × 10.000 = 185.000 đ.
- n = 1; trần = 100.000 đ.
- Phí = min(185.000; 100.000) = **100.000 đ** (chạm trần).

**Ví dụ 4. Sinh viên gửi 30 giờ** (t = 1.800 phút, qua đêm).

- k = ⌈(1.800 − 240) ÷ 60⌉ = 26; P₀ + k × p = 10.000 + 26 × 5.000 = 140.000 đ.
- n = ⌈1.800 ÷ 1440⌉ = 2; trần = 2 × 30.000 = 60.000 đ.
- Phí = **60.000 đ**.

**Ví dụ 5. Các trường hợp đặc biệt.**

- Giảng viên gửi 8 giờ: đối tượng miễn phí, phí = **0 đ**, phiếu ở trạng thái “Miễn phí”.
- Sinh viên vào nhầm, ra sau 8 phút: t = 8 ≤ 10, phí = **0 đ**, phiếu “Miễn phí” kèm ghi chú “Ra trong 10 phút đầu: miễn phí”.
- Xe lạ ra mà không có lượt vào: phí = P₀ = **30.000 đ**, ghi chú “Không tìm thấy lượt vào của biển số này: tính một lượt”.

## 4.7. Bảng tra nhanh

Bảng 4.3 được tính bằng chính hàm `compute_fee` của hệ thống. Hình 4.1 vẽ số tiền theo thời gian gửi của ba đối tượng trả phí.

Table: Bảng 4.3. Số tiền theo thời gian gửi (bảng giá mặc định) {w=28,24,24,24}
| Thời gian gửi | Sinh viên | Khách đăng ký | Xe lạ |
|---|---|---|---|
| 10 phút | 0 | 0 | 0 |
| 11 phút | 10.000 | 25.000 | 30.000 |
| 4 giờ | 10.000 | 25.000 | 30.000 |
| 4 giờ 1 phút | 15.000 | 35.000 | 40.000 |
| 6 giờ 30 phút | 25.000 | 55.000 | 60.000 |
| 8 giờ | 30.000 | 65.000 | 70.000 |
| 10 giờ | 30.000 | 85.000 | 90.000 |
| 20 giờ | 30.000 | 100.000 | 120.000 |
| 24 giờ | 30.000 | 100.000 | 120.000 |
| 24 giờ 1 phút | 60.000 | 200.000 | 240.000 |
| 30 giờ | 60.000 | 200.000 | 240.000 |
| 48 giờ 1 phút | 90.000 | 300.000 | 360.000 |
| Không rõ giờ vào | 10.000 | 25.000 | 30.000 |

![Hình 4.1. Số tiền gửi xe theo thời gian gửi (bảng giá mặc định)](../hinh/bieu_do_phi_gui_xe.png){w=16}

## 4.8. Nhận xét về công thức

- **Giờ vượt làm tròn lên:** quá lượt đầu 1 phút đã tính thêm 1 giờ (4 giờ 1 phút của sinh viên là 15.000 đ).
- **Phí tăng theo bậc rồi dừng ở trần:** sinh viên chạm trần 30.000 đ từ giờ thứ 8, khách đăng ký chạm trần 100.000 đ sau 11 giờ, xe lạ chạm trần 120.000 đ sau 12 giờ.
- **Trần tính theo số ngày đã bắt đầu:** gửi quá 24 giờ 1 phút thì trần nhân 2 (sinh viên từ 30.000 đ lên 60.000 đ). Đây là cách tính “mỗi 24 giờ hoặc phần lẻ của 24 giờ”. Nếu nhà trường muốn tính khác, ví dụ ngày thứ hai tính lại từ lượt đầu, chỉ cần sửa hàm `compute_fee`.
- **Thời gian miễn phí** tránh thu tiền xe vào nhầm rồi quay ra ngay.
- **Phí tạm tính:** với xe đang trong bãi, trang Thu phí tính phí theo công thức trên với t tính tới hiện tại (hàm `quote`), để nhân viên báo trước cho người lái.

## 4.9. Các trường hợp đặc biệt khi lập phiếu

- **Không tìm thấy lượt vào** (lượt vào không đọc được biển số, hoặc lượt gần nhất của biển số đã là lượt ra): tính một lượt P₀, ghi chú để nhân viên kiểm tra.
- **Lượt ra không đọc được biển số:** không lập phiếu, nhân viên thu thủ công.
- **Đọc lệch một ký tự:** lượt vào và lượt ra đều lưu khoá ghép lượt là biển số đã đăng ký, nên vẫn ghép đúng và tính đúng thời gian gửi.
- **Thay đổi bảng giá:** chỉ ảnh hưởng các phiếu lập sau đó.

# 5. Giải thích các thuật toán

Bảng 5.1 liệt kê các thuật toán trong hệ thống theo thứ tự trình bày.

Table: Bảng 5.1. Các thuật toán trong hệ thống {w=8,30,26,36}
| Mục | Thuật toán | Dùng để | Mã nguồn |
|---|---|---|---|
| 5.1 | Phát hiện đối tượng YOLOv8, IoU, NMS | Tìm ô tô, biển số, ký tự | Thư viện Ultralytics |
| 5.2 | Học chuyển giao, chuyển đổi nhãn | Huấn luyện ba mô hình | `prepare_pucpr_yolo.py`, `tools/train_plates.py` |
| 5.3 | Gom cụm hộp bao, gom hàng bằng thành phần liên thông | Sinh 315 vị trí đỗ từ dữ liệu | `tools/generate_slots_pucpr.py` |
| 5.4 | Gán ô tô vào ô đỗ, điểm trong đa giác | Xác định trống / có xe | `app/occupancy.py` |
| 5.5 | Xác nhận N khung hình | Chống nhiễu trạng thái ô | `app/services.py` |
| 5.6 | Cảnh báo có độ trễ | Cảnh báo gần đầy, đầy | `app/services.py` |
| 5.7 | Đọc biển số hai bước | Từ ảnh xe ra chuỗi biển số | `app/plate_reader.py` |
| 5.8 | Ghép ký tự thành biển số | Chia dòng, sửa lỗi, kiểm tra định dạng | `app/plate_text.py` |
| 5.9 | Chuẩn hoá chuỗi, khoảng cách Levenshtein | Đối chiếu biển số với danh sách | `app/gate.py` |
| 5.10 | Ghép lượt vào – ra | Xe trong bãi, giờ vào để tính phí | `app/gate.py`, `app/fees.py` |
| 5.11 | Tính phí | Số tiền mỗi lượt | `app/fees.py` |
| 5.12 | Đồ thị, Dijkstra, chiếu điểm, tích có hướng | Gợi ý chỗ, chỉ đường, bảng chỉ dẫn | `app/guide.py` |
| 5.13 | PBKDF2, HMAC, giới hạn đăng nhập sai | Bảo mật | `app/auth.py`, `app/main.py` |
| 5.14 | Gộp theo giờ | Thống kê tỷ lệ lấp đầy, giờ cao điểm | `app/main.py`, `web/assets/app.js` |
| 5.15 | Các độ đo đánh giá | Đánh giá mô hình và hệ thống | `tools/evaluate_*.py` |

## 5.1. Phát hiện đối tượng bằng YOLOv8

**Mục đích.** Tìm mọi đối tượng (ô tô, biển số hoặc ký tự) trong ảnh. **Đầu vào:** một ảnh. **Đầu ra:** danh sách hộp bao (x₁, y₁, x₂, y₂) theo điểm ảnh, lớp và độ tin cậy (0..1) của từng đối tượng.

### 5.1.1. Các bước suy luận

1. **Tiền xử lý:** co ảnh giữ nguyên tỉ lệ để cạnh dài bằng kích thước đầu vào (640 cho ô tô, 320 cho biển số, 256 cho ký tự), thêm viền cho đủ khung (letterbox), chia giá trị điểm ảnh cho 255.
2. **Trích đặc trưng (backbone):** mạng tích chập CSPDarknet với khối C2f, cuối cùng là khối SPPF tổng hợp ngữ cảnh ở nhiều kích thước vùng.
3. **Kết hợp đặc trưng (neck):** cấu trúc PAN-FPN trộn đặc trưng tầng nông (nhiều chi tiết, tốt cho vật nhỏ) với tầng sâu (nhiều ngữ nghĩa), tạo ba bản đồ đặc trưng có bước nhảy 8, 16, 32. Với ảnh vuông 640 × 640, ba bản đồ có 80 × 80 + 40 × 40 + 20 × 20 = 8.400 điểm dự đoán. Ảnh camera bãi 1280 × 720 được co thành 640 × 360 rồi thêm viền thành 640 × 384, nên thực tế có 80 × 48 + 40 × 24 + 20 × 12 = 5.040 điểm; ảnh cổng (320 × 224) có 1.470 điểm, ảnh biển số đã cắt (256 × 96) có 504 điểm.
4. **Dự đoán (head):** tại mỗi điểm, nhánh phân loại cho xác suất từng lớp, nhánh định vị cho khoảng cách từ điểm tới bốn cạnh của hộp (dưới dạng phân phối xác suất trên các khoảng cách rời rạc, lấy giá trị kỳ vọng).
5. **Lọc theo ngưỡng tin cậy:** bỏ các dự đoán có độ tin cậy nhỏ hơn ngưỡng (0,35 cho ô tô, 0,4 cho biển số, 0,35 cho ký tự).
6. **Loại hộp trùng bằng NMS** (mục 5.1.3), rồi đổi toạ độ về ảnh gốc.

### 5.1.2. Độ trùng khớp IoU

IoU đo mức trùng nhau của hai hộp A và B, từ 0 (không giao) tới 1 (trùng hoàn toàn):

$$ IoU(A, B) = S(A ∩ B) ÷ S(A ∪ B) = S(A ∩ B) ÷ (S(A) + S(B) − S(A ∩ B)) | (5.1)

trong đó S(·) là diện tích. Phần giao của hai hộp chữ nhật có chiều rộng max(0, min(x₂ᴬ, x₂ᴮ) − max(x₁ᴬ, x₁ᴮ)) và chiều cao tính tương tự theo trục y.

### 5.1.3. Loại hộp trùng (NMS)

Mạng thường sinh nhiều hộp chồng lên nhau cho cùng một đối tượng. NMS (Non-Maximum Suppression) giữ lại một hộp cho mỗi đối tượng:

1. Sắp các hộp theo độ tin cậy giảm dần.
2. Lấy hộp có độ tin cậy cao nhất đưa vào kết quả.
3. Bỏ mọi hộp còn lại có IoU với hộp vừa lấy vượt ngưỡng. Hệ thống giữ ngưỡng mặc định của Ultralytics 8.4 đang cài: 0,5 khi suy luận.
4. Lặp lại bước 2–3 cho tới khi hết hộp.

Ví dụ: một ô tô sinh ba hộp có độ tin cậy 0,92, 0,85 và 0,40, hai hộp sau có IoU với hộp đầu là 0,81 và 0,75. Cả hai đều vượt 0,5 nên bị bỏ; chỉ còn hộp 0,92.

Bình thường NMS chỉ so các hộp **cùng lớp**. Với mô hình ký tự, hệ thống bật chế độ **không phân biệt lớp** (`agnostic_nms`): hai hộp chồng nhau thuộc hai lớp khác nhau (ví dụ “8” và “B” ở cùng một chỗ) vẫn bị loại bớt, vì một vị trí trên biển chỉ có một ký tự.

## 5.2. Huấn luyện bằng học chuyển giao

**Chuyển đổi nhãn.** Nhãn gốc của PUCPR+ ghi mỗi xe dạng `x_min y_min x_max y_max` theo điểm ảnh; Ultralytics cần dạng `lớp x_tâm y_tâm rộng cao`, chuẩn hoá theo kích thước ảnh W × H:

$$ x_tâm = (x_min + x_max) ÷ 2W;   y_tâm = (y_min + y_max) ÷ 2H | (5.2)

$$ rộng = (x_max − x_min) ÷ W;   cao = (y_max − y_min) ÷ H | (5.3)

**Học chuyển giao.** Mô hình khởi tạo từ trọng số đã huấn luyện trên COCO (khoảng 118 nghìn ảnh, 80 lớp), sau đó huấn luyện tiếp trên dữ liệu của đồ án. Các đặc trưng tổng quát (cạnh, góc, hình dạng) được tái sử dụng, nên mô hình hội tụ nhanh với ít dữ liệu: YOLOv8m đạt mAP@0.5 trên 0,97 từ epoch 12 chỉ với 100 ảnh huấn luyện.

**Hàm mất mát.** Mỗi bước huấn luyện, Ultralytics chọn các điểm dự đoán phụ trách từng đối tượng thật (bộ gán TaskAlignedAssigner) và tính:

$$ L = 7,5 × L_box + 0,5 × L_cls + 1,5 × L_dfl | (5.4)

trong đó L_box = 1 − CIoU đo độ lệch vị trí hộp (CIoU là IoU trừ thêm phần phạt khoảng cách tâm và chênh lệch tỉ lệ cạnh), L_cls là entropy chéo nhị phân của xác suất lớp, L_dfl (Distribution Focal Loss) làm phân phối khoảng cách tới cạnh tập trung quanh giá trị đúng.

**Tăng cường dữ liệu.** Mỗi epoch, ảnh được biến đổi ngẫu nhiên: ghép bốn ảnh thành một (mosaic), lật ngang (không lật với ảnh ký tự, vì lật làm đổi hình dạng chữ), đổi sắc độ, độ bão hoà, độ sáng, dịch chuyển và co giãn. Mosaic được tắt ở 10 epoch cuối để mô hình quen lại ảnh nguyên vẹn.

**Chọn trọng số tốt nhất.** Sau mỗi epoch, mô hình được đánh giá trên tập kiểm định; tệp `best.pt` là epoch có chỉ số tổng hợp (fitness) cao nhất. Với Ultralytics 8.4.231 đang cài, chỉ số này là:

$$ fitness = mAP@0.5:0.95 | (5.5)

Các phiên bản Ultralytics cũ hơn dùng fitness = 0,1 × mAP@0.5 + 0,9 × mAP@0.5:0.95. Cả hai cách đều ưu tiên độ khớp của hộp bao chứ không chỉ việc tìm thấy đối tượng.

## 5.3. Sinh vị trí đỗ từ dữ liệu lịch sử

**Mục đích.** Bãi thử nghiệm có 315 ô; vẽ tay vùng từng ô mất nhiều công. Vì camera cố định, các xe đỗ ở cùng một ô có hộp bao gần như trùng nhau qua các ảnh, nên có thể suy ra vị trí ô từ nhãn ô tô của 100 ảnh huấn luyện. **Đầu ra:** tệp `data/slots_pucpr.json` gồm mã ô và đa giác chuẩn hoá.

1. **Gom cụm:** duyệt từng hộp xe; nếu hộp có IoU ≥ 0,5 với hộp trung bình của một cụm thì đưa vào cụm có IoU cao nhất (cập nhật hộp trung bình), ngược lại tạo cụm mới.
2. **Lọc cụm:** giữ cụm xuất hiện trong ít nhất 8% số ảnh (8 ảnh), loại xe đang chạy hoặc đỗ tạm.
3. **Bỏ cụm chồng nhau:** xét từ cụm lớn tới nhỏ, bỏ cụm có IoU ≥ 0,3 với cụm đã giữ.
4. **Gom hàng:** do phối cảnh, các hàng ô bị nghiêng nên không cắt được theo toạ độ y. Mỗi ô được nối với ô láng giềng gần nhất bên phải (cách không quá 2 lần chiều rộng ô, lệch dọc không quá 0,7 lần chiều cao ô). Mỗi thành phần liên thông (tìm bằng cấu trúc hợp – tìm, union-find) là một hàng; nhóm dưới 4 ô được gộp vào hàng gần nhất.
5. **Đặt mã:** sắp các hàng từ trên xuống, đặt tên A, B, C...; trong mỗi hàng đánh số từ trái sang phải: A01, A02...

Kết quả: 315 ô trong 12 hàng A–L. Chỉ dùng ảnh huấn luyện; 25 ảnh kiểm tra được giữ riêng để đánh giá khách quan.

## 5.4. Xác định trạng thái vị trí đỗ

**Mục đích.** Từ các hộp ô tô do YOLOv8m trả về, quyết định mỗi ô là trống hay có xe. **Đầu vào:** danh sách ô (mã, đa giác chuẩn hoá), danh sách xe (hộp, độ tin cậy), kích thước ảnh. **Đầu ra:** trạng thái từng ô và xe được gán. Mã nguồn: `compute_slot_status` trong `app/occupancy.py`.

### 5.4.1. Điểm phù hợp giữa một xe và một ô

Với xe c và ô s (hình chữ nhật bao của đa giác ô):

$$ score(c, s) = S(c ∩ s) ÷ S(s) + [tâm c nằm trong đa giác s] | (5.6)

Số hạng thứ nhất là tỷ lệ diện tích ô bị xe che; số hạng thứ hai bằng 1 nếu tâm hộp xe nằm trong đa giác ô, ngược lại bằng 0.

- Chia cho **diện tích ô** (không dùng IoU) để xe lớn hơn ô vẫn được tính đủ.
- Số hạng **tâm xe** ưu tiên ô thực sự chứa xe khi xe đỗ lệch, đè sang ô bên cạnh.

**Kiểm tra điểm trong đa giác** dùng thuật toán **bắn tia** (ray casting): từ điểm cần xét kẻ một tia nằm ngang sang phải và đếm số cạnh của đa giác mà tia cắt. Số lần cắt lẻ thì điểm nằm trong, chẵn thì nằm ngoài. Với mỗi cạnh nối (xᵢ, yᵢ) và (xⱼ, yⱼ), tia từ điểm (x, y) cắt cạnh khi y nằm giữa yᵢ và yⱼ và x nhỏ hơn hoành độ giao điểm xᵢ + (xⱼ − xᵢ)(y − yᵢ) ÷ (yⱼ − yᵢ).

### 5.4.2. Các bước gán

1. Với mỗi xe, tính điểm với mọi ô và chọn ô có điểm cao nhất. Nếu điểm này ≥ 0,3 thì gán xe vào ô đó. Mỗi xe chiếm **tối đa một ô**.
2. Nếu nhiều xe cùng được gán vào một ô, ô giữ xe có độ tin cậy cao nhất.
3. Ô có xe được gán là “có xe”, các ô còn lại là “trống”.

### 5.4.3. Ví dụ

Ảnh 1000 × 1000; ô A01 chiếm x từ 100 tới 200, ô A02 chiếm x từ 200 tới 300, cả hai có y từ 100 tới 300 (diện tích 20.000). Một xe đỗ lệch có hộp (140, 80, 270, 230), tâm (205, 155), độ tin cậy 0,91.

Table: Bảng 5.2. Ví dụ tính điểm của một xe đỗ lệch {w=12,40,18,14,16}
| Ô | Phần giao với xe | Tỷ lệ che ô | Tâm xe trong ô | Điểm |
|---|---|---|---|---|
| A01 | 60 × 130 = 7.800 | 0,390 | Không | 0,390 |
| A02 | 70 × 130 = 9.100 | 0,455 | Có | **1,455** |

Xe được gán vào A02, nên A02 “có xe”, A01 “trống”. Nếu không có ràng buộc “mỗi xe một ô”, cả hai ô đều có tỷ lệ che vượt 0,3 và cùng bị tính là có xe, tức một xe làm sai hai ô. Hình 5.1 minh hoạ trường hợp này trên ảnh thật.

![Hình 5.1. Minh hoạ gán ô tô vào vị trí đỗ](../hinh/minh_hoa_gan_o.png){w=13}

**Độ phức tạp:** O(số xe × số ô). Bãi đầy có khoảng 300 xe và 315 ô, tức khoảng 95 nghìn phép tính điểm, mất vài mili giây, không đáng kể so với 0,86 giây suy luận.

**Kết quả:** trên 25 ảnh kiểm tra (7.875 lượt ô), hệ thống xác định đúng 98,67% trạng thái ô; 60 ô có xe bị báo trống, 45 ô trống bị báo có xe.

## 5.5. Chống nhiễu trạng thái ô

**Vấn đề.** Với camera video, một xe đi ngang qua có thể làm ô trống bị nhận là có xe trong một khung hình.

**Thuật toán.** Mỗi ô có một bộ đếm “trạng thái mới đang chờ”. Khi kết quả khung hình khác trạng thái hiện tại của ô:

1. Nếu trạng thái mới giống trạng thái đang chờ thì tăng bộ đếm, ngược lại đặt trạng thái đang chờ là trạng thái mới với bộ đếm 1.
2. Khi bộ đếm đạt N (`TLU_SLOT_CONFIRM_FRAMES`), ô đổi trạng thái và bộ đếm được xoá.
3. Khi kết quả khung hình trùng trạng thái hiện tại, bộ đếm bị xoá.

Ô ở trạng thái “chưa rõ” (lần đầu) được nhận trạng thái ngay, không ghi sự kiện. Với camera mô phỏng bằng ảnh tĩnh, N = 1 (đổi ngay); camera video nên đặt N = 2–3.

## 5.6. Cảnh báo có độ trễ

**Vấn đề.** Nếu chỉ so tỷ lệ lấp đầy với ngưỡng, khi bãi dao động quanh ngưỡng (84%, 86%, 84%...) cảnh báo sẽ bật tắt liên tục.

**Thuật toán.** Tỷ lệ lấp đầy là số ô có xe chia tổng số ô đang hoạt động, nhân 100. Mức cảnh báo được chọn theo thứ tự:

1. Mọi ô có xe: mức **đầy**.
2. Tỷ lệ ≥ ngưỡng (85%): mức **gần đầy**.
3. Đang có cảnh báo gần đầy hoặc đầy mở, và tỷ lệ ≥ ngưỡng − 5% (80%): **giữ** mức gần đầy (vùng trễ).
4. Còn lại: không cảnh báo.

Cảnh báo đang mở khác mức mới thì được đóng (ghi thời điểm đóng); nếu chưa có cảnh báo của mức mới thì mở cảnh báo mới.

Table: Bảng 5.3. Ví dụ diễn biến cảnh báo (ngưỡng 85%) {w=22,30,48}
| Tỷ lệ lấp đầy | Mức cảnh báo | Giải thích |
|---|---|---|
| 84% | Không | Dưới ngưỡng |
| 86% | Gần đầy (mở) | Đạt ngưỡng |
| 83% | Gần đầy (giữ) | Trong vùng trễ 80–85% |
| 100% | Đầy | Đóng gần đầy, mở đầy |
| 82% | Gần đầy | Đóng đầy; vẫn trong vùng trễ nên mở gần đầy |
| 79% | Không | Dưới 80%: đóng cảnh báo |

![Hình 5.2. Biểu đồ trạng thái cảnh báo của một khu vực](../hinh/trang_thai_canh_bao.png){w=15}

## 5.7. Đọc biển số hai bước

**Mục đích.** Từ ảnh ô tô ở cổng, đọc ra chuỗi biển số. **Đầu ra:** tối đa 3 biển số, mỗi biển gồm hộp bao, chuỗi đọc được, độ tin cậy biển và độ tin cậy ký tự. Mã nguồn: `read_plates` trong `app/plate_reader.py`. Hình 5.3 tóm tắt toàn bộ các bước, gồm cả phần ghép ký tự ở mục 5.8.

![Hình 5.3. Các bước đọc biển số và đối chiếu danh sách ô tô](../hinh/quy_trinh_doc_bien_so.png)

1. **Tìm biển số:** YOLOv8n thứ nhất chạy trên ảnh 320, ngưỡng tin cậy 0,4. Các biển tìm được sắp theo độ tin cậy giảm dần, giữ tối đa 3 biển.
2. **Cắt vùng biển:** với biển có hộp (x₁, y₁, x₂, y₂), vùng cắt được nới mỗi phía 6% chiều rộng và 12% chiều cao, rồi giới hạn trong ảnh, để không mất nét chữ sát viền:

$$ theo trục x: từ x₁ − 0,06 × (x₂ − x₁) tới x₂ + 0,06 × (x₂ − x₁) |
$$ theo trục y: từ y₁ − 0,12 × (y₂ − y₁) tới y₂ + 0,12 × (y₂ − y₁) | (5.7)

3. **Tìm ký tự:** YOLOv8n thứ hai chạy trên vùng cắt, ảnh 256, ngưỡng 0,35, NMS không phân biệt lớp. Kết quả là danh sách ký tự, mỗi ký tự có hộp, nhãn (0–9, A–Z) và độ tin cậy.
4. **Ghép chuỗi** (mục 5.8). Độ tin cậy ký tự của cả biển là độ tin cậy **thấp nhất** trong các ký tự; độ tin cậy chung là min(độ tin cậy biển, độ tin cậy ký tự), tức biển chỉ tin cậy bằng phần yếu nhất của nó.
5. **Chọn biển để ghi lượt:** ưu tiên biển có chuỗi đúng định dạng, sau đó biển có độ tin cậy phát hiện cao nhất.

## 5.8. Ghép ký tự thành biển số

**Mục đích.** Biến danh sách ký tự (không có thứ tự) thành chuỗi biển số đúng định dạng. Mã nguồn: `read_chars` trong `app/plate_text.py`.

Biển số ô tô Việt Nam gồm **2 số mã tỉnh**, **sê-ri 1–2 chữ cái** (có thể kèm 1 số) và **4–5 số thứ tự**; có loại một dòng (51G-290.34) và hai dòng (30A trên, 123.45 dưới).

1. **Bỏ ký tự trùng:** sắp ký tự theo độ tin cậy giảm dần; giữ một ký tự nếu IoU của nó với mọi ký tự đã giữ đều < 0,6. Hai hộp chồng nhau nhiều là cùng một ký tự bị đoán hai lớp.
2. **Chia dòng:** sắp ký tự theo tung độ tâm; gọi h là chiều cao trung vị của các ký tự. Tìm khoảng cách dọc lớn nhất giữa hai tâm liên tiếp; nếu khoảng cách này > 0,5 × h thì biển có hai dòng, cắt tại đó. Mỗi dòng sắp theo hoành độ tâm từ trái sang phải; đọc dòng trên trước. Dùng trung vị để một ký tự bị phát hiện cao bất thường không làm sai ngưỡng.
3. **Sửa nhầm chữ – số theo vị trí:** ký tự 1, 2 (mã tỉnh) và từ ký tự 5 trở đi (số thứ tự) phải là số; ký tự 3 (đầu sê-ri) phải là chữ; ký tự 4 giữ nguyên vì có thể là chữ hoặc số. Bảng đổi: D, O, Q, U → 0; I, T, L → 1; Z → 2; A → 4; S → 5; G → 6; B → 8 và ngược lại 0 → D; 1 → T; 2 → Z; 4 → A; 5 → S; 6 → G; 8 → B. Chỉ sửa khi chuỗi có ít nhất 7 ký tự.
4. **Kiểm tra định dạng:** chuỗi đã chuẩn hoá phải khớp mẫu `^(\d{2})([A-Z]{1,2}\d??)(\d{4,5})$`: 2 số, sê-ri 1–2 chữ cái có thể kèm 1 số, 4–5 số. Dấu `??` ưu tiên sê-ri ngắn: 51G29034 được tách thành 51 · G · 29034, không phải 51 · G2 · 9034.
5. **Hiển thị:** số thứ tự 5 chữ số thêm dấu chấm, giữa sê-ri và số thứ tự thêm gạch ngang: 51G29034 → 51G-290.34. Với biển hai dòng, số ký tự dòng trên cho biết chỗ tách sê-ri, ví dụ 29D163516 với dòng trên 4 ký tự → 29D1-635.16.

**Ví dụ** (chạy bằng mã nguồn của hệ thống): biển vuông 30A / 123.45, mô hình trả 9 ký tự, trong đó có một ký tự “4” (độ tin cậy 0,60) nằm gần trùng với ký tự “A” (0,93), và chữ “S” ở cuối thay cho số 5.

Table: Bảng 5.4. Ví dụ ghép ký tự {w=26,74}
| Bước | Kết quả |
|---|---|
| Ký tự từ mô hình | 3, 0, A, 4 (trùng chỗ A), 1, 2, 3, 4, S |
| Bỏ ký tự trùng | “4” có IoU ≥ 0,6 với “A” và tin cậy thấp hơn → bỏ |
| Chia dòng | Chiều cao ký tự 40, khoảng cách tâm hai dòng 50 > 20 → hai dòng: 30A / 1234S |
| Sửa theo vị trí | “S” ở vị trí 8 phải là số → 5; chuỗi 30A12345 |
| Kiểm tra định dạng | 30 · A · 12345: hợp lệ |
| Hiển thị | 30A-123.45; độ tin cậy ký tự 0,90 (thấp nhất trong các ký tự còn lại) |

Một ví dụ khác cho bước sửa lỗi: mô hình đọc SIG29O34 (nhầm 5 thành S, 1 thành I, 0 thành O). Sau khi sửa theo vị trí thu được 51G29034, hiển thị 51G-290.34.

## 5.9. Đối chiếu biển số với danh sách ô tô

**Mục đích.** Xác định biển số đọc được là xe đã đăng ký nào, hay là xe lạ. Mã nguồn: `find_vehicle` trong `app/gate.py`.

**Chuẩn hoá.** Bỏ mọi ký tự không phải chữ, số và đổi Đ thành D: 51G-290.34 → 51G29034. Danh sách ô tô có thể nhập có hoặc không có dấu gạch, dấu chấm mà vẫn so được.

**Khoảng cách Levenshtein** giữa hai chuỗi a, b là số phép thêm, xoá hoặc thay ký tự ít nhất để biến a thành b. Tính bằng quy hoạch động: gọi D[i][j] là khoảng cách giữa i ký tự đầu của a và j ký tự đầu của b, với D[i][0] = i, D[0][j] = j và:

$$ D[i][j] = min( D[i−1][j] + 1 ;  D[i][j−1] + 1 ;  D[i−1][j−1] + [aᵢ ≠ bⱼ] ) | (5.8)

ba số hạng lần lượt ứng với xoá, thêm và thay (hoặc giữ nguyên nếu hai ký tự giống nhau). Kết quả là D[|a|][|b|]; độ phức tạp O(|a| × |b|), với biển số chỉ khoảng 9 × 9 = 81 ô.

Ví dụ: 51G29034 và 51G29084 khác 1 ký tự (thay 3 bằng 8), khoảng cách 1; 30A12345 và 30A1245 khoảng cách 1 (thiếu một ký tự).

**Quy tắc đối chiếu:**

1. Có xe có biển số chuẩn hoá **trùng hoàn toàn**: xe đã đăng ký.
2. Không có: tìm các xe có khoảng cách Levenshtein **đúng bằng 1**. Nếu có **duy nhất một** xe như vậy thì coi là khớp gần đúng (xe đã đăng ký, ghi chú “lệch 1 ký tự”).
3. Không có xe nào, hoặc có từ hai xe trở lên cùng lệch 1 ký tự: xe lạ. Trường hợp nhiều xe, hệ thống không đoán, vì gán nhầm chủ xe nguy hiểm hơn báo xe lạ để nhân viên kiểm tra.

Quy tắc này chịu được lỗi đọc sai một ký tự, loại lỗi hay gặp nhất: hai trong bốn ảnh đọc sai ở toàn luồng là lệch đúng một ký tự.

## 5.10. Ghép lượt vào – ra và xác định xe trong bãi

Mỗi lượt qua cổng lưu một **khoá ghép lượt** (`plate_key`): biển số chuẩn hoá của xe đã đăng ký nếu khớp được (kể cả khớp gần đúng), ngược lại là biển số chuẩn hoá đọc được. Nhờ vậy, xe đã đăng ký mà lúc vào đọc đúng, lúc ra đọc lệch một ký tự vẫn có cùng khoá.

- **Tìm lượt vào khi xe ra:** lấy lượt gần nhất trước lượt ra có cùng khoá. Nếu lượt đó là lượt vào thì dùng làm giờ vào; nếu là lượt ra (ra hai lần liên tiếp) thì coi như không có lượt vào.
- **Xe đang trong bãi:** với mỗi khoá, lấy lượt có mã lớn nhất (mới nhất); xe đang trong bãi là các khoá có lượt mới nhất là lượt vào. Hệ thống làm việc này bằng một truy vấn SQL gộp theo khoá (`GROUP BY plate_key`, lấy `MAX(id)`).

## 5.11. Tính phí

Thuật toán tính phí, công thức và ví dụ được trình bày ở Chương 4. Hàm `create_for_exit` gọi thuật toán ghép lượt (mục 5.10) để có thời gian gửi, rồi gọi `compute_fee` và lập phiếu thu trong cùng giao dịch với lượt ra.

## 5.12. Điều hướng tới chỗ trống

### 5.12.1. Mô hình hoá bãi thành đồ thị

Đường xe chạy trong bãi được mô hình hoá thành **đồ thị vô hướng có trọng số** (Hình 5.4), khai báo trong tệp `data/duong_di_pucpr.json`:

- **12 nút:** cổng chính (CONG), điểm nối lối vào với đường trục (SC), 5 điểm giao giữa đường trục và các làn (S1–S5), 5 đầu làn phía trái (W1–W5). Toạ độ nút chuẩn hoá theo khung hình camera 1280 × 720, giống vùng ô đỗ.
- **11 cạnh có tên:** lối vào, đường trục bên phải, năm làn A–B–C, D–E, F–G, H–I, J–K–L. Tên cạnh dùng khi chỉ đường bằng lời.
- **Bảng gắn hàng với làn:** mỗi hàng ô gắn với làn phục vụ nó, ví dụ hàng A, B, C với làn A–B–C (nối S1 và W1).

Trọng số cạnh là độ dài đoạn thẳng tính bằng điểm ảnh trên khung hình:

$$ w(u, v) = √( ((xᵤ − xᵥ) × 1280)² + ((yᵤ − yᵥ) × 720)² ) | (5.9)

![Hình 5.4. Sơ đồ đường đi trong bãi thử nghiệm và đường đi ngắn nhất tới ô C20](../hinh/so_do_duong_di.png){w=16}

### 5.12.2. Thuật toán Dijkstra

**Mục đích.** Tìm độ dài đường đi ngắn nhất d(v) từ cổng tới mọi nút, cùng nút liền trước của mỗi nút để truy vết đường đi. Dijkstra áp dụng được vì mọi trọng số đều không âm.

```
d[CONG] = 0; mọi nút khác d = ∞
hàng đợi ưu tiên Q = {(0, CONG)}
trong khi Q còn phần tử:
    lấy (c, u) có c nhỏ nhất khỏi Q
    nếu c > d[u]: bỏ qua     # bản ghi cũ, đã có đường ngắn hơn
    với mỗi nút kề v của u, cạnh dài w:
        nếu c + w < d[v]:
            d[v] = c + w;  truoc[v] = u
            đưa (d[v], v) vào Q
```

Mỗi lần lấy ra nút có khoảng cách tạm thời nhỏ nhất thì khoảng cách đó là chính thức, vì mọi đường khác tới nút này đều đi qua một nút có khoảng cách lớn hơn hoặc bằng. Với hàng đợi ưu tiên (`heapq`), độ phức tạp là O((|V| + |E|) log |V|); đồ thị bãi chỉ có 12 nút và 11 cạnh nên Dijkstra chạy tức thì. Bảng 5.5 là kết quả trên đồ thị thật, theo thứ tự các nút được lấy ra.

Table: Bảng 5.5. Kết quả Dijkstra từ cổng trên sơ đồ bãi thử nghiệm (điểm ảnh) {w=14,18,18,50}
| Nút | d(nút) | Nút liền trước | Ghi chú |
|---|---|---|---|
| CONG | 0,0 | — | Cổng chính |
| SC | 76,8 | CONG | Hết lối vào: (0,99 − 0,93) × 1280 = 76,8 |
| S5 | 156,0 | SC | Đầu làn J–K–L: 76,8 + 0,11 × 720 = 156,0 |
| S4 | 195,6 | SC | Đầu làn H–I: 76,8 + 0,165 × 720 = 195,6 |
| S3 | 337,7 | S4 | Đầu làn F–G: 195,6 + √(38,4² + 136,8²) = 337,7 |
| S2 | 448,9 | S3 | Đầu làn D–E |
| S1 | 552,5 | S2 | Đầu làn A–B–C |
| W5, W4, W3, W2, W1 | 1.320,8; 1.386,0; 1.489,7; 1.562,5; 1.589,3 | S5, S4, S3, S2, S1 | Cuối các làn phía trái |

### 5.12.3. Độ dài đường đi tới một ô

Ô s thuộc làn có hai đầu a, b. Gọi c là tâm ô (trung bình các đỉnh đa giác). Xe đi tới một đầu làn, chạy dọc làn tới **điểm chiếu f** của c lên đoạn ab, rồi rẽ vào ô. Điểm chiếu được giới hạn trong đoạn ab:

$$ λ = clamp( ((c − a) · (b − a)) ÷ |b − a|² , 0, 1 );   f = a + λ × (b − a) | (5.10)

trong đó “·” là tích vô hướng, clamp giới hạn giá trị trong [0, 1]. Độ dài đường đi tới ô là:

$$ L(s) = min( d(a) + |a f| ;  d(b) + |b f| ) + |f c| | (5.11)

**Ví dụ ô C20** (hàng C, làn A–B–C nối S1 và W1). Tâm ô c = (585,1; 79,2), điểm chiếu lên làn f = (585,1; 54,0):

- Đi qua S1: d(S1) + |S1 f| = 552,5 + 477,3 = 1.029,8.
- Đi qua W1: d(W1) + |W1 f| = 1.589,3 + 559,5 = 2.148,8.
- L(C20) = 1.029,8 + |f c| = 1.029,8 + 25,2 ≈ **1.055** điểm ảnh, trong khi khoảng cách đường chim bay từ cổng chỉ khoảng 804.

**Vì sao không dùng đường chim bay.** Ô I28 nằm gần cổng nhất trên ảnh (74 điểm ảnh) nhưng xe phải đi hết lối vào rồi rẽ vào đường trục mới tới được, nên theo đường đi chỉ đứng thứ 7 (276 điểm ảnh). Ô gần cổng nhất theo đường đi là L14 (187 điểm ảnh), xa nhất là C01 (1.624 điểm ảnh). Với 20.000 cặp ô chọn ngẫu nhiên, 3,7% số cặp bị đảo thứ tự xa – gần nếu dùng đường chim bay.

### 5.12.4. Chọn ô gợi ý và giữ chỗ

1. Lấy các ô đang hoạt động có trạng thái **trống** trong khu vực mà cổng dẫn vào.
2. Bỏ các ô **đang giữ chỗ**: ô đã được gợi ý trong 10 phút gần nhất.
3. Tính L(s) cho từng ô còn lại; sắp tăng dần theo L(s), bằng nhau thì theo mã ô.
4. Chọn ô đầu tiên; lưu gợi ý (ô, độ dài, đường đi, các bước chỉ đường). Gợi ý được lưu đồng nghĩa với việc giữ chỗ ô đó 10 phút.
5. Không còn ô nào: báo hết chỗ.

Đồ thị được dựng lại và Dijkstra chạy lại ở mỗi lần gợi ý, nên luôn dùng trạng thái ô mới nhất. Tính đường đi tới toàn bộ 315 ô mất khoảng 7 ms. Khi kiểm thử cho nhiều xe vào liên tiếp lúc camera chưa cập nhật, ba lần gợi ý cho ba ô khác nhau (I27, G10, A05) theo đúng thứ tự gần cổng; lần thứ tư báo hết chỗ vì mọi ô trống còn lại đều đang được giữ.

### 5.12.5. Chỉ đường bằng lời

Hệ thống duyệt các đoạn trên đường đi; mỗi khi sang đoạn có tên khác (ví dụ từ “lối vào” sang “đường trục bên phải”), hướng rẽ tại điểm chuyển q được xác định từ điểm trước p và điểm sau r. Với v₁ = q − p và v₂ = r − q (toạ độ điểm ảnh):

$$ tích có hướng = v₁ₓ × v₂ᵧ − v₁ᵧ × v₂ₓ |
$$ góc lệch = atan2( |tích có hướng| , v₁ · v₂ ) | (5.12)

- Góc lệch < 30°: **đi thẳng**.
- Ngược lại, tích có hướng **dương là rẽ phải**, **âm là rẽ trái**. Dấu ngược với quy ước toán học thông thường vì trục y của ảnh hướng xuống dưới.

Bước cuối cùng dùng cùng công thức với ba điểm: đầu làn, điểm chiếu f, tâm ô, để cho biết ô nằm bên trái hay bên phải làn.

**Ví dụ ô C20.** Tại SC: đi từ cổng (1267,2; 504,0) tới SC (1190,4; 504,0) rồi lên S4 (1190,4; 385,2): v₁ = (−76,8; 0), v₂ = (0; −118,8), tích có hướng = (−76,8) × (−118,8) − 0 = 9.123,8 > 0, góc 90°: **rẽ phải**. Tại S1: v₁ = (−51,2; −90,0), v₂ = (−477,3; 0), tích có hướng = −42.957 < 0, góc khoảng 60°: **rẽ trái**. Từ f vào tâm ô: tích có hướng âm nên ô ở **bên trái**. Kết quả: “Từ cổng chính đi theo lối vào → Rẽ phải vào đường trục bên phải → Rẽ trái vào làn A–B–C → Ô C20 ở bên trái (hàng C)”.

### 5.12.6. Bảng chỉ dẫn theo làn

Với mỗi làn: đếm số ô trống và số ô đang giữ chỗ của các hàng thuộc làn, tính số chỗ còn mời được (trống trừ đang giữ chỗ); lấy đầu làn gần cổng hơn theo d(·), truy vết đường đi từ cổng tới đó và tính chuỗi hướng rẽ để vẽ mũi tên. Các làn được sắp từ gần tới xa. Bảng chỉ dẫn còn hiện ô sẽ mời xe tiếp theo vào (chạy lại mục 5.12.4 nhưng không lưu) và các gợi ý gần đây.

**Hạn chế:** khoảng cách tính bằng điểm ảnh trên ảnh camera nên chịu ảnh hưởng của phối cảnh (các làn xa camera bị co ngắn), chỉ dùng để so sánh xa – gần, chưa quy đổi ra mét; sơ đồ đường đi khai báo thủ công cho một camera; hệ thống chưa biết xe có đỗ đúng ô được gợi ý hay không.

## 5.13. Bảo mật đăng nhập

**Lưu mật khẩu bằng PBKDF2-HMAC-SHA256.** Không lưu mật khẩu gốc. Khi tạo hoặc đổi mật khẩu, hệ thống sinh **salt** ngẫu nhiên 16 byte và lặp hàm băm HMAC-SHA256 **240.000 lần**:

$$ mã băm = PBKDF2(SHA256, mật khẩu, salt, 240.000) | (5.13)

CSDL lưu chuỗi `pbkdf2_sha256$240000$salt$mã băm`. Khi đăng nhập, hệ thống tính lại với salt đã lưu và so sánh bằng hàm so sánh thời gian hằng (`hmac.compare_digest`) để không lộ thông tin qua thời gian phản hồi. Salt làm hai người cùng mật khẩu có mã băm khác nhau; số vòng lặp lớn làm việc dò mật khẩu từ mã băm rất chậm.

**Phiên đăng nhập bằng chữ ký HMAC.** Sau khi đăng nhập, máy chủ cấp cookie chứa `mã người dùng : thời điểm hết hạn : chữ ký` (mã hoá base64), hạn 12 giờ:

$$ khoá ký = khoá bí mật ‖ mã băm mật khẩu hiện tại |
$$ chữ ký = HMAC-SHA256( khoá ký , “mã người dùng:hết hạn” ) | (5.14)

Mỗi yêu cầu, máy chủ tính lại chữ ký và so sánh. Vì khoá ký có chứa mã băm mật khẩu hiện tại, khi người dùng đổi mật khẩu thì mọi phiên cũ tự mất hiệu lực, không cần lưu phiên trong CSDL. Cookie đặt cờ HttpOnly (JavaScript không đọc được) và SameSite=Lax.

**Chống dò mật khẩu.** Với mỗi tên đăng nhập, hệ thống nhớ thời điểm các lần đăng nhập sai trong 5 phút gần nhất (cửa sổ trượt). Đủ 5 lần sai thì từ chối đăng nhập (mã 429) cho tới khi lần sai cũ nhất ra khỏi cửa sổ 5 phút. Đăng nhập đúng thì xoá danh sách.

## 5.14. Thống kê tỷ lệ lấp đầy theo giờ

Các lần nhận diện của khu vực trong khoảng thời gian chọn (tối đa 31 ngày) được gộp theo giờ (`YYYY-MM-DD HH:00`). Với mỗi giờ h:

$$ tỷ lệ lấp đầy(h) = trung bình(số ô có xe) ÷ trung bình(tổng số ô) × 100% | (5.15)

**Giờ cao điểm** là giờ có tỷ lệ lấp đầy lớn nhất, **giờ vắng nhất** là giờ có tỷ lệ nhỏ nhất. Tỷ lệ lấp đầy trung bình của cả khoảng là trung bình có trọng số theo số lần nhận diện của từng giờ. Doanh thu theo ngày cộng số tiền các phiếu “Đã thu” theo ngày thu tiền.

## 5.15. Các độ đo đánh giá

Table: Bảng 5.6. Các độ đo dùng để đánh giá {w=22,40,38}
| Độ đo | Công thức, ý nghĩa | Kết quả chính |
|---|---|---|
| Precision | TP ÷ (TP + FP): trong các dự đoán “có”, bao nhiêu phần đúng | Ô có xe: 0,988 |
| Recall | TP ÷ (TP + FN): trong các đối tượng thật, tìm được bao nhiêu phần | Ô có xe: 0,984 |
| F1 | 2 × Precision × Recall ÷ (Precision + Recall) | Trạng thái ô: 0,986 |
| Accuracy | (TP + TN) ÷ tổng số lượt ô | Trạng thái ô: 98,67% |
| mAP@0.5 | Trung bình diện tích dưới đường cong Precision – Recall, ngưỡng IoU 0,5 | Ô tô 0,988; biển số 0,989; ký tự 0,982 |
| mAP@0.5:0.95 | Trung bình AP ở 10 ngưỡng IoU 0,5–0,95, phản ánh cả độ khớp hộp | Ô tô 0,639 |
| MAE, RMSE đếm xe | Trung bình sai số tuyệt đối, căn trung bình bình phương sai số của số xe mỗi ảnh | MAE 3,44; RMSE 4,74 xe/ảnh |
| Đúng cả biển | Tỷ lệ ảnh đọc đúng toàn bộ chuỗi biển số | 94,1% ô tô; 96,3% xe máy (toàn luồng) |
| Độ chính xác ký tự | 1 − khoảng cách Levenshtein ÷ độ dài đáp án, trung bình trên các ảnh | 97,8% ô tô; 99,4% xe máy |

Với trạng thái ô, TP là ô có xe được báo có xe, TN là ô trống được báo trống, FP là ô trống bị báo có xe, FN là ô có xe bị báo trống. Với mô hình phát hiện, một dự đoán là đúng (TP) khi có IoU ≥ 0,5 với một hộp thật cùng lớp.

# Phụ lục. Tham số mặc định

Các tham số dưới đây đọc từ biến môi trường (tệp `app/config.py` và `app/main.py`), đổi được mà không sửa mã nguồn.

Table: Bảng P.1. Tham số mặc định của các thuật toán {w=40,25,35}
| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `TLU_MODEL_PATH` | best.pt | Trọng số YOLOv8m phát hiện ô tô |
| `TLU_DETECT_CONF` | 0,35 | Ngưỡng tin cậy phát hiện ô tô |
| `TLU_DETECT_IMGSZ` | 640 | Kích thước ảnh đầu vào của YOLOv8m |
| `TLU_SLOT_OVERLAP` | 0,30 | Ngưỡng điểm để gán xe vào ô (mục 5.4) |
| `TLU_SLOT_CONFIRM_FRAMES` | 1 | Số khung hình xác nhận đổi trạng thái ô (mục 5.5) |
| `TLU_ALERT_HYSTERESIS` | 5 | Độ trễ cảnh báo, điểm phần trăm (mục 5.6) |
| `TLU_AUTO_DETECT_SECONDS` | 10 (khi chạy `start_demo`) | Chu kỳ giám sát; 0 là tắt vòng tự động |
| `TLU_PLATE_MODEL`, `TLU_CHAR_MODEL` | best.pt | Trọng số hai mô hình YOLOv8n |
| `TLU_PLATE_CONF`, `TLU_CHAR_CONF` | 0,4; 0,35 | Ngưỡng tin cậy tìm biển số, tìm ký tự |
| `TLU_PLATE_IMGSZ`, `TLU_CHAR_IMGSZ` | 320; 256 | Kích thước ảnh đầu vào của hai mô hình YOLOv8n |
| `TLU_GUIDE_GRAPH` | `data/duong_di_pucpr.json` | Sơ đồ đường đi của bãi |
| `TLU_GUIDE_HOLD_MINUTES` | 10 | Thời gian giữ chỗ ô được gợi ý (phút) |
| `TLU_MEDIA_KEEP` | 300 | Số ảnh kết quả giữ lại cho mỗi camera |
