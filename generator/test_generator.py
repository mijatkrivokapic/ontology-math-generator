"""Testovi generatora (pytest)."""
import itertools
import warnings

import pytest
import reasoning_gym as rg
from rdflib import Literal, Namespace

warnings.filterwarnings("ignore")

from lfgen import dataset_za_nivo, procitaj_sablone, proveri_shacl, q_matrica, registruj, ucitaj_graf
from lfgen.dve_tacke import resi

IME = "lf_8fb4_dve_tacke"
SAB = Namespace("https://example.org/linearne-funkcije/sabloni#")
LF = Namespace("https://example.org/linearne-funkcije/lc#")
SVI = registruj()
S = SVI[IME]
Dataset, Config = rg.factory.DATASETS[IME]


def test_shacl_ispravan_sablon():
    ok, izvestaj = proveri_shacl(ucitaj_graf())
    assert ok, izvestaj


def test_shacl_otkriva_pogresnu_vestinu_i_nedozvoljenu_vrednost():
    g = ucitaj_graf()
    g.remove((SAB.P1, SAB.meri, None))
    g.add((SAB.P1, SAB.meri, LF["lc_19cec163-412b-5bb2-bddf-f54d76cbd37a"]))   # veština iz 8.F.A.3
    u = next(g.objects(SAB.F1, SAB.uslov))
    g.remove((u, SAB.vrednost, None)); g.add((u, SAB.vrednost, Literal("grafik")))
    ok, izvestaj = proveri_shacl(g)
    assert not ok
    assert "ne podržava standard" in izvestaj and "nije dozvoljena" in izvestaj


def test_registracija_otkriva_kombinaciju_bez_pravila():
    from lfgen.ontologija import procitaj_sablone
    from lfgen.registracija import proveri_pokrivenost
    g = ucitaj_graf()
    g.remove((SAB.T_8FB4_dve_tacke, SAB.pravilo, SAB.P8))
    s = next(x for x in procitaj_sablone(g) if x.rg_ime == IME)
    with pytest.raises(ValueError, match="nijedno pravilo"):
        proveri_pokrivenost(s)


def test_sablon_procitan_iz_ontologije():
    assert S.standard == "8.F.B.4"
    assert [a.ime for a in S.atributi_tezine] == ["vrsta_nagiba", "polozaj_tacaka", "opseg"]
    assert all(len(a.nivoi) == 4 for a in S.atributi_tezine)
    assert len(S.pravila) == 9 and len(S.kompetencije) == 9      # P9: realni + oba -> modelovanje


def test_registrovan_u_reasoning_gym_sa_kurikulumom():
    assert IME in rg.factory.DATASETS and rg.factory.has_curriculum(IME)
    ds = rg.create_dataset(IME, size=3, seed=1)
    assert len(list(ds)) == 3


@pytest.mark.parametrize("nivoi", [n for n in itertools.product(range(4), repeat=3) if not (n[0] >= 2 and n[1] == 1)])
@pytest.mark.parametrize("kontekst", ["matematicki", "realni"])
def test_svaki_zadatak_ima_tacan_odgovor_i_nivo(nivoi, kontekst):
    kw = {a.ime: a.vrednosti[l] for a, l in zip(S.atributi_tezine, nivoi)}
    ds = Dataset(Config(**kw, kontekst=kontekst, trazi="oba", seed=5, size=50))
    for e in ds:
        m = e["metadata"]
        (x1, y1), (x2, y2) = m["tacke"]
        k, n = resi(x1, y1, x2, y2)
        assert (str(k), str(n)) == (m["k"], m["n"])
        assert m["difficulty"]["nivoi"] == m["difficulty"]["nivoi_iz_svojstava"]
        assert ds.score_answer(e["answer"], e) == 1.0
        if kontekst == "realni":
            assert min(x1, y1, x2, y2) >= 0 and n >= 0


def test_nekompatibilni_nivoi_se_odbijaju():
    with pytest.raises(ValueError, match="Nekompatibilni"):
        Config(vrsta_nagiba="razlomak_pozitivan", polozaj_tacaka="uzastopni_x").validate()


def test_isti_seed_isti_zadaci():
    a = [e["question"] for e in dataset_za_nivo(IME, 2, size=20, seed=11)]
    b = [e["question"] for e in dataset_za_nivo(IME, 2, size=20, seed=11)]
    assert a == b


@pytest.mark.parametrize("odgovor,ocena", [
    ("k = -3/4, n = -47/4", 1.0), ("k = -0.75, n = -11.75", 1.0), ("y = -3/4x - 47/4", 1.0),
    ("k = −3/4, n = −47/4", 1.0), ("k = -3/4, n = -11,75", 1.0), ("prvo k = 1, na kraju k = -3/4, n = -47/4", 1.0),
    ("k = 3/4, n = -47/4", 0.0), ("k = -3/4", 0.0), ("", 0.0), (None, 0.0)])
