"""Pravi obrada_primera_8FA1.ipynb: jednostavan primer, kompetencija 8.F.A.1."""
import nbformat as nbf

nb = nbf.v4.new_notebook()
C = []
md = lambda t: C.append(nbf.v4.new_markdown_cell(t))
code = lambda t: C.append(nbf.v4.new_code_cell(t))

md("""# Jednostavan primer: da li je relacija funkcija (8.F.A.1)

Zadatak: dato je nekoliko parova (x, y); učenik odgovara **da** ili **ne** na pitanje da li je y funkcija od x.

**Kompetencija iz grafa (standard 8.F.A.1):** *Understand that a function is a rule that assigns to each input exactly one output.* Standard ima dve veštine (learning components), i zadatak meri jednu od njih, zavisno od toga kako su parovi prikazani.

**Fajlovi koji učestvuju:**

| Fajl | Uloga |
|---|---|
| `ontologija/lc_linearne_funkcije.ttl` | standard 8.F.A.1 i njegove dve veštine |
| `ontologija/sabloni.ttl` | šablon `sab:T_8FA1_funkcija`: nivoi težine, pravila kompetencije, tekst |
| `ontologija/oblici.ttl` | SHACL provera šablona |
| `lfgen/ontologija.py` | čita šablon SPARQL-om |
| `lfgen/registracija.py` | od šablona pravi Reasoning Gym dataset |
| `lfgen/funkcija_ili_ne.py` | bira parove, računa svojstva i nivo, ocenjuje odgovor |""")

code("""import sys, json, inspect, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path.cwd()))
import pandas as pd
from IPython.display import Markdown, display
import reasoning_gym as rg
from lfgen import ucitaj_graf, proveri_shacl, registruj, dataset_za_nivo, q_matrica
from lfgen.ontologija import upit
from lfgen import funkcija_ili_ne
pd.set_option("display.max_colwidth", 200)""")

md("""## 1. Šablon u ontologiji

Ovo je ceo šablon iz `sabloni.ttl`. Sve što generator zna o ovom zadatku piše ovde, osim biranja brojeva.""")

code("""ttl = Path("ontologija/sabloni.ttl").read_text(encoding="utf-8")
print(ttl[ttl.index("sab:T_8FA1_funkcija a sab:Sablon"):])""")

md("""Šablon ima tri dela:

- **Atributi težine:** `zamka` (3 nivoa) i `broj_parova` (3, 5 ili 7). Oni postaju nivoi Reasoning Gym kurikuluma.
- **Atribut kompetencije:** `prikaz` (tabela ili parovi). On ne menja težinu, nego koju veštinu zadatak meri.
- **Pravila:** `F1` kaže da prikaz u tabeli meri veštinu *assigns exactly one output to every input*, a `F2` da prikaz kao tačke grafika meri veštinu *its graph is the set of ordered pairs*.""")

md("""## 2. Provera i registracija

SHACL proverava da je šablon ispravno napisan. `registruj()` ga zatim čita i registruje u Reasoning Gym pod imenom `lf_8fa1_funkcija`.""")

code("""g = ucitaj_graf()
print("SHACL ispravan:", proveri_shacl(g)[0])
S = registruj(g)["lf_8fa1_funkcija"]
cur = rg.factory.create_curriculum("lf_8fa1_funkcija")
pd.DataFrame([{"atribut težine": a.ime, "nivo 0": a.vrednosti[0], "nivo 1": a.vrednosti[1], "nivo 2": a.vrednosti[2]}
              for a in S.atributi_tezine])""")

code("""pd.DataFrame([{"nivo zamke": n.indeks, "vrednost": n.vrednost, "šta znači": n.opis} for n in S.atribut("zamka").nivoi])""")

md("""## 3. Jedan zadatak, korak po korak

Tražimo: **nivo 1**, prikaz u **tabeli**, seed 3.""")

md("""**Korak 1: od nivoa do parametara.** Kurikulum za nivo 1 uzima kolonu „nivo 1“: `zamka = isti_y`, `broj_parova = 5`.""")

code("""cur.postavi_nivo(1)
cfg = cur.generate_configuration(defaults={"seed": 3, "size": 1, "prikaz": "tabela"})
cfg""")

md("""**Korak 2: biranje parova** (`funkcija_ili_ne.napravi`). Prvo se slučajno, pola-pola, bira da li će odgovor biti *da* ili *ne*. Zatim se biraju parovi koji imaju zamku nivoa 1:
- ako je odgovor *da*: dva različita x imaju isti y. To izgleda sumnjivo, ali jeste funkcija;
- ako je odgovor *ne*: jedan x se ponavlja sa različitim y, ali ti parovi nisu jedan do drugog.""")

code("""ds = rg.factory.DATASETS["lf_8fa1_funkcija"][0](cfg)
z = ds[0]
print("parovi:", z["metadata"]["parovi"])""")

md("""**Korak 3: svojstva i težina.** Iz samih parova računa se šta zadatak sadrži, a iz toga nivo. Ovo je definicija težine u kodu:""")

