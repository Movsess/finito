"""Finito — a small language for deterministic finite automata and transducers."""

from .checker import check
from .interpreter import Interpreter, Machine
from .parser import parse

__all__ = ["parse", "check", "Interpreter", "Machine"]
