# #2173 — Recette des 7 articles d'Actus (#2174–2180) en production — 29/11/2026

**Demande** : ai-01, dashboard workspace Argumentum, grain **P23-50** (12:51Z) — « recette en
production, en lecture seule, des 7 articles #2174–2180, sur 7 × 8 pages ».
**Lane** : `myia-po-2023`. **Exécution** : GET uniquement, aucun login, aucun cookie,
aucune écriture ; la production n'est écrite par personne d'autre que web2.

## 1. Verdict

| | Constats | ECHEC | ERREUR | ECART | Code |
|---|---:|---:|---:|---:|---:|
| **Production** (`www.argumentum.games`) | 401 | **1** | 0 | 57 | 1 |
| **Préprod** (`dnn.argumentum.myia.io`) | 401 | **0** | 0 | 57 | 0 |

**Un seul défaut, en production seulement** : la **liste `fa`** ne liste pas les 7 articles
(§4). Les 56 pages de détail — 7 articles × 8 langues — sont conformes **des deux côtés** :
200 sans redirection, culture attendue, corps **traduit** dans la langue demandée,
illustration servie, ligne Sources présente, 0 résidu markdown.

Les 57 écarts sont **esthétiques** et n'échouent pas la recette (sauf `--strict`) :
`<title>` colle le titre de l'article au libellé de la page (§5) sur 56 pages,
et `/fr/Actus` répond 404 alors que le français est servi sans préfixe (§5).

## 2. Instrument

`docs/dnn-localization/2173-recette-articles-production.py` — std-lib, GET seul, 81 requêtes
(1 contrôle inverse, 56 détails, 7 illustrations, 16 pages de liste, 1 sonde de préfixe).
Le contrat hors ligne est `tools/test_2173-recette-articles-production.py` : **19 cas**, tous
verts, sur un site synthétique (`run()` exécuté en entier, `fetch` remplacé) — aucun DNS.

```
python docs/dnn-localization/2173-recette-articles-production.py --env prod
python docs/dnn-localization/2173-recette-articles-production.py --env both --strict
python docs/dnn-localization/2173-recette-articles-production.py --self-test   # 22/22
```

**Marqueurs structurels, jamais un libellé traduit.** Le protocole du 09/11
(`2182-articles-actus-et-liens-mindmap-2026-11-09.md`) cherchait « Illustration » et
« Sources : dépôt » : ces libellés sont **français**, ils ne sont donc vrais que dans la
langue française et lisent « absent » sur les sept autres — un instrument aveugle à
lui-même. Ici :

