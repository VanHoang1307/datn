# Lời thoại thuyết trình bảo vệ đồ án

Đề tài: Xây dựng hệ thống TLU Smart Parking. Sinh viên: Nguyễn Văn Hoàng (2251162015, 64HTTT2).

Lời thoại lấy từ phần ghi chú của từng slide (bản trực tuyến hiển thị ở chế độ người trình bày). Tốc độ nói ước tính 130 từ/phút.

Tổng cộng khoảng 2657 từ, tương đương 20 phút nói, chưa tính phần demo.

## Slide 1. Xây dựng hệ thống TLU Smart Parking

Kính thưa thầy cô trong hội đồng. Em là Nguyễn Văn Hoàng, lớp 64HTTT2. Hôm nay em xin trình bày đồ án tốt nghiệp “Xây dựng hệ thống TLU Smart Parking”, dưới sự hướng dẫn của ThS. Nguyễn Văn Nam. Hình bên phải là kết quả thực tế của hệ thống: mỗi ô đỗ được tô đỏ nếu có xe, xanh nếu trống.

*Khoảng 63 từ, ~29 giây.*

## Slide 2. Nội dung trình bày

Bài trình bày gồm sáu phần: giới thiệu đề tài, cơ sở lý thuyết, phân tích thiết kế, xây dựng hệ thống, kiểm thử đánh giá và kết luận. Cuối phần đánh giá em sẽ demo hệ thống.

*Khoảng 38 từ, ~18 giây.*

## Slide 3. Bãi đỗ hàng trăm chỗ, nhưng chỗ trống vẫn tìm bằng mắt

Ở một bãi đỗ có hàng trăm vị trí, người lái phải đi vòng tìm chỗ, còn người quản lý chủ yếu dựa vào quan sát nên không nắm được tình trạng bãi theo thời gian thực và không có số liệu thống kê. Việc ghi xe vào ra và tính tiền gửi xe cũng làm bằng tay. Giải pháp cảm biến cho từng ô có chi phí tăng theo số ô, trong khi một camera trên cao có thể bao quát hàng trăm vị trí, nên em chọn hướng dùng camera kết hợp YOLOv8m; thêm một camera ở cổng đọc biển số để tự tính phí khi xe ra và chỉ đường cho xe vào tới chỗ trống.

*Khoảng 119 từ, ~55 giây.*

## Slide 4. Mục tiêu và phạm vi

Đề tài có sáu mục tiêu. Cốt lõi là dùng camera và YOLOv8m để biết từng vị trí đỗ đang trống hay có xe. Ba mục tiêu tiếp theo nằm ở cổng: đọc biển số để biết xe đã đăng ký hay xe lạ, tính phí theo đối tượng khi xe ra, và chỉ đường cho xe vào tới chỗ trống gần cổng nhất. Hệ thống chỉ xử lý ô tô, thử nghiệm trên dữ liệu công khai dùng như camera mô phỏng, đổi sang camera thật chỉ bằng cấu hình. Theo đề cương sửa đổi, ba chức năng biển số, thu phí và điều hướng thuộc phạm vi đề tài; thanh toán điện tử thì chưa.

*Khoảng 117 từ, ~54 giây.*

## Slide 5. Ba cách xác định chỗ trống

Có ba hướng xác định chỗ trống. Cảm biến từng ô chính xác nhưng chi phí tăng theo số ô. Đếm xe ra vào thì rẻ nhưng không biết chỗ trống ở đâu. Em chọn hướng camera kết hợp học sâu: một lần suy luận phát hiện toàn bộ xe, sau đó đối chiếu với vùng của từng ô để suy ra trạng thái. Cách này xử lý được xe đỗ lệch và mô hình không gắn với một bãi cụ thể.

*Khoảng 82 từ, ~38 giây.*

## Slide 6. Mô hình YOLOv8m

YOLO là họ mô hình phát hiện đối tượng một giai đoạn: dự đoán hộp và lớp chỉ trong một lần lan truyền nên rất nhanh. YOLOv8 gồm backbone trích đặc trưng, neck kết hợp đặc trưng nhiều tỷ lệ và head không dùng anchor. Đề cương chọn bản m: 25,9 triệu tham số, cân bằng giữa độ chính xác và tốc độ, phù hợp với xe nhỏ và dày đặc trong ảnh bãi đỗ.

