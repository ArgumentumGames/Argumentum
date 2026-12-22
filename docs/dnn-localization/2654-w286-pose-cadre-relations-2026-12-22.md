# W2-86 — variante bornée de l'instrument de pose des 8 pages Sophismes (#2654)

**Issue :** #2654 · **Lane :** web2 · **Date :** 2026-12-22
**Nature :** outillage de pose, écrit et répété **en lecture seule** ; **aucune écriture sur fichier servi, aucun geste IIS, aucun `<web.config>` touché, aucune base lue**. La pose elle-même reste à faire (§7).

---

## 1. Ce que ce lot ajoute

Décision de coordination d'ai-01 sur #2654 (commentaire `c.7938938493`, 2026-12-22 05:53:04Z, verbatim) :

> « (a), préparation uniquement. web2 : variante dédiée W2-86 en PR, strictement bornée aux 8 pages Sophismes et aux blobs avant/cible déjà nommés. Vérifier 0→1 pour le sélecteur exact `card .texte + .relations:not(.hidden) {` (mesuré par ai-01 sur les huit paires de blobs `46c7a3cd^` / `46c7a3cd`) et conserver le compte de liens à 568/568 ; banc avec cible sans règle, servi déjà corrigé et refus d'un blob inattendu. Garder les autres contrôles, la sauvegarde, le retour arrière et la fenêtre ; ne pas toucher à W2-74. Contre-revue po-2024. Aucun feu vert de pose avant fusion et nouvelle empreinte ; W2-82 et W2-77 gardent leurs créneaux. »

Deux fichiers sous `tools/`, std-lib seule, sans réseau en auto-test :

| Fichier | Rôle | Auto-test hors ligne |
| --- | --- | --- |
| `tools/2654-w286-pose.py` | variante bornée de l'instrument W2-74 : `check`, `apply <nom>`, `pose`, `retour`, `restore <nom>`, `http <nom>`, `temoin` ; périmètre = les 8 pages Sophismes, blobs avant/cible épinglés langue par langue, témoin structurel (sélecteur 0→1, liens 568/568), écriture **en place**, sauvegarde hors dépôt relue, droits avant/après, HTTP après pose | — |
| `tools/test_2654-w286-pose.py` | banc hors ligne : dépôt git jetable copié par monde, HTTP / ACL / SDDL simulés, aucun réseau | `47/47`, `32/32` mutants tués |

Les chiffres sont **mesurés** le 2026-12-22 avant 07:30Z, sur la branche `feat/2654-w286-pose-cadre-relations` (arbre à part les deux fichiers, pas encore committés ; empreintes `git hash-object`, `sha256sum`, `stat`) :

| Objet | Blob git | Taille | sha256[:16] | Lignes |
| --- | --- | ---: | --- | ---: |
| `tools/2654-w286-pose.py` | `5675f032e8ab` | 32 556 o | `e8928225993796a3` | 700 |
| `tools/test_2654-w286-pose.py` | `86431b72312a` | 61 099 o | `fe08857193dee45f` | 1 304 |

```bash
python -I tools/test_2654-w286-pose.py
```

L'instrument est **dérivé de l'instrument W2-74** (`w274-apply.py`, 23 486 o, sha256[:16] `cb99bdc4043725a6`, archivé hors dépôt) et **ne le modifie pas** : même geste — réécrire le fichier servi **en place** (`open(dest, "r+b")`, `write`, `truncate`, `flush`, `fsync`), même fichier donc mêmes ACE héritées et même propriétaire, jamais de fichier temporaire renommé, jamais `File.Replace`. Ce que W2-86 change est décrit au §2 et au §3.

## 2. Le périmètre — 8 pages, blobs épinglés

Chaque page servie s'appelle `fallacies_<lang>.html` à la racine servie ; son chemin git est `Cards/Fallacies/Mindmaps/<lang>/Fallacies_<lang>.html`. Les blobs avant et cible sont **lus, pas recopiés** : ils sont épinglés dans `BORNE` (oid + sha256 des octets). Mesuré sur `origin/master` = `2e96833901dbb8236bdd75bc54c604fe3d436441` (2026-12-22T06:55:48+01:00) : les blobs cible sont ceux de `46c7a3cd` (PR #2659) et les blobs avant ceux de `46c7a3cd^` (= `281f1941`), introduits par `16ac3d12` (2026-12-14, un seul commit de master les porte — `origine.nb_commits = 1`).

