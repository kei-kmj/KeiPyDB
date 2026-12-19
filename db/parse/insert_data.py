from db.query.constant import Constant


class InsertData:

    def __init__(self, table_name: str, fields: list[str], values: list[Constant]) -> None:
        self.table_name = table_name
        self.fields = fields
        self.values = values