*Khoảng 75 từ, ~35 giây.*

## Slide 7. Bộ dữ liệu PUCPR+

Em dùng bộ dữ liệu công khai PUCPR+, trích từ PKLot: ảnh một bãi đỗ ngoài trời chụp từ camera cố định trên cao, trong ba điều kiện thời tiết. Có 125 ảnh với gần 17 nghìn ô tô được gán nhãn, theo cách chia chính thức 100 ảnh huấn luyện và 25 ảnh kiểm tra. Khó khăn chính là xe rất nhỏ và dày đặc, một ảnh có tới hơn 300 xe.

*Khoảng 73 từ, ~34 giây.*

## Slide 8. 18 chức năng, chia thành 9 nhóm

Từ đề cương sửa đổi, em xác định 18 yêu cầu chức năng, chia thành chín nhóm. Hệ thống có hai vai trò: nhân viên bãi xe xem Dashboard, lịch sử, thống kê, cảnh báo, cho xe qua cổng và xác nhận đã thu tiền; quản trị viên có toàn bộ quyền của nhân viên, thêm quyền quản lý danh mục, bảng giá và tài khoản. Có hai tác nhân hệ thống: camera bãi cung cấp khung hình để nhận diện ô tô, và camera cổng chụp xe ra vào. Khi đọc được biển số ở cổng, hệ thống ghi lượt vào ra; với xe vào thì gợi ý ô trống và chỉ đường, với xe ra thì lập phiếu thu phí.

*Khoảng 122 từ, ~56 giây.*

## Slide 9. Kiến trúc nhiều tầng

Hệ thống theo kiến trúc khách – chủ nhiều tầng. Trình duyệt chạy giao diện một trang, gọi REST API. Máy chủ FastAPI gồm tầng API có xác thực, vòng giám sát định kỳ, tầng nghiệp vụ, mô-đun AI và tầng dữ liệu với MySQL. Mô-đun AI nạp một lần YOLOv8m cho ô tô và hai YOLOv8n cho biển số. Ở cổng, tầng nghiệp vụ đọc biển số, đối chiếu xe, rồi gọi thu phí khi xe ra hoặc điều hướng khi xe vào; sơ đồ lối đi là một tệp JSON. Nhờ phân tầng, có thể đổi camera, mô hình hay CSDL mà không ảnh hưởng phần còn lại.

*Khoảng 110 từ, ~51 giây.*

## Slide 10. Thuật toán gán ô tô vào vị trí đỗ

Đây là phần thuật toán em đề xuất. Với mỗi xe và mỗi ô, điểm chồng lấn bằng diện tích giao chia cho diện tích ô, cộng thêm 1 nếu tâm xe nằm trong ô. Mỗi xe chỉ được gán cho ô có điểm cao nhất, và chỉ khi điểm từ 0,3 trở lên. Ví dụ trong hình: xe đỗ lệch đè lên cả ô A và ô B, nhưng tâm xe nằm trong ô A nên ô A có điểm 1,63 và được tính là có xe, ô B vẫn trống. Nhờ vậy một xe đỗ lệch không làm hai ô cùng bị tính là có xe.

*Khoảng 108 từ, ~50 giây.*

## Slide 11. Cảnh báo có độ trễ, tự mở và tự đóng

Mỗi khu vực có ba mức: bình thường, gần đầy và đầy. Nếu chỉ so với ngưỡng thì khi bãi dao động quanh 85% cảnh báo sẽ bật tắt liên tục, nên em dùng độ trễ 5%: mở ở 85% nhưng chỉ đóng khi xuống dưới 80%. Cảnh báo lỗi camera tự mở và tự đóng. Với camera video, ô chỉ đổi trạng thái khi trạng thái mới lặp lại đủ số khung hình, tránh nhiễu do xe đi ngang qua.

*Khoảng 81 từ, ~37 giây.*

## Slide 12. Cơ sở dữ liệu 12 bảng