| Langue | Blob avant (`46c7a3cd^`) | Avant o / sha256[:12] | Blob cible (`46c7a3cd`) | Cible o / sha256[:12] | Delta |
| --- | --- | --- | --- | --- | ---: |
| `fr` | `499959123ba2e8ac12cff3111072bf0c4e62a520` | 2 901 507 / `a69864aa1c6c` | `97137ea4c4dd7f4bd2d04445c334b2e60df8f1a2` | 2 906 982 / `e8f056606820` | +5 475 o |
| `en` | `7ddec0201bcd8c5c96ad697166e6dd5f64bedb78` | 2 735 680 / `192556c7bdb4` | `bfaa4a81e7c691c60228f880720616ff89d12740` | 2 741 155 / `0504bc3e185b` | +5 475 o |
| `ru` | `a8e6c670fa585827985f922ebd95e1d16dcbf356` | 3 183 049 / `6431c91c1283` | `df6a682530127a5d41f5133581e7584d84471ba1` | 3 188 524 / `41676859be7d` | +5 475 o |
| `pt` | `dc140d59fd4321360a31787c22bf325a1d46e19a` | 2 888 624 / `ad5531e2dc04` | `113a5e54c787676253aec15c27784dd9da5ac4d4` | 2 894 099 / `05bf5eaa99bc` | +5 475 o |
| `es` | `ee54016d2a68aeee1da1dacb227dca30ae84fb41` | 2 836 290 / `966da365f7be` | `5536d81fa33591ef99604ae7d323443d06f60f73` | 2 841 765 / `f1d5b88b0ef4` | +5 475 o |
| `ar` | `3713be92e915b55e3a2103ae7a473ea0968a97b1` | 2 907 402 / `e6ee13d0b654` | `e07b03c90fb8947b452c476701baf2c32267eafb` | 2 912 877 / `2fb08ee92b7b` | +5 475 o |
| `fa` | `a8d81cb04a39b0ca70a2f4444ba4b4178fa93c6f` | 3 003 689 / `e712eb60a163` | `6c62ee473e0621144c022f2139c42ea7500ddf34` | 3 009 164 / `86878df5620d` | +5 475 o |
| `zh` | `cc98a7e3a92aba98dae33270b3a6beb0362c53f5` | 5 526 847 / `ceddfe9c4547` | `e5cfc6328e157ea5017958897b3a9d2fa1aa11b6` | 5 532 322 / `7c4b5d4956c6` | +5 475 o |

Total du lot : **+43 800 o**. Un blob servi ou cible hors de ces épingles est refusé, langue par langue ; aucune autre page (Vertus, `_ext`, `.content.svg`) n'est dans le périmètre.

**Le témoin structurel.** #2659 ajoute une règle qui ferme le cadre des relations sans changer aucun lien transversal : le critère de W2-74 (« moins de liens après ») ne peut plus discriminer. Le témoin de W2-86 est donc double :

- `SELECTEUR = card .texte + .relations:not(.hidden) {` — compte **0** dans le servi, **1** dans la cible ;
- `MARK = data-crosslink-source=` — compte **égal** servi/cible et égal à `ATTENDU_LIENS = 568`.

Toute autre valeur est un **écart nommé** : cible sans le sélecteur (0), cible avec le sélecteur deux fois ou plus (N), servi qui porte déjà le sélecteur, liens qui changent entre servi et cible, liens cible ≠ 568.

## 3. Les modes, les gardes et les codes

### 3.1 Les modes

