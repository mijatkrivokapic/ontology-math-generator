"""8.F.A.2: poređenje dve linearne funkcije date na različite načine."""
from __future__ import annotations

from fractions import Fraction
from random import Random

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove

PRIKAZI = {"jednacina_tabela": ("jednacina", "tabela"), "opis_grafik": ("opis", "grafik"),
           "tabela_opis": ("tabela", "opis")}


def _prikazi(vrsta: str, ime: str, k: Fraction, n: Fraction, rng: Random, t: dict) -> str:
    if vrsta == "jednacina":
        return t["jednacina"].format(ime=ime, jednacina=z.prava(k, n))
    if vrsta == "tabela":
        start = rng.randint(-2, 2)
        korak = k.denominator
        redovi = [(x, k * x + n) for x in range(start, start + 4 * korak, korak)]
        return t["tabela"].format(ime=ime, tabela=z.tabela(redovi))
    if vrsta == "opis":
        promena = t["raste"] if k > 0 else t["opada"]
        return t["opis"].format(ime=ime, n=z.broj(n), promena=promena, k=z.broj(abs(k)))
    x1 = rng.choice([1, 2, 3]) * k.denominator
    x2 = x1 + rng.choice([1, 2]) * k.denominator
    return t["grafik"].format(ime=ime, tacke=z.tacke([(x1, k * x1 + n), (x2, k * x2 + n)]))


def _par(rng: Random, pitanje: str, razlika: str):
    """(kA, nA), (kB, nB) prema nivoima pitanja i razlike."""
    mala = razlika == "mala"
    if mala:
        k1 = Fraction(rng.choice([i for i in range(-8, 9) if i != 0]), 2)
        k2 = k1 + Fraction(rng.choice([-1, 1]), 2)
        n1 = Fraction(rng.randint(-12, 12), 2)
        n2 = n1 + Fraction(rng.choice([-1, 1]), 2)
    else:
        k1 = Fraction(rng.choice([i for i in range(-6, 7) if i != 0]))
        k2 = k1 + rng.choice([-1, 1]) * rng.randint(2, 4)
        n1 = Fraction(rng.randint(-8, 8))
        n2 = n1 + rng.choice([-1, 1]) * rng.randint(2, 5)
    if k1 == 0 or k2 == 0:
        return None
    suprotno = (k1 - k2) * (n1 - n2) < 0
    if pitanje == "stopa" and suprotno or pitanje == "stopa_suprotno" and not suprotno:
        n1, n2 = n2, n1
    return (k1, n1), (k2, n2)


def _jedan(rng: Random, c, sablon, t) -> dict | None:
    par = _par(rng, c.pitanje, c.razlika)
    if par is None:
        return None
    (ka, na), (kb, nb) = par if rng.random() < 0.5 else par[::-1]
    va, vb = PRIKAZI[c.prikazi]
    if rng.random() < 0.5:
        va, vb = vb, va
    tekst = _prikazi(va, "A", ka, na, rng, t) + "\n\n" + _prikazi(vb, "B", kb, nb, rng, t)
    trazi = "pocetna" if c.pitanje == "pocetna" else "stopa"
    if trazi == "stopa":
        slovo, pitanje = ("A" if ka > kb else "B"), t["pitanje_stopa"]
    else:
        slovo, pitanje = ("A" if na > nb else "B"), t["pitanje_pocetna"]
    return {
        "question": z.sklopi(tekst, pitanje, t["uputstvo"]),
        "answer": slovo,
        "podaci": {"funkcija_a": [z.razlomak(ka), z.razlomak(na)], "funkcija_b": [z.razlomak(kb), z.razlomak(nb)],
                   "prikaz_a": va, "prikaz_b": vb},
        "svojstva": {"trazi": trazi, "suprotan_poredak": (ka - kb) * (na - nb) < 0,
                     "razlika": z.razlomak(abs(ka - kb) if trazi == "stopa" else abs(na - nb))},
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, tekstovi["t"]), lambda r: True)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    pitanje = 0 if sv["trazi"] == "pocetna" else 2 if sv["suprotan_poredak"] else 1
    return {"pitanje": pitanje, "razlika": 0 if Fraction(sv["razlika"]) >= 1 else 1}


def oceni(odgovor, entry) -> float:
    return z.oceni_slovo(odgovor, entry["answer"])