def test_ocenjivanje(odgovor, ocena):
    e = {"answer": "k = -3/4, n = -47/4", "metadata": {"k": "-3/4", "n": "-47/4", "trazi": "oba"}}
    assert Dataset(Config()).score_answer(odgovor, e) == ocena


def test_q_matrica():
    zadaci = []
    for kont, rep, tr in itertools.product(["matematicki", "realni"], ["tabela", "opis"], ["nagib", "pocetna", "oba"]):
        zadaci += list(dataset_za_nivo(IME, 1, size=2, seed=0, kontekst=kont, reprezentacija=rep, trazi=tr))
    kolone, redovi = q_matrica(zadaci, S)
    assert len(kolone) == 9
    for z, r in zip(zadaci, redovi):
        m = z["metadata"]
        assert sum(r) == (1 if m["trazi"] != "oba" else 3 if m["kontekst"] == "realni" else 2)
    assert all(sum(col) > 0 for col in zip(*redovi))     # svaka veština je pokrivena


# ---------------------------------------------------------------------------
# Šablon 8.F.A.1: da li je relacija funkcija
# ---------------------------------------------------------------------------

IME_F = "lf_8fa1_funkcija"
SF = SVI[IME_F]


def test_8fa1_procitan_iz_ontologije():
    assert SF.standard == "8.F.A.1"
    assert [a.ime for a in SF.atributi_tezine] == ["zamka", "broj_parova"]
    assert len(SF.kompetencije) == 2


@pytest.mark.parametrize("nivo", [0, 1, 2])
@pytest.mark.parametrize("prikaz", ["tabela", "parovi"])
def test_8fa1_odgovor_i_nivo(nivo, prikaz):
    ds = dataset_za_nivo(IME_F, nivo, size=300, seed=nivo, prikaz=prikaz)
    odgovori = []
    for e in ds:
        m = e["metadata"]
        sv = m["svojstva"]
        assert e["answer"] == ("da" if sv["je_funkcija"] else "ne")
        assert m["difficulty"]["nivoi"] == m["difficulty"]["nivoi_iz_svojstava"]
        assert len(m["parovi"]) == sv["broj_parova"]
        assert ds.score_answer(e["answer"], e) == 1.0
        assert ds.score_answer("ne" if e["answer"] == "da" else "da", e) == 0.0
        assert len(m["kompetencije"]) == 1
        odgovori.append(e["answer"])
    assert 0.35 < odgovori.count("da") / len(odgovori) < 0.65      # odgovori su izbalansirani


@pytest.mark.parametrize("odgovor,ocena", [("da", 1.0), ("Da.", 1.0), ("jeste", 1.0), ("Da li je? Jeste, jeste.", 1.0),
                                           ("ne", 0.0), ("nije", 0.0), ("", 0.0), (None, 0.0)])
def test_8fa1_ocenjivanje(odgovor, ocena):
    e = {"answer": "da", "metadata": {}}
    assert rg.factory.DATASETS[IME_F][0](rg.factory.DATASETS[IME_F][1]()).score_answer(odgovor, e) == ocena


# ---------------------------------------------------------------------------
# Svi šabloni: zajedničke provere
# ---------------------------------------------------------------------------

from fractions import Fraction

import sympy as sp
from rdflib import URIRef
from rdflib.namespace import DCTERMS, RDF

from lfgen.registracija import implementacija

NOVI = sorted(set(SVI) - {IME, IME_F})


def _kombinacije(s):
    imena = list(s.atributi_kompetencije)
    return [dict(zip(imena, v)) for v in itertools.product(*(s.atributi_kompetencije[i]["dozvoljeno"] for i in imena))]


def _nivoi(s):
    return list(itertools.product(*(range(len(a.nivoi)) for a in s.atributi_tezine)))


SLUCAJEVI = [(ime, tuple(k.items()), n) for ime in NOVI for k in _kombinacije(SVI[ime]) for n in _nivoi(SVI[ime])]


def test_ceo_graf_je_pokriven():
    g = ucitaj_graf()
    sve = {str(g.value(lc, DCTERMS.identifier)) for lc in g.subjects(RDF.type, LF.LearningComponent)}
    pokriveno = {k["id"] for s in SVI.values() for k in s.kompetencije}
    assert len(sve) == 38 and pokriveno == sve
    standardi = {s.standard for s in SVI.values()}
    assert len(standardi) == 11


def test_novi_moduli_imaju_cetiri_funkcije():
    for ime in NOVI:
        m = implementacija(SVI[ime].implementacija)
        for f in ("procitaj_tekstove", "napravi", "nivoi_iz_svojstava", "oceni"):
            assert callable(getattr(m, f)), (ime, f)


