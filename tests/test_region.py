"""範囲選択の矩形正規化の単体テスト。"""

from screenshot_to_pdf.capture import normalize_rect


def test_normalize_rect_forward_drag() -> None:
    assert normalize_rect(10, 20, 110, 220) == (10, 20, 100, 200)


def test_normalize_rect_reversed_drag() -> None:
    # 右下→左上のドラッグでも正の幅/高さになる。
    assert normalize_rect(110, 220, 10, 20) == (10, 20, 100, 200)


def test_normalize_rect_zero() -> None:
    assert normalize_rect(50, 50, 50, 50) == (50, 50, 0, 0)
