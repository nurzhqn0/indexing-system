from dataclasses import dataclass


@dataclass(frozen=True)
class Term:
    raw: str    # as typed (without quotes and trailing '*')
    norm: str   # app.normalize.normalize(raw), never empty
    kind: str   # "word" | "phrase" | "prefix"
    pos: int


@dataclass(frozen=True)
class Field:
    name: str   # canonical field name, a key of compiler.FIELDS
    expr: object
    pos: int


@dataclass(frozen=True)
class Year:
    op: str     # one of = > < >= <=
    year: int
    pos: int


@dataclass(frozen=True)
class And:
    items: tuple


@dataclass(frozen=True)
class Or:
    items: tuple


@dataclass(frozen=True)
class Not:
    item: object


def leaves(node):
    """Yield every Term below node."""
    if isinstance(node, Term):
        yield node
    elif isinstance(node, (And, Or)):
        for it in node.items:
            yield from leaves(it)
    elif isinstance(node, Not):
        yield from leaves(node.item)
    elif isinstance(node, Field):
        yield from leaves(node.expr)
