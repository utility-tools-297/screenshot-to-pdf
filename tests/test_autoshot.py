"""自動ページ送りループの単体テスト（依存は fake を注入）。"""

from collections.abc import Callable

from PIL import Image

from screenshot_to_pdf.autoshot import run_auto_capture


def _seq(images: list[Image.Image | None]) -> Callable[[], Image.Image | None]:
    """呼ぶたびに images を順に返す（尽きたら None）capture_fn。"""
    it = iter(images)
    return lambda: next(it, None)


def _exact(a: Image.Image, b: Image.Image) -> bool:
    return a.size == b.size and a.tobytes() == b.tobytes()


def _img(color: tuple[int, int, int]) -> Image.Image:
    return Image.new("RGB", (4, 4), color)


def test_stops_on_duplicate_and_discards_it() -> None:
    """2連続同一で終了し、その重複ページは採用しない。"""
    a, b, c = _img((1, 0, 0)), _img((0, 1, 0)), _img((0, 0, 1))
    captured: list[Image.Image] = []
    pages = run_auto_capture(
        capture_fn=_seq([a, b, c, c]),
        advance_fn=lambda: None,
        sleep_fn=lambda: None,
        is_similar=_exact,
        on_page=captured.append,
        should_stop=lambda: False,
        max_pages=100,
    )
    assert pages == 3
    assert captured == [a, b, c]


def test_stops_when_capture_returns_none() -> None:
    """撮れなくなったら（None）終了する。"""
    a = _img((1, 0, 0))
    captured: list[Image.Image] = []
    pages = run_auto_capture(
        capture_fn=_seq([a, None]),
        advance_fn=lambda: None,
        sleep_fn=lambda: None,
        is_similar=lambda x, y: False,
        on_page=captured.append,
        should_stop=lambda: False,
        max_pages=100,
    )
    assert pages == 1
    assert captured == [a]


def test_max_pages_cap() -> None:
    """上限ページ数で止まる。"""
    imgs = [_img((i, 0, 0)) for i in range(10)]
    captured: list[Image.Image] = []
    pages = run_auto_capture(
        capture_fn=_seq(list(imgs)),
        advance_fn=lambda: None,
        sleep_fn=lambda: None,
        is_similar=lambda x, y: False,
        on_page=captured.append,
        should_stop=lambda: False,
        max_pages=3,
    )
    assert pages == 3
    assert len(captured) == 3


def test_abort_stops_loop() -> None:
    """中断要求（advance 中にフラグが立つ）で次の周回に入らない。"""
    imgs = [_img((i, 0, 0)) for i in range(10)]
    captured: list[Image.Image] = []
    flag = {"stop": False}

    def advance() -> None:
        flag["stop"] = True  # 1ページ送った直後に中断が入った想定

    pages = run_auto_capture(
        capture_fn=_seq(list(imgs)),
        advance_fn=advance,
        sleep_fn=lambda: None,
        is_similar=lambda x, y: False,
        on_page=captured.append,
        should_stop=lambda: flag["stop"],
        max_pages=100,
    )
    assert pages == 1
    assert captured == imgs[:1]