| Constat | Marqueur |
|---|---|
| illustration | URL `raw.githubusercontent.com/…/docs/publication/articles/illustrations/…`, **identique dans les 8 langues**, réponse 200 `image/*` |
| sources | lien `github.com/<propriétaire>/<dépôt>/blob/<commit ou branche>/` — la référence est lue telle quelle (commit hexadécimal **ou** nom de branche : la convention #2402 pointe sur `main`, corrigé le 2026-12-03, #2471) ; seules les formes `blob/` comptent ; **le dépôt n'est pas présupposé** (les articles 3, 4, 5 et 6 citent d'autres dépôts) ; **l'ensemble** de ces liens, référence comprise, doit être le même dans les 8 langues |
| corps | écriture dominante (cyrillique / arabe / idéogrammes) et, pour les langues latines, corps **différent** du corps français du même article (un corps identique = repli FR) |
| culture | `<html lang>` = la culture attendue, `dir` cohérent |

**Contrôle inverse joué à chaque passage** : un slug inexistant doit rendre 404. S'il rend
200, l'instrument ne voit pas un échec et la recette sort en **2** sans conclure.

## 3. Les 56 pages — mesuré le 29/11, même jour, deux environnements

| Article | Date | Illustration (octets servis) | Liens Sources (identiques dans les 8 langues) |
|---|---|---:|---|
| A1 #2174 | 03/11/2026 | `1a-du-texte-a-la-carte.png` — 161 397 | ArgumentumGames/Argumentum @ `33f25e82` |
| A2 #2175 | 04/11/2026 | `2a-liens-transverses.png` — 954 187 | ArgumentumGames/Argumentum @ `32408fdd` |
| A3 #2176 | 05/11/2026 | `3b-du-chemin-a-la-carte.png` — 305 787 | ArgumentumGames/Argumentum @ `32408fdd` ; jsboigeEpita/2025-Epita-Intelligence-Symbolique @ `acaf670e9a` |
| A4 #2177 | 06/11/2026 | `4a-cinq-carnets.png` — 39 782 | jsboige/CoursIA @ `7eea21ebefe` |
| A5 #2178 | 07/11/2026 | `5b-une-manche-deux-cartes.png` — 177 768 | ArgumentumGames/Argumentum @ `6da19683` ; jsboige/CoursIA @ `7eea21ebefe` |
| A6 #2179 | 08/11/2026 | `6c-deux-cartes-un-miroir.png` — 176 420 | ArgumentumGames/Argumentum @ `32408fdd` ; jsboige/CoursIA @ `7eea21ebefe` |
| A7 #2180 | 09/11/2026 | `7b-accueil-arabe.png` — 148 467 | ArgumentumGames/Argumentum @ `6da19683` |

La date est la même dans les 8 langues, au format de la locale (`03/11/2026`, `11/3/2026`,
`03.11.2026`, `2026/11/3`). Les corps sont **traduits** — corps persan sous `fa` (lettres
persanes présentes), corps arabe sous `ar` (aucune lettre persane), cyrillique sous `ru`,
idéogrammes sous `zh`. Longueurs (caractères du bloc, titre et Sources inclus) :

| | fr | en | ru | pt | es | ar | fa | zh |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A1 | 7 496 | 7 064 | 7 267 | 7 381 | 7 696 | 5 803 | 6 774 | 2 804 |
| A7 | 4 845 | 4 590 | 4 650 | 4 765 | 5 044 | 3 843 | 4 190 | 1 632 |

Les 7 articles sont **listés** dans les 7 langues autres que `fa` : page 1 = 10 blocs
(les 7 nouveaux, du plus récent au plus ancien, puis 3 de 2022-2023), page 2 = 2 blocs —
**12 articles au total**, aucun perdu par pagination.

## 4. Défaut trouvé — en production, la liste `fa` ne liste pas les 7 articles

**Constat.** `https://www.argumentum.games/fa/Actus` sert **5 blocs** : les 5 articles de
2022-2023 traduits en persan. `…/fa/Actus/page/2` sert **0 bloc**. Les 7 articles du 03 au
09/11/2026 en sont absents. Les **pages de détail `fa` des 7 articles, elles, répondent 200**
et servent un corps persan : les articles sont donc traduits et atteignables en `fa`.

**Portée.** 7 liens absents de la liste `fa` en production. Rien d'autre : les 7 autres
langues listent les 7 articles, et les 56 pages de détail sont conformes.

**Ce que ce n'est pas.** Ce n'est pas une absence de traduction : les pages `fa` des 7
articles rendent un corps persan (lettres persanes `پ چ ژ گ ک ی` présentes). Ce n'est pas
une page en erreur : la liste répond 200 et rend 5 blocs parfaitement formés. Ce n'est pas
la pagination : la page 2 est vide, il n'y a rien à paginer.

**Ce qu'on ne peut pas conclure d'ici.** La cause n'est **pas établie** : cette lane n'a
aucun accès en lecture à la base de production (l'accès préprod est SELECT, la production
n'est pas dans son périmètre), et la production n'est écrite que par web2. Deux pistes,
aucune prouvée : (a) une différence de **version du module** entre les deux instances —
la préprod et la production ne se comportent déjà pas de la même façon (voir §6) ; (b) une
valeur manquante dans la dimension `fa` (dim 12) que la **requête de liste** exige et que
la **résolution de détail** sait remplacer par un repli — le gabarit `_Details.cshtml`
rend 404 quand le repli ne joue pas (constaté en préprod le 09/11, §6).

**C'est une asymétrie entre environnements, pas un état des données** : sur la **préprod**,
le même instrument trouve les 7 articles listés en `fa` (344 OK, 0 ECHEC). La correction
porte donc sur l'instance de production — module, gabarit ou valeurs `fa` — et non sur les
contenus, qui sont corrects dans les deux environnements.

## 5. Deux écarts cosmétiques (rapportés, sans faire échouer la recette)

1. **Onglet collé — 56 pages, 8 langues.** `<title>` vaut « `<date> - <titre d'article>` »
   suivi **du libellé de la page, sans séparateur** : « …dépôt reproductible**Actus** |
   Argumentum », « …reproducible repository**News** | Argumentum », « …仓库**新闻** | Argumentum ».
   Le titre de l'article et le libellé se touchent. Cosmétique, mais c'est ce que voit
   l'onglet du navigateur et ce que partagent les liens.
2. **Préfixe `/fr/` — information.** `/fr/Actus` et `/fr/actus` répondent **404** en
   production comme en préprod ; le français est servi **sans préfixe** (`/actus`), et c'est
   ce lien que le sélecteur de langue annonce. Ce n'est pas un chemin que le site publie :
   à signaler, pas à corriger.

## 6. Ce qui a changé depuis la fenêtre du 09/11 (et ce qui n'a pas changé)

La fenêtre du 09/11 (préprod) avait mesuré deux choses : les 7 articles listés mais **les
pages de détail `fa` en 404** (les 7 nouveaux comme les 5 de 2023), et des illustrations
servies avec une autre requête de redimensionnement. Le 29/11 : les détails `fa` répondent
**200** avec un corps persan, en préprod comme en production — **ce défaut-là est réparé** ;
en revanche la **liste `fa` de production** omet les 7 articles. Les deux environnements
se comportent donc différemment : la préprod liste les 7 articles **et** sert leur détail
en `fa` ; la production sert le détail mais ne les liste pas.

## 7. Limites de cette recette

- Lecture seule sur le **HTML servi** : elle ne dit rien de ce que contient la base, ni de
  la version du module déployée sur chaque instance.
- Le contrôle « corps identique au français » porte sur le corps **prose** (les éléments
  `<code>`/`<pre>` sont exclus : chemins et identifiants de commit sont latins) ; le seuil
  d'écriture dominante est à 60 % des lettres, et le **minimum mesuré sur les 56 pages est
  de 87,3 %** (`zh` A4) — la marge est large, le seuil n'est pas près de mordre.
- Aucun rendu visuel : le verdict visuel reste **ai-01** (règle du lane).
- Les illustrations sont jugées **par les octets servis** (type + taille), pas par leur
  apparence.

## 8. Suite proposée

- **web2** (seul écrivain de la production) : comparer le gabarit/requête de liste de
  l'instance de production avec celui de la préprod pour l'article `fa`, et le cas échéant
  le module qui produit la liste de l'app 52.
- **ai-01** : arbitrer le correctif (contenu `fa` en dim 12, ou version de module).
- Rejouer ensuite `--env prod --strict` : le défaut `fa` doit disparaître ; les 57 écarts
  (onglet collé, `/fr/Actus`) resteront, ils sont d'une autre nature.

*po-2023*
