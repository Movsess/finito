"""Lexical analysis: turns source text into a list of tokens.

Token kinds:
    KEYWORD  Recognizer Modifier states start accept run on
    IDENT    letters, digits and '_' (not starting with a digit)
    STRING   '...' or "..." with escapes \\n \\t \\\\ \\' \\"
    LBRACE RBRACE COLON SEMI COMMA SLASH DASH(--) ARROW(->)
    EOF
Comments start with '#' and run to the end of the line.
"""

from dataclasses import dataclass

from .errors import LexError

KEYWORDS = {"Recognizer", "Modifier", "states", "start", "accept", "run", "on"}

PUNCTUATION = {
    "{": "LBRACE",
    "}": "RBRACE",
    ":": "COLON",
    ";": "SEMI",
    ",": "COMMA",
    "/": "SLASH",
}

ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", "'": "'", '"': '"'}


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    col: int

    def describe(self):
        if self.kind == "EOF":
            return "end of input"
        if self.kind == "STRING":
            return f"string {self.value!r}"
        return f"'{self.value}'"


def tokenize(text):
    tokens = []
    i, line, col = 0, 1, 1
    n = len(text)

    def advance(count=1):
        nonlocal i, line, col
        for _ in range(count):
            if text[i] == "\n":
                line += 1
                col = 1
            else:
                col += 1
            i += 1

    while i < n:
        ch = text[i]

        if ch.isspace():
            advance()
            continue

        if ch == "#":
            while i < n and text[i] != "\n":
                advance()
            continue

        start_line, start_col = line, col

        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            word = text[i:j]
            kind = "KEYWORD" if word in KEYWORDS else "IDENT"
            tokens.append(Token(kind, word, start_line, start_col))
            advance(j - i)
            continue

        if ch in "'\"":
            quote = ch
            advance()
            buf = []
            while True:
                if i >= n or text[i] == "\n":
                    raise LexError("unterminated string literal", start_line, start_col)
                c = text[i]
                if c == quote:
                    advance()
                    break
                if c == "\\":
                    advance()
                    if i >= n or text[i] not in ESCAPES:
                        raise LexError("invalid escape sequence", line, col)
                    buf.append(ESCAPES[text[i]])
                    advance()
                    continue
                buf.append(c)
                advance()
            tokens.append(Token("STRING", "".join(buf), start_line, start_col))
            continue

        if text.startswith("--", i):
            tokens.append(Token("DASH", "--", start_line, start_col))
            advance(2)
            continue

        if text.startswith("->", i):
            tokens.append(Token("ARROW", "->", start_line, start_col))
            advance(2)
            continue

        if ch in PUNCTUATION:
            tokens.append(Token(PUNCTUATION[ch], ch, start_line, start_col))
            advance()
            continue

        raise LexError(f"unexpected character {ch!r}", line, col)

    tokens.append(Token("EOF", "", line, col))
    return tokens
