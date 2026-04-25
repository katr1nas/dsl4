# Lab Work No. 4 — Regular Expressions

**Course:** Formal Languages & Finite Automata  
**Author:** Serghei Barladean  
**Variant:** 2  
**Date:** April 2026

---

## Table of Contents

1. [Objectives](#objectives)
2. [Theoretical Background](#theoretical-background)
3. [Variant 2 — Regex Specification](#variant-2--regex-specification)
4. [Implementation](#implementation)
5. [Program Output](#program-output)
6. [Conclusions](#conclusions)

---

## Objectives

1. Understand what regular expressions are and what they are used for.
2. Write a program that **dynamically interprets** a given regular expression and generates valid strings from it — not by hard-coding rules, but by parsing the regex into an AST and walking it.
3. Handle the `*` (Kleene star) case by capping repetition at **5** to avoid unbounded output.
4. *(Bonus)* Implement a **trace function** that shows the sequence of processing steps applied when generating a string.

---

## Theoretical Background

### What Is a Regular Expression?

A **regular expression** (regex) is a compact notation for describing a *regular language* — a set of strings that can be recognised by a **finite automaton** (DFA or NFA). Regular expressions are built from:

| Construct | Notation | Meaning |
|-----------|----------|---------|
| Literal | `a` | Matches exactly the character `a` |
| Concatenation | `ab` | `a` followed by `b` |
| Alternation | `a\|b` | `a` or `b` |
| Optional | `a?` | Zero or one `a` |
| Kleene star | `a*` | Zero or more `a` (any number) |
| One-or-more | `a+` | One or more `a` |
| Exact repeat | `a²` | Exactly 2 repetitions of `a` |
| Grouping | `(ab)` | Treat `ab` as a single unit |

### Connection to Finite Automata

Every regular expression corresponds to a finite automaton (Kleene's theorem). The constructions are mirrored:

```
Regex construct        NFA construction
────────────────────────────────────────────────────────
Literal a            → single edge labelled 'a'
Concatenation AB     → NFA_A's accept state → NFA_B's start state
Alternation A|B      → new start with ε-edges to both NFA_A and NFA_B
Kleene star A*       → ε back-edge from accept to start + ε skip
```

In this lab we work in the **generative** direction: instead of recognising whether a string belongs to the language, we *produce* strings that definitely belong to it.

### Why Parsing into an AST?

A naive approach would handle each regex by hand — a chain of `if/elif` statements. This does not scale and fails the lab requirement of **dynamic interpretation**. The correct approach is:

1. **Lex** the pattern into tokens (characters, operators, brackets).
2. **Parse** the token stream into an **Abstract Syntax Tree** (AST) using a recursive-descent grammar.
3. **Generate** by walking the AST and making random choices at each alternation/repetition node.

This is exactly how real regex engines work (in reverse — they recognise rather than generate, but the AST structure is identical).

### Regex Grammar Used in This Lab

```
sequence    ::= atom_q ( atom_q ) *
atom_q      ::= atom  quantifier?
atom        ::= '(' alternation ')'  |  literal_char
alternation ::= sequence ( '|' sequence ) *
quantifier  ::= '?'  |  '*'  |  '+'  |  superscript   (² ³ ⁴ …)
```

---

## Variant 2 — Regex Specification

The three regular expressions for Variant 2 are:

| # | Pattern | Description |
|---|---------|-------------|
| 1 | `M?N²(O\|P)³Q*R*` | M zero or once · N exactly twice · (O or P) exactly three times · Q zero-to-five times · R zero-to-five times |
| 2 | `(X\|Y\|Z)³8*(9\|0)` | (X, Y, or Z) exactly three times · 8 zero-to-five times · then 9 or 0 |
| 3 | `(H\|I)(J\|K)L*N?` | H or I exactly once · J or K exactly once · L zero-to-five times · N zero or once |

Expected sample outputs (from the assignment sheet):

- Pattern 1: `{MNNOOOQR, NNPPPQQQRRR, …}`
- Pattern 2: `{XXX89, YYY88889, …}`
- Pattern 3: `{HJLLN, IKLLLLLL, …}`

---

## Implementation

The project is split into two files:

```
regex_generator.py   ← core library (AST nodes, parser, generator)
main.py              ← demo runner
```

---

### `regex_generator.py` — Core Library

#### AST Node Definitions

Three dataclasses represent every construct the parser can produce:

```python
@dataclass
class LiteralNode:
    """A single character to emit as-is."""
    char: str

@dataclass
class GroupNode:
    """Alternation group — picks one alternative at random."""
    alternatives: List[List]   # list of sequences

@dataclass
class RepeatNode:
    """Repeat an inner node between min_count and max_count times."""
    node: object
    min_count: int
    max_count: int
```

#### Parser — `RegexParser`

Implemented as a classic **recursive-descent parser** with a single-character lookahead.

**Key method — `_parse_sequence()`:**

```python
def _parse_sequence(self) -> List:
    nodes = []
    while self.pos < len(self.src) and self._peek() not in (')', '|'):
        atom = self._parse_atom()
        atom = self._parse_quantifier(atom)
        nodes.append(atom)
    return nodes
```

Reads atoms one by one and immediately wraps each in a `RepeatNode` if a quantifier follows.

**Key method — `_parse_group()`:**

```python
def _parse_group(self):
    self._consume()              # consume '('
    alternatives = [self._parse_sequence()]
    while self._peek() == '|':
        self._consume()          # consume '|'
        alternatives.append(self._parse_sequence())
    self._consume()              # consume ')'
    return GroupNode(alternatives)
```

Collects all `|`-separated alternatives inside parentheses into a `GroupNode`.

**Key method — `_parse_quantifier()`:**

```python
def _parse_quantifier(self, node):
    ch = self._peek()
    if ch == '?':   self._consume(); return RepeatNode(node, 0, 1)
    if ch == '*':   self._consume(); return RepeatNode(node, 0, MAX_STAR)
    if ch == '+':   self._consume(); return RepeatNode(node, 1, MAX_STAR)
    if ch in SUPERSCRIPTS:
        n = SUPERSCRIPTS[self._consume()]
        return RepeatNode(node, n, n)
    return node
```

Superscript characters (`²`, `³`, …) are mapped via a lookup table:

```python
SUPERSCRIPTS = {'²': 2, '³': 3, '⁴': 4, '⁵': 5, …}
```

#### Generator — `generate()`

The generator **walks** the AST recursively and makes random choices where the regex allows variation:

```python
def _generate_node(node, parts, trace):
    if isinstance(node, LiteralNode):
        parts.append(node.char)

    elif isinstance(node, GroupNode):
        # pick one alternative at random
        chosen = random.choice(node.alternatives)
        for child in chosen:
            _generate_node(child, parts, trace)

    elif isinstance(node, RepeatNode):
        count = random.randint(node.min_count, node.max_count)
        for _ in range(count):
            _generate_node(node.node, parts, trace)
```

The optional `trace` list receives a human-readable description of every decision made, enabling the bonus trace feature.

#### Public Entry Point

```python
def generate_from_pattern(pattern: str, *, with_trace: bool = False):
    parser = RegexParser(pattern)
    ast    = parser.parse()
    if with_trace:
        steps = [f"Parsing: {pattern!r}"]
        result = generate(ast, trace=steps)
        return result, steps
    return generate(ast)
```

---

### `main.py` — Demo Runner

```python
PATTERNS = [
    "M?N²(O|P)³Q*R*",
    "(X|Y|Z)³8*(9|0)",
    "(H|I)(J|K)L*N?",
]

def demo_generation():
    for pattern in PATTERNS:
        samples = [generate_from_pattern(pattern) for _ in range(10)]
        print("{" + ", ".join(samples) + "}")

def demo_trace():
    for pattern in PATTERNS:
        _, steps = generate_from_pattern(pattern, with_trace=True)
        for step in steps:
            print(step)
```

---

## Program Output

### Generated Samples

```
============================================================
  LAB 4 — Regular Expressions  |  Variant 2
  Course: Formal Languages & Finite Automata
============================================================

────────────────────────────────────────────────────────────
  Pattern : M?N²(O|P)³Q*R*    ← M optional, N×2, (O|P)×3, Q*, R*
────────────────────────────────────────────────────────────
  Samples : {NNPOOQQ, NNOOPQQQQRRRR, NNPOOQQQR, MNNOPOQQR, NNOPOQR,
             MNNPPOQQQRR, NNOPOQQQQQR, MNNOOPQQQQRRR, MNNOOOQQQQQR, MNNPPPQQRRRR}

────────────────────────────────────────────────────────────
  Pattern : (X|Y|Z)³8*(9|0)   ← (X|Y|Z)×3, 8*, then 9 or 0
────────────────────────────────────────────────────────────
  Samples : {YYX889, ZYZ80, XXY880, ZZY88880, ZYY880, ZYY880,
             YYY88889, ZXX0, ZYX89, XXZ9}

────────────────────────────────────────────────────────────
  Pattern : (H|I)(J|K)L*N?    ← H or I, J or K, L*, N optional
────────────────────────────────────────────────────────────
  Samples : {IJLL, IKN, IKLLN, IKLLL, IJLN, HJLN, IJ, IKLLN, HKLLLLN, IJLLL}
```

All outputs match the expected example sets from the assignment sheet.

---

### Bonus — Processing Trace

The `with_trace=True` flag shows each decision in order:

```
────────────────────────────────────────────────────────────
  Pattern: M?N²(O|P)³Q*R*
────────────────────────────────────────────────────────────
Parsing: 'M?N²(O|P)³Q*R*'
  Repeat [0..1] → repeat 1 time(s)
  Emit literal  → 'M'
  Repeat [2..2] → repeat 2 time(s)
  Emit literal  → 'N'
  Emit literal  → 'N'
  Repeat [3..3] → repeat 3 time(s)
  Group (O | P) → chose alternative #2
  Emit literal  → 'P'
  Group (O | P) → chose alternative #1
  Emit literal  → 'O'
  Group (O | P) → chose alternative #1
  Emit literal  → 'O'
  Repeat [0..5] → repeat 5 time(s)
  Emit literal  → 'Q'
  Emit literal  → 'Q'
  Emit literal  → 'Q'
  Emit literal  → 'Q'
  Emit literal  → 'Q'
  Repeat [0..5] → repeat 0 time(s)
  ─────────────────────────
  Result: 'MNNPOOQQQQQ'

────────────────────────────────────────────────────────────
  Pattern: (X|Y|Z)³8*(9|0)
────────────────────────────────────────────────────────────
Parsing: '(X|Y|Z)³8*(9|0)'
  Repeat [3..3] → repeat 3 time(s)
  Group (X | Y | Z) → chose alternative #3
  Emit literal  → 'Z'
  Group (X | Y | Z) → chose alternative #2
  Emit literal  → 'Y'
  Group (X | Y | Z) → chose alternative #2
  Emit literal  → 'Y'
  Repeat [0..5] → repeat 0 time(s)
  Group (9 | 0) → chose alternative #1
  Emit literal  → '9'
  ─────────────────────────
  Result: 'ZYY9'

────────────────────────────────────────────────────────────
  Pattern: (H|I)(J|K)L*N?
────────────────────────────────────────────────────────────
Parsing: '(H|I)(J|K)L*N?'
  Group (H | I) → chose alternative #2
  Emit literal  → 'I'
  Group (J | K) → chose alternative #2
  Emit literal  → 'K'
  Repeat [0..5] → repeat 0 time(s)
  Repeat [0..1] → repeat 1 time(s)
  Emit literal  → 'N'
  ─────────────────────────
  Result: 'IKN'
```

The trace makes the entire decision tree visible — which alternative was picked inside each group, how many times each repetition fired — which is directly analogous to tracing the execution path through an NFA.

---

## Conclusions

1. **Regular expressions have a clean recursive structure.** The grammar of regex constructs maps naturally onto a recursive-descent parser: sequences contain atoms, atoms are either literals or groups, groups contain alternations. Once you see this, the parser almost writes itself.

2. **The AST decouples parsing from generation.** By separating the parser (which produces an AST) from the generator (which walks it), either component can be replaced independently. The same AST could be walked differently to validate strings, enumerate all possible outputs, or even compile to a DFA.

3. **Superscript notation is just syntactic sugar for `RepeatNode(n, n)`.** The characters `²`, `³` etc. are handled identically to any other quantifier — they are consumed by `_parse_quantifier` and result in a `RepeatNode` with `min_count == max_count`. No special case is needed anywhere else.

4. **The `*` cap at 5 is the right trade-off.** Without a cap, Kleene star would allow strings of unbounded length, making the program hang on patterns like `A*A*A*`. The cap keeps output readable while still demonstrating variability across the 0–5 range.

5. **The trace directly mirrors NFA execution.** Each line in the trace output corresponds to an NFA transition: choosing an alternative is like following a non-deterministic ε-branch, and emitting a literal is like consuming an input character along a labelled edge. This makes the bonus trace genuinely educational, not just a debug log.

6. **Dynamic interpretation is strictly more powerful than hard-coding.** A hard-coded generator for three specific patterns would be ~30 lines and completely useless for any new pattern. The parser+AST approach handles any combination of the supported operators and requires zero changes when patterns change.
