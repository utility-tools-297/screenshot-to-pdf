# screenshot-to-pdf

前面（アクティブ）ウィンドウをグローバルホットキーで連写し、まとめて1つの PDF に書き出す
Windows 向けのローカルツール。資料ビューアや Web ページを1ページずつ撮って、
[comprehension-check](../comprehension-check) 用の PDF を手早く作る供給源にする（両者は独立）。

## 使い方

1. `uv run python -m screenshot_to_pdf` で起動（常に最前面の小さな操作バーが出る）。
2. 対象ウィンドウを前面にして **Ctrl+Shift+S**（既定）を押すと、その前面ウィンドウだけを1枚撮る。
   ページを変えながら繰り返す。自分（このツール）の画面は撮らない。
3. 操作バーのサムネ一覧でプレビューし、不要なものは「×」、順序は「↑」「↓」で入れ替える。
4. **Ctrl+Shift+E**（既定）または「終了して PDF」で、撮った順に **1枚=1ページ**の PDF を保存する。

## 構成（注釈付き）

```
screenshot-to-pdf/
├─ src/screenshot_to_pdf/
│  ├─ __main__.py   # 実行入口（GUI を起動）
│  ├─ gui.py        # 常に最前面の操作バー＋サムネ一覧（Tkinter）
│  ├─ capture.py    # 前面ウィンドウだけを矩形キャプチャ（ctypes＋mss）
│  ├─ hotkeys.py    # グローバルホットキー（keyboard）
│  ├─ shots.py      # 撮影の保持・並べ替え・削除
│  ├─ pdfbuild.py   # 画像列→PDF（原寸／A4フィット）
│  └─ config.py     # ホットキー・体裁・保存先の設定
├─ tests/           # pdfbuild・shots の単体テスト
├─ output/          # 既定の PDF 保存先（README のみ git 管理）
├─ docs/design.md   # 設計メモ
├─ CONCEPT.md       # 構想
├─ SETUP.md         # セットアップ・実行手順
└─ pyproject.toml
```

## 設定

`config.py` の `Config` で、ホットキー（`capture_hotkey` / `finish_hotkey`）、PDF の体裁
（`page`＝`fit-a4` / `original`）、解像度（`dpi`）、既定の保存先（`output_dir`）を変更できる。
