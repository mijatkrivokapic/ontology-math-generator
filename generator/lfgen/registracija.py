"""Od šablona iz ontologije pravi Reasoning Gym dataset, konfiguraciju i kurikulum i registruje ih.

Ovaj fajl ne zna ništa o konkretnoj matematici. Za svaki šablon:
  - Config  = atributi težine + atributi kompetencije (iz ontologije) + seed, size
  - Curriculum = jedan RG atribut po atributu težine (nivoi iz ontologije)
  - Dataset = poziva modul implementacije (sab:implementacija) da napravi zadatak,
              pa dodaje kompetencije (iz pravila) i težinu (nivoi) u metapodatke.
"""
from __future__ import annotations

import itertools
from dataclasses import field, make_dataclass
from random import Random
from typing import Optional

import reasoning_gym as rg
from reasoning_gym.coaching import BaseCurriculum, ScalarAttributeDefinition
from reasoning_gym.dataset import ProceduralDataset
from rdflib import Graph

import importlib
from .ontologija import Sablon, procitaj_sablone, ucitaj_graf

# sab:implementacija -> modul u paketu lfgen (lfgen/<ime>.py)
def implementacija(ime: str):
    return importlib.import_module(f".{ime}", __package__)


def proveri_pokrivenost(s: Sablon) -> None:
    """Svaka kombinacija vrednosti atributa kompetencije mora da meri bar jednu veštinu."""
    imena = list(s.atributi_kompetencije)
    for kombinacija in itertools.product(*(s.atributi_kompetencije[i]["dozvoljeno"] for i in imena)):
        vrednosti = dict(zip(imena, kombinacija))
        if not s.kompetencije_za(vrednosti):
            raise ValueError(f"Šablon {s.rg_ime}: nijedno pravilo ne važi za {vrednosti}")


def napravi_klase(s: Sablon, g: Graph):
    """Vraća (Dataset, Config, Curriculum) za jedan šablon."""
    impl = implementacija(s.implementacija)
    tekstovi = impl.procitaj_tekstove(g, s.iri)
    ime = "".join(d.capitalize() for d in s.rg_ime.split("_"))

    # ---------- Config ----------
    polja = [(a.ime, object, field(default=a.vrednosti[0])) for a in s.atributi_tezine]
    polja += [(ime_k, str, field(default=d["podrazumevano"])) for ime_k, d in s.atributi_kompetencije.items()]
    polja += [("seed", Optional[int], field(default=None)), ("size", int, field(default=500))]

    def validate(self):
        for a in s.atributi_tezine:
            assert getattr(self, a.ime) in a.vrednosti, f"{a.ime} mora biti jedno od {a.vrednosti}"
        for ime_k, d in s.atributi_kompetencije.items():
            assert getattr(self, ime_k) in d["dozvoljeno"], f"{ime_k} mora biti jedno od {d['dozvoljeno']}"
        nivoi = self.nivoi()
        for nk in s.nekompatibilnosti:
            if nivoi[nk["atribut1"]] in nk["nivoi1"] and nivoi[nk["atribut2"]] in nk["nivoi2"]:
                raise ValueError(f"Nekompatibilni nivoi {nk['atribut1']}={nivoi[nk['atribut1']]} i "
                                 f"{nk['atribut2']}={nivoi[nk['atribut2']]}: {nk['opis']}")

    def nivoi(self) -> dict[str, int]:
        return {a.ime: a.vrednosti.index(getattr(self, a.ime)) for a in s.atributi_tezine}

    Config = make_dataclass(f"{ime}Config", polja, namespace={"validate": validate, "nivoi": nivoi})

    # ---------- Curriculum ----------
    class Curriculum(BaseCurriculum):
        def __init__(self):
            super().__init__(f"{ime}Curriculum", Config)
            self._define_attributes(*[
                ScalarAttributeDefinition(name=a.ime, field_name=a.ime, levels=a.vrednosti,
                                          description=f"{a.opis}: " + "; ".join(n.opis for n in a.nivoi))
                for a in s.atributi_tezine])

        def postavi_nivo(self, nivo: int) -> None:
            """Svi atributi na isti nivo (kao '*' u CurriculumAttributeConfig); atribut sa manje
            nivoa ostaje na svom najvišem nivou."""
            for a in s.atributi_tezine:
                self.set_attr_level(a.ime, min(nivo, len(a.nivoi) - 1))

    Curriculum.__name__ = f"{ime}Curriculum"

    # ---------- Dataset ----------
    class Dataset(ProceduralDataset):
        sablon = s

        def __init__(self, config):
            super().__init__(config=config, seed=config.seed, size=config.size)

        def __getitem__(self, idx: int) -> dict:
            c = self.config
            z = impl.napravi(Random(self.seed + idx), c, s, tekstovi)
            vrednosti_k = {ime_k: getattr(c, ime_k) for ime_k in s.atributi_kompetencije}
            ni = c.nivoi()
            return {
                "question": z["question"],
                "answer": z["answer"],
                "metadata": {
                    "source_dataset": s.rg_ime,
                    "source_index": idx,
                    "sablon": s.iri,
                    "standard": s.standard,
                    "kompetencije": s.kompetencije_za(vrednosti_k),
                    **vrednosti_k,
                    **z["podaci"],
                    "svojstva": z["svojstva"],
                    "difficulty": {
                        "nivoi": ni,
                        "zbir_nivoa": sum(ni.values()),
                        "vrednosti": {a.ime: getattr(c, a.ime) for a in s.atributi_tezine},
                        "nivoi_iz_svojstava": impl.nivoi_iz_svojstava(z["svojstva"], s),
                    },
                },
            }

        def score_answer(self, answer, entry) -> float:
            return impl.oceni(answer, entry)

    Dataset.__name__ = f"{ime}Dataset"
    return Dataset, Config, Curriculum


def registruj(g: Graph | None = None) -> dict[str, Sablon]:
    """Čita sve šablone iz ontologije i registruje ih u Reasoning Gym. Vraća {rg_ime: Sablon}."""
    g = g if g is not None else ucitaj_graf()
    registrovani = {}
    for s in procitaj_sablone(g):
        proveri_pokrivenost(s)
        if s.rg_ime not in rg.factory.DATASETS:
            rg.register_dataset(s.rg_ime, *napravi_klase(s, g))
        registrovani[s.rg_ime] = s
    return registrovani


def dataset_za_nivo(rg_ime: str, nivo: int, size: int = 10, seed: int = 0, **kompetencija):
    """Pravi dataset preko RG kurikuluma: svi atributi težine na nivou `nivo`."""
    cur = rg.factory.create_curriculum(rg_ime)
    cur.postavi_nivo(nivo)
    cfg = cur.generate_configuration(defaults={"seed": seed, "size": size, **kompetencija})
    cfg.validate()
    return rg.factory.DATASETS[rg_ime][0](cfg)


def q_matrica(zadaci: list[dict], sablon: Sablon) -> tuple[list[str], list[list[int]]]:
    """Kolone = sve veštine koje šablon može da meri; red = zadatak (1 ako ga meri)."""
    kolone = [k["id"] for k in sablon.kompetencije]
    redovi = []
    for z in zadaci:
        ids = {k["id"] for k in z["metadata"]["kompetencije"]}
        redovi.append([int(c in ids) for c in kolone])
    return kolone, redovi
