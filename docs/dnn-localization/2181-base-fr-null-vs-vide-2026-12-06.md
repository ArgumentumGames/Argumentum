# #2181 — une base fr NULL n'est pas une base fr vide (grain P24-76)

Grain P24-76 du pool #458, suite de #2453 (commentaire c.7324720212). Mesure et
correctif faits le 2026-12-06, hors ligne : aucun accès base, `--apply` non exécuté.
La question (2) du grain — « la garde « #2181 identique » lit-elle des lignes
commentées ? » — est traitée au §3 : la réponse mesurée est **non**, et deux mutants
la tiennent.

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

Conclusion : **non**, la garde ne prend pas un commentaire pour une décision. N110 se
voit sans shell ; N111 n'est vu que par le harnais joué sous PowerShell — s'il manque,
le cas est sauté et N111 n'est plus vu que de forme (même réserve que N47/N48/N51,
étendue dans l'en-tête de la batterie). Aucun correctif de la garde n'est nécessaire ;
les deux mutants la tiennent désormais dans la batterie.

## 4. Preuves

- Suite complète des gardes : `python -I tools/test_458-eav-reinject-guards.py` →
  `Ran 209 tests … OK`, trois cas neufs dans `BaseFrNulle` — refus NULL au dry-run
  (avec le motif de l'apply), refus à l'apply sans appel au writer, et le **contrôle
  inverse** : une base vide reste `FR_DRIFT` et son écriture reste annoncée.
- Batterie : `python -I tools/2181-reinject-mutations.py` → témoin `rc=0, 209 cas`,
  **110/110 mutations vues par leur cas** (106 par assertion, 4 par exception seule —
  N10, N19, N42, N43, pré-existants). N109 (« classement d'avant » : NULL → `FR_DRIFT`)
  est vu par le cas nommé du dry-run ; N110 et N111 aux §3.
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

## 6. Rejouer

```bash
python -I tools/test_458-eav-reinject-guards.py
python -I tools/2181-reinject-mutations.py          # copie hors dépôt, par défaut
python tools/test_458-eav-reinject-guards.py BaseFrNulle   # les trois cas du grain
```

*po-2024*
