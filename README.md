# screenshot-to-pdf

前面（アクティブ）ウィンドウをグローバルホットキーで連写し、まとめて1つの PDF に書き出す
Windows 向けのローカルツール。資料ビューアや Web ページを1ページずつ撮って、
[comprehension-check](../comprehension-check) 用の PDF を手早く作る供給源にする（両者は独立）。

## 使い方

1. `uv run python -m screenshot_to_pdf` で起動（常に最前面の小さな操作バーが出る）。
   - 必要なら「**キャプチャ範囲**」で**範囲を選択**（画面をドラッグ）→ 以降はその矩形だけを撮る（手動・自動とも）。
     未指定なら前面ウィンドウ全体。操作バーは選んだ範囲の外へ出しておく。
   - 「**保存先**」で保存フォルダ（「参照…」でエクスプローラー選択）とファイル名を**先に指定**しておく。
     終了時はダイアログを出さず、ここへ保存する（同名があれば `_1`, `_2`… を付けて上書きしない）。
2. 対象ウィンドウを前面にして **Ctrl+Shift+S**（既定）を押すと、前面ウィンドウ（範囲指定時はその矩形）を1枚撮る。
   ページを変えながら繰り返す。自分（このツール）の画面は撮らない。
3. 操作バーのサムネ一覧でプレビューし、不要なものは「×」、順序は「↑」「↓」で入れ替える。
4. **Ctrl+Shift+E**（既定）または「終了して PDF」で、撮った順に **1枚=1ページ**の PDF を、上で指定した保存先へ保存する。

### 自動ページ送り（ハンズオフ）
操作バーの「自動ページ送り」で**送りキー（右／左／下）**と**描画待ち（秒・既定1秒）**を選び、
対象ウィンドウを前面にして **Ctrl+Shift+F9**（既定）を押すと、撮影 → 送りキー送出 → 撮影…を自動で繰り返し、
**ページが進まなくなったら（直前と同じスクショになったら）自動で終了して PDF 保存**に進みます。
途中で止めるときは **Ctrl+Shift+F10**（既定）。開始キーは Chrome のタブ検索(Ctrl+Shift+A)等と被らないよう
ファンクションキーにしています（`config.py` で変更可）。送りキーの自動送出には裏で `keyboard` を使います。

## 構成（注釈付き）

```
screenshot-to-pdf/
├─ src/screenshot_to_pdf/
│  ├─ __main__.py   # 実行入口（GUI を起動）
│  ├─ gui.py        # 常に最前面の操作バー＋サムネ一覧（Tkinter）
│  ├─ capture.py    # 前面ウィンドウだけを矩形キャプチャ（ctypes＋mss）
│  ├─ hotkeys.py    # グローバルホットキー＋キー送出（keyboard）
│  ├─ autoshot.py   # 自動ページ送りループ（撮影→送り→終端検出）
│  ├─ compare.py    # 2枚がほぼ同一かの判定（終端検出用）
│  ├─ shots.py      # 撮影の保持・並べ替え・削除
│  ├─ pdfbuild.py   # 画像列→PDF（原寸／A4フィット）
│  └─ config.py     # ホットキー・送りキー・待ち・体裁・保存先の設定
├─ tests/           # pdfbuild・shots の単体テスト
├─ output/          # 既定の PDF 保存先（README のみ git 管理）
├─ docs/design.md   # 設計メモ
├─ CONCEPT.md       # 構想
├─ SETUP.md         # セットアップ・実行手順
├─ LICENSE          # MIT License
└─ pyproject.toml
```

## 設定

`config.py` の `Config` で、ホットキー（`capture_hotkey` / `finish_hotkey` / `auto_start_hotkey` /
`auto_abort_hotkey`）、自動ページ送りの送りキー（`advance_key`）・描画待ち（`auto_render_wait`）・
最大ページ数（`auto_max_pages`）・終端判定しきい値（`similarity_threshold`）、PDF の体裁（`page`＝
`fit-a4` / `original`）・解像度（`dpi`）、既定の保存先（`output_dir`）を変更できる。送りキーと描画待ちは
操作バーの UI からも変更できる。

## ライセンス・免責

MIT License（[LICENSE](LICENSE)）。個人用に作ったツールで、無保証（AS IS）。利用は自己責任で行うこと。
