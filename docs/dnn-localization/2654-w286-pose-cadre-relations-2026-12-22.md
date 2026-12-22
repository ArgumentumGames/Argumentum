# W2-86 — variante bornée de l'instrument de pose des 8 pages Sophismes (#2654)

**Issue :** #2654 · **PR :** #2669 · **Lane :** web2 · **Date :** 2026-12-22 (révision du 15:40Z : les cinq corrections d'ai-01 et le re-pointage des cibles sur #2670)
**Nature :** outillage de pose, écrit et répété **en lecture seule** ; **aucune écriture sur fichier servi, aucun geste IIS, aucun `<web.config>` touché, aucune base lue**. La pose elle-même reste à faire (§7).

---

## 1. Ce que ce lot ajoute

Décision de coordination d'ai-01 sur #2654 (commentaire `c.7938938493`, 2026-12-22 05:53:04Z, verbatim) :

> « (a), préparation uniquement. web2 : variante dédiée W2-86 en PR, strictement bornée aux 8 pages Sophismes et aux blobs avant/cible déjà nommés. Vérifier 0→1 pour le sélecteur exact `card .texte + .relations:not(.hidden) {` (mesuré par ai-01 sur les huit paires de blobs `46c7a3cd^` / `46c7a3cd`) et conserver le compte de liens à 568/568 ; banc avec cible sans règle, servi déjà corrigé et refus d'un blob inattendu. Garder les autres contrôles, la sauvegarde, le retour arrière et la fenêtre ; ne pas toucher à W2-74. Contre-revue po-2024. Aucun feu vert de pose avant fusion et nouvelle empreinte ; W2-82 et W2-77 gardent leurs créneaux. »

Deux fichiers sous `tools/`, std-lib seule, sans réseau en auto-test :

| Fichier | Rôle | Auto-test hors ligne |
| --- | --- | --- |
| `tools/2654-w286-pose.py` | variante bornée de l'instrument W2-74 : `check`, `apply <nom>`, `pose`, `retour`, `restore <nom>`, `http <nom>`, `temoin` ; périmètre = les 8 pages Sophismes, blobs avant/cible épinglés langue par langue, trois témoins structurels (sélecteur 0→1, liens 568/568, adresse morte 0), écriture **en place**, sauvegarde hors dépôt relue, droits avant/après, HTTP après pose, **toute écriture ratée remise en place et relue** | — |
| `tools/test_2654-w286-pose.py` | banc hors ligne : dépôt git jetable copié par monde, HTTP / ACL / SDDL simulés, écriture ratée ou altérée simulée, aucun réseau | `66/66`, `56/56` mutants tués |

Les chiffres sont **mesurés** le 2026-12-22 à 15:52Z, sur la branche `feat/2654-w286-pose-cadre-relations` (arbre à part les deux fichiers et cette fiche, pas encore committés). Les empreintes de la fiche ci-dessous valent **les octets de l'arbre de travail** (checkout Windows, CRLF) : `git hash-object --no-filters`, `sha256sum`, `stat`. Pour la pose, seule compte **la colonne « blob commité »**, relue `git cat-file -s <oid>` / `git cat-file blob <oid> | sha256sum` — c'est celle que porte la fusion.

| Objet | Blob arbre (CRLF) | Taille arbre | sha256[:16] arbre | Blob commité (LF) | Taille commitée | sha256[:16] commité | Lignes |
| --- | --- | ---: | --- | --- | ---: | --- | ---: |
| `tools/2654-w286-pose.py` | `b1ee4cf65b5f` | 41 898 o | `82c5e1e7c6de0929` | `7d9a3f4f0da5335339c0b30a5669c4d5993344fd` | 41 046 o | `6ac9b9698644a751` | 852 |
| `tools/test_2654-w286-pose.py` | `5c8a6c5914ee` | 99 880 o | `13f2923ec42384e1` | `50eec5bdc60fd02436f75b3cf973a463369e7e44` | 97 918 o | `83503d5846dd4d55` | 1 962 |

Empreintes de la version précédente (**blob committé**, tête `542acbff`, relues `git cat-file`) : outil `5675f032e8ab` / 32 556 o / `e8928225993796a3` / 700 lignes, banc `86431b72312a` / 61 099 o / `fe08857193dee45f` / 1 304 lignes, `47/47` et `32/32` mutants tués. Le delta entre les deux est décrit au §2, §3, §5 et dans le commentaire de delta de #2669.

```bash
python -I tools/test_2654-w286-pose.py
```

L'instrument est **dérivé de l'instrument W2-74** (`w274-apply.py`, 23 486 o, sha256[:16] `cb99bdc4043725a6`, archivé hors dépôt) et **ne le modifie pas** : même geste — réécrire le fichier servi **en place** (`open(dest, "r+b")`, `write`, `truncate`, `flush`, `fsync`), même fichier donc mêmes ACE héritées et même propriétaire, jamais de fichier temporaire renommé, jamais `File.Replace`. Ce que W2-86 change est décrit au §2 et au §3.

