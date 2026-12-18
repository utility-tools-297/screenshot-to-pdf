"""PDF 書き出しの単体テスト。"""

from pathlib import Path

import pytest
from PIL import Image

from screenshot_to_pdf.config import PAGE_FIT_A4, PAGE_ORIGINAL
from screenshot_to_pdf.pdfbuild import ensure_pdf_name, images_to_pdf


def test_ensure_pdf_name() -> None:
    assert ensure_pdf_name("report") == "report.pdf"
    assert ensure_pdf_name("report.pdf") == "report.pdf"
    assert ensure_pdf_name("report.PDF") == "report.PDF"  # 既に .pdf 相当なら残す
    assert ensure_pdf_name("   ") == "capture.pdf"
    assert ensure_pdf_name("a/b:c*?") == "a_b_c__.pdf"  # 使えない文字は _ に


def _img(size: tuple[int, int], color: tuple[int, int, int]) -> Image.Image:
    return Image.new("RGB", size, color)


def test_empty_raises(tmp_path: Path) -> None:
    """画像が無ければ ValueError。"""
    with pytest.raises(ValueError, match="画像がありません"):
        images_to_pdf([], tmp_path / "x.pdf")


def test_original_pages(tmp_path: Path) -> None:
    """原寸モードで複数ページの PDF を書き出す。"""
    out = images_to_pdf(
        [_img((20, 10), (255, 0, 0)), _img((10, 20), (0, 255, 0))],
        tmp_path / "o.pdf",
        page=PAGE_ORIGINAL,
    )
    assert out.exists()
    assert out.read_bytes()[:5] == b"%PDF-"


def test_fit_a4(tmp_path: Path) -> None:
    """A4 フィットモードでも PDF を書き出す。"""
    out = images_to_pdf(
        [_img((300, 100), (0, 0, 255))], tmp_path / "a.pdf", page=PAGE_FIT_A4, dpi=96
    )
    assert out.exists()
    assert out.read_bytes()[:5] == b"%PDF-"
