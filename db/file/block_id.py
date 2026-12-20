class BlockID:
    def __init__(self, file_name: str, block_number: int):
        if block_number < 0:
            raise ValueError(f"Block number must be non-negative: {block_number}")

        self.file_name = file_name
        self.block_number = block_number

    def number(self) -> int:
        return self.block_number

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BlockID):
            return NotImplemented
        return self.file_name == other.file_name and self.block_number == other.block_number

    def __str__(self) -> str:
        return f"[file {self.file_name}, block {self.block_number}]"

    def __hash__(self) -> int:
        return hash((self.file_name, self.block_number))
