"""グローバルホットキー（他アプリが前面でも効く）とキー送出。

``keyboard`` ライブラリを使う。コールバックは keyboard のリスナースレッドから呼ばれるため、
GUI 側はスレッド安全な方法（キュー等）でメインスレッドへ渡すこと。
"""

from __future__ import annotations

from collections.abc import Callable

import keyboard


class HotkeyListener:
    """複数のグローバルホットキーをまとめて登録/解除する。"""

    def __init__(self, bindings: list[tuple[str, Callable[[], None]]]) -> None:
        # (ホットキー文字列, コールバック) の並び。
        self._bindings = bindings
        self._started = False

    def start(self) -> None:
        """全ホットキーを登録する（多重登録しない）。"""
        if self._started:
            return
        for hotkey, callback in self._bindings:
            keyboard.add_hotkey(hotkey, callback)
        self._started = True

    def stop(self) -> None:
        """登録を解除する。"""
        if not self._started:
            return
        for hotkey, _callback in self._bindings:
            try:
                keyboard.remove_hotkey(hotkey)
            except (KeyError, ValueError):
                pass
        self._started = False


def send_key(name: str) -> None:
    """前面ウィンドウへキーを1回送る（自動ページ送り用。例 "right"）。"""
    keyboard.send(name)