Cơ sở dữ liệu có 12 bảng. Chín bảng bên trái phục vụ giám sát bãi và cổng: khu vực, camera, vị trí đỗ, các lần nhận diện, sự kiện ô, cảnh báo, ô tô, tài khoản và lượt xe qua cổng. Ba bảng bên phải phục vụ thu phí và điều hướng: bảng giá theo đối tượng; phiếu thu, mỗi lượt ra có tối đa một phiếu, ghép với lượt vào gần nhất của cùng biển số; và các ô đã gợi ý kèm đường đi, được giữ trong 10 phút. Vùng ô lưu toạ độ chuẩn hoá nên không phụ thuộc độ phân giải camera.

*Khoảng 107 từ, ~49 giây.*

## Slide 13. Huấn luyện YOLOv8m bằng học chuyển giao

Mô hình được khởi tạo từ trọng số COCO rồi huấn luyện tiếp trên 100 ảnh PUCPR+ trong 50 epoch. Vì chỉ có 100 ảnh, tăng cường dữ liệu rất quan trọng: mosaic ghép bốn ảnh, lật ngang, đổi màu để chịu được khác biệt thời tiết. Hàm mất mát trên tập kiểm tra giảm đều, không quá khớp. mAP ở ngưỡng IoU 0,5 vượt 0,97 từ epoch 12 và ổn định quanh 0,99 từ epoch 20.

*Khoảng 77 từ, ~36 giây.*

## Slide 14. Tự sinh 315 vị trí đỗ từ dữ liệu lịch sử

Để xác định trạng thái ô, hệ thống cần biết vùng của từng ô trên ảnh. Vẽ tay 315 ô rất mất công, nên em viết công cụ tự sinh: vì camera cố định, xe đỗ cùng một ô có hộp gần như trùng nhau qua các ảnh. Gom cụm theo IoU, giữ cụm xuất hiện đủ nhiều, rồi gom thành hàng và đặt mã. Kết quả 315 ô trong 12 hàng. Công cụ chỉ dùng ảnh huấn luyện, để tập kiểm tra được giữ riêng cho đánh giá khách quan.

*Khoảng 91 từ, ~42 giây.*

## Slide 15. Dashboard giám sát thời gian thực

Đây là màn hình làm việc chính. Hàng trên cùng là các chỉ số tức thời: tổng số ô, số ô có xe, số ô trống và tỷ lệ lấp đầy. Bên trái là ảnh kết quả nhận diện mới nhất của camera, bên phải là biểu đồ, cảnh báo và sự kiện mới nhất. Phía dưới là sơ đồ 315 ô, trong đó ô xanh dương là ô đang giữ cho xe vừa vào, và thẻ tóm tắt cổng vào/ra kèm số tiền đã thu trong ngày; khi có xe lạ qua cổng, một cảnh báo đỏ hiện ở đầu trang. Trang tự làm mới mỗi 5 giây.

*Khoảng 109 từ, ~50 giây.*

## Slide 16. Các màn hình chức năng

Ngoài Dashboard, hệ thống có màn hình lịch sử sự kiện và các lần nhận diện, thống kê tỷ lệ lấp đầy theo giờ, cảnh báo, và các màn hình quản lý khu vực, vị trí đỗ, camera, ô tô, tài khoản với cùng một bố cục. Giao diện đáp ứng, dùng được trên điện thoại. Các thư viện giao diện được đóng gói sẵn nên chạy được cả khi không có Internet.

*Khoảng 73 từ, ~34 giây.*

## Slide 17. Nhận dạng biển số ở cổng vào/ra

Ở cổng, ảnh xe đi qua hai mô hình YOLOv8n em tự huấn luyện: một mô hình tìm vùng biển số, một mô hình tìm từng ký tự. Ký tự được ghép theo dòng, đọc trái sang phải, rồi sửa nhầm lẫn theo quy tắc biển số Việt Nam, ví dụ hai ký tự đầu luôn là số. Biển số được đối chiếu với bảng ô tô: khớp đúng, hoặc lệch một ký tự với duy nhất một xe, thì là xe đã đăng ký; còn lại là xe lạ và hệ thống cảnh báo. Mỗi lượt được lưu vào bảng gate_events; sau đó xe vào được gợi ý chỗ trống, xe ra được tính phí.

*Khoảng 116 từ, ~54 giây.*

## Slide 18. Biển số: đọc đúng 93/97 ảnh xe chưa dùng khi huấn luyện

