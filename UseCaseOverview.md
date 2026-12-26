# Use Case Overview — TLU Smart Parking

## Phạm vi
Hệ thống hỗ trợ quản trị viên giám sát bãi đỗ **ô tô**. YOLOv8m là mô-đun xử lý nội bộ, không phải tác nhân người dùng. Dashboard demo lấy số liệu mẫu từ FastAPI.

## Tác nhân
- **Quản trị viên:** tác nhân chính, quản lý và theo dõi hệ thống.
- **Nhân viên bãi xe (tùy chọn):** xem tình trạng chỗ đỗ và camera nếu có phân quyền riêng.
- **Camera:** nguồn ảnh/video đầu vào khi được kết nối.

## Chức năng chính
- Đăng nhập
- Xem dashboard tổng quan
- Theo dõi tình trạng ô đỗ
- Xem camera giám sát
- Xem lịch sử nhận diện/sự kiện
- Xem thống kê bãi xe
- Quản lý tài khoản và cấu hình (Quản trị viên)

```mermaid
flowchart LR
    Admin[Quản trị viên]
    Staff[Nhân viên bãi xe]
    Camera[Camera]
    subgraph System[TLU Smart Parking]
      Login((Đăng nhập))
      Dashboard((Xem dashboard tổng quan))
      Slots((Theo dõi tình trạng ô đỗ))
      ViewCam((Xem camera giám sát))
      History((Xem lịch sử nhận diện))
      Stats((Xem thống kê bãi xe))
      Manage((Quản lý tài khoản và cấu hình))
      Detect((Nhận diện ô tô bằng YOLOv8m))
    end
    Admin --> Login
    Admin --> Dashboard
    Admin --> Slots
    Admin --> ViewCam
    Admin --> History
    Admin --> Stats
    Admin --> Manage
    Staff --> Login
    Staff --> Dashboard
    Staff --> Slots
    Staff --> ViewCam
    Camera --> Detect
    Detect --> Slots
    Detect --> History
```

## Luồng tổng quát
Camera/ảnh → YOLOv8m nhận diện ô tô → cập nhật trạng thái chỗ đỗ → FastAPI cung cấp dữ liệu → Dashboard hiển thị. Bản đầu dùng dữ liệu mẫu để kiểm tra giao diện và luồng truyền dữ liệu.
