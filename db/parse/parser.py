from db.exception import BadSyntaxException
from db.parse.create_index import CreateIndex
from db.parse.create_table import CreateTable
from db.parse.create_view import CreateView
from db.parse.delete_data import DeleteData
from db.parse.insert_data import InsertData
from db.parse.lexer import Lexer
from db.parse.modify_data import ModifyData
from db.parse.parsed_query import OrderByField, ParsedQuery, VectorOrderBy
from db.query.constant import Constant
from db.query.expression import Expression
from db.query.predicate import Predicate
from db.query.term import Term
from db.query.vector import parse_vector_literal
from db.record.schema import Schema


class Parser:

    def __init__(self, sql: str) -> None:
        self.lexer = Lexer(sql)

    def field(self) -> str:
        if not self.lexer.match_id():
            raise BadSyntaxException(f"Expected identifier, but found {self.lexer.current_token}")
        return self.lexer.eat_id()

    def constant(self) -> Constant:
        if self.lexer.match_int_constant():
            int_value = self.lexer.eat_int_constant()
            if int_value is None:
                raise BadSyntaxException(f"Expected int, but not found {self.lexer.current_token}")
            return Constant(int_value)

        elif self.lexer.match_string_constant():
            str_value = self.lexer.eat_string_constant()
            if str_value is None:
                raise BadSyntaxException(f"Expected string, but not found {self.lexer.current_token}")
            return Constant(str_value)

        else:
            raise BadSyntaxException(f"Expected constant, but not found {self.lexer.current_token}")

    def expression(self) -> Expression:
        if self.lexer.match_id():
            return Expression(self.field())
        else:
            return Expression(self.constant())

    def term(self) -> Term:
        left = self.expression()
        self.lexer.eat_delimiter("=")
        right = self.expression()
        return Term(left, right)

    def predicate(self) -> Predicate:
        predicate = Predicate([self.term()])
        if self.lexer.match_keyword("and"):
            self.lexer.eat_keyword("and")
            predicate.conjoin_with(self.predicate())

        return predicate

    def query(self) -> ParsedQuery:
        self.lexer.eat_keyword("select")
        field_list = self.parse_fields()
        self.lexer.eat_keyword("from")
        tables = self.parse_tables()

        predicate = Predicate()
        if self.lexer.match_keyword("where"):
            self.lexer.eat_keyword("where")
            predicate = self.predicate()

        order_by = []
        if self.lexer.match_keyword("order"):
            self.lexer.eat_keyword("order")
            self.lexer.eat_keyword("by")
            order_by = self.order_by_list()

        limit = None
        if self.lexer.match_keyword("limit"):
            self.lexer.eat_keyword("limit")
            limit = self.lexer.eat_int_constant()

        return ParsedQuery(field_list, tables, predicate, order_by, limit)

    def parse_fields(self) -> list[str]:
        field_list = [self.field()]
        while self.lexer.match_delimiter(","):
            self.lexer.eat_delimiter(",")
            field_list.append(self.field())
        return field_list

    def parse_tables(self) -> list[str]:
        table_name = self.lexer.eat_id()

        tables: list[str] = [table_name]
        while self.lexer.match_delimiter(","):
            self.lexer.eat_delimiter(",")
            table_name = self.lexer.eat_id()
            tables.append(table_name)
        return tables

    def order_by_list(self) -> list[OrderByField | VectorOrderBy]:
        fields = [self.order_by_field()]
        while self.lexer.match_delimiter(","):
            self.lexer.eat_delimiter(",")
            fields.append(self.order_by_field())
        return fields

    def order_by_field(self) -> OrderByField | VectorOrderBy:
        field_name = self.field()

        if self.lexer.match_distance_operator():
            self.lexer.eat_distance_operator()
            query_vector_str = self.lexer.eat_string_constant()

            if query_vector_str is None:
                raise BadSyntaxException(f"Expected vector literal, but not found {self.lexer.current_token}")

            query_vector = parse_vector_literal(query_vector_str)
            return VectorOrderBy(field_name, query_vector)

        ascending = True
        if self.lexer.match_keyword("asc"):
            self.lexer.eat_keyword("asc")
        elif self.lexer.match_keyword("desc"):
            self.lexer.eat_keyword("desc")
            ascending = False

        return OrderByField(field_name, ascending)

    def update_command(self) -> InsertData | DeleteData | ModifyData | object:
        if self.lexer.match_keyword("insert"):
            return self.insert()

        elif self.lexer.match_keyword("delete"):
            return self.delete()

        elif self.lexer.match_keyword("update"):
            return self.modify()
        else:
            return self.create()

    def create(self) -> object:
        self.lexer.eat_keyword("create")
        if self.lexer.match_keyword("table"):
            return self.create_table()
        elif self.lexer.match_keyword("view"):
            return self.create_view()
        else:
            return self.create_index()

    def delete(self) -> DeleteData:
        self.lexer.eat_keyword("delete")
        self.lexer.eat_keyword("from")
        table_name = self.lexer.eat_id()
        predicate = Predicate()
        if self.lexer.match_keyword("where"):
            self.lexer.eat_keyword("where")
            predicate = self.predicate()

        return DeleteData(table_name, predicate)

    def insert(self) -> InsertData:
        self.lexer.eat_keyword("insert")
        self.lexer.eat_keyword("into")
        table_name = self.lexer.eat_id()

        self.lexer.eat_delimiter("(")
        field_list = [self.field()]
        while self.lexer.match_delimiter(","):
            self.lexer.eat_delimiter(",")
            field_list.append(self.field())
        self.lexer.eat_delimiter(")")

        self.lexer.eat_keyword("values")
        self.lexer.eat_delimiter("(")
        values = [self.constant()]
        while self.lexer.match_delimiter(","):
            self.lexer.eat_delimiter(",")
            values.append(self.constant())
        self.lexer.eat_delimiter(")")

        return InsertData(table_name, field_list, values)

    def const_list(self) -> list[Constant]:
        values = [self.constant()]
        while self.lexer.match_delimiter(","):
            self.lexer.eat_delimiter(",")
            values.append(self.constant())
        return values

    def modify(self) -> ModifyData:
        self.lexer.eat_keyword("update")
        table_name = self.lexer.eat_id()
        self.lexer.eat_keyword("set")
        field_name = self.field()
        self.lexer.eat_delimiter("=")
        value = self.expression()
        predicate = Predicate()
        if self.lexer.match_keyword("where"):
            self.lexer.eat_keyword("where")
            predicate = self.predicate()

        if not table_name or not field_name or not value:
            raise BadSyntaxException(
                f"Expected table_name, field_name and value, but not found {self.lexer.current_token}"
            )

        return ModifyData(table_name, field_name, value, predicate)

    def create_table(self) -> CreateTable:
        self.lexer.eat_keyword("table")
        table_name = self.lexer.eat_id()
        self.lexer.eat_delimiter("(")
        schema = self.field_defs()
        self.lexer.eat_delimiter(")")

        if not table_name or not schema:
            raise BadSyntaxException(f"Expected table_name and schema, but not found {self.lexer.current_token}")

        return CreateTable(table_name, schema)

    def field_defs(self) -> Schema:
        schema = self.field_def()

        while self.lexer.match_delimiter(","):
            self.lexer.eat_delimiter(",")
            next_field = self.field_def()

            schema.add_all(next_field)

        return schema

    def field_def(self) -> Schema:
        field_name = self.field()
        return self.field_type(field_name)

    def field_type(self, field_name: str) -> Schema:
        schema = Schema()
        if self.lexer.match_keyword("int"):
            self.lexer.eat_keyword("int")
            schema.add_int_field(field_name)
        elif self.lexer.match_keyword("varchar"):
            string_length = self._eat_type_with_length("varchar")

            schema.add_string_field(field_name, string_length)

        elif self.lexer.match_keyword("vector"):
            dimension = self._eat_type_with_length("vector")

            schema.add_vector_field(field_name, dimension)
        else:
            raise BadSyntaxException(f"Expected string_length, but not found {self.lexer.current_token}")

        return schema

    def create_view(self) -> object:

        self.lexer.eat_keyword("view")
        view_name = self.lexer.eat_id()
        self.lexer.eat_keyword("as")
        query = self.query()

        if not query or not view_name:
            raise BadSyntaxException(f"Expected view_name and query, but not found {self.lexer.current_token}")

        return CreateView(view_name, query)

    def create_index(self) -> CreateIndex:
        self.lexer.eat_keyword("index")
        index_name = self.lexer.eat_id()
        self.lexer.eat_keyword("on")
        table_name = self.lexer.eat_id()
        self.lexer.eat_delimiter("(")
        field_name = self.field()
        self.lexer.eat_delimiter(")")

        index_type = "hash"
        if self.lexer.match_keyword("using"):
            self.lexer.eat_keyword("using")
            index_type = self.lexer.eat_id()

        if not index_name or not table_name or not field_name:
            raise BadSyntaxException(
                f"Expected index_name, table_name and field_name, but not found {self.lexer.current_token}"
            )
        return CreateIndex(index_name, table_name, field_name, index_type)

    def _eat_type_with_length(self, type_name: str) -> int:
        self.lexer.eat_keyword(type_name)
        self.lexer.eat_delimiter("(")
        length = self.lexer.eat_int_constant()
        self.lexer.eat_delimiter(")")

        return length
