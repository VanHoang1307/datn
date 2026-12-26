# CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

## 2.1. Khảo sát và xác định yêu cầu

### 2.1.1. Mô tả bài toán

Bãi đỗ ô tô trong khuôn viên trường phục vụ giảng viên, cán bộ, sinh viên và khách. Hoạt động trông giữ hiện dựa vào quan sát trực tiếp của nhân viên, nên gặp các khó khăn: không biết tức thời bãi còn bao nhiêu chỗ và chỗ trống nằm ở đâu; không có số liệu lịch sử để biết giờ cao điểm, mức độ sử dụng; khi bãi gần đầy không có cơ chế báo trước để điều phối sang khu vực khác. Tại cổng, việc ghi nhận xe ra vào, nhận biết xe lạ và thu phí gửi xe đều làm thủ công; người lái vào bãi phải tự đi tìm chỗ trống.

Hệ thống TLU Smart Parking giải quyết bài toán theo quy trình sau:

1. Quản trị viên khai báo khu vực bãi đỗ, camera quan sát khu vực và vùng của từng vị trí đỗ trên ảnh camera.
2. Theo chu kỳ cấu hình (hoặc khi người dùng yêu cầu), hệ thống lấy một khung hình từ mỗi camera, dùng YOLOv8m phát hiện ô tô và xác định trạng thái từng vị trí đỗ.
3. Kết quả được lưu vào CSDL: lần nhận diện, trạng thái mới của từng ô, sự kiện “ô tô vào chỗ”/“ô chuyển sang trống” và ảnh kết quả.
4. Hệ thống tính tỷ lệ lấp đầy của khu vực, tự mở cảnh báo khi bãi gần đầy hoặc đầy và tự đóng khi bãi trở lại bình thường.
5. Quản trị viên và nhân viên theo dõi trên Dashboard, tra cứu lịch sử, xem thống kê và cảnh báo qua trình duyệt web.
6. Tại cổng, ảnh ô tô đi qua được đọc biển số bằng hai mô hình YOLOv8n tự huấn luyện; biển số được đối chiếu với danh sách ô tô đã đăng ký để ghi lượt vào/ra và cảnh báo xe lạ.
7. Khi xe vào, hệ thống chọn ô trống gần cổng nhất theo đường đi trong bãi, giữ ô đó cho xe trong một khoảng thời gian, chỉ đường cho người lái và cập nhật bảng chỉ dẫn số chỗ trống theo từng làn.
8. Khi xe ra, hệ thống ghép với lượt vào gần nhất của cùng biển số, tính phí theo bảng giá của đối tượng và lập phiếu thu; nhân viên xác nhận khi đã thu tiền.

Các nghiệp vụ ở cổng (bước 6–8) dùng lại danh mục ô tô (YC10) làm danh sách đối chiếu và dùng trạng thái ô do quy trình giám sát (bước 2–4) cập nhật làm đầu vào của chức năng điều hướng.

### 2.1.2. Yêu cầu chức năng

Các yêu cầu YC01–YC18 được xác định từ danh sách chức năng trong đề cương sửa đổi; YC16–YC18 là ba chức năng nhận dạng biển số, thu phí và điều hướng được bổ sung vào phạm vi đề tài (Bảng 2.1).

Table: Bảng 2.1. Danh sách yêu cầu chức năng {w=9,30,61}
| Mã | Chức năng | Mô tả |
|---|---|---|
| YC01 | Đăng nhập, quản lý tài khoản | Đăng nhập/đăng xuất, đổi mật khẩu; quản trị viên tạo, sửa, khoá, xoá tài khoản và phân vai trò |
| YC02 | Quản lý khu vực bãi đỗ | Thêm, sửa, xoá, tìm kiếm khu vực; đặt ngưỡng cảnh báo gần đầy cho từng khu |
| YC03 | Quản lý vị trí đỗ | Khai báo mã ô, camera quan sát, vùng ô (đa giác toạ độ chuẩn hoá) và trạng thái sử dụng |
| YC04 | Quản lý camera | Khai báo camera thuộc khu vực, loại nguồn (thư mục ảnh, video, RTSP, webcam), địa chỉ nguồn, trạng thái |
| YC05 | Tiếp nhận ảnh, video | Lấy khung hình từ nguồn của camera; cho phép tải ảnh lên để nhận diện |
| YC06 | Phát hiện ô tô | Phát hiện ô tô trong khung hình bằng mô hình YOLOv8m đã huấn luyện |
| YC07 | Xác định trạng thái ô | Xác định từng ô là trống hay có xe từ các xe phát hiện được |
| YC08 | Hiển thị theo thời gian thực | Dashboard tự làm mới, hiển thị ảnh kết quả mới nhất và sơ đồ trạng thái các ô |
| YC09 | Theo dõi số chỗ | Hiển thị tổng số ô, số ô có xe, số ô trống, tỷ lệ lấp đầy |
| YC10 | Quản lý thông tin ô tô | Thêm, sửa, xoá, tìm kiếm thông tin ô tô (biển số, chủ xe, đối tượng, hãng, màu) |
| YC11 | Lưu lịch sử | Lưu mọi lần nhận diện kèm ảnh và mọi sự kiện thay đổi trạng thái ô; tra cứu, lọc |
| YC12 | Thống kê | Tỷ lệ lấp đầy trung bình theo giờ, giờ cao điểm, số xe theo từng lần nhận diện |
| YC13 | Biểu đồ trên Dashboard | Biểu đồ tình trạng sử dụng và diễn biến tỷ lệ lấp đầy |
| YC14 | Cảnh báo | Tự động cảnh báo khi khu vực gần đầy hoặc đầy, khi camera lỗi; tự đóng khi trở lại bình thường |
| YC15 | Đánh giá độ chính xác | Công cụ đánh giá mô hình và hệ thống trên tập kiểm tra; hiển thị kết quả trên trang thống kê |
| YC16 | Nhận dạng biển số tại cổng | Đọc biển số ô tô từ ảnh camera cổng, đối chiếu với danh sách ô tô, ghi lượt vào/ra, cảnh báo xe lạ, thống kê số xe đang trong bãi |
| YC17 | Thu phí gửi xe | Bảng giá theo đối tượng do quản trị viên cấu hình; tự lập phiếu thu khi xe ra theo thời gian gửi; nhân viên xác nhận đã thu; thống kê doanh thu, phí tạm tính của xe đang trong bãi |
| YC18 | Điều hướng tới chỗ trống | Gợi ý ô trống gần cổng nhất cho xe vừa vào và giữ chỗ trong một khoảng thời gian; vẽ đường đi và chỉ dẫn bằng lời; bảng chỉ dẫn số chỗ trống theo từng làn, tự làm mới |

### 2.1.3. Yêu cầu phi chức năng

Table: Bảng 2.2. Yêu cầu phi chức năng {w=20,80}
| Nhóm | Yêu cầu |
|---|---|
| Độ chính xác | Độ chính xác xác định trạng thái ô trên tập kiểm tra đạt trên 95% |
| Hiệu năng | Một lần nhận diện (camera 315 ô) hoàn thành trong vài giây trên máy tính không có GPU; các trang giao diện phản hồi dưới 1 giây |
| Bảo mật | Bắt buộc đăng nhập với mọi trang và API; mật khẩu lưu dạng băm có salt; phân quyền quản trị viên/nhân viên; hạn chế dò mật khẩu |
| Tin cậy | Lỗi của một camera không làm dừng hệ thống; dữ liệu nhất quán khi nhiều yêu cầu nhận diện chạy đồng thời |
| Dễ sử dụng | Giao diện tiếng Việt, trực quan (màu đỏ: có xe, xanh: trống), dùng được trên máy tính và điện thoại |
| Mở rộng | Thêm khu vực, camera, vị trí đỗ không cần sửa mã nguồn; thay mô hình bằng cấu hình |
| Triển khai | Chạy được trên một máy Windows phổ thông; khởi động demo bằng một thao tác; không phụ thuộc Internet |

## 2.2. Phân tích chức năng

### 2.2.1. Biểu đồ phân rã chức năng

