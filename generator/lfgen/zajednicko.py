"""Delovi koje koriste svi novi šabloni.

- tekstovi iz ontologije (sab:tekst [ sab:kljuc ; sab:sadrzaj ]) i situacije (sab:Situacija)
- zapis brojeva u tekstu zadatka
- nivo opsega izmeren iz brojeva u zadatku
- zadaci sa izborom (A, B, C, ...)
- ocenjivanje: slovo, da/ne, broj, jednačina prave, tačke
"""
from __future__ import annotations

import re
import string
from fractions import Fraction
from random import Random

from sympy import Poly, Rational, Symbol
from sympy.parsing.sympy_parser import (implicit_multiplication_application, parse_expr,
                                        standard_transformations)

SLOVA = string.ascii_uppercase


# ---------------------------------------------------------------------------
# Čitanje iz ontologije
# ---------------------------------------------------------------------------

def procitaj_tekstove(g, iri: str) -> dict:
    """{"t": {kljuc: sadrzaj}, "sit": [situacija, ...]} za šablon."""
    from .ontologija import upit
    t = {r["k"]: r["s"] for r in upit(g, f"""SELECT ?k ?s WHERE {{
        <{iri}> sab:tekst ?t . ?t sab:kljuc ?k ; sab:sadrzaj ?s }}""")}
    sit = []
    for r in upit(g, f"""SELECT ?s ?kljuc ?uvod ?imeX ?jedX ?imeY ?jedY ?smer ?prop ?maxX WHERE {{
        <{iri}> sab:situacija ?s . ?s sab:kljuc ?kljuc ; sab:uvod ?uvod ; sab:imeX ?imeX ; sab:jedinicaX ?jedX ;
        sab:imeY ?imeY ; sab:jedinicaY ?jedY ; sab:smer ?smer ; sab:proporcionalna ?prop ; sab:maxX ?maxX }}
        ORDER BY ?kljuc"""):
        r.pop("s")
        sit.append(r)
    return {"t": t, "sit": sit}


# ---------------------------------------------------------------------------
# Brojevi
# ---------------------------------------------------------------------------

def broj(r) -> str:
    """Zapis broja u zadatku: ceo broj, decimalni sa zarezom (polovine, četvrtine...) ili a/b."""
    r = Fraction(str(r)) if not isinstance(r, Fraction) else r
    if r.denominator == 1:
        return str(r.numerator)
    if 10 ** 4 % r.denominator == 0:                      # konačan decimalni zapis
        return f"{float(r):g}".replace(".", ",")
    return f"{r.numerator}/{r.denominator}"


def razlomak(r) -> str:
    """Zapis za odgovor i tačke: ceo broj ili a/b (bez decimalnog zareza)."""
    r = Fraction(str(r)) if not isinstance(r, Fraction) else r
    return str(r.numerator) if r.denominator == 1 else f"{r.numerator}/{r.denominator}"


def nivo_opsega(vrednosti, granice) -> int:
    """Prvi nivo čija granica pokriva najveću apsolutnu vrednost u zadatku."""
    m = max(abs(Fraction(str(v))) for v in vrednosti)
    for i, gr in enumerate(granice):
        if m <= gr:
            return i
    return len(granice) - 1


def sklopi(tekst: str, pitanje: str, uputstvo: str, ponude: str | None = None) -> str:
    """Tekst zadatka: uvod, pitanje, (ponude), uputstvo."""
    q = "\n\n".join(d for d in [tekst, pitanje] if d)
    q += ("\n\n" + ponude + "\n\n" if ponude else "\n") + uputstvo
    return re.sub(r"\.\.(?=\s|$)", ".", q)


def u_nivou(vrednosti, granice, nivo: int) -> bool:
    """Najveća apsolutna vrednost je u (granice[nivo-1], granice[nivo]]."""
    m = max(abs(Fraction(str(v))) for v in vrednosti)
    return m <= granice[nivo] and (nivo == 0 or m > granice[nivo - 1])