| Mode | Ce qu'il fait | Écrit ? |
| --- | --- | --- |
| `check` | pour les 8 fiches : servi disque, blob servi (oid), origine dans master (`rev-list` + `cat-file --batch-check`), HTTP servi, blob cible sur `origin/master`, témoins sélecteur/liens ; rend `POSABLE` ou `ECART (...)` par fiche | écrit seulement `<hors dépôt>/w286-plan.json` si les 8 sont posables ; en cas d'écart, **invalide** le plan présent (renommé `w286-plan.json.refuse-<stamp>`, jamais supprimé) |
| `apply <nom>` | une fiche : pré-contrôles, sauvegarde, écriture en place, relecture, droits après, HTTP après (6 essais de 15 s) | oui — sauvegarde `<hors dépôt>/w286-backups/w286-<horodate>/<nom>` puis fichier servi |
| `pose` | le lot du plan (les 8 pages, dans l'ordre `fr en ru pt es ar fa zh`) ; une fiche déjà à la cible est `DEJA` (HTTP doit être la cible) ; **arrêt au premier écart** (`LOT ARRETE sur <nom> (i/8) : poses X, deja Y, non posees Z`) | oui, comme `apply` |
| `restore <nom>` | geste inverse d'une fiche : remet la sauvegarde en place par la même méthode, relit, compare les droits ; refuse si le servi n'est ni l'avant ni la cible | oui |
| `retour` | geste inverse du lot, ordre inverse, **à toute heure** ; rend `RETOUR : X remis, Y deja, Z echec(s) [...], exit N` | oui |
| `http <nom>` | lecture seule : état du fichier **par HTTP** (`AVANT` / `CIBLE` / `AUTRE`) ; exit 0 si et seulement si `CIBLE` | non |
| `temoin [--attendu avant\|cible]` | lecture seule : état des 8 pages disque **et** HTTP contre les sha256 épinglés ; `TEMOIN (AVANT\|CIBLE) : n/8`, exit 0 si et seulement si 8/8 | non |

### 3.2 Les gardes conservées de W2-74

- **Fenêtre** `00:00–05:00Z` pour `apply` et `pose` (`garde_fenetre`, heure UTC) ; `restore`, `retour`, `http`, `temoin` marchent à toute heure.
- **Dossier hors dépôt** : `--hors-depot` est refusé s'il tombe dans le dépôt git ou dans l'arbre servi (`porte_dossiers`, par chemins réels normalisés).
- **Plan** : `pose` et `retour` exigent un plan dont le lot et les fiches sont exactement les 8 noms de W2-86 et dont le marqueur est le sélecteur W2-86 ; `apply` exige que la fiche soit dans `plan["lot"]`, que sa langue soit dans `BORNE`.
- **Pré-contrôles d'`apply`** : servi disque = sha du servi de l'essai à blanc et blob avant épinglé ; HTTP du servi = 200 et même sha ; cible relue sur `plan["cible_commit"]` = blob cible épinglé (sha et oid) ; `origin/master` porte encore ce blob à ce chemin au moment du geste ; témoin sélecteur `0 / 1` ; témoin liens égal servi/cible et égal à l'essai à blanc ; attribut lecture seule absent.
- **Droits** : `icacls` + SDDL (`Get-Acl`) avant écriture, comparés après écriture ; un changement de droits est un `ARRET droits changes` (exit 2), sans remise silencieuse.
- **Sauvegarde** : `copy2` hors dépôt et hors arbre servi, **relue** et comparée au servi avant d'ouvrir en écriture ; une sauvegarde déjà présente mais différente du servi est un refus (`sauvegarde deja presente et differente du servi`), une copie corrompue est un refus (`sauvegarde differente du servi`).
- **Après écriture** : relecture disque = cible ; puis HTTP en boucle (6 essais, 15 s) — 200 + sha de la cible → `OK` ; **non-200 ou illisible** → la sauvegarde est remise en place, relue (`exit 3` si relue conforme, `exit 5` si la remise n'est pas vérifiée) ; **200 portant encore les anciens octets après 6 essais** → `ARRET HTTP != cible apres 6 essais (disque = cible)`, `exit 4` (témoin de cache, le disque est la cible — rien n'est remis).
- **Journal** : `manifest.jsonl` dans le dossier de sauvegarde du lot ; une ligne par fiche (`geste`, tailles et sha avant/après, droits, verdict, essai HTTP).

### 3.3 Les refus propres à `check` (motif nommé par fiche)

`HTTP <n>` ou `HTTP illisible (...)` ; `HTTP != disque` ; `blob servi inattendu <oid> (attendu avant <oid>)` ; `blob servi d'aucun commit de master` ; `blob cible inattendu <oid> (attendu cible <oid>)` ; `deja egale a la cible` ; `corps HTTP encode <enc>` ; `servi porte deja le selecteur (<n>)` ; `cible sans le selecteur (compte 0, attendu 1)` ou `cible : selecteur compte <n> (attendu 1)` ; `liens changes servi/cible <a>/<b>` ; `liens cible <n> != 568`.

### 3.4 Codes de sortie

`0` conforme ; `2` refus ou écart, rien d'écrit par ce geste ; `3` HTTP non-200 (ou illisible) après la pose, sauvegarde remise en place et relue ; `4` 200 périmé après 6 essais (le disque est la cible) ; `5` remise en place **non vérifiée** après un HTTP non-200.

## 4. La répétition réelle, en lecture seule

**Mesuré** le 2026-12-22, priorité `BelowNormal`, une passe à la fois ; les deux passes ont fait 10 s au total (`check` puis `temoin --attendu avant`) :

| Passe | Sortie | Verdict |
| --- | --- | --- |
| `check` | `fiches=8 ecarts=0 lot=8 delta_total=43800 o` ; `temoin selecteur : servi=[0] cible=[1] \| liens servi=[568] cible=[568] (attendu 568)` ; `plan ecrit : <hors dépôt>/w286-plan.json` | `exit 0` — 8/8 `POSABLE` |
| `temoin --attendu avant` | `TEMOIN (AVANT) : 8/8` (8 × `OK`) | `exit 0` |

Le détail du `check` (les 8 fiches) :

| Fiche | Servi disque o/sha12 | HTTP servi | Cible o/sha12 | Sélecteur servi/cible | Liens servi/cible | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| `fallacies_fr.html` | 2 901 507 / `a69864aa1c6c` | 200, même sha | 2 906 982 / `e8f056606820` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_en.html` | 2 735 680 / `192556c7bdb4` | 200, même sha | 2 741 155 / `0504bc3e185b` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_ru.html` | 3 183 049 / `6431c91c1283` | 200, même sha | 3 188 524 / `41676859be7d` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_pt.html` | 2 888 624 / `ad5531e2dc04` | 200, même sha | 2 894 099 / `05bf5eaa99bc` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_es.html` | 2 836 290 / `966da365f7be` | 200, même sha | 2 841 765 / `f1d5b88b0ef4` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_ar.html` | 2 907 402 / `e6ee13d0b654` | 200, même sha | 2 912 877 / `2fb08ee92b7b` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_fa.html` | 3 003 689 / `e712eb60a163` | 200, même sha | 3 009 164 / `86878df5620d` | 0 / 1 | 568 / 568 | `POSABLE` |
| `fallacies_zh.html` | 5 526 847 / `ceddfe9c4547` | 200, même sha | 5 532 322 / `7c4b5d4956c6` | 0 / 1 | 568 / 568 | `POSABLE` |

Les 8 blobs servis sont ceux de `16ac3d12` (`origine` : dernier = introduit = `16ac3d12`, 1 commit) ; les 8 HTTP sont `200`, `Cache-Control: public,max-age=600`, `Last-Modified` du 2026-12-16 (`00:01:05Z` pour `fr`, `00:01:23Z` pour `zh`). Le plan écrit fait 6 833 o : `ref` = `origin/master`, `cible_commit` = `2e96833901dbb8236bdd75bc54c604fe3d436441`, `marqueur` = `card .texte + .relations:not(.hidden) {`, `liens_attendus` = 568, `perimetre` = `W2-86 : 8 pages Sophismes`, `lot` = les 8 noms, `heure_utc` = `2026-12-22T07:03:57Z`, 8 `fiches`.

**Aucune écriture dans l'arbre servi ni dans le dépôt** : `check` n'écrit que le plan, sous `<hors dépôt>`, refusé s'il tombait dans l'un ou l'autre ; le témoin relu après la passe rend `AVANT` 8/8.

## 5. L'auto-test — 47/47, 32/32 mutants tués

`python -I tools/test_2654-w286-pose.py` : `Ran 47 tests in 380.129s`, `OK`, `exit 0`, `MUTANTS : 32/32 tues`. Le banc tourne hors ligne (dépôt git gabarit copié par monde ; `http`, `time.sleep`, `acl`, `sddl` simulés), priorité `BelowNormal`. 43 cas `cas_*` sont rejoués à la fois par les tests et par les mutants, plus 4 tests d'interface (`temoin`/`http`, options CLI, aides, mutants).

Ce que les cas couvrent :

- **`check`** (17 cas) : nominal (8 `POSABLE`, plan écrit, plan non livré, servi intact) ; cible sans le sélecteur ; sélecteur cible deux fois ; servi déjà corrigé (porte déjà le sélecteur) ; déjà égale à la cible ; blob servi inattendu ; blob servi d'aucun commit de master ; blob cible inattendu (master bougé) ; liens changés servi/cible ; liens cible hors attendu ; HTTP 404 ; HTTP différé (pas le disque) ; corps HTTP encodé ; HTTP illisible ; plan invalidé sur check en échec ; hors dépôt interdit (dans l'arbre servi, dans le dépôt) ; servi et dépôt distincts acceptés ;
- **`apply` / `pose` / `retour`** (26 cas) : `apply` nominal puis `restore` (même inode = écriture en place, manifeste `OK`, sauvegarde aux octets du servi, `restore`, puis `DEJA`) ; `pose` complet 8/8 (manifeste 8 lignes, `temoin --attendu cible` 8/8, re-`pose` = 8 `DEJA`) puis `retour` (8 remis, `TEMOIN (AVANT) : 8/8`, second `retour` = 8 `DEJA`) ; `pose` partiel (1 fiche déjà posée → `DEJA ... (1/8)`, `LOT OK : 7 pose(s), 1 deja, 8/8`) ; hors fenêtre (`apply` et `pose` refusés, `restore` accepté) ; arrêt au premier écart (`LOT ARRETE sur fallacies_ru.html (3/8) : poses 2, deja 0, non posees 6`, puis `retour` : 2 remis, 5 déjà, 1 échec) ; servi modifié après `check` ; HTTP différent du plan ; master bougé ; plan forgé (`cible_blob` ou `cible_sha256`) ; hors périmètre (lot à 7 noms → `apply` refuse, `pose` refuse le plan) ; marqueur différent ; sans plan ; nom inconnu ; attribut lecture seule ; HTTP 500 après pose → remise relue (exit 3, manifeste, `LOT ARRETE ... poses 0, deja 0, non posees 8`) ; HTTP illisible après pose → remise (exit 3) ; cache : 6 essais (exit 4, 7 appels HTTP, disque = cible) ; cache résolu à l'essai 2 ; droits changés (exit 2, pas de remise) ; sauvegarde corrompue déjà présente ; copie corrompue (`copy2` simulé) ; `restore` servi étranger ; `restore` sauvegarde différente ; `restore` déjà à l'avant ; `restore` sans sauvegarde ; `pose` déjà servi périmé (HTTP pas la cible) ;
- **interface** : `temoin --attendu avant|cible` et `http <nom>` (exit 0/2, `AVANT`/`CIBLE`/`AUTRE`) ; options CLI (nom requis / interdit, `--servi`, `--hors-depot` requis) ; aides (états, lectures).