Đây là trang Cổng vào ra khi một xe chưa đăng ký đi vào: hệ thống khoanh vùng biển số, đọc chuỗi ký tự, báo xe lạ kèm nút đăng ký nhanh, và vẫn gợi ý một ô trống kèm đường đi. Mô hình tìm biển số đạt mAP 0,989, mô hình đọc ký tự đạt 0,982. Trên 97 ảnh xe chưa dùng khi huấn luyện, hệ thống đọc đúng cả biển 93 ảnh, khoảng 0,2 giây mỗi ảnh trên CPU; 6 ảnh có đáp án gốc bị sai đã được sửa theo ảnh. Kết quả này mới trên ảnh công khai; khi triển khai cần thử với camera cổng thật của Trường.

*Khoảng 113 từ, ~52 giây.*

## Slide 19. Thu phí theo đối tượng, lập phiếu ngay khi xe ra

Khi xe ra, hệ thống tìm lượt vào gần nhất của cùng biển số để biết thời gian gửi, rồi tính phí theo bảng giá của đối tượng: giảng viên, cán bộ miễn phí; sinh viên, khách và xe lạ trả giá cho bốn giờ đầu, thêm tiền mỗi giờ vượt, có trần cho mỗi 24 giờ, và miễn phí nếu ra trong 10 phút đầu. Ví dụ trên màn hình là một xe lạ gửi 5 giờ 9 phút: 30 nghìn cộng hai giờ vượt, thành 50 nghìn đồng. Nhân viên thu tiền rồi bấm Đã thu; phiếu ghi người thu, giờ thu và không thể xác nhận hai lần. Bảng giá mặc định chỉ để minh hoạ, quản trị viên sửa được trên giao diện.

*Khoảng 127 từ, ~59 giây.*

## Slide 20. Điều hướng: đường đi ngắn nhất từ cổng tới ô trống

Để chỉ đường, em khai báo sơ đồ lối đi trên chính ảnh camera: 12 nút và 11 cạnh, mỗi hàng ô gắn với làn phục vụ nó. Dijkstra chạy từ cổng cho khoảng cách tới mọi nút; độ dài tới một ô bằng khoảng cách tới đầu làn gần hơn, cộng đoạn dọc làn và đoạn vào ô. Khi xe vào, hệ thống chọn ô trống có đường đi ngắn nhất và giữ ô đó 10 phút để xe sau không bị gợi ý trùng; hướng rẽ tính từ dấu của tích có hướng giữa hai đoạn liên tiếp. Phải dùng đường đi chứ không dùng đường thẳng: ô I28 gần cổng nhất theo đường thẳng nhưng chỉ đứng thứ 7 theo đường đi. Tính cho cả 315 ô chỉ mất khoảng 7 mili giây.

*Khoảng 136 từ, ~63 giây.*

## Slide 21. Bảng chỉ dẫn chỗ trống đặt ở cổng

Bảng chỉ dẫn là màn hình đặt ở cổng, bật chế độ toàn màn hình. Số lớn là tổng chỗ trống của khu vực. Bên dưới là các làn xếp từ gần cổng tới xa, mỗi làn có mũi tên hướng rẽ từ cổng tới đầu làn và số chỗ trống. Bên phải là ô mời xe tiếp theo, đường đi vẽ trên ảnh camera mới nhất và các bước chỉ đường bằng lời. Số chỗ trống lấy từ kết quả nhận diện của camera bãi, nên bảng tự cập nhật mỗi 5 giây; các ô đang giữ cho xe vừa vào được tô xanh dương trên Dashboard.

*Khoảng 108 từ, ~50 giây.*

## Slide 22. Xác định đúng 98,67% trạng thái vị trí đỗ

Đây là kết quả chính. Ở mức phát hiện ô tô, mô hình đạt mAP 0,988. Ở mức vị trí đỗ, em so 7.875 lượt ô: trạng thái thật tính từ nhãn gốc, trạng thái dự đoán tính từ xe mà YOLOv8m phát hiện. Hệ thống đúng 98,67%, vượt mục tiêu 95%; F1 0,986; sai số đếm trung bình 3,44 xe trên ảnh khoảng 300 xe. Ma trận nhầm lẫn cho thấy 60 ô bỏ sót và 45 ô báo nhầm, tương đương nhau. Một lưu ý trung thực: tập kiểm tra của PUCPR+ cũng là tập dùng để chọn trọng số tốt nhất, nên kết quả có thể lạc quan hơn một chút.

