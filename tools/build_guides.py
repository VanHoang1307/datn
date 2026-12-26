"""Dựng các tài liệu hướng dẫn (.docx và .pdf) từ docs/huong_dan/*.md.

Dùng lại bộ dựng Word của tools/build_report.py (cùng cú pháp markdown, cùng định dạng trình bày),
chỉ đổi trang bìa, thư mục nguồn và tên file kết quả.

Chạy:  python tools/build_guides.py [--no-word] [tên file .md ...]   (không ghi tên: dựng tất cả)
Kết quả: docs/HuongDan_ChayChuongTrinh.docx/.pdf, docs/HuongDan_ThucHien_GiaiThichMa.docx/.pdf,
         docs/GiaiThich_MoHinh_NghiepVu_ThuatToan.docx/.pdf, docs/GiaiThich_ThuatToan_YOLOv8_DeHieu.docx/.pdf
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_report as br  # noqa: E402

GUIDE_DIR = br.ROOT / "docs" / "huong_dan"
OUT_DIR = br.ROOT / "docs"

GUIDES = [
    {
        "src": "HuongDan_ChayChuongTrinh.md",
        "out": "HuongDan_ChayChuongTrinh.docx",
        "title": "HƯỚNG DẪN CÀI ĐẶT\nVÀ CHẠY CHƯƠNG TRÌNH",
        "doc_title": "Hướng dẫn cài đặt và chạy chương trình TLU Smart Parking",
        "chapter_new_page": False,  # tài liệu ngắn: mục lớn không cần sang trang mới
    },
    {
        "src": "HuongDan_ThucHien_GiaiThichMa.md",
        "out": "HuongDan_ThucHien_GiaiThichMa.docx",
        "title": "HƯỚNG DẪN THỰC HIỆN ĐỒ ÁN\nVÀ GIẢI THÍCH MÃ NGUỒN",
        "doc_title": "Hướng dẫn thực hiện đồ án và giải thích mã nguồn TLU Smart Parking",
        "chapter_new_page": True,
    },
    {
        "src": "GiaiThich_MoHinh_NghiepVu_ThuatToan.md",
        "out": "GiaiThich_MoHinh_NghiepVu_ThuatToan.docx",
        "title": "GIẢI THÍCH MÔ HÌNH, NGHIỆP VỤ\nVÀ THUẬT TOÁN",
        "doc_title": "Giải thích mô hình, nghiệp vụ và thuật toán TLU Smart Parking",
        "chapter_new_page": True,
    },
    {
        # Hình lấy từ docs/minh_hoa_yolo/img, do tools/make_yolo_explainer.py vẽ.
        "src": "GiaiThich_ThuatToan_YOLOv8_DeHieu.md",
        "out": "GiaiThich_ThuatToan_YOLOv8_DeHieu.docx",
        "title": "GIẢI THÍCH DỄ HIỂU\nTHUẬT TOÁN YOLOv8 TRONG ĐỒ ÁN",
        "doc_title": "Giải thích dễ hiểu thuật toán YOLOv8 trong TLU Smart Parking",
        "chapter_new_page": True,
    },
]

# Kiểu "Heading1" của báo cáo: sang trang mới, căn giữa. Bản không sang trang: căn trái, cách trên.
H1_REPORT = ('<w:pageBreakBefore/><w:spacing w:before="0" w:after="360" w:line="312" w:lineRule="auto"/>'
             '<w:jc w:val="center"/>')
H1_INLINE = '<w:spacing w:before="480" w:after="200" w:line="312" w:lineRule="auto"/>'

# Giữ bản gốc của báo cáo: mỗi tài liệu dựng từ bản gốc, không chồng lên tài liệu dựng trước.
STYLES_REPORT, CORE_REPORT, COVER_REPORT = br.STYLES, br.CORE, dict(br.COVER_INFO)


def build(guide: dict, run_word: bool) -> None:
    br.SRC_DIR = GUIDE_DIR  # đường dẫn ảnh trong markdown tính từ thư mục này
    br.COVER_INFO = {
        **COVER_REPORT,
        "kind": "TÀI LIỆU KÈM THEO ĐỒ ÁN TỐT NGHIỆP",
        "title": guide["title"],
        "rows": [("Hệ thống", "TLU Smart Parking"), *COVER_REPORT["rows"]],
    }
    assert H1_REPORT in STYLES_REPORT, "Kiểu Heading1 trong build_report.py đã đổi"
    br.STYLES = STYLES_REPORT if guide["chapter_new_page"] else STYLES_REPORT.replace(H1_REPORT, H1_INLINE)
    br.CORE = CORE_REPORT.replace("Đồ án tốt nghiệp - Xây dựng hệ thống TLU Smart Parking", guide["doc_title"])

    builder = br.Builder()
    builder.build((GUIDE_DIR / guide["src"]).read_text(encoding="utf-8"))
    out = OUT_DIR / guide["out"]
    builder.save(out)
    print(f"Đã ghi {out.relative_to(br.ROOT)} ({out.stat().st_size // 1024} KB, {builder.pic_id} ảnh)")
    for warning in builder.warnings:
        print("CẢNH BÁO:", warning)
    if run_word:
        br.word_finish(out)


if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for item in GUIDES:
        if not only or item["src"] in only:
            build(item, "--no-word" not in sys.argv)
