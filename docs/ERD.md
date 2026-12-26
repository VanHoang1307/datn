# Thiết kế cơ sở dữ liệu — TLU Smart Parking

CSDL `tlu_smart_parking` (MySQL/MariaDB, `utf8mb4`). Mã nguồn tương ứng: `app/models.py`; tạo bảng bằng `python -m app.seed`.

## Sơ đồ quan hệ thực thể (ERD)

```mermaid
erDiagram
    PARKING_AREAS ||--o{ CAMERAS : "có"
    PARKING_AREAS ||--o{ PARKING_SLOTS : "gồm"
    PARKING_AREAS ||--o{ ALERTS : "phát sinh"
    CAMERAS |o--o{ PARKING_SLOTS : "quan sát"
    CAMERAS ||--o{ DETECTION_RUNS : "cung cấp khung hình"
    PARKING_SLOTS ||--o{ SLOT_EVENTS : "ghi nhận"
    DETECTION_RUNS |o--o{ SLOT_EVENTS : "sinh ra"
    VEHICLES |o--o{ GATE_EVENTS : "nhận ra"
    GATE_EVENTS ||--o| PARKING_FEES : "lượt ra lập"
    GATE_EVENTS |o--o{ PARKING_FEES : "lượt vào ghép"
    FEE_RATES ||--o{ PARKING_FEES : "áp giá theo category"
    VEHICLES |o--o{ PARKING_FEES : "của"
    USERS |o--o{ PARKING_FEES : "thu tiền"
    GATE_EVENTS |o--o| SLOT_SUGGESTIONS : "lượt vào nhận"
    PARKING_SLOTS ||--o{ SLOT_SUGGESTIONS : "được gợi ý"
    PARKING_AREAS ||--o{ SLOT_SUGGESTIONS : "thuộc"

    USERS {
        int id PK
        varchar username UK
        varchar password_hash "PBKDF2-SHA256"
        varchar full_name
        enum role "admin | staff"
        bool is_active
        datetime last_login_at
        datetime created_at
    }
    PARKING_AREAS {
        int id PK
        varchar code UK
        varchar name
        text description
        int near_full_percent "ngưỡng cảnh báo gần đầy"
        datetime created_at
    }
    CAMERAS {
        int id PK
        int area_id FK
        varchar name
        enum source_type "image | video | rtsp | webcam"
        varchar source_url
        enum status "active | inactive | error"
        int frame_width
        int frame_height
        datetime last_frame_at
        datetime created_at
    }
    PARKING_SLOTS {
        int id PK
        int area_id FK
        int camera_id FK "có thể NULL"
        varchar code "duy nhất trong khu vực"
        json polygon "toạ độ chuẩn hoá 0..1"
        bool is_active
        enum current_status "free | occupied | unknown"
        datetime status_updated_at
    }
    VEHICLES {
        int id PK
        varchar plate_number UK
        varchar owner_name
        enum owner_type "lecturer | staff | student | guest"
        varchar phone
        varchar brand
        varchar color
        text note
        datetime created_at
    }
    DETECTION_RUNS {
        int id PK
        int camera_id FK
        datetime captured_at
        varchar source_name
        varchar result_image
        int car_count
        int occupied_count
        int free_count
        float inference_ms
        varchar model_name
        json detections "hộp xe + độ tin cậy"
    }
    SLOT_EVENTS {
        int id PK
        int slot_id FK
        int run_id FK "có thể NULL"
        enum event_type "occupied | freed"
        float confidence
        datetime occurred_at
    }
    ALERTS {
        int id PK
        int area_id FK
        enum level "near_full | full | camera_error"
        varchar message
        float occupancy_percent
        datetime created_at
        datetime resolved_at "NULL = đang mở"
    }
    GATE_EVENTS {
        int id PK
        varchar gate
        enum direction "in | out"
        varchar plate_number "NULL nếu không đọc được"
        varchar plate_key "biển số chuẩn hoá"
        float plate_confidence
        enum status "registered | stranger | unreadable"
        int vehicle_id FK "có thể NULL"
        varchar note
        varchar source_name
        varchar result_image
        float inference_ms
        json detections "biển số + hộp + độ tin cậy"
        datetime occurred_at
    }
    FEE_RATES {
        enum category PK "lecturer | staff | student | guest | stranger"
        bool is_free
        int base_hours
        int base_fee "đồng"
        int extra_hour_fee "đồng mỗi giờ vượt"
        int daily_cap "trần mỗi 24 giờ, 0 = không trần"
        int grace_minutes
        datetime updated_at
    }
    PARKING_FEES {
        int id PK
        int exit_event_id FK "UK"
        int entry_event_id FK "có thể NULL"
        varchar plate_number
        enum category
        int vehicle_id FK "có thể NULL"
        datetime entered_at
        datetime exited_at
        int minutes
        int amount "đồng"
        enum status "unpaid | paid | free"
        datetime paid_at
        int collected_by FK "có thể NULL"
        varchar note
    }
    SLOT_SUGGESTIONS {
        int id PK
        int gate_event_id FK "UK, có thể NULL"
        int area_id FK
        int slot_id FK
        varchar plate_number
        float distance "độ dài đường đi (điểm ảnh)"
        json route "dãy điểm từ cổng tới ô"
        json steps "các bước chỉ đường"
        datetime created_at "giữ chỗ 10 phút"
    }
```

## Mô tả các bảng