*Khoảng 114 từ, ~53 giây.*

## Slide 23. Huấn luyện lại là bắt buộc: F1 từ 0,048 lên 0,986

Để thấy hiệu quả của việc huấn luyện lại, em chạy cùng quy trình với mô hình YOLOv8m gốc trên COCO, chỉ lấy lớp car. Mô hình gốc gần như không nhận ra ô tô nhìn từ trên cao: Recall chỉ 2,5%, nó báo gần như mọi ô là trống. Sau khi huấn luyện trên PUCPR+, F1 tăng từ 0,048 lên 0,986, sai số đếm giảm từ 152,8 xuống 3,4 xe mỗi ảnh.

*Khoảng 73 từ, ~34 giây.*

## Slide 24. Ổn định theo thời tiết; ngưỡng tin cậy 0,35

Theo thời tiết, hệ thống ổn định, chênh lệch Accuracy dưới 1%. Trời nhiều mây tốt nhất do ánh sáng đều; trời nắng F1 thấp hơn do bóng đổ và vùng chói; trời mưa sai số đếm lớn hơn do mặt đường phản chiếu. Về ngưỡng tin cậy: 0,25 sinh hộp trùng làm tăng sai số đếm, 0,5 bỏ sót xe bị che khuất. Ngưỡng 0,35 cân bằng nhất nên được chọn làm mặc định.

*Khoảng 75 từ, ~35 giây.*

## Slide 25. Kiểm thử đầy đủ, chạy tốt trên CPU phổ thông

Hệ thống có 45 ca kiểm thử tự động, gồm thuật toán gán ô, bảo mật, phân quyền, quản lý dữ liệu, nhận diện, cảnh báo, 11 ca cho biển số, 4 ca thu phí và 3 ca điều hướng; tất cả đều đạt. Trên một laptop không có GPU, mỗi lần nhận diện đầy đủ mất khoảng 1,26 giây, các API giao diện đều phản hồi dưới 200 ms. Đọc biển số mất khoảng 0,2 giây mỗi ảnh, tìm đường tới cả 315 ô khoảng 7 mili giây. Với bãi đỗ, trạng thái thay đổi theo phút, nên chu kỳ 10 giây là đủ đáp ứng thời gian thực.

*Khoảng 110 từ, ~51 giây.*

## Slide 26. Demo hệ thống

Em xin demo theo sáu bước: đăng nhập và xem Dashboard; cho một xe đã đăng ký vào cổng để thấy biển số, ô gợi ý và đường đi; cho một xe trong bãi đi ra để thấy phí và bấm Đã thu; mở trang Thu phí và Bảng chỉ dẫn; xem lịch sử, thống kê; cuối cùng là các màn hình quản lý và giao diện trên điện thoại. Nếu không demo trực tiếp được, em sẽ chiếu video demo đã quay sẵn.

*Khoảng 84 từ, ~39 giây.*

## Slide 27. Kết quả, hạn chế và hướng phát triển

Tóm lại, đồ án đã hoàn thành 18 chức năng theo đề cương sửa đổi: giám sát bãi với độ chính xác trạng thái ô 98,67%, nhận dạng biển số ở cổng, thu phí theo đối tượng và điều hướng tới chỗ trống gần cổng; hệ thống chạy trên máy phổ thông và đạt 45 ca kiểm thử tự động. Hạn chế lớn nhất là chưa thử với camera thật tại Trường; hệ thống cũng chưa biết xe có đỗ đúng ô được gợi ý, sơ đồ lối đi phải khai báo tay và thu phí mới ghi nhận tiền mặt. Hướng tiếp theo là lắp thử camera, thu thập dữ liệu riêng, bổ sung thanh toán QR, vé tháng và bảng LED chỉ đường.

*Khoảng 125 từ, ~58 giây.*

## Slide 28. Em xin trân trọng cảm ơn!

Phần trình bày của em đến đây là kết thúc. Em xin cảm ơn thầy cô đã lắng nghe và kính mong nhận được câu hỏi, góp ý của Hội đồng.

*Khoảng 31 từ, ~14 giây.*
