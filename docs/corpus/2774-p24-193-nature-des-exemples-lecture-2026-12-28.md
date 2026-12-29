# #2774 — la nature des 1 400 exemples : première lecture (P24-193)

**Date :** 2026-12-28 · **Lane :** po-2024 · **Ref :** #2774, § 3 et § 4 (grain P24-193)

Le fichier livré est [`2774-nature-des-exemples.csv`](2774-nature-des-exemples.csv) : une ligne par exemple français de la taxonomie des sophismes, avec sa `nature` — `argument`, `manoeuvre`, `forme` ou `constat` — et son `doute`, `oui` ou `non`. Ce que veut dire chaque colonne est dans l'énoncé. Ce que dit cette fiche, c'est comment les 1 400 lignes ont été lues, ce que valent les comptes qu'on en tire, et où un second lecteur doit s'attendre à ne pas être d'accord.

## 1. Le fichier et sa portée

| Quoi | Valeur |
|---|---|
| Source lue | `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv`, blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d` (`6cbbc57d`) ; colonnes `text_fr`, `desc_fr`, `example_fr` |
| Sélection | les nœuds dont la `Family` est celle d'un nœud de profondeur 1 et dont `example_fr` n'est pas vide — la règle du script de l'énoncé : **1 400** nœuds (mesuré) |
| Fichier livré | blob `bc2fcf7d734d6daf093d31f18a0cbd14ee79f4a7` ; 23 615 octets, fins de ligne LF, sans BOM ; en-tête `PK,nature,doute`, `PK` croissant |
| Non lu | un exemple hors des sept familles : la racine (`PK` 0) ; les sept autres langues |

**Une nature est un jugement de lecture ; un compte est la mesure de ces jugements.** « 696 `argument` » veut dire : 696 exemples qu'un lecteur a classés ainsi. Cela ne veut pas dire que 696 exemples contiennent un argument au sens où un autre lecteur l'entendrait. Mesurer cet accord est l'objet de la seconde lecture (P23-114) et de l'arbitrage (A01-15) ; tant qu'il n'est pas mesuré, **aucun taux d'exemples sans argument n'est établi**.

**Lecture à l'aveugle, un seul lecteur, une seule langue.** Ni les réponses du modèle du 25/12 ni la seconde liste n'ont été ouvertes. Les cinq exemples que cite la grille de l'énoncé (1123, 462, 230, 1036, 588) étaient connus par l'énoncé ; ils sont classés comme la grille les donne. C'est une concordance, pas un témoin indépendant.

**`constat` ne veut pas dire « hors taxonomie ».** Chaque exemple illustre le nœud où il se trouve, biais ou procédé compris. La question posée était celle de la grille — y a-t-il une thèse et une raison ? — et non : y a-t-il un sophisme ?

## 2. Comment j'ai lu

La grille de l'énoncé se lit de haut en bas et l'on prend la **première** ligne qui convient ; en cas d'hésitation, on garde ce choix et l'on écrit `doute = oui`. Quatre conventions ont été prises dans les premiers lots ; la calibration décrite plus bas les a réappliquées aux verdicts qui s'en étaient écartés. **Ce sont les premiers endroits à regarder si l'accord entre les deux lectures est faible** : un désaccord qui les longe porte sur la convention, pas sur l'exemple.

1. **`argument` : une thèse et une raison qui ne la soutient pas**, écrites ou seulement suggérées par le texte ou par la définition du nœud. Un texte qui est aussi une attaque reste `argument` quand il porte cette structure — 168 : « Ah, donc selon vous, nous devrions passer toutes nos journées à fouiller dans les poubelles pour trier les déchets ? Ce n’est pas une vie ! ».
2. **`manoeuvre` : le texte agit sur quelqu'un sans porter cette structure** — pression, flatterie, insinuation, question piégée, refus, diversion. Le motif d'un refus ne fait pas un argument quand il tient — 985 : « Je ne débattrai pas avec ce parti d’extrême droite, car ce serait lui offrir une tribune indue. » → `manoeuvre`.
3. **`forme` : l'effet vient des mots** — figure, jeu de mots, ambiguïté, jargon, euphémisme, redéfinition. L'exemple de la grille : 230, « Le général est arrivé à pied par la Chine. ».
4. **`constat` : tout le reste** — définition, doctrine ou prescription posée sans raison, récit, et l'observation que quelqu'un fait de son propre biais, de son sentiment ou de son geste, **même quand il en donne la raison** — 1117 : « Je travaille dur parce que j’aime mon travail, pas à cause du bonus que je pourrais recevoir. ».

**Le doute** marque l'endroit où un autre lecteur attentif peut défendre une autre nature :

- thèse ou raison seulement suggérée — 959 : « Tous les cygnes sont blancs. » → `argument`, doute ;
- raison donnée qui est le biais lui-même — 1148 : « J’apprécie davantage mon diplôme parce que j’ai dû travailler dur pour l’obtenir. » → `constat`, doute ; 1066 : « Je préfère voter pour ce parti politique, car son nom et ses idées me sont familiers. » → `argument`, doute. Les deux se ressemblent ; la ligne entre eux est la plus fragile du fichier ;
- refus ou diversion qui porte un motif — 985, 432 ;
- insinuation ou étiquette dont la conclusion n'est pas dite — 1378 : « Ces idées sur l’égalité des revenus ? Elles ne peuvent venir que de gens qui n’ont jamais eu à travailler dur dans leur vie. » → `manoeuvre`, doute.

### Les passages après le premier jet

La lecture s'est faite en quatorze lots de cent, dans l'ordre des `PK`. Deux passages ont suivi, tous deux sans ouvrir les réponses du modèle ni la seconde liste.

- **Calibration de la règle.** 20 natures ont changé (9 `manoeuvre` → `argument`, 6 `argument` → `constat`, 4 `argument` → `manoeuvre`, 1 `constat` → `argument`) et 24 verdicts n'ont vu que leur doute bouger. La moitié de ces 44 verdicts (22) se trouvent dans les deux derniers lots — fin de la famille Cheating, famille Obstruction —, où l'hésitation venait de l'ordre des lignes de la grille et non des exemples.
- **Passe de cohérence mécanique**, sur le fichier fini. Trois sondes : tout `manoeuvre`, `constat` ou `forme` dont le texte porte un connecteur de raison (`car`, `parce que`, `puisque`, `en effet`, `étant donné`, `en raison`, `grâce à`, `à cause de`, `sous prétexte`, `du fait`, `au nom de`, `sachant que`, `de sorte que`, `si bien que`, `comme si`) ; tout `argument` de 80 signes au plus sans connective ; les nœuds dont l'acte même est une esquive ou un refus. Résultat : **16 doutes posés, aucune nature changée** — 316, 432, 490, 721, 738, 753, 845, 934, 940, 941, 959, 985, 1051, 1074, 1182, 1315.
- **Doublons.** Un même texte placé sous deux ou trois nœuds a la même nature et le même doute partout ; un seul `oui` dans le groupe vaut pour tous (9 exemplaires).

## 3. Les chiffres

Comptes **mesurés** sur le fichier livré ; parts **dérivées** (rapport de deux comptes). La commande qui refait les uns et les autres est au § 6. Les noms de familles sont ceux de la colonne `Family` ; l'énoncé appelle Cheating « Tricherie ».

| Nature | Exemples | dont `doute = oui` |
|---|---:|---:|
| `argument` | 696 | 114 |
| `manoeuvre` | 250 | 58 |
| `forme` | 149 | 20 |
| `constat` | 305 | 75 |
| **Total** | **1 400** | **267** |

| Famille | n | `argument` | `manoeuvre` | `forme` | `constat` | doute | part d'`argument` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Insufficiency | 173 | 150 | 10 | 5 | 8 | 29 | 0,87 |
| Influence | 419 | 50 | 160 | 103 | 106 | 47 | 0,12 |
| Mathematical error | 101 | 94 | 2 | 1 | 4 | 9 | 0,93 |
| Faulty reasoning | 101 | 95 | 2 | 0 | 4 | 8 | 0,94 |
| Misleading language | 88 | 43 | 8 | 33 | 4 | 11 | 0,49 |
| Cheating | 393 | 192 | 26 | 4 | 171 | 106 | 0,49 |
| Obstruction | 125 | 72 | 42 | 3 | 8 | 57 | 0,58 |

Cartes (n = 168) : 120 / 27 / 16 / 5, dont 35 en doute. Hors cartes (n = 1 232) : 576 / 223 / 133 / 300, dont 232 en doute.

| Profondeur du nœud | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| n | 21 | 63 | 249 | 464 | 294 | 218 | 79 | 11 | 1 |
| `argument` | 12 | 47 | 172 | 272 | 126 | 46 | 20 | 1 | 0 |
| part d'`argument` | 0,57 | 0,75 | 0,69 | 0,59 | 0,43 | 0,21 | 0,25 | 0,09 | 0,00 |

**Ce que ces chiffres disent de la lecture.**

- **Trois familles sont presque tout argument** (0,87 à 0,94) ; **Influence n'en est presque pas** (50 sur 419) : ses exemples sont des manœuvres, des effets de mots ou des constats.
- **La part d'`argument` baisse avec la profondeur.** C'est en partie un effet de composition : les nœuds de profondeur 7 à 10 sont, à 56 %, de la famille Cheating et, à 39 %, d'Influence (mesuré) ; à ne tenir compte que de la famille, la part attendue y serait de 0,36. Elle est de 0,22, car la baisse se lit aussi à l'intérieur de chaque famille : dans Cheating, de 0,76 (profondeur 2 à 4) à 0,61 (5 à 6) puis 0,29 (7 à 10) ; dans Influence, de 0,25 à 0,13 puis 0,04. Dans Obstruction, elle est plate (0,60, 0,56, 0,60), et ses nœuds profonds sont peu nombreux (5).
- **Le doute n'est pas uniforme.** 163 des 267 doutes tombent dans Cheating (106 sur 393) et Obstruction (57 sur 125) ; les 104 autres, sur les 882 exemples des cinq autres familles.

L'énoncé rapporte, sur les réponses du modèle du 25/12 (que je n'ai pas ouvertes), que la part d'exemples signalés comme sophisme baisse avec la profondeur (0,83 au niveau 3, 0,38 au niveau 7), que l'effet vient surtout d'Influence et de Cheating et n'apparaît pas dans Obstruction, et que les cartes sont mieux signalées que les autres nœuds (0,80 contre 0,58). Les deux séries descendent de la même façon. Si elles se ressemblent exemple par exemple, c'est ce que A01-15 mesure ; je ne l'ai pas fait ici.

## 4. Les contrôles

Le script du § 6, joué sur les deux fichiers du dépôt, sort 0. Il contrôle : 7 familles de profondeur 1 ; 1 400 exemples sélectionnés ; 1 400 lignes, chaque `PK` une seule fois, même ensemble de `PK` que la sélection ; les quatre natures seulement ; `doute` dans {oui, non} ; un même texte a la même nature dans chacun de ses nœuds.

Valeurs attendues, écrites avant la mesure : **1 400** (la campagne du 25/12 et le script de l'énoncé) ; **42 textes sur 87 nœuds** portés par plusieurs familles (§ 2d de l'énoncé). Mesurés : 1 400 ; 42 et 87.

**Les contrôles voient-ils le défaut qu'ils interdisent ?** Cinq copies mutées du fichier, chacune rouge sur le contrôle attendu, et la copie saine verte : une ligne retirée, une ligne doublée → « 1400 lignes, chaque PK une seule fois » ; une cinquième nature → « les quatre natures seulement » ; un `doute` d'une autre valeur → « doute dans {oui, non} » ; le nœud 1365 classé autrement que son jumeau 168 (même texte) → « un même texte a la même nature ».

**Un défaut d'instrument, vu et réparé pendant la lecture.** Les lots de lecture affichaient chaque exemple après un nettoyage qui écrivait un vrai saut de ligne là où l'exemple en portait un : deux dialogues (943 et 974) se sont retrouvés sur deux lignes, la seconde sans préfixe `PK`. Le contrôle « texte affiché = texte de la source » les a vus (1 398 sur 1 400) ; les deux exemples ont été relus en entier.

## 5. Ce qui n'est pas établi

- **Aucun taux d'exemples sans argument**, ni par famille ni dans l'ensemble : un seul lecteur, et son accord avec un second n'est pas mesuré.
- **Les conventions du § 2 sont les miennes.** Un lecteur qui s'en tient à « une thèse et une raison » peut classer 985 et 1148 en `argument` ; un lecteur qui s'en tient à « un biais décrit » peut classer 1066 en `constat`. Si l'accord est faible, c'est la définition des natures qu'il faut revoir (§ 4 de l'énoncé), et le § 2 dit où commencer.
- **Le lecteur a révisé son propre travail** : 20 natures changées, 49 doutes changés sans que la nature bouge (24 à la calibration, 16 à la passe mécanique, 9 sur les doublons). Sa relecture n'est pas une seconde lecture.
- **Rien n'est dit du modèle.** Ses réponses n'ont pas été ouvertes ; les tableaux par profondeur et par carte décrivent la lecture, pas ses résultats.

<details><summary>6. Refaire les mesures : script et sortie</summary>

Enregistrer le script sous un nom quelconque, puis :

```
python repro.py "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv" docs/corpus/2774-nature-des-exemples.csv
```

Bibliothèque standard seule, aucun appel réseau. Sortie 0 : tous les contrôles tiennent ; 1 : au moins un rouge.

```python
#!/usr/bin/env python3
# Refaire les mesures de la lecture P24-193 (#2774).
# usage : python repro.py <argumentum_fallacies_taxonomy.csv> <2774-nature-des-exemples.csv>
# std-lib seule, aucun appel reseau ; les deux fichiers viennent du checkout.
# Sortie 0 = tous les controles tiennent ; 1 = au moins un rouge.
import collections, csv, io, sys

