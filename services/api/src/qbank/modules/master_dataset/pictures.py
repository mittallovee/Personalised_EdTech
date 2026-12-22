"""L-07. Find a dataset picture by its path inside the picture archives, without unpacking them.

The archives are plain tar files. The four ``question_pictures.tar*.bin`` files are one tar cut into
pieces, so they are read as one file in name order. An index of every member (where its bytes start
and how long they are) is built once by walking the headers, which does not read the pictures.
"""

import io
import os
import re
import tarfile
from dataclasses import dataclass
from pathlib import Path

from qbank.modules.assets.public import MAX_BYTES

_SPLIT = re.compile(r"^question_pictures\.tar(?: \((\d+)\))?\.bin$")


class _Pieces(io.RawIOBase):
    """Several files read as one, in the order given."""

    def __init__(self, paths: list[Path]) -> None:
        self._files = [open(p, "rb") for p in paths]  # noqa: SIM115 (closed in close())
        self._sizes = [os.path.getsize(p) for p in paths]
        self._pos = 0
        self._total = sum(self._sizes)

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._pos

    def seek(self, offset: int, whence: int = 0) -> int:
        base = (0, self._pos, self._total)[whence]
        self._pos = max(0, base + offset)
        return self._pos

    def readinto(self, buffer: bytearray | memoryview) -> int:  # type: ignore[override]
        got, want = 0, len(buffer)
        while got < want and self._pos < self._total:
            start = 0
            for handle, size in zip(self._files, self._sizes, strict=True):
                if self._pos < start + size:
                    handle.seek(self._pos - start)
                    data = handle.read(min(want - got, start + size - self._pos))
                    buffer[got : got + len(data)] = data
                    got += len(data)
                    self._pos += len(data)
                    break
                start += size
            else:
                break
        return got

    def close(self) -> None:
        for handle in self._files:
            handle.close()
        super().close()


@dataclass(frozen=True)
class _Where:
    volume: int
    offset: int
    size: int


class Pictures:
    """Index of the pictures in a folder of archives. ``read`` gives the bytes or None."""

    def __init__(self, folder: Path) -> None:
        names = sorted(p for p in folder.iterdir() if p.suffix == ".bin" and p.is_file())
        parts = sorted(
            (p for p in names if _SPLIT.match(p.name)),
            key=lambda p: int((_SPLIT.match(p.name) or re.match("(0)?", ""))[1] or 0),  # type: ignore[index]
        )
        singles = [
            p for p in names if not _SPLIT.match(p.name) and p.name.startswith("question_pic")
        ]
        groups = ([parts] if parts else []) + [[p] for p in singles]
        self._volumes: list[io.BufferedReader] = []
        self.index: dict[str, _Where] = {}
        for group in groups:
            volume = io.BufferedReader(_Pieces(group), buffer_size=1 << 20)
            number = len(self._volumes)
            self._volumes.append(volume)  # type: ignore[arg-type]
            try:
                with tarfile.open(fileobj=volume, mode="r:") as archive:
                    for member in archive:
                        if member.isfile():
                            where = _Where(number, member.offset_data, member.size)
                            self.index.setdefault(member.name, where)
            except tarfile.TarError:
                # A damaged tail loses only the members after it; those pictures read as missing.
                pass

    def __len__(self) -> int:
        return len(self.index)

    def __contains__(self, path: object) -> bool:
        return path in self.index

    def read(self, path: str) -> bytes | None:
        where = self.index.get(path)
        if where is None or where.size > MAX_BYTES:
            return None
        volume = self._volumes[where.volume]
        volume.seek(where.offset)
        data = volume.read(where.size)
        return data if len(data) == where.size else None

    def close(self) -> None:
        for volume in self._volumes:
            volume.close()
