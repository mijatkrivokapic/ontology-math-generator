"""Pravi obrada_primera.ipynb (pokreće se jednom; notebook se zatim izvršava)."""
import nbformat as nbf

nb = nbf.v4.new_notebook()
C = []
md = lambda t: C.append(nbf.v4.new_markdown_cell(t))
code = lambda t: C.append(nbf.v4.new_code_cell(t))

md("""# Obrada primera: zadatak povezan sa kompetencijom i strukturnom težinom

Primer je šablon za **8.F.B.4**: određivanje nagiba k i početne vrednosti n linearne funkcije iz dve tačke. Notebook redom pokazuje:

1. kako Reasoning Gym (RG) pravi zadatak i gde se u taj tok dodaju kompetencija i težina;
2. kako je težina definisana (strukturno);
3. šablon u ontologiji i njegovu SHACL proveru;
4. registraciju šablona kao RG dataseta;
5. isti šablon na nivoima težine 0–3;
6. kako se iz zadatka određuju kompetencija (red Q-matice) i težina;
7. proveru na velikom uzorku, ocenjivanje odgovora i izvoz.

Fajlovi: `ontologija/lc_linearne_funkcije.ttl` (graf kompetencija), `ontologija/sabloni.ttl` (šablon), `ontologija/oblici.ttl` (SHACL), paket `lfgen/`.""")

code("""import sys, json, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path.cwd()))

import pandas as pd
from IPython.display import Markdown, display
import reasoning_gym as rg
pd.set_option("display.max_colwidth", 120)

import lfgen
from lfgen import ucitaj_graf, procitaj_sablone, proveri_shacl, registruj, dataset_za_nivo, q_matrica
from lfgen.ontologija import upit
from lfgen.dve_tacke import resi, svojstva, nivoi_iz_svojstava
import importlib.metadata as md_
print("reasoning-gym", md_.version("reasoning-gym"))""")

md("""## 1. Kako Reasoning Gym pravi zadatak

Svaki RG zadatak nastaje iz tri klase registrovane pod jednim imenom (`register_dataset(name, dataset_cls, config_cls, curriculum_cls)`):

| Klasa | Uloga |
|---|---|
| **Config** (dataclass) | Parametri generisanja, npr. opseg brojeva; `validate()` proverava dozvoljene vrednosti |
| **Dataset** (`ProceduralDataset`) | `__getitem__(idx)` pravi zadatak iz `Random(seed + idx)`; vraća `question`, `answer`, `metadata`; `score_answer` ocenjuje odgovor |
| **Curriculum** (`BaseCurriculum`) | Lista atributa; svaki atribut ima listu vrednosti po nivoima i polje u Config-u koje menja |

Tok: nivo atributa kurikuluma → vrednost polja u Config-u → Dataset pravi zadatak → `metadata["difficulty"]` beleži parametre.

**Šta RG nema:** pojam kompetencije. Zadatak zna samo ime svog dataseta. Zato kompetencije dodajemo mi, u `metadata["kompetencije"]`, iz ontologije.

**Nivo u RG nije jedan broj**, nego posebna vrednost za svaki atribut. Primer ugrađenog dataseta `simple_equations`:""")

code("""cur = rg.factory.create_curriculum("simple_equations")
pd.DataFrame([{"atribut": a.name, "polje u Config-u": a.field_name, "vrednosti po nivoima 0–3": a.levels}
              for a in cur.attributes.values()])""")

code("""# Isti dataset, dva nivoa: menja se samo Config
for nivo in (0, 3):
    for a in cur.attributes: cur.set_attr_level(a, nivo)
    cfg = cur.generate_configuration(defaults={"seed": 1, "size": 1})
    e = rg.factory.DATASETS["simple_equations"][0](cfg)[0]
    print(f"nivo {nivo}: {e['question']}  ->  {e['answer']}")""")

