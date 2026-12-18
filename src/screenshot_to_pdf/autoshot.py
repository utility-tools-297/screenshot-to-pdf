"""自動ページ送りキャプチャのループ（純粋ロジック・依存は注入する）。

撮影→送りキー→待ち→撮影…を繰り返し、**直前ページとほぼ同一**になったら終端とみなして止める
（その重複ページは採用しない）。キャプチャ・送りキー・待ち・類似判定・中断判定はすべて呼び出し側が
関数で渡すので、GUI やキーボード無しでもテストできる。
"""

from __future__ import annotations

from collections.abc import Callable

from PIL import Image


def run_auto_capture(
    capture_fn: Callable[[], Image.Image | None],
    advance_fn: Callable[[], None],
    sleep_fn: Callable[[], None],
    is_similar: Callable[[Image.Image, Image.Image], bool],
    on_page: Callable[[Image.Image], None],
    should_stop: Callable[[], bool],
    max_pages: int,
) -> int:
    """自動ページ送りを回し、採用したページ数を返す。

    Args:
        capture_fn: 前面ウィンドウ/範囲を撮る（撮れないとき None → 終了）。
        advance_fn: 次ページへ送る（送りキー送出）。
        sleep_fn: 送出後の描画待ち。
        is_similar: 直前ページと今回が「ほぼ同一」か。
        on_page: 採用した1ページを受け取る（GUI へ渡す）。
        should_stop: 中断要求（True で終了）。
        max_pages: 暴走防止の上限。
    """
    prev: Image.Image | None = None
    pages = 0
    while pages < max_pages and not should_stop():
        img = capture_fn()
        if img is None:  # 前面/範囲を撮れない（最小化・自分が前面など）→ 終了
            break
        if prev is not None and is_similar(prev, img):  # 送っても変わらない＝終端。重複は捨てる
            break
        on_page(img)
        prev = img
        pages += 1
        if should_stop():
            break
        advance_fn()
        sleep_fn()
    return pages
