"""撮影した画像列を1つの PDF に書き出す（純粋なロジック）。

- ``PAGE_ORIGINAL``: スクショ原寸のまま1枚=1ページ。
- ``PAGE_FIT_A4``: A4 白紙（縦横は画像の向きに合わせる）に収まるよう縮小して中央配置。
"""

from __future__ import annotations

import re
from pathlib import Path

from PIL import Image

from screenshot_to_pdf.config import PAGE_FIT_A4

# ファイル名に使えない文字（Windows）。
_INVALID_NAME = re.compile(r'[\\/:*?"<>|]')


def ensure_pdf_name(name: str) -> str:
    """ユーザー入力のファイル名を安全な .pdf 名に整える（空なら capture.pdf）。"""
    base = _INVALID_NAME.sub("_", name.strip())
    if not base:
        base = "capture"
    if not base.lower().endswith(".pdf"):
        base += ".pdf"
    return base


# A4 のインチ寸法（210mm × 297mm）。
_A4_W_IN = 210.0 / 25.4
_A4_H_IN = 297.0 / 25.4


def _a4_size_px(dpi: int, landscape: bool) -> tuple[int, int]:
    """A4 のピクセル寸法 (幅, 高さ)。横向きなら縦横を入れ替える。"""
    short, long = round(_A4_W_IN * dpi), round(_A4_H_IN * dpi)
    return (long, short) if landscape else (short, long)


def _fit_on_a4(img: Image.Image, dpi: int) -> Image.Image:
    """画像を A4 白紙に収まるよう縮小し、中央に配置した1ページ分の画像を返す。"""
    rgb = img.convert("RGB")
    canvas_w, canvas_h = _a4_size_px(dpi, landscape=rgb.width > rgb.height)
    scale = min(canvas_w / rgb.width, canvas_h / rgb.height)
    new_w, new_h = max(1, round(rgb.width * scale)), max(1, round(rgb.height * scale))
    resized = rgb.resize((new_w, new_h), Image.Resampling.LANCZOS)
    page = Image.new("RGB", (canvas_w, canvas_h), "white")
    page.paste(resized, ((canvas_w - new_w) // 2, (canvas_h - new_h) // 2))
    return page


def images_to_pdf(
    images: list[Image.Image], out_path: Path | str, page: str = PAGE_FIT_A4, dpi: int = 150
) -> Path:
    """画像列を PDF に書き出して保存先パスを返す（1枚=1ページ）。画像が無ければ ValueError。"""
    if not images:
        raise ValueError("画像がありません。")
    if page == PAGE_FIT_A4:
        pages = [_fit_on_a4(im, dpi) for im in images]
    else:
        pages = [im.convert("RGB") for im in images]
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:], resolution=float(dpi))
    return out
