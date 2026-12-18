"""撮影ストア（並べ替え・削除）の単体テスト。"""

from PIL import Image

from screenshot_to_pdf.shots import ShotStore


def _img(color: tuple[int, int, int]) -> Image.Image:
    return Image.new("RGB", (4, 4), color)


def test_add_keeps_order_and_counts() -> None:
    """追加順に並び、枚数を数える。"""
    store = ShotStore()
    a = store.add(_img((1, 0, 0)))
    b = store.add(_img((0, 1, 0)))
    assert [s.id for s in store.shots()] == [a.id, b.id]
    assert len(store) == 2
    assert len(store.images()) == 2


def test_move_up_down_and_edges() -> None:
    """上下移動で並びが変わり、端では何もしない。"""
    store = ShotStore()
    a = store.add(_img((1, 0, 0)))
    b = store.add(_img((0, 1, 0)))
    c = store.add(_img((0, 0, 1)))
    store.move_up(c.id)
    assert [s.id for s in store.shots()] == [a.id, c.id, b.id]
    store.move_down(a.id)
    assert [s.id for s in store.shots()] == [c.id, a.id, b.id]
    store.move_up(c.id)  # 先頭なので変化なし
    assert store.shots()[0].id == c.id


def test_delete_and_clear() -> None:
    """削除・全消去ができる。"""
    store = ShotStore()
    a = store.add(_img((1, 0, 0)))
    b = store.add(_img((0, 1, 0)))
    store.delete(a.id)
    assert [s.id for s in store.shots()] == [b.id]
    store.clear()
    assert len(store) == 0


def test_ids_not_reused_after_delete() -> None:
    """削除しても通し番号は再利用しない。"""
    store = ShotStore()
    a = store.add(_img((0, 0, 0)))
    store.delete(a.id)
    b = store.add(_img((0, 0, 0)))
    assert b.id != a.id
