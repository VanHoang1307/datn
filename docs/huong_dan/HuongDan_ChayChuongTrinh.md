[[COVER]]

[[TOC]]

[[MAIN]]

# 1. Chạy nhanh

Phần này dành cho máy **đã cài sẵn** (có môi trường Python `D:\venvs\datn` và XAMPP). Máy mới thì làm Chương 2 trước, một lần duy nhất.

1. Mở thư mục đồ án, nhấp đúp **`start_demo.bat`**. Một cửa sổ dòng lệnh hiện ra; **giữ cửa sổ này mở** trong suốt thời gian dùng.
2. Chờ khoảng 10–30 giây. Trình duyệt tự mở trang đăng nhập. Nếu không tự mở, vào địa chỉ `http://127.0.0.1:8000`.
3. Đăng nhập bằng tài khoản **`admin`**. Mật khẩu nằm trong tệp `data/admin_password.txt` (mở bằng Notepad, dòng "Mật khẩu:"), nếu bạn chưa đổi.
4. Trang **Tổng quan** hiện 315 ô đỗ và ảnh camera. Bấm **Nhận diện ngay**: sau vài giây ảnh và số chỗ trống đổi theo là chương trình chạy đúng.

**Khi dùng xong**, tắt theo đúng thứ tự:

1. Nhấn `Ctrl+C` trong cửa sổ dòng lệnh. Nếu được hỏi "Terminate batch job (Y/N)?" thì gõ `Y` rồi Enter.
2. Dừng MySQL: nhấn phím **Windows + R**, dán lệnh sau rồi Enter (XAMPP ở ổ C thì đổi `D:` thành `C:`):

```
D:\xampp\mysql\bin\mysqladmin.exe -u root shutdown
```

**Quan trọng:** MySQL vẫn chạy nền sau khi đóng cửa sổ, nên phải dừng nó **trước khi tắt máy**. Tắt máy khi MySQL còn chạy có thể làm hỏng bảng hệ thống, khiến lần sau MySQL không bật được. Không dùng nút Stop của XAMPP Control Panel hay Task Manager để dừng, vì cách đó có thể buộc tắt tiến trình, cũng dễ gây hỏng. Nếu đã gặp lỗi, xem cách sửa ở mục 7.2.

# 2. Cài đặt lần đầu trên máy mới

Cả chương mất khoảng 20–40 phút tuỳ tốc độ mạng và chỉ làm một lần.

## 2.1. Máy cần có

- Windows 10 hoặc 11, 64 bit; RAM từ 8 GB; CPU từ Intel Core i5 thế hệ 6. Không cần card đồ hoạ.
- Khoảng 3 GB trống cho Python và thư viện, 1 GB cho XAMPP, cộng dung lượng thư mục đồ án.
- Trình duyệt Chrome hoặc Edge.
- Internet khi cài đặt. Sau khi cài xong, chương trình chạy không cần mạng.

## 2.2. Chép mã nguồn

Chép thư mục đồ án, hoặc giải nén `TLU_Smart_Parking_MaNguon.zip` trong gói bàn giao (thư mục `05_MaNguon`). Thư mục đúng là thư mục có các tệp `start_demo.bat`, `requirements.txt` và hai thư mục `app`, `web`. Tài liệu gọi đây là **thư mục đồ án**.

Để mở PowerShell tại thư mục đồ án: mở thư mục đó trong File Explorer, bấm vào thanh địa chỉ, gõ `powershell` rồi Enter.

## 2.3. Cài Python

1. Tải Python 3.12 trở lên tại https://www.python.org/downloads/ (máy phát triển dùng 3.14).
2. Khi cài, đánh dấu **Add python.exe to PATH** rồi chọn **Install Now**.
3. Mở PowerShell mới, gõ `py -3 --version`. Hiện số phiên bản là được.

## 2.4. Tạo môi trường và cài thư viện

Mở PowerShell tại thư mục đồ án, chạy lần lượt từng lệnh **trong cùng một cửa sổ**, đợi lệnh trước xong mới chạy lệnh sau:

```
$venv = "D:\venvs\datn"
$py = "$venv\Scripts\python.exe"
$torch = "https://download.pytorch.org/whl/cpu"
py -3 -m venv $venv
& $py -m pip install --upgrade pip
& $py -m pip install torch torchvision --index-url $torch
& $py -m pip install -r requirements.txt
```

Lệnh cài `torch` tải PyTorch bản CPU, lâu nhất. Kiểm tra kết quả:

```
& $py -c "import torch, ultralytics, fastapi; print('OK')"
```

Hiện `OK` là cài đúng.