Các chức năng của hệ thống được phân thành chín nhóm (Hình 2.1): quản trị hệ thống, quản lý danh mục, nhận diện ô tô, giám sát thời gian thực, nhận dạng biển số tại cổng, thu phí gửi xe, điều hướng tới chỗ trống, lịch sử – thống kê và đánh giá hệ thống.

![Hình 2.1. Biểu đồ phân rã chức năng hệ thống TLU Smart Parking](../hinh/phan_ra_chuc_nang.png)

### 2.2.2. Xác định tác nhân

Table: Bảng 2.3. Các tác nhân của hệ thống {w=22,78}
| Tác nhân | Mô tả |
|---|---|
| Nhân viên bãi xe | Người trực tiếp trông giữ xe. Được xem Dashboard, lịch sử, thống kê, cảnh báo, bảng chỉ dẫn; yêu cầu nhận diện ngay, nhận dạng biển số ở cổng và xác nhận đã thu phí; không được thêm, sửa, xoá dữ liệu danh mục |
| Quản trị viên | Người quản lý bãi đỗ. Có toàn bộ quyền của nhân viên, thêm vào đó quản lý khu vực, vị trí đỗ, camera, ô tô, tài khoản và cấu hình bảng giá gửi xe |
| Camera | Tác nhân hệ thống ngoài, cung cấp khung hình (thư mục ảnh mô phỏng, tệp video, camera IP qua RTSP hoặc webcam) |
| Camera cổng | Tác nhân hệ thống ngoài, cung cấp ảnh ô tô đi qua cổng vào/ra (ảnh tải lên hoặc thư mục ảnh mô phỏng) |

### 2.2.3. Biểu đồ use case tổng quát

![Hình 2.2. Biểu đồ use case tổng quát](../hinh/usecase_tong_quat.png){w=15.5}

Quản trị viên kế thừa toàn bộ use case của nhân viên bãi xe. Use case “Nhận diện ô tô, cập nhật trạng thái ô” được hệ thống tự chạy theo chu kỳ, hoặc được gọi khi người dùng yêu cầu nhận diện ngay; mỗi lần thực hiện luôn kèm việc ghi lịch sử và cập nhật cảnh báo. Use case “Nhận dạng biển số ở cổng” luôn gồm việc đọc biển số, đối chiếu ô tô và ghi lượt vào/ra; khi biển số không có trong danh sách, hệ thống mở rộng thêm bước cảnh báo xe lạ. Với lượt vào, use case này gồm bước gợi ý ô trống và chỉ đường; với lượt ra, gồm bước lập phiếu thu phí. Phiếu thu sau đó được nhân viên xác nhận trong use case “Thu phí gửi xe”.

Table: Bảng 2.4. Danh sách use case {w=10,40,50}
| Mã | Use case | Tác nhân |
|---|---|---|
| UC01 | Đăng nhập, đăng xuất | Nhân viên, Quản trị viên |
| UC02 | Đổi mật khẩu | Nhân viên, Quản trị viên |
| UC03 | Xem Dashboard giám sát | Nhân viên, Quản trị viên |
| UC04 | Yêu cầu nhận diện ngay | Nhân viên, Quản trị viên |
| UC05 | Xem lịch sử nhận diện, sự kiện | Nhân viên, Quản trị viên |
| UC06 | Xem thống kê | Nhân viên, Quản trị viên |
| UC07 | Xem cảnh báo | Nhân viên, Quản trị viên |
| UC08 | Quản lý khu vực bãi đỗ | Quản trị viên |
| UC09 | Quản lý vị trí đỗ | Quản trị viên |
| UC10 | Quản lý camera | Quản trị viên |
| UC11 | Quản lý thông tin ô tô | Quản trị viên |
| UC12 | Quản lý tài khoản | Quản trị viên |
| UC13 | Nhận diện ô tô, cập nhật trạng thái ô | Camera (hệ thống tự chạy) |
| UC14 | Nhận dạng biển số ở cổng | Nhân viên, Quản trị viên; Camera cổng |
| UC15 | Thu phí gửi xe | Nhân viên, Quản trị viên |
| UC16 | Xem bảng chỉ dẫn chỗ trống | Nhân viên, Quản trị viên |
| UC17 | Cấu hình bảng giá gửi xe | Quản trị viên |

### 2.2.4. Đặc tả một số use case chính

Table: Bảng 2.5. Đặc tả use case UC01 – Đăng nhập {w=24,76}
| Use case | UC01 – Đăng nhập |
|---|---|
| Tác nhân | Nhân viên bãi xe, Quản trị viên |
| Mô tả | Người dùng đăng nhập để sử dụng hệ thống |
| Tiền điều kiện | Tài khoản tồn tại và đang hoạt động |
| Luồng chính | 1. Người dùng mở hệ thống; chưa đăng nhập nên được chuyển tới trang đăng nhập.<br>2. Người dùng nhập tên đăng nhập, mật khẩu và bấm “Đăng nhập”.<br>3. Hệ thống kiểm tra mật khẩu với mã băm đã lưu.<br>4. Hệ thống tạo phiên đăng nhập (cookie có chữ ký, hiệu lực 12 giờ), ghi thời điểm đăng nhập và chuyển tới Dashboard. |
| Luồng thay thế | 3a. Sai tên đăng nhập hoặc mật khẩu: thông báo lỗi, quay lại bước 2.<br>3b. Sai liên tiếp 5 lần trong 5 phút: tạm khoá đăng nhập tài khoản đó, báo thời gian chờ. |
| Hậu điều kiện | Người dùng đã đăng nhập; giao diện hiển thị theo vai trò |

Table: Bảng 2.6. Đặc tả use case UC13 – Nhận diện ô tô, cập nhật trạng thái ô {w=24,76}
| Use case | UC13 – Nhận diện ô tô, cập nhật trạng thái ô |
|---|---|
| Tác nhân | Camera; được kích hoạt bởi vòng giám sát định kỳ hoặc UC04 |
| Mô tả | Lấy một khung hình, phát hiện ô tô, cập nhật trạng thái các ô và cảnh báo |
| Tiền điều kiện | Camera đang hoạt động và có vị trí đỗ được gán |
| Luồng chính | 1. Hệ thống lấy khung hình tiếp theo từ nguồn của camera.<br>2. YOLOv8m phát hiện các ô tô trong khung hình.<br>3. Hệ thống gán từng xe vào ô phù hợp nhất và xác định trạng thái từng ô.<br>4. Hệ thống vẽ và lưu ảnh kết quả, ghi bản ghi lần nhận diện.<br>5. Với mỗi ô đổi trạng thái: cập nhật ô và ghi sự kiện “có xe”/“trống”.<br>6. Hệ thống tính tỷ lệ lấp đầy khu vực, mở hoặc đóng cảnh báo tương ứng. |
| Luồng thay thế | 1a. Không đọc được khung hình (mất kết nối, sai đường dẫn): đặt camera sang trạng thái lỗi và mở cảnh báo lỗi camera; kết thúc.<br>Khi camera xử lý thành công trở lại: tự đóng cảnh báo lỗi camera. |
| Hậu điều kiện | Trạng thái ô, lịch sử, cảnh báo trong CSDL phản ánh khung hình mới nhất |

Table: Bảng 2.7. Đặc tả use case UC03 – Xem Dashboard giám sát {w=24,76}
| Use case | UC03 – Xem Dashboard giám sát |
|---|---|
| Tác nhân | Nhân viên bãi xe, Quản trị viên |
| Tiền điều kiện | Đã đăng nhập |
| Luồng chính | 1. Người dùng mở trang Tổng quan và chọn khu vực (nếu có nhiều khu).<br>2. Hệ thống hiển thị tổng số ô, số ô có xe, số ô trống, tỷ lệ lấp đầy và ngưỡng cảnh báo.<br>3. Hệ thống hiển thị ảnh kết quả nhận diện mới nhất, sơ đồ các ô theo hàng (đỏ: có xe, xanh: trống), biểu đồ, sự kiện và cảnh báo đang mở.<br>4. Trang tự làm mới dữ liệu mỗi 5 giây. |
| Luồng mở rộng | Người dùng bấm “Nhận diện ngay” (UC04): hệ thống thực hiện UC13 cho các camera của khu vực và cập nhật trang. |
| Hậu điều kiện | Không thay đổi dữ liệu (trừ khi thực hiện UC04) |