NATURES = ("argument", "manoeuvre", "forme", "constat")


def lire(chemin):
    return list(csv.DictReader(io.StringIO(open(chemin, "rb").read().decode("utf-8-sig"), newline="")))


T, N = lire(sys.argv[1]), lire(sys.argv[2])
assert list(N[0].keys()) == ["PK", "nature", "doute"], list(N[0].keys())
fam = {r["Family"] for r in T if r["depth"] == "1"}
R = {r["PK"]: r for r in T if r["Family"] in fam and r["example_fr"].strip()}   # la selection lue
V = {r["PK"]: (r["nature"], r["doute"]) for r in N}                            # la lecture
rouges = []


def controle(ok, texte):
    print(("OK    " if ok else "ROUGE") + " " + texte)
    if not ok:
        rouges.append(texte)


controle(len(fam) == 7, "7 familles de profondeur 1 (mesure %d)" % len(fam))
controle(len(R) == 1400, "la selection compte 1400 exemples (mesure %d)" % len(R))
controle(len(N) == 1400 and len(V) == 1400, "1400 lignes, chaque PK une seule fois (mesure %d lignes, %d PK)" % (len(N), len(V)))
controle(set(V) == set(R), "meme ensemble de PK que la selection (%d manquants, %d hors selection)" % (
    len(set(R) - set(V)), len(set(V) - set(R))))
