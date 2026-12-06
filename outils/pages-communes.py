"""Pages statiques « Les finances de [commune] », lisibles par les moteurs de recherche et les IA.

Usage : python3 outils/pages-communes.py tous   (toutes les communes de 200 à 3 499 habitants)
       python3 outils/pages-communes.py 34 [30 11 ...]   ou   --seule INSEE
Écrit communes/<slug>-<insee>.html, communes/<departement>.html, communes/communes.css
et sitemap-communes.xml. Pas de score de fragilité sur ces pages (décision du 2026-12-02).
"""
import base64, html, json, re, sys, unicodedata, zlib
from pathlib import Path
import numpy as np
NBSP = "\u00a0"

R = Path(__file__).resolve().parent.parent
BASE = "https://www.commentseportentlesfinancesdemapetitecommune.com/"
ARGS = sys.argv[1:]
SEULE = ARGS[ARGS.index("--seule") + 1] if "--seule" in ARGS else None
DEPS_DEMANDES = [a for a in ARGS if a != "--seule" and a != SEULE] or ["34"]
P = json.loads((R / "observer-data.json").read_text())
C = json.loads((R / "carte-departements.json").read_text())
inf = lambda b: zlib.decompress(base64.b64decode(b))
communes = json.loads(inf(P["communes_z"])); N = len(communes); ANS = P["annees"]; NY = len(ANS); A = ANS[-1]
EPCI = {i: n for i, (s, n) in enumerate(P["epci"])}
if "tous" in DEPS_DEMANDES: DEPS_DEMANDES = sorted({x["c"][:2] for x in communes})

# --- séries (même décodage qu'observer.html)
S = P["series"]; buf = inf(S["z"]); ex = json.loads(inf(S["ex_z"]))
a16 = np.frombuffer(buf, dtype=np.int16, count=S["n16"]); a8 = np.frombuffer(buf, dtype=np.uint8, offset=S["n16"] * 2)
SER = {}
for j, m in enumerate(S["names"]):
    q, sc = S["q"][j], S["scales"][j]
    if q["b"] == 16: v = a16[q["o"]:q["o"] + N * NY].astype(float); v[v == -32768] = np.nan; a = v / sc
    else: v = a8[q["o"]:q["o"] + N * NY].astype(float); a = np.where(v == 255, np.nan, (q["lo"] + v * q["st"]) / sc)
    SER[m] = a
for j, k, v in ex: SER[S["names"][j]][k] = v / S["scales"][j]
SER = {m: a.reshape(N, NY) for m, a in SER.items()}
B = P["budget"]; BF = B["fields"]; BY = B["years"]
BUD = np.frombuffer(inf(B["z"]), dtype=np.int16).reshape(N, len(BY), len(BF)).astype(float); BUD[BUD == -32768] = np.nan
strate = np.array([c["s"] for c in communes])

def med(m, s, an=A):
    """Moyenne simple des communes de la strate (France), année an : séries historiques ou postes d'Anatomie.
    Choix de Nathan (2026-12-02) : la moyenne plutôt que la moyenne. La capacité de désendettement
    exclut les communes où elle n'est pas calculable (valeur 99 et plus)."""
    k = ANS.index(an)
    if m in SER: a = SER[m][strate == s, k]
    else: a = BUD[strate == s, BY.index(an), BF.index(m)]
    a = a[~np.isnan(a)]
    if m == "cap": a = a[(a >= 0) & (a < 99)]
    return float(a.mean()) if a.size else None

MED = {}
def medc(m, s, an=A):
    k = (m, s, an)
    if k not in MED: MED[k] = med(m, s, an)
    return MED[k]

# --- mise en forme
NB = lambda x: "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{round(x):,}".replace(",", " ").replace("-", "−")
def eur(x): return "—" if x is None or np.isnan(x) else NB(x) + " €"
def pc(x, d=1): return "—" if x is None or np.isnan(x) else f"{x:.{d}f}".replace(".", ",").replace("-", "−") + " %"
def ans(x): return "—" if x is None or np.isnan(x) else f"{x:.1f}".replace(".", ",") + " ans"
e = lambda s: html.escape(str(s), quote=True)
def slug(s): s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower(); return re.sub(r"[^a-z0-9]+", "-", s).strip("-")
def de(n):
    if n.startswith("Le "): return "du " + n[3:]
    if n.startswith("Les "): return "des " + n[4:]
    if re.match(r"L['’]", n): return "de " + n
    return ("d'" if re.match(r"[AEIOUYHÀÂÉÈÊËÎÏÔÖÙÛÜŒÆ]", n, re.I) else "de ") + n
