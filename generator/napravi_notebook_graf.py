"""Pravi notebook graf_kompetencija_sabloni.ipynb."""
import nbformat as nbf

nb = nbf.v4.new_notebook()
C = nb.cells
C.append(nbf.v4.new_markdown_cell("""# Interaktivni graf kompetencija sa šablonima: linearne funkcije

Graf se čita iz ontologije (`ontologija/*.ttl`) **SPARQL upitima**: Learning Commons podgraf (standardi, preduslovi, veštine, miskoncepcije) i svi šabloni (atributi težine sa nivoima i obrazloženjem, atributi kompetencije, pravila). Primeri zadataka prave se generatorom preko Reasoning Gym-a.

- **Klik na standard**: opis, preduslovi, sledbenici, veštine (i koji šablon ih meri), miskoncepcije, kartice šablona.
- **Klik na veštinu**: koji šablon je meri i pod kojim uslovom, primer zadatka.
- **Klik na šablon**: atributi težine (nivoi, obrazloženje), atributi kompetencije, pravila, nekompatibilni nivoi, situacije, primer zadatka za svaki nivo.
- **Klik na plavi link u panelu** prelazi na taj čvor; **polje „Traži“** traži po oznaci ili opisu (Enter).
- Prekidači **veštine** i **šabloni** sakrivaju te čvorove.

Graf je sačuvan i kao samostalna stranica `graf/graf_kompetencija_sabloni.html` (radi bez interneta)."""))
C.append(nbf.v4.new_code_cell("""import warnings; warnings.filterwarnings("ignore")
from lfgen import ucitaj_graf
from lfgen.ontologija import upit
from lfgen.graf import podaci_grafa, html_grafa

g = ucitaj_graf()
print(f"Učitano {len(g)} tripleta")"""))
C.append(nbf.v4.new_markdown_cell("### Pokrivenost grafa šablonima (SPARQL)\nZa svaki jezgreni standard: broj veština i broj veština koje meri bar jedno pravilo nekog šablona."))
C.append(nbf.v4.new_code_cell("""import pandas as pd
pd.DataFrame(upit(g, '''
SELECT ?standard (COUNT(DISTINCT ?lc) AS ?vestina) (COUNT(DISTINCT ?pokrivena) AS ?pokriveno) (COUNT(DISTINCT ?t) AS ?sablona) WHERE {
  ?s a lf:Standard ; skos:notation ?standard ; lf:coreLinearFunctions true .
  ?lc lf:supports ?s .
  OPTIONAL { ?p sab:meri ?lc . ?t sab:pravilo ?p . BIND(?lc AS ?pokrivena) }
} GROUP BY ?standard ORDER BY ?standard'''))"""))
C.append(nbf.v4.new_markdown_cell("### Atributi težine svih šablona (SPARQL)"))
C.append(nbf.v4.new_code_cell("""pd.DataFrame(upit(g, '''
SELECT ?sablon ?atribut (GROUP_CONCAT(STR(?v); separator=" < ") AS ?nivoi) WHERE {
  { SELECT ?sablon ?atribut ?v WHERE {
      ?t sab:rgIme ?sablon ; sab:atributTezine ?a . ?a sab:imePolja ?atribut ; sab:nivo ?n .
      ?n sab:indeks ?i ; sab:vrednost ?v } ORDER BY ?sablon ?atribut ?i }
} GROUP BY ?sablon ?atribut ORDER BY ?sablon ?atribut'''))"""))
C.append(nbf.v4.new_markdown_cell("### Podaci za graf i prikaz\n`podaci_grafa()` spaja rezultate SPARQL upita sa šablonima i generiše primere zadataka (traje nekoliko sekundi)."))
C.append(nbf.v4.new_code_cell("""p = podaci_grafa(g)
print(len(p["standardi"]), "standarda,", len(p["vestine"]), "veština,", len(p["sabloni"]), "šablona")

stranica = html_grafa(p, vis_js="graf/vis-network.min.js")
open("graf/graf_kompetencija_sabloni.html", "w", encoding="utf-8").write(stranica)

import html
from IPython.display import HTML
HTML(f'<iframe srcdoc="{html.escape(stranica)}" style="width:100%;height:790px;border:0"></iframe>')"""))
nbf.write(nb, "graf_kompetencija_sabloni.ipynb")
