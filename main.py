"""
Lab 4 — Regular Expressions | Variant 2
Demo / test runner
"""

from regex_generator import generate_from_pattern

# ── Variant 2 patterns ────────────────────────────────────────────────────────
PATTERNS = [
    "M?N²(O|P)³Q*R*",
    "(X|Y|Z)³8*(9|0)",
    "(H|I)(J|K)L*N?",
]

PATTERN_DESCRIPTIONS = [
    "M?N²(O|P)³Q*R*    ← M optional, N×2, (O|P)×3, Q*, R*",
    "(X|Y|Z)³8*(9|0)   ← (X|Y|Z)×3, 8*, then 9 or 0",
    "(H|I)(J|K)L*N?    ← H or I, J or K, L*, N optional",
]

SAMPLES_PER_PATTERN = 10
DIVIDER = "─" * 60


def demo_generation():
    print("  LAB 4 — Regular Expressions  |  Variant 2")
    print("  Course: Formal Languages & Finite Automata")
    for pattern, desc in zip(PATTERNS, PATTERN_DESCRIPTIONS):
        print(f"\n{DIVIDER}")
        print(f"  Pattern : {desc}")
        print(DIVIDER)
        samples = [generate_from_pattern(pattern) for _ in range(SAMPLES_PER_PATTERN)]
        print("  Samples : {" + ", ".join(samples) + "}")


def demo_trace():
    print("  BONUS — Step-by-step processing trace")

    for pattern in PATTERNS:
        print(f"\n{DIVIDER}")
        print(f"  Pattern: {pattern}")
        print(DIVIDER)
        _, steps = generate_from_pattern(pattern, with_trace=True)
        for step in steps:
            print(step)


if __name__ == "__main__":
    demo_generation()
    demo_trace()