ART_DEP = {'Ain': "l'", 'Aisne': "l'", 'Allier': "l'", 'Alpes-Maritimes': 'les ', 'Alpes-de-Haute-Provence': 'les ', 'Ardennes': 'les ', 'Ardèche': "l'", 'Ariège': "l'", 'Aube': "l'", 'Aude': "l'", 'Aveyron': "l'", 'Bas-Rhin': 'le ', 'Bouches-du-Rhône': 'les ', 'Calvados': 'le ', 'Cantal': 'le ', 'Charente': 'la ', 'Charente-Maritime': 'la ', 'Cher': 'le ', 'Corrèze': 'la ', 'Corse-du-Sud': 'la ', 'Creuse': 'la ', "Côte-d'Or": 'la ', "Côtes-d'Armor": 'les ', 'Deux-Sèvres': 'les ', 'Dordogne': 'la ', 'Doubs': 'le ', 'Drôme': 'la ', 'Essonne': "l'", 'Eure': "l'", 'Eure-et-Loir': "l'", 'Finistère': 'le ', 'Gard': 'le ', 'Gers': 'le ', 'Gironde': 'la ', 'Haut-Rhin': 'le ', 'Haute-Corse': 'la ', 'Haute-Garonne': 'la ', 'Haute-Loire': 'la ', 'Haute-Marne': 'la ', 'Haute-Savoie': 'la ', 'Haute-Saône': 'la ', 'Haute-Vienne': 'la ', 'Hautes-Alpes': 'les ', 'Hautes-Pyrénées': 'les ', 'Hauts-de-Seine': 'les ', 'Hérault': "l'", 'Ille-et-Vilaine': "l'", 'Indre': "l'", 'Indre-et-Loire': "l'", 'Isère': "l'", 'Jura': 'le ', 'Landes': 'les ', 'Loir-et-Cher': 'le ', 'Loire': 'la ', 'Loire-Atlantique': 'la ', 'Loiret': 'le ', 'Lot': 'le ', 'Lot-et-Garonne': 'le ', 'Lozère': 'la ', 'Maine-et-Loire': 'le ', 'Manche': 'la ', 'Marne': 'la ', 'Mayenne': 'la ', 'Meurthe-et-Moselle': 'la ', 'Meuse': 'la ', 'Morbihan': 'le ', 'Moselle': 'la ', 'Nièvre': 'la ', 'Nord': 'le ', 'Oise': "l'", 'Orne': "l'", 'Pas-de-Calais': 'le ', 'Puy-de-Dôme': 'le ', 'Pyrénées-Atlantiques': 'les ', 'Pyrénées-Orientales': 'les ', 'Rhône': 'le ', 'Sarthe': 'la ', 'Savoie': 'la ', 'Saône-et-Loire': 'la ', 'Seine-Maritime': 'la ', 'Seine-et-Marne': 'la ', 'Somme': 'la ', 'Tarn': 'le ', 'Tarn-et-Garonne': 'le ', 'Territoire de Belfort': 'le ', "Val-d'Oise": 'le ', 'Val-de-Marne': 'le ', 'Var': 'le ', 'Vaucluse': 'le ', 'Vendée': 'la ', 'Vienne': 'la ', 'Vosges': 'les ', 'Yonne': "l'", 'Yvelines': 'les '}
def dep_le(d):
    """« l'Hérault », « le Gard », « les Pyrénées-Orientales »."""
    return ART_DEP.get(d, "") + d
def dep_de(d):
    """« de l'Hérault », « du Gard », « des Pyrénées-Orientales »."""
    a = ART_DEP.get(d)
    return {"le ": "du ", "les ": "des "}.get(a, "de " + (a or "")) + d
