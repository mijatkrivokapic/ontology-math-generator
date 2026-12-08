"""8.F.B.5: kvalitativan opis grafika (izlomljena linija) i izbor grafika prema opisu."""
from __future__ import annotations

import itertools
from random import Random

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove
PONASANJA = ("raste", "opada", "konstantna")


def _obrasci(duzina: int) -> list[tuple]:
    """Svi nizovi ponašanja date dužine u kojima se susedni delovi razlikuju."""
    return [p for p in itertools.product(PONASANJA, repeat=duzina) if all(a != b for a, b in zip(p, p[1:]))]


def _razlika(a, b) -> int:
    return sum(x != y for x, y in zip(a, b))


def _tacke(rng: Random, obrazac) -> list[tuple[int, int]]:
    x, y = 0, rng.randint(2, 6)
    tacke = [(x, y)]
    for p in obrazac:
        x += rng.randint(1, 3)
        y = y + rng.randint(1, 4) if p == "raste" else max(0, y - rng.randint(1, 4)) if p == "opada" else y
        if p == "opada" and y == tacke[-1][1]:
            return None
        tacke.append((x, y))
    return tacke


def _opis(t: dict, obrazac, subjekt: str) -> str:
    glagoli = [t[p] for p in obrazac]
    if len(glagoli) == 1:
        tekst = t["opis_1"].format(a=glagoli[0])
    elif len(glagoli) == 2:
        tekst = t["opis_2"].format(a=glagoli[0], b=glagoli[1])
    elif len(glagoli) == 3:
        tekst = t["opis_3"].format(a=glagoli[0], b=glagoli[1], c=glagoli[2])
    else:
        tekst = t["opis_4"].format(a=glagoli[0], b=glagoli[1], c=glagoli[2], d=glagoli[3])
    return f"{subjekt} {tekst}"


def _jedan(rng: Random, c, sablon, tekstovi) -> dict | None:
    t = tekstovi["t"]
    obrazac = rng.choice(_obrasci(c.broj_delova))
    tacke = _tacke(rng, obrazac)
    if tacke is None:
        return None
    slicni = c.slicnost == "slicni"

    if c.zadatak == "opis_grafika":
        raspon = 2 if slicni else 1
        if raspon > c.broj_delova:
            return None
        i = rng.randrange(c.broj_delova - raspon + 1)
        deo = obrazac[i:i + raspon]
        tacno = _opis(t, deo, t["subjekt_y"])
        drugi = [o for o in _obrasci(raspon) if o != deo]
        if slicni:
            drugi.sort(key=lambda o: (_razlika(o, deo), rng.random()))
        else:
            rng.shuffle(drugi)
        distraktori = [_opis(t, o, t["subjekt_y"]) for o in drugi[:3]]
        if len(distraktori) < 2:
            return None
        tekst = t["grafik"].format(tacke=z.tacke(tacke))
        pitanje = t["pitanje_opis"].format(a=tacke[i][0], b=tacke[i + raspon][0])
        sv = {"raspon": raspon, "broj_delova": c.broj_delova}
        podaci = {"tacke": [list(p) for p in tacke], "interval": [tacke[i][0], tacke[i + raspon][0]]}

    else:   # izbor_grafika
        subjekt_kljuc = rng.choice(sorted(k for k in t if k.startswith("subjekt_") and k != "subjekt_y"))
        drugi = [o for o in _obrasci(c.broj_delova) if o != obrazac]
        if slicni:
            blizu = [o for o in drugi if _razlika(o, obrazac) == 1]
            if not blizu:
                return None
            izabrani = [rng.choice(blizu)]
            izabrani += rng.sample([o for o in drugi if o not in izabrani], 2)
        else:
            daleko = [o for o in drugi if _razlika(o, obrazac) >= 2]
            if len(daleko) < 3:
                return None
            izabrani = rng.sample(daleko, 3)
        tekst = _opis(t, obrazac, t[subjekt_kljuc]) + " " + t["izbor_uvod"]
        grafici = [z.tacke(tacke)]
        for o in izabrani:
            tk = _tacke(rng, o)
            if tk is None:
                return None
            grafici.append(z.tacke(tk))
        tacno, distraktori = grafici[0], grafici[1:]
        pitanje = t["pitanje_izbor"]
        sv = {"min_razlika": min(_razlika(o, obrazac) for o in izabrani), "broj_delova": c.broj_delova}
        podaci = {"situacija": subjekt_kljuc.removeprefix("subjekt_")}

    ponude, _, slovo = z.izbor(rng, tacno, distraktori)
    return {
        "question": z.sklopi(tekst, pitanje, t["uputstvo"], ponude),
        "answer": slovo,
        "podaci": {"obrazac": list(obrazac), **podaci},
        "svojstva": sv,
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, tekstovi), lambda r: True)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    slicnost = (sv["raspon"] == 2) if "raspon" in sv else (sv["min_razlika"] == 1)
    return {"broj_delova": sablon.atribut("broj_delova").vrednosti.index(sv["broj_delova"]),
            "slicnost": int(slicnost)}


def oceni(odgovor, entry) -> float:
    return z.oceni_slovo(odgovor, entry["answer"])