controle(all(v[0] in NATURES for v in V.values()), "les quatre natures seulement")
controle(all(v[1] in ("oui", "non") for v in V.values()), "doute dans {oui, non}")

tot = collections.Counter(v[0] for v in V.values())
doute = collections.Counter(v[0] for v in V.values() if v[1] == "oui")
print("nature :", ", ".join("%s=%d" % (n, tot[n]) for n in NATURES),
      "; doute=oui :", sum(doute.values()))
for n in NATURES:
    print("  %-9s doute=oui %3d sur %3d" % (n, doute[n], tot[n]))


def cle(titre, r):
    if titre == "famille":
        return r["Family"]
    if titre == "profondeur":
        return r["depth"]
    return "carte" if r["carte"].strip() else "hors carte"


PREMIER = {}
for i, r in enumerate(T):
    PREMIER.setdefault(r["Family"], i)
ORDRE = {"famille": lambda k: PREMIER[k], "carte": lambda k: k != "carte", "profondeur": int}
for titre in ("famille", "carte", "profondeur"):
    print(titre)
    g, d = collections.defaultdict(collections.Counter), collections.Counter()
    for pk, v in V.items():
        k = cle(titre, R[pk])
        g[k][v[0]] += 1
        d[k] += v[1] == "oui"
    for k in sorted(g, key=ORDRE[titre]):   # familles dans l'ordre de la taxonomie
        c = g[k]
        print("  %-22s n=%4d  " % (k, sum(c.values()))
              + "  ".join("%s=%d" % (n, c[n]) for n in NATURES)
              + "  doute=%d  part argument=%.2f" % (d[k], c["argument"] / sum(c.values())))

