"""Implementacija šablona "funkcija_ili_ne": da li je relacija (skup parova) funkcija.

Ista četiri dela kao kod dve_tacke:
  procitaj_tekstove(g, iri)       -> tekstovi zadatka iz ontologije
  napravi(rng, config, sablon, t) -> pitanje, odgovor, podaci i svojstva jednog zadatka
  nivoi_iz_svojstava(sv, sablon)  -> nivo svakog atributa težine, izračunat iz zadatka
  oceni(odgovor, entry)           -> 1.0 ili 0.0
"""
from __future__ import annotations

import re
from random import Random

BROJEVI = range(10)          # x i y su od 0 do 9


# ---------------------------------------------------------------------------
# Biranje parova
# ---------------------------------------------------------------------------

def _konflikt_susedan(parovi) -> bool:
    """Da li postoje dva para sa istim x i različitim y koji stoje jedan do drugog."""
    return any(a[0] == b[0] and a[1] != b[1] for a, b in zip(parovi, parovi[1:]))


def _promesaj_dok(rng: Random, parovi: list, uslov) -> list:
    for _ in range(1000):
        rng.shuffle(parovi)
        if uslov(parovi):
            return parovi
    raise RuntimeError("Nije pronađen raspored parova")


def _ponovljeni_razdvojeni(parovi) -> bool:
    """Isti x (ili isti par) se ne pojavljuje na dva susedna mesta."""
    return all(a[0] != b[0] for a, b in zip(parovi, parovi[1:]))


def izaberi_parove(rng: Random, zamka: str, broj: int, je_funkcija: bool) -> list[tuple[int, int]]:
    if je_funkcija:
        if zamka == "nema_zamke":                         # svi x različiti, svi y različiti
            parovi = list(zip(rng.sample(BROJEVI, broj), rng.sample(BROJEVI, broj)))
            rng.shuffle(parovi)
            return parovi
        if zamka == "isti_y":                             # dva različita x, isti y
            ys = rng.sample(BROJEVI, broj - 1)
            ys.append(rng.choice(ys))
            parovi = list(zip(rng.sample(BROJEVI, broj), ys))
            rng.shuffle(parovi)
            return parovi
        # isti_par: jedan par naveden dvaput, ne jedan do drugog
        parovi = list(zip(rng.sample(BROJEVI, broj - 1), rng.sample(BROJEVI, broj - 1)))
        parovi.append(rng.choice(parovi))
        return _promesaj_dok(rng, parovi, _ponovljeni_razdvojeni)

    # Nije funkcija: jedan x ima dva različita y
    xs = rng.sample(BROJEVI, broj - 1)
    ys = rng.sample(BROJEVI, broj)                        # svi y različiti
    parovi = list(zip(xs, ys[:-1]))
    x_ponovljen = rng.choice(xs)
    dodatni = (x_ponovljen, ys[-1])
    if zamka == "nema_zamke":                             # ponovljeni x jedan do drugog
        rng.shuffle(parovi)
        i = next(i for i, p in enumerate(parovi) if p[0] == x_ponovljen)
        parovi.insert(i + rng.choice([0, 1]), dodatni)
        return parovi
    if zamka == "isti_par":                               # i dva različita x sa istim y
        drugi = [i for i, p in enumerate(parovi) if p[0] != x_ponovljen]
        i = rng.choice(drugi)
        y_isti = next(p[1] for p in parovi if p[0] == x_ponovljen)
        parovi[i] = (parovi[i][0], y_isti)
    parovi.append(dodatni)
    return _promesaj_dok(rng, parovi, _ponovljeni_razdvojeni)


# ---------------------------------------------------------------------------
# Svojstva i težina
# ---------------------------------------------------------------------------

def svojstva(parovi) -> dict:
    """Strukturna svojstva zadatka, izračunata samo iz parova."""
    parovi = [tuple(p) for p in parovi]
    po_x, po_y = {}, {}
    for x, y in set(parovi):
        po_x.setdefault(x, set()).add(y)
        po_y.setdefault(y, set()).add(x)
    return {
        "je_funkcija": all(len(v) == 1 for v in po_x.values()),
        "ima_isti_par": len(parovi) != len(set(parovi)),
        "ima_isti_y": any(len(v) > 1 for v in po_y.values()),
        "konflikt_susedan": _konflikt_susedan(parovi),
        "broj_parova": len(parovi),
    }


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    """Strukturna definicija težine: nivo svakog atributa određen je svojstvima zadatka."""
    if sv["je_funkcija"]:
        zamka = 2 if sv["ima_isti_par"] else 1 if sv["ima_isti_y"] else 0
    else:
        zamka = 2 if sv["ima_isti_y"] else 0 if sv["konflikt_susedan"] else 1
    return {"zamka": zamka, "broj_parova": sablon.atribut("broj_parova").vrednosti.index(sv["broj_parova"])}


# ---------------------------------------------------------------------------
# Tekst, odgovor, ocena
# ---------------------------------------------------------------------------

def procitaj_tekstove(g, iri: str) -> dict:
    from .ontologija import upit
    return upit(g, f"""SELECT ?tabela ?parovi ?pitanje ?uputstvo WHERE {{
        <{iri}> sab:tekstTabela ?tabela ; sab:tekstParovi ?parovi ; sab:pitanje ?pitanje ; sab:uputstvo ?uputstvo }}""")[0]


def _kao_tabela(parovi) -> str:
    return "| x | y |\n|---|---|\n" + "\n".join(f"| {x} | {y} |" for x, y in parovi)


def _kao_niz(parovi) -> str:
    t = [f"({x}, {y})" for x, y in parovi]
    return ", ".join(t[:-1]) + " i " + t[-1]


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    je_funkcija = rng.random() < 0.5                      # odgovor je pola-pola, nije atribut težine
    parovi = izaberi_parove(rng, c.zamka, c.broj_parova, je_funkcija)
    if c.prikaz == "tabela":
        tekst = tekstovi["tabela"].format(tabela=_kao_tabela(parovi))
    else:
        tekst = tekstovi["parovi"].format(parovi=_kao_niz(parovi))
    return {
        "question": f"{tekst}\n\n{tekstovi['pitanje']}\n{tekstovi['uputstvo']}",
        "answer": "da" if je_funkcija else "ne",
        "podaci": {"parovi": [list(p) for p in parovi]},
        "svojstva": svojstva(parovi),
    }


def oceni(odgovor, entry) -> float:
    """Poslednja reč da/ne (ili jeste/nije) u odgovoru."""
    if not isinstance(odgovor, str):
        return 0.0
    reci = re.findall(r"\b(da|ne|jeste|nije)\b", odgovor.lower())
    if not reci:
        return 0.0
    rec = {"jeste": "da", "nije": "ne"}.get(reci[-1], reci[-1])
    return float(rec == entry["answer"])
