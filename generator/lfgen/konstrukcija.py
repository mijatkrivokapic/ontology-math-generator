"""HSF-LE.A.2: konstrukcija linearne funkcije iz dve tačke, tačke i nagiba, niza, grafika;
horizontalna i vertikalna prava. Matematički i realni kontekst."""
from __future__ import annotations

from fractions import Fraction
from random import Random

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove


def _nagib(rng: Random, celi: bool, realni: bool, sit) -> Fraction:
    if celi:
        k = Fraction(rng.randint(1, 8))
    else:
        k = Fraction(rng.randint(1, 15), rng.choice([2, 3, 4]))
        if k.denominator == 1:
            return None
    if realni:
        return -k if sit["smer"] == "opada" else k
    return k if rng.random() < 0.5 else -k


def _jedan(rng: Random, c, sablon, tekstovi) -> dict | None:
    t = tekstovi["t"]
    granice = sablon.atribut("opseg").vrednosti
    celi = c.brojevi == "celi"
    realni = c.kontekst == "realni"
    sit = rng.choice(tekstovi["sit"]) if realni else None
    s = ({"uvod": sit["uvod"], "imeX": sit["imeX"], "jedX": sit["jedX"], "imeY": sit["imeY"], "jedY": sit["jedY"],
          "ImeY": z.veliko(sit["imeY"])}
         if realni else {})
    pre = "r_" if realni else "m_"
    lo = 0 if realni else -c.opseg

    if c.dato in ("horizontalna", "vertikalna"):
        v = Fraction(rng.randint(1 if realni else lo, c.opseg))
        if not celi:
            v += Fraction(1, 2) * rng.choice([-1, 1])
        if v == 0 or (realni and v <= 0):
            return None
        a = Fraction(rng.randint(lo, c.opseg))
        b = a + rng.randint(1, 5)
        if c.dato == "horizontalna":
            ocekivano = {"vrsta": "y", "k": "0", "n": str(v)}
            tekst = t[pre + "horizontalna"].format(**s, c=z.broj(v), tacka=z.tacke([(a, v)]))
            prikazano, kljucni = ([v] if realni else [a, v]), [v]
        else:
            ocekivano = {"vrsta": "x", "c": str(v)}
            tekst = t[pre + "vertikalna"].format(**s, tacke=z.tacke([(v, a), (v, b)]), tacka=z.tacke([(v, a)]))
            prikazano, kljucni = [v, a, b], [v]
        odgovor = f"y = {z.razlomak(v)}" if c.dato == "horizontalna" else f"x = {z.razlomak(v)}"
    else:
        k = _nagib(rng, celi, realni, sit or {})
        if k is None:
            return None
        if c.dato == "niz" and realni:
            k = abs(k)                                    # biljka raste
        q = k.denominator
        if c.dato == "niz":
            a1 = Fraction(rng.randint(1 if realni else lo, c.opseg)) + (0 if celi or q > 1 else Fraction(1, 2))
            clanovi = [a1 + k * i for i in range(4)]
            n = a1 - k
            if realni and (n < 0 or min(clanovi) <= 0):
                return None
            tekst = t[pre + "niz"].format(**s, a1=z.broj(clanovi[0]), a2=z.broj(clanovi[1]),
                                          a3=z.broj(clanovi[2]), a4=z.broj(clanovi[3]))
            prikazano = clanovi
        else:
            x1 = q * rng.randint(0 if realni else lo // q, max(1, c.opseg // q))
            y1 = Fraction(rng.randint(0 if realni else lo, c.opseg))
            if not celi and q == 1:
                return None
            n = y1 - k * x1
            if c.dato == "tacka_nagib":
                promena = t["poveca"] if k > 0 else t["smanji"]
                tekst = t[pre + "tacka_nagib"].format(**s, k=z.broj(k if not realni else abs(k)), promena=promena,
                                                      x1=z.broj(x1), y1=z.broj(y1), tacka=z.tacke([(x1, y1)]))
                prikazano = [x1, y1, k]
            else:
                x2 = x1 + q * rng.randint(1, 3)
                y2 = y1 + k * (x2 - x1)
                if realni and (min(y1, y2, n) < 0):
                    return None
                tekst = t[pre + c.dato].format(**s, tacke=z.tacke([(x1, y1), (x2, y2)]), x1=z.broj(x1),
                                               y1=z.broj(y1), x2=z.broj(x2), y2=z.broj(y2))
                prikazano = [x1, y1, x2, y2]
        ocekivano = {"vrsta": "y", "k": str(k), "n": str(n)}
        odgovor = z.prava(k, n)
        kljucni = [k, n]

    if not z.u_nivou(prikazano, granice, granice.index(c.opseg)):
        return None
    return {
        "question": z.sklopi(tekst, t["pitanje"], t["uputstvo"]),
        "answer": odgovor,
        "podaci": {"ocekivano": ocekivano, "situacija": sit["kljuc"] if sit else None},
        "svojstva": {"kljucni_brojevi": [z.razlomak(v) for v in kljucni],
                     "prikazani_brojevi": [z.razlomak(v) for v in prikazano]},
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, tekstovi), lambda r: True)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    celi = all(Fraction(v).denominator == 1 for v in sv["kljucni_brojevi"])
    return {"brojevi": 0 if celi else 1,
            "opseg": z.nivo_opsega(sv["prikazani_brojevi"], sablon.atribut("opseg").vrednosti)}


def oceni(odgovor, entry) -> float:
    return z.oceni_pravu(odgovor, entry["metadata"]["ocekivano"])
