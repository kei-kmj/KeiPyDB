from db.constants import ByteSize, FieldType


class Schema:
    class FieldInfo:
        def __init__(self, field_type: int, length: int):
            self.field_type = field_type
            self.length = length

    def __init__(self) -> None:
        self.fields: list[str] = []
        self.info: dict[str, Schema.FieldInfo] = {}

    def add_field(self, field_name: str, field_type: int, length: int = 0) -> None:
        self.fields.append(field_name)
        self.info[field_name] = Schema.FieldInfo(field_type, length)

    def add_int_field(self, field_name: str) -> None:
        self.add_field(field_name, FieldType.Integer, ByteSize.Int)

    def add_string_field(self, field_name: str, length: int) -> None:
        self.add_field(field_name, FieldType.Varchar, length)

    def add_vector_field(self, field_name: str, dimensions: int) -> None:
        self.add_field(field_name, FieldType.Vector, dimensions * ByteSize.Float)

    def add(self, field_name: str, schema: "Schema") -> None:
        field_type = schema.get_type(field_name)
        field_length = schema.get_length(field_name)
        self.add_field(field_name, field_type, field_length)

    def add_all(self, schema: "Schema") -> None:
        for field_name in schema.get_fields():
            self.add(field_name, schema)

    def get_fields(self) -> list[str]:
        return self.fields

    def has_field(self, field_name: str) -> bool:
        return field_name in self.fields

    def get_type(self, field_name: str) -> int:
        return self.info[field_name].field_type

    def get_length(self, field_name: str) -> int:
        return self.info[field_name].length
