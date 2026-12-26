"""Dựng báo cáo đồ án (.docx) từ các file docs/bao_cao/NN_*.md (ghép theo thứ tự tên).

Markdown được hỗ trợ (đủ cho báo cáo):
  # / ## / ### / ####     tiêu đề cấp 1-4 (cấp 1 sang trang mới; cấp 1-3 vào mục lục)
  đoạn văn, **đậm**, *nghiêng*, `mã`
  - mục danh sách (thụt 2 dấu cách cho cấp 2); "1. " danh sách số
  ![Hình 2.1. Chú thích](đường/dẫn.png){w=14}        ảnh + chú thích (w: rộng, cm)
  Table: Bảng 2.1. Chú thích {w=20,30,50}            bảng (dòng sau là bảng dạng | a | b |)
  $$ công thức | (1.1)                               công thức căn giữa, số ở lề phải
  ```  ...  ```                                      khối mã
  [12] Tài liệu ...                                   mục tài liệu tham khảo
  [[COVER]] [[TOC]] [[LIST_FIGURES]] [[LIST_TABLES]] [[MAIN]] [[PAGEBREAK]] [[SIGN]]

Sau khi dựng, script gọi Microsoft Word (nếu có) để cập nhật mục lục và xuất PDF kiểm tra.
Chạy:  python tools/build_report.py [--no-word]
"""

import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "docs" / "bao_cao"
OUT = ROOT / "docs" / "BaoCao_DATN_NguyenVanHoang.docx"
LOGO = ROOT / "docs" / "bao_cao" / "logo_tlu.png"

TEXT_W_CM = 16.0          # A4 21 cm - lề trái 3 cm - lề phải 2 cm
TWIP = 567                # twip / cm
EMU = 360000              # EMU / cm
FONT = "Times New Roman"

COVER_INFO = {
    "school": "TRƯỜNG ĐẠI HỌC THỦY LỢI",
    "faculty": "KHOA CÔNG NGHỆ THÔNG TIN",
    "kind": "ĐỒ ÁN TỐT NGHIỆP",
    "title": "XÂY DỰNG HỆ THỐNG\nTLU SMART PARKING",
    "rows": [("Giảng viên hướng dẫn", "ThS. Nguyễn Văn Nam"), ("Sinh viên thực hiện", "Nguyễn Văn Hoàng"),
             ("Mã sinh viên", "2251162015"), ("Lớp", "64HTTT2")],
    "place": "HÀ NỘI, 12/2026",
}

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')


# ---------------------------------------------------------------- chữ & đoạn
INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\*[^*\s][^*]*?\*)")


def run(text: str, bold=False, italic=False, code=False, size=None, color=None, caps=False) -> str:
    props = []
    if code:
        props.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>')
    if bold:
        props.append("<w:b/><w:bCs/>")
    if italic:
        props.append("<w:i/><w:iCs/>")
    if caps:
        props.append("<w:caps/>")
    if color:
        props.append(f'<w:color w:val="{color}"/>')
    if size or code:
        sz = int((size or 11.5) * 2)
        props.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')
    rpr = f"<w:rPr>{''.join(props)}</w:rPr>" if props else ""
    parts = text.split("\t")
    out = []
    for i, part in enumerate(parts):
        if i:
            out.append(f"<w:r>{rpr}<w:tab/></w:r>")
        if part:
            out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def inline(text: str, **base) -> str:
    out = []
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            out.append(inline(tok[2:-2], **{**base, "bold": True}))
        elif tok.startswith("`") and tok.endswith("`"):
            out.append(run(tok[1:-1], code=True, **{k: v for k, v in base.items() if k != "size"}))
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            out.append(inline(tok[1:-1], **{**base, "italic": True}))
        else:
            out.append(run(tok, **base))
    return "".join(out)


def para(content: str, style: str | None = None, align: str | None = None, extra_ppr: str = "") -> str:
    ppr = ""
    if style:
        ppr += f'<w:pStyle w:val="{style}"/>'
    ppr += extra_ppr
    if align:
        ppr += f'<w:jc w:val="{align}"/>'
    return f"<w:p><w:pPr>{ppr}</w:pPr>{content}</w:p>"


