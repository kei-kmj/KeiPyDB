from unittest.mock import Mock

from db.plan.plan import Plan
from db.plan.product_plan import ProductPlan


def _stub_plan(blocks: int, records: int) -> Mock:
    plan = Mock(spec=Plan)
    plan.blocks_accessed.return_value = blocks
    plan.records_output.return_value = records
    return plan


def test_blocks_accessed_is_left_blocks_plus_left_records_times_right_blocks():
    left = _stub_plan(blocks=10, records=100)
    right = _stub_plan(blocks=50, records=1000)

    assert ProductPlan(left, right).blocks_accessed() == 10 + 100 * 50


def test_blocks_accessed_depends_on_order():
    small = _stub_plan(blocks=1, records=1)
    large = _stub_plan(blocks=50, records=1000)

    assert ProductPlan(small, large).blocks_accessed() == 1 + 1 * 50
    assert ProductPlan(large, small).blocks_accessed() == 50 + 1000 * 1


def test_records_output_is_product_of_both_sides():
    left = _stub_plan(blocks=10, records=100)
    right = _stub_plan(blocks=50, records=1000)

    assert ProductPlan(left, right).records_output() == 100 * 1000
