"""Semantic analysis.

Errors (program is rejected):
    * two automata with the same name
    * a state declared twice
    * start / accept / transition states that were never declared
    * input symbol that is not exactly one character
    * Recognizer without `accept`, or Modifier with `accept`
    * Recognizer transition with output, or Modifier transition without output
    * nondeterminism: two transitions from the same state on the same symbol
    * `run` of an unknown automaton
    * a Recognizer that is not the last automaton of a `run` pipeline
Warnings (program still runs):
    * unreachable states
    * the same accept state listed twice
"""

from collections import defaultdict, deque
from dataclasses import dataclass

from .ast import Automaton, Program, Run


@dataclass(frozen=True)
class Diagnostic:
    severity: str  # "error" or "warning"
    message: str
    line: int
    col: int

    def __str__(self):
        return f"{self.line}:{self.col}: {self.severity}: {self.message}"


class Checker:
    def __init__(self):
        self.diagnostics = []

    def error(self, message, node):
        self.diagnostics.append(Diagnostic("error", message, node.line, node.col))

    def warning(self, message, node):
        self.diagnostics.append(Diagnostic("warning", message, node.line, node.col))

    @property
    def has_errors(self):
        return any(d.severity == "error" for d in self.diagnostics)

    def check(self, program: Program):
        table = {}
        for aut in program.automata:
            if aut.name.value in table:
                first = table[aut.name.value].name
                self.error(
                    f"automaton '{aut.name}' is already defined at {first.line}:{first.col}",
                    aut.name,
                )
            else:
                table[aut.name.value] = aut
            self.check_automaton(aut)
        for run in program.runs:
            self.check_run(run, table)
        return self.diagnostics

    def check_automaton(self, aut: Automaton):
        declared = set()
        for state in aut.states:
            if state.value in declared:
                self.error(f"state '{state}' is declared twice in '{aut.name}'", state)
            declared.add(state.value)

        def require_declared(state):
            if state.value not in declared:
                self.error(f"state '{state}' is not declared in '{aut.name}'", state)

        require_declared(aut.start)

        if aut.kind == "Recognizer":
            if aut.accept is None:
                self.error(f"Recognizer '{aut.name}' must declare accept states", aut.name)
            else:
                seen_accept = set()
                for state in aut.accept:
                    require_declared(state)
                    if state.value in seen_accept:
                        self.warning(f"accept state '{state}' is listed twice", state)
                    seen_accept.add(state.value)
        elif aut.accept is not None:
            self.error(f"Modifier '{aut.name}' cannot declare accept states", aut.accept[0])

        seen = {}
        edges = defaultdict(set)
        for t in aut.transitions:
            require_declared(t.src)
            require_declared(t.dst)
            if len(t.symbol.value) != 1:
                self.error(
                    f"input symbol {t.symbol.value!r} must be exactly one character", t.symbol
                )
            if aut.kind == "Recognizer" and t.output is not None:
                self.error("Recognizer transitions cannot write output; use Modifier", t.output)
            if aut.kind == "Modifier" and t.output is None:
                self.error("Modifier transitions must specify output with '/'", t.symbol)

            key = (t.src.value, t.symbol.value)
            if key in seen:
                first = seen[key]
                self.error(
                    f"nondeterministic: transition from '{t.src}' on {t.symbol.value!r} "
                    f"already defined at {first.line}:{first.col}",
                    t.symbol,
                )
            else:
                seen[key] = t.symbol
            edges[t.src.value].add(t.dst.value)

        reachable = self._reachable(aut.start.value, edges)
        for state in aut.states:
            if state.value not in reachable:
                self.warning(f"state '{state}' is unreachable from start", state)

    @staticmethod
    def _reachable(start, edges):
        seen = {start}
        queue = deque([start])
        while queue:
            for nxt in edges[queue.popleft()]:
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        return seen

    def check_run(self, run: Run, table):
        last = len(run.names) - 1
        for i, name in enumerate(run.names):
            aut = table.get(name.value)
            if aut is None:
                self.error(f"unknown automaton '{name}'", name)
                continue
            if aut.kind == "Recognizer" and i != last:
                self.error(
                    f"Recognizer '{name}' produces no tape and must be last in the pipeline",
                    name,
                )


def check(program: Program):
    checker = Checker()
    checker.check(program)
    return checker.diagnostics
