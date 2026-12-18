"""常に最前面の操作バー＋サムネ一覧の GUI（Tkinter）。

グローバルホットキーで前面ウィンドウを連写し、サムネ一覧でプレビュー・削除・並べ替え、
「終了してPDF」で1枚=1ページの PDF に書き出す。ホットキーのコールバックはリスナースレッドから
来るのでキュー経由でメインスレッドへ渡して処理する。
"""

from __future__ import annotations

import os
import queue
import tkinter as tk
from functools import partial
from tkinter import filedialog, messagebox

from PIL import ImageTk

from screenshot_to_pdf.capture import capture_active_window, enable_dpi_awareness
from screenshot_to_pdf.config import Config
from screenshot_to_pdf.hotkeys import HotkeyListener
from screenshot_to_pdf.pdfbuild import images_to_pdf
from screenshot_to_pdf.shots import ShotStore

# サムネイルの最大寸法（ピクセル）。
_THUMB = (180, 110)


class App:
    """アプリ本体。"""

    def __init__(self, root: tk.Tk, config: Config) -> None:
        self.root = root
        self.config = config
        self.store = ShotStore()
        self.pid = os.getpid()
        self.events: queue.Queue[str] = queue.Queue()
        self._thumb_refs: list[ImageTk.PhotoImage] = []  # GC 防止に参照を保持

        root.title("screenshot-to-pdf")
        root.attributes("-topmost", True)  # 常に最前面
        root.minsize(360, 320)

        self._build_ui()

        # グローバルホットキー（別スレッド）→ キュー → メインスレッドで処理。
        self.listener = HotkeyListener(
            config.capture_hotkey,
            config.finish_hotkey,
            lambda: self.events.put("capture"),
            lambda: self.events.put("finish"),
        )
        try:
            self.listener.start()
        except (OSError, ValueError, ImportError) as exc:
            self._set_status(f"ホットキーを登録できませんでした: {exc}")

        root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._poll_events()

    def _build_ui(self) -> None:
        cfg = self.config
        head = tk.Frame(self.root, padx=10, pady=8)
        head.pack(fill="x")
        tk.Label(
            head,
            text=f"撮影: {cfg.capture_hotkey}（対象ウィンドウを前面にして押す）",
            anchor="w",
            justify="left",
        ).pack(fill="x")
        tk.Label(head, text=f"終了: {cfg.finish_hotkey}", anchor="w").pack(fill="x")

        btns = tk.Frame(self.root, padx=10)
        btns.pack(fill="x")
        tk.Button(btns, text="終了して PDF", command=self.finish).pack(side="left")
        tk.Button(btns, text="クリア", command=self.clear).pack(side="left", padx=6)
        self.status = tk.Label(self.root, text="0 枚", anchor="w", padx=10, fg="#334155")
        self.status.pack(fill="x", pady=(4, 2))

        # サムネ一覧（スクロール可能なフレーム）。
        wrap = tk.Frame(self.root)
        wrap.pack(fill="both", expand=True, padx=8, pady=6)
        self.canvas = tk.Canvas(wrap, highlightthickness=0)
        scroll = tk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.items = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.items, anchor="nw")
        self.items.bind(
            "<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

    # ---- イベント処理（キュー経由でメインスレッド実行） ----
    def _poll_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                if event == "capture":
                    self.capture()
                elif event == "finish":
                    self.finish()
        except queue.Empty:
            pass
        self.root.after(80, self._poll_events)

    def _set_status(self, text: str) -> None:
        self.status.config(text=text)

    def capture(self) -> None:
        """前面ウィンドウを1枚撮る（自分の画面は撮らない）。"""
        image = capture_active_window(exclude_pid=self.pid)
        if image is None:
            self._set_status("前面ウィンドウを取得できませんでした（自分の画面は撮りません）。")
            return
        self.store.add(image)
        self._refresh()
        self._set_status(f"{len(self.store)} 枚")

    def clear(self) -> None:
        """撮影を全て破棄する。"""
        if len(self.store) and not messagebox.askyesno("確認", "撮影を全て削除しますか？"):
            return
        self.store.clear()
        self._refresh()
        self._set_status("0 枚")

    def finish(self) -> None:
        """撮影した画像を PDF に書き出す。"""
        if not len(self.store):
            messagebox.showinfo("情報", "まだ撮影がありません。")
            return
        self.config.output_dir.mkdir(parents=True, exist_ok=True)
        path = filedialog.asksaveasfilename(
            title="PDF を保存",
            defaultextension=".pdf",
            initialdir=str(self.config.output_dir),
            initialfile="capture.pdf",
            filetypes=[("PDF", "*.pdf")],
        )
        if not path:
            return
        out = images_to_pdf(self.store.images(), path, page=self.config.page, dpi=self.config.dpi)
        messagebox.showinfo("完了", f"{len(self.store)} 枚を保存しました:\n{out}")

    # ---- サムネ一覧の再描画 ----
    def _refresh(self) -> None:
        for child in self.items.winfo_children():
            child.destroy()
        self._thumb_refs.clear()
        for pos, shot in enumerate(self.store.shots(), start=1):
            row = tk.Frame(self.items, pady=4)
            row.pack(fill="x")
            thumb = shot.image.copy()
            thumb.thumbnail(_THUMB)
            photo = ImageTk.PhotoImage(thumb)
            self._thumb_refs.append(photo)
            tk.Label(row, image=photo, borderwidth=1, relief="solid").pack(side="left")
            tk.Label(row, text=f"{pos}", width=3, anchor="center").pack(side="left", padx=6)
            ctrl = tk.Frame(row)
            ctrl.pack(side="left")
            sid = shot.id
            tk.Button(ctrl, text="↑", width=2, command=partial(self._move_up, sid)).pack()
            tk.Button(ctrl, text="↓", width=2, command=partial(self._move_down, sid)).pack()
            tk.Button(ctrl, text="×", width=2, command=partial(self._delete, sid)).pack()

    def _move_up(self, shot_id: int) -> None:
        self.store.move_up(shot_id)
        self._refresh()

    def _move_down(self, shot_id: int) -> None:
        self.store.move_down(shot_id)
        self._refresh()

    def _delete(self, shot_id: int) -> None:
        self.store.delete(shot_id)
        self._refresh()
        self._set_status(f"{len(self.store)} 枚")

    def _on_close(self) -> None:
        self.listener.stop()
        self.root.destroy()


def main() -> None:
    """GUI を起動する。"""
    enable_dpi_awareness()  # 高 DPI でも座標とキャプチャを一致させる
    root = tk.Tk()
    try:  # 高 DPI では UI が小さくなるので、実 DPI に合わせて文字を拡大する
        root.tk.call("tk", "scaling", root.winfo_fpixels("1i") / 72.0)
    except tk.TclError:
        pass
    App(root, Config.default())
    root.mainloop()
