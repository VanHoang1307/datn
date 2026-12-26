"""Gom toàn bộ sản phẩm đồ án vào một thư mục bàn giao, cạnh thư mục đồ án.

    BanGiao_DATN_NguyenVanHoang/
    ├── 00_DOC_TRUOC.txt          danh mục, cách dùng
    ├── 01_BaoCao/                báo cáo (docx, pdf), báo cáo kiểm thử, đề cương
    ├── 02_SlideBaoVe/            slide PDF, lời thuyết trình, liên kết slide trực tuyến
    ├── 03_VideoDemo/             video MP4, phụ đề, kịch bản
    ├── 04_HuongDan/              hướng dẫn chạy chương trình, hướng dẫn thực hiện và giải thích mã
    ├── 05_MaNguon/               TLU_Smart_Parking_MaNguon.zip (mã nguồn, mô hình, dữ liệu)
    └── 06_DuLieuHuanLuyen/       bộ dữ liệu PUCPR+ (YOLO) đã dùng huấn luyện và kết quả huấn luyện;
                                  BienSo/: kết quả huấn luyện 2 mô hình biển số, nguồn dữ liệu, danh sách ảnh

Không bao giờ đưa vào gói: data/admin_password.txt, data/secret_key.txt (mật khẩu, khoá bí mật).
Chạy lại khi tài liệu thay đổi:  python tools/gom_ban_giao.py
"""

import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent / "BanGiao_DATN_NguyenVanHoang"
ZIP_NAME = "TLU_Smart_Parking_MaNguon.zip"
SLIDE_URL = "https://claude.ai/artifact/JPHrhHQn8SWDTywXsYpZoa"
SECRETS = {"data/admin_password.txt", "data/secret_key.txt"}

COPIES = {
    "01_BaoCao": ["docs/BaoCao_DATN_NguyenVanHoang.docx", "docs/BaoCao_DATN_NguyenVanHoang.pdf",
                  "docs/BaoCaoKiemThu.md", "DeCuong_NguyenVanHoang_2251162015_64HTTT2_Thang10-12.docx",
                  "DeCuong_NguyenVanHoang_2251162015_64HTTT2_Thang10-12_SuaDoi.docx"],
    "02_SlideBaoVe": ["docs/Slide_BaoVe_TLU_Smart_Parking.pdf", "docs/LoiThoai_ThuyetTrinh.md"],
    "03_VideoDemo": ["docs/video/Demo_TLU_Smart_Parking.mp4", "docs/video/phu_de.srt", "docs/KichBanVideoDemo.md"],
    "04_HuongDan": ["docs/HuongDan_ChayChuongTrinh.docx", "docs/HuongDan_ChayChuongTrinh.pdf",
                    "docs/HuongDan_ThucHien_GiaiThichMa.docx", "docs/HuongDan_ThucHien_GiaiThichMa.pdf"],
}

# Dữ liệu huấn luyện: bản YOLO của PUCPR+ (đúng bộ đã dùng train) và thư mục kết quả huấn luyện.
TRAIN_DATASET = "datasets/PUCPR+_YOLO"
TRAIN_RUN = "runs/detect/pucpr_yolov8m"
PORTABLE_YAML = """# Bộ dữ liệu PUCPR+ dạng YOLO đã dùng để huấn luyện mô hình (tạo bằng prepare_pucpr_yolo.py).
# Không có dòng path: Ultralytics lấy thư mục chứa file này làm gốc, nên chép đi đâu cũng dùng được.
train: images/train
val: images/val
names:
  0: car
"""
DATA_README = """DỮ LIỆU ĐÃ DÙNG ĐỂ HUẤN LUYỆN MÔ HÌNH YOLOv8m
Cập nhật: {date}

PUCPR+_YOLO/
  Bộ dữ liệu PUCPR+ (công khai: ảnh bãi đỗ ô tô chụp từ camera cố định trên cao, 1280 x 720),
  đã chuyển nhãn sang định dạng YOLO (1 lớp: car) bằng prepare_pucpr_yolo.py, theo cách chia chính thức:
    images/train, labels/train   {train_images} ảnh, {train_boxes} hộp ô tô   (dùng để huấn luyện)
    images/val,   labels/val     {val_images} ảnh, {val_boxes} hộp ô tô    (kiểm tra; mô hình không học từ các ảnh này)
  Mỗi file nhãn .txt: một dòng cho một ô tô:  0 x_tâm y_tâm rộng cao  (chuẩn hoá 0..1 theo kích thước ảnh).
  data.yaml không ghi đường dẫn tuyệt đối, dùng được ở bất kỳ thư mục nào:
    yolo detect train model=yolov8m.pt data=PUCPR+_YOLO/data.yaml epochs=50 imgsz=640 batch=4 workers=0

KetQuaHuanLuyen/
  Thư mục kết quả Ultralytics của lần huấn luyện mô hình đang dùng trong hệ thống:
    weights/best.pt   trọng số tốt nhất (mô hình hệ thống dùng để nhận diện)
    args.yaml         tham số huấn luyện: yolov8m.pt (COCO), {epochs} epoch, ảnh {imgsz}, batch {batch}
    results.csv/.png  mất mát và chỉ số theo từng epoch
    *_curve.png, confusion_matrix*.png, val_batch*_pred.jpg   biểu đồ, ma trận nhầm lẫn, ảnh dự đoán mẫu
  Kết quả trên {val_images} ảnh kiểm tra: Precision {precision:.3f}, Recall {recall:.3f}, mAP@0.5 {map50:.3f}, mAP@0.5:0.95 {map:.3f}.

Chỉ dùng bộ dữ liệu này; không dùng dữ liệu hay nhãn sinh từ mô hình khác.
"""

