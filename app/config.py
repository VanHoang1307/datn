"""Cấu hình chung, đọc từ biến môi trường (có giá trị mặc định cho máy phát triển)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
MEDIA_DIR = Path(os.getenv("TLU_MEDIA_DIR", str(BASE_DIR / "media")))  # ảnh kết quả nhận diện

# XAMPP mặc định: user root, không mật khẩu, cổng 3306.
DATABASE_URL = os.getenv(
    "TLU_DATABASE_URL",
    "mysql+pymysql://root:@127.0.0.1:3306/tlu_smart_parking?charset=utf8mb4",
)

# Trọng số YOLOv8m đã fine-tune trên PUCPR+ (lớp duy nhất: car).
MODEL_PATH = Path(os.getenv(
    "TLU_MODEL_PATH",
    str(BASE_DIR / "runs" / "detect" / "pucpr_yolov8m" / "weights" / "best.pt"),
))
DETECT_CONF = float(os.getenv("TLU_DETECT_CONF", "0.35"))
DETECT_IMGSZ = int(os.getenv("TLU_DETECT_IMGSZ", "640"))
# Lọc lớp khi dùng mô hình COCO gốc (ô tô = lớp 2). Mô hình fine-tune chỉ có 1 lớp nên để trống.
DETECT_CLASSES = [int(c) for c in os.getenv("TLU_DETECT_CLASSES", "").split(",") if c.strip()] or None

# Chống nhiễu: một ô chỉ đổi trạng thái khi trạng thái mới lặp lại ở N khung hình liên tiếp.
# 1 = cập nhật ngay (phù hợp camera mô phỏng từ ảnh rời); camera video/RTSP nên đặt 2-3.
SLOT_CONFIRM_FRAMES = max(1, int(os.getenv("TLU_SLOT_CONFIRM_FRAMES", "1")))
# Cảnh báo "gần đầy" chỉ đóng khi tỷ lệ giảm dưới (ngưỡng - độ trễ), tránh bật/tắt liên tục.
ALERT_HYSTERESIS_PERCENT = float(os.getenv("TLU_ALERT_HYSTERESIS", "5"))
# Giữ tối đa N ảnh kết quả mỗi camera; ảnh cũ hơn bị xoá để không đầy ổ đĩa.
MEDIA_KEEP_PER_CAMERA = int(os.getenv("TLU_MEDIA_KEEP", "300"))
MAX_UPLOAD_MB = float(os.getenv("TLU_MAX_UPLOAD_MB", "15"))

# Một ô đỗ được coi là "có xe" khi tâm hộp xe nằm trong ô
# hoặc phần giao chiếm ít nhất tỷ lệ này diện tích ô.
SLOT_OVERLAP_THRESHOLD = float(os.getenv("TLU_SLOT_OVERLAP", "0.30"))

# ---------------------------------------------------------------- camera cổng vào/ra: nhận diện biển số
# 2 mô hình YOLOv8n tự huấn luyện (tools/train_plates.py): phát hiện biển số, phát hiện ký tự.
PLATE_MODEL_PATH = Path(os.getenv(
    "TLU_PLATE_MODEL", str(BASE_DIR / "runs" / "detect" / "bien_so_yolov8n" / "weights" / "best.pt")))
CHAR_MODEL_PATH = Path(os.getenv(
    "TLU_CHAR_MODEL", str(BASE_DIR / "runs" / "detect" / "ky_tu_yolov8n" / "weights" / "best.pt")))
PLATE_CONF = float(os.getenv("TLU_PLATE_CONF", "0.4"))
CHAR_CONF = float(os.getenv("TLU_CHAR_CONF", "0.35"))
PLATE_IMGSZ = int(os.getenv("TLU_PLATE_IMGSZ", "320"))
CHAR_IMGSZ = int(os.getenv("TLU_CHAR_IMGSZ", "256"))
# Camera cổng mô phỏng: khi không tải ảnh lên, lấy lần lượt các ảnh trong thư mục này.
GATE_DEMO_DIR = Path(os.getenv("TLU_GATE_DEMO_DIR", str(BASE_DIR / "data" / "demo_cong")))
GATE_NAME = os.getenv("TLU_GATE_NAME", "Cổng chính")

# ---------------------------------------------------------------- điều hướng tới chỗ trống
# Đồ thị đường đi của bãi trên khung hình camera (nút: điểm giao làn xe, cạnh: đoạn đường, hàng ô -> làn).
GUIDE_GRAPH_PATH = Path(os.getenv("TLU_GUIDE_GRAPH", str(BASE_DIR / "data" / "duong_di_pucpr.json")))
GUIDE_AREA_CODE = os.getenv("TLU_GUIDE_AREA", "PUCPR")  # khu vực mà cổng dẫn vào (không có thì lấy khu đầu tiên)
# Ô vừa gợi ý được giữ chỗ N phút để xe vào sau không bị gợi ý trùng ô.
GUIDE_HOLD_MINUTES = int(os.getenv("TLU_GUIDE_HOLD_MINUTES", "10"))
