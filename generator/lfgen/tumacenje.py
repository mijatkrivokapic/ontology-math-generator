"""8.F.B.4: tumačenje stope promene i početne vrednosti u kontekstu (izbor tačne tvrdnje)."""
from __future__ import annotations

from fractions import Fraction
from random import Random

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove

# Nivo zamke određen je vrstama netačnih tvrdnji koje se nude.
NIVO_VRSTE = {"nevezano": 0, "zamena": 1, "smer": 2, "obrnuto": 2}


def _recenice(t: dict, sit: dict, k: Fraction, n: Fraction, velicina: str, broj_ponuda: int, nivo: int, rng: Random):
    s = {"imeX": sit["imeX"], "jedX": sit["jedX"], "imeY": sit["imeY"], "jedY": sit["jedY"],
         "ImeY": z.veliko(sit["imeY"]), "ImeX": z.veliko(sit["imeX"])}
    raste = k > 0
    vk, vn = z.broj(abs(k)), z.broj(n)
    pov, sma = t["poveca"], t["smanji"]
    if velicina == "nagib":
        tacno = t["nagib"].format(**s, promena=pov if raste else sma, v=vk)
        vrste = {
            "zamena": [t["pocetna"].format(**s, v=vk)],
            "smer": [t["nagib"].format(**s, promena=sma if raste else pov, v=vk)],
            "obrnuto": [t["obrnuto"].format(**s, v=vk)],
            "nevezano": [t["nevezano_stalno"].format(**s, v=vk), t["nevezano_najvise"].format(**s, v=vk),
                         t["nevezano_kraj"].format(**s, v=vk), t["nevezano_dupli"].format(**s, v=vk)],
        }
    else:
        tacno = t["pocetna"].format(**s, v=vn)
        vrste = {
            "zamena": [t["nagib"].format(**s, promena=pov, v=vn)],
            "smer": [t["pocetna_obrnuto"].format(**s, v=vn)],
            "obrnuto": [t["nagib"].format(**s, promena=sma, v=vn)],
            "nevezano": [t["nevezano_stalno"].format(**s, v=vn), t["nevezano_najvise"].format(**s, v=vn),
                         t["nevezano_kraj"].format(**s, v=vn), t["nevezano_dupli"].format(**s, v=vn)],
        }
    potrebno = broj_ponuda - 1
    if nivo == 0:
        izabrano = [("nevezano", r) for r in rng.sample(vrste["nevezano"], potrebno)]
    elif nivo == 1:
        izabrano = [("zamena", vrste["zamena"][0])]
        izabrano += [("nevezano", r) for r in rng.sample(vrste["nevezano"], potrebno - 1)]
    else:
        teske = [("smer", vrste["smer"][0]), ("obrnuto", vrste["obrnuto"][0])]
        izabrano = [rng.choice(teske)] + ([("zamena", vrste["zamena"][0])] if potrebno >= 2 else [])
        ostale = [x for x in teske if x not in izabrano]
        izabrano += ostale[: max(0, potrebno - len(izabrano))]
        izabrano += [("nevezano", r) for r in rng.sample(vrste["nevezano"], max(0, potrebno - len(izabrano)))]
    return tacno, izabrano


def _jedan(rng: Random, c, sablon, tekstovi) -> dict | None:
    t = tekstovi["t"]
    sit = rng.choice(tekstovi["sit"])
    nivo = sablon.atribut("zamka").vrednosti.index(c.zamka)
    k = Fraction(rng.randint(1, 6)) if rng.random() < 0.6 else Fraction(rng.randint(3, 15), 2)
    if sit["smer"] == "opada":
        k = -k
        n = Fraction(rng.randint(4, 30) * 5)
    else:
        n = Fraction(rng.randint(1, 12)) if rng.random() < 0.7 else Fraction(rng.randint(2, 20) * 5)
    if k == n or abs(k) == n:
        return None
    koef = "" if abs(k) == 1 else z.broj(abs(k))
    funkcija = f"y = {koef}x + {z.broj(n)}" if k > 0 else f"y = {z.broj(n)} - {koef}x"
    tekst = t["uvod"].format(uvod=sit["uvod"], funkcija=funkcija, imeX=sit["imeX"],
                             jedX=sit["jedX"], imeY=sit["imeY"], jedY=sit["jedY"])
    broj = abs(k) if c.velicina == "nagib" else n
    tacno, distraktori = _recenice(t, sit, k, n, c.velicina, c.broj_ponuda, nivo, rng)
    if len({tacno, *[d for _, d in distraktori]}) != c.broj_ponuda:
        return None
    ponude, _, slovo = z.izbor(rng, tacno, [d for _, d in distraktori])
    return {
        "question": z.sklopi(tekst, t["pitanje"].format(broj=z.broj(broj)), t["uputstvo"], ponude),
        "answer": slovo,
        "podaci": {"situacija": sit["kljuc"], "k": z.razlomak(k), "n": z.razlomak(n), "tacna_tvrdnja": tacno},
        "svojstva": {"vrste_distraktora": sorted({v for v, _ in distraktori}), "broj_ponuda": c.broj_ponuda},
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, tekstovi), lambda r: True)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    return {"zamka": max(NIVO_VRSTE[v] for v in sv["vrste_distraktora"]),
            "broj_ponuda": sablon.atribut("broj_ponuda").vrednosti.index(sv["broj_ponuda"])}


def oceni(odgovor, entry) -> float:
    return z.oceni_slovo(odgovor, entry["answer"])
