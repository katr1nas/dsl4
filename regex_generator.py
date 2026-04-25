"""
Lab 4 — Regular Expressions | Variant 2
Course: Formal Languages & Finite Automata
Author: Serghei Barladean

Dynamically interprets regular expressions and generates valid strings.
Supported syntax:
  - Literals        : any character A-Z, 0-9
  - Alternation     : (A|B|C)
  - Optional        : X?          (0 or 1)
  - Kleene star     : X*          (0 to MAX_STAR)
  - One-or-more     : X+          (1 to MAX_STAR)
  - Exact repeat    : X²  X³      (superscript Unicode: ²³⁴⁵)
"""

import random
from dataclasses import dataclass, field
from typing import List, Optional

# ── configuration ────────────────────────────────────────────────────────────
MAX_STAR = 5          # cap for * and + operators
SUPERSCRIPTS = {      # Unicode superscript digit → integer
    '²': 2, '³': 3, '⁴': 4, '⁵': 5,
    '¹': 1, '⁶': 6, '⁷': 7, '⁸': 8, '⁹': 9,
}

# ── AST node types ────────────────────────────────────────────────────────────
@dataclass
class LiteralNode:
    """A single character to emit as-is."""
    char: str

    def __repr__(self):
        return f"Literal('{self.char}')"


@dataclass
class GroupNode:
    """Alternation group: picks one alternative at random."""
    alternatives: List[List]   # list of sequences; each sequence = list of nodes

    def __repr__(self):
        opts = ' | '.join(''.join(repr(n) for n in alt) for alt in self.alternatives)
        return f"Group({opts})"


@dataclass
class RepeatNode:
    """Repeat an inner node between min_count and max_count times."""
    node: object
    min_count: int
    max_count: int

    def __repr__(self):
        return f"Repeat({self.node}, {self.min_count}..{self.max_count})"


# ── parser ────────────────────────────────────────────────────────────────────
class RegexParser:
    """
    Recursive-descent parser for our mini-regex language.

    Grammar (informally):
        sequence  ::= atom quantifier?  ( atom quantifier? ) *
        atom      ::= '(' alternation ')'  |  literal_char
        alternation ::= sequence ( '|' sequence ) *
        quantifier ::= '?' | '*' | '+' | superscript_digit
    """

    def __init__(self, pattern: str):
        self.src = pattern
        self.pos = 0

    # ── helpers ───────────────────────────────────────────────────────────────
    def _peek(self) -> Optional[str]:
        return self.src[self.pos] if self.pos < len(self.src) else None

    def _consume(self) -> str:
        ch = self.src[self.pos]
        self.pos += 1
        return ch

    # ── public entry ──────────────────────────────────────────────────────────
    def parse(self) -> List:
        """Parse the full pattern and return a list of AST nodes (a sequence)."""
        nodes = self._parse_sequence()
        if self.pos < len(self.src):
            raise SyntaxError(
                f"Unexpected character at pos {self.pos}: '{self._peek()}'"
            )
        return nodes

    # ── internal productions ──────────────────────────────────────────────────
    def _parse_sequence(self) -> List:
        """Parse a sequence of atoms (stopping at ')' or end of input)."""
        nodes = []
        while self.pos < len(self.src) and self._peek() not in (')', ):
            # Stop on '|' only when we're inside a group (caller handles it)
            if self._peek() == '|':
                break
            atom = self._parse_atom()
            atom = self._parse_quantifier(atom)
            nodes.append(atom)
        return nodes

    def _parse_atom(self):
        """Parse a group '(...)' or a single literal character."""
        if self._peek() == '(':
            return self._parse_group()
        # anything else is a literal
        return LiteralNode(self._consume())

    def _parse_group(self):
        """Parse '(' sequence ( '|' sequence )* ')'."""
        self._consume()          # consume '('
        alternatives = []
        seq = self._parse_sequence()
        alternatives.append(seq)
        while self._peek() == '|':
            self._consume()      # consume '|'
            alternatives.append(self._parse_sequence())
        if self._peek() != ')':
            raise SyntaxError(
                f"Expected ')' at pos {self.pos}, got '{self._peek()}'"
            )
        self._consume()          # consume ')'
        return GroupNode(alternatives)

    def _parse_quantifier(self, node):
        """Wrap node in a RepeatNode if followed by a quantifier symbol."""
        ch = self._peek()
        if ch is None:
            return node
        if ch == '?':
            self._consume()
            return RepeatNode(node, 0, 1)
        if ch == '*':
            self._consume()
            return RepeatNode(node, 0, MAX_STAR)
        if ch == '+':
            self._consume()
            return RepeatNode(node, 1, MAX_STAR)
        if ch in SUPERSCRIPTS:
            self._consume()
            n = SUPERSCRIPTS[ch]
            return RepeatNode(node, n, n)
        return node


# ── generator ─────────────────────────────────────────────────────────────────
def generate(nodes: List, *, trace: Optional[List[str]] = None) -> str:
    """
    Walk an AST (list of nodes) and produce a valid string.

    Args:
        nodes: AST produced by RegexParser.parse()
        trace: if a list is supplied, human-readable processing steps are
               appended to it (bonus objective).

    Returns:
        A string that matches the original regular expression.
    """
    parts: List[str] = []
    for node in nodes:
        _generate_node(node, parts, trace)
    return ''.join(parts)


def _generate_node(node, parts: List[str], trace: Optional[List[str]]):
    """Recursively generate from a single AST node."""
    if isinstance(node, LiteralNode):
        parts.append(node.char)
        if trace is not None:
            trace.append(f"  Emit literal  → '{node.char}'")

    elif isinstance(node, GroupNode):
        idx = random.randrange(len(node.alternatives))
        chosen = node.alternatives[idx]
        if trace is not None:
            opts_str = ' | '.join(
                ''.join(c.char if isinstance(c, LiteralNode) else '...'
                        for c in alt)
                for alt in node.alternatives
            )
            trace.append(
                f"  Group ({opts_str}) → chose alternative #{idx + 1}"
            )
        for child in chosen:
            _generate_node(child, parts, trace)

    elif isinstance(node, RepeatNode):
        count = random.randint(node.min_count, node.max_count)
        if trace is not None:
            trace.append(
                f"  Repeat [{node.min_count}..{node.max_count}] → "
                f"repeat {count} time(s)"
            )
        for _ in range(count):
            _generate_node(node.node, parts, trace)

    else:
        raise TypeError(f"Unknown AST node type: {type(node)}")


# ── convenience function ──────────────────────────────────────────────────────
def generate_from_pattern(pattern: str, *, with_trace: bool = False):
    """
    Parse a pattern string and generate one valid string from it.

    Args:
        pattern:    Regex string (e.g. "M?N²(O|P)³Q*R*")
        with_trace: If True, also return the step-by-step trace list.

    Returns:
        result (str)  –– or  (result, trace) if with_trace=True
    """
    parser = RegexParser(pattern)
    ast = parser.parse()
    if with_trace:
        steps: List[str] = [f"Parsing: {pattern!r}"]
        result = generate(ast, trace=steps)
        steps.append(f"  ─────────────────────────")
        steps.append(f"  Result: '{result}'")
        return result, steps
    return generate(ast)
