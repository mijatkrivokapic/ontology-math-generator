# Specifikacija ulaznog grafa kompetencija

## 1. Svrha i obim

Ovaj dokument definiše graf kompetencija koji generator šablona prima kao ulaz. Generator za ispravan graf pravi sve što je Reasoning Gym-u potrebno za generisanje zadataka: šablone u TTL formatu, Python module i testove.

Graf se predaje kao **jedan Turtle (`.ttl`) fajl** sa tri vrste čvorova:

| Čvor | Klasa | Obavezan? | Uloga u generisanju |
| --- | --- | --- | --- |
| Standard | `lf:Standard` | da | jedinica za koju se pravi šablon; između standarda su zapisani preduslovi |
| Veština | `lf:LearningComponent` | da, bar jedna po standardu za koji se prave šabloni | ono što zadatak meri; svaka veština postaje kolona Q-matice |
| Miskoncepcija | `lf:Misconception` | ne | osnova za atribute težine i netačne ponude |

Primer ispravnog grafa je `ontologija/lc_linearne_funkcije.ttl` (Learning Commons podgraf za linearne funkcije: 21 standard, 38 veština, 24 miskoncepcije). Opisani format je format tog fajla, pa svaki graf izvezen na isti način iz Learning Commons-a može direktno da se koristi.

Graf se pre generisanja proverava SHACL oblicima iz `ontologija/ulaz_oblici.ttl`, komandom `python proveri_ulaz.py <graf.ttl>`. Graf sa greškom se odbija, a upozorenja se samo ispisuju.

## 2. Model grafa

Standard je središnji čvor. Veštine i miskoncepcije su vezane za standard, a preduslovi postoje samo između standarda.

&#91;embedded content: model ulaznog grafa: čvorovi i veze\]

Veštine nemaju međusobne veze. Kada je potreban preduslov između dve veštine, on se izvodi iz njihovih standarda: veštine preduslovnog standarda smatraju se preduslovom za veštine sledbenika.

## 3. Format fajla

- **Sintaksa:** RDF 1.1 Turtle, ekstenzija `.ttl`, kodiranje UTF-8.
- **Jedan fajl:** ceo graf je u jednom fajlu. Uvoz drugih fajlova (`owl:imports`) se ne prati.
- **Rečnik:** klase i svojstva navedeni u ovom dokumentu, sa tačno ovim IRI-jima. Generator ih traži po imenu, pa drugi nazivi istog značenja (npr. `schema:name` umesto `rdfs:label`) nisu dozvoljeni.
- **Dodatne trojke** su dozvoljene i zanemaruju se, npr. drugi izvori ili dodatni opisi.

Prefiksi koje fajl koristi:

```turtle
@prefix lf:   <https://example.org/linearne-funkcije/lc#> .
@prefix dct:  <http://purl.org/dc/terms/> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
```

Prefiks `lf:` je samo naziv prostora imena rečnika, pa graf ne mora biti o linearnim funkcijama. Rečnik je isti za svaki domen.

### IRI čvorova

Svaki standard, veština i miskoncepcija je imenovan čvor (IRI), a ne prazan čvor. Prostor imena čvorova je slobodan, ali se preporučuje oblik iz primera:

| Čvor | Preporučeni IRI | Primer |
| --- | --- | --- |
| Standard | `lf:std_` + kod, tačke i crtice zamenjene sa `_` | `lf:std_8_F_B_4` |
| Veština | `lf:lc_` + identifikator | `lf:lc_f50b9fed-bce3-5365-a39c-188686c9b2c1` |
| Miskoncepcija | `lf:mis_` + identifikator | `lf:mis_0b5ba855-bf2d-50d4-85f4-226213d94eea` |

IRI veštine se pojavljuje u generisanim šablonima, u pravilima `sab:meri`. Zato ga posle generisanja ne treba menjati.

### Jezik tekstova

Opisi standarda, veština i miskoncepcija mogu biti na bilo kom jeziku, sa oznakom jezika (`@en`, `@sr`) ili bez nje. Generator ih koristi kao značenje, a tekst zadataka piše na jeziku izabranom u podešavanjima. Ako isti čvor ima opis na više jezika, koristi se opis na jeziku zadataka, a ako ga nema, opis na engleskom.

