"""2枚の画像が「ほぼ同一」かの判定（自動ページ送りの終了判定に使う・純粋ロジック）。

縮小グレースケールの平均二乗誤差(MSE)を使う。カーソル点滅・時計・わずかなアニメの微差は無視しつつ、
内容の違うページははっきり大きな値になるので、連続ページの終端検出に向く。ウィンドウ寸法が多少
変わっても固定サイズへ縮小して比較するので影響を受けにくい。
"""

from __future__ import annotations

from PIL import Image

# 比較用に縮小する固定サイズ（小さくして微差とノイズをならす）。
_COMPARE_SIZE = (64, 64)


def mse(a: Image.Image, b: Image.Image) -> float:
    """2枚を縮小グレースケール化した平均二乗誤差（0=完全一致、大きいほど違う）。"""
    ga = list(a.convert("L").resize(_COMPARE_SIZE).getdata())
    gb = list(b.convert("L").resize(_COMPARE_SIZE).getdata())
    total = sum((x - y) * (x - y) for x, y in zip(ga, gb, strict=True))
    return float(total) / len(ga)


def images_similar(a: Image.Image, b: Image.Image, threshold: float) -> bool:
    """2枚がしきい値以下の差＝「ほぼ同一」なら True。"""
    return mse(a, b) <= threshold
