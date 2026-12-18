"""画像類似判定の単体テスト。"""

from PIL import Image

from screenshot_to_pdf.compare import images_similar, mse


def test_identical_is_similar() -> None:
    """完全一致は MSE 0 で similar。"""
    a = Image.new("RGB", (100, 80), (120, 130, 140))
    b = Image.new("RGB", (100, 80), (120, 130, 140))
    assert mse(a, b) == 0.0
    assert images_similar(a, b, 5.0)


def test_clearly_different_not_similar() -> None:
    """黒と白ははっきり違う＝not similar。"""
    a = Image.new("RGB", (100, 80), (0, 0, 0))
    b = Image.new("RGB", (100, 80), (255, 255, 255))
    assert not images_similar(a, b, 5.0)


def test_tiny_diff_still_similar() -> None:
    """1ピクセルだけの差は縮小 MSE が極小＝similar（カーソル点滅等の相当）。"""
    a = Image.new("RGB", (100, 80), (128, 128, 128))
    b = a.copy()
    b.putpixel((0, 0), (0, 0, 0))
    assert images_similar(a, b, 5.0)


def test_similar_across_sizes() -> None:
    """寸法が違っても同じ見た目なら similar（固定サイズへ縮小して比較）。"""
    a = Image.new("RGB", (100, 80), (50, 60, 70))
    b = Image.new("RGB", (120, 90), (50, 60, 70))
    assert images_similar(a, b, 5.0)