## 4. Klase i svojstva

U tabelama „1“ znači tačno jedna vrednost, „1+“ bar jedna, „0..1“ najviše jedna, a „0+“ bilo koliko.

### Standard (`lf:Standard`)

| Svojstvo | Broj | Tip vrednosti | Značenje |
| --- | --- | --- | --- |
| `rdf:type` | 1+ | `lf:Standard` | čvor je standard |
| `skos:notation` | 1 | tekst, jedinstven u grafu | kod standarda, npr. `"8.F.B.4"`; koristi se u imenima šablona i izveštajima |
| `skos:definition` | 1+ | tekst, bar 10 znakova | opis cilja učenja; glavni ulaz za LLM |
| `dct:identifier` | 1 | tekst | trajni identifikator, npr. CASE UUID iz Learning Commons-a |
| `lf:gradeLevel` | 1 | tekst | razred, npr. `"7"`, `"8"`, `"HS"`; ograničava brojeve i pojmove u zadacima |
| `lf:coreLinearFunctions` | 1 | `xsd:boolean` | `true`: standard je u jezgru i za njega se prave šabloni; `false`: samo kontekst |
| `lf:buildsTowards` | 0+ | `lf:Standard` | ovaj standard je preduslov za navedeni |
| `dct:isPartOf` | 0..1 | `lf:Standard` | ovaj standard je podstandard navedenog |
| `skos:exactMatch` | 0+ | IRI | isti standard u spoljnom izvoru; ne koristi se pri generisanju |

Svojstvo `lf:coreLinearFunctions` je zadržalo ime iz prvog grafa. Za drugi domen znači isto: da li standard pripada delu grafa za koji se prave šabloni.

### Veština (`lf:LearningComponent`)

| Svojstvo | Broj | Tip vrednosti | Značenje |
| --- | --- | --- | --- |
| `rdf:type` | 1+ | `lf:LearningComponent` | čvor je veština |
| `rdfs:label` | 1+ | tekst, bar 10 znakova | opis veštine; od njega LLM izvodi šta zadatak treba da proveri |
| `dct:identifier` | 1 | tekst, jedinstven u grafu | identifikator veštine; postaje kolona Q-matice i `id` u metapodacima zadatka |
| `lf:supports` | 1 | `lf:Standard` | standard kome veština pripada |

Veština treba da opisuje jednu proverljivu radnju, npr. „odredi nagib iz tabele“. Veština koja spaja više radnji dobija i šire pravilo u šablonu, pa Q-matica gubi preciznost.

### Miskoncepcija (`lf:Misconception`), opciono

| Svojstvo | Broj | Tip vrednosti | Značenje |
| --- | --- | --- | --- |
| `rdf:type` | 1+ | `lf:Misconception` | čvor je miskoncepcija |
| `rdfs:label` | 1+ | tekst | opis pogrešnog verovanja, npr. „Believes the gradient is the y-intercept“ |
| `dct:identifier` | 1 | tekst | identifikator |
| `lf:misconceptionOf` | 1+ | `lf:Standard` | standard za koji je miskoncepcija važna |
| `rdfs:comment` | 0+ | tekst | izvor i napomena, npr. `"Eedi; matched construct: ..."` |

### Zaglavlje fajla, opciono

Preporučuje se jedan čvor `owl:Ontology` sa opisom porekla grafa: `rdfs:comment` (šta je graf i kada je preuzet), `dct:source` (izvor) i `dct:license` (licenca). Generator ga prepisuje u izveštaj.

## 5. Veze i njihovo značenje

| Veza | Od → ka | Značenje | Ograničenja |
| --- | --- | --- | --- |
| `lf:buildsTowards` | standard → standard | znanje iz prvog standarda pomaže da se nauči drugi (preduslov → sledbenik) | bez ciklusa; standard ne vodi sam ka sebi |
| `dct:isPartOf` | standard → standard | prvi je podstandard drugog (npr. HSF-LE.A.1.b je deo HSF-LE.A.1) | najviše jedan roditelj |
| `lf:supports` | veština → standard | veština je deo cilja koji standard opisuje | tačno jedan standard po veštini |
| `lf:misconceptionOf` | miskoncepcija → standard | greška u razmišljanju koja se javlja pri učenju tog standarda | bar jedan standard |