def field(instr: str, placeholder: str) -> str:
    return ('<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r><w:instrText xml:space="preserve"> {escape(instr)} </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            f'{run(placeholder, italic=True)}<w:r><w:fldChar w:fldCharType="end"/></w:r>')


# ---------------------------------------------------------------- tài liệu
class Builder:
    def __init__(self):
        self.body: list[str] = []
        self.media: list[tuple[str, bytes]] = []
        self.rels: list[tuple[str, str, str]] = []
        self.pic_id = 0
        self.warnings: list[str] = []

    def rel(self, kind: str, target: str) -> str:
        rid = f"rId{len(self.rels) + 10}"
        self.rels.append((rid, kind, target))
        return rid

    # ảnh: nén ảnh chụp màn hình/ảnh chụp sang JPEG để file Word nhẹ
    def image(self, path: Path, width_cm: float) -> str:
        im = Image.open(path)
        photo = path.suffix.lower() in (".jpg", ".jpeg") or "giao_dien" in path.parts
        if im.width > 2200:
            im = im.resize((2200, round(im.height * 2200 / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        if photo:
            im.convert("RGB").save(buf, "JPEG", quality=88, optimize=True)
            ext = "jpeg"
        else:
            im.save(buf, "PNG", optimize=True)
            ext = "png"
        self.pic_id += 1
        name = f"image{self.pic_id}.{ext}"
        self.media.append((name, buf.getvalue()))
        rid = self.rel("http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
                       f"media/{name}")
        cx = int(width_cm * EMU)
        cy = int(cx * im.height / im.width)
        n = self.pic_id
        return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
                f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="Hình {n}"/>'
                '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
                '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
                '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
                '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')

    def figure(self, caption: str, src: str, width_cm: float | None):
        path = (SRC_DIR / src).resolve()
        if not path.is_file():
            self.warnings.append(f"Thiếu ảnh: {src}")
            self.body.append(para(run(f"[THIẾU ẢNH {src}]", bold=True, color="C00000"), "Body"))
            return
        im = Image.open(path)
        if width_cm is None:
            width_cm = TEXT_W_CM if im.width >= im.height else min(TEXT_W_CM, 11)
        width_cm = min(width_cm, TEXT_W_CM)
        self.body.append(para(self.image(path, width_cm), "HinhAnh"))
        self.body.append(para(inline(caption), "Hinh"))

    def table(self, caption: str, widths: list[float] | None, rows: list[list[str]], header=True):
        ncol = max(len(r) for r in rows)
        rows = [r + [""] * (ncol - len(r)) for r in rows]
        if not widths or len(widths) != ncol:
            if widths:
                self.warnings.append(f"Sai số cột w= ở bảng: {caption}")
            lengths = [max(len(re.sub(r"[*`]", "", r[c])) for r in rows) for c in range(ncol)]
            widths = [max(4, min(L, 60)) ** 0.8 for L in lengths]
        total = sum(widths)
        tw = [int(TEXT_W_CM * TWIP * w / total) for w in widths]
        if caption:
            self.body.append(para(inline(caption), "Bang"))
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in tw)
        border = '<w:{0} w:val="single" w:sz="4" w:space="0" w:color="7F7F7F"/>'
        borders = "".join(border.format(b) for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
        xml = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(tw)}" w:type="dxa"/><w:jc w:val="center"/>'
               f'<w:tblBorders>{borders}</w:tblBorders><w:tblLayout w:type="fixed"/>'
               '<w:tblCellMar><w:top w:w="28" w:type="dxa"/><w:left w:w="85" w:type="dxa"/>'
               '<w:bottom w:w="28" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar>'
               f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>']
        numeric = re.compile(r"^[\s\d.,%×/±+−\-–<>≥≤()]*(ms|s|giờ|GB|MB|fps|xe|ảnh|ô)?[\s\d.,%()]*$")
        keep_together = len(rows) <= 12  # bảng ngắn: không để bị tách sang trang sau
        for i, row in enumerate(rows):
            is_head = header and i == 0
            keep = "<w:keepNext/>" if keep_together and i < len(rows) - 1 else ""
            trpr = "<w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if is_head else "") + "</w:trPr>"
            cells = []
            for c, (text, w) in enumerate(zip(row, tw)):
                shade = '<w:shd w:val="clear" w:color="auto" w:fill="DCE6F1"/>' if is_head else ""
                tcpr = f'<w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shade}<w:vAlign w:val="center"/></w:tcPr>'
                plain = re.sub(r"[*`]", "", text).strip()
                align = "center" if is_head or (plain and len(plain) <= 14 and numeric.match(plain)) else "left"
                paras = "".join(para(inline(line.strip(), bold=is_head) if line.strip() else "", "BangNoiDung", align, keep)
                                for line in text.split("<br>"))
                cells.append(f"<w:tc>{tcpr}{paras}</w:tc>")
            xml.append(f"<w:tr>{trpr}{''.join(cells)}</w:tr>")
        xml.append("</w:tbl>")
        self.body.append("".join(xml))
        self.body.append(para("", "SauBang"))

    def cover(self):
        b = self.body
        c = COVER_INFO
        b.append(para(run(c["school"], bold=True, size=14), "BiaDong", "center"))
        b.append(para(run(c["faculty"], bold=True, size=14), "BiaDong", "center"))
        b.append(para(run("———————", size=12), "BiaDong", "center"))
        if LOGO.is_file():
            b.append(para(self.image(LOGO, 3.6), "BiaDong", "center",
                          '<w:spacing w:before="600" w:after="600"/>'))
        b.append(para(run(c["kind"], bold=True, size=20), "BiaDong", "center",
                      '<w:spacing w:before="240" w:after="480"/>'))
        title = '<w:r><w:br/></w:r>'.join(run(t, bold=True, size=24, color="1F3864") for t in c["title"].split("\n"))
        b.append(para(title, "BiaDong", "center",
                      '<w:spacing w:before="240" w:after="1200"/>'))
        for label, value in c["rows"]:
            b.append(para(run(f"{label}:\t", size=14) + run(value, bold=True, size=14), "BiaThongTin"))
        b.append(para(run(c["place"], bold=True, size=13), "BiaDong", "center",
                      '<w:spacing w:before="1800"/>'))
        self.section_break(cover=True)

    def section_break(self, cover=False):
        if cover:
            sect = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                    '<w:pgMar w:top="1418" w:right="1134" w:bottom="1418" w:left="1701" w:header="567" '
                    'w:footer="567" w:gutter="0"/>'
                    '<w:pgBorders w:offsetFrom="page">'
                    + "".join(f'<w:{s} w:val="thinThickSmallGap" w:sz="24" w:space="24" w:color="1F3864"/>'
                              for s in ("top", "left", "bottom", "right"))
                    + '</w:pgBorders><w:vAlign w:val="top"/></w:sectPr>')
        else:
            sect = self.sect_pr("lowerRoman")
        self.body.append(f"<w:p><w:pPr>{sect}</w:pPr></w:p>")

    def sect_pr(self, fmt: str) -> str:
        rid = self.footer_rid
        return (f'<w:sectPr><w:footerReference w:type="default" r:id="{rid}"/>'
                '<w:pgSz w:w="11906" w:h="16838"/>'
                '<w:pgMar w:top="1418" w:right="1134" w:bottom="1418" w:left="1701" w:header="567" '
                f'w:footer="567" w:gutter="0"/><w:pgNumType w:fmt="{fmt}" w:start="1"/></w:sectPr>')

    def toc(self, title: str, instr: str):
        self.body.append(para(run(title, bold=True, size=14), "TieuDeKhac"))
        self.body.append(para(field(instr, "Mở bằng Word và cập nhật trường (F9) để hiện danh sách."), "Body"))

    # ------------------------------------------------------------ đọc markdown
    def build(self, text: str):
        self.footer_rid = self.rel(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer", "footer1.xml")
        lines = text.splitlines()
        i = 0
        buf: list[str] = []

        def flush():
            if buf:
                self.body.append(para(inline(" ".join(s.strip() for s in buf)), "Body"))
                buf.clear()

        while i < len(lines):
            line = lines[i]
            s = line.strip()
            if s.startswith("<!--"):
                while "-->" not in lines[i]:
                    i += 1
                i += 1
                continue
            if not s:
                flush()
            elif s == "[[COVER]]":
                flush(); self.cover()
            elif s == "[[TOC]]":
                flush(); self.toc("MỤC LỤC", 'TOC \\o "1-3" \\h \\z \\u')
            elif s == "[[LIST_FIGURES]]":
                flush(); self.toc("DANH MỤC HÌNH VẼ", 'TOC \\h \\z \\t "Hinh,9"')
            elif s == "[[LIST_TABLES]]":
                flush(); self.toc("DANH MỤC BẢNG BIỂU", 'TOC \\h \\z \\t "Bang,8"')
            elif s == "[[MAIN]]":
                flush(); self.body.append(f"<w:p><w:pPr>{self.sect_pr('lowerRoman')}</w:pPr></w:p>")
            elif s == "[[PAGEBREAK]]":
                flush(); self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
            elif s == "[[SIGN]]":
                flush()
                for t, kw in [("Hà Nội, ngày ...... tháng 12 năm 2026", {"italic": True}),
                              ("Sinh viên thực hiện", {"bold": True}), ("(Ký và ghi rõ họ tên)", {"italic": True}),
                              ("", {}), ("", {}), ("Nguyễn Văn Hoàng", {"bold": True})]:
                    self.body.append(para(run(t, **kw) if t else "", "ChuKy"))
            elif m := re.match(r"^(#{1,4})\s+(.*)$", s):
                flush()
                level = len(m.group(1))
                self.body.append(para(inline(m.group(2)), f"Heading{level}"))
            elif m := re.match(r"^!\[(.*)\]\((.*?)\)(\{w=([\d.]+)\})?$", s):
                flush(); self.figure(m.group(1), m.group(2), float(m.group(4)) if m.group(4) else None)
            elif s.startswith("Table:"):
                flush()
                cap = s[6:].strip()
                widths, header = None, True
                if mw := re.search(r"\{([^}]*)\}\s*$", cap):
                    opts = mw.group(1)
                    cap = cap[:mw.start()].strip()
                    if wm := re.search(r"w=([\d.,]+)", opts):
                        widths = [float(x) for x in wm.group(1).split(",")]
                    header = "nohead" not in opts
                i += 1
                rows = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                    if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                        rows.append(cells)
                    i += 1
                self.table(cap, widths, rows, header)
                continue
            elif s.startswith("$$"):
                flush()
                body, _, num = s[2:].rpartition("|")  # số công thức sau dấu | cuối (công thức có thể chứa |x|)
                self.body.append(para(run("\t") + inline(body.strip(), italic=True) + run("\t" + num.strip()),
                                      "CongThuc"))
            elif s.startswith("```"):
                flush()
                i += 1
                block = []
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    block.append(lines[i].rstrip() or " ")
                    i += 1
                for k, code_line in enumerate(block):
                    keep = "<w:keepNext/>" if k < len(block) - 1 and len(block) <= 40 else ""
                    self.body.append(para(run(code_line, code=True, size=10), "Ma", extra_ppr=keep))
                self.body.append(para("", "SauBang"))
            elif m := re.match(r"^(\s*)[-•]\s+(.*)$", line):
                flush()
                level = 1 if len(m.group(1)) >= 2 else 0
                self.body.append(para(inline(m.group(2)), "DanhSach",
                                      extra_ppr=f'<w:numPr><w:ilvl w:val="{level}"/><w:numId w:val="1"/></w:numPr>'))
            elif m := re.match(r"^\[(\d+)\]\s+(.*)$", s):
                flush()
                self.body.append(para(run(f"[{m.group(1)}]\t") + inline(m.group(2)), "TaiLieu"))
            elif m := re.match(r"^(\d+)\.\s+(.*)$", s):
                flush()
                self.body.append(para(run(f"{m.group(1)}.\t") + inline(m.group(2)), "DanhSachSo"))
            else:
                buf.append(s)
            i += 1
        flush()

    # ------------------------------------------------------------ đóng gói
    def save(self, path: Path):
        body = "".join(self.body)
        final_sect = self.sect_pr("decimal")
        document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>'
                    f"{body}{final_sect}</w:body></w:document>")
        rels = "".join(f'<Relationship Id="{rid}" Type="{t}" Target="{target}"/>' for rid, t, target in self.rels)
        rels += ('<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                 '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
                 '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>')
        files = {
            "[Content_Types].xml": CONTENT_TYPES,
            "_rels/.rels": ROOT_RELS,
            "docProps/core.xml": CORE,
            "word/document.xml": document,
            "word/_rels/document.xml.rels": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>',
            "word/styles.xml": STYLES,
            "word/numbering.xml": NUMBERING,
            "word/settings.xml": SETTINGS,
            "word/footer1.xml": FOOTER,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in files.items():
                z.writestr(name, data)
            for name, data in self.media:
                z.writestr(f"word/media/{name}", data)


# ---------------------------------------------------------------- phần cố định
CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Default Extension="jpeg" ContentType="image/jpeg"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
</Types>"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
</Relationships>"""

CORE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>Đồ án tốt nghiệp - Xây dựng hệ thống TLU Smart Parking</dc:title>
<dc:creator>Nguyễn Văn Hoàng</dc:creator><dc:language>vi-VN</dc:language>
</cp:coreProperties>"""

SETTINGS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:defaultTabStop w:val="567"/><w:characterSpacingControl w:val="doNotCompress"/>
<w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>
<w:themeFontLang w:val="vi-VN"/>
</w:settings>"""

FOOTER = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr {NS}><w:p><w:pPr><w:jc w:val="center"/></w:pPr>
<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>
<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>
</w:p></w:ftr>"""

NUMBERING = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>
<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="-"/><w:lvlJc w:val="left"/>
<w:pPr><w:tabs><w:tab w:val="num" w:pos="851"/></w:tabs><w:ind w:left="851" w:hanging="284"/></w:pPr>
<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/></w:rPr></w:lvl>
<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="+"/><w:lvlJc w:val="left"/>
<w:pPr><w:tabs><w:tab w:val="num" w:pos="1418"/></w:tabs><w:ind w:left="1418" w:hanging="284"/></w:pPr>
<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/></w:rPr></w:lvl>
</w:abstractNum>
<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>
</w:numbering>"""


def _style(sid, name, ppr="", rpr="", based="Normal", kind="paragraph", extra=""):
    return (f'<w:style w:type="{kind}" w:customStyle="1" w:styleId="{sid}"><w:name w:val="{name}"/>'
            f'<w:basedOn w:val="{based}"/><w:qFormat/>{extra}<w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')


def _toc(level, ppr, rpr=""):
    return (f'<w:style w:type="paragraph" w:styleId="TOC{level}"><w:name w:val="toc {level}"/>'
            '<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:uiPriority w:val="39"/><w:unhideWhenUsed/>'
            f'<w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9061"/></w:tabs>{ppr}</w:pPr>'
            f'<w:rPr>{rpr}</w:rPr></w:style>')


STYLES = ("""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
<w:sz w:val="26"/><w:szCs w:val="26"/><w:lang w:val="vi-VN" w:eastAsia="en-US" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Body"/><w:qFormat/>
<w:pPr><w:keepNext/><w:keepLines/><w:pageBreakBefore/><w:spacing w:before="0" w:after="360" w:line="312" w:lineRule="auto"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/></w:pPr>
<w:rPr><w:b/><w:bCs/><w:caps/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Body"/><w:qFormat/>
<w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="120" w:line="312" w:lineRule="auto"/><w:outlineLvl w:val="1"/></w:pPr>
<w:rPr><w:b/><w:bCs/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Body"/><w:qFormat/>
<w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="180" w:after="100" w:line="312" w:lineRule="auto"/><w:outlineLvl w:val="2"/></w:pPr>
<w:rPr><w:b/><w:bCs/><w:i/><w:iCs/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading4"><w:name w:val="heading 4"/><w:basedOn w:val="Normal"/><w:next w:val="Body"/><w:qFormat/>
<w:pPr><w:keepNext/><w:spacing w:before="120" w:after="80" w:line="312" w:lineRule="auto"/><w:outlineLvl w:val="3"/></w:pPr>
<w:rPr><w:i/><w:iCs/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr></w:style>
"""
    + _style("Body", "Văn bản", '<w:spacing w:before="0" w:after="120" w:line="312" w:lineRule="auto"/><w:ind w:firstLine="567"/><w:jc w:val="both"/>')
    + _style("DanhSach", "Danh sách", '<w:spacing w:before="0" w:after="80" w:line="312" w:lineRule="auto"/><w:jc w:val="both"/>')
    + _style("DanhSachSo", "Danh sách số", '<w:tabs><w:tab w:val="left" w:pos="964"/></w:tabs><w:spacing w:before="0" w:after="80" w:line="312" w:lineRule="auto"/><w:ind w:left="964" w:hanging="397"/><w:jc w:val="both"/>')
    + _style("TaiLieu", "Tài liệu tham khảo", '<w:tabs><w:tab w:val="left" w:pos="567"/></w:tabs><w:spacing w:before="0" w:after="100" w:line="300" w:lineRule="auto"/><w:ind w:left="567" w:hanging="567"/><w:jc w:val="left"/>')
    + _style("HinhAnh", "Ảnh", '<w:keepNext/><w:spacing w:before="120" w:after="60"/><w:jc w:val="center"/>')
    + _style("Hinh", "Hinh", '<w:spacing w:before="0" w:after="200" w:line="276" w:lineRule="auto"/><w:jc w:val="center"/>', '<w:i/><w:iCs/><w:sz w:val="24"/><w:szCs w:val="24"/>')
    + _style("Bang", "Bang", '<w:keepNext/><w:spacing w:before="160" w:after="80" w:line="276" w:lineRule="auto"/><w:jc w:val="center"/>', '<w:i/><w:iCs/><w:sz w:val="24"/><w:szCs w:val="24"/>')
    + _style("BangNoiDung", "Nội dung bảng", '<w:spacing w:before="20" w:after="20" w:line="252" w:lineRule="auto"/>', '<w:sz w:val="24"/><w:szCs w:val="24"/>')
    + _style("SauBang", "Sau bảng", '<w:spacing w:before="0" w:after="60"/>', '<w:sz w:val="12"/><w:szCs w:val="12"/>')
    + _style("CongThuc", "Công thức", '<w:tabs><w:tab w:val="center" w:pos="4535"/><w:tab w:val="right" w:pos="9061"/></w:tabs><w:spacing w:before="60" w:after="120" w:line="312" w:lineRule="auto"/>')
    + _style("Ma", "Mã nguồn", '<w:shd w:val="clear" w:color="auto" w:fill="F2F4F7"/><w:spacing w:before="0" w:after="0"/><w:ind w:left="284" w:right="284"/>', '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/><w:sz w:val="20"/><w:szCs w:val="20"/>')
    + _style("TieuDeKhac", "Tiêu đề phụ", '<w:keepNext/><w:pageBreakBefore/><w:spacing w:before="0" w:after="360"/><w:jc w:val="center"/>', '<w:b/><w:sz w:val="28"/><w:szCs w:val="28"/>')
    + _style("ChuKy", "Chữ ký", '<w:spacing w:before="0" w:after="40"/><w:ind w:left="4536"/><w:jc w:val="center"/>')
    + _style("BiaDong", "Bìa", '<w:spacing w:before="0" w:after="60"/><w:jc w:val="center"/>')
    + _style("BiaThongTin", "Bìa - thông tin", '<w:tabs><w:tab w:val="left" w:pos="4253"/></w:tabs><w:spacing w:before="0" w:after="120"/><w:ind w:left="1134"/>')
    + _toc(1, '<w:spacing w:before="120" w:after="40"/>', "<w:b/><w:bCs/>")
    + _toc(2, '<w:spacing w:before="0" w:after="30"/><w:ind w:left="284"/>')
    + _toc(3, '<w:spacing w:before="0" w:after="30"/><w:ind w:left="567"/>', "<w:i/><w:iCs/>")
    + _toc(8, '<w:spacing w:before="0" w:after="40"/>')
    + _toc(9, '<w:spacing w:before="0" w:after="40"/>')
    + "</w:styles>")


def word_finish(docx: Path) -> Path | None:
    """Mở bằng Word: cập nhật mục lục/danh mục, lưu lại và xuất PDF để kiểm tra."""
    pdf = docx.with_suffix(".pdf")
    ps = f"""
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {{
  $doc = $word.Documents.Open('{docx}', $false, $false, $false)
  $doc.Fields.Update() | Out-Null
  foreach ($t in $doc.TablesOfContents) {{ $t.Update() }}
  $doc.Fields.Update() | Out-Null
  $doc.Save()
  $doc.ExportAsFixedFormat('{pdf}', 17)
  "PAGES=" + $doc.ComputeStatistics(2)
  $doc.Close($false)
}} finally {{ $word.Quit() }}
"""
    result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                            capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
    print(result.stdout.strip() or result.stderr.strip()[:800])
    return pdf if pdf.is_file() else None


if __name__ == "__main__":
    builder = Builder()
    parts = sorted(SRC_DIR.glob("[0-9][0-9]_*.md"))
    builder.build("\n\n".join(p.read_text(encoding="utf-8") for p in parts))
    builder.save(OUT)
    print(f"Đã ghi {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB, {builder.pic_id} ảnh)")
    for w in builder.warnings:
        print("CẢNH BÁO:", w)
    if "--no-word" not in sys.argv:
        word_finish(OUT)
