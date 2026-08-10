import math

type Vector = list[float]


def cosine_distance(u: Vector, v: Vector) -> float:
    """コサイン距離を計算する関数"""
    dot_product = math.sumprod(u, v)
    norm_u = math.hypot(*u)
    norm_v = math.hypot(*v)

    return 1 - (dot_product / (norm_u * norm_v))


def parse_vector_literal(vector_literal: str) -> Vector:
    vector_literal = vector_literal.strip()
    if not (vector_literal.startswith("[") and vector_literal.endswith("]")):
        raise SyntaxError(f"Expected vector literal in the form of [v1, v2, ...], but found {vector_literal}")

    raw_vector = vector_literal.removeprefix("[").removesuffix("]")
    return [float(v.strip()) for v in raw_vector.split(",")]