# la baisse avec la profondeur est-elle un effet de composition (les noeuds profonds sont
# surtout de Tricherie et d'Influence) ? part observee contre part attendue si seule la
# famille comptait ; puis la part d'argument de chaque famille par tranche de profondeur
fa = collections.defaultdict(lambda: [0, 0])
for pk in V:
    fa[R[pk]["Family"]][0] += 1
    fa[R[pk]["Family"]][1] += V[pk][0] == "argument"
print("profondeur par tranches : part observee / attendue si seule la famille comptait")
for b in ((2, 4), (5, 6), (7, 10)):
    k = [pk for pk in V if b[0] <= int(R[pk]["depth"]) <= b[1]]
    obs = sum(V[pk][0] == "argument" for pk in k)
    att = sum(fa[R[pk]["Family"]][1] / fa[R[pk]["Family"]][0] for pk in k)
    print("  profondeur %d-%d : n=%4d argument=%3d part observee=%.2f attendue=%.2f" % (
        *b, len(k), obs, obs / len(k), att / len(k)))
    comp = collections.Counter(R[pk]["Family"] for pk in k)
    print("      composition de la tranche : "
          + ", ".join("%s %d %%" % (f, round(100 * comp[f] / len(k))) for f in sorted(fa, key=ORDRE["famille"])))
    for f in sorted(fa, key=ORDRE["famille"]):
        kf = [pk for pk in k if R[pk]["Family"] == f]
        if kf:
            a = sum(V[pk][0] == "argument" for pk in kf)
            print("      %-22s n=%3d argument=%3d part=%.2f" % (f, len(kf), a, a / len(kf)))