**Máy không có ổ D:** đổi dòng đầu tiên thành `$venv = "C:\venvs\datn"`, rồi báo cho script khởi động biết bằng lệnh sau (chạy một lần, sau đó mở cửa sổ mới):

```
setx TLU_PYTHON "C:\venvs\datn\Scripts\python.exe"
```

Không đặt môi trường này trong thư mục Google Drive, vì Drive sẽ phải đồng bộ hàng chục nghìn tệp.

## 2.5. Cài MySQL bằng XAMPP

1. Tải XAMPP cho Windows tại https://www.apachefriends.org, cài vào `D:\xampp` hoặc `C:\xampp` (script tự tìm ở hai nơi này).
2. Chỉ cần thành phần **MySQL**. Không cần Apache, PHP.
3. Giữ nguyên cấu hình mặc định: tài khoản `root`, không mật khẩu, cổng 3306.

Không phải tự tạo cơ sở dữ liệu. Lần chạy đầu tiên, chương trình tự tạo CSDL `tlu_smart_parking`, 12 bảng, 315 vị trí đỗ, 10 ô tô mẫu, bảng giá gửi xe và tài khoản `admin`.

## 2.6. Chạy lần đầu và đổi mật khẩu

1. Nhấp đúp `start_demo.bat` như Chương 1.
2. Mở tệp `data/admin_password.txt` để lấy mật khẩu vừa được sinh ngẫu nhiên, rồi đăng nhập.
3. Bấm tên người dùng ở góc trên bên phải, chọn **Đổi mật khẩu**, đặt mật khẩu mới từ 8 ký tự.
4. Xoá tệp `data/admin_password.txt` sau khi đã nhớ mật khẩu mới.

![Hình 2.1. Trang đăng nhập](../hinh/giao_dien/dang_nhap.png){w=13}

Nhập sai mật khẩu 5 lần trong 5 phút thì tên đăng nhập đó bị khoá tạm, chờ hết 5 phút rồi thử lại. Quên mật khẩu thì xem mục 7.3.

# 3. Các cách chạy chương trình

## 3.1. Bằng start_demo.bat (khuyên dùng)

Script lần lượt bật MySQL nếu chưa chạy, tạo phần dữ liệu còn thiếu, chạy máy chủ và mở trình duyệt. Khi chạy đúng, cửa sổ hiện các dòng như sau:

```
MySQL đã sẵn sàng.
Đã tạo/kiểm tra các bảng: users, parking_areas, cameras, ...
Khu vực 'Khu A - Bãi mô phỏng PUCPR+' (id=1), camera CAM-A1 (id=1), ...
Thêm 0 ô tô mẫu cho demo camera cổng (tổng 14 ô tô).
Bảng giá gửi xe: 5 đối tượng (sửa trên trang Thu phí).
Server: http://127.0.0.1:8000  (tự nhận diện mỗi 10 giây). ...
INFO:     Application startup complete.
```

Chạy lại nhiều lần không làm mất dữ liệu: script chỉ thêm những gì chưa có.

Khi cần đổi cách chạy, mở PowerShell tại thư mục đồ án và thêm tham số:

```
.\start_demo.bat -AutoDetectSeconds 0
.\start_demo.bat -AutoDetectSeconds 20 -Port 8080
```

Table: Bảng 3.1. Tham số khởi động {w=30,14,56}
| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `-AutoDetectSeconds` | 10 | Số giây giữa hai lần tự nhận diện. Đặt 0 để chỉ nhận diện khi bấm nút |
| `-Port` | 8000 | Cổng của trang web, đổi khi cổng 8000 đang bị chiếm |
| `-NoBrowser` | không | Không tự mở trình duyệt |
| `-PrepareOnly` | không | Chỉ bật MySQL và tạo dữ liệu rồi thoát |

Mỗi lần nhận diện lưu một ảnh khoảng 200–300 KB vào thư mục `media/` (giữ 300 ảnh mới nhất mỗi camera). Nếu thư mục đồ án nằm trên Google Drive, không nên để chương trình chạy nhiều giờ khi không dùng.

## 3.2. Bằng VS Code

1. Cài tiện ích **Python** của Microsoft (Ctrl+Shift+X).
2. Chọn **File → Open Folder**, mở đúng thư mục đồ án. Khi được hỏi, chọn **Yes, I trust the authors**.
3. Mở **Run and Debug** (Ctrl+Shift+D), chọn **TLU Smart Parking: chạy hệ thống**, nhấn **F5**. VS Code tự bật MySQL, chạy máy chủ và mở trình duyệt.
4. Dừng bằng **Shift+F5**. Để dừng MySQL trước khi tắt máy: Ctrl+Shift+P → **Tasks: Run Task** → **Dừng MySQL**.

