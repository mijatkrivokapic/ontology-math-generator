"""Implementacija šablona "dve_tacke": nagib k i početna vrednost n prave kroz dve tačke.

Modul implementacije daje četiri funkcije koje generator poziva:
  procitaj_tekstove(g, iri)       -> tekstovi zadatka iz ontologije
  napravi(rng, config, sablon, t) -> pitanje, odgovor, podaci i svojstva jednog zadatka
  nivoi_iz_svojstava(sv, sablon)  -> nivo svakog atributa težine, izračunat iz zadatka
  oceni(odgovor, entry)           -> 1.0 ili 0.0
Šta se meri, koji nivoi postoje i kako zadatak glasi, čita se iz ontologije.
"""
from __future__ import annotations

from math import gcd
from random import Random

from sympy import Rational, Symbol, linsolve

from . import provera


class NemaZadatka(RuntimeError):
    """Za zadate nivoe nije pronađen zadatak koji zadovoljava ograničenja."""


def _nagib(rng: Random, vrsta: str, opseg: int) -> Rational:
    kmax = max(2, min(5, opseg // 2))
    if vrsta.startswith("ceo"):
        k = Rational(rng.randint(1, kmax))
    else:
        imenioci = [2, 3, 4] + ([5] if opseg >= 20 else [])
        q = rng.choice(imenioci)
        brojioci = [p for p in range(1, 3 * q) if gcd(p, q) == 1 and p % q != 0]
        k = Rational(rng.choice(brojioci), q)
    return -k if vrsta.endswith("negativan") else k


def _x_koordinate(rng: Random, polozaj: str, korak: int, opseg: int, realni: bool) -> tuple[int, int]:
    """Vraća (x1, x2) u redosledu u kom se tačke navode u zadatku. korak = imenilac nagiba."""
    donja = 0 if realni else -opseg
    if polozaj == "na_y_osi":
        x2 = korak * rng.randint(1, max(1, opseg // korak))
        return 0, x2
    if polozaj == "uzastopni_x":
        x1 = rng.randint(max(donja, 1 if realni else donja), opseg - 1)
        return x1, x1 + 1
    # razmaknuti_x i obrnut_redosled: |dx| >= 2, dx deljivo imeniocem, nijedna tačka na y-osi
    m_min = 1 if korak >= 2 else 2
    x_min = 1 if realni else donja
    m_max = (opseg - x_min) // korak
    if m_max < m_min:
        return 0, 0                      # nemoguće za ovaj opseg; odbacuje se kao iste tačke
    dx = korak * rng.randint(m_min, m_max)
    x1 = rng.randint(x_min, opseg - dx)
    x2 = x1 + dx
    if polozaj == "obrnut_redosled":
        x1, x2 = x2, x1
    return x1, x2


def uzorkuj(rng: Random, vrsta_nagiba: str, polozaj_tacaka: str, opseg: int, prethodni_opseg: int,
            kontekst: str, max_pokusaja: int = 5000) -> dict:
    """Odbacivanjem traži tačke koje imaju tačno zadate nivoe atributa i zadovoljavaju ograničenja."""
    realni = kontekst == "realni"
    for _ in range(max_pokusaja):
        k = _nagib(rng, vrsta_nagiba, opseg)
        x1, x2 = _x_koordinate(rng, polozaj_tacaka, k.q, opseg, realni)
        if x1 == x2:                                                       # razlicite_tacke
            continue
        if polozaj_tacaka != "na_y_osi" and 0 in (x1, x2):
            continue
        y1 = rng.randint(0 if realni else -opseg, opseg)
        if polozaj_tacaka == "na_y_osi":
            n = Rational(y1)
        else:
            n = y1 - k * x1
        y2 = k * x2 + n
        if not y2.is_integer:                                              # celobrojne_tacke
            continue
        y2 = int(y2)
        koordinate = [x1, y1, x2, y2]
        if max(abs(c) for c in koordinate) > opseg:                        # u_opsegu
            continue
        if max(abs(c) for c in koordinate) <= prethodni_opseg:             # tačno ovaj nivo opsega
            continue
        if realni and (min(koordinate) < 0 or n < 0):                      # realni_nenegativno
            continue
        return {"x1": x1, "y1": y1, "x2": x2, "y2": y2, "k": k, "n": n}
    raise NemaZadatka(f"Nema zadatka za vrsta_nagiba={vrsta_nagiba}, polozaj_tacaka={polozaj_tacaka}, "
                      f"opseg={opseg}, kontekst={kontekst}")


def resi(x1: int, y1: int, x2: int, y2: int) -> tuple[Rational, Rational]:
    """Nezavisno rešenje sistemom jednačina k*x + n = y (SymPy)."""
    k, n = Symbol("k"), Symbol("n")
    (rk, rn), = linsolve([k * x1 + n - y1, k * x2 + n - y2], [k, n])
    return Rational(rk), Rational(rn)


def svojstva(x1: int, y1: int, x2: int, y2: int) -> dict:
    """Strukturna svojstva zadatka, izračunata samo iz datih tačaka."""
    k, n = resi(x1, y1, x2, y2)
    return {
        "k": str(k), "n": str(n),
        "nagib_ceo": bool(k.is_integer), "nagib_negativan": bool(k < 0),
        "n_ceo": bool(n.is_integer),
        "tacka_na_y_osi": x1 == 0,
        "dx": x2 - x1,
        "max_koordinata": max(abs(x1), abs(y1), abs(x2), abs(y2)),
    }


def nivoi_iz_svojstava(sv: dict, sablon_ili_opseg) -> dict[str, int]:
    """Strukturna definicija težine: nivo svakog atributa određen je svojstvima zadatka."""
    vrednosti_opsega = (sablon_ili_opseg if isinstance(sablon_ili_opseg, list)
                        else sablon_ili_opseg.atribut("opseg").vrednosti)
    vrsta = (0 if sv["nagib_ceo"] else 2) + (1 if sv["nagib_negativan"] else 0)
    if sv["tacka_na_y_osi"]:
        polozaj = 0
    elif sv["dx"] == 1:
        polozaj = 1
    elif sv["dx"] > 1:
        polozaj = 2
    else:
        polozaj = 3
    opseg = next(i for i, r in enumerate(vrednosti_opsega) if sv["max_koordinata"] <= r)
    return {"vrsta_nagiba": vrsta, "polozaj_tacaka": polozaj, "opseg": opseg}


# ---------------------------------------------------------------------------
# Tekstovi i sklapanje zadatka
# ---------------------------------------------------------------------------

def procitaj_tekstove(g, iri: str) -> dict:
    from .ontologija import upit
    scenariji = upit(g, f"""
        SELECT ?sc ?kontekst ?smer ?zx ?zy ?tTab ?tOpis ?pN ?pP ?pO WHERE {{
          <{iri}> sab:scenario ?sc . ?sc sab:kontekst ?kontekst ; sab:smer ?smer ;
            sab:zaglavljeX ?zx ; sab:zaglavljeY ?zy ; sab:tekstTabela ?tTab ; sab:tekstOpis ?tOpis ;
            sab:pitanjeNagib ?pN ; sab:pitanjePocetna ?pP ; sab:pitanjeOba ?pO .
        }} ORDER BY ?sc""")
    u = upit(g, f"""SELECT ?n ?p ?o ?z WHERE {{ <{iri}> sab:uputstvoNagib ?n ; sab:uputstvoPocetna ?p ;
                    sab:uputstvoOba ?o ; sab:uputstvoZnakRealni ?z }}""")[0]
    return {"scenariji": scenariji,
            "uputstva": {"nagib": u["n"], "pocetna": u["p"], "oba": u["o"], "znak_realni": u["z"]}}


def _tabela(zx: str, zy: str, x1, y1, x2, y2) -> str:
    return f"| {zx} | {zy} |\n|---|---|\n| {x1} | {y1} |\n| {x2} | {y2} |"


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    ni = c.nivoi()
    opsezi = sablon.atribut("opseg").vrednosti
    prethodni = opsezi[ni["opseg"] - 1] if ni["opseg"] > 0 else 0
    t = uzorkuj(rng, c.vrsta_nagiba, c.polozaj_tacaka, c.opseg, prethodni, c.kontekst)
    k, n = t["k"], t["n"]

    if c.kontekst == "matematicki":
        kandidati = [sc for sc in tekstovi["scenariji"] if sc["kontekst"] == "matematicki"]
    else:
        smer = "raste" if k > 0 else "opada"
        kandidati = [sc for sc in tekstovi["scenariji"] if sc["kontekst"] == "realni" and sc["smer"] == smer]
    sc = rng.choice(kandidati)
    if c.reprezentacija == "tabela":
        tekst = sc["tTab"].format(tabela=_tabela(sc["zx"], sc["zy"], t["x1"], t["y1"], t["x2"], t["y2"]))
    else:
        tekst = sc["tOpis"].format(**{key: t[key] for key in ("x1", "y1", "x2", "y2")})
    pitanje = {"nagib": sc["pN"], "pocetna": sc["pP"], "oba": sc["pO"]}[c.trazi]
    uputstvo = tekstovi["uputstva"][c.trazi]
    if c.kontekst == "realni" and c.trazi != "pocetna":
        uputstvo += " " + tekstovi["uputstva"]["znak_realni"]

    return {
        "question": f"{tekst}\n\n{pitanje}\n{uputstvo}",
        "answer": provera.kanonski(k, n, c.trazi),
        "podaci": {"scenario": sc["sc"].rsplit("#", 1)[-1],
                   "tacke": [[t["x1"], t["y1"]], [t["x2"], t["y2"]]], "k": str(k), "n": str(n)},
        "svojstva": svojstva(t["x1"], t["y1"], t["x2"], t["y2"]),
    }


def oceni(odgovor, entry) -> float:
    m = entry["metadata"]
    return provera.oceni(odgovor, provera._broj(m["k"]), provera._broj(m["n"]), m["trazi"])
