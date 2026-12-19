from abc import ABC

from db.materialize.vector_sort_plan import VectorSortPlan
from db.metadata.metadata_manager import MetadataManager
from db.parse.parsed_query import ParsedQuery, VectorOrderBy
from db.parse.parser import Parser
from db.plan.plan import Plan
from db.plan.product_plan import ProductPlan
from db.plan.project_plan import ProjectPlan
from db.plan.query_planner import QueryPlanner
from db.plan.select_plan import SelectPlan
from db.plan.table_plan import TablePlan
from db.transaction.transaction import Transaction


class BasicQueryPlanner(QueryPlanner, ABC):

    def __init__(self, metadata_manager: MetadataManager):
        self.metadata_manager = metadata_manager

    def create_plan(self, query: ParsedQuery, transaction: Transaction) -> Plan:

        plan_list: list[Plan] = []
        for table_name in query.tables:

            view_def = self.metadata_manager.get_view_definition(table_name, transaction)
            if view_def:

                parser = Parser(view_def)

                view_query = parser.query()
                plan_list.append(self.create_plan(view_query, transaction))
            else:

                table_plan = TablePlan(transaction, table_name, self.metadata_manager)
                plan_list.append(table_plan)

        plan = plan_list.pop(0)

        for next_plan in plan_list:
            plan = ProductPlan(plan, next_plan)

        plan = SelectPlan(plan, query.predicate)

        order_by = query.order_by
        vector_sort_fields = [f for f in order_by if isinstance(f, VectorOrderBy)]
        if vector_sort_fields:
            vector_order = vector_sort_fields[0]
            vector_index = None
            # HNSW は近似 top-k インデックスなので、WHERE 述語があると正しく絞り込めない
            # (インデックスは述語を知らず、近似結果を後段で弾くと取りこぼす)。
            # 述語なしのときだけインデックスを使い、述語ありは線形の厳密ソートに任せる。
            has_predicate = bool(query.predicate.terms)
            if not has_predicate:
                table_name = query.tables[0]
                index_info_map = self.metadata_manager.get_index_info(table_name, transaction)
                if vector_order.field_name in index_info_map:
                    index_def = index_info_map[vector_order.field_name]
                    if index_def.index_type == "hnsw":
                        vector_index = self.metadata_manager.index_manager.open_vector_index(index_def.index_name)

            plan = VectorSortPlan(transaction, plan, vector_order, vector_index, query.limit)

        fields = query.fields

        plan = ProjectPlan(plan, fields)

        return plan
