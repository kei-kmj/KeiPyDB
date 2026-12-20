from abc import ABC, abstractmethod

from sentence_transformers import SentenceTransformer

from db.query.vector import Vector


class Embedder(ABC):
    @abstractmethod
    def encode(self, text: str) -> Vector:
        pass

    @abstractmethod
    def dimension(self) -> int:
        pass


class SentenceTransformerEmbedder(Embedder):
    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model = SentenceTransformer(model_name)

    def encode(self, text: str) -> Vector:
        vector: Vector = self.model.encode(text).tolist()
        return vector

    def dimension(self) -> int:
        dim: int = self.model.get_embedding_dimension()
        return dim