Muốn dừng ở một dòng mã để xem giá trị biến, bấm vào lề trái cạnh số dòng (hiện chấm đỏ), chẳng hạn trong hàm `process_frame` của `app/services.py`, rồi bấm **Nhận diện ngay** trên web. Nhấn F10 để chạy từng dòng, F5 để chạy tiếp.

Nếu môi trường Python không nằm ở `D:\venvs\datn`, sửa đường dẫn trong ba tệp `settings.json`, `launch.json`, `tasks.json` của thư mục `.vscode`.

## 3.3. Bằng lệnh

Dùng khi cần xem lỗi chi tiết. MySQL phải đang chạy. Mở PowerShell tại thư mục đồ án:

```
D:\venvs\datn\Scripts\python.exe -m app.seed
$env:TLU_AUTO_DETECT_SECONDS = "10"
D:\venvs\datn\Scripts\python.exe -m uvicorn app.main:app
```

Danh sách API nằm ở `http://127.0.0.1:8000/docs`; đăng nhập trên trang web trước rồi mở trong cùng trình duyệt.

## 3.4. Xem trên điện thoại

Điện thoại và máy tính phải chung mạng Wi-Fi. Chạy theo mục 3.3 nhưng thêm `--host 0.0.0.0` vào cuối lệnh `uvicorn`, rồi mở `http://<địa chỉ IP của máy tính>:8000` trên điện thoại. Lệnh `ipconfig` cho biết địa chỉ IP (dòng IPv4). Khi Windows Firewall hỏi, cho phép ở mạng riêng (Private).

# 4. Trình diễn các chức năng

Chương này là kịch bản demo khoảng 5–7 phút, đi qua đủ các chức năng của đề cương: giám sát chỗ trống, nhận dạng biển số, thu phí, điều hướng.

## 4.1. Chuẩn bị trước ít nhất 15 phút

1. Chạy `.\start_demo.bat -AutoDetectSeconds 0`. Khi tắt tự nhận diện, số liệu chỉ đổi lúc bạn bấm nút nên dễ thuyết minh hơn.
2. Đăng nhập, mở trang **Cổng vào/ra**, chọn **Xe vào**, chọn ảnh `CarLongPlate455.jpg` trong `data/demo_cong`, bấm **Nhận diện ảnh đã chọn**. Đây là xe của sinh viên, dùng để trình diễn thu phí. **Phải cho xe vào trước ít nhất 10 phút**, vì xe ra trong 10 phút đầu được miễn phí.
3. Mở sẵn video demo để dự phòng.

Nếu xe này đã ở trong bãi từ hôm trước, phí sẽ cao hơn 10.000 đ (tối đa 30.000 đ mỗi 24 giờ). Muốn bắt đầu lại, cho xe ra rồi cho vào lại.

## 4.2. Các bước trình diễn

Table: Bảng 4.1. Kịch bản demo {w=7,47,46}
| TT | Thao tác | Kết quả phải thấy |
|---|---|---|
| 1 | Mở **Tổng quan**, bấm **Nhận diện ngay** | Ảnh bãi mới; khung đỏ là ô có xe, khung xanh là ô trống; số chỗ trống, tỷ lệ lấp đầy đổi theo |
| 2 | Cuộn xuống dưới | Biểu đồ và sơ đồ 315 ô theo 12 hàng A–L |
| 3 | Mở **Cổng vào/ra**, chọn **Xe vào**, ảnh `CarLongPlate20.jpg`, bấm **Nhận diện ảnh đã chọn** | Biển số 51F-324.88, "Xe đã đăng ký", chủ xe là giảng viên; ô gợi ý, các bước chỉ đường, đường đi vẽ trên ảnh bãi |
| 4 | Vẫn **Xe vào**, ảnh `CarLongPlate141.jpg` | Biển số 51F-598.81, cảnh báo đỏ "xe lạ"; ô gợi ý khác ô ở bước 3 vì ô đó đang được giữ |
| 5 | Chọn **Xe ra**, ảnh `CarLongPlate455.jpg` | Biển số 51G-102.09, đối tượng sinh viên, thời gian gửi, phí 10.000 đ nếu gửi dưới 4 giờ |
| 6 | Bấm **Đã thu** | Phiếu chuyển sang "Đã thu", ghi người thu và giờ thu |
| 7 | Mở **Thu phí** | Tiền đã thu hôm nay tăng; danh sách phiếu, bảng giá, xe đang trong bãi kèm phí tạm tính |
| 8 | Mở **Bảng chỉ dẫn**, bấm **Gợi ý chỗ cho xe tiếp theo** | Số chỗ trống theo từng làn, ô mời xe tiếp theo và đường đi |
| 9 | Mở **Lịch sử**, **Thống kê**, **Cảnh báo** | Sự kiện từng ô, lượt xe vào/ra; tỷ lệ lấp đầy theo giờ; cảnh báo gần đầy, đầy |

