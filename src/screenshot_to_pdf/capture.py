"""前面（アクティブ）ウィンドウだけを矩形キャプチャする（Windows 専用）。

ウィンドウ範囲は DWM の「拡張フレーム境界」を使い、Win10/11 の影（ドロップシャドウ）を含めない。
取得できない場合は従来の GetWindowRect にフォールバックする。自プロセス（このツール自身の
ウィンドウ・ダイアログ）が前面のときは None を返し、ツール自身を撮らないようにする。
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import mss
from PIL import Image

_user32 = ctypes.windll.user32
_dwmapi = ctypes.windll.dwmapi

_DWMWA_EXTENDED_FRAME_BOUNDS = 9

_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.GetSystemMetrics.argtypes = [ctypes.c_int]
_user32.GetSystemMetrics.restype = ctypes.c_int
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_user32.GetWindowRect.restype = wintypes.BOOL
_dwmapi.DwmGetWindowAttribute.argtypes = [
    wintypes.HWND,
    wintypes.DWORD,
    ctypes.c_void_p,
    wintypes.DWORD,
]
_dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long  # HRESULT


def enable_dpi_awareness() -> None:
    """プロセスを DPI 認識にする（高 DPI でも座標とキャプチャをピクセル一致させる）。"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
    except (OSError, AttributeError):
        try:
            _user32.SetProcessDPIAware()
        except OSError:
            pass


def _window_pid(hwnd: wintypes.HWND) -> int:
    """ウィンドウを所有するプロセス ID。"""
    pid = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return int(pid.value)


def _frame_bounds(hwnd: wintypes.HWND) -> tuple[int, int, int, int]:
    """ウィンドウの境界 (left, top, right, bottom)。影を除いた DWM 境界を優先する。"""
    rect = wintypes.RECT()
    hr = _dwmapi.DwmGetWindowAttribute(
        hwnd, _DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(rect), ctypes.sizeof(rect)
    )
    if hr != 0:
        _user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return int(rect.left), int(rect.top), int(rect.right), int(rect.bottom)


def capture_active_window(exclude_pid: int | None = None) -> Image.Image | None:
    """前面ウィンドウを画像で返す。前面が exclude_pid のプロセスなら None（自分を撮らない）。

    範囲が無効（最小化など）のときも None を返す。
    """
    hwnd = _user32.GetForegroundWindow()
    if not hwnd:
        return None
    if exclude_pid is not None and _window_pid(hwnd) == exclude_pid:
        return None
    left, top, right, bottom = _frame_bounds(hwnd)
    width, height = right - left, bottom - top
    if width <= 0 or height <= 0:
        return None
    with mss.mss() as sct:
        raw = sct.grab({"left": left, "top": top, "width": width, "height": height})
    return Image.frombytes("RGB", (raw.width, raw.height), raw.rgb)


def virtual_screen_rect() -> tuple[int, int, int, int]:
    """全モニタを含む仮想スクリーンの (左, 上, 幅, 高さ)。範囲選択オーバーレイのサイズに使う。"""
    gsm = _user32.GetSystemMetrics
    # SM_XVIRTUALSCREEN=76, SM_YVIRTUALSCREEN=77, SM_CXVIRTUALSCREEN=78, SM_CYVIRTUALSCREEN=79
    return (int(gsm(76)), int(gsm(77)), int(gsm(78)), int(gsm(79)))


def normalize_rect(x0: int, y0: int, x1: int, y1: int) -> tuple[int, int, int, int]:
    """ドラッグの2点から (左, 上, 幅, 高さ) を作る（向きに依らず正の幅/高さ）。純粋関数。"""
    left, top = min(x0, x1), min(y0, y1)
    return left, top, abs(x1 - x0), abs(y1 - y0)


def capture_region(left: int, top: int, width: int, height: int) -> Image.Image | None:
    """画面上の矩形（スクリーン絶対座標）だけを撮る。幅/高さが無効なら None。"""
    if width <= 0 or height <= 0:
        return None
    with mss.mss() as sct:
        raw = sct.grab({"left": left, "top": top, "width": width, "height": height})
    return Image.frombytes("RGB", (raw.width, raw.height), raw.rgb)
