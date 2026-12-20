from db.materialize.vector_sort_plan import VectorSortPlan
from db.metadata.metadata_manager import MetadataManager
from db.parse.parsed_query import ParsedQuery, VectorOrderBy
from db.plan.plan import Plan
from db.transaction.transaction import Transaction


def add_vector_sort(
    plan: Plan, query: ParsedQuery, metadata_manager: MetadataManager, transaction: Transaction
) -> Plan:
    vector_sort_fields = [f for f in query.order_by if isinstance(f, VectorOrderBy)]
    if not vector_sort_fields:
        return plan

    vector_order = vector_sort_fields[0]
    vector_index = None
    # HNSW は近似 top-k インデックスなので、WHERE 述語があると正しく絞り込めない
    # (インデックスは述語を知らず、近似結果を後段で弾くと取りこぼす)。
    # 述語なしのときだけインデックスを使い、述語ありは線形の厳密ソートに任せる。
    has_predicate = bool(query.predicate.terms)
    if not has_predicate:
        table_name = query.tables[0]
        index_info_map = metadata_manager.get_index_info(table_name, transaction)
        if vector_order.field_name in index_info_map:
            index_def = index_info_map[vector_order.field_name]
            if index_def.index_type == "hnsw":
                vector_index = metadata_manager.index_manager.open_vector_index(index_def.index_name)

    return VectorSortPlan(transaction, plan, vector_order, vector_index, query.limit)
