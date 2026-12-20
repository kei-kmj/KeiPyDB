import sys

from db.server.keipy_db import KeiPyDB
from embedding.embedder import SentenceTransformerEmbedder

DEFAULT_TABLE = "items"
DEFAULT_LIMIT = 3
DEFAULT_DB_DIR = "vector"
DEFAULT_MODEL = "all-MiniLM-L6-v2"


class VectorSearchClient:
    def __init__(
            self,
            db_dir: str = DEFAULT_DB_DIR,
            model_name: str = DEFAULT_MODEL,
    ) -> None:
        self.db: KeiPyDB = KeiPyDB(db_dir)
        self.embedder = SentenceTransformerEmbedder(model_name)
        self.planner = self.db.get_planner()
        self.tx = self.db.new_transaction()
        self.table = DEFAULT_TABLE
        self._ensure_table()

    def _ensure_table(self) -> None:
        try:
            dim = self.embedder.dimension()
            sql = f"CREATE TABLE {self.table} (content varchar(255), embedding vector({dim}))"
            self.planner.execute_update(sql, self.tx)

        except Exception:  # テーブルがすでに存在する場合は無視
            pass


    def add(self, text: str) -> None:
        vector = self.embedder.encode(text)
        sql = f"INSERT INTO {self.table} (content, embedding) VALUES ('{text}', '{vector}')"
        self.planner.execute_update(sql, self.tx)

        print("Inserted.")

    def search(self, query: str, limit: int = DEFAULT_LIMIT) -> None:
        query_vector = self.embedder.encode(query)
        sql = f"SELECT content FROM {self.table} ORDER BY embedding <=> '{query_vector}' LIMIT {limit}"
        plan = self.planner.create_query_plan(sql, self.tx)
        scan = plan.open()

        print(f"Query: {query}")
        rank = 1

        while scan.next():
            print(f"Rank {rank}: {scan.get_string('content')}")
            rank += 1

        scan.close()


    def run(self) -> None:
        dim = self.embedder.dimension()
        print(f"\nVector Search Client (model: {DEFAULT_MODEL}, dim: {dim})")
        print("Commands: add <text>, search <query>, search <query> limit <n>, exit\n")

        while True:
            try:
                cmd = input("> ").strip()
                if not cmd:
                    continue
                if cmd.lower() == "exit":
                    self.tx.commit()
                    print("Goodbye!")
                    break
                if cmd.lower().startswith("add "):
                    self.add(cmd[4:])
                elif cmd.lower().startswith("search "):
                    self._parse_search(cmd[7:])

                else:
                    print("Unknown command. Use 'add <text>', 'search <query>', 'search <query> limit <n>', or 'exit'.")

            except Exception as e:
                self.tx.commit()
                print(f"Error: {e}")
                print("\nGoodbye!")
                break

            except KeyboardInterrupt:
                self.tx.commit()
                print("\nGoodbye!")
                break


    def _parse_search(self, text: str) -> None:
        parts = text.rsplit(" limit ", 1)
        if len(parts) == 2:
            try:
                limit = int(parts[1])
                self.search(parts[0], limit)
            except ValueError:
                print("Invalid limit. Using default limit.")
                self.search(parts[0])
        else:
            self.search(text)


def main() -> None:
    db_dir  = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DB_DIR
    client = VectorSearchClient(db_dir)
    client.run()


if __name__ == "__main__":
    main()
