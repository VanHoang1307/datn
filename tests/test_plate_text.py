"""Kiểm thử ghép ký tự thành biển số Việt Nam (không cần mô hình, không cần CSDL)."""
from app.plate_text import Char, correct, display, is_valid, normalize, read_chars, split_lines


def line(text, y=0, x0=0, w=10, h=20, conf=0.9):
    return [Char((x0 + i * (w + 2), y, x0 + i * (w + 2) + w, y + h), ch, conf) for i, ch in enumerate(text)]


def test_one_line_car_plate_in_any_detection_order():
    chars = line("51G29034")
    text, conf = read_chars(list(reversed(chars)))
    assert text == "51G-290.34"
    assert conf == 0.9


def test_two_line_plate_takes_series_from_top_line():
    assert read_chars(line("29D1") + line("63516", y=30))[0] == "29D1-635.16"
    assert read_chars(line("63516", y=30) + line("30A"))[0] == "30A-635.16"
    assert read_chars(line("29E1") + line("2134", y=30))[0] == "29E1-2134"


def test_tilted_single_line_is_not_split():
    chars = [Char((i * 12, i * 2, i * 12 + 10, i * 2 + 20), ch, 0.8) for i, ch in enumerate("30A12345")]
    assert len(split_lines(chars)) == 1
    assert read_chars(chars)[0] == "30A-123.45"


def test_duplicate_boxes_keep_most_confident_char():
    chars = line("51G29034")
    chars.append(Char(chars[3].box, "Z", 0.3))  # cùng chỗ với số 2 nhưng tin cậy thấp hơn
    assert read_chars(chars)[0] == "51G-290.34"


def test_letter_digit_confusion_is_corrected_by_position():
    assert correct("5I829D34") == "51B29034"     # I->1 (mã tỉnh), 8->B (sê-ri), D->0 (số thứ tự)
    assert correct("51LD12345") == "51LD12345"   # sê-ri 2 chữ cái được giữ nguyên
    assert correct("29D163516") == "29D163516"


def test_display_and_validation():
    assert display("51G29034") == "51G-290.34"
    assert display("30A1234") == "30A-1234"
    assert display("51LD12345") == "51LD-123.45"
    assert display("ABC") == "ABC"
    assert is_valid("51G-290.34") and is_valid("29D1-635.16")
    assert not is_valid("51G29") and not is_valid("") and not is_valid("G5129034")
    assert normalize(" 30a-123.45 ") == "30A12345"
    assert read_chars([]) == ("", 0.0)