Camera bãi là **camera mô phỏng**: mỗi lần nhận diện nó phát ảnh kế tiếp trong 25 ảnh kiểm tra của bộ dữ liệu PUCPR+, là những ảnh mô hình chưa học. Các ảnh chụp ở nhiều thời điểm khác nhau nên số xe có thể nhảy từ vài chiếc lên gần 300; đó không phải lỗi.

## 4.3. Ảnh mẫu ở cổng

Thư mục `data/demo_cong` có 17 ảnh: 12 ảnh là xe đã đăng ký, 5 ảnh là xe lạ. Chủ xe trong dữ liệu mẫu là hư cấu. Nút **Ảnh camera mô phỏng** lần lượt lấy từng ảnh này.

Table: Bảng 4.2. Ảnh mẫu và kết quả nhận dạng {w=30,20,50}
| Ảnh | Biển số | Kết quả |
|---|---|---|
| `CarLongPlate20.jpg` | 51F-324.88 | Đã đăng ký, giảng viên, miễn phí |
| `CarLongPlate137.jpg` | 51G-251.81 | Đã đăng ký, giảng viên, miễn phí |
| `CarLongPlate248.jpg`, `656` | 51G-394.66 | Đã đăng ký, giảng viên, miễn phí |
| `CarLongPlate306.jpg` | 51G-006.72 | Đã đăng ký, giảng viên, miễn phí |
| `CarLongPlate552.jpg` | 51F-882.70 | Đã đăng ký, giảng viên, miễn phí |
| `CarLongPlate223.jpg` | 51A-654.74 | Đã đăng ký, cán bộ, miễn phí |
| `CarLongPlate348.jpg`, `405` | 51F-065.32 | Đã đăng ký, cán bộ, miễn phí |
| `CarLongPlate401.jpg` | 51F-795.12 | Đã đăng ký, cán bộ, miễn phí |
| `CarLongPlate845.jpg` | 51F-161.59 | Đã đăng ký, cán bộ, miễn phí |
| `CarLongPlate455.jpg` | 51G-102.09 | Đã đăng ký, **sinh viên, có thu phí** |
| `CarLongPlate141.jpg` | 51F-598.81 | Xe lạ, có thu phí |
| `CarLongPlate300.jpg` | 51F-042.75 | Xe lạ, có thu phí |
| `CarLongPlate652.jpg` | 51G-014.40 | Xe lạ, có thu phí |
| `CarLongPlate952.jpg` | 51F-244.03 | Xe lạ, có thu phí |
| `CarLongPlate757.jpg` | 51G-491.60 | Mô hình **đọc sai** thành 56A-9160. Tránh dùng khi demo, trừ khi muốn nói về hạn chế |

Nếu quên cho xe vào trước, vẫn trình diễn được thu phí: cho một xe lạ chưa có lượt vào **đi ra**. Hệ thống tính một lượt 30.000 đ và ghi chú "Không tìm thấy lượt vào".

# 5. Sử dụng từng màn hình

Có hai vai trò. **Quản trị viên** dùng mọi chức năng. **Nhân viên bãi xe** xem các trang giám sát, bấm nhận diện, cho xe qua cổng và xác nhận đã thu phí; không được thêm, sửa, xoá danh mục, không sửa bảng giá và không thấy trang Tài khoản.

## 5.1. Tổng quan

![Hình 5.1. Màn hình Tổng quan](../hinh/giao_dien/dashboard.png){w=14}

- Bốn thẻ trên cùng: tổng số ô, ô có xe, ô trống, tỷ lệ lấp đầy so với ngưỡng cảnh báo.
- Ảnh camera: khung đỏ là ô có xe, khung xanh là ô trống, hộp vàng là ô tô mô hình phát hiện. Bấm vào ảnh để xem lớn.
- Sơ đồ ô: đỏ là có xe, xanh lá là trống, **xanh dương là đang giữ cho xe vừa vào cổng**, xám là chưa xác định.
- Trang tự làm mới mỗi 5 giây. Xe lạ qua cổng trong 15 phút gần nhất hiện thành cảnh báo đỏ.

## 5.2. Cổng vào/ra

![Hình 5.2. Xe đã đăng ký vào cổng, kèm ô gợi ý và đường đi](../hinh/giao_dien/cong_vao_ra.png){w=11.5}

