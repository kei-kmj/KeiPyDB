from db.server.keipy_db import KeiPyDB
from embedding.embedder import SentenceTransformerEmbedder


def main() -> None:
    db = KeiPyDB("vector")
    embedder = SentenceTransformerEmbedder()
    planner = db.get_planner()
    tx = db.new_transaction()

    dim = embedder.dimension()

    planner.execute_update(f"CREATE TABLE items (content varchar(255), embedding vector({dim}))", tx)

    docs = [
        "This apple is red and delicious.",
        "The apple tastes sweet and juicy.",
        "Apple reported strong quarterly earnings.",
    ]

    for doc in docs:
        vector = embedder.encode(doc)
        planner.execute_update(f"INSERT INTO items (content, embedding) VALUES ('{doc}', '{vector}')", tx)

    query = "I want a tasty fruit"
    query_vector = embedder.encode(query)

    plan = planner.create_query_plan(f"SELECT content FROM items ORDER BY embedding <-> '{query_vector}' LIMIT 3", tx)
    scan = plan.open()

    print(f"Query: {query}")
    rank = 1

    while scan.next():
        print(f"Rank {rank}: {scan.get_string('content')}")
        rank += 1

    scan.close()
    tx.commit()


if __name__ == "__main__":
    main()