g = collections.defaultdict(list)
for r in R.values():
    g[r["example_fr"].strip()].append(r["PK"])
C = [v for v in g.values() if len(v) > 1]
M = [v for v in C if len({R[p]["Family"] for p in v}) > 1]
D = [v for v in C if len({V[p][0] for p in v}) > 1]
controle(not D, "un meme texte a la meme nature dans chacun de ses noeuds (%d textes en plusieurs exemplaires, %d noeuds, %d en desaccord)" % (
    len(C), sum(map(len, C)), len(D)))
print("dont portés par plusieurs familles : %d textes, %d noeuds" % (len(M), sum(map(len, M))))
print("EXIT %d (%d rouge(s))" % (1 if rouges else 0, len(rouges)))
sys.exit(1 if rouges else 0)
```

Sortie obtenue le 2026-12-28 sur `6cbbc57d` :

```
OK     7 familles de profondeur 1 (mesure 7)
OK     la selection compte 1400 exemples (mesure 1400)
OK     1400 lignes, chaque PK une seule fois (mesure 1400 lignes, 1400 PK)
OK     meme ensemble de PK que la selection (0 manquants, 0 hors selection)
OK     les quatre natures seulement
OK     doute dans {oui, non}
nature : argument=696, manoeuvre=250, forme=149, constat=305 ; doute=oui : 267
  argument  doute=oui 114 sur 696
  manoeuvre doute=oui  58 sur 250
  forme     doute=oui  20 sur 149
  constat   doute=oui  75 sur 305
famille
  Insufficiency          n= 173  argument=150  manoeuvre=10  forme=5  constat=8  doute=29  part argument=0.87
  Influence              n= 419  argument=50  manoeuvre=160  forme=103  constat=106  doute=47  part argument=0.12
  Mathematical error     n= 101  argument=94  manoeuvre=2  forme=1  constat=4  doute=9  part argument=0.93
  Faulty reasoning       n= 101  argument=95  manoeuvre=2  forme=0  constat=4  doute=8  part argument=0.94
  Misleading language    n=  88  argument=43  manoeuvre=8  forme=33  constat=4  doute=11  part argument=0.49
  Cheating               n= 393  argument=192  manoeuvre=26  forme=4  constat=171  doute=106  part argument=0.49
  Obstruction            n= 125  argument=72  manoeuvre=42  forme=3  constat=8  doute=57  part argument=0.58