md("""## 2. Definicija težine (strukturna)

**Težina zadatka je vektor nivoa atributa težine šablona**, gde je svaki atribut strukturno svojstvo zadatka. Za svaki zadatak taj vektor se može izračunati iz samog zadatka, bez odgovora učenika ili modela. Kao jedan broj koristi se **zbir nivoa** (0–9 za tri atributa sa po 4 nivoa).

Razlikuju se dve vrste svojstava:

| Vrsta | Šta menja | Primer za 8.F.B.4 | Gde u RG |
|---|---|---|---|
| **Atribut težine** | koliko je zadatak težak unutar iste kompetencije | vrsta nagiba, položaj tačaka, opseg | atribut kurikuluma |
| **Atribut kompetencije** | šta zadatak meri (red Q-matice) | kontekst (matematički / realni), reprezentacija (tabela / opis), tražena veličina | običan parametar Config-a, nije u kurikulumu |

Pravilo razdvajanja: **svojstvo koje dodaje veštinu iz grafa kompetencija je atribut kompetencije; ostala su atributi težine.** Razlomljen nagib traži rad sa razlomcima, ali ta veština nije u podgrafu za linearne funkcije, pa je atribut težine.""")

md("""## 3. Šablon u ontologiji

Šablon `sab:T_8FB4_dve_tacke` čita se SPARQL upitima. Atributi težine, njihovi nivoi i obrazloženja:""")

code("""g = ucitaj_graf()
print(len(g), "tripleta (graf kompetencija + šabloni)")
pd.DataFrame(upit(g, '''
SELECT ?atribut ?indeks ?vrednost ?opis WHERE {
  sab:T_8FB4_dve_tacke sab:atributTezine ?a . ?a sab:imePolja ?atribut ; sab:redosled ?r ; sab:nivo ?n .
  ?n sab:indeks ?indeks ; sab:vrednost ?vrednost ; rdfs:label ?opis .
} ORDER BY ?r ?indeks'''))""")

code("""for r in upit(g, '''SELECT ?ime ?obr WHERE { sab:T_8FB4_dve_tacke sab:atributTezine ?a .
                     ?a sab:imePolja ?ime ; sab:obrazlozenje ?obr ; sab:redosled ?r } ORDER BY ?r'''):
    print(f"{r['ime']}: {r['obr']}\\n")""")

md("""Pravila kompetencije: pravilo važi kada su ispunjeni svi njegovi uslovi (kontekst, reprezentacija, tražena veličina) i tada zadatak meri navedenu learning component iz Learning Commons grafa. Kada se traže obe veličine (`oba`), važe dva pravila.""")

code("""pravila = pd.DataFrame(upit(g, '''
SELECT ?pravilo ?atribut ?vrednost ?vestina WHERE {
  sab:T_8FB4_dve_tacke sab:pravilo ?p . ?p sab:meri ?lc ; sab:uslov ?u .
  ?u sab:atribut ?a ; sab:vrednost ?vrednost . ?a sab:imePolja ?atribut . ?lc rdfs:label ?vestina .
  BIND(STRAFTER(STR(?p), "#") AS ?pravilo)
}'''))
(pravila.groupby(["pravilo", "vestina", "atribut"])["vrednost"].agg(lambda v: " ili ".join(sorted(v)))
        .unstack("atribut").reset_index()[["pravilo", "kontekst", "reprezentacija", "trazi", "vestina"]])""")

md("""## 4. SHACL provera šablona

SHACL oblici proveravaju da šablon ima sve delove, da svako pravilo meri veštinu **koja podržava standard šablona** i da uslovi koriste samo dozvoljene vrednosti. Da svaka kombinacija vrednosti ima bar jedno pravilo, proverava registracija (`proveri_pokrivenost`).""")

code("""ok, _ = proveri_shacl(g)
print("Ispravan šablon prolazi:", ok)

from rdflib import Namespace
SAB = Namespace("https://example.org/linearne-funkcije/sabloni#"); LF = Namespace("https://example.org/linearne-funkcije/lc#")
g_los = ucitaj_graf()
g_los.remove((SAB.P1, SAB.meri, None)); g_los.add((SAB.P1, SAB.meri, LF["lc_19cec163-412b-5bb2-bddf-f54d76cbd37a"]))
from rdflib import Literal
u = next(u for u in g_los.objects(SAB.P2, SAB.uslov) if (u, SAB.atribut, SAB.K_kontekst) in g_los)
g_los.remove((u, SAB.vrednost, None)); g_los.add((u, SAB.vrednost, Literal("geometrijski")))
ok, izv = proveri_shacl(g_los)
print("Pokvaren šablon prolazi:", ok)
print("\\n".join(l.strip() for l in izv.splitlines() if "Message" in l))

from lfgen.registracija import proveri_pokrivenost
g_bez = ucitaj_graf(); g_bez.remove((SAB.T_8FB4_dve_tacke, SAB.pravilo, SAB.P8))
try:
    proveri_pokrivenost(next(x for x in procitaj_sablone(g_bez) if x.rg_ime == "lf_8fb4_dve_tacke"))
except ValueError as ex:
    print("Registracija:", ex)""")

