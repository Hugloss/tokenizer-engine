"""Frozen authored fixtures for E2. Reuses the EXP051 vocabulary."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from experiments.spelling_variant_evidence.fixture import ALIASES, VOCABULARY  # noqa: E402

# (query, expected trusted form) — unique reviewed aliases only.
CORRECTABLE = (
    ("Grönhus_special", "Grönhuset"),
    ("Reservdelshallen", "Reservdelsverkstad"),
    ("ÖRNAR", "Örnar"),
    ("ÅKERI", "Åkeri"),
    ("O\u0308rnar", "Örnar"),
)

# Exact vocabulary words that must never be changed, including
# homophone / near-homophone collisions.
CORRECT = (
    "hjul", "jul", "verk", "värk", "verka", "värka", "hel", "häl",
    "sett", "sätt", "lera", "lära", "jäst", "veta", "vem", "vad",
    "vit", "gott", "brett", "vagn", "väder", "ventil", "försäljning",
    "Elmotor", "Örnar", "Växthuset",
)

# Heuristic-only queries: guard must abstain (no correction).
HEURISTIC_ONLY = ("Öhrnar", "hvem", "hvit", "wagn", "wexel")

# Identifier-bearing sentences; identifiers must stay byte-identical.
TEXTS = (
    "Beställ SKF-6205 och AB123 för Växthuset.",
    "Kontakta mF@example.invalid om 3M och X3.",
    "Däcklager vid V3X, B3L och M8.",
)

SUPPLEMENTARY = ("Dubbelnamn", "mf", "VET", "veta", "hjul", "jul")
PROTECTED = (
    "Reservdelshallen SKF-6205 M12x1.5",
    "ÖRNAR m8 https://example.invalid/ÖRNAR ÖRNAR@example.invalid",
)
