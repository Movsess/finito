"""Error types used across all phases of Finito."""


class FinitoError(Exception):
    """Base class for all errors that carry a source position."""

    def __init__(self, message, line=None, col=None):
        self.message = message
        self.line = line
        self.col = col
        super().__init__(str(self))

    def __str__(self):
        if self.line is None:
            return self.message
        return f"{self.line}:{self.col}: {self.message}"


class LexError(FinitoError):
    """Raised by the lexer on an invalid character or literal."""


class ParseError(FinitoError):
    """Raised by the parser when the token stream does not match the grammar."""


class ExecutionError(FinitoError):
    """Raised by the interpreter, e.g. when a Modifier gets stuck."""
