# W2-52 — ré-épingler les 63 liens d'images servis sur `1c426377`

**Issue :** #2471 (grain W2-52, pool #458) · **Lane :** web2 · **Date :** 2026-12-06
**Nature :** registre + ré-épinglage des instruments qui l'épinglent ; **pose en base effectuée le 06/12 à 10:27Z (§6)**, sans geste IIS ni écriture du `web.config`.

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

- **Ce lot n'écrit pas en base** : le site servi a gardé les 63 anciens liens jusqu'à la pose (§6). Le `web.config`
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
   **L'outil lit le registre de course dérivé** (`--registry` = la sortie de `tools/458-derive-run-registry.py`,
   `f22e43ca…`, 652 lignes), jamais la source (673 lignes) : la source porte les 21 lignes que le dérivateur retire,
   et un blanc lancé sur elle diffère du relevé dès sa première ligne — mesuré le 06/12 à 10:06Z (§6.1).
2. **Garde cellule par cellule** (lecture seule, 05:39Z, 3 s), reprise de W2-40 (1) : pour chacune des 63 cellules,
   `base.replace("981e5233", "1c426377") == registre`. Mesuré : **63/63 sous la garde** ; **63 rangées vivantes
   portent l'ancien jeton dans toute la base** (toutes dans l'app 52), **0** hors des 63 cellules. Témoin négatif :
   un octet changé sur une cellule d'un registre copié ⇒ 62 sous la garde, 1 `HORS GARDE`, exit 1.
3. `--force` × 49 (noms complets) + `--only-cell` × 63 + `--apply --backup-dir <hors dépôt et hors arbre servi>` :
   valeur d'avant sauvegardée avant la transaction, une rangée touchée par cellule (comparaison ordinale en
   transaction), `ROLLBACK` sur tout écart. Attendu : `FORCE=49 FR_UPDATE=14`. **Répétition d'abord** : le même
   blanc, avec les 49 `--force`, doit annoncer `49 ECRASEMENT(S) NOMME(S)` et `VERDICT: plan coherent, pret pour
   --apply` (sortie 0) avant tout `--apply`.
4. Témoin : **0 rangée** à `981e5233` dans toute la base ; 63/63 cellules égales au registre, mêmes `ValueId` ;
   carte d'apps `app 52 → 52` à `104/104` ; images en 200 (déjà 14/14) ; après expiration du cache de page (600 s),
   un échantillon d'articles dans les 8 langues. Sonde 1105 **non re-épinglée** (le `web.config` n'est pas modifié
   par une écriture EAV).

## 6. La pose, telle que jouée (06/12)