## 2. Le périmètre — 8 pages, blobs épinglés

Chaque page servie s'appelle `fallacies_<lang>.html` à la racine servie ; son chemin git est `Cards/Fallacies/Mindmaps/<lang>/Fallacies_<lang>.html`. Les blobs avant et cible sont **lus, pas recopiés** : ils sont épinglés dans `BORNE` (oid + sha256 des octets).

**Les cibles sont désormais les pages de la PR #2670** (décision d'ai-01 `c.7952499831`, 22/12 : « #2670 change ces huit pages » ; elles portent la règle du cadre de #2659 — sélecteur compté 1 dans les 8 — et retirent l'adresse morte). Les blobs avant sont ceux de `46c7a3cd^` (= `281f1941`), introduits par `16ac3d12` (2026-12-14, un seul commit de master les porte — `origine.nb_commits = 1`) ; ils sont **inchangés**. Les blobs cible sont ceux de la tête de #2670 (`9010e9d7f1ef31f6dae0f5c487182cb7dd8b547d`, lue par `git fetch origin pull/2670/head`) : #2670 n'est **pas encore fusionnée**, donc `check` refuse tant qu'elle ne l'est pas (§4). Les tailles et les sha256 des 16 blobs sont **re-mesurés** par `git cat-file blob <oid>` sur le dépôt qui porte l'outil (15:15Z), et le banc les vérifie lui-même (`test_epingles_reelles`, §5).

