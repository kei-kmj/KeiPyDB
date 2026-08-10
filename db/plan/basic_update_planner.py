from abc import ABC

from db.constants import ByteSize, FieldType
from db.metadata.index_def import IndexDef
from db.metadata.metadata_manager import MetadataManager
from db.parse.create_index import CreateIndex
from db.parse.create_table import CreateTable
from db.parse.create_view import CreateView
from db.parse.delete_data import DeleteData
from db.parse.insert_data import InsertData
from db.parse.modify_data import ModifyData
from db.plan.plan import Plan
from db.plan.select_plan import SelectPlan
from db.plan.table_plan import TablePlan
from db.plan.update_planner import UpdatePlanner
from db.query.scan import Scan
from db.query.update_scan import UpdateScan
from db.query.vector import Vector, parse_vector_literal
from db.record.record_id import RecordID
from db.transaction.transaction import Transaction


class BasicUpdatePlanner(UpdatePlanner, ABC):
    AFFECTED = 1

    def __init__(self, metadata_manager: MetadataManager):
        self.metadata_manager = metadata_manager

    def execute_delete(self, data: DeleteData, transaction: Transaction) -> int:
        """条件に合うレコードを削除する"""

        plan: Plan = TablePlan(transaction, data.table_name, self.metadata_manager)
        plan = SelectPlan(plan, data.predicate)

        scan = plan.open()
        if not isinstance(scan, UpdateScan):
            raise ValueError("Delete only works on UpdateScan")

        count = 0

        while scan.next():
            scan.delete()
            count += 1

        scan.close()
        return count

    def execute_modify(self, data: ModifyData, transaction: Transaction) -> int:
        """条件に合うレコードを更新する"""
        plan: Plan = TablePlan(transaction, data.table_name, self.metadata_manager)
        plan = SelectPlan(plan, data.predicate)

        scan = plan.open()

        if not isinstance(scan, UpdateScan):
            raise TypeError(f"UpdateScanが期待されましたが、{type(scan)}が渡されました")

        count = 0

        while scan.next():
            value = data.new_value.evaluate(scan)
            scan.set_value(data.get_field_name(), value)
            count += 1

        scan.close()
        return count

    def execute_insert(self, data: InsertData, transaction: Transaction) -> int:
        """データを挿入する"""
        plan = TablePlan(transaction, data.table_name, self.metadata_manager)
        scan: Scan = plan.open()

        if not isinstance(scan, UpdateScan):
            raise TypeError(f"Expected UpdateScan, but got {type(scan)}")

        scan.insert()

        fields = data.get_fields()
        values = iter(data.get_values())
        schema = plan.schema()

        indexes = self.metadata_manager.get_index_info(data.table_name, transaction)

        for field_name in fields:
            value = next(values)
            if schema.get_type(field_name) == FieldType.Vector:
                vector = parse_vector_literal(str(value))

                expected_dimensions = schema.get_length(field_name) // ByteSize.Float
                if len(vector) != expected_dimensions:
                    raise ValueError(
                        f"Vector dimension mismatch for '{field_name}': "
                        f"expected {expected_dimensions}, got {len(vector)}"
                    )

                scan.set_vector(field_name, vector)
                self._update_vector_index(field_name, vector, scan.get_rid(), indexes)

            else:
                scan.set_value(field_name, value)

        scan.close()
        return self.AFFECTED

    def execute_create_table(self, data: CreateTable, transaction: Transaction) -> int:
        """テーブルを作成する"""
        self.metadata_manager.create_table(data.table_name, data.get_schema(), transaction)
        return 0

    def execute_create_view(self, data: CreateView, transaction: Transaction) -> int:
        """ビューを作成する"""
        self.metadata_manager.create_view(data.view_name, data.view_definition(), transaction)
        return 0

    def execute_create_index(self, data: CreateIndex, transaction: Transaction) -> int:
        """インデックスを作成する"""
        self.metadata_manager.create_index(
            data.index_name, data.table_name, data.field_name, data.index_type, transaction
        )
        return 0

    def _update_vector_index(
        self, field_name: str, vector: Vector, record_id: RecordID, indexes: dict[str, IndexDef]
    ) -> None:
        if field_name not in indexes:
            return
        index_def = indexes[field_name]
        if index_def.index_type != "hnsw":
            return

        print("Updating vector index for field:", field_name)
        vector_index = self.metadata_manager.index_manager.open_vector_index(index_def.index_name)
        vector_index.insert(vector, record_id)
