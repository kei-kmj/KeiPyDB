import re
from collections import deque
from typing import Optional

from db.exception import BadSyntaxException


def _tokenize(sql: str) -> list[str]:
    """SQL文をトークンに分割"""
    token_pattern = r"[a-zA-Z_][a-zA-Z_0-9]*|'(?:[^']|'')*'|\d+(?:\.\d+)?|<=>|[=,()<>*+-/;]|\s+|."
    tokens = re.findall(token_pattern, sql)

    # 文字列リテラル以外のトークンのみ小文字化
    processed_tokens = []
    for token in tokens:
        if not token.isspace():
            if token.startswith("'") and token.endswith("'"):
                # 文字列リテラルは大文字小文字を保持
                processed_tokens.append(token)
            else:
                # その他のトークンは小文字化
                processed_tokens.append(token.lower())

    return processed_tokens


class Lexer:
    KEYWORDS = frozenset(
        {
            "select",
            "from",
            "where",
            "and",
            "or",
            "not",
            "insert",
            "into",
            "values",
            "delete",
            "update",
            "set",
            "create",
            "table",
            "view",
            "drop",
            "index",
            "on",
            "primary",
            "key",
            "int",
            "char",
            "varchar",
            "text",
            "date",
            "time",
            "datetime",
            "null",
            "is",
            "like",
            "order",
            "by",
            "as",
            "inner",
            "left",
            "right",
            "outer",
            "join",
            "union",
            "all",
            "exists",
            "case",
            "when",
            "then",
            "else",
            "end",
            "in",
            "between",
            "limit",
            "offset",
            "asc",
            "desc",
            "vector",
            "using",
        }
    )

    def __init__(self, sql: str) -> None:
        """SQL文を解析するための字句解析器"""
        self.sql = sql
        self.tokens = deque(_tokenize(sql))
        self.current_token_index = 0
        self.current_token: Optional[str] = None
        self.next_token()

    def match_delimiter(self, delimiter: str) -> bool:
        """指定されたデリミタと現在のトークンが一致するかどうかを返す"""

        return self.current_token == delimiter.lower() or (delimiter == "*" and self.current_token == delimiter)

    def match_int_constant(self) -> bool:
        """現在のトークンが整数定数と一致するかどうかを返す"""
        if self.current_token is None:
            return False

        return self.current_token.isdigit()

    def match_string_constant(self) -> bool:
        """現在のトークンが文字列定数と一致するかどうかを返す"""

        if self.current_token is None:
            return False
        return self.current_token.startswith("'") and self.current_token.endswith("'")

    def match_keyword(self, keyword: str) -> bool:
        """指定されたキーワードと現在のトークンが一致するかどうかを返す"""
        if self.current_token is None:
            return False
        return self.current_token.lower() == keyword.lower()

    def match_id(self) -> bool:
        """現在のトークンが識別子かどうかを返す"""
        if self.current_token is None:
            return False

        return self.current_token.isidentifier() and self.current_token not in self.KEYWORDS

    def eat_delimiter(self, delimiter: str) -> None:
        """指定されたデリミタを消費"""
        if not self.match_delimiter(delimiter):
            raise BadSyntaxException(f"Expected {delimiter}, but not found {self.current_token}")

        self.next_token()

    def eat_int_constant(self) -> int:
        """整数定数を消費"""
        if not self.match_int_constant():
            raise BadSyntaxException(f"Expected integer constant, but found {self.current_token}")

        if self.current_token is None:
            raise BadSyntaxException("Unexpected end of input")

        try:
            value = int(self.current_token)
            self.next_token()
            return value
        except ValueError:
            raise BadSyntaxException(f"Invalid integer format: {self.current_token}")

    def eat_string_constant(self) -> str | None:
        """文字列定数を消費"""
        if not self.match_string_constant():
            raise BadSyntaxException(f"Expected string constant, but found {self.current_token}")

        value = self.current_token
        # クォートを取り除く（最初と最後の文字を削除）
        if value and len(value) >= 2:
            value = value[1:-1]
        self.next_token()
        return value

    def eat_keyword(self, keyword: str) -> None:
        """指定されたキーワードを消費"""
        if self.current_token is None:
            raise BadSyntaxException("Expected keyword, but got end of input")

        if self.current_token.lower() != keyword.lower():
            raise BadSyntaxException(f"Expected {keyword}, but not found {self.current_token}")

        self.next_token()

    def eat_id(self) -> str:
        """識別子を消費"""
        if not self.match_id() or self.current_token is None:
            raise BadSyntaxException(f"Expected identifier, but found {self.current_token}")

        value = self.current_token
        self.next_token()
        return value

    def next_token(self) -> None:
        """次のトークンに進む"""
        if self.tokens:
            self.current_token = self.tokens.popleft()
        else:
            self.current_token = None

    def match_distance_operator(self) -> bool:
        """現在のトークンが距離演算子と一致するかどうかを返す"""
        return self.current_token == "<=>"

    def eat_distance_operator(self) -> str:
        """距離演算子を消費"""

        if not self.match_distance_operator():
            raise BadSyntaxException(f"Expected distance operator '<=>', but not found {self.current_token}")

        if self.current_token is None:
            raise BadSyntaxException("Expected distance operator '<=>', but got end of input")

        value = self.current_token
        self.next_token()
        return value
