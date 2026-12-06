# W2-52 — ré-épingler les 63 liens d'images servis sur `1c426377`

**Issue :** #2471 (grain W2-52, pool #458) · **Lane :** web2 · **Date :** 2026-12-06
**Nature :** registre + ré-épinglage des instruments qui l'épinglent. **Aucune écriture en base, aucun geste IIS.**

---

## 1. Le constat

ai-01 a mesuré le 05/12 que les articles publiés gardent **63 liens d'images** sur `981e5233`, un commit qu'aucune
branche distante ne porte plus (corps de #2471). Ils ne tiennent que par la rétention d'objets orphelins chez GitHub.

Mesures du 06/12 (lecture seule) :

| Objet | Mesure | Nature |
|---|---|---|
| Sources d'articles (`docs/publication/articles/*.md`) | **0** × `981e5233`, **14** × `1c426377` | mesuré — `git grep -c` par jeton |
| Registre `docs/dnn-localization/eav-content.csv` | **63** × `981e5233`, **0** × `1c426377` | mesuré — `git show HEAD:<registre> \| grep -o` |
| Blobs des 7 illustrations entre les deux commits | **7/7 identiques** (mêmes SHA de blob) | mesuré — `git rev-parse <commit>:<chemin>` |
| `1c426377` ancêtre de `origin/master` | **oui** (exit 0) | mesuré — `git merge-base --is-ancestor` |
| Branche distante portant `981e5233` | **aucune** (sortie vide) | mesuré — `git branch -r --contains` |
| Images servies depuis les deux commits | **14/14** en HTTP 200, tailles identiques deux à deux | mesuré — `curl` sur les 7 chemins × 2 commits |
| 8ᵉ illustration de P23-82 (`5be5d490`) | **0** occurrence dans l'export servi **et** dans le dépôt | mesuré — `grep -c`, `git grep` |

Le registre est donc en retard sur le dépôt : les sources sont ré-épinglées (P23-82, #2518 → `dc3591e6`), le pivot ne l'est pas.

## 2. Où vivent les 63 épingles

Export du contenu servi (`eav-content.csv`, 673 lignes × 15 colonnes, sans BOM) : **14 lignes porteuses**, 7 articles ×
(`Image`, colonne `fr` seule + `Content`, 8 colonnes) :

| Colonne | `fr` | `en` | `ru` | `pt` | `es` | `ar` | `fa` | `zh` | total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Occurrences | 14 | 7 | 7 | 7 | 7 | 7 | 7 | 7 | **63** |

7 URL distinctes, toutes sous `docs/publication/articles/illustrations/` : `1a-du-texte-a-la-carte`,
`2a-liens-transverses`, `3b-du-chemin-a-la-carte`, `4a-cinq-carnets`, `5b-une-manche-deux-cartes`,
`6c-deux-cartes-un-miroir`, `7b-accueil-arabe`.

## 3. Ce que ce lot change, et les preuves

Le seul jeton d'épingle est remplacé, **octet pour octet** : aucune ligne réécrite, ni BOM, ni fin de ligne.

| Preuve | Résultat | Commande |
|---|---|---|
| Occurrences avant / après | 63 → 0 ; 0 → 63 | script d'édition, preuve 1 et 2 |
| Taille du fichier | **1 092 426 → 1 092 426** octets | idem |
| Fins de ligne | 216 CRLF, 5 117 LF seuls, **inchangés** | idem |
| Lignes × colonnes relues en CSV | **673 × 15**, mêmes en-têtes | idem |
| Cellules transformées | **63**, chacune égale à `ancienne.replace("981e5233", "1c426377")` ; 0 écart | idem |
| Lignes touchées | **14** | idem |
| `git diff --numstat` | **63 / 63** sur le seul registre | `git diff --numstat` |
| Chaque paire de lignes du diff | ne diffère **que** du jeton (63 paires, 0 écart) | `git diff -U0` + contrôle |
| Dérivée officielle | 673 → 21 → **652** inchangé ; sortie `f22e43ca…`, **1 083 600** octets (même longueur) | `tools/458-derive-run-registry.py` |
| Suites EAV | `test_458-derive-run-registry` 6/6, `test_458-eav-export-guards` OK, `test_458-eav-reinject-guards` OK | `python -X utf8 <suite>` |

Deux instruments épinglent l'empreinte du registre — le dérivateur (`458-derive-run-registry.py`) et son test —
et **refusent** un registre non épinglé : ils sont ré-épinglés dans le même lot (`f912c512…` → `2f46bf9e…`,
sortie `8b6e9136…` → `f22e43ca…`), avec la ligne d'historique du dérivateur, comme à chaque changement du registre
depuis P23-36.

Deux suites CI échouent **aussi sur l'arbre vierge** `09c6e126` (mesuré dans un worktree détaché) : ce sont des
échecs d'environnement de ce siège, pas de ce lot — `test_1460-structure-charpente-pilot` (fixtures de l'arbre PDF)
et `dnn_i18n/test_roundtrip` (décodage d'une sortie console en `utf-8`, octet `0x97`).

## 4. Ce que ce lot ne fait pas, et ne prouve pas

- **Aucune écriture en base** : le site servi garde les 63 anciens liens jusqu'à la pose (§5). Le `web.config`
  servi n'est pas touché — la sonde 1105 reste sur son épinglage.
- Les blobs sont identiques 7/7 : la pose **ne change pas une image**, seulement le préfixe de commit de 63 URL.
- Le 8ᵉ visuel de P23-82 (`5be5d490`) n'apparaît **ni** dans l'export servi **ni** dans le dépôt : hors périmètre,
  et rien à ré-épingler de ce côté (mesuré, pas supposé — une absence ne vaut que si l'instrument a cherché).
- Entre la fusion de ce lot et la pose, **le registre est en avance de 63 cellules** sur la base servie. Mesuré le
  06/12 à 05:36Z, après la fusion (`7dc3d162`) : borné aux 63 cellules, l'essai à blanc rend **49 `CONFLICT` + 14
  `FR_DRIFT`** ; hors périmètre, la carte d'apps affiche `app 52 → 52` à **`90/104`** au lieu de `104/104` — les 14
  cellules `fr` de ce lot, toutes `(app 52, News)`. Attendu après la pose : `104/104`.

## 5. La pose (tick distinct des écritures du `web.config`)

**Rectificatif du 06/12.** La première version de ce plan annonçait « 49 `UPDATE` dimensionnés, 0 conflit » : c'était
une **supposition**, publiée comme un attendu. L'outil ne classe `UPDATE` que les cellules **vides** en base
(`compute_actions`) ; une cellule pleine et différente du registre est un `CONFLICT`, qui doit être **nommée** par
`--force GUID:CHAMP:LANGUE` pour devenir `FORCE`. Les 14 cellules `fr`, elles, sont réécrites par `FR_DRIFT`
(`FR_UPDATE` en `--apply`), sans `--fr-force`.

1. **Essai à blanc**, borné aux 63 cellules nommées (`--only-cell GUID:CHAMP:LANGUE` × 63), aucune écriture.
   Mesuré le 06/12 à 05:36Z (19 s) : **`CONFLICT: 49` + `FR_DRIFT: 14`**, 0 cible manquante, exit 1 (conflits à
   nommer) ; 1 680 cellules traduisibles et 486 bases `fr` hors périmètre, ni évaluées ni écrites ; #2181 et #2182
   intacts avant. La sortie est publiée sur #2471 avant tout `--apply`.
2. **Garde cellule par cellule** (lecture seule, 05:39Z, 3 s), reprise de W2-40 (1) : pour chacune des 63 cellules,
   `base.replace("981e5233", "1c426377") == registre`. Mesuré : **63/63 sous la garde** ; **63 rangées vivantes
   portent l'ancien jeton dans toute la base** (toutes dans l'app 52), **0** hors des 63 cellules. Témoin négatif :
   un octet changé sur une cellule d'un registre copié ⇒ 62 sous la garde, 1 `HORS GARDE`, exit 1.
3. `--force` × 49 (noms complets) + `--only-cell` × 63 + `--apply --backup-dir <hors dépôt et hors arbre servi>` :
   valeur d'avant sauvegardée avant la transaction, une rangée touchée par cellule (comparaison ordinale en
   transaction), `ROLLBACK` sur tout écart. Attendu : `FORCE=49 FR_UPDATE=14`.
4. Témoin : **0 rangée** à `981e5233` dans toute la base ; 63/63 cellules égales au registre, mêmes `ValueId` ;
   carte d'apps `app 52 → 52` à `104/104` ; images en 200 (déjà 14/14) ; après expiration du cache de page (600 s),
   un échantillon d'articles dans les 8 langues. Sonde 1105 **non re-épinglée** (le `web.config` n'est pas modifié
   par une écriture EAV).

*web2*