| Bảng | Vai trò | Chức năng trong đề cương |
|---|---|---|
| `users` | Tài khoản đăng nhập; vai trò `admin` (toàn quyền) hoặc `staff` (chỉ xem, được bấm nhận diện) | Đăng nhập, quản lý tài khoản |
| `parking_areas` | Khu vực bãi đỗ; mỗi khu có ngưỡng cảnh báo gần đầy riêng | Quản lý khu vực bãi đỗ |
| `cameras` | Camera giám sát và nguồn ảnh (ảnh/thư mục ảnh mô phỏng, video, RTSP, webcam) | Quản lý camera, tiếp nhận ảnh/video |
| `parking_slots` | Vị trí đỗ: vùng đa giác trên khung hình camera và trạng thái hiện tại | Quản lý vị trí đỗ, trạng thái trống/có xe |
| `vehicles` | Thông tin ô tô đăng ký (biển số, chủ xe, đối tượng); cũng là danh sách đối chiếu khi đọc biển số ở cổng | Quản lý thông tin ô tô |
| `detection_runs` | Mỗi lần YOLOv8m xử lý một khung hình: số xe, số ô có xe/trống, thời gian suy luận, ảnh kết quả | Phát hiện ô tô, lịch sử, thống kê |
| `slot_events` | Mỗi lần một ô đổi trạng thái (xe vào chỗ / ô trống ra) | Lưu lịch sử hoạt động |
| `alerts` | Cảnh báo gần đầy, đầy, lỗi camera; tự đóng khi trở lại bình thường | Cảnh báo bãi gần đầy/đầy |
| `gate_events` | Mỗi lượt ô tô qua cổng vào/ra: biển số đọc được, kết quả đối chiếu (đã đăng ký / xe lạ / không đọc được), ảnh kết quả | Nhận dạng biển số tại cổng vào/ra, cảnh báo xe lạ |
| `fee_rates` | Bảng giá theo đối tượng: miễn phí hay không, giá lượt đầu, giá mỗi giờ vượt, trần mỗi ngày, số phút miễn phí | Thu phí gửi xe (quản trị viên sửa) |
| `parking_fees` | Phiếu thu lập khi xe ra: ghép với lượt vào, thời gian gửi, số tiền, trạng thái chờ thu / đã thu / miễn phí, người thu | Thu phí gửi xe, thống kê doanh thu |
| `slot_suggestions` | Ô trống đã gợi ý cho một xe vào: độ dài và dãy điểm đường đi, các bước chỉ đường; ô được giữ 10 phút kể từ `created_at` | Điều hướng người lái tới chỗ trống |

## Ràng buộc chính
- Xoá khu vực → xoá theo camera, vị trí đỗ, cảnh báo của khu đó (`ON DELETE CASCADE`).
- Xoá camera → xoá lịch sử nhận diện của camera; vị trí đỗ được giữ lại và bỏ liên kết camera (`SET NULL`).
- Xoá vị trí đỗ → xoá sự kiện của ô đó; xoá lần nhận diện → sự kiện giữ lại, `run_id = NULL`.
- Xoá ô tô → lượt vào/ra và phiếu thu của ô tô đó được giữ lại, `vehicle_id = NULL`.
- Xoá lượt ra → xoá phiếu thu của lượt đó; xoá lượt vào → phiếu thu giữ lại (`entry_event_id = NULL`), gợi ý vị trí của lượt bị xoá theo. Mỗi lượt ra có tối đa một phiếu, mỗi lượt vào tối đa một gợi ý (`UNIQUE`).
- Xoá khu vực, vị trí đỗ → xoá theo các gợi ý vị trí liên quan; xoá tài khoản → phiếu đã thu giữ lại, `collected_by = NULL`.
- `parking_slots (area_id, code)` là duy nhất; `users.username` và `vehicles.plate_number` là duy nhất.
- Chỉ mục trên các cột thời gian (`captured_at`, `occurred_at`, `created_at`) và khoá ngoại thường lọc để tra cứu lịch sử và thống kê nhanh.

## Luồng dữ liệu nhận diện
1. Lấy khung hình từ `cameras.source_url` (vòng tự động mỗi `TLU_AUTO_DETECT_SECONDS` giây hoặc nút “Nhận diện ngay”).
2. YOLOv8m phát hiện ô tô → gán mỗi xe vào ô đỗ có vùng chồng lấn lớn nhất (`app/occupancy.py`).
3. Ghi một dòng `detection_runs`; với mỗi ô đổi trạng thái: cập nhật `parking_slots.current_status` và ghi `slot_events`.
4. Tính tỷ lệ lấp đầy của khu vực → mở/đóng `alerts`.

## Luồng dữ liệu cổng vào/ra, thu phí và điều hướng
1. Ảnh ô tô ở cổng (tải lên hoặc ảnh tiếp theo trong `data/demo_cong`) → YOLOv8n tìm vùng biển số → YOLOv8n tìm ký tự trên vùng biển (`app/plate_reader.py`).
2. Ghép ký tự thành biển số, sửa nhầm chữ/số theo vị trí, kiểm tra định dạng (`app/plate_text.py`).
3. Đối chiếu `vehicles.plate_number` đã chuẩn hoá; lệch đúng 1 ký tự với duy nhất một ô tô → khớp gần đúng (`app/gate.py`).
4. Ghi một dòng `gate_events`. Ô tô đang trong bãi = các `plate_key` có lượt gần nhất là `in`.
5. Xe vào: tìm đường từ cổng tới mọi ô trống chưa giữ bằng Dijkstra trên sơ đồ đường đi (`data/duong_di_pucpr.json`), chọn ô có đường đi ngắn nhất, ghi `slot_suggestions` (`app/guide.py`).
6. Xe ra (đọc được biển số): ghép với lượt vào gần nhất của cùng `plate_key`, tính phí theo `fee_rates` của đối tượng (xe lạ: `stranger`), ghi `parking_fees` trong cùng giao dịch (`app/fees.py`). Nhân viên xác nhận đã thu → `status = paid`, `paid_at`, `collected_by`.
