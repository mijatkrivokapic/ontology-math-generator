"""8.F.A.3: da li je funkcija linearna (jednačina, grafik zadat tačkama, tabela)."""
from __future__ import annotations

from fractions import Fraction
from random import Random

import sympy as sp
from sympy.parsing.sympy_parser import (implicit_multiplication_application, parse_expr,
                                        standard_transformations)

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove
X, Y = sp.symbols("x y")
_TRANSF = standard_transformations + (implicit_multiplication_application,)


# ---------------------------------------------------------------------------
# Tačke (tabela i grafik)
# ---------------------------------------------------------------------------

def _xs(rng: Random, zamka: int, broj: int) -> list[int]:
    if zamka == 0:                                   # uzastopni, rastući
        s = rng.randint(-3, 3)
        return list(range(s, s + broj))
    xs = sorted(rng.sample(range(-6, 10), broj))
    if len({b - a for a, b in zip(xs, xs[1:])}) == 1:
        return None
    if zamka == 2:
        while xs == sorted(xs):
            rng.shuffle(xs)
    return xs


def _tacke(rng: Random, zamka: int, linearna: bool):
    broj = rng.choice([4, 5])
    xs = _xs(rng, zamka, broj)
    if xs is None:
        return None
    k, n = rng.choice([i for i in range(-4, 5) if i != 0]), rng.randint(-5, 5)
    if linearna:
        return [(x, k * x + n) for x in xs]
    if zamka == 0:                                   # kvadratna ili dvostruka promena
        a = rng.choice([1, 2, -1])
        return [(x, a * x * x + n) for x in xs]
    if zamka == 1:                                   # jednake promene y, a x nisu ravnomerni
        d = rng.choice([i for i in range(-5, 6) if i != 0])
        return [(x, n + d * i) for i, x in enumerate(xs)]
    i = rng.randrange(broj)                          # skoro linearna: jedna vrednost pomerena
    return [(x, k * x + n + (rng.choice([-2, -1, 1, 2]) if j == i else 0)) for j, x in enumerate(xs)]


def _je_linearna(parovi) -> bool:
    p = sorted(parovi)
    nagibi = {Fraction(b[1] - a[1], b[0] - a[0]) for a, b in zip(p, p[1:])}
    return len(nagibi) == 1


def _svojstva_tacaka(parovi) -> dict:
    xs = [x for x, _ in parovi]
    koraci = {b - a for a, b in zip(sorted(xs), sorted(xs)[1:])}
    return {"rastuci_x": xs == sorted(xs), "jednaki_koraci": len(koraci) == 1, "linearna": _je_linearna(parovi)}


# ---------------------------------------------------------------------------
# Jednačine
# ---------------------------------------------------------------------------

def _c(rng, a=1, b=6):
    return rng.choice([i for i in range(-b, b + 1) if abs(i) >= a])


def _jednacina(rng: Random, zamka: int, linearna: bool) -> str:
    return z.sredi_znake(_jednacina_sirova(rng, zamka, linearna))


def _jednacina_sirova(rng: Random, zamka: int, linearna: bool) -> str:
    k, n, a = _c(rng), _c(rng), _c(rng, 2)
    if zamka == 0:
        if linearna:
            return z.prava(k, n)
        return rng.choice([f"y = {a}x² + {n}", f"y = {a * 6}/x", f"y = x³ + {n}"])
    if zamka == 1:                                   # implicitni oblik
        if linearna:
            b = _c(rng, 1, 4)
            return f"{k}x + {b}y = {n}"
        return rng.choice([f"xy = {a * 3}", f"y - x² = {n}", f"x² + y = {n}"])
    if linearna:                                     # neraspakovano, a linearno
        k2 = _c(rng, 2)
        return rng.choice([f"y = {k2}(x + {n}) - {a}", f"y = x(x + {a}) - x²", f"y = (x + {a})² - x²"])
    return rng.choice([f"y = x({a} - x)", f"y = (x + {a})(x - {abs(n)})", f"y = {k}(x + {n}) + x²"])


def _izraz(t: str):
    t = t.replace("²", "**2").replace("³", "**3").replace("−", "-")
    return parse_expr(t, transformations=_TRANSF, local_dict={"x": X, "y": Y})


def _svojstva_jednacine(jed: str) -> dict:
    """Linearnost se proverava nezavisno od načina pravljenja: parsira se prikazana jednačina."""
    leva, desna = jed.split("=")
    resenja = sp.solve(_izraz(leva) - _izraz(desna), Y)
    linearna = False
    if len(resenja) == 1:
        r = sp.simplify(resenja[0])
        linearna = r.is_polynomial(X) and sp.Poly(r, X).degree() <= 1
    return {"eksplicitna": leva.strip() == "y", "sa_zagradama": "(" in desna, "linearna": bool(linearna)}


# ---------------------------------------------------------------------------

def _jedan(rng: Random, c, sablon, t) -> dict | None:
    zamka = sablon.atribut("zamka").vrednosti.index(c.zamka)
    linearna = rng.random() < 0.5
    if c.prikaz == "jednacina":
        jed = _jednacina(rng, zamka, linearna)
        sv = {"prikaz": "jednacina", "jednacina": jed, **_svojstva_jednacine(jed)}
        tekst = t["jednacina"].format(jednacina=jed)
    else:
        parovi = _tacke(rng, zamka, linearna)
        if parovi is None:
            return None
        sv = {"prikaz": c.prikaz, "tacke": [list(p) for p in parovi], **_svojstva_tacaka(parovi)}
        tekst = (t["tabela"].format(tabela=z.tabela(parovi)) if c.prikaz == "tabela"
                 else t["grafik"].format(tacke=z.tacke(parovi)))
    if sv["linearna"] != linearna:
        return None
    return {
        "question": z.sklopi(tekst, t["pitanje"], t["uputstvo"]),
        "answer": "da" if linearna else "ne",
        "podaci": {k: v for k, v in sv.items() if k in ("jednacina", "tacke")},
        "svojstva": sv,
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, tekstovi["t"]), lambda r: True)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    if sv["prikaz"] == "jednacina":
        zamka = 1 if not sv["eksplicitna"] else 2 if sv["sa_zagradama"] else 0
    else:
        zamka = 2 if not sv["rastuci_x"] else 0 if sv["jednaki_koraci"] else 1
    return {"zamka": zamka}


def oceni(odgovor, entry) -> float:
    return z.oceni_da_ne(odgovor, entry["answer"])