def ponavljaj(f, uslov, pokusaja: int = 5000):
    """Uzorkovanje sa odbacivanjem: zove f() dok rezultat ne ispuni uslov."""
    for _ in range(pokusaja):
        r = f()
        if r is not None and uslov(r):
            return r
    raise RuntimeError("Uzorkovanje nije uspelo; proveri nivoe i ograničenja šablona")


# ---------------------------------------------------------------------------
# Izbor
# ---------------------------------------------------------------------------

def izbor(rng: Random, tacno: str, distraktori: list[str]) -> tuple[str, list[str], str]:
    """Meša ponude. Vraća (tekst ponuda, ponude, slovo tačnog odgovora)."""
    ponude = [tacno] + distraktori
    assert len(set(ponude)) == len(ponude), f"Ponude se ponavljaju: {ponude}"
    rng.shuffle(ponude)
    tekst = "\n".join(f"{SLOVA[i]}) {p}" for i, p in enumerate(ponude))
    return tekst, ponude, SLOVA[ponude.index(tacno)]


# ---------------------------------------------------------------------------
# Ocenjivanje
# ---------------------------------------------------------------------------

_NUM = r"[-+−]?\s*\d+(?:[.,]\d+)?(?:\s*/\s*\d+(?:[.,]\d+)?)?"
_NUM_TACKA = r"[-+−]?\s*\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?"     # u (a, b) zarez razdvaja koordinate
_TRANSF = standard_transformations + (implicit_multiplication_application,)


def _u_broj(t: str) -> Fraction | None:
    t = t.replace(" ", "").replace("−", "-").replace(",", ".")
    try:
        if "/" in t:
            a, b = t.split("/")
            return Fraction(a) / Fraction(b)
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        return None


def oceni_slovo(odgovor, tacno: str) -> float:
    if not isinstance(odgovor, str):
        return 0.0
    slova = re.findall(r"(?<![A-Za-zČĆŽŠĐčćžšđ])([A-H])(?![A-Za-zČĆŽŠĐčćžšđ])", odgovor)
    return float(bool(slova) and slova[-1] == tacno)


def oceni_da_ne(odgovor, tacno: str) -> float:
    if not isinstance(odgovor, str):
        return 0.0
    reci = re.findall(r"\b(da|ne|jeste|nije)\b", odgovor.lower())
    if not reci:
        return 0.0
    rec = {"jeste": "da", "nije": "ne"}.get(reci[-1], reci[-1])
    return float(rec == tacno)


def oceni_broj(odgovor, tacno) -> float:
    """Broj posle 'Odgovor:' ako postoji, inače poslednji broj u odgovoru."""
    if not isinstance(odgovor, str):
        return 0.0
    tekst = odgovor.replace("−", "-")
    posle = re.findall(rf"[Oo]dgovor\s*:\s*({_NUM})", tekst)
    sve = posle or re.findall(_NUM, tekst)
    if not sve:
        return 0.0
    b = _u_broj(sve[-1])
    return float(b is not None and b == Fraction(str(tacno)))


def _jednacina_y(izraz: str):
    x = Symbol("x")
    try:
        e = parse_expr(izraz.replace("−", "-").replace("^", "**").strip().rstrip("."),
                       transformations=_TRANSF, local_dict={"x": x})
        p = Poly(e, x)
    except Exception:
        return None
    if p.degree() > 1:
        return None
    c = p.all_coeffs()
    k, n = (c if len(c) == 2 else [0, c[0]])
    return Fraction(str(Rational(k))), Fraction(str(Rational(n)))


def oceni_pravu(odgovor, ocekivano: dict) -> float:
    """ocekivano = {"vrsta": "y", "k": "3/2", "n": "-1"} ili {"vrsta": "x", "c": "4"}.
    Ocenjuje poslednju jednačinu oblika y = ... (ili f(x) = ...) odnosno x = broj."""
    if not isinstance(odgovor, str):
        return 0.0
    tekst = odgovor.replace("−", "-")
    jednacine = re.findall(r"(?<![A-Za-z])(y|f\(x\)|x)\s*=\s*([^\n;]+)", tekst)
    if not jednacine:
        return 0.0
    leva, desna = jednacine[-1]
    desna = re.split(r",\s+(?=[A-Za-z])", desna)[0]      # "y = 2x + 1, gde je ..." -> "2x + 1"
    if ocekivano["vrsta"] == "x":
        b = _u_broj(desna.strip().rstrip("."))
        return float(leva == "x" and b is not None and b == Fraction(ocekivano["c"]))
    if leva == "x":
        return 0.0
    kn = _jednacina_y(desna)
    return float(kn is not None and kn == (Fraction(ocekivano["k"]), Fraction(ocekivano["n"])))