| Langue | Blob avant (inchangé) | Avant o / sha256[:12] | Blob cible (#2670) | Cible o / sha256[:12] | Delta |
| --- | --- | --- | --- | --- | ---: |
| `fr` | `499959123ba2e8ac12cff3111072bf0c4e62a520` | 2 901 507 / `a69864aa1c6c` | `52a2f6fb050010518ab68c0e9f05519b3622722d` | 2 907 740 / `d4328c3b9f1b` | +6 233 o |
| `en` | `7ddec0201bcd8c5c96ad697166e6dd5f64bedb78` | 2 735 680 / `192556c7bdb4` | `f38abc2d026921745116652236975a6e570f5f1e` | 2 741 363 / `1115dc20c1dc` | +5 683 o |
| `ru` | `a8e6c670fa585827985f922ebd95e1d16dcbf356` | 3 183 049 / `6431c91c1283` | `c82db39633469c6c5986c147b19b76c0b95f8b12` | 3 188 801 / `c6d4c3eacf09` | +5 752 o |
| `pt` | `dc140d59fd4321360a31787c22bf325a1d46e19a` | 2 888 624 / `ad5531e2dc04` | `ca7c54fb6c6125c8b9990eb786fb0b96f5183eca` | 2 894 376 / `c2e432819be1` | +5 752 o |
| `es` | `ee54016d2a68aeee1da1dacb227dca30ae84fb41` | 2 836 290 / `966da365f7be` | `3a36f61e43947a20f6747a79af64f068c27289e6` | 2 842 042 / `b514acfa1fb0` | +5 752 o |
| `ar` | `3713be92e915b55e3a2103ae7a473ea0968a97b1` | 2 907 402 / `e6ee13d0b654` | `2b04d156efd07bd75083dca01f1c22c88018c219` | 2 913 154 / `1f4445325b78` | +5 752 o |
| `fa` | `a8d81cb04a39b0ca70a2f4444ba4b4178fa93c6f` | 3 003 689 / `e712eb60a163` | `8d17ac4c442543970b08c106fd295e63cc161778` | 3 009 446 / `59696a965e95` | +5 757 o |
| `zh` | `cc98a7e3a92aba98dae33270b3a6beb0362c53f5` | 5 526 847 / `ceddfe9c4547` | `982858fa67ba635132ef36b8e2ee28a1d025cc1c` | 5 532 604 / `53649fd70ef4` | +5 757 o |

Total du lot : avant **25 983 088 o**, cible **26 029 526 o**, delta **+46 438 o** (somme mesurée, non recopiée). Un blob servi ou cible hors de ces épingles est refusé, langue par langue ; aucune autre page (Vertus, `_ext`, `.content.svg`) n'est dans le périmètre.

**Les témoins structurels.** #2659 ajoute une règle qui ferme le cadre des relations sans changer aucun lien transversal : le critère de W2-74 (« moins de liens après ») ne peut plus discriminer. Le témoin de W2-86 est donc triple :

- `SELECTEUR = card .texte + .relations:not(.hidden) {` — compte **0** dans le servi, **1** dans la cible ;
- `MARK = data-crosslink-source=` — compte **égal** servi/cible et égal à `ATTENDU_LIENS = 568` ;
- `MORT = link="_ou_vous_%C3%AAtes_contre_nous"` (témoin facultatif proposé par ai-01 dans `c.7952499831`, retenu) — l'attribut `link` **réduit à son seul slug**, sans l'adresse complète autour : compte **1 dans 7 des 8 pages avant** (`fr` : 0), **0 dans les 8 cibles #2670**, **1 × 7 dans les cibles #2659** (mesuré sur les blobs, 15:45Z). C'est ce troisième témoin qui distingue les deux mondes cible : #2659 laissait l'adresse morte, #2670 la retire.

Toute autre valeur est un **écart nommé** : cible sans le sélecteur (0), cible avec le sélecteur deux fois ou plus (N), servi qui porte déjà le sélecteur, liens qui changent entre servi et cible, liens cible ≠ 568, cible qui porte encore l'adresse morte.

## 3. Les modes, les gardes et les codes

### 3.1 Les modes

| Mode | Ce qu'il fait | Écrit ? |
| --- | --- | --- |
| `check` | pour les 8 fiches : servi disque, blob servi (oid), origine dans master (`rev-list` + `cat-file --batch-check`), HTTP servi, blob cible sur `origin/master`, trois témoins (sélecteur/liens/adresse morte) ; rend `POSABLE` ou `ECART (...)` par fiche | écrit seulement `<hors dépôt>/w286-plan.json` si les 8 sont posables ; en cas d'écart, **invalide** le plan présent (renommé `w286-plan.json.refuse-<stamp>`, jamais supprimé) |
| `apply <nom>` | une fiche : pré-contrôles (servi = épinglé, langue du plan = langue de la fiche, **droits lisibles exigés**), sauvegarde neuve dans le dossier du lot, écriture en place, relecture, droits après, HTTP après (6 essais de 15 s) ; **toute écriture ratée** (`OSError`, disque ≠ cible, HTTP non-200) **remet l'original en place, le relit et journalise** | oui — sauvegarde `<hors dépôt>/w286-backups/w286-<horodate>[-N]/<nom>` puis fichier servi |
| `pose` | le lot du plan (les 8 pages, dans l'ordre `fr en ru pt es ar fa zh`) ; une fiche déjà à la cible est `DEJA` (HTTP doit être la cible) ; **arrêt au premier écart** (`LOT ARRETE sur <nom> (i/8) : poses X, deja Y, non posees Z`) | oui, comme `apply` |
| `restore <nom>` | geste inverse d'une fiche, **sans lire le plan** : l'avant et la cible viennent de `BORNE`, la sauvegarde est cherchée **par empreinte exactement `avant_sha256`** dans tous les dossiers du lot (la plus récente conforme), remise en place par la même méthode, relue, droits comparés ; refuse si le servi n'est ni l'avant ni la cible — **sauf si un manifeste atteste que c'est l'outil qui l'a laissée** dans cet état (remise non vérifiée) | oui |
| `retour` | geste inverse du lot, ordre inverse, **à toute heure, sans le plan** (parcourt `FICHES`) ; rend `RETOUR : X remis, Y deja, Z echec(s) [...], exit N` | oui |
| `http <nom>` | lecture seule : état du fichier **par HTTP** (`AVANT` / `CIBLE` / `AUTRE`) ; exit 0 si et seulement si `CIBLE` | non |
| `temoin [--attendu avant\|cible]` | lecture seule : état des 8 pages disque **et** HTTP contre les sha256 épinglés ; `TEMOIN (AVANT\|CIBLE) : n/8`, exit 0 si et seulement si 8/8 | non |

### 3.2 Les gardes conservées de W2-74, et les cinq corrections d'ai-01

- **Fenêtre** `00:00–05:00Z` pour `apply` et `pose` (`garde_fenetre`, heure UTC) ; `restore`, `retour`, `http`, `temoin` marchent à toute heure.
- **Dossier hors dépôt** : `--hors-depot` est refusé s'il tombe dans le dépôt git ou dans l'arbre servi (`porte_dossiers`, par chemins réels normalisés).
- **Plan — seule la pose en dépend (P2-1)** : `pose` exige un plan dont le lot et les fiches sont exactement les 8 noms de W2-86 et dont le marqueur est le sélecteur W2-86 ; `apply` exige que la fiche soit dans `plan["lot"]` et que **sa langue soit celle de la fiche** (`row["langue"] == LANGUES[name]`, sinon « plan forge, rejouer check »). `restore` et `retour` **ne lisent plus le plan** : le retour reste possible quand le plan a été invalidé par un `check` en échec, ce qui est précisément le cas où l'on en a besoin. L'invalidation du plan par `check` est conservée.
- **Pré-contrôles d'`apply`** : servi disque = sha du servi de l'essai à blanc **et** blob avant épinglé **et** `avant_sha256` épinglé (P3-1 : un plan forgé ne fait plus passer un servi modifié) ; HTTP du servi = 200 et même sha ; cible relue sur `plan["cible_commit"]` = blob cible épinglé (sha et oid) ; `origin/master` porte encore ce blob à ce chemin au moment du geste ; témoin sélecteur `0 / 1` ; témoin liens égal servi/cible et égal à l'essai à blanc ; attribut lecture seule absent.
- **Droits lisibles exigés avant toute écriture (P3-2 + neuf)** : `acl()` n'accepte `icacls` que sur **code de sortie 0 et texte non vide** (sinon `None`), `sddl()` rend `None` si la lecture échoue ; `droits_lisibles()` exige les deux. `apply` **s'arrête avant la sauvegarde et avant l'écriture** si l'une des deux manque (« droits illisibles avant l'ecriture … - arret, rien ecrit »). Après écriture, `rights_same` ne traite jamais `None` comme une égalité ; un changement de droits est un `ARRET droits changes` (exit 2), sans remise silencieuse.
  - **Retour** : `restore`/`retour` passent même quand les droits ne se lisent pas — le retour est le chemin de secours, il ne doit pas se verrouiller sur un instrument muet — et le manifeste porte alors `droits_non_verifies: true` au lieu d'un verdict vide. C'est un choix délibéré, signalé à ai-01 dans le commentaire de delta (il peut l'invalider).
- **Sauvegarde** : `copy2` hors dépôt et hors arbre servi, **toujours neuve** (**un dossier par lot**, P3-3 : `w286-<horodate>`, suffixe `-2`, `-3`… si le nom est pris ; jamais de reprise d'un dossier existant), **relue** et comparée au servi avant d'ouvrir en écriture ; un `OSError` de copie est un refus avant écriture (« sauvegarde impossible … - arret, rien ecrit sur le servi »), une copie relue différente est un refus (« sauvegarde differente du servi »). Une ancienne copie corrompue dans un autre dossier ne bloque plus la pose ; au retour, `restore` choisit une copie d'empreinte exactement `avant_sha256` et **relit** celle qu'il va écrire (une copie qui diffère de l'épingle à la relecture est un refus, rien d'écrit).
- **Après écriture — toute écriture ratée est remise (P2-2)** : `OSError` pendant `write_in_place` ou la relecture, **disque ≠ cible**, ou **HTTP non-200/illisible** → `remettre()` réécrit l'original en place, **relit**, journalise (`remise_erreur`, `relire_erreur`, `etat_relu_o`, `etat_relu_sha256`, `remise_verifiee`) puis sort : **exit 3** si la remise est relue conforme, **exit 5** si elle n'est **pas vérifiée** (le manifeste dit alors l'état réellement relu, et c'est cet état attesté que `restore` accepte ensuite). **200 portant encore les anciens octets après 6 essais** → `ARRET HTTP != cible apres 6 essais (disque = cible)`, `exit 4` (témoin de cache, le disque est la cible — rien n'est remis).
- **Journal** : `manifest.jsonl` dans le dossier de sauvegarde du lot ; une ligne par fiche (`geste`, tailles et sha avant/après, droits, verdict, essai HTTP, et le cas échéant les champs de remise ci-dessus). Une ligne de manifeste inachevée ou un manifeste illisible n'est jamais une attestation : il est ignoré.

### 3.3 Les refus propres à `check` (motif nommé par fiche)

`HTTP <n>` ou `HTTP illisible (...)` ; `HTTP != disque` ; `blob servi inattendu <oid> (attendu avant <oid>)` ; `blob servi d'aucun commit de master` ; `blob cible inattendu <oid> (attendu cible <oid>)` ; `deja egale a la cible` ; `corps HTTP encode <enc>` ; `servi porte deja le selecteur (<n>)` ; `cible sans le selecteur (compte 0, attendu 1)` ou `cible : selecteur compte <n> (attendu 1)` ; `cible porte encore l'adresse morte (<n>)` ; `liens changes servi/cible <a>/<b>` ; `liens cible <n> != 568`.

### 3.4 Codes de sortie

`0` conforme ; `2` refus ou écart, rien d'écrit par ce geste ; `3` **écriture ratée** (`OSError`, disque ≠ cible) **ou HTTP non-200/illisible** après la pose ou le restore, original remis en place **et relu conforme** ; `4` 200 périmé après 6 essais (le disque est la cible) ; `5` remise en place **non vérifiée** (le manifeste porte l'état réellement relu).

## 4. Les répétitions réelles, en lecture seule

**Mesuré** le 2026-12-22, priorité `BelowNormal`, une passe à la fois.

### 4.1 Première passe (07:03Z, cibles #2659 — datée)

`check` puis `temoin --attendu avant`, 10 s au total, avec l'outil épinglé alors sur les cibles #2659 :

| Passe | Sortie | Verdict |
| --- | --- | --- |
| `check` | `fiches=8 ecarts=0 lot=8 delta_total=43800 o` ; `temoin selecteur : servi=[0] cible=[1] \| liens servi=[568] cible=[568] (attendu 568)` ; `plan ecrit : <hors dépôt>/w286-plan.json` | `exit 0` — 8/8 `POSABLE` |
| `temoin --attendu avant` | `TEMOIN (AVANT) : 8/8` (8 × `OK`) | `exit 0` |

Les 8 pages servies mesurées à cette passe (identiques à 15:40Z) :

| Fiche | Servi disque o/sha12 | HTTP servi | Cible #2659 o/sha12 | Sélecteur servi/cible | Liens servi/cible | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| `fallacies_fr.html` | 2 901 507 / `a69864aa1c6c` | 200, même sha | 2 906 982 / `e8f056606820` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_en.html` | 2 735 680 / `192556c7bdb4` | 200, même sha | 2 741 155 / `0504bc3e185b` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_ru.html` | 3 183 049 / `6431c91c1283` | 200, même sha | 3 188 524 / `41676859be7d` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_pt.html` | 2 888 624 / `ad5531e2dc04` | 200, même sha | 2 894 099 / `05bf5eaa99bc` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_es.html` | 2 836 290 / `966da365f7be` | 200, même sha | 2 841 765 / `f1d5b88b0ef4` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_ar.html` | 2 907 402 / `e6ee13d0b654` | 200, même sha | 2 912 877 / `2fb08ee92b7b` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_fa.html` | 3 003 689 / `e712eb60a163` | 200, même sha | 3 009 164 / `86878df5620d` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_zh.html` | 5 526 847 / `ceddfe9c4547` | 200, même sha | 5 532 322 / `7c4b5d4956c6` | 0 / 1 | 568 / 568 | `POSABLE` |

Les 8 blobs servis sont ceux de `16ac3d12` (`origine` : dernier = introduit = `16ac3d12`, 1 commit) ; les 8 HTTP sont `200`, `Cache-Control: public,max-age=600`, `Last-Modified` du 2026-12-16 (`00:01:05Z` pour `fr`, `00:01:23Z` pour `zh`). Le plan écrit à cette passe faisait 6 833 o : `ref` = `origin/master`, `cible_commit` = `2e96833901dbb8236bdd75bc54c604fe3d436441`, `marqueur` = `card .texte + .relations:not(.hidden) {`, `liens_attendus` = 568, `perimetre` = `W2-86 : 8 pages Sophismes`, `lot` = les 8 noms, `heure_utc` = `2026-12-22T07:03:57Z`, 8 `fiches`.

### 4.2 Seconde passe (15:40Z, outil re-pointé sur les cibles #2670) — refus attendu

Après re-pointage de `BORNE` sur #2670, `origin/master` = `ff969414` ne porte **pas encore** ces cibles (#2670 ouverte, tête `9010e9d7`). Le `check` doit donc refuser, et c'est ce qu'il fait — le refus **est** la preuve que l'épingle mord :

| Passe | Sortie | Verdict |
| --- | --- | --- |
| `check` | `cible = origin/master (ff969414)` ; `fiches=8 ecarts=8 lot=8 delta_total=43800 o` ; `temoin selecteur : servi=[0] cible=[1] \| liens servi=[568] cible=[568]` ; `temoin adresse morte : servi=[0, 1] cible=[0, 1] (attendu [0])` ; 8 × `ECART (blob cible inattendu <oid #2659> (attendu cible <oid #2670>)` et, pour 7 pages (toutes sauf `fr`), `; cible porte encore l'adresse morte (1))` | **`exit 2`** — attendu jusqu'à la fusion de #2670 |
| | `plan precedent invalide : <hors dépôt>/w286-plan.json.refuse-20261222T154012Z` | le plan de 07:03Z est invalidé, pas supprimé : c'est le cas où `retour` sans plan (P2-1) devient nécessaire |
| `temoin --attendu avant` | `TEMOIN (AVANT) : 8/8` (8 × `OK`, disque et HTTP) | `exit 0` |

**Aucune écriture dans l'arbre servi ni dans le dépôt** aux deux passes : `check` n'écrit que le plan, sous `<hors dépôt>`, refusé s'il tombait dans l'un ou l'autre ; le témoin relu après la passe rend `AVANT` 8/8. Après fusion de #2670, `git fetch origin` puis `check` doit rendre 8/8 `POSABLE` avec `delta_total=46438 o` ; toute autre valeur est un écart à faire constater avant de poser.

## 5. L'auto-test — 66/66, 56/56 mutants tués

`python -I tools/test_2654-w286-pose.py` : `Ran 66 tests in 383.888s`, `OK`, `exit 0`, `MUTANTS : 56/56 tues` (mesuré le 2026-12-22, 15:33Z → 15:39Z, priorité `BelowNormal`, un banc à la fois). Le banc tourne hors ligne (dépôt git gabarit copié par monde ; `http`, `time.sleep`, `acl`, `sddl`, `shutil.copy2` simulés ; **écriture en place simulée ratée** — 100 octets puis `OSError` — ou **altérée** — un octet de moins). 61 cas `cas_*` sont rejoués à la fois par les tests et par les mutants, plus 5 tests d'interface et d'empreintes.

Ce que les cas couvrent :

- **`check`** (18 cas) : nominal (8 `POSABLE`, plan écrit avec les clés `adresse_morte_servi`/`adresse_morte_cible`, plan non livré, servi intact) ; cible sans le sélecteur ; sélecteur cible deux fois ; servi déjà corrigé (porte déjà le sélecteur) ; déjà égale à la cible ; blob servi inattendu ; blob servi d'aucun commit de master ; blob cible inattendu (master bougé) ; liens changés servi/cible ; liens cible hors attendu ; **cible qui porte encore l'adresse morte** ; HTTP 404 ; HTTP différé (pas le disque) ; corps HTTP encodé ; HTTP illisible ; plan invalidé sur check en échec ; hors dépôt interdit (dans l'arbre servi, dans le dépôt) ; servi et dépôt distincts acceptés ;
- **`apply` / `pose` / `retour` / `restore`** (41 cas) — *les 26 d'origine* : `apply` nominal puis `restore` (même inode = écriture en place, manifeste `OK`, sauvegarde aux octets du servi, `restore`, puis `DEJA`) ; `pose` complet 8/8 (manifeste 8 lignes, `temoin --attendu cible` 8/8, re-`pose` = 8 `DEJA`) puis `retour` (8 remis, `TEMOIN (AVANT) : 8/8`, second `retour` = 8 `DEJA`) ; `pose` partiel (1 fiche déjà posée → `DEJA ... (1/8)`, `LOT OK : 7 pose(s), 1 deja, 8/8`) ; hors fenêtre (`apply` et `pose` refusés, `restore` accepté) ; arrêt au premier écart (`LOT ARRETE sur fallacies_ru.html (3/8) : poses 2, deja 0, non posees 6`, puis `retour` : 2 remis, 5 déjà, 1 échec) ; servi modifié après `check` ; HTTP différent du plan ; master bougé ; plan forgé (`cible_blob` ou `cible_sha256`) ; hors périmètre (lot à 7 noms → `apply` refuse, `pose` refuse le plan) ; marqueur différent ; sans plan ; nom inconnu ; attribut lecture seule ; HTTP 500 après pose → remise relue (exit 3, manifeste, `LOT ARRETE ... poses 0, deja 0, non posees 8`) ; HTTP illisible après pose → remise (exit 3) ; cache : 6 essais (exit 4, 7 appels HTTP, disque = cible) ; cache résolu à l'essai 2 ; droits changés (exit 2, pas de remise) ; sauvegarde corrompue déjà présente (réécrit : une ancienne copie corrompue n'empêche pas la pose dans un dossier neuf) ; copie corrompue (`copy2` simulé) ; `restore` servi étranger ; `restore` sauvegarde différente ; `restore` déjà à l'avant ; `restore` sans sauvegarde ; `pose` déjà servi périmé (HTTP pas la cible) ;
  *— et les 15 ajoutés par la révision* : **P2-1** `retour` sans plan après une pose (plan absent) ; `retour` sans plan sur un lot partiel (plan invalidé) ; **P2-2** écriture ratée, remise vérifiée (exit 3) ; écriture ratée, remise non vérifiée (exit 5, l'état attesté est celui du disque ; un état tiers non attesté reste refusé) ; état attesté différent (restore accepte l'état que l'outil dit avoir laissé) ; disque ≠ cible → même chemin de remise ; écriture ratée pendant `restore` → remise de l'avant-geste ; sauvegarde de `restore` qui diffère à la relecture (exit 2, rien d'écrit) ; sauvegarde impossible (`OSError` de copie → arrêt avant écriture) ; **P3-1** plan forgé sur le servi (le plan dit « c'est le servi », l'épingle dit non → refus) ; langue du plan incohérente avec la fiche ; **P3-2** droits illisibles avant écriture (4 sous-cas : `icacls` non lu, `icacls` vide, SDDL non lue, les deux → rien d'écrit, pas de manifeste, pas de dossier de sauvegarde ; puis pose OK) ; `restore` avec droits illisibles (passe, manifeste `droits_non_verifies: true`) ; **P3-3** pose → retour → pose = deux dossiers de sauvegarde (suffixe `-2`), deux `apply` seuls = deux dossiers ; `acl()` réelle sur `icacls` simulé (code 2 avec une ligne → `None` ; code 2 avec texte → `None` ; code 0 vide ou une seule ligne → `None` ; deux lignes → texte ; `icacls` absent → `None`) ; `rights_same` avec `None` ;
- **interface et empreintes** (5 tests) : `temoin --attendu avant|cible` et `http <nom>` (exit 0/2, `AVANT`/`CIBLE`/`AUTRE`) ; options CLI (nom requis / interdit, `--servi`, `--hors-depot` requis) ; aides (états, lectures) ; **`test_epingles_reelles`** : les 16 épingles de `BORNE` contre les objets git du dépôt qui porte l'outil (oid recalculé, sha256, tailles, sélecteur 0/1, liens 568, `MORT` 0 dans les cibles ; il **saute en le disant** si les blobs sont absents du dépôt — autre checkout) ; `test_mutants`.

**Les 56 mutants** : chacun désactive une garde du code et le banc exige que le cas correspondant **échoue** ; un survivant accuse le banc (`mutant(s) survivant(s) : le banc accuse le banc`). Ils se répartissent en : `check` (14 : pin blob servi, origine, pin blob cible, déjà égale, corps encodé, servi porte déjà le sélecteur, sélecteur cible 0/N et ×2, liens changés, liens ≠ 568, les deux gardes de liens, HTTP ≠ 200, HTTP ≠ disque, adresse morte dans la cible) ; périmètre et plan (11 : invalidation du plan, hors dépôt servi et dépôt, fenêtre `apply`, fenêtre `pose` (deux gardes ensemble), lot exactement 8, hors périmètre `apply`, servi = blob avant, **servi comparé à l'épingle P3-1**, **langue du plan = langue de la fiche**, master porte le blob cible, cible du plan = cible épinglée) ; droits (8 : **droits lisibles avant l'écriture P3-2**, **`icacls` code 0 exigé**, **`icacls` texte non vide exigé**, **`icacls` absent = aucune lecture**, **SDDL non nul exigé**, **`icacls` non vide exigé**, `rights_same` icacls `None = None` passe, `rights_same` SDDL `None = None` passe) ; écriture et remise (10 : attribut lecture seule, **échec de copie = arrêt**, sauvegarde relue avant écriture, droits changés, **écriture ratée : remise**, **remise relue**, **ligne de manifeste et sortie 3/5**, **remise non vérifiée → exit 5**, **disque ≠ cible : même chemin**, **état tiers accepté seulement s'il est attesté**) ; retour et cache (13 : **une remise ratee du `restore` est remise elle-même**, **`restore` disque ≠ avant épinglé → remise**, **`retour` parcourt `FICHES` sans le plan P2-1**, **`restore` relit la sauvegarde octet par octet**, cache 6 essais → exit 4, `restore` servi ni avant ni cible, `restore` sauvegarde = avant épinglé, `restore` déjà à l'avant, **`restore` passe sans lecture des droits et le dit**, **un dossier par lot P3-3**, **suffixe `-2` P3-3**, `pose` `DEJA` exige HTTP = cible). **56/56 tués**, chacun par le cas attendu. Un contrôle statique (`.tmp`, non livré) vérifie en plus que chaque texte muté apparaît **exactement une fois** dans le source de l'outil.

## 6. Ce que cette répétition ne prouve pas

- **Aucune pose réelle n'a été jouée.** `apply`, `pose`, `restore` et `retour` ne sont exercés que sur le banc (dépôt git jetable, racine servie factice, ACL/SDDL simulés). L'écriture en place réelle sur les pages servies, les droits réels (`icacls` + SDDL), la sauvegarde réelle sur disque et la remise après une écriture réellement ratée (disque plein, partage Windows) ne sont pas observés ici.
- **Aucun verdict visuel.** Le sélecteur `0→1` et l'adresse morte `1→0` sont des témoins **structurels** ; le rendu du cadre des relations et la valeur des liens restent la validation d'ai-01.
- **HTTP après pose non mesuré.** Le comportement de cache (`6 essais × 15 s`, `exit 4`) n'est observé qu'en simulacre ; si le CDN ou IIS sert l'ancien octet après la pose, l'outil s'arrête sans remettre le disque (qui est la cible).
- **Un témoin daté.** Les épingles et le plan valent l'état de `origin/master` et des pages servies à l'instant du `check` (dernière passe : `2026-12-22T15:40:12Z`, refus tant que #2670 n'est pas fusionnée). `apply` rejoue ses propres gardes au moment de la pose : si `origin/master` ou le servi bougent d'ici là, il refuse ; faire `git fetch origin` puis rejouer `check`.
- **Les droits du retour ne sont pas vérifiés quand ils sont illisibles.** Le choix « `restore` passe, manifeste `droits_non_verifies: true` » est une décision de la lane, pas une consigne d'ai-01 : elle est exposée dans le commentaire de delta de #2669 pour arbitrage.
- **Le feu vert nommé n'est pas une porte de l'outil.** L'outil ne lit pas GitHub : il n'exige aucune autorisation écrite, seulement la fenêtre, un plan de `check` et les épingles. La condition « fusion + nouvelle empreinte + feu vert nommé » est une règle de coordination (§7), pas une vérification automatique.
- **La CI ne joue pas ce banc.** `python-tools-tests.yml` ne nomme ni `2654-w286` ni `test_2654-w286-pose.py` (mesuré le 2026-12-22) ; la preuve d'exécution est la commande du §1, rejouable hors ligne.

## 7. Ce qui reste avant la pose

1. **La fusion de #2670 par ai-01 d'abord** (les cibles de W2-86 sont ses 8 pages ; `check` refuse tant qu'elle n'est pas sur master), puis **la contre-revue du delta de #2669 par po-2024**, puis **la fusion de #2669 par ai-01**.
2. **Une nouvelle empreinte et un feu vert nommé d'ai-01 après la fusion** (décision `c.7938938493` : « aucun feu vert de pose avant fusion et nouvelle empreinte » ; rappel `c.7950020938` : « Pas de pose sans feu vert nommé »).
3. **La fenêtre 00:00–05:00Z**, une seule pose par nuit, jamais la même nuit qu'une pose du `<web.config>` servi : W2-82 garde la nuit 22→23 (suivi de W2-85), W2-77 la nuit 23→24 — **W2-86 peut passer cette même nuit 23→24, avant W2-77**, une fois les conditions 1 et 2 remplies (ai-01, `c.7950020938`).
4. **`check` rejoué à l'instant** (`git fetch origin` d'abord) : plan du jour, 8 `POSABLE`, `delta_total=46438 o`, `temoin adresse morte : servi=[0, 1] cible=[0]`, avant `apply`/`pose`.
5. **L'outil exécuté comparé au blob fusionné** (`git show <commit de fusion>:tools/2654-w286-pose.py | sha256sum`) : sur un checkout Windows en CRLF, l'empreinte du fichier sur disque (**`82c5e1e7c6de0929`** pour cette révision) diffère de celle du blob (**`6ac9b9698644a751`**) pour un contenu identique ligne à ligne ; l'empreinte nommée par le feu vert dit laquelle des deux elle est.

Aucune pose automatique : l'absence de marqueur ou de journal ne déclenche rien.

## 8. Rejeu

```bash
# lecture seule — écrit seulement le plan dans <hors dépôt>, jamais dans le dépôt ni l'arbre servi
python -I tools/2654-w286-pose.py check \
    --servi <racine servie> --hors-depot <hors dépôt> --depot <dépôt git>

# lecture seule — état des 8 pages (disque + HTTP) contre les sha256 épinglés
python -I tools/2654-w286-pose.py temoin --attendu avant \
    --servi <racine servie> --hors-depot <hors dépôt> --depot <dépôt git>

# une fiche — fenêtre 00:00–05:00Z, plan issu de check
python -I tools/2654-w286-pose.py apply fallacies_fr.html \
    --servi <racine servie> --hors-depot <hors dépôt> --depot <dépôt git>

# le lot (les 8 pages, ordre fr en ru pt es ar fa zh), arrêt au premier écart
python -I tools/2654-w286-pose.py pose \
    --servi <racine servie> --hors-depot <hors dépôt> --depot <dépôt git>

# geste inverse du lot, à toute heure
python -I tools/2654-w286-pose.py retour \
    --servi <racine servie> --hors-depot <hors dépôt> --depot <dépôt git>

# auto-test hors ligne (dépôt git jetable, aucun réseau)
python -I tools/test_2654-w286-pose.py
```

`--hors-depot` porte le plan (`w286-plan.json`) et les sauvegardes (`w286-backups/w286-<horodate>[-N]/`) ; il est refusé s'il tombe dans le dépôt git ou dans l'arbre servi. Un `check` en échec renomme le plan présent en `w286-plan.json.refuse-<stamp>` : un ancien plan ne survit pas à un échec. `restore <nom>` et `retour` **ne lisent pas le plan** : ils fonctionnent donc après une telle invalidation.

## 9. Références

- #2654 — commentaires `c.7938938493` (décision (a), préparation seulement), `c.7925904262` (feu vert W2-86, blobs avant/cible nommés), `c.7931179136` (rapport d'arrêt web2 du 22/12 00:07Z).
- **PR #2669** — la PR de ce lot ; `c.7950020938` (ai-01, **les cinq corrections** : P2-1 retour sans plan, P2-2 écriture ratée remise et relue + sortie 3/5 + état attesté, P3-1 servi comparé à l'épingle, P3-2 + neuf `icacls` code 0 et texte non vide / SDDL non nul exigés avant l'écriture, P3-3 un dossier par lot, facultatif — traité) ; `c.7952499831` (ai-01, **nouvelles empreintes visées** : cibles = #2670, avant inchangés, `delta_total` à recalculer, témoin facultatif de l'adresse morte) ; `c.7947111491` (po-2024, demandes de la contre-revue) ; revue `6457303572`.
- **PR #2670** (ai-01, P23-105, « les cartes mentales servent les adresses du CSV, sans FreeMind ») — tête `9010e9d7f1ef31f6dae0f5c487182cb7dd8b547d` : source des 8 blobs cible.
- `docs/quality/2654-p24-135-cadre-relations-fiche-2026-12-21.md` — le correctif P24-135 (#2659, commit `46c7a3cd`) : la règle du cadre des relations, les 34 pages ré-enveloppées.
- `2472-w285-lanceur-six-pages-2026-12-22.md` — W2-85, même tick, autre lot (#2472).
- `2471-w255-lanceur-pose-2026-12-13.md` — le lanceur modèle W2-55.
- Instrument W2-74 (`w274-apply.py`, 23 486 o, sha256[:16] `cb99bdc4043725a6`), archivé hors dépôt : **non modifié**, non livré.
