class StatInfo:
    ESTIMATED_VALUE = 3

    def __init__(self, num_blocks: int, num_records: int) -> None:
        self.num_blocks = num_blocks
        self.num_records = num_records

    def blocks_accessed(self) -> int:
        return self.num_blocks

    def records_output(self) -> int:
        return self.num_records

    def distinct_values(self) -> int:
        return 1 + (self.num_records // StatInfo.ESTIMATED_VALUE)