def compare(v, m, mode):
    if v is None or m is None or np.isnan(v): return ""
    if mode == "pt":
        d = v - m
        if abs(d) < .5: return "proche de la moyenne"
        return (f"{abs(d):.1f}".replace(".", ",") + f" point{'s' if abs(d) >= 2 else ''} " + ("au-dessus" if d > 0 else "au-dessous") + " de la moyenne")
    if m <= 0 or v < 0: return "au-dessus de la moyenne" if v > m else "au-dessous de la moyenne"
    r = v / m - 1
    if abs(r) < .05: return "proche de la moyenne"
    return ("au-dessus" if r > 0 else "au-dessous") + " de la moyenne (" + ("+" if r > 0 else "−") + f"{abs(r) * 100:.0f}" + NBSP + "%)"

IND = [  # clé, titre, format, phrase sur l'unité
    ("teb", "Taux d'épargne brute", lambda v: pc(v), "part des recettes de fonctionnement qui reste après les dépenses courantes"),
    ("cafn", "Épargne nette par habitant", eur, "épargne brute moins le remboursement du capital de la dette"),
    ("dh", "Dette par habitant", eur, "encours de la dette au 31 décembre"),
    ("cap", "Capacité de désendettement", ans, "années d'épargne brute pour rembourser toute la dette"),
    ("eq", "Dépenses d'équipement par habitant", eur, "travaux, achats de matériel, subventions d'équipement versées"),
    ("fit", "Impôts et taxes par habitant", eur, "impôts locaux, fiscalité reversée et autres taxes"),
]
ANAT_R = [("il", "Impôts locaux"), ("ia", "Fiscalité reversée et autres impôts"), ("ce", "Dotation globale de fonctionnement"), ("sr", "Autres dotations et participations"), ("vb", "Produits des services et du domaine"), ("ra", "Autres produits")]
ANAT_D = [("pe", "Personnel"), ("ac", "Achats et charges externes"), ("di", "Contingents et subventions versées"), ("cf", "Charges financières (intérêts)"), ("da", "Autres charges")]

def courbe(i, m, titre, fmt):
    """Petite courbe 2018-2025 : la commune et la moyenne de sa strate."""
    v = SER[m][i]; md = [medc(m, strate[i], an) for an in ANS]
    pts = [(k, x) for k, x in enumerate(v) if not np.isnan(x)]; pm = [(k, x) for k, x in enumerate(md) if x is not None]
    if len(pts) < 2: return ""
    tous = [x for _, x in pts + pm]; lo, hi = min(0, min(tous)), max(tous) * 1.1 or 1
    W, H, L, B, T = 560, 190, 44, 160, 14
    X = lambda k: L + k * (W - L - 16) / (NY - 1); Y = lambda x: B - (x - lo) / (hi - lo) * (B - T)
    ligne = lambda p: " ".join(f"{'M' if j == 0 else 'L'}{X(k):.1f} {Y(x):.1f}" for j, (k, x) in enumerate(p))
    s = f'<svg class="cm-courbe" viewBox="0 0 {W} {H + 10}" role="img" aria-label="{e(titre)} de 2018 à {A}, comparé à la moyenne des communes de même taille">'
    for t in (lo, (lo + hi) / 2, hi):
        s += f'<line x1="{L}" x2="{W - 10}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" style="stroke:var(--cm-grille,#E4DDCF)"/><text x="{L - 6}" y="{Y(t) + 4:.1f}" text-anchor="end">{e(fmt(t))}</text>'
    for k, an in enumerate(ANS): s += f'<text x="{X(k):.1f}" y="{B + 20}" text-anchor="middle">{an}</text>'
    s += f'<path d="{ligne(pm)}" fill="none" stroke="#D77D68" stroke-width="2.5" stroke-dasharray="6 5"/>'
    s += f'<path class="cm-trait" pathLength="1" d="{ligne(pts)}" fill="none" style="stroke:var(--cm-ligne,#172E3A)" stroke-width="3.2" stroke-linejoin="round"/>'
    k, x = pts[-1]; s += f'<circle cx="{X(k):.1f}" cy="{Y(x):.1f}" r="5" fill="#E9B65C" style="stroke:var(--cm-ligne,#172E3A)" stroke-width="2"/></svg>'
    return s