**Les 32 mutants** : chacun désactive une garde du code (pin blob servi, origine dans master, pin blob cible, déjà égale, corps encodé, servi porte déjà le sélecteur, sélecteur cible 0/N, sélecteur ×2, liens changés, liens ≠ 568, les deux gardes de liens ensemble, HTTP ≠ 200, HTTP ≠ disque, invalidation du plan, hors dépôt servi, hors dépôt dépôt, fenêtre `apply`, fenêtre `pose` (les deux gardes ensemble), lot exactement 8, hors périmètre `apply`, servi disque = blob avant, master porte le blob cible, cible du plan = blob cible épinglé, attribut lecture seule, sauvegarde relue avant écriture, droits changés, remise de la sauvegarde sur HTTP non 200, cache 6 essais → exit 4, `restore` servi ni avant ni cible, `restore` sauvegarde = servi de l'essai à blanc, `restore` déjà à l'avant, `pose` `DEJA` exige HTTP = cible) et le banc exige que le cas correspondant **échoue** ; un survivant accuse le banc (`mutant(s) survivant(s) : le banc accuse le banc`). **32/32 tués**, chacun par le cas attendu.

## 6. Ce que cette répétition ne prouve pas

- **Aucune pose réelle n'a été jouée.** `apply`, `pose`, `restore` et `retour` ne sont exercés que sur le banc (dépôt git jetable, racine servie factice, ACL/SDDL simulés). L'écriture en place réelle sur les pages servies, les droits réels (`icacls` + SDDL) et la sauvegarde réelle sur disque ne sont pas observés ici.
- **Aucun verdict visuel.** Le sélecteur `0→1` est un témoin **structurel** ; le rendu du cadre des relations reste la validation d'ai-01.
- **HTTP après pose non mesuré.** Le comportement de cache (`6 essais × 15 s`, `exit 4`) n'est observé qu'en simulacre ; si le CDN ou IIS sert l'ancien octet après la pose, l'outil s'arrête sans remettre le disque (qui est la cible).
- **Un témoin daté.** Les épingles et le plan valent l'état de `origin/master` et des pages servies à l'instant du `check` (`2026-12-22T07:03:57Z`). `apply` rejoue ses propres gardes au moment de la pose : si `origin/master` ou le servi bougent d'ici là, il refuse ; faire `git fetch origin` puis rejouer `check`.
- **Le feu vert nommé n'est pas une porte de l'outil.** L'outil ne lit pas GitHub : il n'exige aucune autorisation écrite, seulement la fenêtre, un plan de `check` et les épingles. La condition « fusion + nouvelle empreinte + feu vert nommé » est une règle de coordination (§7), pas une vérification automatique.
- **La CI ne joue pas ce banc.** `python-tools-tests.yml` ne nomme ni `2654-w286` ni `test_2654-w286-pose.py` (mesuré le 2026-12-22) ; la preuve d'exécution est la commande du §1, rejouable hors ligne.

