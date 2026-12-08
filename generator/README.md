# Generator zadataka iz ontologije kompetencija (Reasoning Gym)

12 šablona pokriva svih 11 jezgrenih standarda i svih 38 veština (learning components) iz Learning Commons podgrafa za linearne funkcije. Šabloni su opisani u ontologiji, čitaju se SPARQL upitima i registruju kao Reasoning Gym dataseti sa kurikulumom.

| Standard | Šablon (RG ime) | Zadatak | Veštine | Atributi težine (nivoi) | Atributi kompetencije |
|---|---|---|---|---|---|
| 8.EE.B.5 | `lf_8eeb5_proporcionalnost` | Tačka na grafiku proporcionalne veze; jedinična stopa kao nagib; koja veza ima veću stopu | 3 | `stopa` (ceo, decimalan, razlomak), `opseg` (10, 50, 200) | `zadatak`: grafik, stopa, poredjenje |
| 8.EE.B.6 | `lf_8eeb6_jednacina_prave` | Jednačina y = mx i y = mx + b sa grafika; kateta sličnog trougla nagiba | 3 | `nagib` (ceo pozitivan, ceo negativan, razlomak), `opseg` (6, 12, 30) | `zadatak`: kroz_pocetak, van_pocetka, slicni_trouglovi |
| 8.F.A.1 | `lf_8fa1_funkcija` | Da li je relacija funkcija (da/ne) | 2 | `zamka` (3), `broj_parova` (3, 5, 7) | `prikaz`: tabela, parovi |
| 8.F.A.2 | `lf_8fa2_poredjenje` | Koja od dve funkcije, datih na različite načine, ima veću stopu ili početnu vrednost (A/B) | 1 | `pitanje` (početna, stopa, stopa uz suprotan poredak početnih), `razlika` (≥ 1, 1/2) | `prikazi`: jednacina_tabela, opis_grafik, tabela_opis |
| 8.F.A.3 | `lf_8fa3_linearnost` | Da li je funkcija linearna (da/ne) | 3 | `zamka` (nema, oblik, skrivena) | `prikaz`: jednacina, grafik, tabela |
| 8.F.B.4 | `lf_8fb4_dve_tacke` | Nagib i početna vrednost iz dve tačke | 9 | `vrsta_nagiba` (4), `polozaj_tacaka` (4), `opseg` (4) | `kontekst`, `reprezentacija`, `trazi` |
| 8.F.B.4 | `lf_8fb4_tumacenje` | Šta u situaciji znači nagib ili početna vrednost (izbor tvrdnje) | 2 | `zamka` (nevezano, zamena, smer), `broj_ponuda` (3, 4, 5) | `velicina`: nagib, pocetna |
| 8.F.B.5 | `lf_8fb5_kvalitativno` | Opis dela izlomljenog grafika; izbor grafika prema opisu | 2 | `broj_delova` (2, 3, 4), `slicnost` (različiti, slični) | `zadatak`: opis_grafika, izbor_grafika |
| HSF-IF.B.6 | `lf_hsfifb6_prosecna_promena` | Prosečna brzina promene na intervalu; tumačenje u kontekstu | 3 | `vrsta_funkcije` (linearna, kvadratna, kubna), `rezultat` (ceo, razlomak) | `prikaz`: formula, tabela, grafik, kontekst |
| HSF-IF.C.7.a | `lf_hsfifc7a_preseci` | Preseci grafika prave sa osama | 2 | `oblik` (eksplicitni, implicitni), `presek` (ceo, razlomak) | `kontekst`: matematicki, realni |
| HSF-LE.A.1.b | `lf_hsflea1b_konstantna_stopa` | Da li se veličina menja stalnom stopom (da/ne) | 1 | `zamka` (očigledna, procenat, skrivena) | `prikaz`: opis, tabela |
| HSF-LE.A.2 | `lf_hsflea2_konstrukcija` | Jednačina prave iz dve tačke, tačke i nagiba, niza, grafika; horizontalna i vertikalna prava | 7 | `brojevi` (celi, razlomci), `opseg` (10, 30, 100) | `kontekst` (2) × `dato` (6) |

Veštine bez automatski proverljivog odgovora pretvorene su u proverljiv oblik:

