class CreateIndex:
    def __init__(self, index_name: str, table_name: str, field_name: str, index_type: str = "hash") -> None:
        self.index_name = index_name
        self.table_name = table_name
        self.field_name = field_name
        self.index_type = index_type

    def get_index_name(self) -> str:
        return self.index_name

    def get_table_name(self) -> str:
        return self.table_name

    def get_field_name(self) -> str:
        return self.field_name

    def get_index_type(self) -> str:
        return self.index_type
