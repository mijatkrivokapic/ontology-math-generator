"""Interaktivni graf kompetencija sa šablonima: podaci (SPARQL + šabloni + primeri) i HTML (vis-network).

    from lfgen.graf import podaci_grafa, html_grafa
    p = podaci_grafa()
    open("graf.html", "w").write(html_grafa(p))
"""
from __future__ import annotations

import itertools
import json
from collections import defaultdict
from pathlib import Path

from .ontologija import procitaj_sablone, ucitaj_graf, upit
from .registracija import dataset_za_nivo, registruj

VIS_CDN = "https://unpkg.com/vis-network@9.1.9/standalone/umd/vis-network.min.js"


def _nivoi_standarda(standardi, veze) -> dict[str, int]:
    """Nivo čvora = najduži put od nekog izvora (raspored s leva na desno)."""
    pre = defaultdict(list)
    for v in veze:
        if v["tip"] == "buildsTowards":
            pre[v["ka"]].append(v["od"])
    nivo = {}

    def racunaj(k, put=()):
        if k in nivo:
            return nivo[k]
        if k in put:
            return 0
        nivo[k] = 1 + max((racunaj(p, put + (k,)) for p in pre[k]), default=-1)
        return nivo[k]

    for s in standardi:
        racunaj(s["kod"])
    for v in veze:                                     # podstandard stoji uz roditelja
        if v["tip"] == "isPartOf":
            nivo[v["od"]] = nivo.get(v["ka"], nivo[v["od"]])
    return nivo


def _primer(rg_ime: str, nivo: int, komp: dict, seed: int = 1) -> dict:
    e = dataset_za_nivo(rg_ime, nivo, size=1, seed=seed, **komp)[0]
    m = e["metadata"]
    return {"pitanje": e["question"], "odgovor": e["answer"], "nivoi": m["difficulty"]["nivoi"],
            "kompetencije": [k["id"] for k in m["kompetencije"]], "komp": komp}


