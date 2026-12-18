"""グローバルホットキー（他アプリが前面でも効くキーボードショートカット）。

``keyboard`` ライブラリでキーを OS に登録する。コールバックは keyboard のリスナースレッドから
呼ばれるため、GUI 側はスレッド安全な方法（キュー等）でメインスレッドへ渡すこと。
"""

from __future__ import annotations

from collections.abc import Callable

import keyboard


class HotkeyListener:
    """撮影・終了の2つのグローバルホットキーを登録/解除する。"""

    def __init__(
        self,
        capture_hotkey: str,
        finish_hotkey: str,
        on_capture: Callable[[], None],
        on_finish: Callable[[], None],
    ) -> None:
        self._capture_hotkey = capture_hotkey
        self._finish_hotkey = finish_hotkey
        self._on_capture = on_capture
        self._on_finish = on_finish
        self._started = False

    def start(self) -> None:
        """ホットキーを登録する（多重登録しない）。"""
        if self._started:
            return
        keyboard.add_hotkey(self._capture_hotkey, self._on_capture)
        keyboard.add_hotkey(self._finish_hotkey, self._on_finish)
        self._started = True

    def stop(self) -> None:
        """登録を解除する。"""
        if not self._started:
            return
        for hotkey in (self._capture_hotkey, self._finish_hotkey):
            try:
                keyboard.remove_hotkey(hotkey)
            except (KeyError, ValueError):
                pass
        self._started = False