1. Chọn chiều **Xe vào** hoặc **Xe ra**.
2. Chọn ảnh rồi bấm **Nhận diện ảnh đã chọn**, hoặc bấm **Ảnh camera mô phỏng**.
3. Đọc kết quả: **xe đã đăng ký** (kèm chủ xe), **xe lạ** (cảnh báo đỏ) hoặc **không đọc được** (kiểm tra bằng mắt). Biển số lệch đúng 1 ký tự với duy nhất một ô tô trong danh sách vẫn được coi là khớp.

Xe vào được gợi ý ô trống gần cổng nhất tính theo đường đi trong bãi; ô đó được giữ 10 phút. Xe ra được lập phiếu thu ngay trong khung kết quả. Với xe lạ, quản trị viên có thể bấm **Đăng ký ô tô này** để thêm vào danh sách.

![Hình 5.3. Xe ra kèm phiếu thu phí](../hinh/giao_dien/cong_xe_ra.png){w=11.5}

## 5.3. Thu phí

![Hình 5.4. Trang Thu phí](../hinh/giao_dien/thu_phi.png){w=15}

- Phiếu chờ thu tô vàng. Nhận tiền xong thì bấm **Đã thu**; mỗi phiếu chỉ xác nhận được một lần.
- Lượt ra không đọc được biển số thì không có phiếu, nhân viên thu thủ công.
- Quản trị viên bấm biểu tượng bút chì ở bảng giá để sửa.

Table: Bảng 5.1. Bảng giá mặc định (chỉ để minh hoạ, sửa được) {w=28,22,25,25}
| Đối tượng | 4 giờ đầu | Mỗi giờ vượt | Tối đa mỗi 24 giờ |
|---|---|---|---|
| Giảng viên, cán bộ | Miễn phí | Miễn phí | Miễn phí |
| Sinh viên | 10.000 đ | 5.000 đ | 30.000 đ |
| Khách đã đăng ký | 25.000 đ | 10.000 đ | 100.000 đ |
| Xe lạ | 30.000 đ | 10.000 đ | 120.000 đ |

Phần giờ lẻ được làm tròn lên. Mọi đối tượng ra trong 10 phút đầu được miễn phí. Ví dụ, sinh viên gửi 5 giờ 10 phút: vượt 1 giờ 10 phút, tính 2 giờ, phí là 10.000 + 2 × 5.000 = 20.000 đ.

## 5.4. Bảng chỉ dẫn

![Hình 5.5. Bảng chỉ dẫn chỗ trống](../hinh/giao_dien/bang_chi_dan.png){w=15}

Trang này dành cho màn hình đặt ở cổng, bấm **Toàn màn hình** để phóng to. Bên trái là số chỗ trống từng làn, làn gần cổng xếp trước, kèm mũi tên hướng rẽ. Bên phải là ô mời xe tiếp theo, đường đi vẽ trên ảnh camera và các bước chỉ đường. Khi xe vào không qua camera cổng, bấm **Gợi ý chỗ cho xe tiếp theo**.

## 5.5. Lịch sử, Thống kê, Cảnh báo

- **Lịch sử** có ba thẻ: sự kiện từng ô đỗ, các lần nhận diện (bấm ảnh nhỏ để xem lớn), lượt xe vào/ra. Mỗi thẻ có ô lọc riêng.
- **Thống kê** xem theo 24 giờ, 7 ngày hoặc 30 ngày: tỷ lệ lấp đầy theo giờ, giờ cao điểm, độ chính xác của mô hình.
- **Cảnh báo** có ba loại: gần đầy (từ 85%, đóng khi xuống dưới 80%), đầy, lỗi camera.

## 5.6. Các trang quản lý

Các trang Khu vực bãi đỗ, Vị trí đỗ, Camera, Ô tô, Tài khoản dùng giống nhau: tìm kiếm, bấm **Thêm**, bút chì để sửa, thùng rác để xoá (luôn hỏi lại trước khi xoá).

![Hình 5.6. Trang Quản lý vị trí đỗ](../hinh/giao_dien/quan_ly_vi_tri.png){w=15}

**Cẩn thận khi xoá:** xoá khu vực thì xoá luôn camera, vị trí đỗ và cảnh báo của khu vực đó; xoá camera thì mất lịch sử nhận diện của camera; xoá vị trí đỗ thì mất lịch sử sự kiện của ô. Không khôi phục được, trừ khi đã sao lưu (mục 8.2).

# 6. Dùng với camera thật

## 6.1. Thêm camera

Vào trang **Camera**, bấm **Thêm**, chọn loại nguồn và nhập địa chỉ:

Table: Bảng 6.1. Các loại nguồn camera {w=14,46,40}
| Loại | Ví dụ địa chỉ | Cách đọc |
|---|---|---|
| Ảnh | `datasets/PUCPR+_YOLO/images/val` | Thư mục: phát lần lượt từng ảnh. Tệp: luôn dùng ảnh đó |
| Video | `D:\video\baido.mp4` | Mỗi lần đọc một khung hình, cách nhau khoảng 5 giây |
| RTSP | `rtsp://user:mk@192.168.1.10:554/stream1` | Khung hình hiện tại của camera IP |
| Webcam | `0` | Webcam thứ nhất của máy |

