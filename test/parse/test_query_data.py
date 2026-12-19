import pytest

from db.parse.parsed_query import OrderByField, ParsedQuery
from db.query.predicate import Predicate


class MockPredicate(Predicate):
    def __str__(self):
        return "mock_predicate"


@pytest.fixture
def query_data():
    fields = ["field1", "field2"]
    tables = {"table1", "table2"}
    predicate = MockPredicate()
    return ParsedQuery(fields, tables, predicate)


def test_order_by_defaults_to_empty_list():
    query = ParsedQuery(["field1"], ["table1"], Predicate())

    assert query.order_by == []


def test_string_representation_with_order_by(query_data):
    # Table order may vary in string representation
    fields = ["field1", "field2"]
    tables = {"table1"}
    predicate = Predicate()
    query_data = ParsedQuery(fields, tables, predicate, [OrderByField("field1"), OrderByField("field2")])
    result_str = str(query_data)
    assert "ORDER BY field1 ASC, field2 ASC" in result_str


def test_string_representation_without_order_by(query_data):
    assert "ORDER BY" not in str(query_data)


def test_string_representation_with_limit():
    fields = ["field1"]
    tables = {"table1"}
    predicate = Predicate()
    query_data = ParsedQuery(fields, tables, predicate, limit=10)
    result_str = str(query_data)
    assert "LIMIT 10" in result_str