code("""print(inspect.getsource(funkcija_ili_ne.nivoi_iz_svojstava))
print("svojstva:", z["metadata"]["svojstva"])
print("nivoi iz svojstava:", z["metadata"]["difficulty"]["nivoi_iz_svojstava"], " | zadati nivoi:", z["metadata"]["difficulty"]["nivoi"])""")

md("""**Korak 4: kompetencija.** Prikaz je `tabela`, pa važi pravilo `F1`:""")

code("""z["metadata"]["kompetencije"]""")

md("""**Korak 5: tekst i odgovor.** Tekst se sklapa od rečenica iz šablona i tabele parova:""")

code("""display(Markdown(z["question"]))
print("Tačan odgovor:", z["answer"])""")

md("""**Korak 6: ocenjivanje.** `score_answer` gleda poslednju reč *da/ne* (ili *jeste/nije*) u odgovoru:""")

code("""for o in [z["answer"], "Jeste, svakom x odgovara jedno y.", "Nije", "ne znam"]:
    print(f"{ds.score_answer(o, z):.0f}  {o}")""")

md("""## 4. Isti šablon na nivoima 0, 1 i 2

Za svaki nivo jedan zadatak sa odgovorom *da* i jedan sa odgovorom *ne*. Parovi su prikazani kao niz, da se lakše uporede.""")

code("""redovi = []
for nivo in range(3):
    nadjeno = {}
    for seed in range(100):
        e = dataset_za_nivo("lf_8fa1_funkcija", nivo, size=1, seed=seed, prikaz="parovi")[0]
        nadjeno.setdefault(e["answer"], e)
        if len(nadjeno) == 2: break
    for odg in ("da", "ne"):
        e = nadjeno[odg]
        redovi.append({"nivo": nivo, "odgovor": odg,
                       "parovi": "  ".join(f"({x},{y})" for x, y in e["metadata"]["parovi"]),
                       "zamka": e["metadata"]["difficulty"]["vrednosti"]["zamka"]})
pd.DataFrame(redovi)""")

md("""Šta se menja kroz nivoe:
- **nivo 0:** 3 para. Kod *da* sve je različito, a kod *ne* ponovljeni x stoje jedan do drugog.
- **nivo 1:** 5 parova. Kod *da* isti y se javlja dvaput, a kod *ne* ponovljeni x su razdvojeni.
- **nivo 2:** 7 parova. Kod *da* isti par je naveden dvaput, a kod *ne* ponovljeni x su razdvojeni i uz to se ponavlja i y.""")

md("""## 5. Ista težina, druga kompetencija

Menja se samo `prikaz`. Težina ostaje ista, a menja se veština koju zadatak meri, tj. red Q-matice.""")

code("""zadaci = [dataset_za_nivo("lf_8fa1_funkcija", 0, size=1, seed=5, prikaz=p)[0] for p in ("tabela", "parovi")]
for z_ in zadaci:
    display(Markdown(z_["question"] + "\\n\\n---"))
kolone, Q = q_matrica(zadaci, S)
pd.DataFrame(Q, columns=[k["opis"][:60] + "…" for k in S.kompetencije], index=["tabela", "parovi"])""")

md("""## 6. Provera na uzorku

Za oba prikaza i sva tri nivoa, po 500 zadataka:
- tačan odgovor se slaže sa svojstvima parova;
- nivo izračunat iz parova jednak je zadatom;
- odgovori su približno pola *da*, pola *ne*;
- broj različitih zadataka.""")

code("""red = []
for nivo in range(3):
    for prikaz in ("tabela", "parovi"):
        ds = dataset_za_nivo("lf_8fa1_funkcija", nivo, size=500, seed=100 + nivo, prikaz=prikaz)
        zz = list(ds)
        red.append({"nivo": nivo, "prikaz": prikaz,
                    "odgovor tačan": all(e["answer"] == ("da" if e["metadata"]["svojstva"]["je_funkcija"] else "ne") for e in zz),
                    "nivo se slaže": all(e["metadata"]["difficulty"]["nivoi"] == e["metadata"]["difficulty"]["nivoi_iz_svojstava"] for e in zz),
                    "udeo 'da'": round(sum(e["answer"] == "da" for e in zz) / len(zz), 2),
                    "različitih od 500": len({tuple(map(tuple, e["metadata"]["parovi"])) for e in zz})})
pd.DataFrame(red)""")

md("""## Sažetak

- Ceo šablon je jedan blok u `sabloni.ttl`: dva atributa težine, jedan atribut kompetencije, dva pravila i tekstovi.
- Python deo (`funkcija_ili_ne.py`) radi samo ono što ontologija ne može: bira parove sa zadatom zamkom, računa svojstva i iz njih nivo, i ocenjuje *da/ne*.
- Sve ostalo je zajedničko sa šablonom 8.F.B.4 (`ontologija.py`, `registracija.py`, `oblici.ttl`). Dodavanje ovog šablona nije menjalo taj kod, osim što je modul upisan u spisak implementacija.""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "obrada_primera_8FA1.ipynb")
print("ok")
