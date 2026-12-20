from typing import Optional, Union

from db.query.constant import Constant
from db.query.scan import Scan
from db.record.schema import Schema


class Expression:
    def __init__(self, literal_or_field: Union[Constant, str]) -> None:

        if isinstance(literal_or_field, Constant):
            self.constant: Optional[Constant] = literal_or_field
            self.field_name: Optional[str] = None

        elif isinstance(literal_or_field, str):
            self.constant = None
            self.field_name = literal_or_field
        else:
            raise ValueError("Invalid argument: must be a Constant or a string")

    def evaluate(self, scan: Scan) -> Constant:
        if self.constant is not None:
            return self.constant
        elif self.field_name is not None:
            return scan.get_value(self.field_name)
        else:
            raise ValueError("Expression must be either a constant or a field name.")

    def is_field_name(self) -> bool:
        return self.field_name is not None

    def as_constant(self) -> Constant:
        if not self.constant:
            raise ValueError("Expression is not a constant.")

        return self.constant

    def as_field_name(self) -> str:
        if self.field_name is None:
            raise ValueError("Expression is not a field name.")
        return self.field_name

    def applies_to(self, schema: Schema) -> bool:
        if self.field_name is not None:
            return schema.has_field(self.field_name)
        return True

    def __str__(self) -> str:
        if self.field_name is not None:
            return self.field_name
        elif self.constant is not None:
            return str(self.constant)
        return "<invalid expression>"
