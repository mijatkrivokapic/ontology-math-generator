"""Čitanje šablona iz ontologije SPARQL upitima i SHACL provera.

Ovde se čita samo ono što imaju svi šabloni: atributi težine, atributi kompetencije,
pravila kompetencije i nekompatibilni nivoi. Tekstove zadataka čita modul
implementacije (funkcija `procitaj_tekstove`), jer se razlikuju od šablona do šablona.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from rdflib import Graph

ONTOLOGIJA = Path(__file__).resolve().parent.parent / "ontologija"

PREFIKSI = """
PREFIX sab:  <https://example.org/linearne-funkcije/sabloni#>
PREFIX lf:   <https://example.org/linearne-funkcije/lc#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX dct:  <http://purl.org/dc/terms/>
"""


@dataclass
class NivoAtributa:
    indeks: int
    vrednost: object
    opis: str


@dataclass
class AtributTezine:
    ime: str
    opis: str
    obrazlozenje: str
    nivoi: list[NivoAtributa]

    @property
    def vrednosti(self) -> list:
        return [n.vrednost for n in self.nivoi]


@dataclass
class Sablon:
    iri: str
    opis: str
    rg_ime: str
    standard: str
    implementacija: str
    atributi_tezine: list[AtributTezine]
    atributi_kompetencije: dict[str, dict]   # ime -> {"dozvoljeno": [...], "podrazumevano": ...}
    pravila: list[dict]                      # {"iri", "id", "opis", "uslovi": {atribut: {vrednosti}}}
    nekompatibilnosti: list[dict]            # {"atribut1", "nivoi1", "atribut2", "nivoi2", "opis"}
    kompetencije: list[dict] = field(default_factory=list)   # sve veštine koje šablon može da meri

    def atribut(self, ime: str) -> AtributTezine:
        return next(a for a in self.atributi_tezine if a.ime == ime)

    def kompetencije_za(self, vrednosti: dict[str, str]) -> list[dict]:
        """Veštine čija su sva pravila ispunjena za date vrednosti atributa kompetencije."""
        izabrane = [p for p in self.pravila
                    if all(vrednosti[a] in dozvoljene for a, dozvoljene in p["uslovi"].items())]
        vidjeno, rezultat = set(), []
        for p in izabrane:
            if p["id"] not in vidjeno:
                vidjeno.add(p["id"]); rezultat.append({"id": p["id"], "opis": p["opis"]})
        return rezultat


def ucitaj_graf(*dodatni: str | Path) -> Graph:
    """Graf kompetencija (Learning Commons podgraf) + situacije + svi šabloni (sabloni*.ttl)."""
    g = Graph()
    g.parse(ONTOLOGIJA / "lc_linearne_funkcije.ttl", format="turtle")
    g.parse(ONTOLOGIJA / "situacije.ttl", format="turtle")
    for f in sorted(ONTOLOGIJA.glob("sabloni*.ttl")):
        g.parse(f, format="turtle")
    for f in dodatni:
        g.parse(f, format="turtle")
    return g


def upit(g: Graph, q: str) -> list[dict]:
    return [{k: (v.toPython() if v is not None else None) for k, v in r.asdict().items()}
            for r in g.query(PREFIKSI + q)]


def proveri_shacl(g: Graph) -> tuple[bool, str]:
    from pyshacl import validate
    oblici = Graph().parse(ONTOLOGIJA / "oblici.ttl", format="turtle")
    ok, _, izvestaj = validate(g, shacl_graph=oblici, advanced=True, inference="rdfs")
    return ok, izvestaj


def procitaj_sablone(g: Graph) -> list[Sablon]:
    sabloni = []
    for s in upit(g, """
        SELECT ?s ?opis ?rg ?kod ?impl WHERE {
          ?s a sab:Sablon ; rdfs:label ?opis ; sab:rgIme ?rg ; sab:implementacija ?impl ;
             sab:standard ?std . ?std skos:notation ?kod .
        } ORDER BY ?rg"""):
        iri = f"<{s['s']}>"

        # Atributi težine i njihovi nivoi
        atributi = []
        for a in upit(g, f"""
            SELECT ?a ?ime ?opis ?obr WHERE {{
              {iri} sab:atributTezine ?a . ?a sab:imePolja ?ime ; rdfs:label ?opis ; sab:obrazlozenje ?obr ;
              sab:redosled ?red .
            }} ORDER BY ?red"""):
            nivoi = [NivoAtributa(n["i"], n["v"], n["opis"]) for n in upit(g, f"""
                SELECT ?i ?v ?opis WHERE {{
                  <{a['a']}> sab:nivo ?n . ?n sab:indeks ?i ; sab:vrednost ?v ; rdfs:label ?opis .
                }} ORDER BY ?i""")]
            assert [n.indeks for n in nivoi] == list(range(len(nivoi))), f"Nivoi atributa {a['ime']} nisu 0..n-1"
            atributi.append(AtributTezine(a["ime"], a["opis"], a["obr"], nivoi))

        # Atributi kompetencije
        komp_atr = {}
        for r in upit(g, f"""
            SELECT ?ime ?dozv ?podr WHERE {{
              {iri} sab:atributKompetencije ?a . ?a sab:imePolja ?ime ; sab:dozvoljeno ?dozv ; sab:podrazumevano ?podr .
            }}"""):
            d = komp_atr.setdefault(r["ime"], {"dozvoljeno": [], "podrazumevano": r["podr"]})
            d["dozvoljeno"].append(r["dozv"])
        for d in komp_atr.values():
            d["dozvoljeno"].sort()

        # Pravila kompetencije: uslovi + veština koju mere
        pravila = {}
        for r in upit(g, f"""
            SELECT ?p ?atr ?vr ?uuid ?lcopis WHERE {{
              {iri} sab:pravilo ?p . ?p sab:meri ?lc ; sab:uslov ?u .
              ?u sab:atribut ?a ; sab:vrednost ?vr . ?a sab:imePolja ?atr .
              ?lc dct:identifier ?uuid ; rdfs:label ?lcopis .
            }} ORDER BY ?p"""):
            p = pravila.setdefault(r["p"], {"iri": r["p"], "id": r["uuid"], "opis": r["lcopis"], "uslovi": {}})
            p["uslovi"].setdefault(r["atr"], set()).add(r["vr"])
        pravila = list(pravila.values())

        # Nekompatibilni nivoi
        nekomp = []
        for r in upit(g, f"""
            SELECT ?n ?a1 ?a2 ?l1 ?l2 ?opis WHERE {{
              {iri} sab:nekompatibilnost ?n . ?n sab:atribut1 ?x1 ; sab:atribut2 ?x2 ; sab:nivo1 ?l1 ; sab:nivo2 ?l2 ;
                 rdfs:comment ?opis . ?x1 sab:imePolja ?a1 . ?x2 sab:imePolja ?a2 .
            }}"""):
            d = next((x for x in nekomp if x["iri"] == r["n"]), None)
            if d is None:
                d = {"iri": r["n"], "atribut1": r["a1"], "nivoi1": set(), "atribut2": r["a2"], "nivoi2": set(),
                     "opis": r["opis"]}
                nekomp.append(d)
            d["nivoi1"].add(r["l1"]); d["nivoi2"].add(r["l2"])

        kompetencije = sorted({(p["id"], p["opis"]) for p in pravila}, key=lambda x: x[1])
        sabloni.append(Sablon(
            iri=s["s"], opis=s["opis"], rg_ime=s["rg"], standard=s["kod"], implementacija=s["impl"],
            atributi_tezine=atributi, atributi_kompetencije=komp_atr, pravila=pravila,
            nekompatibilnosti=nekomp, kompetencije=[{"id": i, "opis": o} for i, o in kompetencije]))
    return sabloni