## 7. Ce qui reste avant la pose

1. **La contre-revue de po-2024**, puis **la fusion par ai-01** de la PR de ce lot.
2. **Une nouvelle empreinte et un feu vert nommé d'ai-01 après la fusion** (décision `c.7938938493` : « aucun feu vert de pose avant fusion et nouvelle empreinte »).
3. **La fenêtre 00:00–05:00Z**, une seule pose par nuit, jamais la même nuit qu'une pose du `<web.config>` servi : W2-82 garde la nuit 22→23, W2-77 la nuit 23→24.
4. **`check` rejoué à l'instant** (`git fetch origin` d'abord) : plan du jour, 8 `POSABLE`, avant `apply`/`pose`.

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

`--hors-depot` porte le plan (`w286-plan.json`) et les sauvegardes (`w286-backups/w286-<horodate>/`) ; il est refusé s'il tombe dans le dépôt git ou dans l'arbre servi. Un `check` en échec renomme le plan présent en `w286-plan.json.refuse-<stamp>` : un ancien plan ne survit pas à un échec.

## 9. Références

- #2654 — commentaires `c.7938938493` (décision (a), préparation seulement), `c.7925904262` (feu vert W2-86, blobs avant/cible nommés), `c.7931179136` (rapport d'arrêt web2 du 22/12 00:07Z).
- `docs/quality/2654-p24-135-cadre-relations-fiche-2026-12-21.md` — le correctif P24-135 (#2659, commit `46c7a3cd`) : la règle du cadre des relations, les 34 pages ré-enveloppées.
- `2472-w285-lanceur-six-pages-2026-12-22.md` — W2-85, même tick, autre lot (#2472).
- `2471-w255-lanceur-pose-2026-12-13.md` — le lanceur modèle W2-55.
- Instrument W2-74 (`w274-apply.py`, 23 486 o, sha256[:16] `cb99bdc4043725a6`), archivé hors dépôt : **non modifié**, non livré.