Table: Bảng 2.8. Đặc tả use case UC09 – Quản lý vị trí đỗ {w=24,76}
| Use case | UC09 – Quản lý vị trí đỗ |
|---|---|
| Tác nhân | Quản trị viên |
| Tiền điều kiện | Đã đăng nhập với vai trò quản trị viên; khu vực đã tồn tại |
| Luồng chính | 1. Quản trị viên mở trang Vị trí đỗ; hệ thống hiển thị danh sách ô kèm khu vực, camera, trạng thái.<br>2. Quản trị viên chọn Thêm hoặc Sửa; hệ thống hiển thị biểu mẫu.<br>3. Quản trị viên nhập khu vực, camera, mã ô, vùng ô (danh sách toạ độ chuẩn hoá 0..1) và trạng thái sử dụng, rồi bấm Lưu.<br>4. Hệ thống kiểm tra dữ liệu và lưu; danh sách được cập nhật. |
| Luồng thay thế | 4a. Mã ô trùng trong cùng khu vực hoặc khu vực không tồn tại: báo lỗi 409.<br>4b. Vùng ô ít hơn 3 điểm hoặc toạ độ ngoài khoảng 0..1: báo lỗi 422.<br>Xoá: hệ thống hỏi xác nhận rồi xoá ô cùng lịch sử sự kiện của ô. |
| Hậu điều kiện | Lần nhận diện tiếp theo dùng danh sách ô mới |

Table: Bảng 2.9. Đặc tả use case UC06 – Xem thống kê {w=24,76}
| Use case | UC06 – Xem thống kê |
|---|---|
| Tác nhân | Nhân viên bãi xe, Quản trị viên |
| Tiền điều kiện | Đã đăng nhập |
| Luồng chính | 1. Người dùng mở trang Thống kê và chọn khoảng thời gian (24 giờ, 7 ngày, 30 ngày).<br>2. Hệ thống tổng hợp các lần nhận diện theo từng giờ, tính tỷ lệ lấp đầy trung bình, giờ cao điểm, giờ vắng nhất.<br>3. Hệ thống hiển thị biểu đồ cột theo giờ, biểu đồ số xe theo từng lần nhận diện và bảng độ chính xác của hệ thống nhận diện. |
| Hậu điều kiện | Không thay đổi dữ liệu |

Table: Bảng 2.10. Đặc tả use case UC12 – Quản lý tài khoản {w=24,76}
| Use case | UC12 – Quản lý tài khoản |
|---|---|
| Tác nhân | Quản trị viên |
| Tiền điều kiện | Đã đăng nhập với vai trò quản trị viên |
| Luồng chính | 1. Quản trị viên mở trang Tài khoản; hệ thống hiển thị danh sách tài khoản (không kèm mật khẩu).<br>2. Quản trị viên thêm tài khoản: nhập tên đăng nhập, họ tên, vai trò, mật khẩu (tối thiểu 8 ký tự).<br>3. Hệ thống băm mật khẩu và lưu tài khoản. |
| Luồng thay thế | Tên đăng nhập trùng: báo lỗi 409. Quản trị viên tự hạ quyền, tự khoá hoặc tự xoá tài khoản của mình: bị từ chối (400), để hệ thống luôn còn quản trị viên.<br>Khoá tài khoản hoặc đổi mật khẩu: mọi phiên đăng nhập cũ của tài khoản đó mất hiệu lực. |
| Hậu điều kiện | Danh sách tài khoản được cập nhật |

Table: Bảng 2.11. Đặc tả use case UC14 – Nhận dạng biển số ở cổng {w=24,76}
| Use case | UC14 – Nhận dạng biển số ở cổng |
|---|---|
| Tác nhân | Nhân viên bãi xe, Quản trị viên; Camera cổng |
| Mô tả | Đọc biển số ô tô đi qua cổng, đối chiếu với danh sách ô tô đã đăng ký, ghi lượt vào/ra; gợi ý chỗ cho xe vào, lập phiếu thu cho xe ra |
| Tiền điều kiện | Đã đăng nhập; đã có tệp trọng số của mô hình tìm biển số và mô hình đọc ký tự |
| Luồng chính | 1. Người dùng mở trang Cổng vào/ra, chọn hướng (vào hoặc ra), tải ảnh xe lên hoặc lấy ảnh tiếp theo của camera cổng mô phỏng.<br>2. Hệ thống tìm vùng biển số bằng mô hình YOLOv8n thứ nhất, cắt vùng biển và tìm từng ký tự bằng mô hình YOLOv8n thứ hai.<br>3. Hệ thống xếp ký tự thành một hoặc hai dòng, sửa nhầm lẫn chữ – số theo vị trí và ghép thành biển số (ví dụ 51G-290.34).<br>4. Hệ thống tìm biển số trong danh sách ô tô; nếu không khớp hoàn toàn nhưng lệch đúng một ký tự với duy nhất một ô tô thì coi là khớp gần đúng.<br>5. Hệ thống lưu ảnh kết quả và ghi lượt vào/ra với kết quả: ô tô đã đăng ký, xe lạ hoặc không đọc được.<br>6. Với lượt vào: hệ thống chọn ô trống gần cổng nhất chưa được giữ cho xe khác, lưu gợi ý kèm đường đi và các bước chỉ đường. Với lượt ra: hệ thống tìm lượt vào gần nhất của biển số, tính phí theo bảng giá của đối tượng và lập phiếu thu.<br>7. Giao diện hiển thị biển số, chủ xe, độ tin cậy, ô gợi ý và đường đi trên ảnh bãi (xe vào) hoặc số tiền cần thu (xe ra); Dashboard cập nhật số lượt, số xe đang trong bãi và số tiền đã thu trong ngày. |
| Luồng thay thế | 2a. Không tìm thấy biển số, hoặc chuỗi đọc được sai định dạng biển số: ghi lượt “không đọc được” để nhân viên kiểm tra bằng mắt.<br>4a. Xe lạ: trang Cổng vào/ra và Dashboard hiển thị cảnh báo xe lạ trong 15 phút; quản trị viên có thể bấm “Đăng ký ô tô này” để thêm ô tô với biển số đã điền sẵn.<br>6a. Bãi hết chỗ trống: không có gợi ý, giao diện báo bãi không còn ô trống.<br>6b. Lượt ra không tìm thấy lượt vào: tính một lượt theo giá lượt đầu và ghi chú trên phiếu. Đối tượng miễn phí, hoặc xe ra trong thời gian miễn phí ban đầu: phiếu 0 đồng, trạng thái miễn phí.<br>Lượt không đọc được biển số: không gợi ý, không lập phiếu, nhân viên xử lý thủ công.<br>Chưa có tệp mô hình: báo lỗi 503. |
| Hậu điều kiện | Có thêm một lượt vào/ra trong CSDL; danh sách xe đang trong bãi được cập nhật; có thêm một gợi ý vị trí (xe vào) hoặc một phiếu thu (xe ra) |

Table: Bảng 2.12. Đặc tả use case UC15 – Thu phí gửi xe {w=24,76}
| Use case | UC15 – Thu phí gửi xe |
|---|---|
| Tác nhân | Nhân viên bãi xe, Quản trị viên |
| Mô tả | Xem phiếu thu được lập khi xe ra, thu tiền và xác nhận đã thu; theo dõi doanh thu |
| Tiền điều kiện | Đã đăng nhập; có lượt xe ra đọc được biển số (UC14) |
| Luồng chính | 1. Khi xe ra, kết quả nhận dạng trên trang Cổng vào/ra hiển thị đối tượng, thời gian gửi và số tiền cần thu.<br>2. Nhân viên thu tiền của người lái và bấm “Đã thu”.<br>3. Hệ thống chuyển phiếu sang trạng thái đã thu, ghi thời điểm thu và người thu.<br>4. Trang Thu phí cập nhật số tiền đã thu trong ngày, số phiếu chờ thu, doanh thu 7 ngày và phí tạm tính của các xe đang trong bãi. |
| Luồng thay thế | 2a. Nhân viên mở trang Thu phí, lọc phiếu theo biển số hoặc trạng thái và bấm “Đã thu” trên phiếu cần thu.<br>3a. Phiếu đã thu hoặc miễn phí: hệ thống từ chối xác nhận lại (lỗi 409). |
| Hậu điều kiện | Phiếu thu ở trạng thái đã thu; doanh thu trong ngày được cập nhật |

