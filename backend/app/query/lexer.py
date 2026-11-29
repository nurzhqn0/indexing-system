from dataclasses import dataclass

from app.query.errors import QuerySyntaxError

MAX_LEN = 1000
_OPS = (">=", "<=", "=", ">", "<")


@dataclass(frozen=True)
class Token:
    kind: str    # WORD STRING LPAREN RPAREN OP EOF
    value: str
    pos: int


def tokenize(q: str) -> list[Token]:
    if len(q) > MAX_LEN:
        raise QuerySyntaxError(f"query longer than {MAX_LEN} characters", MAX_LEN)
    out, i, n = [], 0, len(q)
    while i < n:
        c = q[i]
        if c.isspace():
            i += 1
        elif c == "(":
            out.append(Token("LPAREN", c, i)); i += 1
        elif c == ")":
            out.append(Token("RPAREN", c, i)); i += 1
        elif c == '"':
            j = q.find('"', i + 1)
            if j < 0:
                raise QuerySyntaxError("unterminated phrase", i)
            out.append(Token("STRING", q[i + 1:j], i)); i = j + 1
        elif any(q.startswith(op, i) for op in _OPS):
            op = next(op for op in _OPS if q.startswith(op, i))
            out.append(Token("OP", op, i)); i += len(op)
        else:
            j = i
            while j < n and not q[j].isspace() and q[j] not in '()"=<>':
                j += 1
            out.append(Token("WORD", q[i:j], i)); i = j
    out.append(Token("EOF", "", n))
    return out