Nekoliko napomena o tumačenju:

- **`lf:buildsTowards` nije strogi preduslov.** U Learning Commons-u (Math Coherence Map) veza znači „pomaže u učenju“. Generator je koristi da zna šta zadatak sme da pretpostavi kao poznato i da susedni standardi ne dobiju iste zadatke. Za teoriju prostora znanja ona je polazna, a ne konačna struktura preduslova.
- **Smer je uvek od preduslova ka sledbeniku.** Veza zapisana obrnuto pravi pogrešan redosled, a provera to ne može da otkrije ako ne nastane ciklus.
- **Kontekstni standardi smeju da imaju veze.** Standard sa `lf:coreLinearFunctions false` može imati preduslove, veštine i miskoncepcije. Generator ih čita kao kontekst, ali za njih ne pravi šablone.
- **Veze ka čvorovima van fajla nisu dozvoljene.** Svaki standard na koji neka veza pokazuje mora biti opisan u istom fajlu, sa svim obaveznim svojstvima.

## 6. Pravila ispravnosti

Pravila su zapisana kao SHACL oblici u `ontologija/ulaz_oblici.ttl`, a proveru pokreće skripta `proveri_ulaz.py`. Generator šablona će istu proveru pokretati pre svakog generisanja.

**Greške (graf se odbija):**

1. Standard nema tačno jedan kod, identifikator, razred i oznaku jezgra, ili nema opis od bar 10 znakova.
2. Dva standarda imaju isti kod.
3. Preduslovi prave ciklus, uključujući standard koji vodi sam ka sebi.
4. `lf:buildsTowards`, `dct:isPartOf`, `lf:supports` ili `lf:misconceptionOf` pokazuje na čvor koji nije standard.
5. Standard ima više od jednog roditelja (`dct:isPartOf`).
6. Veština nema opis od bar 10 znakova, nema tačno jedan identifikator ili ne podržava tačno jedan standard.
7. Dve veštine imaju isti identifikator.
8. Miskoncepcija nema opis, identifikator ili standard.

**Upozorenja (graf se prima):**

- Standard je u jezgru, a nema nijednu veštinu. Za njega se ne pravi šablon, a u izveštaju o pokrivenosti ostaje prazan.

Primer izlaza za neispravan graf sa dva standarda istog koda, ciklusom i veštinom bez standarda:

```text
$ python proveri_ulaz.py los_graf.ttl
[GREŠKA] lc_1: Veština mora podržavati tačno jedan standard (lf:supports).
[GREŠKA] std_A: Ciklus u lf:buildsTowards: standard je (posredno) preduslov sam sebi.
[GREŠKA] std_A: Dva standarda imaju isti kod (skos:notation): A.
[upozorenje] std_A: Standard je u jezgru (lf:coreLinearFunctions true), ali nema nijednu veštinu; za njega se ne pravi šablon.
Graf se odbija.
```

Postojeći graf `lc_linearne_funkcije.ttl` prolazi proveru bez grešaka i bez upozorenja.

## 7. Minimalni ispravan primer

Najmanji graf iz koga generator može da napravi šablon ima jedan standard iz jezgra i bar jednu veštinu. Primer ispod ima i kontekstni standard (preduslov) i jednu miskoncepciju. Sačuvan je kao `ontologija/primer_ulaza.ttl` i prolazi proveru.

