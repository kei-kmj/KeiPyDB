class BadSyntaxException(Exception):

    def __init__(self, message: str = "Query has incorrect syntax") -> None:
        super().__init__(message)