# Mã nguồn: các thư mục, file được đưa vào file zip (tính từ thư mục đồ án).
ZIP_DIRS = [".vscode", "app", "web", "tools", "tests", "reports", "datasets/PUCPR+_YOLO",
            "datasets/datasets/PUCPR+_devkit", "runs/detect/pucpr_yolov8m",
            "docs/bao_cao", "docs/huong_dan", "docs/slides", "docs/so_do", "docs/hinh",
            "data/demo_cong", "runs/detect/bien_so_yolov8n", "runs/detect/ky_tu_yolov8n"]
ZIP_FILES = ["data/slots_pucpr.json", "data/duong_di_pucpr.json", "prepare_pucpr_yolo.py", "requirements.txt", "pytest.ini",
             "start_demo.bat", "start_demo.ps1", "README_Demo_TLU_Smart_Parking.md", "oto.jpg", ".gitignore",
             "docs/BaoCaoKiemThu.md", "docs/ERD.md", "docs/KichBanVideoDemo.md", "docs/LoiThoai_ThuyetTrinh.md"]
SKIP_PARTS = {"__pycache__", ".pytest_cache"}
SKIP_FILES = {"runs/detect/pucpr_yolov8m/weights/last.pt",   # trùng best.pt, không cần
              "runs/detect/bien_so_yolov8n/weights/last.pt", "runs/detect/ky_tu_yolov8n/weights/last.pt",
              "web/dashboard.html", "web/dashboard_v2.html"}   # bản giao diện thử nghiệm cũ, không dùng
STORED = {".jpg", ".jpeg", ".png", ".pt", ".pdf", ".mp4", ".zip", ".woff", ".woff2"}  # đã nén sẵn