Table: Bảng 2.13. Đặc tả use case UC16 – Xem bảng chỉ dẫn chỗ trống {w=24,76}
| Use case | UC16 – Xem bảng chỉ dẫn chỗ trống |
|---|---|
| Tác nhân | Nhân viên bãi xe, Quản trị viên (màn hình đặt tại cổng cho người lái xem) |
| Mô tả | Hiển thị số chỗ trống theo từng làn, ô gợi ý cho xe tiếp theo và đường đi tới ô đó |
| Tiền điều kiện | Đã đăng nhập; khu vực có sơ đồ đường đi và đã có kết quả nhận diện trạng thái ô |
| Luồng chính | 1. Người dùng mở trang Bảng chỉ dẫn (có thể bật toàn màn hình).<br>2. Hệ thống tính đường đi ngắn nhất từ cổng tới từng làn, đếm số ô trống và số ô đang giữ chỗ của mỗi làn, sắp các làn từ gần tới xa.<br>3. Bảng hiển thị tổng số chỗ trống, số chỗ trống và mũi tên hướng rẽ của từng làn, ô gợi ý gần nhất kèm đường đi trên ảnh bãi và các gợi ý gần đây.<br>4. Bảng tự làm mới sau mỗi 5 giây. |
| Luồng thay thế | 2a. Người dùng bấm “Gợi ý chỗ cho xe tiếp theo” (xe vào không qua nhận dạng biển số): hệ thống chọn và giữ ô trống gần nhất, hiển thị ô và đường đi.<br>2b. Bãi hết chỗ trống: các làn hiển thị 0 chỗ trống, không có ô gợi ý; nút gợi ý báo bãi đã hết chỗ (lỗi 409). |
| Hậu điều kiện | Không thay đổi dữ liệu, trừ luồng 2a (thêm một gợi ý vị trí) |

## 2.3. Thiết kế kiến trúc hệ thống

Hệ thống có kiến trúc khách – chủ nhiều tầng (Hình 2.3). Trình duyệt chạy giao diện dạng ứng dụng một trang (SPA), giao tiếp với máy chủ qua REST API trả về JSON. Máy chủ ứng dụng viết bằng Python, gồm các tầng: API, nghiệp vụ, mô-đun AI và xử lý kết quả, dữ liệu.

![Hình 2.3. Kiến trúc tổng thể hệ thống TLU Smart Parking](../hinh/kien_truc_he_thong.png)

- **Tầng API** (FastAPI): định tuyến các yêu cầu REST, kiểm tra dữ liệu vào, phục vụ trang web tĩnh. Một middleware kiểm tra phiên đăng nhập và quyền trước mọi yêu cầu.
- **Vòng giám sát định kỳ:** tác vụ nền chạy cùng máy chủ, sau mỗi chu kỳ lấy khung hình từ tất cả camera đang hoạt động và gọi tầng nghiệp vụ.
- **Tầng nghiệp vụ:** điều phối luồng camera → AI → CSDL: lấy khung hình, gọi mô-đun AI, gọi thuật toán xác định ô, ghi lịch sử, cập nhật cảnh báo, dọn ảnh cũ. Mô-đun `gate.py` điều phối luồng ảnh cổng → đọc biển số → đối chiếu ô tô → ghi lượt vào/ra, rồi gọi `guide.py` (gợi ý ô trống, chỉ đường) với lượt vào hoặc `fees.py` (tính phí, lập phiếu thu) với lượt ra.
- **Mô-đun AI:** nạp YOLOv8m một lần (dùng chung cho mọi camera), suy luận và vẽ kết quả bằng OpenCV; `plate_reader.py` nạp hai mô hình YOLOv8n tìm biển số và đọc ký tự. **Thuật toán xác định ô** (`occupancy.py`) và **thuật toán ghép ký tự** (`plate_text.py`) là các mô-đun độc lập, không phụ thuộc CSDL, nhờ đó dùng lại được cho công cụ đánh giá và kiểm thử riêng.
- **Tầng dữ liệu:** SQLAlchemy ORM ánh xạ 12 bảng; ảnh kết quả lưu ở thư mục `media/`, chỉ đường dẫn được lưu trong CSDL; sơ đồ đường đi trong bãi là tệp JSON (`data/duong_di_pucpr.json`).

Cách phân tầng này giúp mỗi thành phần có thể thay thế độc lập: đổi nguồn camera không ảnh hưởng mô-đun AI, đổi mô hình chỉ cần thay tệp trọng số, đổi hệ quản trị CSDL chỉ cần đổi chuỗi kết nối.

## 2.4. Thiết kế xử lý

### 2.4.1. Luồng nhận diện một khung hình

Hình 2.4 mô tả trình tự xử lý khi người dùng yêu cầu nhận diện. Với vòng giám sát định kỳ, bước đầu tiên được thay bằng lời gọi trực tiếp `process_frame()` cho từng camera; các bước sau giống hệt.

![Hình 2.4. Biểu đồ tuần tự nhận diện một khung hình](../hinh/tuan_tu_nhan_dien.png)

Để dữ liệu nhất quán khi vòng giám sát và người dùng cùng yêu cầu nhận diện một camera, mỗi camera có một khoá riêng: tại mỗi thời điểm chỉ một luồng được xử lý camera đó, và trạng thái ô luôn được đọc lại mới nhất từ CSDL trong giao dịch của lần xử lý.

### 2.4.2. Thuật toán xác định trạng thái vị trí đỗ

Mỗi vị trí đỗ được khai báo bằng một đa giác trên ảnh camera, toạ độ chuẩn hoá theo chiều rộng và chiều cao ảnh (0..1) để không phụ thuộc độ phân giải. Với mỗi xe c (hộp bao do YOLOv8m trả về) và mỗi ô s (hình chữ nhật bao của đa giác), điểm chồng lấn được tính:

$$ score(c, s) = S(c ∩ s) ÷ S(s) + [tâm c ∈ s] | (2.1)

trong đó S(·) là diện tích; số hạng thứ hai bằng 1 nếu tâm hộp xe nằm trong đa giác ô, ngược lại bằng 0. Thuật toán:

1. Với mỗi xe, tìm ô có điểm cao nhất. Nếu điểm này lớn hơn hoặc bằng ngưỡng 0,3, xe được gán cho ô đó; mỗi xe chiếm tối đa một ô.
2. Nếu nhiều xe cùng được gán vào một ô, ô giữ xe có độ tin cậy cao nhất.
3. Ô có xe được gán là “có xe”, các ô còn lại là “trống”.

Chia cho diện tích ô (thay vì IoU) giúp xe lớn hơn ô vẫn được nhận đúng; số hạng tâm xe ưu tiên ô thực sự chứa xe khi xe đỗ lệch đè lên ô bên cạnh (Hình 2.5). Ràng buộc “mỗi xe một ô” tránh việc một xe đỗ lệch làm hai ô cùng bị tính là có xe.

![Hình 2.5. Minh hoạ gán ô tô vào vị trí đỗ](../hinh/minh_hoa_gan_o.png){w=13}

![Hình 2.6. Lưu đồ xử lý một khung hình và xác định trạng thái ô](../hinh/luu_do_xac_dinh_o.png){w=11.5}

### 2.4.3. Chống nhiễu trạng thái và cảnh báo có độ trễ

Với camera video, một xe đi ngang qua có thể khiến ô trống bị nhận là có xe trong một khung hình. Hệ thống cho phép cấu hình số khung hình xác nhận N (`TLU_SLOT_CONFIRM_FRAMES`): ô chỉ đổi trạng thái khi trạng thái mới lặp lại N lần liên tiếp. Với camera mô phỏng bằng ảnh tĩnh, N = 1.

