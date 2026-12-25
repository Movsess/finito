"""Recursive-descent parser for Finito.

Grammar (EBNF):

    program     = { automaton | run } ;
    automaton   = ( "Recognizer" | "Modifier" ) IDENT "{" body "}" ;
    body        = "states" ":" idlist ";"
                  "start"  ":" IDENT  ";"
                  [ "accept" ":" idlist ";" ]
                  { transition } ;
    idlist      = IDENT { "," IDENT } ;
    transition  = IDENT "--" STRING [ "/" STRING ] "->" IDENT ";" ;
    run         = "run" IDENT { "," IDENT } "on" STRING ";" ;
"""

from .ast import Automaton, Name, Program, Run, Transition
from .errors import ParseError
from .lexer import Token, tokenize


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    @property
    def cur(self) -> Token:
        return self.tokens[self.pos]

    def check(self, kind, value=None):
        tok = self.cur
        return tok.kind == kind and (value is None or tok.value == value)

    def expect(self, kind, value=None) -> Token:
        if not self.check(kind, value):
            expected = f"'{value}'" if value else kind.lower()
            raise ParseError(
                f"expected {expected} but found {self.cur.describe()}",
                self.cur.line,
                self.cur.col,
            )
        tok = self.cur
        self.pos += 1
        return tok

    def name(self, kind="IDENT") -> Name:
        tok = self.expect(kind)
        return Name(tok.value, tok.line, tok.col)

    # program = { automaton | run }
    def parse_program(self) -> Program:
        program = Program()
        while not self.check("EOF"):
            if self.check("KEYWORD", "Recognizer") or self.check("KEYWORD", "Modifier"):
                program.automata.append(self.parse_automaton())
            elif self.check("KEYWORD", "run"):
                program.runs.append(self.parse_run())
            else:
                raise ParseError(
                    f"expected 'Recognizer', 'Modifier' or 'run' but found {self.cur.describe()}",
                    self.cur.line,
                    self.cur.col,
                )
        return program

    def parse_automaton(self) -> Automaton:
        kind = self.expect("KEYWORD").value
        name = self.name()
        self.expect("LBRACE")

        self.expect("KEYWORD", "states")
        self.expect("COLON")
        states = self.parse_idlist()
        self.expect("SEMI")

        self.expect("KEYWORD", "start")
        self.expect("COLON")
        start = self.name()
        self.expect("SEMI")

        accept = None
        if self.check("KEYWORD", "accept"):
            self.pos += 1
            self.expect("COLON")
            accept = self.parse_idlist()
            self.expect("SEMI")

        transitions = []
        while not self.check("RBRACE"):
            transitions.append(self.parse_transition())
        self.expect("RBRACE")

        return Automaton(kind, name, states, start, accept, transitions)

    def parse_idlist(self):
        names = [self.name()]
        while self.check("COMMA"):
            self.pos += 1
            names.append(self.name())
        return names

    # transition = IDENT "--" STRING [ "/" STRING ] "->" IDENT ";"
    def parse_transition(self) -> Transition:
        src = self.name()
        self.expect("DASH")
        symbol = self.name("STRING")
        output = None
        if self.check("SLASH"):
            self.pos += 1
            output = self.name("STRING")
        self.expect("ARROW")
        dst = self.name()
        self.expect("SEMI")
        return Transition(src, symbol, output, dst)

    # run = "run" IDENT { "," IDENT } "on" STRING ";"
    def parse_run(self) -> Run:
        kw = self.expect("KEYWORD", "run")
        names = self.parse_idlist()
        self.expect("KEYWORD", "on")
        tape = self.name("STRING")
        self.expect("SEMI")
        return Run(names, tape, kw.line, kw.col)


def parse(text: str) -> Program:
    return Parser(tokenize(text)).parse_program()
