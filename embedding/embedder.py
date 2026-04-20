from abc import ABC, abstractmethod

from sentence_transformers import SentenceTransformer


class Embedder(ABC):
    @abstractmethod
    def encode(self, text: str) -> list[float]:
        pass

    @abstractmethod
    def dimension(self) -> int:
        pass


class SentenceTransformerEmbedder(Embedder):
    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model = SentenceTransformer(model_name)

    def encode(self, text: str) -> list[float]:
        result: list[float] = self.model.encode(text).tolist()
        return result

    def dimension(self) -> int:
        dim: int = self.model.get_embedding_dimension()
        return dim