Cảnh báo của khu vực có ba mức (Hình 2.7). Nếu chỉ so tỷ lệ lấp đầy với ngưỡng, khi bãi dao động quanh ngưỡng (ví dụ 84%–86%) cảnh báo sẽ bật tắt liên tục. Hệ thống dùng **độ trễ** 5%: cảnh báo gần đầy mở khi tỷ lệ đạt ngưỡng (85%) nhưng chỉ đóng khi tỷ lệ giảm xuống dưới ngưỡng − 5% (80%). Mỗi lần chuyển mức, cảnh báo cũ được đóng (ghi thời điểm đóng) và cảnh báo mới được mở, nên bảng cảnh báo đồng thời là lịch sử các giai đoạn bãi gần đầy, đầy.

![Hình 2.7. Biểu đồ trạng thái cảnh báo của một khu vực](../hinh/trang_thai_canh_bao.png){w=15}

### 2.4.4. Xác thực và phân quyền

- **Lưu mật khẩu:** băm bằng PBKDF2-HMAC-SHA256 [22] với salt ngẫu nhiên và 240.000 vòng lặp; không lưu mật khẩu gốc.
- **Phiên đăng nhập:** sau khi đăng nhập, máy chủ cấp cookie chứa mã người dùng và thời điểm hết hạn, kèm chữ ký HMAC-SHA256 [23]. Khoá ký được ghép từ khoá bí mật của máy chủ và mã băm mật khẩu hiện tại của người dùng, nên khi đổi mật khẩu hoặc khoá tài khoản, mọi phiên cũ tự mất hiệu lực mà không cần lưu phiên trong CSDL. Cookie đặt cờ HttpOnly (JavaScript không đọc được) và SameSite=Lax.
- **Kiểm soát truy cập:** middleware chặn mọi trang và API (kể cả ảnh trong `/media`) khi chưa đăng nhập; các thao tác thêm, sửa, xoá dữ liệu danh mục và mọi API tài khoản chỉ dành cho quản trị viên.
- **Chống dò mật khẩu:** sai 5 lần trong 5 phút với cùng tên đăng nhập thì tạm khoá đăng nhập tên đó.

### 2.4.5. Nhận dạng biển số tại cổng vào/ra

Hình 2.8 mô tả trình tự xử lý một ảnh tại cổng, gồm cả bước gợi ý chỗ cho xe vào và tính phí cho xe ra (mục 2.4.6, 2.4.7). Việc đọc biển số chia hai bước, mỗi bước dùng một mô hình YOLOv8n tự huấn luyện: bước thứ nhất tìm vùng biển số trên ảnh (1 lớp); bước thứ hai tìm từng ký tự trên vùng biển đã cắt (30 lớp: các chữ số 0–9 và 20 chữ cái dùng trên biển số Việt Nam). Coi mỗi ký tự là một đối tượng cần phát hiện giúp dùng lại toàn bộ công cụ YOLOv8 đã dùng cho ô tô, không cần thêm thư viện nhận dạng ký tự quang học (OCR) riêng.

![Hình 2.8. Biểu đồ tuần tự xử lý một lượt xe qua cổng](../hinh/tuan_tu_bien_so.png)

Các ký tự phát hiện được ghép thành biển số theo bốn bước:

1. **Loại hộp trùng:** hai hộp chồng nhau (IoU ≥ 0,6) là cùng một ký tự bị đoán hai lớp; giữ hộp có độ tin cậy cao hơn.
2. **Chia dòng:** sắp các ký tự theo tung độ tâm. Nếu khoảng cách dọc lớn nhất giữa hai tâm liên tiếp vượt 0,5 lần chiều cao ký tự trung vị thì biển có hai dòng (biển vuông); mỗi dòng sắp từ trái sang phải, đọc dòng trên trước.
3. **Sửa nhầm lẫn theo vị trí:** biển số Việt Nam gồm 2 số mã tỉnh, sê-ri 1–2 chữ cái (có thể kèm 1 số) và 4–5 số thứ tự. Vì vậy hai ký tự đầu và các ký tự từ vị trí thứ năm phải là số (O, D → 0; B → 8; S → 5; G → 6...), ký tự thứ ba phải là chữ (8 → B, 0 → D...).
4. **Kiểm tra định dạng và hiển thị:** chuỗi phải khớp mẫu biển số; số thứ tự 5 chữ số được hiển thị dạng 290.34. Chuỗi sai định dạng được ghi nhận là “không đọc được”.

Khi đối chiếu, biển số được chuẩn hoá (bỏ dấu gạch, dấu chấm, khoảng trắng) rồi so với danh sách ô tô. Nếu không khớp hoàn toàn, hệ thống tính khoảng cách chỉnh sửa Levenshtein [25] (số phép thêm, xoá, thay ký tự ít nhất để biến chuỗi này thành chuỗi kia) với các biển đã đăng ký; biển số lệch đúng một ký tự với duy nhất một ô tô được coi là khớp gần đúng, giúp chịu được lỗi đọc sai một ký tự. Lượt vào/ra lưu biển số chuẩn hoá của ô tô khớp được, nhờ đó một ô tô được tính là đang trong bãi khi lượt gần nhất của biển số đó là “vào”, kể cả khi lúc ra biển bị đọc lệch một ký tự.

### 2.4.6. Tính phí gửi xe

Phí được tính khi xe ra, theo đối tượng của ô tô khớp được (giảng viên, cán bộ nhân viên, sinh viên, khách đăng ký); biển số không có trong danh sách thuộc đối tượng “xe lạ”. Mỗi đối tượng có một dòng trong bảng giá gồm: có miễn phí hay không, số giờ của lượt đầu h₀, giá lượt đầu P₀, giá mỗi giờ vượt p, trần mỗi 24 giờ C (0 là không có trần) và thời gian miễn phí ban đầu g phút. Thời gian gửi t (phút) là hiệu giữa lượt ra và lượt vào gần nhất của cùng biển số chuẩn hoá. Số tiền phải trả:

$$ phí(t) = min{ P₀ + ⌈max(0, t − 60·h₀) ÷ 60⌉ · p ;  C · ⌈t ÷ 1440⌉ } | (2.2)

trong đó phí bằng 0 nếu đối tượng được miễn phí hoặc t ≤ g; số hạng trần chỉ áp dụng khi C > 0 (số ngày ⌈t ÷ 1440⌉ tối thiểu là 1). Giờ vượt được làm tròn lên, ví dụ gửi 4 giờ 14 phút với h₀ = 4 tính thêm 1 giờ. Nếu không tìm thấy lượt vào (camera không đọc được biển lúc vào, hoặc lượt gần nhất của biển số đã là lượt ra) thì tính một lượt P₀ và ghi chú trên phiếu để nhân viên kiểm tra. Lượt ra không đọc được biển số thì không lập phiếu, nhân viên thu thủ công.

Bảng giá mặc định chỉ để minh hoạ, quản trị viên sửa trên trang Thu phí: giảng viên và cán bộ nhân viên miễn phí; sinh viên 10.000 đ cho 4 giờ đầu, thêm 5.000 đ mỗi giờ, tối đa 30.000 đ mỗi 24 giờ; khách đăng ký 25.000 đ, thêm 10.000 đ/giờ, tối đa 100.000 đ; xe lạ 30.000 đ, thêm 10.000 đ/giờ, tối đa 120.000 đ; các đối tượng trả phí đều được miễn nếu ra trong 10 phút đầu. Ví dụ một xe lạ gửi 4 giờ 14 phút phải trả 30.000 + 1 × 10.000 = 40.000 đ.

Phiếu thu được lập ngay khi ghi lượt ra, ở trạng thái “chờ thu” (hoặc “miễn phí” khi số tiền bằng 0). Khi nhân viên bấm “Đã thu”, phiếu chuyển sang “đã thu” và lưu người thu, thời điểm thu; doanh thu được thống kê theo thời điểm thu. Với các xe đang trong bãi, hệ thống tính “phí tạm tính” bằng công thức (2.2) với t tính tới hiện tại.

### 2.4.7. Điều hướng người lái tới chỗ trống

