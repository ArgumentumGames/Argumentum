# #2181 — une base fr NULL n'est pas une base fr vide (grain P24-76)

Grain P24-76 du pool #458, suite de #2453 (commentaire c.7324720212). Mesure et
correctif faits le 2026-12-06, hors ligne : aucun accès base, `--apply` non exécuté.
La question (2) du grain — « la garde « #2181 identique » lit-elle des lignes
commentées ? » — est traitée au §3 : **la suite** ne prend pas un commentaire pour
une décision (deux mutants la tiennent : N110, N111) ; **l'instrument de lecture pris
seul, si** — nuance apportée par l'incrément po-2023 (#2538), voir §3 et §4.

## 1. Le défaut, tel que le source le portait

`fetch_target` indexe la cible avec `row["val"] or ""` (`tools/458-eav-reinject.py`,
lecture) : une valeur SQL **NULL** et une chaîne **vide** y deviennent la même `""`.
`compute_fr_actions` comparait ensuite cette valeur à la colonne `fr` du registre
sans jamais distinguer les deux : une base NULL sous une valeur de registre non vide
tombait donc sur la branche commune et sortait **`FR_DRIFT`** — alors que sa propre
docstring annonçait « les deux non vides, différents ».

Côté écriture, les deux chemins refusent une base NULL :

- `FR_UPDATE` : `if ($null -eq $cur -or $cur -is [System.DBNull]) { throw "FR_UPDATE
  $guid.$field : la base fr est NULL (le dry-run l'a lue comme vide) - ROLLBACK" }` ;
- `FR_FORCE` : la comparaison ordinale commence par `if ($null -eq $cur -or …)` et
  lève « la valeur en base n'est plus celle du dry-run - ROLLBACK ».

Le dry-run promettait donc une réécriture que l'apply refuse. Une base **vide**
(chaîne de longueur 0, non NULL) n'est pas ce cas : la comparaison ordinale passe et
l'apply l'écrit — c'est ce qui rendait « NULL ou vide » un seul objet à tort. Le
correctif distingue, il ne refuse pas les deux.

## 2. Correctif

- `fetch_target` construit, à côté de `existing`, un ensemble `null_base` de clés
  `(app cible, GUID, champ, dim)` dont la valeur lue est NULL. Même dernier-gagnant
  que `existing` : une rangée non NULL sous la même clé efface le NULL d'une rangée
  antérieure (le tri `vid` est celui de l'index). Rendu dans `target["null_base"]`.
  Ce dernier-gagnant est celui de l'**écrivain** (`ORDER BY v.ValueId DESC`, chemins
  `FR_UPDATE` et `FR_FORCE`) : la rangée du ValueId MAX est la base. Tenu par un cas
  depuis l'incrément #2538 (mutant N113) — #2537 portait le bon code sans cas qui le
  tienne.
- Le rapport FR nomme les bases refusées (`null_base_refused`), avec `len_base` à
  `null` et **jamais `0`** — une longueur nulle est celle d'une chaîne *vide*
  (incrément #2538, mutant N115).
- `compute_fr_actions` classe `FR_NULL` après `FR_DB_LOCAL` et avant `FR_FORCE` /
  `FR_DRIFT`. Précédences inchangées : base absente → `FR_MISSING`, exclusion →
  `FR_EXCLUDED`, valeur identique → `FR_SAME` (y compris NULL contre registre vide),
  `file:NNN` → `FR_DB_LOCAL`.
- Le dry-run refuse : ligne de compte `FR_NULL: n`, bloc nommé avec **le motif de
  l'apply mot pour mot** (`FR_NULL_REASON`, constante unique citée aussi par le refus
  d'apply), verdict `ECHEC (n base(s) fr NULL en base — l'apply refuse de les
  reecrire)` quand c'est la seule cause, code de sortie 1 — et **aucune réécriture
  annoncée** (`+ 0 REECRITURE(S) de base fr`).
- `--apply` refuse avant toute écriture, avec le même motif.
- Docstrings corrigées : `FR_DRIFT` dit que la base peut être vide mais pas NULL ;
  l'en-tête du tool distingue les deux cas.

## 3. Question (2) — la garde « #2181 identique » lit-elle des lignes commentées ?

Mesuré le 06/12 par deux mutants sur des copies jetables (copie du trio hors dépôt,
puis la classe `Garde2181Levier` jouée seule) :

| Mutant | Forme | Rouges |
| --- | --- | --- |
| N110 | le refus d'avant **mis en commentaire tel quel** (la ligne entière préfixée de `#`) | 3 — dont `test_la_garde_est_lue_dans_le_script` : les bornes du bloc (`FIN`) ne sont plus trouvées, donc la lecture échoue |
| N111 | le refus d'avant **commenté sous des bornes intactes** (l'`if` garde sa ligne, le `throw` passe en commentaire sur la ligne suivante) | 2, les deux shells — cas nommé `sans_FR_FORCE_base_modifiee` : le harnais **joué** n'obtient plus son throw |

### Conclusion — corrigée le 06/12 par l'incrément po-2023 (#2538)

> Conclusion d'origine (#2537) : « **Non**, la garde ne prend pas un commentaire pour
> une décision. […] Aucun correctif de la garde n'est nécessaire ; les deux mutants la
> tiennent désormais dans la batterie. »

Cette conclusion est **vraie de la suite** et **fausse de l'instrument de lecture pris
seul** — deux choses qu'elle ne distinguait pas :

