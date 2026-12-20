import os
import threading
from pathlib import Path
from typing import BinaryIO, cast

from db.constants import FileMode
from db.file.block_id import BlockID
from db.file.page import Page


class FileManager:
    def __init__(self, db_directory: str | Path, block_size: int):
        self.db_directory: Path = Path(db_directory)
        self.block_size: int = block_size
        self.is_new: bool = not self.db_directory.exists() or not any(self.db_directory.iterdir())
        self.open_files: dict[str, BinaryIO] = {}

        self._lock = threading.RLock()
        self._file_locks: dict[str, threading.RLock] = {}

        if self.is_new:
            self.db_directory.mkdir(parents=True, exist_ok=True)

        # 前回の実行で残った一時テーブルを消すため
        for file in self.db_directory.iterdir():
            if file.name.startswith("temp"):
                file.unlink()

    def read(self, block_id: BlockID, page: Page) -> None:
        if not block_id.file_name:
            raise ValueError("File name cannot be empty")

        if block_id.number() < 0:
            raise ValueError(f"Invalid block number: {block_id.number()}")

        with self._get_file_lock(block_id.file_name):
            try:
                f = self._get_file(block_id.file_name)
                f.seek(block_id.number() * self.block_size)
                data = f.read(self.block_size)
                page.buffer[: len(data)] = data

            except (OSError, IOError) as e:
                raise RuntimeError(f"Cannot read block {block_id} from file: {e}")
            except PermissionError as e:
                raise RuntimeError(f"Permission denied reading block {block_id}: {e}")
            except ValueError as e:
                raise RuntimeError(f"Invalid block or buffer for {block_id}: {e}")

    def write(self, block: BlockID, page: Page) -> None:
        try:
            f = self._get_file(block.file_name)
            f.seek(block.block_number * self.block_size)
            f.write(page.buffer)
            f.flush()
            os.fsync(f.fileno())  # flushだけではOSのキャッシュに残るため

        except (OSError, IOError) as e:
            raise RuntimeError(f"Cannot write block {block} to file: {e}")
        except PermissionError as e:
            raise RuntimeError(f"Permission denied writing block {block}: {e}")
        except ValueError as e:
            raise RuntimeError(f"Invalid block or page data for {block}: {e}")

    def append(self, file_name: str) -> BlockID:
        try:
            new_block_number = self.length(file_name)
            block = BlockID(file_name, new_block_number)

            f = self._get_file(file_name)
            f.seek(block.block_number * self.block_size)

            empty_data = b"\x00" * self.block_size
            f.write(empty_data)
            f.flush()
            os.fsync(f.fileno())  # flushだけではOSのキャッシュに残るため
            return block

        except (OSError, IOError) as e:
            raise RuntimeError(f"Cannot append block to file {file_name}: {e}")
        except PermissionError as e:
            raise RuntimeError(f"Permission denied appending to file {file_name}: {e}")
        except ValueError as e:
            raise RuntimeError(f"Invalid file name or block data: {file_name}: {e}")

    def length(self, file_name: str) -> int:
        try:
            f = self._get_file(file_name)
            f.seek(0, os.SEEK_END)
            file_size = f.tell()
            return file_size // self.block_size
        except (OSError, IOError) as e:
            raise RuntimeError(f"Cannot get length of file {file_name}: {e}")
        except PermissionError as e:
            raise RuntimeError(f"Permission denied accessing file {file_name}: {e}")

    def _get_file(self, file_name: str) -> BinaryIO:
        if file_name in self.open_files:
            return self.open_files[file_name]

        file_path = self.db_directory / file_name

        if file_name not in self.open_files:
            mode = FileMode.ReadWrite if file_path.exists() else FileMode.WriteNew

            self.open_files[file_name] = cast(BinaryIO, open(file_path, mode))

        return self.open_files[file_name]

    def close_all(self) -> None:
        with self._lock:
            for file_name, file_obj in self.open_files.items():
                try:
                    file_obj.close()
                except Exception:
                    pass
            self.open_files.clear()
            self._file_locks.clear()

    def _get_file_lock(self, file_name: str) -> threading.RLock:
        with self._lock:
            if file_name not in self._file_locks:
                self._file_locks[file_name] = threading.RLock()
            return self._file_locks[file_name]
