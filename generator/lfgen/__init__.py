"""Generator zadataka iz ontologije kompetencija, registrovan u Reasoning Gym."""
from .ontologija import procitaj_sablone, proveri_shacl, ucitaj_graf
from .registracija import dataset_za_nivo, q_matrica, registruj

__all__ = ["ucitaj_graf", "procitaj_sablone", "proveri_shacl", "registruj", "dataset_za_nivo", "q_matrica"]