def page(i, voisins):
    c = communes[i]; n = c["n"]; dep = P["deps"][c["d"]]; s = c["s"]; ep = EPCI.get(c.get("e"))
    k = ANS.index(A); v = {m: SER[m][i, k] for m, *_ in IND}; md = {m: medc(m, s) for m, *_ in IND}
    cap_ok = not np.isnan(v["cap"]) and not (not np.isnan(v["teb"]) and v["teb"] <= 0) and v["cap"] < 99
    pop = c["p"]; st = re.sub(r"(\d) (\d)", "\\1" + NBSP + "\\2", P["strates"][str(s)].replace("hab.", "habitants")); url = f"{BASE}communes/{slug(n)}-{c['c']}.html"
    # phrases factuelles
    ph = []
    if not np.isnan(v["teb"]): ph.append(f"En {A}, {n} a dégagé une épargne brute égale à {pc(v['teb'])} de ses recettes de fonctionnement, pour une moyenne de {pc(md['teb'])} parmi les communes de {st}.")
    if not np.isnan(v["dh"]): ph.append(f"Sa dette s'élève à {eur(v['dh'])} par habitant fin {A} (moyenne : {eur(md['dh'])}).")
    if not np.isnan(v["eq"]): ph.append(f"Elle a consacré {eur(v['eq'])} par habitant à l'équipement dans l'année (moyenne : {eur(md['eq'])}).")
    t0 = SER["teb"][i, 0]
    if not np.isnan(t0) and not np.isnan(v["teb"]): ph.append(f"En 2018, son taux d'épargne brute était de {pc(t0)}.")
    titre = f"Finances {de(n)} ({dep}) : épargne, dette, impôts {ANS[0]}-{A}"
    desc = f"Les comptes {de(n)} ({dep}, {NB(pop)} habitants) de {ANS[0]} à {A} : épargne, dette, investissement et impôts par habitant, comparés aux communes de même taille."
    capt = (lambda f: (lambda x: f(x) if cap_ok else "non calculable"))
    IND2 = [(m, t, capt(f) if m == "cap" else f, (u if (m != "cap" or cap_ok) else "épargne brute nulle ou négative : la dette ne peut pas être remboursée sur l'épargne")) for m, t, f, u in IND]
    tuiles = "".join(f'<div class="cm-t" style="--i:{j}"><span>{e(t)}</span><b>{e(f(v[m]))}</b><small>moyenne : {e(dict((x[0], x[2]) for x in IND)[m](md[m]))}</small><em>{e("" if (m == "cap" and not cap_ok) else compare(v[m], md[m], "pt" if m == "teb" else "rel"))}</em><i>{e(u)}</i></div>' for j, (m, t, f, u) in enumerate(IND2))
    def lignes(lst):
        out = ""
        for m, t in lst:
            x = BUD[i, BY.index(A), BF.index(m)]; mm = medc(m, s)
            out += f'<tr><td>{e(t)}</td><td class="n">{eur(x)}</td><td class="n">{eur(mm)}</td></tr>'
        return out
    faq = [
        (f"Quelle est la dette {de(n)} ?", f"Fin {A}, la dette {de(n)} représente {eur(v['dh'])} par habitant. La moyenne des communes de {st} est de {eur(md['dh'])}." + (f" Au rythme de son épargne, la commune la rembourserait en {ans(v['cap'])}." if cap_ok else " Son épargne brute étant nulle ou négative en " + str(A) + ", sa capacité de désendettement ne peut pas être calculée.")),
        (f"Quel est le taux d'épargne brute {de(n)} en {A} ?", f"{pc(v['teb'])} des recettes de fonctionnement, contre une moyenne de {pc(md['teb'])} pour les communes de {st}."),
        (f"Combien {n} investit-elle ?", f"{eur(v['eq'])} par habitant de dépenses d'équipement en {A}, pour une moyenne de {eur(md['eq'])}."),
        ("D'où viennent ces chiffres ?", f"Des comptes individuels des communes publiés par la DGFiP (budget principal), exercices {ANS[0]} à {A}, traités par Ma Petite Commune. Les moyennes portent sur les communes de France métropolitaine de la même strate de population."),
    ]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Accueil", "item": BASE}, {"@type": "ListItem", "position": 2, "name": f"Communes · {dep}", "item": f"{BASE}communes/{slug(dep)}.html"}, {"@type": "ListItem", "position": 3, "name": n, "item": url}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in faq]}]}
    vois = "".join(f'<li><a href="communes/{slug(communes[j]["n"])}-{communes[j]["c"]}.html">{e(communes[j]["n"])}</a></li>' for j in voisins[:24])
    corps = f'''<article class="art dk cm">
  <header class="dk-hero"><div class="dk-hero-t"><p class="crumb"><a href="index.html">Accueil</a> · <a href="communes/">Communes</a> · <a href="communes/{slug(dep)}.html">{e(dep)}</a></p><h1>Les finances <em>{e(de(n))}</em></h1><p class="chapo">{e(dep)} · {NB(pop)} habitants{(" · " + e(ep)) if ep else ""}. Comptes {ANS[0]} à {A}, comparés aux communes de {e(st)}.</p><div class="cm-btns cm-btns-h"><a class="cm-btn p" href="observer.html#fiche-{c['c']}">Voir la fiche A4</a><a class="cm-btn" href="observer.html#commune-{c['c']}">Explorer dans Observer</a><a class="cm-btn" href="index.html#atelier">Télécharger ses graphiques</a></div><div class="meta"><span>Données : DGFiP, exercice {A}</span></div></div>
  <div class="dk-ill"><svg viewBox="0 0 340 220" aria-hidden="true"><path d="M0 206c56-16 112-16 170-6s114 10 170-4v24H0z" fill="#78A995" opacity=".45"/><g class="a-p" style="--k:0"><rect x="96" y="96" width="148" height="104" fill="#F5F1E8"/><path d="M84 100l86-50 86 50z" fill="#D77D68"/><rect x="158" y="64" width="24" height="20" rx="10" fill="#F5F1E8"/><circle cx="170" cy="74" r="5.5" fill="#172E3A"/><rect x="112" y="116" width="20" height="28" rx="10" fill="#172E3A" opacity=".85"/><rect x="208" y="116" width="20" height="28" rx="10" fill="#172E3A" opacity=".85"/><rect x="155" y="146" width="30" height="54" rx="15" fill="#172E3A"/><line x1="170" y1="50" x2="170" y2="22" stroke="#F5F1E8" stroke-width="3"/><rect x="171" y="22" width="8" height="14" fill="#3E7CB1"/><rect x="179" y="22" width="8" height="14" fill="#F5F1E8"/><rect x="187" y="22" width="8" height="14" fill="#C2412D"/></g><g class="a-p" style="--k:2"><rect x="262" y="150" width="14" height="50" rx="2" fill="#E9B65C"/><rect x="282" y="128" width="14" height="72" rx="2" fill="#78A995"/><rect x="302" y="104" width="14" height="96" rx="2" fill="#3E7CB1"/></g></svg></div></header>
  <nav class="dk-toc" aria-label="Sommaire"><b>Sommaire</b><a href="communes/{slug(n)}-{c['c']}.html#chiffres-cles" style="--i:0">Les chiffres clés</a><a href="communes/{slug(n)}-{c['c']}.html#evolution" style="--i:1">L'évolution</a><a href="communes/{slug(n)}-{c['c']}.html#budget" style="--i:2">Le budget poste par poste</a><a href="communes/{slug(n)}-{c['c']}.html#questions" style="--i:3">Questions fréquentes</a>{f'<a href="communes/{slug(n)}-{c["c"]}.html#voisines" style="--i:4">Communes voisines</a>' if vois else ""}</nav>
  <div class="dk-corps">
<p class="cm-intro">{" ".join(e(x) for x in ph)}</p>

<h2 id="chiffres-cles">Les chiffres clés {A}</h2>
<div class="cm-tuiles">{tuiles}</div>

<h2 id="evolution">L'évolution depuis {ANS[0]}</h2>
<div class="cm-deux"><figure><figcaption>Taux d'épargne brute</figcaption>{courbe(i, "teb", "Taux d'épargne brute", lambda x: f"{x:.0f} %")}</figure><figure><figcaption>Dette par habitant</figcaption>{courbe(i, "dh", "Dette par habitant", lambda x: f"{round(x)} €")}</figure></div>
<p class="cm-leg"><span class="a"></span>{e(n)} <span class="b"></span>moyenne des communes de {e(st)}</p>

<h2 id="budget">Le budget de fonctionnement {A}, poste par poste</h2>
<p>En euros par habitant, au sens de la rubrique « Anatomie d'un budget » d'Observer.</p>
<div class="cm-deux"><div class="scroll"><table class="t"><thead><tr><th>Recettes</th><th class="n">{e(n)}</th><th class="n">Moyenne</th></tr></thead><tbody>{lignes(ANAT_R)}</tbody></table></div>
<div class="scroll"><table class="t"><thead><tr><th>Dépenses</th><th class="n">{e(n)}</th><th class="n">Moyenne</th></tr></thead><tbody>{lignes(ANAT_D)}</tbody></table></div></div>

<h2 id="questions">Questions fréquentes</h2>
{"".join(f'<details class="cm-q"><summary>{e(q)}</summary><p>{e(r)}</p></details>' for q, r in faq)}

<aside class="box comprendre"><span class="lab">Aller plus loin</span><h3>Un regard sur les comptes {e(de(n))}</h3><p>Pendant la phase de test, Ma Petite Commune réalise gratuitement le diagnostic financier, le plan de financement et la présentation en conseil des communes qui acceptent de donner leur avis. <a href="offre.html">Participer</a> · <a href="autre-chose.html">Nous écrire</a></p></aside>

{f'<h2 id="voisines">Les autres communes de l’intercommunalité</h2><p>{e(ep or "")}</p><ul class="cm-vois">{vois}</ul>' if vois else ""}

<p class="cm-src">Source : DGFiP, comptes individuels des communes, budget principal, exercices {ANS[0]} à {A} ; traitements Ma Petite Commune. Moyenne : moyenne simple des communes de France métropolitaine de la même strate de population. <a href="methodologie.html">Méthodologie</a>.</p>
  </div>
</article>'''
    return n, titre, desc, url, corps, ld