Autorisée par ai-01 pour le tick de 10:47 (heure locale), tick distinct des écritures du `web.config`. Jouée par un
lanceur gardé, hors dépôt (scratch de la lane, non commité) : les portes ci-dessous sont rejouées à l'instant et
comparées **ligne à ligne** au relevé publié (ligne d'horloge ôtée) ; un écart arrête et rien n'est écrit ;
l'écriture est le fait de l'outil seul. Les heures sont UTC, lues sur l'horloge du lanceur. Les relevés sont
publiés sur #2471 : le rejeu (`7455854466`), la pose (`7455978511`).

### 6.1 Un écart d'instrument avant la pose (10:06Z)

Au premier rejeu, le lanceur a donné à l'outil la **source** (673 lignes) au lieu du registre de course (652). La
porte s'est fermée sur la première ligne du blanc (`673 lignes, 1 813 cellules` contre `652 / 1 729`) et sur l'app 33
(`157/175` contre `157/157`). Rien n'a été écrit ; sur le périmètre des 63 cellules, ce blanc était déjà identique au
relevé. Le lanceur corrige et épingle : **porte 0** = registre de course dérivé à l'instant, empreinte égale à celle
du relevé ; **porte 0b** = les 63 cellules sont identiques dans la source et dans le dérivé.

### 6.2 Les portes (MESURÉ, 10:26:32Z → 10:27Z ; une première fois en lecture seule, 10:23:46Z → 10:24:37Z)

| Porte | Résultat |
|---|---|
| 0 — registre de course | source `2f46bf9e2123e884` (1 092 426 o) → dérivé `f22e43ca4197f0af` (1 083 600 o) = celui du relevé |
| 0b — cellules | 63/63 identiques entre source et dérivé ; liste des 63 = celle du relevé (`e02c49d0e155c6ba`) |
| état d'avant (base relue) | 63 cellules, 0 égale au registre, 0 absente ; **63** rangées à `981e5233` (app 52), **0** à `1c426377` |
| A — blanc borné | **52 lignes identiques** au relevé : `CONFLICT: 49`, `FR_DRIFT: 14` |
| B — garde cellule par cellule | **6 lignes identiques** au relevé : `{'GARDE_OK': 63}` |
| C — répétition (le blanc + les 49 `--force`) | `49 ECRASEMENT(S) NOMME(S)`, 49/49 de même longueur base = registre ; `VERDICT: plan coherent, pret pour --apply`, sortie 0 |

### 6.3 L'écriture (MESURÉ, 10:27:41Z)

`COMMIT OK: INSERT=0 UPDATE=0 FORCE=49 FR_UPDATE=14 ; relecture in-tx conforme ; #2181 identique ; #2182=7/7` —
`preservation APRES identique a AVANT: True` — sortie 0. Sauvegarde écrite avant la transaction : 6 fichiers (plan,
charge utile, valeurs d'avant des 49 écrasements et des 14 bases `fr`, rapport FR, résultat), hors dépôt et hors
arbre servi.

### 6.4 Les témoins — la base relue après (MESURÉ)

| Témoin | Avant | Après |
|---|---|---|
| Cellules égales au registre de course | 0/63 | **63/63**, mêmes `ValueId` (63/63), 0 absente |
| Rangées vivantes portant `981e5233`, dans toute la base | 63 (app 52) | **0** |
| Rangées vivantes portant `1c426377`, dans toute la base | 0 | **63** (app 52) |
| Blanc borné aux 63 cellules | `CONFLICT: 49`, `FR_DRIFT: 14` | `SKIP_SAME: 49`, `FR_SAME: 14`, 0 écriture restante |
| Carte d'apps, `app 52 → 52` | `90/104` | **`104/104`** |
| `web.config` servi | 75 125 o | **inchangé** (même taille, même empreinte, même date de modification) |

Le compte des rangées se re-mesure sans instrument de la lane :

```sql
SELECT e.AppId, COUNT(*) FROM TsDynDataEntity e
JOIN TsDynDataValue v ON v.EntityId = e.EntityId
JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId AND a.TransDeletedId IS NULL
WHERE e.TransDeletedId IS NULL AND CONVERT(nvarchar(max), v.Value) LIKE N'%981e5233%'
GROUP BY e.AppId;   -- attendu : aucune rangee ; le meme compte sur 1c426377 : app 52, 63
```

### 6.5 Le servi (MESURÉ, 10:29:08Z, lecture seule sur l'origine) — pas encore visible, c'est attendu

- Images : 7/7 en 200 à `1c426377`, 7/7 à `981e5233`, corps identiques 7/7 — aucune image ne change.
- Pages d'article, 8 langues : 64/64 en 200 ; **56 portent encore l'ancien jeton (168 occurrences), 0 le nouveau**.
  Le processus de l'application (né le 05/12 à 11:02:23Z) n'a pas redémarré depuis la pose : la base est en avance
  sur le servi jusqu'au recyclage naturel de l'app-domain (DÉRIVÉ : ≈ 06/12 16:02Z). Aucun recyclage forcé.
- Sonde 1105 après la pose, avec le contrôle du `web.config` servi : sortie 0, **51 contrôles verts, 0 rouge**,
  « tous les contrôles durs passent » ; fichier servi 75 125 o, taille attendue. Sonde **non ré-épinglée**.

## 7. Ce qui reste

- **Témoin servi définitif**, après le recyclage naturel de l'app-domain (tick de 20:47) : sur le même échantillon
  (8 langues × 8 pages), 0 occurrence de `981e5233` et 168 de `1c426377`. Tant qu'il n'est pas pris, la pose est
  **posée en base, non attestée servie**.

*web2*