| Veština | Proverljiv oblik |
|---|---|
| Objašnjenje konstantnog nagiba sličnim trouglovima (8.EE.B.6) | Dužina katete drugog trougla nagiba na istoj pravoj (broj) |
| Skiciranje grafika prema opisu (8.F.B.5) | Izbor grafika (izlomljene linije zadate tačkama) koji odgovara opisu |
| Kvalitativni opis grafika (8.F.B.5) | Izbor tačnog opisa ponašanja na intervalu |
| Tumačenje nagiba, početne vrednosti i prosečne brzine promene u kontekstu (8.F.B.4, HSF-IF.B.6) | Izbor tačne tvrdnje; netačne tvrdnje su tipične greške |
| Grafik linearne funkcije sa presecima (HSF-IF.C.7.a) | Koordinate preseka sa osama |
| Opis situacija sa stalnom stopom (HSF-LE.A.1.b) | Da li se veličina menja stalnom stopom (da/ne) |

Grafici su u zadacima zadati tekstom (tačke kroz koje grafik prolazi), pa su zadaci upotrebljivi za jezičke modele i neuronske mreže bez slika.

## Struktura

| Putanja | Sadržaj |
|---|---|
| `ontologija/lc_linearne_funkcije.ttl` | Graf kompetencija (Learning Commons podgraf, CC BY 4.0) |
| `ontologija/sabloni.ttl` | Rečnik šablona; šabloni `sab:T_8FB4_dve_tacke` i `sab:T_8FA1_funkcija` |
| `ontologija/sabloni_<standard>.ttl` | Po jedan fajl za svaki novi šablon (učitavaju se svi `sabloni*.ttl`) |
| `ontologija/situacije.ttl` | Situacije iz stvarnog života zajedničke za više šablona (`sab:Situacija`) i klasa `sab:Tekst` |
| `ontologija/oblici.ttl` | SHACL oblici za šablone, tekstove i situacije |
| `lfgen/ontologija.py` | SPARQL čitanje onoga što imaju svi šabloni (atributi, pravila, nekompatibilnosti); SHACL provera |
| `lfgen/registracija.py` | Opšti deo: pravi i registruje RG Config / Curriculum / Dataset iz bilo kog šablona; Q-matica |
| `lfgen/zajednicko.py` | Zajedničko za nove module: tekstovi i situacije iz ontologije, zapis brojeva, uzorkovanje po opsegu, ponude A–E, ocenjivanje (slovo, da/ne, broj, jednačina prave, tačke) |
| `lfgen/<modul>.py` | Implementacija šablona (ime modula = `sab:implementacija`): `dve_tacke`, `funkcija_ili_ne`, `proporcionalnost`, `jednacina_prave`, `poredjenje_funkcija`, `linearnost`, `tumacenje`, `kvalitativno`, `prosecna_promena`, `preseci`, `konstantna_stopa`, `konstrukcija` |
| `lfgen/provera.py` | Kanonski oblik i ocenjivanje odgovora za 8.F.B.4 (`dve_tacke`) |
| `obrada_primera.ipynb`, `obrada_primera_8FA1.ipynb` | Obrada primera, korak po korak, sa rezultatima |
| `graf_kompetencija_sabloni.ipynb`, `lfgen/graf.py` | Interaktivni graf kompetencija sa šablonima (SPARQL + vis-network); klik na čvor prikazuje standard, veštine, šablone, nivoe težine, pravila i primere |
| `graf/graf_kompetencija_sabloni.html` | Isti graf kao samostalna stranica (vis-network ugrađen, radi bez interneta); `graf/podaci_grafa.json` su podaci grafa |
| `test_generator.py` | 403 testa (pytest) |
| `izvoz/` | Primer izvoza za 8.F.B.4: 1200 zadataka (CSV, JSONL) i opis kolona Q-matice |

Pokretanje: `pip install reasoning-gym rdflib pyshacl sympy pandas` (Python ≥ 3.11), zatim iz ovog foldera `python -m pytest -q` ili notebook.

```python
from lfgen import registruj, dataset_za_nivo
sabloni = registruj()                           # čita sve šablone i registruje ih u RG (12 dataseta)
ds = dataset_za_nivo("lf_hsflea2_konstrukcija", nivo=1, size=10, seed=0,
                     kontekst="realni", dato="tacka_nagib")
z = ds[0]; z["question"], z["answer"], z["metadata"]["kompetencije"], z["metadata"]["difficulty"]
```