def oceni_tacke(odgovor, tacke: list) -> float:
    """Poslednje navedene tačke (a, b) moraju biti tačno očekivane tačke (redosled nije bitan)."""
    if not isinstance(odgovor, str):
        return 0.0
    nadjeno = re.findall(rf"\(\s*({_NUM_TACKA})\s*[,;]\s*({_NUM_TACKA})\s*\)", odgovor.replace("−", "-"))
    if len(nadjeno) < len(tacke):
        return 0.0
    poslednje = {(_u_broj(a), _u_broj(b)) for a, b in nadjeno[-len(tacke):]}
    return float(poslednje == {(Fraction(a), Fraction(b)) for a, b in tacke})


def tabela(redovi, zaglavlje=("x", "y")) -> str:
    """Markdown tabela; redovi su parovi (x, y)."""
    return (f"| {zaglavlje[0]} | {zaglavlje[1]} |\n|---|---|\n"
            + "\n".join(f"| {broj(x)} | {broj(y)} |" for x, y in redovi))


def tacke(parovi) -> str:
    """(1, 2), (3, 4) i (5, 6); koordinate kao celi brojevi ili a/b."""
    t = [f"({razlomak(x)}, {razlomak(y)})" for x, y in parovi]
    return t[0] if len(t) == 1 else ", ".join(t[:-1]) + " i " + t[-1]


def vrsta_broja(r) -> int:
    """0 = ceo, 1 = konačan decimalni (npr. 2,5), 2 = razlomak (npr. 4/3)."""
    r = Fraction(str(r))
    return 0 if r.denominator == 1 else 1 if 10 ** 4 % r.denominator == 0 else 2


def nasumicna_stopa(rng: Random, vrsta: int, najveca: int = 12, negativna: bool = False) -> Fraction:
    """Stopa (nagib) zadate vrste: 0 ceo, 1 decimalan, 2 razlomak."""
    while True:
        if vrsta == 0:
            k = Fraction(rng.randint(2, najveca))
        elif vrsta == 1:
            k = Fraction(rng.randint(1, 4 * najveca), rng.choice([2, 4, 5]))
        else:
            k = Fraction(rng.randint(1, 3 * najveca), rng.choice([3, 6, 7, 9]))
        if vrsta_broja(k) == vrsta and 0 < k <= najveca:
            return -k if negativna else k


def prava(k, n) -> str:
    """y = kx + n u čitljivom obliku: y = 3x − 2, y = −x + 4, y = 3/2x, y = 5."""
    k, n = Fraction(str(k)), Fraction(str(n))
    if k == 0:
        return f"y = {razlomak(n)}"
    if k == 1:
        clan = "x"
    elif k == -1:
        clan = "-x"
    else:
        clan = f"{razlomak(k)}x"
    if n == 0:
        return f"y = {clan}"
    return f"y = {clan} {'+' if n > 0 else '-'} {razlomak(abs(n))}"


def veliko(t: str) -> str:
    return t[:1].upper() + t[1:]


def resi_pravu(x1, y1, x2, y2) -> tuple[Fraction, Fraction]:
    k = Fraction(y2 - y1) / Fraction(x2 - x1)
    return k, Fraction(y1) - k * x1


def sredi_znake(s: str) -> str:
    """'+ -3' -> '- 3', '- -3' -> '+ 3', '1x' -> 'x', '-1x' -> '-x' (na početku člana)."""
    s = s.replace("+ -", "- ").replace("- -", "+ ")
    s = re.sub(r"(^|[=\s(])1(?=[xy(])", r"\1", s)
    s = re.sub(r"(^|[=\s(])-1(?=[xy(])", r"\1-", s)
    return s
