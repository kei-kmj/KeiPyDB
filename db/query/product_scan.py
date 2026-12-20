from abc import ABC

from db.query.constant import Constant
from db.query.scan import Scan
from db.query.vector import Vector


class ProductScan(Scan, ABC):
    def __init__(self, scan_left: Scan, scan_right: Scan) -> None:
        self.scan_left = scan_left
        self.scan_right = scan_right
        self.before_first()

    def before_first(self) -> None:
        self.scan_left.before_first()
        self.scan_left.next()
        self.scan_right.before_first()

    def get_int(self, field_name: str) -> int:
        if self.scan_left.has_field(field_name):
            return self.scan_left.get_int(field_name)
        elif self.scan_right.has_field(field_name):
            return self.scan_right.get_int(field_name)
        elif field_name.startswith("right_") and self.scan_right.has_field(field_name[6:]):
            return self.scan_right.get_int(field_name[6:])
        else:
            available_fields = []
            if hasattr(self.scan_left, "get_fields"):
                available_fields.extend(self.scan_left.get_fields())
            if hasattr(self.scan_right, "get_fields"):
                available_fields.extend([f"right_{f}" for f in self.scan_right.get_fields()])
            raise ValueError(f"Field '{field_name}' not found. Available fields: {available_fields}")

    def get_string(self, field_name: str) -> str:
        if self.scan_left.has_field(field_name):
            return self.scan_left.get_string(field_name)
        elif self.scan_right.has_field(field_name):
            return self.scan_right.get_string(field_name)
        elif field_name.startswith("right_") and self.scan_right.has_field(field_name[6:]):
            return self.scan_right.get_string(field_name[6:])
        else:
            available_fields = []
            if hasattr(self.scan_left, "get_fields"):
                available_fields.extend(self.scan_left.get_fields())
            if hasattr(self.scan_right, "get_fields"):
                available_fields.extend([f"right_{f}" for f in self.scan_right.get_fields()])
            raise ValueError(f"Field '{field_name}' not found. Available fields: {available_fields}")

    def get_vector(self, field_name: str) -> Vector:
        if self.scan_left.has_field(field_name):
            return self.scan_left.get_vector(field_name)
        elif self.scan_right.has_field(field_name):
            return self.scan_right.get_vector(field_name)
        elif field_name.startswith("right_") and self.scan_right.has_field(field_name[6:]):
            return self.scan_right.get_vector(field_name[6:])
        else:
            available_fields = []
            if hasattr(self.scan_left, "get_fields"):
                available_fields.extend(self.scan_left.get_fields())
            if hasattr(self.scan_right, "get_fields"):
                available_fields.extend([f"right_{f}" for f in self.scan_right.get_fields()])
            raise ValueError(f"Field '{field_name}' not found. Available fields: {available_fields}")

    def get_value(self, field_name: str) -> Constant:
        if self.scan_left.has_field(field_name):
            return self.scan_left.get_value(field_name)
        elif self.scan_right.has_field(field_name):
            return self.scan_right.get_value(field_name)
        elif field_name.startswith("right_") and self.scan_right.has_field(field_name[6:]):
            return self.scan_right.get_value(field_name[6:])
        else:
            available_fields = []
            if hasattr(self.scan_left, "get_fields"):
                available_fields.extend(self.scan_left.get_fields())
            if hasattr(self.scan_right, "get_fields"):
                available_fields.extend([f"right_{f}" for f in self.scan_right.get_fields()])
            raise ValueError(f"Field '{field_name}' not found. Available fields: {available_fields}")

    def next(self) -> bool:
        if self.scan_right.next():
            return True
        elif self.scan_left.next():
            self.scan_right.before_first()
            return self.scan_right.next()
        else:
            return False

    def has_field(self, field_name: str) -> bool:
        if self.scan_left.has_field(field_name) or self.scan_right.has_field(field_name):
            return True
        elif field_name.startswith("right_") and self.scan_right.has_field(field_name[6:]):
            return True
        return False

    def close(self) -> None:
        self.scan_left.close()
        self.scan_right.close()