`dataset_za_nivo` postavlja sve atribute težine na isti nivo; atribut sa manje nivoa ostaje na svom najvišem nivou.

## Kako Reasoning Gym pravi zadatak

- Dataset se registruje sa tri klase: `register_dataset(name, dataset_cls, config_cls, curriculum_cls)`.
- **Config** (dataclass) drži parametre generisanja i `validate()`.
- **Dataset** (`ProceduralDataset`) u `__getitem__(idx)` pravi zadatak iz `Random(seed + idx)` i vraća `question`, `answer`, `metadata`; `score_answer` ocenjuje odgovor.
- **Curriculum** (`BaseCurriculum`) ima atribute (`ScalarAttributeDefinition`); svaki atribut je lista vrednosti po nivoima i menja jedno polje Config-a. Nivo se postavlja **po atributu**; `"*"` u `CurriculumAttributeConfig` postavlja sve atribute na isti nivo.
- RG **nema pojam kompetencije**: zadatak zna samo ime svog dataseta i parametre u `metadata["difficulty"]`.

## Kako je dodata veza sa kompetencijom

Šablon u ontologiji ima **atribute kompetencije** (npr. za 8.F.B.4: kontekst, reprezentacija, tražena veličina; za 8.F.A.1: prikaz) i **pravila**. Pravilo ima uslove (`sab:uslov`: atribut ima jednu od navedenih vrednosti) i veštinu iz grafa (`sab:meri`); važi kada su ispunjeni svi uslovi. Generator upisuje veštine svih važećih pravila u `metadata["kompetencije"]`, a `q_matrica()` od njih pravi Q-maticu. SHACL proverava da svako pravilo meri veštinu koja podržava standard šablona i da uslovi koriste dozvoljene vrednosti; registracija proverava da svaka kombinacija vrednosti ima bar jedno pravilo.

## Definicija težine (strukturna)

**Težina zadatka je vektor nivoa atributa težine šablona.** Svaki atribut je strukturno svojstvo zadatka, definisan u ontologiji sa nivoima i obrazloženjem, i postaje atribut RG kurikuluma. Kao jedan broj koristi se zbir nivoa.

8.F.A.1:

| Atribut težine | Nivo 0 | Nivo 1 | Nivo 2 |
|---|---|---|---|
| `zamka` | funkcija: sve različito; nije: ponovljeni x jedan do drugog | funkcija: isti y za dva x; nije: ponovljeni x razdvojeni | funkcija: isti par dvaput; nije: ponovljeni x razdvojeni i isti y za dva x |
| `broj_parova` | 3 | 5 | 7 |

Odgovor (da/ne) bira se pola-pola i nije atribut težine. Isto važi za sve šablone sa odgovorom da/ne, A/B ili slovom ponude: tačan odgovor je ravnomerno raspoređen.

8.F.B.4:

| Atribut težine | Nivo 0 | Nivo 1 | Nivo 2 | Nivo 3 |
|---|---|---|---|---|
| `vrsta_nagiba` | pozitivan ceo | negativan ceo | pozitivan razlomak | negativan razlomak |
| `polozaj_tacaka` | prva tačka je (0, n) | x se razlikuju za 1 | x se razlikuju za ≥ 2, rastući redosled | prva tačka ima veći x |
| `opseg` (max \|x\|, \|y\|) | ≤ 6 | ≤ 10 | ≤ 20 | ≤ 50 |

- Nivo se može izračunati iz samog zadatka (`nivoi_iz_svojstava`), pa i za zadatke koji nisu iz ovog generatora. Generator na nivou L pravi samo zadatke čija su svojstva tačno nivoa L.
- **Pravilo razdvajanja:** svojstvo koje dodaje veštinu iz grafa kompetencija je atribut kompetencije (menja red Q-matice); ostala su atributi težine. Razlomljen nagib traži rad sa razlomcima, ali ta veština nije u podgrafu, pa je atribut težine.
- Nivoi i obrazloženja ostalih šablona su u njihovim TTL fajlovima (`sab:obrazlozenje` uz svaki atribut težine).
- U pravilu P9 zadatak 8.F.B.4 u realnom kontekstu koji traži i nagib i početnu vrednost meri i veštinu „Model a linear relationship between two quantities with a function“.
- Nekompatibilni nivoi su zapisani u ontologiji (`sab:Nekompatibilnost`): razlomljen nagib i x koji se razlikuju za 1. Takav Config se odbija pri validaciji.

