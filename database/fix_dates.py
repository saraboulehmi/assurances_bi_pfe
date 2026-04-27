"""
fix_dates.py — Corrige les dates malformées dans un dump SQL MySQL/PostgreSQL.

Cas A : '21/12/1202' → l'année 1202 est en fait 2021 renversé → '21/12/2021'
Cas B : '21/12/21'   → Python a interprété 21 comme 0021 → '21/12/2021'

Usage :
    python fix_dates.py input.sql output_fixed.sql
    python fix_dates.py input.sql output_fixed.sql --dry-run   (affiche sans écrire)
"""

import re
import sys
import argparse
from collections import defaultdict

# ──────────────────────────────────────────────────────────────────────────────
# Patterns ciblés
# ──────────────────────────────────────────────────────────────────────────────

# Cas A : toute année de 4 chiffres hors plage 1900-2100
# Ex : 21/12/1202 → 1202 inversé → 2021  |  05/03/3002 → 3002 inversé → 2003
CASE_A_PATTERN = re.compile(
    r"""(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)"""
)

# Cas B : année sur 2 chiffres (00xx après mauvaise interprétation Python)
# Ex : 21/12/0021 ou directement 21/12/21 dans le SQL
CASE_B_PATTERN_SHORT = re.compile(
    r"""(?<!\d)(\d{1,2})/(\d{1,2})/(\d{2})(?!\d)"""
)
CASE_B_PATTERN_ZERO = re.compile(
    r"""(?<!\d)(\d{1,2})/(\d{1,2})/(00\d{2})(?!\d)"""
)

# Idem pour le format ISO stocké en string : '1202-12-21' ou '0021-12-21'
CASE_A_ISO = re.compile(
    r"""(?<!\d)(0\d{3}|1[0-2]\d{2}|13\d{2})-(\d{2})-(\d{2})(?!\d)"""
)
CASE_B_ISO_ZERO = re.compile(
    r"""(?<!\d)(00\d{2})-(\d{2})-(\d{2})(?!\d)"""
)

# ──────────────────────────────────────────────────────────────────────────────
# Fonctions de correction
# ──────────────────────────────────────────────────────────────────────────────

def reverse_year(year_str: str) -> str:
    """Renverse les chiffres de l'année : '1202' → '2021'"""
    return year_str[::-1]

def fix_year_zero_prefix(year_str: str) -> str:
    """Ajoute 2000 à une année sur 2 chiffres ou 4 chiffres commençant par 00.
    '21' → '2021' | '0021' → '2021'
    """
    y = int(year_str)
    if y < 100:
        return str(2000 + y)
    elif y < 100:  # déjà géré
        return str(y)
    else:
        # 0021 → 21 → 2021
        return str(2000 + (y % 100))

def is_plausible_year(year: int, min_year: int = 1900, max_year: int = 2100) -> bool:
    return min_year <= year <= max_year

# ──────────────────────────────────────────────────────────────────────────────
# Traitement ligne par ligne
# ──────────────────────────────────────────────────────────────────────────────