def podaci_grafa(g=None) -> dict:
    g = g if g is not None else ucitaj_graf()
    registruj(g)

    standardi = upit(g, """
        SELECT ?kod ?razred ?jezgro ?opis ?uuid WHERE {
          ?s a lf:Standard ; skos:notation ?kod ; lf:gradeLevel ?razred ;
             lf:coreLinearFunctions ?jezgro ; skos:definition ?opis ; dct:identifier ?uuid .
        } ORDER BY ?kod""")
    veze = upit(g, """
        SELECT ?od ?ka ?tip WHERE {
          { ?a lf:buildsTowards ?b . BIND("buildsTowards" AS ?tip) }
          UNION { ?a dct:isPartOf ?b . BIND("isPartOf" AS ?tip) }
          ?a skos:notation ?od . ?b skos:notation ?ka .
        }""")
    vestine = upit(g, """
        SELECT ?uuid ?opis ?kod WHERE {
          ?lc a lf:LearningComponent ; dct:identifier ?uuid ; rdfs:label ?opis ; lf:supports ?s .
          ?s skos:notation ?kod .
        } ORDER BY ?opis""")
    miskoncepcije = upit(g, """
        SELECT ?opis ?kod ?izvor WHERE {
          ?m a lf:Misconception ; rdfs:label ?opis ; lf:misconceptionOf ?s ; rdfs:comment ?izvor .
          ?s skos:notation ?kod .
        }""")
    situacije = upit(g, """
        SELECT ?rg ?kljuc ?uvod WHERE {
          ?t sab:rgIme ?rg ; sab:situacija ?s . ?s sab:kljuc ?kljuc ; sab:uvod ?uvod .
        } ORDER BY ?kljuc""")

    sit_po_sablonu = defaultdict(list)
    for s in situacije:
        sit_po_sablonu[s["rg"]].append({"kljuc": s["kljuc"], "uvod": s["uvod"]})

    sabloni = []
    for s in procitaj_sablone(g):
        imena = list(s.atributi_kompetencije)
        kombinacije = [dict(zip(imena, v)) for v in
                       itertools.product(*(s.atributi_kompetencije[i]["dozvoljeno"] for i in imena))]
        max_nivo = max(len(a.nivoi) for a in s.atributi_tezine) - 1
        podrazumevano = {i: d["podrazumevano"] for i, d in s.atributi_kompetencije.items()}
        primeri_nivoa = [_primer(s.rg_ime, n, podrazumevano) for n in range(max_nivo + 1)]
        pravila = []
        for p in s.pravila:
            komb = next(k for k in kombinacije if all(k[a] in v for a, v in p["uslovi"].items()))
            pravila.append({
                "iri": p["iri"].split("#")[-1], "vestina": "lc_" + p["id"],
                "uslovi": {a: sorted(v) for a, v in p["uslovi"].items()},
                "primer": _primer(s.rg_ime, 1, komb, seed=2),
            })
        sabloni.append({
            "id": s.rg_ime, "iri": s.iri.split("#")[-1], "opis": s.opis, "standard": s.standard,
            "implementacija": s.implementacija,
            "tezina": [{"ime": a.ime, "opis": a.opis, "obrazlozenje": a.obrazlozenje,
                        "nivoi": [{"indeks": n.indeks, "vrednost": str(n.vrednost), "opis": n.opis} for n in a.nivoi]}
                       for a in s.atributi_tezine],
            "kompetencija": [{"ime": i, "vrednosti": d["dozvoljeno"], "podrazumevano": d["podrazumevano"]}
                             for i, d in s.atributi_kompetencije.items()],
            "pravila": pravila,
            "nekompatibilnosti": [{"opis": n["opis"], "a1": n["atribut1"], "n1": sorted(n["nivoi1"]),
                                   "a2": n["atribut2"], "n2": sorted(n["nivoi2"])} for n in s.nekompatibilnosti],
            "situacije": sit_po_sablonu[s.rg_ime],
            "broj_kombinacija": len(kombinacije),
            "primeri_nivoa": primeri_nivoa,
        })

    nivo = _nivoi_standarda(standardi, veze)
    vest_po_std, mis_po_std = defaultdict(list), defaultdict(list)
    for v in vestine:
        vest_po_std[v["kod"]].append("lc_" + v["uuid"])
    for m in miskoncepcije:
        mis_po_std[m["kod"]].append({"opis": m["opis"], "izvor": m["izvor"]})

    return {
        "standardi": [{"id": s["kod"], "razred": s["razred"], "jezgro": s["jezgro"] in (True, "true"), "opis": s["opis"],
                       "uuid": s["uuid"], "nivo": nivo[s["kod"]], "vestine": vest_po_std[s["kod"]],
                       "miskoncepcije": mis_po_std[s["kod"]],
                       "sabloni": [t["id"] for t in sabloni if t["standard"] == s["kod"]]} for s in standardi],
        "vestine": [{"id": "lc_" + v["uuid"], "uuid": v["uuid"], "opis": v["opis"], "standard": v["kod"]}
                    for v in vestine],
        "sabloni": sabloni,
        "veze": veze,
    }


def html_grafa(podaci: dict, vis_js: str | Path | None = None) -> str:
    """Samostalna HTML stranica (visina = visina prozora ili okvira u kome je prikazana).
    vis_js = putanja do vis-network.min.js (ugrađuje se, radi bez interneta); inače CDN."""
    if vis_js and Path(vis_js).exists():
        skripta = "<script>" + Path(vis_js).read_text(encoding="utf-8") + "</script>"
    else:
        skripta = f'<script src="{VIS_CDN}"></script>'
    return (SABLON_HTML.replace("__VIS__", skripta)
            .replace("__PODACI__", json.dumps(podaci, ensure_ascii=False).replace("</", "<\\/")))