Bấm nút nhận diện ở dòng camera để thử. Đọc được thì cột Khung hình hiện kích thước ảnh; không đọc được thì camera chuyển trạng thái Lỗi và có cảnh báo.

## 6.2. Khai báo vị trí đỗ

Mỗi ô là một đa giác, toạ độ tính theo tỷ lệ từ 0 đến 1 của khung hình:

1. Bấm nhận diện một lần để có ảnh trong `media/camera_<id>/`.
2. Mở ảnh bằng Paint, ghi toạ độ điểm ảnh 4 góc của từng ô (Paint hiện toạ độ ở góc dưới bên trái).
3. Chia x cho chiều rộng, y cho chiều cao. Ví dụ góc (128, 360) trên ảnh 1280 × 720 là [0.1, 0.5].
4. Vào trang **Vị trí đỗ**, bấm **Thêm**, nhập mã ô và vùng ô, ví dụ `[[0.10,0.50],[0.14,0.50],[0.14,0.58],[0.10,0.58]]`.

Với camera video hoặc RTSP, nên đặt `TLU_SLOT_CONFIRM_FRAMES` bằng 2 hoặc 3 để xe chạy ngang không làm ô đổi trạng thái nhầm. Mô hình học trên ảnh chụp từ trên cao; góc camera khác hẳn thì cần thêm ảnh để huấn luyện lại.

## 6.3. Khai báo sơ đồ đường đi

Chức năng điều hướng cần biết xe chạy theo lối nào. Tạo một tệp JSON giống `data/duong_di_pucpr.json`, gồm:

- `frame`: kích thước khung hình, ví dụ `[1280, 720]`;
- `entrance`, `entrance_label`: mã nút cổng và tên hiển thị;
- `nodes`: các điểm trên lối xe chạy (cổng, ngã rẽ, đầu làn), ví dụ `"S1": [0.83, 0.075]`;
- `edges`: các đoạn nối hai nút và tên đoạn, ví dụ `["S1", "W1", "làn A–B–C"]`;
- `rows`: mỗi hàng ô thuộc làn nào, ví dụ `"A": ["S1", "W1"]`.

Đặt `TLU_GUIDE_GRAPH` trỏ tới tệp mới, `TLU_GUIDE_AREA` là mã khu vực, rồi khởi động lại chương trình.

# 7. Xử lý sự cố

## 7.1. Tra nhanh theo hiện tượng

Table: Bảng 7.1. Sự cố thường gặp {w=34,66}
| Hiện tượng | Cách xử lý |
|---|---|
| "MySQL không khởi động được" | Xem mục 7.2 |
| "MySQL chưa chạy và không tìm thấy XAMPP" | Cài XAMPP vào `D:\xampp` hoặc `C:\xampp` (mục 2.5) |
| "Không tìm thấy Python của môi trường đồ án" | Làm lại mục 2.4; nếu môi trường nằm chỗ khác thì đặt `TLU_PYTHON` |
| Cổng 8000 đang được dùng | Chương trình cũ còn chạy: đóng cửa sổ đó, hoặc chạy với `-Port 8080` |
| "running scripts is disabled on this system" | Chạy `start_demo.bat`, không nhấp đúp tệp `.ps1` |
| Trang web không mở được | Kiểm tra cửa sổ dòng lệnh còn mở và có dòng "Application startup complete" |
| Trang web hiện bản cũ sau khi cập nhật | Nhấn `Ctrl+F5` |
| Đăng nhập báo sai quá nhiều lần | Chờ 5 phút, hoặc khởi động lại chương trình |
| "Chưa có mô hình biển số" | Thiếu tệp `best.pt` trong `runs/detect/bien_so_yolov8n/weights` hoặc `runs/detect/ky_tu_yolov8n/weights`: chép lại từ gói bàn giao |
| "Không tìm thấy trọng số mô hình" | Thiếu `runs/detect/pucpr_yolov8m/weights/best.pt`: chép lại từ gói bàn giao |
| Xe ra báo phí 0 đ | Xe của giảng viên, cán bộ, hoặc xe mới vào chưa quá 10 phút |
| Camera chuyển trạng thái Lỗi | Kiểm tra địa chỉ nguồn, mạng. Cảnh báo tự đóng khi camera đọc lại được |
| Mất hết thư mục đồ án trên ổ G: | Google Drive bị ngắt: mở lại Google Drive, chờ ổ G: hiện ra rồi chạy lại chương trình |