carte
  carte                  n= 168  argument=120  manoeuvre=27  forme=16  constat=5  doute=35  part argument=0.71
  hors carte             n=1232  argument=576  manoeuvre=223  forme=133  constat=300  doute=232  part argument=0.47
profondeur
  2                      n=  21  argument=12  manoeuvre=5  forme=3  constat=1  doute=4  part argument=0.57
  3                      n=  63  argument=47  manoeuvre=6  forme=8  constat=2  doute=11  part argument=0.75
  4                      n= 249  argument=172  manoeuvre=30  forme=22  constat=25  doute=47  part argument=0.69
  5                      n= 464  argument=272  manoeuvre=87  forme=59  constat=46  doute=92  part argument=0.59
  6                      n= 294  argument=126  manoeuvre=72  forme=37  constat=59  doute=54  part argument=0.43
  7                      n= 218  argument=46  manoeuvre=41  forme=17  constat=114  doute=37  part argument=0.21
  8                      n=  79  argument=20  manoeuvre=8  forme=3  constat=48  doute=18  part argument=0.25
  9                      n=  11  argument=1  manoeuvre=1  forme=0  constat=9  doute=4  part argument=0.09
  10                     n=   1  argument=0  manoeuvre=0  forme=0  constat=1  doute=0  part argument=0.00
profondeur par tranches : part observee / attendue si seule la famille comptait
  profondeur 2-4 : n= 333 argument=231 part observee=0.69 attendue=0.62
      composition de la tranche : Insufficiency 15 %, Influence 17 %, Mathematical error 12 %, Faulty reasoning 16 %, Misleading language 13 %, Cheating 14 %, Obstruction 14 %
      Insufficiency          n= 49 argument= 42 part=0.86
      Influence              n= 55 argument= 14 part=0.25
      Mathematical error     n= 41 argument= 38 part=0.93
      Faulty reasoning       n= 53 argument= 51 part=0.96
      Misleading language    n= 42 argument= 23 part=0.55
      Cheating               n= 45 argument= 34 part=0.76
      Obstruction            n= 48 argument= 29 part=0.60
  profondeur 5-6 : n= 758 argument=398 part observee=0.53 attendue=0.50
      composition de la tranche : Insufficiency 16 %, Influence 32 %, Mathematical error 8 %, Faulty reasoning 6 %, Misleading language 6 %, Cheating 23 %, Obstruction 9 %
      Insufficiency          n=118 argument=103 part=0.87
      Influence              n=245 argument= 31 part=0.13
      Mathematical error     n= 60 argument= 56 part=0.93
      Faulty reasoning       n= 47 argument= 43 part=0.91
      Misleading language    n= 42 argument= 18 part=0.43
      Cheating               n=174 argument=107 part=0.61
      Obstruction            n= 72 argument= 40 part=0.56
  profondeur 7-10 : n= 309 argument= 67 part observee=0.22 attendue=0.36
      composition de la tranche : Insufficiency 2 %, Influence 39 %, Mathematical error 0 %, Faulty reasoning 0 %, Misleading language 1 %, Cheating 56 %, Obstruction 2 %
      Insufficiency          n=  6 argument=  5 part=0.83
      Influence              n=119 argument=  5 part=0.04
      Faulty reasoning       n=  1 argument=  1 part=1.00
      Misleading language    n=  4 argument=  2 part=0.50
      Cheating               n=174 argument= 51 part=0.29
      Obstruction            n=  5 argument=  3 part=0.60
OK     un meme texte a la meme nature dans chacun de ses noeuds (43 textes en plusieurs exemplaires, 89 noeuds, 0 en desaccord)
dont portés par plusieurs familles : 42 textes, 87 noeuds
EXIT 0 (0 rouge(s))
```

</details>

*po-2024*
