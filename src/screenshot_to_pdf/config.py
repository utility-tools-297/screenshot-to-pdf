"""アプリ設定（ホットキー・PDF の体裁・保存先）。

個人利用のローカルツール。設定値は少数なので dataclass の既定値で持つ。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# src/screenshot_to_pdf/
PACKAGE_DIR = Path(__file__).resolve().parent
# プロジェクトルート（src/ の2つ上）
PROJECT_ROOT = PACKAGE_DIR.parents[1]

# PDF のページ化方式。
PAGE_ORIGINAL = "original"  # スクショ原寸をそのまま1ページに
PAGE_FIT_A4 = "fit-a4"  # A4 白紙に収まるよう縮小して中央配置


@dataclass
class Config:
    """アプリ全体の設定。"""

    # グローバルホットキー（keyboard ライブラリの表記）。
    capture_hotkey: str = "ctrl+shift+s"
    finish_hotkey: str = "ctrl+shift+e"
    # PDF の体裁と、A4 フィット時の解像度（DPI）。
    page: str = PAGE_FIT_A4
    dpi: int = 150
    # 既定の保存先フォルダ（保存ダイアログの初期ディレクトリ）。
    output_dir: Path = PROJECT_ROOT / "output"

    @classmethod
    def default(cls) -> Config:
        """既定設定。"""
        return cls()