README = """TÀI LIỆU BÀN GIAO ĐỒ ÁN TỐT NGHIỆP
Đề tài: Xây dựng hệ thống TLU Smart Parking
Sinh viên: Nguyễn Văn Hoàng - MSV 2251162015 - Lớp 64HTTT2
Giảng viên hướng dẫn: ThS. Nguyễn Văn Nam
Cập nhật: {date}

01_BaoCao
  BaoCao_DATN_NguyenVanHoang.docx / .pdf   Báo cáo đồ án
  BaoCaoKiemThu.md                         Báo cáo kiểm thử (kiểm thử tự động, kiểm thử chức năng)
  DeCuong_..._Thang10-12.docx              Đề cương đồ án (bản gốc)
  DeCuong_..._Thang10-12_SuaDoi.docx       Đề cương sửa đổi ngày 20/12/2026: bổ sung nhận dạng biển số,
                                           thu phí gửi xe, điều hướng tới chỗ trống vào phạm vi đề tài

02_SlideBaoVe
  Slide_BaoVe_TLU_Smart_Parking.pdf        Slide bảo vệ (28 trang)
  LoiThoai_ThuyetTrinh.md                  Lời thuyết trình cho từng slide (khoảng 20 phút)
  Slide_TrucTuyen.url                      Bản slide trực tuyến (mở bằng tài khoản Claude của bạn):
                                           {slide_url}

03_VideoDemo
  Demo_TLU_Smart_Parking.mp4               Video demo (khoảng 4 phút, không có tiếng)
  phu_de.srt                               Phụ đề tiếng Việt
  KichBanVideoDemo.md                      Kịch bản, lời thuyết minh gợi ý, cách quay lại

04_HuongDan
  HuongDan_ChayChuongTrinh.docx / .pdf     Cài đặt, chạy, sử dụng, xử lý sự cố
  HuongDan_ThucHien_GiaiThichMa.docx / .pdf  Quá trình làm đồ án, giải thích mã nguồn, hỏi đáp bảo vệ

06_DuLieuHuanLuyen
  PUCPR+_YOLO/                             Ảnh và nhãn đã dùng huấn luyện (train) và kiểm tra (val)
  KetQuaHuanLuyen/                         Trọng số best.pt, tham số, biểu đồ huấn luyện
  DOC_TRUOC.txt                            Mô tả chi tiết bộ dữ liệu
  BienSo/                                  Nhận dạng biển số (camera cổng vào/ra): kết quả huấn luyện
                                           2 mô hình YOLOv8n, danh sách ảnh đã dùng, nguồn tải dữ liệu

05_MaNguon
  {zip_name}  Mã nguồn đầy đủ để chạy hệ thống:
    app/, web/, tools/, tests/, mô hình đã huấn luyện (runs/.../best.pt: YOLOv8m phát hiện ô tô,
    2 mô hình YOLOv8n nhận dạng biển số), danh sách 315 ô đỗ, sơ đồ đường đi trong bãi dùng để điều
    hướng (data/duong_di_pucpr.json), ảnh camera cổng mẫu (data/demo_cong),
    bộ dữ liệu PUCPR+ (bản gốc và bản YOLO), kết quả đánh giá (reports/), nguồn báo cáo (docs/).
  Giải nén ra một thư mục rồi làm theo tài liệu 04_HuongDan/HuongDan_ChayChuongTrinh.
  Chạy bằng VS Code: mở thư mục đã giải nén (File → Open Folder), vào Run and Debug,
  chọn "TLU Smart Parking: chạy hệ thống" rồi nhấn F5 (chi tiết ở mục 3.2 của tài liệu trên).
  Không có trong file zip:
    - mật khẩu admin và khoá bí mật (tự sinh lại khi chạy lần đầu);
    - yolov8m.pt, yolov8n.pt (trọng số COCO gốc, Ultralytics tự tải khi cần huấn luyện lại);
    - bộ dữ liệu biển số gốc (khoảng 466 MB, đường dẫn tải trong 06_DuLieuHuanLuyen/BienSo/DOC_TRUOC.txt);
    - bộ dữ liệu CARPK (không dùng), thư mục media/ (ảnh kết quả tự sinh), môi trường Python.

Thư mục này được tạo bằng lệnh: python tools/gom_ban_giao.py (trong thư mục đồ án).
Sửa tài liệu trong thư mục đồ án rồi chạy lại lệnh đó để cập nhật thư mục này.
"""


def zip_members() -> list[Path]:
    files = [ROOT / f for f in ZIP_FILES]
    for d in ZIP_DIRS:
        files += sorted(p for p in (ROOT / d).rglob("*") if p.is_file())
    keep = []
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        if SKIP_PARTS & set(path.parts) or path.suffix == ".pyc" or rel in SKIP_FILES:
            continue
        if not path.is_file():
            raise FileNotFoundError(f"Thiếu file: {rel}")
        keep.append(path)
    leaked = {p.relative_to(ROOT).as_posix() for p in keep} & SECRETS
    assert not leaked, f"Không được đưa file bí mật vào gói: {leaked}"
    return keep