def process_line(line: str, stats: dict) -> str:
    """Applique toutes les corrections sur une ligne SQL."""

    # ── Cas A ISO : '1202-12-21' ou similaire
    def fix_case_a_iso(m):
        year_str, mm, dd = m.group(1), m.group(2), m.group(3)
        fixed = reverse_year(year_str)
        if is_plausible_year(int(fixed)):
            stats["case_a_iso"] += 1
            return f"{fixed}-{mm}-{dd}"
        return m.group(0)  # ne touche pas si résultat absurde

    line = CASE_A_ISO.sub(fix_case_a_iso, line)

    # ── Cas B ISO : '0021-12-21'
    def fix_case_b_iso(m):
        year_str, mm, dd = m.group(1), m.group(2), m.group(3)
        fixed = fix_year_zero_prefix(year_str)
        if is_plausible_year(int(fixed)):
            stats["case_b_iso"] += 1
            return f"{fixed}-{mm}-{dd}"
        return m.group(0)

    line = CASE_B_ISO_ZERO.sub(fix_case_b_iso, line)

    # ── Cas A slash : '21/12/1202' ou '05/03/3002' (année hors plage 1900-2100)
    def fix_case_a_slash(m):
        dd, mm, year_str = m.group(1), m.group(2), m.group(3)
        year_int = int(year_str)
        if is_plausible_year(year_int):
            return m.group(0)  # année déjà correcte
        fixed = reverse_year(year_str)
        if is_plausible_year(int(fixed)):
            stats["case_a_slash"] += 1
            return f"{dd}/{mm}/{fixed}"
        return m.group(0)

    line = CASE_A_PATTERN.sub(fix_case_a_slash, line)

    # ── Cas B slash (00xx) : '21/12/0021'
    def fix_case_b_slash_zero(m):
        dd, mm, year_str = m.group(1), m.group(2), m.group(3)
        fixed = fix_year_zero_prefix(year_str)
        if is_plausible_year(int(fixed)):
            stats["case_b_slash_zero"] += 1
            return f"{dd}/{mm}/{fixed}"
        return m.group(0)

    line = CASE_B_PATTERN_ZERO.sub(fix_case_b_slash_zero, line)

    # ── Cas B slash (2 chiffres) : '21/12/21'
    def fix_case_b_slash_short(m):
        dd, mm, year_str = m.group(1), m.group(2), m.group(3)
        fixed = str(2000 + int(year_str))
        if is_plausible_year(int(fixed)):
            stats["case_b_slash_short"] += 1
            return f"{dd}/{mm}/{fixed}"
        return m.group(0)

    line = CASE_B_PATTERN_SHORT.sub(fix_case_b_slash_short, line)

    return line


def process_file(input_path: str, output_path: str | None, dry_run: bool = False):
    stats = defaultdict(int)
    output_lines = []

    print(f"\n📂  Lecture de : {input_path}")

    with open(input_path, "r", encoding="utf-8", errors="replace") as f:
        for lineno, line in enumerate(f, 1):
            fixed = process_line(line, stats)
            if fixed != line and dry_run:
                print(f"  Ligne {lineno:>6} AVANT : {line.rstrip()}")
                print(f"  Ligne {lineno:>6} APRÈS : {fixed.rstrip()}")
                print()
            output_lines.append(fixed)

    total_fixes = sum(stats.values())

    print("\n📊  Résumé des corrections :")
    print(f"   Cas A (slash)    — année renversée  : {stats['case_a_slash']:>6}")
    print(f"   Cas A (ISO)      — année renversée  : {stats['case_a_iso']:>6}")
    print(f"   Cas B (slash/00) — préfixe 00       : {stats['case_b_slash_zero']:>6}")
    print(f"   Cas B (slash/2c) — année 2 chiffres : {stats['case_b_slash_short']:>6}")
    print(f"   Cas B (ISO/00)   — préfixe 00       : {stats['case_b_iso']:>6}")
    print(f"   ─────────────────────────────────────")
    print(f"   Total corrections                   : {total_fixes:>6}")

    if dry_run:
        print("\n⚠️   Mode --dry-run : aucun fichier écrit.")
        return

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.writelines(output_lines)
        print(f"\n✅  Fichier corrigé écrit : {output_path}")
    else:
        sys.stdout.writelines(output_lines)


# ──────────────────────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Corrige les dates malformées (années renversées ou sur 2 chiffres) dans un dump SQL."
    )
    parser.add_argument("input", help="Fichier SQL source (ex: Dump20260425.sql)")
    parser.add_argument(
        "output",
        nargs="?",
        default=None,
        help="Fichier SQL de sortie (optionnel, stdout si absent)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Affiche les changements sans écrire le fichier de sortie",
    )
    args = parser.parse_args()
    process_file(args.input, args.output, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