md("""## 5. Registracija u Reasoning Gym

`registruj()` čita sve šablone SPARQL-om i za svaki pravi Config, Curriculum i Dataset. Atributi kurikuluma dolaze direktno iz ontologije. Matematiku šablona radi modul iz `sab:implementacija` (ovde `lfgen/dve_tacke.py`).""")

code("""S = registruj()["lf_8fb4_dve_tacke"]   # registruje sve šablone iz ontologije
cur = rg.factory.create_curriculum("lf_8fb4_dve_tacke")
pd.DataFrame([{"atribut": a.name, "vrednosti po nivoima 0–3": a.levels} for a in cur.attributes.values()])""")

md("""Jedan zadatak u celini. Kompetencija i težina su u metapodacima:""")

code("""ds = dataset_za_nivo("lf_8fb4_dve_tacke", nivo=2, size=1, seed=4, kontekst="realni", reprezentacija="tabela", trazi="oba")
e = ds[0]
display(Markdown(e["question"]))
print("Odgovor:", e["answer"])
m = e["metadata"]
print(json.dumps({k: m[k] for k in ["standard", "kompetencije", "kontekst", "reprezentacija", "trazi", "tacke", "difficulty"]},
                 ensure_ascii=False, indent=2))""")

md("""## 6. Ista kompetencija, četiri nivoa težine

`postavi_nivo(k)` stavlja sve atribute na nivo k, isto kao `"*"` u RG konfiguraciji eksperimenta. Ista kompetencija (matematički kontekst, tabela, traže se k i n) na nivoima 0–3:""")

code("""def prikazi(ds, i=0):
    e = ds[i]; d = e["metadata"]["difficulty"]
    display(Markdown(e["question"] + f"\\n\\n**Odgovor:** `{e['answer']}` · **nivoi:** {d['nivoi']} · **zbir:** {d['zbir_nivoa']}\\n\\n---"))

for nivo in range(4):
    display(Markdown(f"### Nivo {nivo}"))
    prikazi(dataset_za_nivo("lf_8fb4_dve_tacke", nivo, size=1, seed=21, kontekst="matematicki", reprezentacija="tabela"))""")

md("""Ista stvar u realnom kontekstu, opis rečima. Scenario se bira prema znaku nagiba (raste ili opada):""")

code("""for nivo in range(4):
    display(Markdown(f"### Nivo {nivo}"))
    prikazi(dataset_za_nivo("lf_8fb4_dve_tacke", nivo, size=1, seed=8, kontekst="realni", reprezentacija="opis"))""")

md("""### Atributi se mogu menjati i pojedinačno

Ovde se menja samo vrsta nagiba, a ostali atributi ostaju na nivou 2. Kombinacija koju ontologija označava kao nekompatibilnu (`sab:N_razlomak_uzastopni`) odbija se pri validaciji.""")

code("""cur = rg.factory.create_curriculum("lf_8fb4_dve_tacke")
cur.postavi_nivo(2)
redovi = []
for nivo_nagiba in range(4):
    cur.set_attr_level("vrsta_nagiba", nivo_nagiba)
    cfg = cur.generate_configuration(defaults={"seed": 2, "size": 1}); cfg.validate()
    e = rg.factory.DATASETS["lf_8fb4_dve_tacke"][0](cfg)[0]
    redovi.append({"vrsta_nagiba": cfg.vrsta_nagiba, "tačke": e["metadata"]["tacke"], "odgovor": e["answer"],
                   "nivoi": e["metadata"]["difficulty"]["nivoi"]})
display(pd.DataFrame(redovi))

cur.set_attr_level("vrsta_nagiba", 2); cur.set_attr_level("polozaj_tacaka", 1)
try:
    cur.generate_configuration().validate()
except ValueError as ex:
    print("Odbijeno:", ex)""")

md("""## 7. Težina i kompetencija iz samog zadatka

Težina je funkcija svojstava zadatka, pa se može izračunati i za zadatak koji nije napravio naš generator, na primer za ručno napisan par tačaka ili zadatak iz druge biblioteke:""")

