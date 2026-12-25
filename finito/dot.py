"""Export automata as Graphviz DOT graphs."""

from .ast import Automaton, Program


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def automaton_to_dot(aut: Automaton) -> str:
    accept = {s.value for s in aut.accept} if aut.accept else set()
    lines = [
        f"digraph {aut.name} {{",
        "  rankdir=LR;",
        f'  label="{aut.kind} {aut.name}";',
        '  __start [shape=point];',
        f"  __start -> {aut.start};",
    ]
    for state in aut.states:
        shape = "doublecircle" if state.value in accept else "circle"
        lines.append(f"  {state} [shape={shape}];")
    for t in aut.transitions:
        label = _escape(t.symbol.value)
        if t.output is not None:
            label += " / " + _escape(t.output.value)
        lines.append(f'  {t.src} -> {t.dst} [label="{label}"];')
    lines.append("}")
    return "\n".join(lines)


def program_to_dot(program: Program) -> str:
    return "\n\n".join(automaton_to_dot(a) for a in program.automata)
