# keiPyDB

`keiPyDB` is a lightweight, Python-based database inspired by Java's `SimpleDB`.
The goal is to create a minimalistic, file-based database system for small-scale applications.

## Getting Started

### Installation
Currently, `keiPyDB` is under development. Clone this repository to begin:

```bash
$ git clone https://github.com/kei-kmj/keiPyDB.git
$ cd keiPyDB
```

### Usage

#### Interactive SQL Client (Recommended)
Use the embedded SQL client for interactive database operations:

```bash
$ python -m client.keipy_client [database_directory]
```

Example session:
```sql
Database connected

SQL> CREATE TABLE users (id int, name varchar(10))
0 records processed

SQL> INSERT INTO users (id, name) VALUES (1, 'Alice')
1 records processed

SQL> SELECT id, name FROM users
id = 1, name = Alice

SQL> UPDATE users SET name = 'Bob' WHERE id = 1
1 records processed

SQL> DELETE FROM users WHERE id = 1
1 records processed

SQL> exit
Goodbye!
```

#### Vector Search with SQL
Store vectors in a `vector(n)` column and sort by cosine distance with the `<=>` operator:

```sql
SQL> CREATE TABLE items (id int, name varchar(20), embedding vector(3))
0 records processed

SQL> CREATE INDEX idx_embedding ON items (embedding) USING hnsw
0 records processed

SQL> INSERT INTO items (id, name, embedding) VALUES (1, 'apple', '[1.0, 0.0, 0.0]')
1 records processed

SQL> INSERT INTO items (id, name, embedding) VALUES (2, 'banana', '[0.9, 0.1, 0.0]')
1 records processed

SQL> INSERT INTO items (id, name, embedding) VALUES (3, 'car', '[0.0, 0.0, 1.0]')
1 records processed

SQL> SELECT id, name FROM items ORDER BY embedding <=> '[1.0, 0.0, 0.0]' LIMIT 2
id = 1, name = apple
id = 2, name = banana
```

#### Vector Search Client
A text search client that embeds text with [sentence-transformers](https://www.sbert.net/) (`all-MiniLM-L6-v2`, 384 dimensions) and stores it in keiPyDB:

```bash
$ pip install -r requirements.txt
$ python -m client.vector_search_client [database_directory]   # default: vector
```

```
> add Python is a programming language
> add Tokyo is the capital of Japan
> search programming languages
> search programming languages limit 1
> exit
```

#### Programmatic Usage
For advanced usage or testing, you can also run the server directly:

```bash
$ python db/server/start_server.py
```
## ✅ Current Features

### Interactive SQL Client
- Simple command-line interface for database operations
- No setup required - just run and start using SQL commands

### SQL Support
- `CREATE TABLE` - Create tables with multiple columns
- `INSERT` - Insert data into tables
- `SELECT` - Query data with WHERE clauses and multiple columns
- `ORDER BY` - Sort results (`ASC` / `DESC`)
- `LIMIT` - Limit the number of rows returned
- `UPDATE` - Modify existing records
- `DELETE` - Remove records from tables
- `CREATE VIEW` - Define views
- `CREATE INDEX ... [USING hash | btree | hnsw]` - Create indices for query optimization (default: `hash`)

### Data Types
- `INT` - Integer values
- `VARCHAR(n)` - Variable-length strings
- `VECTOR(n)` - Float vectors with `n` dimensions

### Vector Search
- `ORDER BY column <=> '[...]'` - Sort by cosine distance to a query vector
- Exact search by linear scan, or approximate search with an HNSW index
- The HNSW index is used only when the query has no `WHERE` clause; with `WHERE`, keiPyDB falls back to exact linear search so that filtered results are not missed
- The HNSW index lives in memory only and is not persisted to disk

### Advanced Features
- Indexing support for faster queries (Hash, B-tree, HNSW)
- Transaction support with automatic commit/rollback
- Join operations between tables

## Versions

| Tag | Contents |
|---|---|
| `v1.0.0` | Relational database (up to `ORDER BY` / `LIMIT`), before vector search |
| `v2.0.0` | Vector search (`vector` column, linear search, HNSW index, vector search client) |

## Commands

- `exit` - Exit the client
- All SQL commands are executed immediately (no semicolon required)