def copy_training_data() -> None:
    target = DEST / "06_DuLieuHuanLuyen"
    data = target / "PUCPR+_YOLO"
    counts = {}
    for split in ("train", "val"):
        for kind in ("images", "labels"):
            shutil.copytree(ROOT / TRAIN_DATASET / kind / split, data / kind / split, dirs_exist_ok=True)
        labels = list((ROOT / TRAIN_DATASET / "labels" / split).glob("*.txt"))
        counts[f"{split}_images"] = len(list((ROOT / TRAIN_DATASET / "images" / split).glob("*.jpg")))
        counts[f"{split}_boxes"] = sum(sum(1 for line in f.read_text(encoding="utf-8").splitlines() if line.strip())
                                       for f in labels)
    (data / "data.yaml").write_text(PORTABLE_YAML, encoding="utf-8")
    run = target / "KetQuaHuanLuyen"
    for path in (ROOT / TRAIN_RUN).rglob("*"):
        rel = path.relative_to(ROOT).as_posix()
        if path.is_file() and rel not in SKIP_FILES:
            (run / path.relative_to(ROOT / TRAIN_RUN)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, run / path.relative_to(ROOT / TRAIN_RUN))
    args = dict(line.split(": ", 1) for line in (ROOT / TRAIN_RUN / "args.yaml").read_text(encoding="utf-8")
                .splitlines() if ": " in line)
    metrics = json.loads((ROOT / "reports" / "model_metrics.json").read_text(encoding="utf-8"))
    (target / "DOC_TRUOC.txt").write_text(DATA_README.format(
        date=datetime.now().strftime("%d/%m/%Y"), epochs=args["epochs"], imgsz=args["imgsz"], batch=args["batch"],
        precision=metrics["precision"], recall=metrics["recall"], map50=metrics["mAP50"], map=metrics["mAP50_95"],
        **counts), encoding="utf-8-sig")
    print(f"06_DuLieuHuanLuyen: train {counts['train_images']} ảnh / {counts['train_boxes']} xe, "
          f"val {counts['val_images']} ảnh / {counts['val_boxes']} xe, kèm kết quả huấn luyện")


PLATE_RUNS = {"runs/detect/bien_so_yolov8n": "KetQuaHuanLuyen_PhatHienBienSo",
              "runs/detect/ky_tu_yolov8n": "KetQuaHuanLuyen_DocKyTu"}
PLATE_DATA = Path(r"D:\datn_data\bien_so")  # nơi giải nén bộ dữ liệu biển số khi huấn luyện
PLATE_README = """NHẬN DIỆN BIỂN SỐ XE (CAMERA CỔNG VÀO/RA) - DỮ LIỆU VÀ KẾT QUẢ HUẤN LUYỆN
Cập nhật: {date}

Hai mô hình YOLOv8n tự huấn luyện (tools/train_plates.py), khởi đầu từ yolov8n.pt (COCO, Ultralytics):
  1. Phát hiện vùng biển số trên ảnh xe   -> runs/detect/bien_so_yolov8n/weights/best.pt
  2. Phát hiện từng ký tự trên biển số    -> runs/detect/ky_tu_yolov8n/weights/best.pt
     30 lớp: 1-9, A B C D E F G H K L M N P S T U V X Y Z, 0
Chuỗi ký tự được ghép theo dòng (biển 1 dòng / 2 dòng) và sửa nhầm chữ-số theo vị trí (app/plate_text.py).

Nguồn dữ liệu (dạng YOLO, biển số Việt Nam): repo github.com/trungdinh22/License-Plate-Recognition
  LP_detection.zip (334 MB): 6.607 ảnh train, 1.652 ảnh val, 1 lớp (biển số)
    https://drive.google.com/file/d/1xchPXf7a1r466ngow_W_9bittRqQEf_T/view
  OCR.zip (132 MB): 3.066 ảnh train, 767 ảnh val, 30 lớp ký tự
    https://drive.google.com/file/d/1bPux9J0e1mz-_Jssx4XX1-wPGamaS8mI/view
  Repo không ghi giấy phép: chỉ dùng cho học tập, ghi nguồn trong báo cáo.
  Bộ dữ liệu gốc không chép vào đây (466 MB); tải lại theo đường dẫn trên, giải nén vào
  D:\\datn_data\\bien_so (hoặc đặt biến môi trường TLU_PLATE_DATA) rồi chạy tools/train_plates.py.

Huấn luyện trên CPU nên dùng một phần dữ liệu (danh sách tên ảnh trong các file DanhSachAnh_*.txt):
{subsets}
{metrics}
Thư mục:
  KetQuaHuanLuyen_PhatHienBienSo/   trọng số best.pt, args.yaml, results.csv, biểu đồ
  KetQuaHuanLuyen_DocKyTu/          như trên, cho mô hình ký tự
"""


