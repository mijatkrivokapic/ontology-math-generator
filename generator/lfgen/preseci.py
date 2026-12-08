"""HSF-IF.C.7.a: grafik linearne funkcije, preseci sa osama (matematički i realni kontekst)."""
from __future__ import annotations

from fractions import Fraction
from random import Random

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove


def _nenula(rng, a, b):
    return rng.choice([i for i in range(a, b + 1) if i != 0])


def _jedan(rng: Random, c, sablon, tekstovi) -> dict | None:
    t = tekstovi["t"]
    implicitni = c.oblik == "implicitni"
    if c.kontekst == "matematicki":
        if implicitni:
            a, b, d = _nenula(rng, -6, 6), _nenula(rng, -6, 6), _nenula(rng, -24, 24)
            jednacina = z.sredi_znake(f"{a}x + {b}y = {d}")
            px, py = Fraction(d, a), Fraction(d, b)
        else:
            k, n = Fraction(_nenula(rng, -6, 6)), Fraction(_nenula(rng, -10, 10))
            jednacina = z.prava(k, n)
            px, py = -n / k, n
        tekst = t["matematicki"].format(jednacina=jednacina)
        situacija = None
    else:
        sit = rng.choice(tekstovi["sit"])
        k = Fraction(rng.randint(2, 25))
        n = Fraction(100 if sit["jedY"] == "%" else rng.randint(4, 40) * 5)
        jednacina = (f"{z.razlomak(k)}x + y = {z.razlomak(n)}" if implicitni
                     else f"y = {z.razlomak(n)} - {z.razlomak(k)}x")
        px, py = n / k, n
        tekst = t["realni"].format(uvod=sit["uvod"], imeX=sit["imeX"], jedX=sit["jedX"], imeY=sit["imeY"],
                                   jedY=sit["jedY"], jednacina=jednacina)
        situacija = sit["kljuc"]
    tacke = [(z.razlomak(px), "0"), ("0", z.razlomak(py))]
    return {
        "question": z.sklopi(tekst, t["pitanje"], t["uputstvo"]),
        "answer": f"({tacke[0][0]}, 0) i (0, {tacke[1][1]})",
        "podaci": {"jednacina": jednacina, "preseci": [list(p) for p in tacke], "situacija": situacija},
        "svojstva": {"implicitni": not jednacina.startswith("y ="), "presek_x": z.razlomak(px)},
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    zeljeni = sablon.atribut("presek").vrednosti.index(c.presek)
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, tekstovi),
                       lambda r: int(Fraction(r["svojstva"]["presek_x"]).denominator != 1) == zeljeni)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    return {"oblik": int(sv["implicitni"]), "presek": int(Fraction(sv["presek_x"]).denominator != 1)}


def oceni(odgovor, entry) -> float:
    return z.oceni_tacke(odgovor, entry["metadata"]["preseci"])
