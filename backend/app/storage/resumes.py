from pathlib import Path
from typing import BinaryIO, Protocol
from uuid import UUID


class PrivateFiles(Protocol):
    def save(self, key: UUID, stream: BinaryIO, limit: int) -> int: ...
    def open(self, key: UUID) -> BinaryIO: ...
    def discard_incomplete(self, key: UUID) -> None: ...


class LocalFiles:
    def __init__(self, root: Path, *, extension: str = ".pdf"):
        if extension not in (".pdf", ".docx"):
            raise ValueError("Unsupported private format")
        self.extension = extension
        self.root = root

    def _path(self, key: UUID) -> Path:
        # Only server-generated UUIDs reach this boundary.
        return self.root / (key.hex + self.extension)

    def save(self, key: UUID, stream: BinaryIO, limit: int) -> int:
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        target = self._path(key)
        size = 0
        stream.seek(0)
        with target.open("xb") as output:
            try:
                target.chmod(0o600)
                while block := stream.read(65536):
                    size += len(block)
                    if size > limit:
                        raise ValueError("File too large")
                    output.write(block)
                output.flush()
            except BaseException:
                output.close()
                self.discard_incomplete(key)
                raise
        return size

    def open(self, key: UUID) -> BinaryIO:
        return self._path(key).open("rb")

    def discard_incomplete(self, key: UUID) -> None:
        self._path(key).unlink(missing_ok=True)
