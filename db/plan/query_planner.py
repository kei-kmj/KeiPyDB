from abc import ABC, abstractmethod

from db.parse.parsed_query import ParsedQuery
from db.plan.plan import Plan
from db.transaction.transaction import Transaction


class QueryPlanner(ABC):

    @abstractmethod
    def create_plan(self, query: ParsedQuery, transaction: Transaction) -> Plan:
        pass
