"""Kanonski oblik odgovora i ocenjivanje odgovora (score_answer)."""
from __future__ import annotations

import re

from sympy import Poly, Rational, Symbol
from sympy.parsing.sympy_parser import (implicit_multiplication_application, parse_expr,
                                        standard_transformations)

_BROJ = r"[-+]?\s*\d+(?:[.,]\d+)?(?:\s*/\s*[-+]?\s*\d+(?:[.,]\d+)?)?"
_TRANSF = standard_transformations + (implicit_multiplication_application,)


def kanonski(k: Rational, n: Rational, trazi: str) -> str:
    if trazi == "nagib":
        return f"k = {k}"
    if trazi == "pocetna":
        return f"n = {n}"
    return f"k = {k}, n = {n}"


def _broj(tekst: str) -> Rational | None:
    t = tekst.replace(" ", "").replace(",", ".")
    try:
        if "/" in t:
            a, b = t.split("/")
            return Rational(a) / Rational(b)
        return Rational(t)
    except (ValueError, ZeroDivisionError, TypeError):
        return None


def _poslednja_vrednost(tekst: str, ime: str) -> Rational | None:
    nadjeno = re.findall(rf"(?<![a-zA-Z]){ime}\s*=\s*({_BROJ})", tekst)
    return _broj(nadjeno[-1]) if nadjeno else None


def _iz_jednacine(tekst: str) -> tuple[Rational, Rational] | None:
    """Prihvata i odgovor u obliku 'y = 3/2x - 4' ili 'f(x) = ...'."""
    nadjeno = re.findall(r"(?:y|f\(x\))\s*=\s*([^\n,;]+)", tekst)
    if not nadjeno:
        return None
    x = Symbol("x")
    try:
        izraz = parse_expr(nadjeno[-1].replace("−", "-").strip().rstrip("."), transformations=_TRANSF,
                           local_dict={"x": x})
        p = Poly(izraz, x)
    except Exception:
        return None
    if p.degree() != 1:
        return None
    k, n = p.all_coeffs()
    return Rational(k), Rational(n)


def oceni(odgovor: str | None, k: Rational, n: Rational, trazi: str) -> float:
    """1.0 ako su sve tražene vrednosti tačne (tačno poređenje racionalnih brojeva), inače 0.0."""
    if not isinstance(odgovor, str) or not odgovor.strip():
        return 0.0
    tekst = odgovor.replace("−", "-")
    dk, dn = _poslednja_vrednost(tekst, "k"), _poslednja_vrednost(tekst, "n")
    if (trazi in ("nagib", "oba") and dk is None) or (trazi in ("pocetna", "oba") and dn is None):
        jed = _iz_jednacine(tekst)
        if jed is not None:
            dk = dk if dk is not None else jed[0]
            dn = dn if dn is not None else jed[1]
    tacno_k = dk is not None and dk == k
    tacno_n = dn is not None and dn == n
    if trazi == "nagib":
        return float(tacno_k)
    if trazi == "pocetna":
        return float(tacno_n)
    return float(tacno_k and tacno_n)
