"""HSF-IF.B.6: prosečna brzina promene funkcije na intervalu (formula, tabela, grafik, tumačenje)."""
from __future__ import annotations

from fractions import Fraction
from random import Random

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove
STEPEN = {"linearna": 1, "kvadratna": 2, "kubna": 3}


def _koeficijenti(rng: Random, vrsta: str) -> list[Fraction]:
    """[a3, a2, a1, a0]; vodeći koeficijent određen vrstom funkcije."""
    nenula = [i for i in range(-3, 4) if i != 0]
    if vrsta == "linearna":
        a1 = Fraction(rng.choice(nenula + [i * 2 + 1 for i in range(-3, 3)]), rng.choice([1, 2]))
        return [Fraction(0), Fraction(0), a1, Fraction(rng.randint(-5, 5))]
    # Sa celim koeficijentima prosečna brzina promene je uvek ceo broj (q − p deli f(q) − f(p)),
    # pa se za necele rezultate koristi koeficijent oblika m/2.
    imenilac = rng.choice([1, 2])
    if vrsta == "kvadratna":
        return [Fraction(0), Fraction(rng.choice(nenula), imenilac), Fraction(rng.randint(-4, 4)),
                Fraction(rng.randint(-5, 5))]
    return [Fraction(rng.choice([-1, 1])), Fraction(rng.choice([0, rng.choice(nenula)])),
            Fraction(rng.randint(-3, 3), imenilac), Fraction(rng.randint(-4, 4))]


def _f(koef, x) -> Fraction:
    a3, a2, a1, a0 = koef
    return a3 * x ** 3 + a2 * x ** 2 + a1 * x + a0


def _formula(koef) -> str:
    clanovi = []
    for stepen, a in zip((3, 2, 1, 0), koef):
        if a == 0:
            continue
        v = z.razlomak(abs(a))
        x = {3: "x³", 2: "x²", 1: "x", 0: ""}[stepen]
        v = "" if v == "1" and x else f"({v})" if "/" in v and x else v
        clanovi.append(("-" if a < 0 else "+") + " " + v + x)
    s = " ".join(clanovi)
    return "f(x) = " + (s[2:] if s.startswith("+ ") else "-" + s[2:])


def _jedan(rng: Random, c, sablon, tekstovi) -> dict | None:
    t = tekstovi["t"]
    koef = _koeficijenti(rng, c.vrsta_funkcije)
    pocetak = 0 if c.prikaz == "kontekst" else -3
    xs = sorted(rng.sample(range(pocetak, pocetak + 8), 5))
    p, q = sorted(rng.sample(xs, 2))
    if q - p < 2:
        return None
    if c.prikaz == "kontekst":
        pomeraj = -min(_f(koef, x) for x in xs) + rng.randint(0, 10)
        koef = koef[:3] + [koef[3] + pomeraj]
    vr = [_f(koef, x) for x in xs]
    prosek = (_f(koef, q) - _f(koef, p)) / (q - p)
    if prosek == 0:
        return None
    ponude = None
    if c.prikaz == "formula":
        tekst = t["formula"].format(formula=_formula(koef))
    elif c.prikaz == "tabela":
        tekst = t["tabela"].format(tabela=z.tabela(list(zip(xs, vr)), ("x", "f(x)")))
    elif c.prikaz == "grafik":
        tekst = t["grafik"].format(tacke=z.tacke(list(zip(xs, vr))))
    if c.prikaz != "kontekst":
        pitanje = t["pitanje"].format(p=p, q=q)
        uputstvo = t["uputstvo_broj"]
        odgovor, ocena = z.razlomak(prosek), {"vrsta": "broj", "tacno": z.razlomak(prosek)}
    else:
        sit = rng.choice(tekstovi["sit"])
        s = {"imeY": sit["imeY"], "jedX": sit["jedX"], "jedY": sit["jedY"], "p": p, "q": q}
        zaglavlje = (f"{sit['imeX']} ({sit['jedX']})", f"{sit['imeY']} ({sit['jedY']})")
        tekst = sit["uvod"] + "\n\n" + z.tabela(list(zip(xs, vr)), zaglavlje)
        raste, opada = t["rasla"], t["opadala"]
        ukupno = _f(koef, q) - _f(koef, p)
        tacno = t["tumacenje"].format(**s, promena=raste if prosek > 0 else opada, v=z.broj(abs(prosek)))
        distraktori = [
            t["tumacenje"].format(**s, promena=raste if ukupno > 0 else opada, v=z.broj(abs(ukupno))),
            t["tumacenje"].format(**s, promena=opada if prosek > 0 else raste, v=z.broj(abs(prosek))),
            t["vrednost"].format(**s, v=z.broj(prosek)),
        ]
        if len({tacno, *distraktori}) != 4 or _f(koef, q) == prosek:
            return None
        ponude, _, slovo = z.izbor(rng, tacno, distraktori)
        pitanje, uputstvo = t["pitanje_tumacenje"].format(p=p, q=q), t["uputstvo_slovo"]
        odgovor, ocena = slovo, {"vrsta": "slovo", "tacno": slovo}
    return {
        "question": z.sklopi(tekst, pitanje, uputstvo, ponude),
        "answer": odgovor,
        "podaci": {"koeficijenti": [z.razlomak(a) for a in koef], "interval": [p, q],
                   "prosek": z.razlomak(prosek), "ocena": ocena},
        "svojstva": {"stepen": max(i for i, a in zip((3, 2, 1, 0), koef) if a != 0 or i == 0),
                     "prosek": z.razlomak(prosek)},
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    zeljeni = sablon.atribut("rezultat").vrednosti.index(c.rezultat)
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, tekstovi),
                       lambda r: int(Fraction(r["svojstva"]["prosek"]).denominator != 1) == zeljeni)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    return {"vrsta_funkcije": sv["stepen"] - 1, "rezultat": int(Fraction(sv["prosek"]).denominator != 1)}


def oceni(odgovor, entry) -> float:
    o = entry["metadata"]["ocena"]
    return z.oceni_broj(odgovor, o["tacno"]) if o["vrsta"] == "broj" else z.oceni_slovo(odgovor, o["tacno"])