## 7.2. MySQL không khởi động được

Mở tệp `D:\xampp\mysql\data\mysql_error.log`, xem các dòng cuối.

**Nếu có dòng "Aria recovery failed" hoặc "Could not open mysql.plugin table":** bảng hệ thống bị hỏng, thường do máy tắt khi MySQL còn chạy. Dữ liệu của đồ án nằm ở phần khác nên thường không bị ảnh hưởng. Mở PowerShell, chạy lần lượt (nếu XAMPP ở ổ C thì đổi `D:\xampp` thành `C:\xampp`):

```
cd D:\xampp\mysql\data
$b = "D:\sao_luu_mysql_$(Get-Date -Format yyyyMMdd_HHmmss)"
mkdir $b
Copy-Item mysql $b -Recurse
Move-Item aria_log* $b
cmd /c "D:\xampp\mysql\bin\aria_chk.exe -o mysql\*.MAI"
```

Các lệnh này sao lưu bảng hệ thống, chuyển nhật ký hỏng sang thư mục sao lưu rồi sửa bảng. Sau đó chạy lại `start_demo.bat`. Giữ thư mục sao lưu tới khi chắc chắn mọi thứ chạy bình thường.

**Nếu có dòng báo cổng 3306 đang được dùng:** máy có một MySQL khác đang chạy. Mở `services.msc`, dừng dịch vụ MySQL đó rồi chạy lại.

**Không xoá thư mục `D:\xampp\mysql\data`** và các tệp `ibdata1`, `ib_logfile` trong đó: toàn bộ dữ liệu nằm ở đây.

## 7.3. Quên mật khẩu admin

Khi MySQL đang chạy, mở PowerShell tại thư mục đồ án, thay `MatKhauMoi@2026` bằng mật khẩu bạn chọn rồi chạy:

```
@'
from app.auth import hash_password
from app.database import SessionLocal
from app.models import User
db = SessionLocal()
u = db.query(User).filter_by(username="admin").one()
u.password_hash = hash_password("MatKhauMoi@2026")
u.is_active = True
db.commit()
print("OK")
'@ | D:\venvs\datn\Scripts\python.exe -
```

Hiện `OK` là đã đổi xong. Dán nguyên cả khối, kể cả dòng đầu `@'` và dòng cuối; mật khẩu chỉ dùng chữ không dấu, số và ký hiệu.

# 8. Kiểm thử, sao lưu, cấu hình

## 8.1. Kiểm thử tự động

MySQL phải đang chạy. Bộ kiểm thử dùng CSDL riêng `tlu_smart_parking_test`, không ảnh hưởng dữ liệu demo:

```
D:\venvs\datn\Scripts\python.exe -m pytest
```

Kết quả đúng là `45 passed`, mất khoảng 40–70 giây. Các công cụ đánh giá không cần chạy trang web:

Table: Bảng 8.1. Công cụ đánh giá {w=42,58}
| Script | Kết quả |
|---|---|
| `tools/evaluate_model.py` | Precision, Recall, mAP của YOLOv8m → `reports/model_metrics.json` |
| `tools/evaluate_slots.py` | Độ chính xác trạng thái ô → `reports/evaluation.json` (trang Thống kê đọc tệp này) |
| `tools/evaluate_plates.py` | Độ chính xác đọc biển số → `reports/plate_evaluation.json` (cần tải bộ dữ liệu biển số) |

Trên máy khác, sửa dòng `path:` trong `datasets/PUCPR+_YOLO/data.yaml` theo vị trí mới trước khi chạy `evaluate_model.py`.

## 8.2. Sao lưu và chuyển sang máy khác

Mã nguồn, mô hình, ảnh mẫu nằm trong thư mục đồ án: chép cả thư mục rồi làm Chương 2 trên máy mới. Lịch sử nhận diện, phiếu thu, tài khoản nằm trong MySQL, phải xuất riêng. Trên máy cũ:

```
cd D:\xampp\mysql\bin
cmd /c ".\mysqldump.exe -u root tlu_smart_parking > D:\tlu_smart_parking.sql"
```

Chép tệp `.sql` sang máy mới, bật MySQL rồi nhập lại:

```
cd D:\xampp\mysql\bin
.\mysql.exe -u root -e "CREATE DATABASE IF NOT EXISTS tlu_smart_parking"
cmd /c ".\mysql.exe -u root tlu_smart_parking < D:\tlu_smart_parking.sql"
```

Khi gửi mã nguồn cho người khác, không gửi kèm `data/admin_password.txt` và `data/secret_key.txt`.

## 8.3. Biến môi trường

Không bắt buộc đặt biến nào. Khi cần đổi, đặt trong PowerShell rồi chạy chương trình trong chính cửa sổ đó, ví dụ:

