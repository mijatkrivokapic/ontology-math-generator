"""8.EE.B.5: proporcionalne veze (grafik, jedinična stopa kao nagib, poređenje dve veze)."""
from __future__ import annotations

from fractions import Fraction
from random import Random

from . import zajednicko as z

procitaj_tekstove = z.procitaj_tekstove


def _veza(sit, x, y, t) -> str:
    return t["par"].format(x=z.broj(x), jedX=sit["jedX"], imeY=sit["imeY"], y=z.broj(y), jedY=sit["jedY"])


def _x_za(k: Fraction, granica: int, rng: Random) -> int:
    """x je umnožak imenioca nagiba, pa je y = kx ceo broj."""
    q = k.denominator
    return q * rng.randint(1, max(1, granica // q))


def _jedan(rng: Random, c, sablon, t, sit) -> dict | None:
    granice = sablon.atribut("opseg").vrednosti
    nivo_ops = granice.index(c.opseg)
    k = z.nasumicna_stopa(rng, sablon.atribut("stopa").vrednosti.index(c.stopa), najveca=12)
    uvod = t["uvod"].format(uvod=sit["uvod"], imeX=sit["imeX"], jedX=sit["jedX"], imeY=sit["imeY"], jedY=sit["jedY"])
    x0 = _x_za(k, c.opseg, rng)
    if k * x0 > c.opseg:
        return None

    ponude = None
    if c.zadatak == "stopa":
        a = _x_za(k, c.opseg, rng)
        b = k * a
        tekst = uvod + " " + t["grafik_kroz"].format(tacka=z.tacke([(a, b)]))
        pitanje = t["pitanje_stopa"].format(jedX=sit["jedX"], jedY=sit["jedY"])
        prikazano = [a, b]
        odgovor, ocena = z.razlomak(k), {"vrsta": "broj", "tacno": z.razlomak(k)}
        uputstvo = t["uputstvo_broj"]
        dodatno = {"tacka": [z.razlomak(a), z.razlomak(b)]}

    elif c.zadatak == "grafik":
        a = _x_za(k, c.opseg, rng)
        b = k * a
        tacno = (a, b)
        kandidati = [(b, a), (a, b + k), (a, a + k), (a + k.denominator, b), (a, b - 1), (2 * a, b)]
        distraktori = []
        for d in kandidati:
            if d != tacno and d[1] != k * d[0] and d not in distraktori and min(d) > 0:
                distraktori.append(d)
        if len(distraktori) < 3:
            return None
        distraktori = distraktori[:3]
        ponude, _, slovo = z.izbor(rng, z.tacke([tacno]), [z.tacke([d]) for d in distraktori])
        tekst = uvod + " " + _veza(sit, x0, k * x0, t)
        pitanje = t["pitanje_grafik"]
        prikazano = [x0, k * x0, *tacno, *[v for d in distraktori for v in d]]
        odgovor, ocena = slovo, {"vrsta": "slovo", "tacno": slovo}
        uputstvo = t["uputstvo_slovo"]
        dodatno = {"tacke_ponude": [[z.razlomak(a), z.razlomak(b)] for a, b in [tacno, *distraktori]]}

    else:   # poredjenje
        k2 = z.nasumicna_stopa(rng, sablon.atribut("stopa").vrednosti.index(c.stopa), najveca=12)
        if k2 == k:
            return None
        xs = sorted(rng.sample(range(1, max(4, c.opseg // k.denominator + 1)), 3))
        redovi = [(k.denominator * x, k * k.denominator * x) for x in xs]
        x2 = _x_za(k2, c.opseg, rng)
        if rng.random() < 0.5:
            opis_b = t["veza_b_jednacina"].format(k=z.broj(k2))
            prikazano_b = [k2]
        else:
            opis_b = t["veza_b_opis"].format(veza=_veza(sit, x2, k2 * x2, t))
            prikazano_b = [x2, k2 * x2]
        tekst = (uvod + "\n\n" + t["veza_a"].format(tabela=z.tabela(redovi, (f"x ({sit['jedX']})", f"y ({sit['jedY']})")))
                 + "\n\n" + opis_b)
        pitanje = t["pitanje_poredjenje"]
        prikazano = [v for r in redovi for v in r] + prikazano_b
        slovo = "A" if k > k2 else "B"
        odgovor, ocena = slovo, {"vrsta": "slovo", "tacno": slovo}
        uputstvo = t["uputstvo_ab"]
        dodatno = {"stopa_b": z.razlomak(k2)}

    if not z.u_nivou(prikazano, granice, granice.index(c.opseg)):
        return None
    return {
        "question": z.sklopi(tekst, pitanje, uputstvo, ponude),
        "answer": odgovor,
        "podaci": {"situacija": sit["kljuc"], "stopa_vrednost": z.razlomak(k), "ocena": ocena, **dodatno},
        "svojstva": {"vrste_stopa": [z.vrsta_broja(k)] + ([z.vrsta_broja(Fraction(dodatno["stopa_b"]))]
                                                            if "stopa_b" in dodatno else []),
                     "prikazani_brojevi": [z.razlomak(v) for v in prikazano]},
    }


def napravi(rng: Random, c, sablon, tekstovi: dict) -> dict:
    t = tekstovi["t"]
    return z.ponavljaj(lambda: _jedan(rng, c, sablon, t, rng.choice(tekstovi["sit"])), lambda r: True)


def nivoi_iz_svojstava(sv: dict, sablon) -> dict[str, int]:
    return {"stopa": max(sv["vrste_stopa"]),
            "opseg": z.nivo_opsega(sv["prikazani_brojevi"], sablon.atribut("opseg").vrednosti)}


def oceni(odgovor, entry) -> float:
    o = entry["metadata"]["ocena"]
    return z.oceni_broj(odgovor, o["tacno"]) if o["vrsta"] == "broj" else z.oceni_slovo(odgovor, o["tacno"])