- **La suite** ne prend pas un commentaire pour une décision : N110 se voit sans
  shell ; N111 n'est vu que par le harnais **joué** sous PowerShell — s'il manque, le
  cas est sauté et N111 n'est plus vu que de forme (même réserve que N47/N48/N51,
  étendue dans l'en-tête de la batterie). Aucun correctif de la garde n'était donc
  nécessaire **pour la suite** : les deux mutants la tiennent.
- **La lecture seule, si.** `check_source` comptait le refus d'avant dans le texte
  **brut** (`text.count(self.REFUS)`) : une **copie** en commentaire le satisfiait, et
  la lecture restait **verte sur une décision morte** — la clause « le refus d'avant,
  une fois, inchange » pouvait être tenue par un commentaire. Mesuré le 06/12 par
  rejeu (le filtre `code()` neutralisé **en mémoire**, aucun fichier modifié) : sans
  le filtre, les deux cas neufs « refus en commentaire » **rougissent** (la lecture
  acceptait la décision morte) ; avec le filtre, ils **verdissent**. La phrase
  « aucun correctif de la garde n'est nécessaire » était donc vraie de la suite et
  fausse de la lecture seule.

L'incrément ajoute `Garde2181Levier.code()` : la recherche du refus se fait sur le
texte **sans ses commentaires** (lignes `#` et blocs `<# … #>`). La lecture devient un
témoin à elle seule, qui ne dépend plus d'un shell ; les mutants **N112** (copie en
commentaire de ligne) et **N116** (copie en bloc) la tiennent, et le **contrôle
inverse** (commenter autre chose que la décision ne change rien) empêche qu'un filtre
qui retire tout passe pour un filtre juste.

## 4. Preuves

Les chiffres ci-dessous sont mesurés sur l'arbre **après** l'incrément po-2023
(#2538) ; sur l'arbre de #2537 seul, la suite comptait 209 cas et la batterie
110/110.

- Suite complète des gardes : `python -I tools/test_458-eav-reinject-guards.py` →
  `Ran 225 tests … OK`, **0 sauté** sur l'arbre de l'incrément : les 209 cas de
  #2537, plus **7 cas neufs** (3 dans `Garde2181Levier`, 4 dans
  `BaseFrNulleDernierGagnant`) et **9 rejoués** (la classe nouvelle hérite de
  `BaseFrNulle`, donc de `GardesCiblesManquantes` : leurs cas rejouent sur une cible
  qui porte en plus deux clés à deux rangées).
- Batterie : `python -I tools/2181-reinject-mutations.py` → témoin `rc=0, 225 cas`,
  **115/115 mutations vues par leur cas** (111 par assertion, 4 par exception seule —
  N10, N19, N42, N43, pré-existants). Les numéros vont de 1 à 116 : **le 89 n'existe
  pas** (la numérotation saute de N88 à N90).
- Les cinq mutants de l'incrément : N112 (refus d'avant recopié en commentaire de
  ligne) et N116 (en bloc `<# … #>`) — le cas nommé de la garde rougit ; N113
  (`null_base.discard(...)` neutralisé) — ce mutant traversait #2537, il est vu par
  `test_un_null_anterieur_recouvert_par_un_gagnant_non_nul_est_une_reecriture` ;
  N114 (motif du refus paraphrasé) et N115 (base NULL rendue avec `len_base` 0).
- Le mutant N109 est la forme que le défaut avait : sans la classe `FR_NULL`, le cas
  nommé rougit sur les deux chemins (dry-run et apply).

**Piège de la batterie, mesuré ce jour** : `--work-dir` pointé **sous** le dépôt
(`.tmp/…`) place la copie sous un ancêtre `.git` ; les cas « arbre du dépôt » se
réveillent alors sur la copie et le témoin devient rouge (`test_p24_70_la_racine_est
_celle_du_depot_du_tool`). Le défaut de la batterie est un répertoire temporaire
**hors** de tout dépôt.

## 5. Ce qui n'est pas vérifié

- Aucune base : ni `--apply`, ni un `SELECT` réel. Le refus d'apply est tenu par le
  writer remplacé (zéro appel) et par le texte du script, pas par un ROLLBACK observé.
- Le dry-run ne dit pas, pour une base NULL, **quelle** autre voie la remplirait —
  c'est une décision d'exploitation, hors de ce grain.
- Le chemin `FR_FORCE` d'une base NULL n'est pas exercé au-delà de la classification
  (`FR_NULL` la refuse avant la nomination) : la liste fermée de `--fr-force` ne
  contient pas de cellule dont la base est NULL.
- Le « avant » du filtre `code()` n'a pas été rejoué sur un checkout antérieur : il a
  été obtenu **en neutralisant la méthode en mémoire**, sans modifier de fichier. La
  méthode neutralisée est exactement l'ancienne (un `count` sur le texte brut), pas un
  autre code.
- **V2 et V6 n'ont rien changé au comportement de l'outil** : ils **épinglent** le code
  déjà correct de #2537 (dernier-gagnant de `null_base`, motif unique du refus). Le
  seul ajout de l'incrément au tool est la clé `null_base_refused` du rapport FR.

## 6. Rejouer

```bash
python -I tools/test_458-eav-reinject-guards.py
python -I tools/2181-reinject-mutations.py          # copie hors dépôt, par défaut
python tools/test_458-eav-reinject-guards.py BaseFrNulle   # les trois cas du grain
python tools/test_458-eav-reinject-guards.py Garde2181Levier BaseFrNulleDernierGagnant  # l'incrément po-2023
```

*po-2024*
