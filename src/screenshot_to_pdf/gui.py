"""常に最前面の操作バー＋サムネ一覧の GUI（Tkinter）。

グローバルホットキーで前面ウィンドウを撮影（手動1枚／自動ページ送り）、サムネ一覧でプレビュー・削除・
並べ替え、「終了してPDF」で1枚=1ページの PDF に書き出す。ホットキーや自動ループのコールバックは
別スレッドから来るので、キュー経由でメインスレッドへ渡して処理する。
"""

from __future__ import annotations

import os
import queue
import threading
import time
import tkinter as tk
from functools import partial
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import cast

from PIL import Image, ImageTk

from screenshot_to_pdf.autoshot import run_auto_capture
from screenshot_to_pdf.capture import (
    capture_active_window,
    capture_region,
    enable_dpi_awareness,
    normalize_rect,
    virtual_screen_rect,
)
from screenshot_to_pdf.compare import images_similar
from screenshot_to_pdf.config import Config
from screenshot_to_pdf.hotkeys import HotkeyListener, send_key
from screenshot_to_pdf.pdfbuild import ensure_pdf_name, images_to_pdf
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
        self.events: queue.Queue[tuple[object, ...]] = queue.Queue()
        self._thumb_refs: list[ImageTk.PhotoImage] = []  # GC 防止に参照を保持
        self._auto_running = False
        self._auto_stop = False

        root.title("screenshot-to-pdf")
        root.attributes("-topmost", True)  # 常に最前面
        root.minsize(380, 360)

        self.wait_var = tk.StringVar(value=str(config.auto_render_wait))
        # 送りキー（UI で 右/左/下 を選ぶ。値は keyboard 表記）。既定が対象外なら right。
        start_key = (
            config.advance_key if config.advance_key in ("right", "left", "down") else "right"
        )
        self.advance_var = tk.StringVar(value=start_key)
        # キャプチャ範囲（スクリーン絶対座標）。None＝前面ウィンドウ全体を撮る。
        self._region: dict[str, int] | None = None
        self.region_var = tk.StringVar(value="範囲: 前面ウィンドウ全体")
        # 保存先フォルダ・ファイル名（開始前に UI で指定。終了時はこの場所へ保存）。
        self.folder_var = tk.StringVar(value=str(config.output_dir))
        self.name_var = tk.StringVar(value="capture.pdf")
        self._build_ui()

        # グローバルホットキー（別スレッド）→ キュー → メインスレッドで処理。
        self.listener = HotkeyListener(
            [
                (config.capture_hotkey, lambda: self.events.put(("capture",))),
                (config.finish_hotkey, lambda: self.events.put(("finish",))),
                (config.auto_start_hotkey, lambda: self.events.put(("auto_start",))),
                (config.auto_abort_hotkey, lambda: self.events.put(("auto_abort",))),
            ]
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
        tk.Label(head, text=f"終了して PDF: {cfg.finish_hotkey}", anchor="w").pack(fill="x")

        # キャプチャ範囲（手動・自動の両方に効く。未指定なら前面ウィンドウ全体）。
        region = tk.LabelFrame(self.root, text="キャプチャ範囲", padx=10, pady=6)
        region.pack(fill="x", padx=10, pady=(0, 4))
        tk.Label(region, textvariable=self.region_var, anchor="w").pack(fill="x")
        tk.Label(
            region,
            text="「範囲を選択」で画面上をドラッグすると、その矩形だけを撮ります（この操作バーは範囲の外へ）。",
            anchor="w",
            justify="left",
            wraplength=340,
            fg="#475569",
        ).pack(fill="x")
        rbtns = tk.Frame(region)
        rbtns.pack(fill="x", pady=(4, 0))
        tk.Button(rbtns, text="範囲を選択", command=self._select_region).pack(side="left")
        tk.Button(rbtns, text="全体に戻す", command=self._clear_region).pack(side="left", padx=6)

        # 自動ページ送り。
        auto = tk.LabelFrame(self.root, text="自動ページ送り", padx=10, pady=6)
        auto.pack(fill="x", padx=10)
        tk.Label(
            auto,
            text=f"開始: {cfg.auto_start_hotkey} / 中断: {cfg.auto_abort_hotkey}",
            anchor="w",
            justify="left",
        ).pack(fill="x")
        tk.Label(
            auto,
            text="対象ウィンドウを前面にして開始キーを押すと、撮影→送りキー→撮影…を繰り返し、"
            "ページが進まなくなったら自動で終了します。",
            anchor="w",
            justify="left",
            wraplength=340,
            fg="#475569",
        ).pack(fill="x")
        key_row = tk.Frame(auto)
        key_row.pack(fill="x", pady=(4, 0))
        tk.Label(key_row, text="送りキー:").pack(side="left")
        for text, value in (("→ 右", "right"), ("← 左", "left"), ("↓ 下", "down")):
            tk.Radiobutton(key_row, text=text, value=value, variable=self.advance_var).pack(
                side="left"
            )
        wait_row = tk.Frame(auto)
        wait_row.pack(fill="x", pady=(4, 0))
        tk.Label(wait_row, text="描画待ち（秒）:").pack(side="left")
        tk.Entry(wait_row, textvariable=self.wait_var, width=6).pack(side="left", padx=6)

        # 保存先（開始前に指定。フォルダはエクスプローラーで選択）。
        save = tk.LabelFrame(self.root, text="保存先", padx=10, pady=6)
        save.pack(fill="x", padx=10, pady=(4, 0))
        folder_row = tk.Frame(save)
        folder_row.pack(fill="x")
        tk.Label(folder_row, text="フォルダ:").pack(side="left")
        tk.Entry(folder_row, textvariable=self.folder_var).pack(
            side="left", fill="x", expand=True, padx=6
        )
        tk.Button(folder_row, text="参照…", command=self._browse_folder).pack(side="left")
        name_row = tk.Frame(save)
        name_row.pack(fill="x", pady=(4, 0))
        tk.Label(name_row, text="ファイル名:").pack(side="left")
        tk.Entry(name_row, textvariable=self.name_var).pack(
            side="left", fill="x", expand=True, padx=6
        )

        btns = tk.Frame(self.root, padx=10)
        btns.pack(fill="x", pady=(6, 0))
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
                kind = event[0]
                if kind == "capture":
                    self.capture()
                elif kind == "finish":
                    self.finish()
                elif kind == "auto_start":
                    self._start_auto()
                elif kind == "auto_abort":
                    self._abort_auto()
                elif kind == "auto_shot":
                    self._add_shot(cast("Image.Image", event[1]))
                elif kind == "auto_done":
                    self._auto_done(cast("int", event[1]))
        except queue.Empty:
            pass
        self.root.after(80, self._poll_events)

    def _set_status(self, text: str) -> None:
        self.status.config(text=text)

    def _add_shot(self, image: Image.Image) -> None:
        self.store.add(image)
        self._refresh()
        self._set_status(f"{len(self.store)} 枚")

    def _capture_source(self) -> Image.Image | None:
        """現在の設定で1枚撮る：範囲指定があればその矩形、無ければ前面ウィンドウ（自分は撮らない）。"""
        if self._region is not None:
            r = self._region
            return capture_region(r["left"], r["top"], r["width"], r["height"])
        return capture_active_window(exclude_pid=self.pid)

    def capture(self) -> None:
        """1枚撮る（範囲指定があればその部分だけ）。"""
        image = self._capture_source()
        if image is None:
            self._set_status("取得できませんでした（範囲未指定時は自分の画面は撮りません）。")
            return
        self._add_shot(image)

    # ---- キャプチャ範囲の選択 ----
    def _clear_region(self) -> None:
        self._region = None
        self.region_var.set("範囲: 前面ウィンドウ全体")

    def _select_region(self) -> None:
        """全画面オーバーレイでドラッグし、その矩形をキャプチャ範囲（スクリーン絶対座標）に設定する。"""
        vx, vy, vw, vh = virtual_screen_rect()
        overlay = tk.Toplevel(self.root)
        overlay.overrideredirect(True)
        overlay.attributes("-topmost", True)
        overlay.attributes("-alpha", 0.3)
        overlay.configure(bg="#3b82f6")
        overlay.geometry(f"{vw}x{vh}+{vx}+{vy}")
        canvas = tk.Canvas(overlay, cursor="crosshair", bg="#3b82f6", highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        state: dict[str, int] = {}

        def on_press(event: "tk.Event[tk.Canvas]") -> None:
            state["x0"], state["y0"] = event.x_root, event.y_root
            canvas.delete("sel")

        def on_move(event: "tk.Event[tk.Canvas]") -> None:
            if "x0" not in state:
                return
            canvas.delete("sel")
            canvas.create_rectangle(
                state["x0"] - vx,
                state["y0"] - vy,
                event.x_root - vx,
                event.y_root - vy,
                outline="white",
                width=2,
                tags="sel",
            )

        def on_release(event: "tk.Event[tk.Canvas]") -> None:
            if "x0" in state:
                left, top, w, h = normalize_rect(
                    state["x0"], state["y0"], event.x_root, event.y_root
                )
                if w >= 5 and h >= 5:
                    self._region = {"left": left, "top": top, "width": w, "height": h}
                    self.region_var.set(f"範囲: {w}×{h} @ ({left}, {top})")
            overlay.destroy()

        canvas.bind("<ButtonPress-1>", on_press)
        canvas.bind("<B1-Motion>", on_move)
        canvas.bind("<ButtonRelease-1>", on_release)
        overlay.bind("<Escape>", lambda _e: overlay.destroy())

    # ---- 自動ページ送り ----
    def _read_wait(self) -> float:
        """描画待ち秒数を UI から読む（不正値は既定にフォールバック、0.1〜10 にクランプ）。"""
        try:
            value = float(self.wait_var.get())
        except ValueError:
            return self.config.auto_render_wait
        return max(0.1, min(10.0, value))

    def _start_auto(self) -> None:
        if self._auto_running:
            return
        wait = self._read_wait()
        advance_key = self.advance_var.get() or "right"  # UI で選んだ 右/左/下
        self._auto_stop = False
        self._auto_running = True
        self._set_status(f"自動ページ送り中… 中断: {self.config.auto_abort_hotkey}")
        threading.Thread(target=self._auto_worker, args=(wait, advance_key), daemon=True).start()

    def _auto_worker(self, wait: float, advance_key: str) -> None:
        pages = run_auto_capture(
            capture_fn=self._capture_source,
            advance_fn=lambda: send_key(advance_key),
            sleep_fn=lambda: time.sleep(wait),
            is_similar=lambda a, b: images_similar(a, b, self.config.similarity_threshold),
            on_page=lambda img: self.events.put(("auto_shot", img)),
            should_stop=lambda: self._auto_stop,
            max_pages=self.config.auto_max_pages,
        )
        self.events.put(("auto_done", pages))

    def _abort_auto(self) -> None:
        if self._auto_running:
            self._auto_stop = True

    def _auto_done(self, pages: int) -> None:
        aborted = self._auto_stop
        self._auto_running = False
        self._auto_stop = False
        self._set_status(f"自動ページ送り{'中断' if aborted else '終了'}（{len(self.store)} 枚）")
        # 正常終了かつ撮影があれば、そのまま PDF 保存へ（「終了してPDF化」）。
        if not aborted and pages > 0:
            self.finish()

    def clear(self) -> None:
        """撮影を全て破棄する。"""
        if len(self.store) and not messagebox.askyesno("確認", "撮影を全て削除しますか？"):
            return
        self.store.clear()
        self._refresh()
        self._set_status("0 枚")

    def _browse_folder(self) -> None:
        """エクスプローラーで保存先フォルダを選ぶ。"""
        current = self.folder_var.get().strip() or str(self.config.output_dir)
        chosen = filedialog.askdirectory(title="保存先フォルダを選択", initialdir=current)
        if chosen:
            self.folder_var.set(chosen)

    @staticmethod
    def _unique_path(path: Path) -> Path:
        """同名ファイルがあれば _1, _2… を付けて衝突を避ける。"""
        if not path.exists():
            return path
        stem, suffix = path.stem, path.suffix
        n = 1
        while True:
            candidate = path.with_name(f"{stem}_{n}{suffix}")
            if not candidate.exists():
                return candidate
            n += 1

    def finish(self) -> None:
        """撮影した画像を、事前に指定した保存先へ PDF として書き出す（ダイアログは出さない）。"""
        if not len(self.store):
            messagebox.showinfo("情報", "まだ撮影がありません。")
            return
        folder = Path(self.folder_var.get().strip() or str(self.config.output_dir))
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("エラー", f"保存先フォルダを作成できません:\n{folder}\n{exc}")
            return
        out = self._unique_path(folder / ensure_pdf_name(self.name_var.get()))
        result = images_to_pdf(self.store.images(), out, page=self.config.page, dpi=self.config.dpi)
        messagebox.showinfo("完了", f"{len(self.store)} 枚を保存しました:\n{result}")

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
        self._auto_stop = True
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
