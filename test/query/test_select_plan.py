from unittest.mock import Mock

from db.plan.plan import Plan
from db.plan.select_plan import SelectPlan
from db.query.constant import Constant
from db.query.expression import Expression
from db.query.predicate import Predicate
from db.query.term import Term


def _stub_plan(records: int, distinct: dict[str, int]) -> Mock:
    plan = Mock(spec=Plan)
    plan.records_output.return_value = records
    plan.distinct_values.side_effect = lambda field_name: distinct[field_name]
    return plan


def test_records_output_without_predicate_is_unchanged():
    plan = _stub_plan(records=1000, distinct={})

    assert SelectPlan(plan, Predicate()).records_output() == 1000


def test_records_output_with_field_equals_constant():
    plan = _stub_plan(records=1000, distinct={"name": 100})
    predicate = Predicate([Term(Expression("name"), Expression(Constant("Alice")))])

    assert SelectPlan(plan, predicate).records_output() == 1000 // 100


def test_records_output_with_two_terms_multiplies_reduction_factors():
    plan = _stub_plan(records=10000, distinct={"name": 10, "city": 5})
    predicate = Predicate(
        [
            Term(Expression("name"), Expression(Constant("Alice"))),
            Term(Expression("city"), Expression(Constant("Tokyo"))),
        ]
    )

    assert SelectPlan(plan, predicate).records_output() == 10000 // (10 * 5)


def test_records_output_with_unequal_constants_is_zero():
    plan = _stub_plan(records=1000, distinct={})
    predicate = Predicate([Term(Expression(Constant(1)), Expression(Constant(2)))])

    assert SelectPlan(plan, predicate).records_output() == 0
