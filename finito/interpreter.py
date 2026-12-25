"""Interpreter: executes `run` statements of a checked program."""

from dataclasses import dataclass, field
from typing import List, Optional

from .ast import Automaton, Program, Run
from .errors import ExecutionError


@dataclass(frozen=True)
class Step:
    state: str
    symbol: str
    next_state: Optional[str]  # None when the machine is stuck
    output: Optional[str]


@dataclass
class Result:
    final_state: str
    stuck: bool
    output: str
    steps: List[Step] = field(default_factory=list)


class Machine:
    """Executable form of an Automaton: a transition table keyed by (state, symbol)."""

    def __init__(self, aut: Automaton):
        self.aut = aut
        self.name = aut.name.value
        self.kind = aut.kind
        self.start = aut.start.value
        self.accept = {s.value for s in aut.accept} if aut.accept else set()
        self.table = {
            (t.src.value, t.symbol.value): (t.dst.value, t.output.value if t.output else "")
            for t in aut.transitions
        }

    def run(self, tape: str) -> Result:
        state = self.start
        out = []
        steps = []
        for ch in tape:
            entry = self.table.get((state, ch))
            if entry is None:
                steps.append(Step(state, ch, None, None))
                return Result(state, True, "".join(out), steps)
            nxt, written = entry
            steps.append(Step(state, ch, nxt, written))
            out.append(written)
            state = nxt
        return Result(state, False, "".join(out), steps)

    def accepts(self, result: Result) -> bool:
        return not result.stuck and result.final_state in self.accept


class Interpreter:
    def __init__(self, program: Program, trace=False, write=print):
        self.machines = {a.name.value: Machine(a) for a in program.automata}
        self.program = program
        self.trace = trace
        self.write = write

    def execute(self):
        for run in self.program.runs:
            self.execute_run(run)

    def execute_run(self, run: Run):
        tape = run.tape.value
        for name in run.names:
            machine = self.machines[name.value]
            result = machine.run(tape)
            if self.trace:
                self._print_trace(machine, result)

            if machine.kind == "Recognizer":
                verdict = "accepted" if machine.accepts(result) else "rejected"
                self.write(f"{machine.name}: {verdict} {tape!r}")
            else:
                if result.stuck:
                    step = result.steps[-1]
                    raise ExecutionError(
                        f"Modifier '{machine.name}' is stuck in state '{step.state}' "
                        f"on symbol {step.symbol!r}",
                        run.line,
                        run.col,
                    )
                self.write(f"{machine.name}: {tape!r} -> {result.output!r}")
                tape = result.output

    def _print_trace(self, machine: Machine, result: Result):
        self.write(f"  [{machine.name}] start in {machine.start}")
        for step in result.steps:
            if step.next_state is None:
                self.write(f"  [{machine.name}] {step.state} --{step.symbol!r}--> (no transition)")
            elif machine.kind == "Modifier":
                self.write(
                    f"  [{machine.name}] {step.state} --{step.symbol!r}/{step.output!r}--> {step.next_state}"
                )
            else:
                self.write(f"  [{machine.name}] {step.state} --{step.symbol!r}--> {step.next_state}")
