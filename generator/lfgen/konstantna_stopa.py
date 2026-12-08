"""HSF-LE.A.1.b: prepoznavanje situacija u kojima se veličina menja stalnom stopom."""
from __future__ import annotations

from fractions import Fraction
from random import Random

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove


def _tabela(rng: Random, nivo: int, linearna: bool):
    a = rng.randint(1, 20)
    if nivo < 2:
        korak = rng.choice([1, 2, 5])
        xs = [korak * i for i in range(5)]
        if linearna:
            d = rng.randint(2, 9) * (1 if nivo == 0 else -1)
            a += 40 if d < 0 else 0
            return [(x, a + d * i) for i, x in enumerate(xs)]
        if nivo == 0:
            r = rng.choice([2, 3])
            return [(x, a * r ** i) for i, x in enumerate(xs)]
        d, c = rng.randint(1, 5), rng.randint(1, 4)
        return [(x, a + d * i + c * i * (i - 1) // 2) for i, x in enumerate(xs)]
    xs = sorted(rng.sample(range(0, 15), 5))
    if len({b - x for x, b in zip(xs, xs[1:])}) == 1:
        return None
    if linearna:
        m = rng.choice([-3, -2, 2, 3, 4])
        a += 50 if m < 0 else 0
        return [(x, a + m * x) for x in xs]
    d = rng.randint(2, 6)
    return [(x, a + d * i) for i, x in enumerate(xs)]


def svojstva_tabele(parovi) -> dict:
    xs = [x for x, _ in parovi]
    koraci = {b - a for a, b in zip(xs, xs[1:])}
    nagibi = {Fraction(b[1] - a[1], b[0] - a[0]) for a, b in zip(parovi, parovi[1:])}
    kolicnici = {Fraction(b[1], a[1]) for a, b in zip(parovi, parovi[1:]) if a[1] != 0}
    return {"jednaki_koraci": len(koraci) == 1, "linearna": len(nagibi) == 1,
            "geometrijska": len(kolicnici) == 1 and len(nagibi) > 1,
            "opada": len(nagibi) == 1 and next(iter(nagibi)) < 0}


def _jedan(rng: Random, c, sablon, t) -> dict | None:
    nivo = sablon.atribut("zamka").vrednosti.index(c.zamka)
    linearna = rng.random() < 0.5
    if c.prikaz == "opis":
        kljuc = rng.choice(sorted(k for k in t if k.startswith(f"{'lin' if linearna else 'nelin'}_{nivo}_")))
        d = rng.randint(2, 9)
        tekst = t[kljuc].format(a=rng.randint(2, 20) * 10, d=d, d2=d + 10, d3=d + 20, p=rng.choice([2, 3, 5, 10]))
        sv = {"prikaz": "opis", "vrsta_opisa": kljuc, "linearna": linearna}
        podaci = {"vrsta_opisa": kljuc}
    else:
        parovi = _tabela(rng, nivo, linearna)
        if parovi is None:
            return None
        sv = {"prikaz": "tabela", **svojstva_tabele(parovi)}
        if sv["linearna"] != linearna:
            return None
        tekst = t["tabela"].format(tabela=z.tabela(parovi))
        podaci = {"tacke": [list(p) for p in parovi]}
    return {
        "question": z.sklopi(tekst, t["pitanje_" + c.prikaz], t["uputstvo"]),
        "answer": "da" if linearna else "ne",
        "podaci": podaci,
        "svojstva": sv,
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, tekstovi["t"]), lambda r: True)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    if sv["prikaz"] == "opis":
        return {"zamka": int(sv["vrsta_opisa"].split("_")[1])}
    if not sv["jednaki_koraci"]:
        return {"zamka": 2}
    if sv["linearna"]:
        return {"zamka": 1 if sv["opada"] else 0}
    return {"zamka": 0 if sv["geometrijska"] else 1}


def oceni(odgovor, entry) -> float:
    return z.oceni_da_ne(odgovor, entry["answer"])