def copy_plate_training(target: Path) -> None:
    plate_dir = target / "BienSo"
    for run, name in PLATE_RUNS.items():
        if not (ROOT / run).is_dir():
            print(f"Bỏ qua {run}: chưa huấn luyện")
            continue
        for path in (ROOT / run).rglob("*"):
            rel = path.relative_to(ROOT).as_posix()
            if path.is_file() and rel not in SKIP_FILES:
                (plate_dir / name / path.relative_to(ROOT / run)).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, plate_dir / name / path.relative_to(ROOT / run))
    subsets = []
    for folder in ("LP_detection", "OCR"):
        for split in ("train", "val"):
            lst = PLATE_DATA / folder / f"{split}_tlu.txt"
            if lst.is_file():
                names = [Path(x).name for x in lst.read_text(encoding="utf-8").split()]
                (plate_dir / f"DanhSachAnh_{folder}_{split}.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
                subsets.append(f"  {folder} {split}: {len(names)} ảnh")
    report = ROOT / "reports" / "plate_evaluation.json"
    metrics = ""
    if report.is_file():
        r = json.loads(report.read_text(encoding="utf-8"))
        d, c, crop, car = r["plate_detector"], r["char_detector"], r["plate_reading_on_crops"], r["end_to_end"]["car"]
        metrics = (f"\nKết quả đánh giá (tools/evaluate_plates.py, reports/plate_evaluation.json):\n"
                   f"  Phát hiện biển số: P {d['precision']:.3f}, R {d['recall']:.3f}, mAP50 {d['mAP50']:.3f}, "
                   f"mAP50-95 {d['mAP50_95']:.3f} ({d['dataset']})\n"
                   f"  Đọc ký tự: mAP50 {c['mAP50']:.3f}; đúng cả chuỗi {crop['exact_match']:.1%} "
                   f"trên {crop['images']} ảnh biển số đã cắt\n"
                   f"  Toàn luồng ảnh cổng -> biển số (ô tô, {car['images']} ảnh chưa học): đúng cả chuỗi "
                   f"{car['exact_match']:.1%}\n")
    plate_dir.mkdir(parents=True, exist_ok=True)
    (plate_dir / "DOC_TRUOC.txt").write_text(PLATE_README.format(
        date=datetime.now().strftime("%d/%m/%Y"), subsets="\n".join(subsets) or "  (không tìm thấy danh sách)",
        metrics=metrics), encoding="utf-8-sig")
    print(f"06_DuLieuHuanLuyen/BienSo: kết quả huấn luyện 2 mô hình biển số, {len(subsets)} danh sách ảnh")


def main() -> None:
    DEST.mkdir(exist_ok=True)
    locked = []
    for folder, items in COPIES.items():
        (DEST / folder).mkdir(exist_ok=True)
        for item in items:
            try:
                shutil.copy2(ROOT / item, DEST / folder / Path(item).name)
            except PermissionError:
                locked.append(f"{folder}/{Path(item).name}")
                continue
            print(f"{folder}/{Path(item).name}")
    (DEST / "02_SlideBaoVe" / "Slide_TrucTuyen.url").write_text(
        f"[InternetShortcut]\r\nURL={SLIDE_URL}\r\n", encoding="ascii")

    (DEST / "05_MaNguon").mkdir(exist_ok=True)
    target = DEST / "05_MaNguon" / ZIP_NAME
    members = zip_members()
    with zipfile.ZipFile(target, "w") as z:
        for path in members:
            method = zipfile.ZIP_STORED if path.suffix.lower() in STORED else zipfile.ZIP_DEFLATED
            z.write(path, "TLU_Smart_Parking/" + path.relative_to(ROOT).as_posix(), compress_type=method)
    print(f"05_MaNguon/{ZIP_NAME}: {len(members)} file, {target.stat().st_size / 2**20:.0f} MB")
    copy_training_data()
    copy_plate_training(DEST / "06_DuLieuHuanLuyen")

    (DEST / "00_DOC_TRUOC.txt").write_text(
        README.format(date=datetime.now().strftime("%d/%m/%Y"), slide_url=SLIDE_URL, zip_name=ZIP_NAME),
        encoding="utf-8-sig")
    print(f"Đã gom vào {DEST}")
    if locked:
        raise SystemExit("CÒN BẢN CŨ vì đang mở trong chương trình khác (Word, trình đọc PDF...): " + ", ".join(locked)
                         + ". Hãy đóng các file đó rồi chạy lại.")


if __name__ == "__main__":
    main()
