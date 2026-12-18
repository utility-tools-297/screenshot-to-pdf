"""撮影済みスクショの保持と並べ替え・削除（純粋なロジック）。

画像は PIL の Image を保持する。GUI はこのストアを介して一覧・並べ替え・削除し、
PDF 書き出しは ``images()`` が返す並び順をそのまま使う。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import count

from PIL import Image


@dataclass
class Shot:
    """1枚の撮影。id は表示・参照用の通し番号（削除しても振り直さない）。"""

    id: int
    image: Image.Image


@dataclass
class ShotStore:
    """撮影したスクショの並び（撮影順。並べ替え・削除が可能）。"""

    _shots: list[Shot] = field(default_factory=list)
    _ids: "count[int]" = field(default_factory=lambda: count(1))

    def add(self, image: Image.Image) -> Shot:
        """末尾に1枚追加して、その Shot を返す。"""
        shot = Shot(id=next(self._ids), image=image)
        self._shots.append(shot)
        return shot

    def __len__(self) -> int:
        return len(self._shots)

    def shots(self) -> list[Shot]:
        """現在の並びの Shot 一覧（コピー）。"""
        return list(self._shots)

    def images(self) -> list[Image.Image]:
        """現在の並びの画像一覧（PDF 書き出し用）。"""
        return [s.image for s in self._shots]

    def _index_of(self, shot_id: int) -> int:
        for i, s in enumerate(self._shots):
            if s.id == shot_id:
                return i
        raise KeyError(shot_id)

    def delete(self, shot_id: int) -> None:
        """指定 id の撮影を削除する。"""
        del self._shots[self._index_of(shot_id)]

    def move_up(self, shot_id: int) -> None:
        """1つ前へ移動する（先頭なら何もしない）。"""
        i = self._index_of(shot_id)
        if i > 0:
            self._shots[i - 1], self._shots[i] = self._shots[i], self._shots[i - 1]

    def move_down(self, shot_id: int) -> None:
        """1つ後ろへ移動する（末尾なら何もしない）。"""
        i = self._index_of(shot_id)
        if i < len(self._shots) - 1:
            self._shots[i + 1], self._shots[i] = self._shots[i], self._shots[i + 1]

    def clear(self) -> None:
        """全て削除する。"""
        self._shots.clear()