```turtle
@prefix lf:   <https://example.org/linearne-funkcije/lc#> .
@prefix dct:  <http://purl.org/dc/terms/> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .

<https://example.org/linearne-funkcije/primer> a owl:Ontology ;
    rdfs:comment "Minimalni primer ulaznog grafa: dva standarda, dve veštine, jedna miskoncepcija."@sr .

# Kontekstni standard: preduslov, bez šablona.
lf:std_7_RP_A_2 a lf:Standard ;
    skos:notation "7.RP.A.2" ;
    skos:definition "Recognize and represent proportional relationships between quantities."@en ;
    dct:identifier "6b9d7951-d7cc-11e8-824f-0242ac160002" ;
    lf:gradeLevel "7" ;
    lf:coreLinearFunctions false ;
    lf:buildsTowards lf:std_8_F_A_1 .

# Standard iz jezgra: za njega se pravi šablon.
lf:std_8_F_A_1 a lf:Standard ;
    skos:notation "8.F.A.1" ;
    skos:definition "Understand that a function is a rule that assigns to each input exactly one output."@en ;
    dct:identifier "6b9c4367-d7cc-11e8-824f-0242ac160002" ;
    lf:gradeLevel "8" ;
    lf:coreLinearFunctions true .

lf:lc_f50b9fed-bce3-5365-a39c-188686c9b2c1 a lf:LearningComponent ;
    rdfs:label "Identify a relationship as a function if it assigns exactly one output to every input"@en ;
    dct:identifier "f50b9fed-bce3-5365-a39c-188686c9b2c1" ;
    lf:supports lf:std_8_F_A_1 .

lf:lc_d37fc186-0516-5779-9949-4b14f28cafa2 a lf:LearningComponent ;
    rdfs:label "Identify a relationship as a function if its graph is the set of ordered pairs, (x, y), consisting of an input, x, and its corresponding output, y"@en ;
    dct:identifier "d37fc186-0516-5779-9949-4b14f28cafa2" ;
    lf:supports lf:std_8_F_A_1 .

# Opciono.
lf:mis_primer_1 a lf:Misconception ;
    rdfs:label "Believes a relation is not a function if two inputs have the same output"@en ;
    dct:identifier "primer-1" ;
    rdfs:comment "Primer; nije iz Eedi baze."@sr ;
    lf:misconceptionOf lf:std_8_F_A_1 .
```

Iz ovog grafa očekuje se jedan šablon za 8.F.A.1 sa dve veštine, kao ručno napravljeni `lf_8fa1_funkcija`. Standard 7.RP.A.2 služi samo kao kontekst: generator iz njega zna šta učenik već ume.

## 8. Kako generator koristi graf

Ovaj odeljak opisuje šta generator šablona, koji tek treba da bude napravljen, očekuje od svakog dela grafa:

| Deo grafa | Čemu služi pri generisanju | Ako nedostaje |
| --- | --- | --- |
| Standardi u jezgru | za svaki se pravi jedan ili više šablona | šablona nema; generator nema šta da radi |
| Opis standarda | šta zadaci treba da proveravaju | graf se odbija |
| Razred | uzrast: veličina brojeva, dozvoljeni pojmovi (npr. razlomci, kvadratne funkcije) | graf se odbija |
| Veštine | atributi kompetencije i pravila šablona; svaka veština mora biti pokrivena | za taj standard se ne pravi šablon (upozorenje) |
| Preduslovi (`lf:buildsTowards`) | šta zadatak sme da pretpostavi; redosled generisanja (prvo preduslovi); izbegavanje istih zadataka u susednim standardima | zadaci mogu da traže znanje koje učenik još nema |
| Podstandardi (`dct:isPartOf`) | podstandard se obrađuje kao zaseban standard, uz opis roditelja kao kontekst | nema posledica |
| Kontekstni standardi | samo kontekst u opisu za LLM | nema posledica |
| Miskoncepcije | atributi težine i netačne ponude, uz obrazloženje zasnovano na stvarnoj grešci | LLM sam predlaže težinu; obrazloženje je slabije i zahteva stručni pregled |
| Zaglavlje (`owl:Ontology`) | poreklo i licenca u izveštaju | izveštaj bez podataka o izvoru |

Generator ne menja ulazni graf. Njegov izlaz su novi fajlovi: šabloni (`sabloni_<standard>.ttl`), Python moduli, testovi i izveštaj o pokrivenosti. Izveštaj za svaki standard iz jezgra navodi koje veštine su pokrivene, kojim šablonom i pod kojim uslovom.