def assembler(titre, desc, url, corps, ld=None):
    gabarit = (R / "methodologie.html").read_text()
    tete, reste = gabarit.split('<article class="art dk">', 1)
    pied = reste[reste.index("</article>") + len("</article>"):]
    tete = re.sub(r"<title>[^<]*</title>", f"<title>{e(titre)} · Ma Petite Commune</title>", tete)
    tete = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(desc)}">', tete)
    tete = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', tete)
    tete = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + e(titre), tete)
    tete = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + e(desc), tete)
    tete = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + url, tete)
    tete = tete.replace('<meta charset="utf-8">', '<meta charset="utf-8"><base href="../">', 1)
    tete = tete.replace('<link rel="stylesheet" href="mpc-doc.css">', '<link rel="stylesheet" href="mpc-doc.css"><link rel="stylesheet" href="communes/communes.css">', 1)
    if ld: tete = tete.replace("</head>", '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c") + "</script></head>", 1)
    return tete + corps + pied

out = R / "communes"; out.mkdir(exist_ok=True)
LISTE = json.loads((out / "liste.json").read_text()) if (out / "liste.json").exists() else {"deps": {}, "communes": []}
sm = []
for d in DEPS_DEMANDES:
    idx = [i for i, c in enumerate(communes) if c["c"].startswith(d) and c["s"] in (2, 3, 4)]
    if not idx: continue
    dep = P["deps"][communes[idx[0]]["d"]]
    par_epci = {}
    for i in idx: par_epci.setdefault(communes[i].get("e"), []).append(i)
    for i in idx:
        if SEULE and communes[i]["c"] != SEULE: continue
        vois = sorted([j for j in par_epci[communes[i].get("e")] if j != i], key=lambda j: communes[j]["n"])
        n, titre, desc, url, corps, ld = page(i, vois)
        (out / f"{slug(n)}-{communes[i]['c']}.html").write_text(assembler(titre, desc, url, corps, ld)); sm.append(url)
    if SEULE: continue
    # page du département
    liste = "".join(f'<li><a href="communes/{slug(communes[i]["n"])}-{communes[i]["c"]}.html">{e(communes[i]["n"])}</a> <small>{NB(communes[i]["p"])} hab.</small></li>' for i in sorted(idx, key=lambda i: slug(communes[i]["n"])))
    urld = f"{BASE}communes/{slug(dep)}.html"
    corps = f'''<article class="art dk cm cm-plein"><header class="dk-hero"><div class="dk-hero-t"><p class="crumb"><a href="index.html">Accueil</a> · <a href="communes/">Communes</a> · {e(dep)}</p><h1>Les finances des communes <em>{e(dep_de(dep))}</em></h1><p class="chapo">{len(idx)} communes de 200 à 3 499 habitants dans {e(dep_le(dep))}&#8239;: leurs comptes {ANS[0]} à {A}, commune par commune.</p></div></header><div class="dk-corps"><ul class="cm-liste">{liste}</ul><p class="cm-src">Source : DGFiP, comptes individuels des communes ; traitements Ma Petite Commune.</p></div></article>'''
    (out / f"{slug(dep)}.html").write_text(assembler(f"Finances des communes de moins de 3 500 habitants · {dep}", f"Les comptes des {len(idx)} communes de 200 à 3 499 habitants {dep_de(dep)}, de {ANS[0]} à {A}, comparés aux communes de même taille.", urld, corps)); sm.append(urld)
    print(dep, len(idx), "pages")
    LISTE["deps"][d] = {"nom": dep, "f": f"{slug(dep)}.html", "n": len(idx)}
    LISTE["communes"] = [x for x in LISTE["communes"] if not x["c"].startswith(d)] + [{"c": communes[i]["c"], "n": communes[i]["n"], "f": f"{slug(communes[i]['n'])}-{communes[i]['c']}.html", "d": d} for i in idx]
if not SEULE:
    # liste de toutes les pages publiées (tous départements, pas seulement ceux de ce lancement)
    LISTE["communes"].sort(key=lambda x: slug(x["n"]))
    (out / "liste.json").write_text(json.dumps(LISTE, ensure_ascii=False, separators=(",", ":")))
    deps = sorted(LISTE["deps"].items())
    nb = sum(v["n"] for _, v in deps)
    blocs = "".join(f'<li><a href="communes/{v["f"]}"><b>{e(v["nom"])}</b> <small>{k} · {v["n"]} communes</small></a></li>' for k, v in deps)
    urli = f"{BASE}communes/"
    corps = f'''<article class="art dk cm cm-plein"><header class="dk-hero"><div class="dk-hero-t"><p class="crumb"><a href="index.html">Accueil</a> · Communes</p><h1>Une page pour <em>chaque commune</em></h1><p class="chapo">Les comptes de {nb} communes de 200 à 3 499 habitants, de {ANS[0]} à {A}, comparés à la moyenne des communes de même taille. Choisissez un département.</p></div></header><div class="dk-corps"><h2>Départements couverts</h2><ul class="cm-deps">{blocs}</ul>{"" if len(deps) >= 94 else '<p>Votre commune n\'y est pas encore ? Ses comptes sont déjà dans <a href="observer.html">Observer</a>, pour toutes les communes de France de cette taille.</p>'}<p class="cm-src">Source : DGFiP, comptes individuels des communes ; traitements Ma Petite Commune.</p></div></article>'''
    (out / "index.html").write_text(assembler("Les finances de chaque petite commune, département par département", f"Une page par commune de 200 à 3 499 habitants : comptes {ANS[0]} à {A}, épargne, dette, investissement, comparés à la moyenne des communes de même taille.", urli, corps))
    urls = [urli] + [f"{BASE}communes/{v['f']}" for _, v in deps] + [f"{BASE}communes/{x['f']}" for x in LISTE["communes"]]
    (R / "sitemap-communes.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n")
