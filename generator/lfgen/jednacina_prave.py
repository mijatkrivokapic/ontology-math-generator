"""8.EE.B.6: jednačina prave sa grafika (y = mx i y = mx + b) i sličnost trouglova nagiba."""
from __future__ import annotations

from fractions import Fraction
from random import Random

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove


def _nagib(rng: Random, vrsta: str) -> Fraction:
    if vrsta == "ceo_pozitivan":
        return Fraction(rng.randint(1, 6))
    if vrsta == "ceo_negativan":
        return Fraction(-rng.randint(1, 6))
    k = Fraction(rng.randint(1, 9), rng.choice([2, 3, 4, 5]))
    if k.denominator == 1:
        return None
    return k if rng.random() < 0.5 else -k


def _jedan(rng: Random, c, sablon, t) -> dict | None:
    granice = sablon.atribut("opseg").vrednosti
    k = _nagib(rng, c.nagib)
    if k is None:
        return None
    q = k.denominator
    ponude = None

    if c.zadatak == "kroz_pocetak":
        a = q * rng.choice([i for i in range(-c.opseg // q, c.opseg // q + 1) if i != 0] or [1])
        tacka = (a, k * a)
        tekst = t["kroz_pocetak"].format(tacka=z.tacke([tacka]))
        n = Fraction(0)
        prikazano = list(tacka)
        odgovor, ocena = z.prava(k, 0), {"vrsta": "prava", "tacno": {"vrsta": "y", "k": str(k), "n": "0"}}
        pitanje, uputstvo = t["pitanje_jednacina"], t["uputstvo_mx"]
        podaci = {"tacke": [[z.razlomak(v) for v in tacka]]}

    elif c.zadatak == "van_pocetka":
        n = Fraction(rng.choice([i for i in range(-c.opseg, c.opseg + 1) if i != 0]))
        a = q * rng.choice([i for i in range(-c.opseg // q, c.opseg // q + 1) if i != 0] or [1])
        t1, t2 = (0, n), (a, k * a + n)
        tekst = t["van_pocetka"].format(presek=z.tacke([t1]), tacka=z.tacke([t2]))
        prikazano = [*t1, *t2]
        odgovor, ocena = z.prava(k, n), {"vrsta": "prava", "tacno": {"vrsta": "y", "k": str(k), "n": str(n)}}
        pitanje, uputstvo = t["pitanje_jednacina"], t["uputstvo_mxb"]
        podaci = {"tacke": [[z.razlomak(v) for v in t1], [z.razlomak(v) for v in t2]]}

    else:   # slicni_trouglovi
        n = Fraction(0)
        a, c2 = rng.sample([q * i for i in range(1, max(3, c.opseg // q + 1))], 2)
        b, d = abs(k) * a, abs(k) * c2
        tekst = t["trouglovi"].format(smer="raste" if k > 0 else "opada", a=a, b=z.broj(b), c=c2)
        prikazano = [a, b, c2, d]
        odgovor, ocena = z.razlomak(d), {"vrsta": "broj", "tacno": z.razlomak(d)}
        pitanje, uputstvo = t["pitanje_trouglovi"], t["uputstvo_broj"]
        podaci = {"kateta_a": a, "kateta_b": z.razlomak(b), "kateta_c": c2}

    if not z.u_nivou(prikazano, granice, granice.index(c.opseg)):
        return None
    return {
        "question": z.sklopi(tekst, pitanje, uputstvo, ponude),
        "answer": odgovor,
        "podaci": {"m": z.razlomak(k), "b": z.razlomak(n), "ocena": ocena, **podaci},
        "svojstva": {"m": z.razlomak(k), "prikazani_brojevi": [z.razlomak(v) for v in prikazano]},
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, tekstovi["t"]), lambda r: True)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    m = Fraction(sv["m"])
    return {"nagib": 2 if m.denominator != 1 else 0 if m > 0 else 1,
            "opseg": z.nivo_opsega(sv["prikazani_brojevi"], sablon.atribut("opseg").vrednosti)}


def oceni(odgovor, entry) -> float:
    o = entry["metadata"]["ocena"]
    return z.oceni_pravu(odgovor, o["tacno"]) if o["vrsta"] == "prava" else z.oceni_broj(odgovor, o["tacno"])