## Rezultati provere

- Svi šabloni (403 testa): za svaku kombinaciju atributa kompetencije i svaki vektor nivoa težine (25 zadataka po kombinaciji) nivo izračunat iz zadatka jednak je zadatom, `score_answer` daje 1 za tačan odgovor, 0 za prazan i 0 za izmenjen odgovor, svaki zadatak ima bar jednu veštinu iz standarda šablona, isti seed daje iste zadatke, a nijedan odgovor da/ne ili slovo nije zastupljen sa više od 65%.
- Nezavisna provera tačnog odgovora: jedinična stopa = y/x date tačke; jednačina prave prolazi kroz date tačke; prosečna brzina promene izračunata SymPy-jem iz koeficijenata; preseci zadovoljavaju jednačinu.
- Pokrivenost: svih 38 veština iz podgrafa meri bar jedan šablon; SHACL provera prolazi za ceo graf.
- 8.F.A.1: za oba prikaza i sva tri nivoa (po 500 zadataka) odgovor se slaže sa svojstvima parova, a udeo odgovora „da“ je 0,5.
- 8.F.B.4 (`dve_tacke`): 67.200 zadataka; odgovor jednak nezavisnom rešenju (SymPy `linsolve`), u realnom kontekstu nema negativnih vrednosti.
- Broj različitih zadataka na nivou 0 (300 po kombinaciji kompetencije): od 600/600 (8.F.A.1) do 237/600 (HSF-IF.C.7.a) i 244/900 (8.EE.B.6); na višim nivoima skoro svi su različiti.

## Ograničenja

- Težina je strukturna hipoteza; redosled nivoa nije proveren odgovorima modela ili učenika.
- Nivo 0 ima mali broj različitih zadataka (najmanje kod 8.F.B.4, 8.EE.B.6 i HSF-IF.C.7.a).
- Tačnost odgovora proverava kod; stručni pregled uzorka zadataka (formulacije, realističnost situacija, obrazloženja težine) nije urađen.
- Situacije iz stvarnog života su ograničeno realistične: brojevi se biraju prema nivou opsega, a ne prema tipičnim vrednostima u situaciji.
- Veštine iz 8.EE.B.6 (objašnjenje) i 8.F.B.5 (skiciranje) mere se proverljivim zamenama, a ne izvornim oblikom zadatka.
- Ograničenja su u ontologiji imenovana i opisana, a proverava ih Python kod (`dve_tacke.uzorkuj`). Ontologija sadrži šta se meri, atribute i nivoe težine, nekompatibilnosti i formulacije.
- Formulacije su na srpskom; veštine iz Learning Commons su na engleskom.

## Dodavanje novog šablona

1. Napraviti `ontologija/sabloni_<standard>.ttl` sa `sab:Sablon`: atributi težine (nivoi + obrazloženje), atributi kompetencije, pravila (`sab:uslov` + `sab:meri`), tekstovi (`sab:tekst [ sab:kljuc ; sab:sadrzaj ]`) i, po potrebi, situacije (`sab:situacija`).
2. Ako nijedan postojeći modul ne odgovara, dodati modul `lfgen/<ime>.py` sa četiri funkcije; `sab:implementacija "<ime>"` ga učitava bez izmene opšteg koda:
   - `procitaj_tekstove(g, iri)`: čita tekstove šablona iz ontologije;
   - `napravi(rng, config, sablon, tekstovi)`: vraća `question`, `answer`, `podaci`, `svojstva`;
   - `nivoi_iz_svojstava(svojstva, sablon)`: nivo svakog atributa težine;
   - `oceni(odgovor, entry)`: 1.0 ili 0.0.
3. Pokrenuti SHACL proveru (`proveri_shacl`) i testove.

`preseci.py` (60 linija) i `konstantna_stopa.py` (90 linija) su najkraći primeri takvog modula; `zajednicko.py` daje čitanje tekstova, ponude i ocenjivanje.