```
$env:TLU_DETECT_CONF = "0.4"
.\start_demo.bat
```

Table: Bảng 8.2. Biến môi trường {w=35,31,34}
| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `TLU_PYTHON` | `D:\venvs\datn\Scripts\python.exe` | Python mà start_demo dùng |
| `TLU_DATABASE_URL` | MySQL trên máy, user root, CSDL tlu_smart_parking | Chuỗi kết nối, ví dụ `mysql+pymysql://root:MK@127.0.0.1:3306/tlu_smart_parking?charset=utf8mb4` |
| `TLU_ADMIN_PASSWORD` | sinh ngẫu nhiên | Mật khẩu admin, chỉ dùng ở lần chạy đầu tiên |
| `TLU_SECRET_KEY` | tự sinh vào data/secret_key.txt | Khoá ký phiên đăng nhập |
| `TLU_AUTO_DETECT_SECONDS` | 0 (tắt) | Chu kỳ tự nhận diện; start_demo đặt theo `-AutoDetectSeconds` |
| `TLU_WARM_UP` | 1 | Nạp sẵn mô hình khi khởi động |
| `TLU_MODEL_PATH` | best.pt trong runs/detect/pucpr_yolov8m | Mô hình phát hiện ô tô (.pt hoặc .onnx) |
| `TLU_DETECT_CONF`, `TLU_DETECT_IMGSZ` | 0.35, 640 | Ngưỡng tin cậy, kích thước ảnh đưa vào mô hình |
| `TLU_DETECT_CLASSES` | trống | Lọc lớp, ví dụ `2` khi dùng mô hình COCO gốc |
| `TLU_SLOT_OVERLAP` | 0.30 | Mức chồng lấn tối thiểu để coi ô có xe |
| `TLU_SLOT_CONFIRM_FRAMES` | 1 | Số khung hình liên tiếp để xác nhận ô đổi trạng thái |
| `TLU_ALERT_HYSTERESIS` | 5 | Độ trễ (%) trước khi đóng cảnh báo gần đầy |
| `TLU_MEDIA_DIR`, `TLU_MEDIA_KEEP` | media/, 300 | Nơi lưu và số ảnh kết quả giữ lại mỗi camera |
| `TLU_MAX_UPLOAD_MB` | 15 | Dung lượng tối đa của ảnh tải lên |
| `TLU_PLATE_MODEL`, `TLU_CHAR_MODEL` | best.pt trong bien_so_yolov8n, ky_tu_yolov8n | Mô hình tìm biển số, đọc ký tự |
| `TLU_PLATE_CONF`, `TLU_CHAR_CONF` | 0.4, 0.35 | Ngưỡng tin cậy của hai mô hình biển số |
| `TLU_PLATE_IMGSZ`, `TLU_CHAR_IMGSZ` | 320, 256 | Kích thước ảnh của hai mô hình biển số |
| `TLU_GATE_NAME` | Cổng chính | Tên cổng ghi vào lượt vào/ra |
| `TLU_GATE_DEMO_DIR` | data/demo_cong | Thư mục ảnh của camera cổng mô phỏng |
| `TLU_GUIDE_GRAPH` | data/duong_di_pucpr.json | Sơ đồ đường đi trong bãi |
| `TLU_GUIDE_AREA` | PUCPR | Mã khu vực mà cổng dẫn vào |
| `TLU_GUIDE_HOLD_MINUTES` | 10 | Số phút giữ ô đã gợi ý |

## 8.4. Dựng lại tài liệu

Table: Bảng 8.3. Công cụ dựng tài liệu {w=36,64}
| Script | Tác dụng |
|---|---|
| `tools/build_report.py` | Dựng báo cáo từ `docs/bao_cao/*.md` (cần Microsoft Word để có mục lục và PDF) |
| `tools/build_guides.py` | Dựng hai tài liệu hướng dẫn từ `docs/huong_dan/*.md` |
| `tools/make_diagrams.py`, `tools/make_charts.py` | Vẽ lại sơ đồ, biểu đồ → `docs/hinh/` |
| `tools/ve_duong_di.py` | Vẽ sơ đồ đường đi trong bãi → `docs/hinh/so_do_duong_di.png` |
| `tools/capture_ui.py` | Chụp lại ảnh giao diện (chương trình phải đang chạy) |
| `tools/make_demo_video.py` | Quay lại video demo (chạy với `-AutoDetectSeconds 0`), xem `docs/KichBanVideoDemo.md` |
| `tools/gom_ban_giao.py` | Gom báo cáo, slide, video, hướng dẫn, mã nguồn vào `BanGiao_DATN_NguyenVanHoang` |