@pytest.mark.parametrize("ime,komp,nivoi", SLUCAJEVI, ids=lambda v: str(v))
def test_novi_sabloni_odgovor_nivo_kompetencija(ime, komp, nivoi):
    s = SVI[ime]
    D, C = rg.factory.DATASETS[ime]
    kw = {a.ime: a.vrednosti[l] for a, l in zip(s.atributi_tezine, nivoi)}
    ds = D(C(**kw, **dict(komp), seed=sum(nivoi) + 3, size=25))
    for e in ds:
        m = e["metadata"]
        assert m["difficulty"]["nivoi"] == m["difficulty"]["nivoi_iz_svojstava"], e["question"]
        assert ds.score_answer(e["answer"], e) == 1.0, e["question"]
        assert ds.score_answer("", e) == 0.0 and ds.score_answer(None, e) == 0.0
        assert m["kompetencije"] and m["standard"] == s.standard
        assert "{" not in e["question"] and "}" not in e["question"], e["question"]


def _pogresan(odgovor: str) -> str:
    if odgovor in ("da", "ne"):
        return "ne" if odgovor == "da" else "da"
    if len(odgovor) == 1 and odgovor.isupper():
        return "A" if odgovor != "A" else "B"
    if odgovor.startswith(("y =", "x =")):
        return odgovor + " + 1" if not odgovor.startswith("x =") else "x = 1000"
    if odgovor.startswith("("):
        return "(1000, 0) i (0, 1000)"
    return str(Fraction(odgovor) + 1)


@pytest.mark.parametrize("ime", NOVI)
def test_novi_sabloni_pogresan_odgovor(ime):
    s = SVI[ime]
    for komp in _kombinacije(s):
        ds = dataset_za_nivo(ime, 1, size=20, seed=4, **komp)
        for e in ds:
            assert ds.score_answer(_pogresan(e["answer"]), e) == 0.0, (e["question"], e["answer"])


@pytest.mark.parametrize("ime", NOVI)
def test_novi_sabloni_isti_seed(ime):
    a = [e["question"] for e in dataset_za_nivo(ime, 1, size=10, seed=9)]
    b = [e["question"] for e in dataset_za_nivo(ime, 1, size=10, seed=9)]
    assert a == b


@pytest.mark.parametrize("ime", NOVI)
def test_novi_sabloni_odgovori_izbalansirani(ime):
    odgovori = [e["answer"] for komp in _kombinacije(SVI[ime]) for e in dataset_za_nivo(ime, 1, size=120, seed=2, **komp)]
    vrste = set(odgovori)
    if vrste <= {"da", "ne"} or vrste <= set("ABCDE"):
        for v in vrste:
            assert odgovori.count(v) / len(odgovori) < 0.65, (ime, v)


# ---------------------------------------------------------------------------
# Nezavisna provera tačnog odgovora (računa se iz podataka zadatka, ne iz modula)
# ---------------------------------------------------------------------------

def test_proporcionalnost_stopa_iz_tacke():
    for e in dataset_za_nivo("lf_8eeb5_proporcionalnost", 2, size=50, seed=1, zadatak="stopa"):
        x, y = map(Fraction, e["metadata"]["tacka"])
        assert Fraction(e["answer"]) == y / x


def test_jednacina_prave_prolazi_kroz_tacke():
    for zad in ("kroz_pocetak", "van_pocetka"):
        for e in dataset_za_nivo("lf_8eeb6_jednacina_prave", 2, size=50, seed=1, zadatak=zad):
            m = e["metadata"]
            for x, y in m["tacke"]:
                assert Fraction(m["m"]) * Fraction(x) + Fraction(m["b"]) == Fraction(y)


def test_prosecna_promena_iz_koeficijenata():
    x = sp.Symbol("x")
    for prikaz in ("formula", "tabela", "grafik"):
        for e in dataset_za_nivo("lf_hsfifb6_prosecna_promena", 1, size=40, seed=1, prikaz=prikaz):
            m = e["metadata"]
            f = sum(sp.Rational(c) * x ** st for c, st in zip(m["koeficijenti"], (3, 2, 1, 0)))
            p, q = m["interval"]
            assert sp.Rational(e["answer"]) == (f.subs(x, q) - f.subs(x, p)) / (q - p)


def test_preseci_leze_na_pravoj():
    x, y = sp.symbols("x y")
    for kont in ("matematicki", "realni"):
        for e in dataset_za_nivo("lf_hsfifc7a_preseci", 1, size=40, seed=1, kontekst=kont):
            m = e["metadata"]
            leva, desna = m["jednacina"].split("=")
            izraz = sp.sympify(leva.replace("x", "*x").replace("y", "*y").lstrip("*").replace(" *", " ").replace("-*", "-")) \
                - sp.sympify(desna.replace("x", "*x").replace(" *", " ").replace("-*", "-").lstrip("*"))
            (a, _), (_, b) = m["preseci"]
            assert izraz.subs({x: sp.Rational(a), y: 0}) == 0 and izraz.subs({x: 0, y: sp.Rational(b)}) == 0


def test_q_matrica_svih_sablona():
    for ime in NOVI:
        s = SVI[ime]
        zadaci = [e for komp in _kombinacije(s) for e in dataset_za_nivo(ime, 0, size=2, seed=0, **komp)]
        kolone, redovi = q_matrica(zadaci, s)
        assert all(sum(col) > 0 for col in zip(*redovi)), ime      # svaka veština šablona se javlja
        assert all(sum(r) >= 1 for r in redovi)
