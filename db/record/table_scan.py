from abc import ABC
from typing import Optional

from db.constants import ByteSize, FieldType
from db.file.block_id import BlockID
from db.query.constant import Constant
from db.query.update_scan import UpdateScan
from db.query.vector import Vector
from db.record.layout import Layout
from db.record.record_id import RecordID
from db.record.record_page import RecordPage
from db.transaction.transaction import Transaction


class TableScan(UpdateScan, ABC):
    def __init__(self, transaction: Transaction, table_name: str, layout: Layout) -> None:
        self.transaction = transaction
        self.layout = layout
        self.file_name = f"{table_name}.tbl"
        self.current_slot = -1
        self.record_page: Optional[RecordPage] = None

        try:
            file_size = self.transaction.size(self.file_name)
            if file_size == 0:
                self._move_to_new_block()
            else:
                self._move_to_block(0)
        except (OSError, IOError) as e:
            raise FileNotFoundError(f"Table {table_name} file access error: {e}")
        except PermissionError as e:
            raise FileNotFoundError(f"Permission denied accessing table {table_name}: {e}")
        except ValueError as e:
            raise FileNotFoundError(f"Invalid table name or configuration {table_name}: {e}")
        except Exception as e:
            raise FileNotFoundError(f"Table {table_name} does not exist or cannot be accessed: {e}")

    def before_first(self) -> None:
        """最初のブロックをバッファに読み込む"""
        self._move_to_block(0)

    def next(self) -> bool:
        """次のレコードに移動する"""
        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first.")

        self.current_slot = self.record_page.next_after(self.current_slot)
        while self.current_slot < 0:
            if self._at_last_block():
                return False
            self._move_to_block(self.record_page.get_block().block_number + 1)
            self.current_slot = self.record_page.next_after(self.current_slot)

        return True

    def get_int(self, field_name: str) -> int:
        """現在のスロットの指定されたフィールドの整数値を返す"""

        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first.")

        return self.record_page.get_int(self.current_slot, field_name)

    def get_string(self, field_name: str) -> str:
        """現在のスロットの指定されたフィールドの文字列を返す"""

        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first")

        return self.record_page.get_string(self.current_slot, field_name)

    def get_vector(self, field_name: str) -> Vector:
        """現在のスロットの指定されたフィールドのベクトル値を返す"""

        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first")

        dimensions = self.layout.get_schema().get_length(field_name) // ByteSize.Float
        return self.record_page.get_vector(self.current_slot, field_name, dimensions)

    def get_value(self, field_name: str) -> Constant:
        """現在のスロットの指定されたフィールドの値を返す"""
        field_type = self.layout.get_schema().get_type(field_name)
        if field_type == FieldType.Integer:
            return Constant(self.get_int(field_name))
        elif field_type == FieldType.Varchar:
            return Constant(self.get_string(field_name))
        elif field_type == FieldType.Vector:
            raise ValueError("Vector fields cannot be converted to Constant")
        else:
            raise ValueError(f"Unknown field type {field_type}")

    def has_field(self, field_name: str) -> bool:
        """指定されたフィールドが含まれているかどうかを返す"""
        return self.layout.schema.has_field(field_name)

    def close(self) -> None:
        """スキャンを閉じる"""
        if self.record_page is not None:
            self.transaction.unpin(self.record_page.get_block())

    def set_int(self, field_name: str, value: int) -> None:
        """現在のスロットの指定されたフィールドに整数値を設定する"""
        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first")

        self.record_page.set_int(self.current_slot, field_name, value)

    def set_string(self, field_name: str, value: str) -> None:
        """現在のスロットの指定されたフィールドに文字列を設定する"""
        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first")

        self.record_page.set_string(self.current_slot, field_name, value)

    def set_vector(self, field_name: str, value: Vector) -> None:
        """現在のスロットの指定されたフィールドにベクトル値を設定する"""
        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first")

        self.record_page.set_vector(self.current_slot, field_name, value)

    def set_value(self, field_name: str, value: Constant) -> None:
        """現在のスロットの指定されたフィールドに値を設定"""
        try:
            if self.layout.get_schema().get_type(field_name) == FieldType.Integer:
                self.set_int(field_name, value.as_int())
            else:
                self.set_string(field_name, value.as_string())
        except KeyError:
            # Field not found in schema, try to infer type from value
            if value.is_int():
                self.set_int(field_name, value.as_int())
            else:
                self.set_string(field_name, value.as_string())

    def insert(self) -> None:
        """新しいスロットを挿入する"""
        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Call move_to_insert_position() first.")

        while True:
            slot = self.record_page.insert_after(self.current_slot)
            if slot is not None and slot >= 0:
                self.current_slot = slot
                return

            if self._at_last_block():
                self._move_to_new_block()
            else:
                self._move_to_block(self.record_page.get_block().block_number + 1)

    def delete(self) -> None:
        """現在のスロットを削除する"""
        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first")

        self.record_page.delete(self.current_slot)

    def move_to_rid(self, rid: RecordID) -> None:
        """指定されたRIDに移動する"""
        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first")

        if rid.block_number != self.record_page.get_block().block_number:
            self._move_to_block(rid.block_number)
        self.current_slot = rid.slot

    def get_rid(self) -> RecordID:
        """現在のRIDを返す"""
        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first")

        return RecordID(self.record_page.get_block().block_number, self.current_slot)

    def _move_to_block(self, block_number: int) -> None:
        """指定されたブロックに移動する"""
        self.close()
        block = BlockID(self.file_name, block_number)
        self.record_page = RecordPage(self.transaction, block, self.layout)
        self.current_slot = -1

    def _move_to_new_block(self) -> None:
        """新しいブロックを作成して移動する"""
        self.close()
        block = self.transaction.append(self.file_name)
        self.record_page = RecordPage(self.transaction, block, self.layout)
        self.record_page.format()
        self.current_slot = -1

    def _at_last_block(self) -> bool:
        """最後のブロックにいるかどうかを返す"""
        if self.record_page is None:
            raise RuntimeError("Record page is not initialized. Ensure you have moved to a valid block first")

        return self.record_page.get_block().block_number == self.transaction.size(self.file_name) - 1
