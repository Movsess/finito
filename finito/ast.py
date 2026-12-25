"""Abstract syntax tree for Finito programs."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class Name:
    """An identifier or literal together with its source position."""

    value: str
    line: int
    col: int

    def __str__(self):
        return self.value


@dataclass
class Transition:
    src: Name
    symbol: Name              # exactly one character (checked semantically)
    output: Optional[Name]    # only for Modifier: string written to the output tape
    dst: Name


@dataclass
class Automaton:
    kind: str                 # "Recognizer" or "Modifier"
    name: Name
    states: List[Name]
    start: Name
    accept: Optional[List[Name]]
    transitions: List[Transition]


@dataclass
class Run:
    """`run A, B, C on "tape";` — feeds the tape through the automata in order."""

    names: List[Name]
    tape: Name
    line: int
    col: int


@dataclass
class Program:
    automata: List[Automaton] = field(default_factory=list)
    runs: List[Run] = field(default_factory=list)
