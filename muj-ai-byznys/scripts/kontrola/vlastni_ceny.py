"""The rounding rule of own prices (plan 2026-12-03 P-1): in Kč from 100 up each ends on 90 or is a whole thousand.

cena(x, mena) -> the nearest such price, a tie goes up. dolu(x, mena) -> the largest one strictly below x, for „víc než“.
pod(x, mena) -> the largest kept amount ≤ x.
"""
from fractions import Fraction


def cena(x, mena):
    if mena != "Kč" or x < 100:
        return x
    n = x // 100 * 100
    return min((Fraction(y) for y in (n - 10, n + 90, x // 1000 * 1000, x // 1000 * 1000 + 1000) if y > 0),
               key=lambda y: (abs(y - x), -y))


def dolu(x, mena):
    if mena != "Kč" or x <= 90:
        krok_dolu = 10 if mena != "Kč" and x > 100 else 1
        return max(Fraction((-(-x // krok_dolu) - 1) * krok_dolu), Fraction(0))
    n = x // 100 * 100
    return max(Fraction(y) for y in (n - 10, n + 90, x // 1000 * 1000, x // 1000 * 1000 - 1000) if y < x)


def pod(x, mena):
    keep = cena(x, mena) == x if mena == "Kč" else x == int(x) and (x <= 100 or x % 10 == 0)
    return x if keep else dolu(x, mena)
