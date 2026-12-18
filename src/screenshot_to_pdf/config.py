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
    # 自動ページ送りキャプチャ：開始・中断のホットキー。
    # 開始は Chrome のタブ検索(Ctrl+Shift+A)等と被らないよう Ctrl+Shift+F9 にする
    # （Ctrl+Alt 系は JIS 配列で AltGr 入力になり得るため避ける）。
    auto_start_hotkey: str = "ctrl+shift+f9"
    auto_abort_hotkey: str = "ctrl+shift+f10"
    # 自動ページ送りで押す送りキー（keyboard 表記。例 "right" / "down" / "page down" / "space"）。
    advance_key: str = "right"
    # キー送出後の描画待ち秒数（UI で変更可）。重いビューアでは延ばす。
    auto_render_wait: float = 1.0
    # 暴走防止の最大ページ数。
    auto_max_pages: int = 500
    # 終端判定のしきい値（縮小グレースケールの平均二乗誤差。小さいほど厳密。直前ページと比較）。
    similarity_threshold: float = 5.0
    # PDF の体裁と、A4 フィット時の解像度（DPI）。
    page: str = PAGE_FIT_A4
    dpi: int = 150
    # 既定の保存先フォルダ（保存ダイアログの初期ディレクトリ）。
    output_dir: Path = PROJECT_ROOT / "output"

    @classmethod
    def default(cls) -> Config:
        """既定設定。"""
        return cls()