**Sơ đồ đường đi.** Đường xe chạy trong bãi được mô hình hoá thành đồ thị vô hướng có trọng số (Hình 2.9). Nút là cổng vào, các điểm giao giữa đường trục và các làn, các đầu làn; cạnh là lối vào, đường trục và năm làn xe (A–B–C, D–E, F–G, H–I, J–K–L), mỗi cạnh có tên để dùng khi chỉ đường. Toạ độ nút được khai báo chuẩn hoá trên ảnh camera giống vùng ô đỗ; trọng số cạnh là độ dài đoạn thẳng tính bằng điểm ảnh trên khung hình 1280×720. Mỗi hàng ô được gắn với làn phục vụ hàng đó (ví dụ hàng A, B, C với làn A–B–C). Sơ đồ nằm trong tệp JSON, nên khi lắp camera ở bãi khác chỉ cần khai báo lại tệp này.

![Hình 2.9. Sơ đồ đường đi trong bãi thử nghiệm và ví dụ đường đi ngắn nhất tới ô C20](../hinh/so_do_duong_di.png){w=16}

**Khoảng cách tới một ô.** Thuật toán Dijkstra chạy một lần từ cổng, cho khoảng cách d(v) tới mọi nút. Với ô s thuộc làn có hai đầu a, b: gọi c là tâm ô và f là chân đường vuông góc hạ từ c xuống đoạn ab; xe đi tới một đầu làn, theo làn tới f rồi vào ô (|x y| là độ dài đoạn thẳng xy):

$$ L(s) = min{ d(a) + |a f| ;  d(b) + |b f| } + |f c| | (2.3)

**Chọn ô gợi ý.** Trong các ô đang hoạt động, có trạng thái trống và không bị giữ chỗ, hệ thống chọn ô có L(s) nhỏ nhất (bằng nhau thì theo mã ô). Ô được gợi ý được **giữ chỗ** cho xe đó trong 10 phút (cấu hình được): các lần gợi ý sau bỏ qua ô này, tránh việc hai xe vào liên tiếp được gợi ý cùng một ô trước khi camera kịp ghi nhận ô có xe. Giữ chỗ tự hết hạn sau thời gian trên; khi camera thấy ô đã có xe, ô không còn ở trạng thái trống nên cũng không được gợi ý nữa. Gợi ý được lưu cùng đường đi (dãy điểm) và các bước chỉ đường.

**Chỉ đường bằng lời.** Hệ thống duyệt các cạnh trên đường đi; mỗi khi chuyển sang cạnh có tên khác, hướng rẽ được xác định bằng dấu của tích có hướng giữa đoạn đang đi và đoạn kế tiếp: góc lệch dưới 30° là đi thẳng; vì trục y của ảnh hướng xuống nên tích dương là rẽ phải, tích âm là rẽ trái. Bước cuối cho biết ô nằm bên trái hay bên phải làn. Ví dụ với ô C20 (Hình 2.9): “Từ cổng chính đi theo lối vào → Rẽ phải vào đường trục bên phải → Rẽ trái vào làn A–B–C → Ô C20 ở bên trái (hàng C)”.

**Bảng chỉ dẫn.** Với mỗi làn, hệ thống đếm số ô trống, số ô đang giữ chỗ, tính đường đi từ cổng tới đầu làn gần nhất và chuỗi hướng rẽ để vẽ mũi tên; các làn được sắp từ gần tới xa. Vì khoảng cách tính trên ảnh camera nên chưa quy đổi ra mét và chịu ảnh hưởng của phối cảnh, nhưng đủ để so sánh xa – gần giữa các ô trong cùng một bãi.

## 2.5. Thiết kế cơ sở dữ liệu

### 2.5.1. Sơ đồ quan hệ thực thể

CSDL `tlu_smart_parking` gồm 12 bảng, thể hiện trong hai sơ đồ. Hình 2.10 gồm 9 bảng của phần giám sát bãi đỗ và cổng vào/ra. Bảng `parking_areas` là trung tâm: mỗi khu vực có nhiều camera, nhiều vị trí đỗ và nhiều cảnh báo. Mỗi camera tạo ra nhiều lần nhận diện; mỗi vị trí đỗ có nhiều sự kiện, mỗi sự kiện gắn với lần nhận diện sinh ra nó. Bảng `users` độc lập với các bảng còn lại. Bảng `vehicles` vừa là danh mục tra cứu thông tin ô tô, vừa là danh sách đối chiếu khi nhận dạng biển số: mỗi ô tô đã đăng ký có thể có nhiều lượt vào/ra trong bảng `gate_events`; lượt của xe lạ hoặc không đọc được biển số không gắn với ô tô nào.

![Hình 2.10. Sơ đồ quan hệ thực thể (ERD) phần giám sát bãi đỗ và cổng vào/ra](../hinh/erd.png)

Hình 2.11 thể hiện ba bảng phục vụ thu phí và điều hướng cùng các bảng liên quan. Bảng `fee_rates` lưu một dòng giá cho mỗi đối tượng, khoá chính là mã đối tượng; phiếu thu tra giá theo cột `category` tại thời điểm xe ra nên không cần khoá ngoại tới bảng giá, và sửa bảng giá không làm thay đổi các phiếu đã lập. Mỗi lượt ra có tối đa một phiếu thu trong `parking_fees` (khoá ngoại `exit_event_id` duy nhất); phiếu ghi lại lượt vào được ghép, ô tô và người thu tiền. Mỗi lượt vào có tối đa một gợi ý trong `slot_suggestions` (khoá ngoại `gate_event_id` duy nhất, rỗng khi gợi ý được tạo từ bảng chỉ dẫn); gợi ý trỏ tới ô được gợi ý và khu vực của ô.

![Hình 2.11. Sơ đồ quan hệ thực thể của phần thu phí và điều hướng](../hinh/erd_thu_phi_dieu_huong.png){w=15}

Ràng buộc toàn vẹn: xoá khu vực thì xoá theo camera, vị trí đỗ, cảnh báo của khu vực (CASCADE); xoá camera thì vị trí đỗ được giữ lại nhưng bỏ liên kết camera (SET NULL) và lịch sử nhận diện của camera bị xoá; xoá ô tô thì các lượt vào/ra và phiếu thu của ô tô đó vẫn được giữ, chỉ bỏ liên kết (SET NULL); xoá một lượt ra thì xoá phiếu thu của lượt đó (CASCADE), xoá lượt vào thì phiếu thu được giữ và bỏ liên kết lượt vào; xoá khu vực, ô hoặc lượt vào thì xoá các gợi ý vị trí liên quan; mã ô là duy nhất trong một khu vực; tên đăng nhập, mã khu vực, biển số là duy nhất. Các cột thường dùng để lọc theo thời gian (`captured_at`, `occurred_at`, `created_at`) được đánh chỉ mục.

### 2.5.2. Mô tả các bảng

