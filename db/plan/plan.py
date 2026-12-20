from abc import ABC, abstractmethod

from db.query.scan import Scan
from db.record.schema import Schema


class Plan(ABC):

    def __init__(self) -> None:
        pass

    @abstractmethod
    def open(self) -> Scan:
        pass

    @abstractmethod
    def blocks_accessed(self) -> int:
        pass

    @abstractmethod
    def records_output(self) -> int:
        pass

    @abstractmethod
    def distinct_values(self, field_name: str) -> int:
        pass

    @abstractmethod
    def schema(self) -> Schema:
        pass
