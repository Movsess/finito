"""Command line interface: `python -m finito [--trace] [--dot] file.fa`."""

import argparse
import sys

from .checker import check
from .dot import program_to_dot
from .errors import FinitoError
from .interpreter import Interpreter
from .parser import parse


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="finito",
        description="Interpreter for the Finito finite-automata language.",
    )
    ap.add_argument("file", help="source file (.fa)")
    ap.add_argument("--trace", action="store_true", help="print every transition taken")
    ap.add_argument("--dot", action="store_true", help="print Graphviz DOT instead of running")
    args = ap.parse_args(argv)

    try:
        with open(args.file, encoding="utf-8") as f:
            source = f.read()
    except OSError as e:
        print(f"finito: {e}", file=sys.stderr)
        return 2

    try:
        program = parse(source)
    except FinitoError as e:
        print(f"{args.file}:{e}", file=sys.stderr)
        return 1

    diagnostics = check(program)
    for d in diagnostics:
        print(f"{args.file}:{d}", file=sys.stderr)
    if any(d.severity == "error" for d in diagnostics):
        return 1

    if args.dot:
        print(program_to_dot(program))
        return 0

    try:
        Interpreter(program, trace=args.trace).execute()
    except FinitoError as e:
        print(f"{args.file}:{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