code("""vrednosti_opsega = next(a.vrednosti for a in S.atributi_tezine if a.ime == "opseg")
for tacke in [((0, 2), (3, 8)), ((4, 1), (5, -2)), ((-6, 3), (10, 15)), ((30, -12), (-15, 24))]:
    sv = svojstva(*tacke[0], *tacke[1])
    print(tacke, "->", "k =", sv["k"], ", n =", sv["n"], "| nivoi:", nivoi_iz_svojstava(sv, vrednosti_opsega))""")

md("""Kompetencija ne zavisi od težine, nego od konteksta, reprezentacije i tražene veličine. Isti nivo (1), sve kombinacije, sa redom Q-matice:""")

code("""zadaci = []
for kont in ["matematicki", "realni"]:
    for rep in ["tabela", "opis"]:
        for tr in ["nagib", "pocetna", "oba"]:
            zadaci.append(dataset_za_nivo("lf_8fb4_dve_tacke", 1, size=1, seed=3, kontekst=kont, reprezentacija=rep, trazi=tr)[0])
kolone, Q = q_matrica(zadaci, S)
kratko = {k["id"]: k["opis"].replace("Determine the ", "").replace(" of a function from a ", " | ") for k in S.kompetencije}
q = pd.DataFrame(Q, columns=[kratko[c] for c in kolone])
q.insert(0, "zadatak", [f"{z['metadata']['kontekst']}/{z['metadata']['reprezentacija']}/{z['metadata']['trazi']}" for z in zadaci])
q""")

md("""## 8. Provera na velikom uzorku

Za 4 nivoa × 12 kombinacija kompetencije × 200 zadataka proverava se:
- odgovor je jednak nezavisnom rešenju sistema jednačina (SymPy `linsolve`);
- nivoi izračunati iz svojstava jednaki su zadatim;
- `score_answer` daje 1 za tačan i 0 za pogrešan odgovor;
- u realnom kontekstu nema negativnih vrednosti.""")

code("""import itertools
red = []
for nivo, kont, rep, tr in itertools.product(range(4), ["matematicki", "realni"], ["tabela", "opis"], ["nagib", "pocetna", "oba"]):
    ds = dataset_za_nivo("lf_8fb4_dve_tacke", nivo, size=200, seed=100 + nivo, kontekst=kont, reprezentacija=rep, trazi=tr)
    for e in ds:
        m = e["metadata"]; (x1, y1), (x2, y2) = m["tacke"]; k, n = resi(x1, y1, x2, y2)
        red.append({"nivo": nivo, "kontekst": kont,
                    "odgovor_tacan": (str(k), str(n)) == (m["k"], m["n"]),
                    "nivo_se_slaze": m["difficulty"]["nivoi"] == m["difficulty"]["nivoi_iz_svojstava"],
                    "score_tacan": ds.score_answer(e["answer"], e) == 1.0,
                    "score_pogresan": ds.score_answer("k = 999, n = 999", e) == 0.0,
                    "nenegativno": bool(kont == "matematicki" or (min(x1, y1, x2, y2) >= 0 and n >= 0))})
r = pd.DataFrame(red)
print(len(r), "zadataka")
r.groupby(["nivo", "kontekst"]).mean(numeric_only=True)""")

md("""Broj različitih zadataka (parova tačaka) po nivou, na posebnom uzorku od 2000 zadataka po nivou i kontekstu. Tačke zavise samo od seeda, nivoa i konteksta, a ne od reprezentacije i tražene veličine, pa je dovoljna jedna kombinacija. Na nivou 0 prostor je mali, kao kod retkih tipova u generatoru za razlomke.""")

code("""raz = []
for nivo, kont in itertools.product(range(4), ["matematicki", "realni"]):
    ds = dataset_za_nivo("lf_8fb4_dve_tacke", nivo, size=2000, seed=500 + nivo, kontekst=kont)
    raz.append({"nivo": nivo, "kontekst": kont, "uzorak": len(ds),
                "različitih parova tačaka": len({tuple(map(tuple, e["metadata"]["tacke"])) for e in ds})})
pd.DataFrame(raz)""")

md("""## 9. Ocenjivanje odgovora

`score_answer` traži poslednje `k = …` i `n = …` u odgovoru ili jednačinu `y = …` / `f(x) = …`. Vrednosti poredi kao tačne racionalne brojeve, pa prihvata razlomke, decimale, decimalni zarez i znak `−`.""")