Table: Bảng 2.14. Bảng users – người dùng {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã người dùng |
| username | VARCHAR(50) | Duy nhất | Tên đăng nhập |
| password_hash | VARCHAR(255) | Bắt buộc | Mã băm PBKDF2 kèm salt, số vòng |
| full_name | VARCHAR(100) | Bắt buộc | Họ tên |
| role | ENUM | admin, staff | Vai trò |
| is_active | BOOLEAN | Mặc định 1 | Tài khoản còn hoạt động |
| last_login_at | DATETIME | Có thể rỗng | Lần đăng nhập gần nhất |
| created_at | DATETIME | Mặc định now | Thời điểm tạo |

Table: Bảng 2.15. Bảng parking_areas – khu vực bãi đỗ {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã khu vực |
| code | VARCHAR(20) | Duy nhất | Mã viết tắt, ví dụ PUCPR |
| name | VARCHAR(100) | Bắt buộc | Tên khu vực |
| description | TEXT | Có thể rỗng | Mô tả |
| near_full_percent | INT | 1–100 | Ngưỡng cảnh báo gần đầy (%) |
| created_at | DATETIME | Mặc định now | Thời điểm tạo |

Table: Bảng 2.16. Bảng cameras – camera giám sát {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã camera |
| area_id | INT | Khoá ngoại | Khu vực camera quan sát |
| name | VARCHAR(100) | Bắt buộc | Tên camera, ví dụ CAM-A1 |
| source_type | ENUM | image, video, rtsp, webcam | Loại nguồn hình ảnh |
| source_url | VARCHAR(500) | Có thể rỗng | Thư mục ảnh, tệp video, URL RTSP hoặc số hiệu webcam |
| status | ENUM | active, inactive, error | Trạng thái camera |
| frame_width, frame_height | INT | Có thể rỗng | Kích thước khung hình gần nhất |
| last_frame_at | DATETIME | Có thể rỗng | Thời điểm lấy khung hình gần nhất |
| created_at | DATETIME | Mặc định now | Thời điểm tạo |

Table: Bảng 2.17. Bảng parking_slots – vị trí đỗ {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã vị trí |
| area_id | INT | Khoá ngoại | Khu vực chứa vị trí |
| camera_id | INT | Khoá ngoại, có thể rỗng | Camera quan sát vị trí |
| code | VARCHAR(20) | Duy nhất trong khu vực | Mã ô, ví dụ A01, C12 |
| polygon | JSON | ≥ 3 điểm, 0..1 | Đa giác vùng ô trên ảnh, toạ độ chuẩn hoá |
| is_active | BOOLEAN | Mặc định 1 | Ô đang được sử dụng |
| current_status | ENUM | free, occupied, unknown | Trạng thái hiện tại |
| status_updated_at | DATETIME | Có thể rỗng | Thời điểm đổi trạng thái gần nhất |

Table: Bảng 2.18. Bảng vehicles – thông tin ô tô {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã ô tô |
| plate_number | VARCHAR(20) | Duy nhất | Biển số |
| owner_name | VARCHAR(100) | Bắt buộc | Chủ xe |
| owner_type | ENUM | lecturer, staff, student, guest | Đối tượng: giảng viên, cán bộ, sinh viên, khách |
| phone | VARCHAR(20) | Có thể rỗng | Số điện thoại |
| brand, color | VARCHAR | Có thể rỗng | Hãng xe, màu xe |
| note | TEXT | Có thể rỗng | Ghi chú |
| created_at | DATETIME | Mặc định now | Thời điểm tạo |

Table: Bảng 2.19. Bảng detection_runs – lần nhận diện {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã lần nhận diện |
| camera_id | INT | Khoá ngoại, chỉ mục | Camera cung cấp khung hình |
| captured_at | DATETIME | Chỉ mục | Thời điểm nhận diện |
| source_name | VARCHAR(255) | Có thể rỗng | Tên tệp ảnh hoặc nguồn khung hình |
| result_image | VARCHAR(255) | Có thể rỗng | Đường dẫn ảnh kết quả trong media/ |
| car_count | INT | Bắt buộc | Số ô tô phát hiện được |
| occupied_count, free_count | INT | Bắt buộc | Số ô có xe, số ô trống |
| inference_ms | FLOAT | Bắt buộc | Thời gian suy luận của mô hình (ms) |
| model_name | VARCHAR(100) | Bắt buộc | Tên mô hình đã dùng |
| detections | JSON | Có thể rỗng | Danh sách hộp xe và độ tin cậy |

Table: Bảng 2.20. Bảng slot_events – sự kiện vị trí đỗ {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã sự kiện |
| slot_id | INT | Khoá ngoại, chỉ mục | Vị trí đỗ |
| run_id | INT | Khoá ngoại, có thể rỗng | Lần nhận diện sinh ra sự kiện |
| event_type | ENUM | occupied, freed | Ô tô vào chỗ / ô chuyển sang trống |
| confidence | FLOAT | Có thể rỗng | Độ tin cậy của xe được gán |
| occurred_at | DATETIME | Chỉ mục | Thời điểm xảy ra |

Table: Bảng 2.21. Bảng alerts – cảnh báo {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã cảnh báo |
| area_id | INT | Khoá ngoại | Khu vực phát sinh |
| level | ENUM | near_full, full, camera_error | Mức cảnh báo |
| message | VARCHAR(255) | Bắt buộc | Nội dung |
| occupancy_percent | FLOAT | Có thể rỗng | Tỷ lệ lấp đầy lúc mở cảnh báo |
| created_at | DATETIME | Chỉ mục | Thời điểm mở |
| resolved_at | DATETIME | Rỗng khi còn mở | Thời điểm tự động đóng |

Table: Bảng 2.22. Bảng gate_events – lượt xe vào/ra {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã lượt vào/ra |
| gate | VARCHAR(50) | Bắt buộc | Tên cổng |
| direction | ENUM | in, out | Hướng vào / ra |
| plate_number | VARCHAR(20) | Có thể rỗng | Biển số đọc được, dạng hiển thị |
| plate_key | VARCHAR(20) | Chỉ mục | Biển số chuẩn hoá dùng để tìm kiếm, tính xe trong bãi |
| plate_confidence | FLOAT | Có thể rỗng | Độ tin cậy đọc biển số |
| status | ENUM | registered, stranger, unreadable | Ô tô đã đăng ký / xe lạ / không đọc được |
| vehicle_id | INT | Khoá ngoại, có thể rỗng | Ô tô đã đăng ký khớp được |
| note | VARCHAR(255) | Có thể rỗng | Ghi chú (ví dụ khớp gần đúng) |
| source_name | VARCHAR(255) | Có thể rỗng | Tên ảnh nguồn |
| result_image | VARCHAR(255) | Có thể rỗng | Đường dẫn ảnh kết quả trong media/ |
| inference_ms | FLOAT | Bắt buộc | Thời gian đọc biển số (ms) |
| detections | JSON | Có thể rỗng | Các biển số tìm thấy, hộp bao và độ tin cậy |
| occurred_at | DATETIME | Chỉ mục | Thời điểm xe qua cổng |

Table: Bảng 2.23. Bảng fee_rates – bảng giá gửi xe {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| category | ENUM | Khoá chính | Đối tượng: lecturer (giảng viên), staff (cán bộ nhân viên), student (sinh viên), guest (khách đăng ký), stranger (xe lạ) |
| is_free | BOOLEAN | Mặc định false | Đối tượng được miễn phí |
| base_hours | INT | ≥ 0 | Số giờ của lượt đầu |
| base_fee | INT | ≥ 0 | Giá lượt đầu (đồng) |
| extra_hour_fee | INT | ≥ 0 | Giá mỗi giờ vượt lượt đầu (đồng) |
| daily_cap | INT | ≥ 0 | Trần mỗi 24 giờ (đồng); 0 là không có trần |
| grace_minutes | INT | ≥ 0 | Miễn phí nếu xe ra trong số phút này |
| updated_at | DATETIME | Tự cập nhật | Thời điểm sửa gần nhất |

Table: Bảng 2.24. Bảng parking_fees – phiếu thu {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã phiếu thu |
| exit_event_id | INT | Khoá ngoại, duy nhất | Lượt ra lập phiếu |
| entry_event_id | INT | Khoá ngoại, có thể rỗng | Lượt vào được ghép |
| plate_number | VARCHAR(20) | Chỉ mục | Biển số |
| category | ENUM | Bắt buộc | Đối tượng dùng để tính giá |
| vehicle_id | INT | Khoá ngoại, có thể rỗng | Ô tô đã đăng ký (nếu có) |
| entered_at | DATETIME | Có thể rỗng | Giờ vào |
| exited_at | DATETIME | Chỉ mục | Giờ ra |
| minutes | INT | Có thể rỗng | Thời gian gửi (phút); rỗng khi không tìm thấy lượt vào |
| amount | INT | Bắt buộc | Số tiền (đồng) |
| status | ENUM | unpaid, paid, free | Chờ thu / đã thu / miễn phí |
| paid_at | DATETIME | Chỉ mục, có thể rỗng | Thời điểm thu tiền |
| collected_by | INT | Khoá ngoại, có thể rỗng | Tài khoản đã thu tiền |
| note | VARCHAR(255) | Có thể rỗng | Ghi chú (không tìm thấy lượt vào, ra trong thời gian miễn phí) |

Table: Bảng 2.25. Bảng slot_suggestions – gợi ý vị trí đỗ {w=24,22,18,36}
| Tên trường | Kiểu dữ liệu | Ràng buộc | Mô tả |
|---|---|---|---|
| id | INT | Khoá chính | Mã gợi ý |
| gate_event_id | INT | Khoá ngoại, duy nhất, có thể rỗng | Lượt vào được gợi ý; rỗng khi gợi ý tạo từ bảng chỉ dẫn |
| area_id | INT | Khoá ngoại | Khu vực |
| slot_id | INT | Khoá ngoại, chỉ mục | Ô được gợi ý |
| plate_number | VARCHAR(20) | Có thể rỗng | Biển số xe được gợi ý |
| distance | FLOAT | Bắt buộc | Độ dài đường đi từ cổng tới ô (điểm ảnh) |
| route | JSON | Bắt buộc | Các điểm của đường đi (toạ độ chuẩn hoá) |
| steps | JSON | Bắt buộc | Các bước chỉ đường bằng lời |
| created_at | DATETIME | Chỉ mục | Thời điểm gợi ý; ô được giữ chỗ trong 10 phút kể từ thời điểm này |

## 2.6. Thiết kế giao diện và API

### 2.6.1. Thiết kế giao diện

Giao diện được thiết kế theo các nguyên tắc: ứng dụng một trang với thanh điều hướng bên trái chia hai nhóm “Giám sát” (Tổng quan, Cổng vào/ra, Thu phí, Bảng chỉ dẫn, Lịch sử, Thống kê, Cảnh báo) và “Quản lý” (Khu vực bãi đỗ, Vị trí đỗ, Camera, Ô tô, Tài khoản); màu nhất quán trên mọi màn hình (đỏ: có xe, xanh lá: trống, xanh dương: ô đang giữ cho xe vừa vào, vàng: gần đầy); bố cục đáp ứng, trên điện thoại thanh điều hướng thu vào nút menu. Các thao tác thêm, sửa dùng hộp thoại; thao tác xoá luôn hỏi xác nhận. Tài khoản nhân viên không thấy các nút thêm, sửa, xoá, nút sửa bảng giá và mục Tài khoản.

Table: Bảng 2.26. Danh sách màn hình {w=26,74}
| Màn hình | Nội dung chính |
|---|---|
| Đăng nhập | Biểu mẫu tên đăng nhập, mật khẩu; giới thiệu ngắn hệ thống |
| Tổng quan (Dashboard) | Chỉ số tổng ô, có xe, trống, tỷ lệ lấp đầy; ảnh camera kèm kết quả; sơ đồ ô (kể cả ô đang giữ chỗ); biểu đồ; số liệu cổng và tiền đã thu trong ngày; sự kiện, cảnh báo; nút Nhận diện ngay |
| Cổng vào/ra | Chọn hướng vào/ra, tải ảnh hoặc lấy ảnh camera cổng mô phỏng; kết quả đọc biển số kèm ảnh; ô gợi ý và đường đi trên ảnh bãi (xe vào); số tiền cần thu và nút Đã thu (xe ra); số lượt trong ngày, xe đang trong bãi, cảnh báo xe lạ |
| Thu phí | Số tiền đã thu, chờ thu trong ngày; danh sách phiếu thu (lọc theo biển số, trạng thái) với nút Đã thu; doanh thu 7 ngày; bảng giá theo đối tượng (quản trị viên sửa); xe đang trong bãi kèm phí tạm tính |
| Bảng chỉ dẫn | Màn hình nền tối đặt ở cổng: tổng số chỗ trống; số chỗ trống và mũi tên hướng rẽ của từng làn; ô gợi ý cho xe tiếp theo kèm đường đi trên ảnh bãi; các gợi ý gần đây; tự làm mới, chế độ toàn màn hình |
| Lịch sử | Tab sự kiện ô đỗ (lọc theo mã ô, loại sự kiện), tab các lần nhận diện (xem ảnh kết quả) và tab lượt xe vào/ra (lọc theo biển số, hướng, kết quả) |
| Thống kê | Lấp đầy theo giờ, giờ cao điểm, số xe theo lần nhận diện, độ chính xác hệ thống |
| Cảnh báo | Lịch sử cảnh báo gần đầy, đầy, lỗi camera; trạng thái mở/đã đóng |
| Khu vực, Vị trí đỗ, Camera, Ô tô, Tài khoản | Bảng danh sách có tìm kiếm; hộp thoại thêm, sửa; xoá có xác nhận |

### 2.6.2. Thiết kế API

API tuân theo phong cách REST, dữ liệu trao đổi bằng JSON, mã lỗi HTTP thống nhất: 401 (chưa đăng nhập), 403 (không đủ quyền), 404 (không tìm thấy), 409 (trùng dữ liệu hoặc tham chiếu sai), 413 (tệp quá lớn), 422 (dữ liệu không hợp lệ), 429 (đăng nhập sai quá nhiều lần). Tài liệu API được FastAPI tự sinh tại địa chỉ `/docs`.

Table: Bảng 2.27. Danh sách API chính {w=12,40,48}
| Phương thức | Đường dẫn | Chức năng |
|---|---|---|
| POST | /api/auth/login, /api/auth/logout | Đăng nhập, đăng xuất |
| GET | /api/auth/me | Thông tin người dùng hiện tại |
| POST | /api/auth/password | Đổi mật khẩu |
| GET, POST | /api/users | Danh sách, thêm tài khoản (quản trị viên) |
| PUT, DELETE | /api/users/{id} | Sửa, xoá tài khoản (quản trị viên) |
| GET, POST | /api/areas, /api/cameras, /api/slots, /api/vehicles | Danh sách, thêm (thêm: quản trị viên) |
| GET, PUT, DELETE | /api/areas/{id}, ... (tương tự) | Xem, sửa, xoá một bản ghi (sửa, xoá: quản trị viên) |
| POST | /api/cameras/{id}/detect | Nhận diện một khung hình của camera hoặc ảnh tải lên |
| GET | /api/runs | Lịch sử các lần nhận diện (lọc theo camera, khu vực) |
| GET | /api/events | Lịch sử sự kiện vị trí đỗ |
| GET | /api/stats/occupancy | Tỷ lệ lấp đầy trung bình theo giờ |
| GET | /api/alerts | Danh sách cảnh báo |
| GET | /api/dashboard | Toàn bộ số liệu cho Dashboard của một khu vực |
| GET | /api/evaluation | Kết quả đánh giá độ chính xác hệ thống |
| POST | /api/gate/recognize | Đọc biển số trên ảnh cổng (tải lên hoặc camera cổng mô phỏng), ghi lượt vào/ra; gợi ý ô (xe vào) hoặc lập phiếu thu (xe ra) |
| GET | /api/gate/events, /api/gate/summary | Lịch sử lượt vào/ra; số liệu cổng trong ngày, xe đang trong bãi |
| GET | /api/evaluation/plates | Kết quả đánh giá độ chính xác đọc biển số |
| GET | /api/fees, /api/fees/summary | Danh sách phiếu thu (lọc theo trạng thái, biển số); số liệu thu phí trong ngày, doanh thu theo ngày, xe đang trong bãi kèm phí tạm tính |
| POST | /api/fees/{id}/pay | Xác nhận đã thu tiền một phiếu |
| GET, PUT | /api/fees/rates, /api/fees/rates/{đối tượng} | Xem, sửa bảng giá (sửa: quản trị viên) |
| GET | /api/guide/board | Số liệu bảng chỉ dẫn: chỗ trống theo làn, ô gợi ý tiếp theo, đường đi |
| POST | /api/guide/suggest | Gợi ý và giữ ô trống gần nhất cho xe tiếp theo |

## 2.7. Kết luận chương 2

Chương 2 đã xác định 18 yêu cầu chức năng theo đề cương sửa đổi và các yêu cầu phi chức năng; phân tích chức năng bằng biểu đồ phân rã, use case và đặc tả các use case chính; thiết kế kiến trúc nhiều tầng, luồng xử lý nhận diện, thuật toán xác định trạng thái ô, cơ chế chống nhiễu và cảnh báo có độ trễ, cơ chế xác thực, luồng xử lý xe qua cổng gồm đọc biển số, tính phí theo đối tượng và gợi ý chỗ trống bằng thuật toán Dijkstra trên sơ đồ đường đi; thiết kế CSDL 12 bảng, giao diện và API. Chương 3 trình bày việc hiện thực các thiết kế này.
