from db.parse.parsed_query import ParsedQuery


class CreateView:
    def __init__(self, view_name: str, query: ParsedQuery) -> None:
        self.view_name = view_name
        self.query = query

    def get_view_name(self) -> str:
        return self.view_name

    def view_definition(self) -> str:
        return self.query.__str__()