code("""e = dataset_za_nivo("lf_8fb4_dve_tacke", 3, size=1, seed=7)[0]
ds = dataset_za_nivo("lf_8fb4_dve_tacke", 3, size=1, seed=7)
print("tačan odgovor:", e["answer"])
for o in [e["answer"], "k = -0.75, n = -11.75", "y = -3/4x - 47/4", "k = −3/4, n = −11,75",
          "Prvo sam dobio k = 1, ali ispravno je k = -3/4, n = -47/4", "k = 3/4, n = -47/4", "k = -3/4"]:
    print(f"{ds.score_answer(o, e):.0f}  {o}")""")

md("""## 10. Izvoz

Za trening mreža, testiranje LLM-ova i prikupljanje odgovora učenika svaki red sadrži: zadatak, kanonski odgovor, kompetencije (red Q-matice), nivoe težine i seed.""")

code("""Path("izvoz").mkdir(exist_ok=True)
zadaci = []
for j, (nivo, kont, rep, tr) in enumerate(itertools.product(range(4), ["matematicki", "realni"], ["tabela", "opis"], ["nagib", "pocetna", "oba"])):
    zadaci += list(dataset_za_nivo("lf_8fb4_dve_tacke", nivo, size=25, seed=10_000 + 100 * j, kontekst=kont, reprezentacija=rep, trazi=tr))
kolone, Q = q_matrica(zadaci, S)
izvoz = pd.DataFrame([{
    "id": f"{z['metadata']['source_dataset']}-{i}", "zadatak": z["question"], "odgovor": z["answer"],
    **{f"nivo_{a}": v for a, v in z["metadata"]["difficulty"]["nivoi"].items()},
    "zbir_nivoa": z["metadata"]["difficulty"]["zbir_nivoa"],
    "kontekst": z["metadata"]["kontekst"], "reprezentacija": z["metadata"]["reprezentacija"], "trazi": z["metadata"]["trazi"],
    **{f"q_{c[:8]}": v for c, v in zip(kolone, q_red)}} for i, (z, q_red) in enumerate(zip(zadaci, Q))])
izvoz.to_csv("izvoz/zadaci_8FB4.csv", index=False)
with open("izvoz/zadaci_8FB4.jsonl", "w", encoding="utf-8") as f:
    for z in zadaci:
        f.write(json.dumps({"question": z["question"], "answer": z["answer"], "metadata": z["metadata"]}, ensure_ascii=False) + "\\n")
pd.DataFrame([{"kolona": f"q_{k['id'][:8]}", "learning component": k["opis"], "id": k["id"]} for k in S.kompetencije]
             ).to_csv("izvoz/q_kolone_8FB4.csv", index=False)
print(len(izvoz), "zadataka ->", "izvoz/zadaci_8FB4.csv, izvoz/zadaci_8FB4.jsonl, izvoz/q_kolone_8FB4.csv")
izvoz.drop(columns="zadatak").head(6)""")

md("""## Sažetak

- **Veza zadatak–kompetencija:** RG je nema, pa je dodajemo. Pravila u ontologiji preslikavaju kontekst, reprezentaciju i traženu veličinu u learning component, a generator ih upisuje u `metadata["kompetencije"]`. SHACL proverava da pravila mere veštine standarda šablona i da pokrivaju sve kombinacije.
- **Više težina za istu kompetenciju:** to su atributi RG kurikuluma (vrsta nagiba, položaj tačaka, opseg), po 4 nivoa, definisani u ontologiji sa obrazloženjem. Nivoi se mogu postaviti zajedno ili pojedinačno; nekompatibilne kombinacije se odbijaju.
- **Šta je težina:** vektor nivoa atributa težine, izračunljiv iz svojstava zadatka; zbir nivoa je jedan broj za poređenje. Na proveravanom uzorku nivo izračunat iz zadatka uvek je jednak zadatom.
- **Ograničenja:** težina je strukturna hipoteza, a redosled nivoa još nije proveren odgovorima modela ili učenika. Nivo 0 ima mali broj različitih zadataka. Matematika uzorkovanja je u Pythonu (`lfgen/dve_tacke.py`); ontologija opisuje šta se meri, nivoe, ograničenja i formulacije.""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "obrada_primera.ipynb")
print("ok")
