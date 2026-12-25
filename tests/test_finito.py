import unittest

from finito.checker import check
from finito.errors import ExecutionError, LexError, ParseError
from finito.interpreter import Interpreter, Machine
from finito.lexer import tokenize
from finito.parser import parse

EVEN_ZEROS = """
Recognizer EvenZeros {
    states: even, odd;
    start:  even;
    accept: even;
    even -- '0' -> odd;
    even -- '1' -> even;
    odd  -- '0' -> even;
    odd  -- '1' -> odd;
}
"""

INVERT = """
Modifier Invert {
    states: s;
    start:  s;
    s -- '0' / '1' -> s;
    s -- '1' / '0' -> s;
}
"""


def errors_of(source):
    return [d.message for d in check(parse(source)) if d.severity == "error"]


def warnings_of(source):
    return [d.message for d in check(parse(source)) if d.severity == "warning"]


def run_program(source):
    out = []
    Interpreter(parse(source), write=out.append).execute()
    return out


class LexerTests(unittest.TestCase):
    def test_tokens_and_positions(self):
        toks = tokenize("q0 -- 'a' -> q1; # comment\nrun")
        kinds = [t.kind for t in toks]
        self.assertEqual(
            kinds, ["IDENT", "DASH", "STRING", "ARROW", "IDENT", "SEMI", "KEYWORD", "EOF"]
        )
        self.assertEqual((toks[-2].line, toks[-2].col), (2, 1))

    def test_string_escapes(self):
        self.assertEqual(tokenize(r'"a\n\"b"')[0].value, 'a\n"b')

    def test_unterminated_string(self):
        with self.assertRaises(LexError):
            tokenize("'abc")

    def test_unexpected_character(self):
        with self.assertRaises(LexError) as cm:
            tokenize("q0 @ q1")
        self.assertEqual((cm.exception.line, cm.exception.col), (1, 4))


class ParserTests(unittest.TestCase):
    def test_parses_automaton(self):
        program = parse(EVEN_ZEROS)
        aut = program.automata[0]
        self.assertEqual(aut.kind, "Recognizer")
        self.assertEqual(aut.name.value, "EvenZeros")
        self.assertEqual([s.value for s in aut.states], ["even", "odd"])
        self.assertEqual(len(aut.transitions), 4)
        self.assertIsNone(aut.transitions[0].output)

    def test_parses_modifier_output_and_pipeline(self):
        program = parse(INVERT + 'run Invert, Invert on "01";')
        self.assertEqual(program.automata[0].transitions[0].output.value, "1")
        run = program.runs[0]
        self.assertEqual([n.value for n in run.names], ["Invert", "Invert"])
        self.assertEqual(run.tape.value, "01")

    def test_missing_semicolon_reports_position(self):
        with self.assertRaises(ParseError) as cm:
            parse("Recognizer A {\n  states: a\n  start: a;\n}")
        self.assertEqual((cm.exception.line, cm.exception.col), (3, 3))

    def test_keyword_cannot_be_state_name(self):
        with self.assertRaises(ParseError):
            parse("Recognizer A { states: start; start: start; accept: start; }")


class CheckerTests(unittest.TestCase):
    def test_valid_program_has_no_diagnostics(self):
        self.assertEqual(check(parse(EVEN_ZEROS + INVERT + 'run Invert, EvenZeros on "0";')), [])

    def test_nondeterminism(self):
        src = """Recognizer A { states: a; start: a; accept: a;
                   a -- 'x' -> a; a -- 'x' -> a; }"""
        self.assertTrue(any("nondeterministic" in m for m in errors_of(src)))

    def test_undeclared_states(self):
        src = "Recognizer A { states: a; start: b; accept: c; a -- 'x' -> d; }"
        msgs = errors_of(src)
        for state in "bcd":
            self.assertTrue(any(f"'{state}' is not declared" in m for m in msgs), msgs)

    def test_symbol_length(self):
        src = "Recognizer A { states: a; start: a; accept: a; a -- 'xy' -> a; }"
        self.assertTrue(any("exactly one character" in m for m in errors_of(src)))

    def test_kind_specific_rules(self):
        self.assertTrue(any("must declare accept" in m for m in errors_of(
            "Recognizer A { states: a; start: a; }")))
        self.assertTrue(any("cannot declare accept" in m for m in errors_of(
            "Modifier A { states: a; start: a; accept: a; }")))
        self.assertTrue(any("must specify output" in m for m in errors_of(
            "Modifier A { states: a; start: a; a -- 'x' -> a; }")))
        self.assertTrue(any("cannot write output" in m for m in errors_of(
            "Recognizer A { states: a; start: a; accept: a; a -- 'x' / 'y' -> a; }")))

    def test_duplicate_automaton_and_unknown_run(self):
        msgs = errors_of(EVEN_ZEROS + EVEN_ZEROS + 'run Nope on "";')
        self.assertTrue(any("already defined" in m for m in msgs))
        self.assertTrue(any("unknown automaton 'Nope'" in m for m in msgs))

    def test_recognizer_must_be_last(self):
        msgs = errors_of(EVEN_ZEROS + INVERT + 'run EvenZeros, Invert on "0";')
        self.assertTrue(any("must be last" in m for m in msgs))

    def test_unreachable_warning(self):
        src = "Recognizer A { states: a, b; start: a; accept: a; a -- 'x' -> a; }"
        self.assertEqual(errors_of(src), [])
        self.assertTrue(any("'b' is unreachable" in m for m in warnings_of(src)))


class InterpreterTests(unittest.TestCase):
    def test_recognizer(self):
        m = Machine(parse(EVEN_ZEROS).automata[0])
        self.assertTrue(m.accepts(m.run("")))
        self.assertTrue(m.accepts(m.run("1001")))
        self.assertFalse(m.accepts(m.run("1000")))

    def test_recognizer_rejects_when_stuck(self):
        m = Machine(parse(EVEN_ZEROS).automata[0])
        result = m.run("10x")
        self.assertTrue(result.stuck)
        self.assertFalse(m.accepts(result))

    def test_modifier_output(self):
        src = """Modifier Squeeze { states: s; start: s;
                   s -- ' ' / "" -> s; s -- 'a' / "aa" -> s; }"""
        m = Machine(parse(src).automata[0])
        self.assertEqual(m.run("a a").output, "aaaa")

    def test_pipeline(self):
        out = run_program(EVEN_ZEROS + INVERT + 'run Invert, EvenZeros on "0110";')
        self.assertEqual(out, ["Invert: '0110' -> '1001'", "EvenZeros: accepted '1001'"])

    def test_modifier_stuck_is_execution_error(self):
        with self.assertRaises(ExecutionError) as cm:
            run_program(INVERT + 'run Invert on "0x1";')
        self.assertIn("stuck in state 's' on symbol 'x'", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