SABLON_HTML = r"""<!DOCTYPE html>
<html lang="sr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Graf kompetencija i šablona: linearne funkcije</title>
__VIS__
<style>
  :root { --tekst:#1f2328; --tiho:#57606a; --ivica:#d0d7de; --pozadina:#f6f8fa; --plava:#1f6feb; --zelena:#1a7f37; --zuta:#d4a72c; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:-apple-system,"Segoe UI",Helvetica,Arial,sans-serif; color:var(--tekst); background:#fff; }
  #wrap { display:flex; height:100vh; min-height:520px; border:1px solid var(--ivica); border-radius:8px; overflow:hidden; }
  #mreza { flex:1; position:relative; min-width:0; }
  #platno { position:absolute; inset:0; }
  #panel { width:420px; border-left:1px solid var(--ivica); padding:16px 18px 40px; overflow-y:auto; background:var(--pozadina); font-size:13px; line-height:1.5; }
  #traka { position:absolute; top:10px; left:10px; right:10px; z-index:5; display:flex; flex-wrap:wrap; gap:8px 14px; align-items:center;
           background:rgba(255,255,255,.94); padding:7px 10px; border:1px solid var(--ivica); border-radius:8px; font-size:12px; }
  #traka label { cursor:pointer; user-select:none; }
  #traka button { font:inherit; padding:2px 10px; border:1px solid var(--ivica); border-radius:6px; background:#fff; cursor:pointer; }
  #traka input[type=search] { font:inherit; padding:2px 8px; border:1px solid var(--ivica); border-radius:6px; width:150px; }
  .leg { display:inline-block; width:11px; height:11px; border-radius:3px; margin-right:4px; vertical-align:-1px; }
  h2 { margin:0 0 2px; font-size:19px; }
  h4 { margin:18px 0 6px; font-size:11.5px; text-transform:uppercase; letter-spacing:.05em; color:var(--tiho); }
  .vrsta { font-size:11px; text-transform:uppercase; letter-spacing:.06em; color:var(--tiho); margin-bottom:2px; }
  .znak { display:inline-block; padding:1px 8px; border-radius:10px; font-size:11px; margin:2px 4px 2px 0; background:#ddf4ff; color:#0969da; }
  .znak.siv { background:#eaeef2; color:var(--tiho); }
  .znak.zelen { background:#dafbe1; color:var(--zelena); }
  .znak.zut { background:#fff8c5; color:#7d4e00; }
  ul { margin:2px 0; padding-left:18px; } li { margin:3px 0; }
  a.cvor { color:#0969da; cursor:pointer; text-decoration:none; font-weight:600; }
  a.cvor:hover { text-decoration:underline; }
  .nap { color:var(--tiho); font-size:12px; }
  .mono { font-family:ui-monospace,Menlo,Consolas,monospace; font-size:11.5px; }
  .kartica { background:#fff; border:1px solid var(--ivica); border-radius:8px; padding:10px 12px; margin:8px 0; }
  .kartica.zelena { border-left:4px solid var(--zelena); }
  table { border-collapse:collapse; width:100%; font-size:12px; margin:4px 0; }
  th, td { border:1px solid var(--ivica); padding:3px 6px; text-align:left; vertical-align:top; }
  th { background:#eaeef2; font-weight:600; }
  td.br { width:28px; text-align:center; color:var(--tiho); }
  details { margin:4px 0; } summary { cursor:pointer; color:#0969da; font-size:12px; }
  pre { white-space:pre-wrap; background:#fff; border:1px solid var(--ivica); border-radius:6px; padding:8px; font-size:12px; margin:4px 0; }
  .odg { font-size:12px; } .odg b { color:var(--zelena); }
  .uslov { font-size:12px; }
  @media (max-width: 760px) { #wrap { flex-direction:column; height:auto; } #mreza { height:60vh; } #panel { width:auto; border-left:0; border-top:1px solid var(--ivica); } }
</style></head>
<body>
<div id="wrap">
  <div id="mreza">
    <div id="platno"></div>
    <div id="traka">
      <span><span class="leg" style="background:#1f6feb"></span>standard (jezgro)</span>
      <span><span class="leg" style="background:#d0d7de"></span>standard (kontekst)</span>
      <span><span class="leg" style="background:#fff8c5;border:1px solid #d4a72c"></span>veština</span>
      <span><span class="leg" style="background:#dafbe1;border:1px solid #1a7f37"></span>šablon</span>
      <label><input type="checkbox" id="pVestine" checked> veštine</label>
      <label><input type="checkbox" id="pSabloni" checked> šabloni</label>
      <input type="search" id="trazi" placeholder="Traži (npr. 8.F.B.4, nagib)">
      <button id="uklopi">Uklopi</button>
    </div>
  </div>
  <div id="panel"></div>
</div>
<script>
const P = __PODACI__;
const std = Object.fromEntries(P.standardi.map(s => [s.id, s]));
const ves = Object.fromEntries(P.vestine.map(v => [v.id, v]));
const sab = Object.fromEntries(P.sabloni.map(t => [t.id, t]));
const pravilaVestine = {};
P.sabloni.forEach(t => t.pravila.forEach(p => (pravilaVestine[p.vestina] ||= []).push({sablon: t.id, ...p})));

const e = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const kratko = (s, n) => s.length > n ? s.slice(0, n - 1) + '…' : s;
const lnk = (id, tekst) => `<a class="cvor" data-id="${e(id)}">${e(tekst ?? id)}</a>`;
const preduslovi = id => P.veze.filter(v => v.tip === 'buildsTowards' && v.ka === id).map(v => v.od);
const sledbenici = id => P.veze.filter(v => v.tip === 'buildsTowards' && v.od === id).map(v => v.ka);
const uslovTekst = u => Object.entries(u).map(([a, v]) => `<span class="mono">${e(a)}</span> = ${v.map(x => `<span class="mono">${e(x)}</span>`).join(' ili ')}`).join(' i ');

// ---------------- Čvorovi i veze ----------------
const BOJE = {
  jezgro: {background:'#1f6feb', border:'#1a5fd0', highlight:{background:'#388bfd', border:'#0d419d'}, hover:{background:'#388bfd', border:'#0d419d'}},
  kontekst: {background:'#d0d7de', border:'#afb8c1', highlight:{background:'#afb8c1', border:'#57606a'}, hover:{background:'#afb8c1', border:'#57606a'}},
  vestina: {background:'#fff8c5', border:'#d4a72c', highlight:{background:'#fff1a8', border:'#9a6700'}, hover:{background:'#fff1a8', border:'#9a6700'}},
  vestinaBez: {background:'#ffebe9', border:'#cf222e', highlight:{background:'#ffcecb', border:'#a40e26'}, hover:{background:'#ffcecb', border:'#a40e26'}},
  sablon: {background:'#dafbe1', border:'#1a7f37', highlight:{background:'#aceebb', border:'#116329'}, hover:{background:'#aceebb', border:'#116329'}},
};
const cvorovi = [], veze = [];
P.standardi.forEach(s => cvorovi.push({
  id: s.id, grupa: 'standard', label: s.id + (s.sabloni.length ? `\n${s.sabloni.length} šabl.` : ''),
  level: s.nivo * 3, shape: 'box', margin: 8, color: s.jezgro ? BOJE.jezgro : BOJE.kontekst,
  font: {color: s.jezgro ? '#fff' : '#1f2328', size: 15, face: 'system-ui', multi: false},
}));
P.vestine.forEach(v => cvorovi.push({
  id: v.id, grupa: 'vestina', label: kratko(v.opis, 34), title: v.opis, level: std[v.standard].nivo * 3 + 1,
  shape: 'box', margin: 6, widthConstraint: {maximum: 180},
  color: pravilaVestine[v.id] ? BOJE.vestina : BOJE.vestinaBez, font: {size: 11, face: 'system-ui'},
}));
P.sabloni.forEach(t => cvorovi.push({
  id: t.id, grupa: 'sablon', label: t.id.replace(/^lf_/, ''), level: std[t.standard].nivo * 3 + 2,
  shape: 'ellipse', color: BOJE.sablon, font: {size: 12, face: 'system-ui', color: '#116329'},
}));
P.veze.forEach((v, i) => veze.push({id: 'v' + i, from: v.od, to: v.ka, grupa: 'preduslov',
  arrows: v.tip === 'buildsTowards' ? 'to' : '', dashes: v.tip === 'isPartOf', width: 1.5,
  color: {color: '#8c959f', highlight: '#0969da', hover: '#0969da', inherit: false}}));
P.vestine.forEach(v => veze.push({id: 'sv_' + v.id, from: v.id, to: v.standard, grupa: 'vestina', width: 1,
  color: {color: '#d4a72c', highlight: '#9a6700', hover: '#9a6700', inherit: false}}));
P.sabloni.forEach(t => {
  veze.push({id: 'st_' + t.id, from: t.id, to: t.standard, grupa: 'sablon', width: 1, dashes: [2, 4],
    color: {color: '#1a7f37', highlight: '#116329', hover: '#116329', inherit: false}});
  [...new Set(t.pravila.map(p => p.vestina))].forEach(lc => veze.push({id: 'tv_' + t.id + lc, from: t.id, to: lc,
    grupa: 'meri', width: 1, arrows: 'to', color: {color: '#4ac26b', highlight: '#116329', hover: '#116329', inherit: false}}));
});
const nodes = new vis.DataSet(cvorovi), edges = new vis.DataSet(veze);
const mreza = new vis.Network(document.getElementById('platno'), {nodes, edges}, {
  layout: {hierarchical: {direction: 'LR', sortMethod: 'directed', levelSeparation: 170, nodeSpacing: 46, shakeTowards: 'roots'}},
  physics: false, interaction: {hover: true, tooltipDelay: 150},
  edges: {smooth: {type: 'cubicBezier', forceDirection: 'horizontal', roundness: .4}, selectionWidth: w => w + 1, hoverWidth: w => w + 1},
});

function vidljivost() {
  const pv = document.getElementById('pVestine').checked, ps = document.getElementById('pSabloni').checked;
  nodes.update(cvorovi.map(c => ({id: c.id, hidden: (c.grupa === 'vestina' && !pv) || (c.grupa === 'sablon' && !ps)})));
  edges.update(veze.map(v => ({id: v.id, hidden: (v.grupa === 'vestina' && !pv) || (v.grupa === 'sablon' && !ps) || (v.grupa === 'meri' && (!pv || !ps))})));
}
document.getElementById('pVestine').onchange = vidljivost;
document.getElementById('pSabloni').onchange = vidljivost;
document.getElementById('uklopi').onclick = () => mreza.fit({animation: true});

// ---------------- Prigušivanje ostatka grafa ----------------
function istakni(id) {
  const susedi = new Set(id ? [id, ...mreza.getConnectedNodes(id)] : []);
  const vezeSusedi = new Set(id ? mreza.getConnectedEdges(id) : []);
  nodes.update(cvorovi.map(c => ({id: c.id, opacity: !id || susedi.has(c.id) ? 1 : .18})));
  edges.update(veze.map(v => ({id: v.id, width: vezeSusedi.has(v.id) ? 2.5 : (v.grupa === 'preduslov' ? 1.5 : 1),
    color: {...v.color, opacity: !id || vezeSusedi.has(v.id) ? 1 : .12}})));
}

// ---------------- Panel ----------------
const panel = document.getElementById('panel');
function prikazPocetni() {
  const pokrivene = P.vestine.filter(v => pravilaVestine[v.id]).length;
  panel.innerHTML = `<div class="vrsta">Graf kompetencija i šablona</div><h2>Linearne funkcije</h2>
    <p>${P.standardi.length} standarda · ${P.veze.filter(v => v.tip === 'buildsTowards').length} veza preduslova ·
       ${P.vestine.length} veština · ${P.sabloni.length} šablona</p>
    <p><span class="znak zelen">${pokrivene} / ${P.vestine.length} veština meri bar jedan šablon</span></p>
    <p class="nap">Kliknite na čvor za detalje: standard (opis, preduslovi, veštine, šabloni, miskoncepcije),
    veštinu (koji šablon je meri i pod kojim uslovom, primer zadatka) ili šablon (atributi težine sa nivoima i obrazloženjem,
    atributi kompetencije, pravila, primeri zadataka po nivou).</p>
    <p class="nap">Plava strelica: preduslov (buildsTowards, Math Coherence Map). Žuta veza: veština podržava standard.
    Zelena strelica: šablon meri veštinu. Zelena isprekidana: šablon pripada standardu.</p>
    <h4>Šabloni</h4><ul>${P.sabloni.map(t => `<li>${lnk(t.id)} <span class="nap">${e(t.standard)}</span></li>`).join('')}</ul>`;
}

function karticaSablona(t, otvoreno) {
  const tez = t.tezina.map(a => `
    <div class="kartica"><b class="mono">${e(a.ime)}</b> · ${e(a.opis)}
      <table><tr><th>nivo</th><th>vrednost</th><th>opis</th></tr>
      ${a.nivoi.map(n => `<tr><td class="br">${n.indeks}</td><td class="mono">${e(n.vrednost)}</td><td>${e(n.opis)}</td></tr>`).join('')}</table>
      <details><summary>Obrazloženje</summary><p class="nap">${e(a.obrazlozenje)}</p></details>
    </div>`).join('');
  const komp = t.kompetencija.map(k => `<li><span class="mono">${e(k.ime)}</span>: ${k.vrednosti.map(v => `<span class="znak siv">${e(v)}</span>`).join('')}</li>`).join('');
  const prav = t.pravila.map(p => `<li class="uslov"><span class="mono">${e(p.iri)}</span>: ako je ${uslovTekst(p.uslovi)} → ${lnk(p.vestina, kratko(ves[p.vestina].opis, 70))}</li>`).join('');
  const nek = t.nekompatibilnosti.length ? `<h4>Nekompatibilni nivoi</h4><ul>${t.nekompatibilnosti.map(n =>
      `<li class="nap"><span class="mono">${e(n.a1)}</span> ∈ {${n.n1}} i <span class="mono">${e(n.a2)}</span> ∈ {${n.n2}}: ${e(n.opis)}</li>`).join('')}</ul>` : '';
  const sit = t.situacije.length ? `<h4>Situacije</h4><ul>${t.situacije.map(s => `<li class="nap">${e(s.uvod)}</li>`).join('')}</ul>` : '';
  const prim = t.primeri_nivoa.map((p, i) => `<details${i === 0 && otvoreno ? ' open' : ''}><summary>Primer, nivo ${i}
      (${Object.entries(p.nivoi).map(([a, n]) => `${a} ${n}`).join(', ')})</summary>
      <pre>${e(p.pitanje)}</pre><div class="odg">Tačan odgovor: <b>${e(p.odgovor)}</b></div></details>`).join('');
  return `<div class="kartica zelena">
    <div class="vrsta">Šablon · ${lnk(t.standard)}</div><h2 style="font-size:16px">${e(t.opis)}</h2>
    <div><span class="znak zelen mono">${e(t.id)}</span><span class="znak siv">modul ${e(t.implementacija)}.py</span>
      <span class="znak siv">${t.pravila.length} pravila</span><span class="znak siv">${t.broj_kombinacija} kombinacija kompetencija</span></div>
    <h4>Težina: atributi i nivoi</h4>${tez}
    <h4>Atributi kompetencije (određuju red Q-matice)</h4><ul>${komp}</ul>
    <h4>Pravila: koja veština se meri</h4><ul>${prav}</ul>${nek}${sit}
    <h4>Primeri zadataka po nivou</h4>
    <p class="nap">Svi atributi težine na istom nivou; atributi kompetencije na podrazumevanim vrednostima
      (${t.kompetencija.map(k => `${k.ime} = ${k.podrazumevano}`).join(', ')}).</p>${prim}
  </div>`;
}

function prikazStandarda(s) {
  const pre = preduslovi(s.id), sl = sledbenici(s.id);
  const vest = s.vestine.map(id => {
    const pr = pravilaVestine[id] || [];
    return `<li>${lnk(id, ves[id].opis)}<br><span class="nap">${pr.length
      ? pr.map(p => `šablon ${lnk(p.sablon, p.sablon.replace(/^lf_/, ''))} ako je ${uslovTekst(p.uslovi)}`).join('<br>')
      : 'nijedan šablon'}</span></li>`; }).join('');
  panel.innerHTML = `<div class="vrsta">Standard</div><h2>${e(s.id)}</h2>
    <div><span class="znak ${s.jezgro ? '' : 'siv'}">${s.jezgro ? 'jezgro linearnih funkcija' : 'kontekst (preduslov ili nastavak)'}</span>
      <span class="znak siv">razred ${e(s.razred)}</span>
      <span class="znak ${s.sabloni.length ? 'zelen' : 'siv'}">${s.sabloni.length} šablona</span></div>
    <p>${e(s.opis)}</p>
    <h4>Preduslovi (${pre.length})</h4>${pre.length ? '<ul>' + pre.map(x => `<li>${lnk(x)}</li>`).join('') + '</ul>' : '<p class="nap">nema u podgrafu</p>'}
    <h4>Sledbenici (${sl.length})</h4>${sl.length ? '<ul>' + sl.map(x => `<li>${lnk(x)}</li>`).join('') + '</ul>' : '<p class="nap">nema u podgrafu</p>'}
    <h4>Veštine (${s.vestine.length})</h4>${s.vestine.length ? '<ul>' + vest + '</ul>' : '<p class="nap">Learning Commons nema veštine za ovaj standard.</p>'}
    ${s.miskoncepcije.length ? `<h4>Miskoncepcije (Eedi, ${s.miskoncepcije.length})</h4><ul>${s.miskoncepcije.map(m => `<li>${e(m.opis)}</li>`).join('')}</ul>` : ''}
    <h4>Šabloni (${s.sabloni.length})</h4>${s.sabloni.map(id => karticaSablona(sab[id], false)).join('') || '<p class="nap">nema</p>'}
    <p class="nap mono">CASE UUID: ${e(s.uuid)}</p>`;
}

function prikazVestine(v) {
  const pr = pravilaVestine[v.id] || [];
  panel.innerHTML = `<div class="vrsta">Veština (learning component)</div><h2 style="font-size:16px">${e(v.opis)}</h2>
    <div><span class="znak zut">podržava ${lnk(v.standard)}</span><span class="znak ${pr.length ? 'zelen' : 'siv'}">${pr.length} pravila</span></div>
    <h4>Koji šablon je meri</h4>
    ${pr.length ? pr.map(p => `<div class="kartica zelena">${lnk(p.sablon)} <span class="nap">(${e(p.iri)})</span>
        <p class="uslov">Zadatak meri ovu veštinu ako je ${uslovTekst(p.uslovi)}.</p>
        <details open><summary>Primer zadatka (nivo 1)</summary><pre>${e(p.primer.pitanje)}</pre>
        <div class="odg">Tačan odgovor: <b>${e(p.primer.odgovor)}</b></div>
        <p class="nap">Zadatak meri ${p.primer.kompetencije.length} veštin${p.primer.kompetencije.length === 1 ? 'u' : 'e'}:
          ${p.primer.kompetencije.map(id => lnk('lc_' + id, kratko(ves['lc_' + id].opis, 50))).join('; ')}</p></details></div>`).join('')
      : '<p class="nap">Nijedan šablon ne meri ovu veštinu.</p>'}
    <p class="nap mono">UUID: ${e(v.uuid)}</p>`;
}

function prikazi(id) {
  if (!id) { istakni(null); prikazPocetni(); return; }
  if (std[id]) prikazStandarda(std[id]);
  else if (ves[id]) prikazVestine(ves[id]);
  else if (sab[id]) panel.innerHTML = karticaSablona(sab[id], true);
  istakni(id);
  panel.scrollTop = 0;
}
function idi(id) {
  const c = cvorovi.find(c => c.id === id);
  if (c && ((c.grupa === 'vestina' && !document.getElementById('pVestine').checked) ||
            (c.grupa === 'sablon' && !document.getElementById('pSabloni').checked))) {
    document.getElementById(c.grupa === 'vestina' ? 'pVestine' : 'pSabloni').checked = true; vidljivost();
  }
  mreza.selectNodes([id]); mreza.focus(id, {scale: 1, animation: true}); prikazi(id);
}
mreza.on('click', p => prikazi(p.nodes[0] || null));
panel.addEventListener('click', ev => { const a = ev.target.closest('a.cvor'); if (a) idi(a.dataset.id); });
document.getElementById('trazi').addEventListener('keydown', ev => {
  if (ev.key !== 'Enter') return;
  const q = ev.target.value.trim().toLowerCase(); if (!q) return;
  const nadjen = cvorovi.find(c => c.id.toLowerCase() === q) ||
    cvorovi.find(c => c.id.toLowerCase().includes(q)) ||
    cvorovi.find(c => (ves[c.id]?.opis || sab[c.id]?.opis || std[c.id]?.opis || '').toLowerCase().includes(q));
  if (nadjen) idi(nadjen.id);
});
prikazPocetni();
mreza.once('afterDrawing', () => mreza.fit());
</script>
</body></html>
"""
