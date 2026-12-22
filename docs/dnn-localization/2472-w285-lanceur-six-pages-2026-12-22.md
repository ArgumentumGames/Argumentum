# W2-85 — lanceur borné de la pose des 105 cellules de P24-112

**Issue :** #2472 (grain W2-85, pool #458) · **Lane :** web2 · **Date :** 2026-12-22
**Nature :** outillage de pose, écrit et répété **en lecture seule** ; **aucune écriture en base, aucun geste IIS, aucun fichier servi touché**. La pose elle-même reste à faire (§7).

---

## 1. Ce que ce lot ajoute

Trois instruments sous `tools/`, std-lib seule, sans base ni réseau en auto-test :

| Fichier | Rôle | Auto-test hors ligne |
| --- | --- | --- |
| `tools/2472-w285-garde.py` | garde cellule par cellule : les 120 cellules non vides des 15 clés au registre — les 105 changées par P24-112 et les 15 bases `fr` ; base servie lue en `SELECT` seul, lecture seule par construction ; rend `GARDE OK` avant pose, `DEJA POSEE` après | `34/34` |
| `tools/2472-w285-http.py` | témoin HTTP depuis l'origine (`GET` seul) : les 4 routes qui portent les 15 clés + `/Amis` en témoin négatif, 8 langues ; marqueur = texte nettoyé **entier** de la cellule ; rend `AVANT`, `APRES` ou `INCONCLU` | `29/29` |
| `tools/2472-w285-pose.py` | lanceur borné : `check`, `blanc`, `apply`, `apres`, `selftest` ; **périmètre lu** dans le diff des deux blobs épinglés, jamais recopié ; refuse tant qu'une porte n'est pas mesurée OK ; appelle l'outil de réinjection (#2181) **une seule fois**, en `--apply` | `88/88` |

Les chiffres sont **mesurés** le 2026-12-22 avant 06:10Z, sur la branche `feat/2472-w285-lanceur-six-pages` (commit `be278391`, arbre propre ; blobs committés : garde `e0e7006a` 18 354 o, http `c2c19c3f` 27 521 o, pose `55d6b43f` 62 160 o — `git cat-file -s`, `git rev-parse`) :

```bash
python -I tools/2472-w285-garde.py --selftest
python -I tools/2472-w285-http.py <racine du dépôt> <sortie.json> --selftest
python -I tools/2472-w285-pose.py selftest
```

Le lanceur **ne décide rien et n'écrit jamais lui-même** : il refuse ; l'outil de réinjection écrit, seul, en une transaction, après avoir sauvegardé les valeurs d'avant (mécanique décrite dans `2471-w252-repin-epingles-servies-2026-12-06.md` §6). La chaîne de connexion n'est jamais lue par le lanceur : l'outil et la garde la lisent dans le `<web.config servi>`. Chaque sortie d'un instrument est balayée **avant** d'être conservée (motif secret = mot-clé de chaîne de connexion suivi de `=`, ou balise `machineKey`) ; seuls comptes, longueurs et empreintes s'impriment.

## 2. Le périmètre — lu, pas recopié

Le lanceur construit ses 105 noms `--only-cell` et ses 105 noms `--force` à partir du **diff de deux blobs git**, épinglés par taille et sha256[:16] :

| Objet | Référence | Empreinte | Taille |
| --- | --- | --- | --- |
| registre d'avant P24-112 | `ffc6261d^` (= commit `ec655385`) | `ba68f79b60d7e41c` | 1 178 953 o |
| registre actuel | `HEAD` | `eb0800b4a1db0a1f` | 1 195 433 o |
| outil de réinjection (#2181) | `tools/458-eav-reinject.py` | `dedc48d5d48e8c46` | 108 740 o |
| dérivateur | `tools/458-derive-run-registry.py` | `3ad4d9463ca14b5e` | 20 988 o |
| export | `tools/458-eav-content-export.py` | `1719ac7c02f968bc` | 36 317 o |
| registre de course dérivé | `458-derive-run-registry.py` | `02bef4584974a376` | 1 192 822 o, 676 rangées |

Sont retenues les cellules des sept langues (`en`, `ru`, `pt`, `es`, `ar`, `fa`, `zh`) dont le texte diffère entre les deux blobs. Toute autre forme est un **REFUS** nommé, et aucun nom n'est alors transmis à l'outil : 14 clés ou 16 clés, 104 ou 106 cellules, base `fr` changée, cellule vidée dans un registre, bloc #2181 hors périmètre, empreinte d'un blob qui n'est plus l'épingle. La forme mesurée est **15 clés, 105 cellules changées, 120 cellules non vides examinées (les 105 + les 15 bases `fr`), 0 base `fr` changée** : les 105 noms de `--only-cell` et de `--force` sont les mêmes (15 GUID, champs `Text` ou `Description` uniquement, aucun `:fr`, aucun doublon).

**Le levier #2181.** Sept des 105 cellules sont les traductions de `8A8636A4…|Text` (le bloc que la préservation #2181 protège). Sans levier, l'outil les classe `SKIP_PRESERVED_2181` et refuse (mesuré en essai à blanc : `FORCE: 98`, `SKIP_PRESERVED_2181: 7`, `exit 1`). Le lanceur transmet donc `--include-preserved-2181` **une fois** (et jamais `--fr-force`, `--fr-exclude`, `--fr-report`, `--report-dir`, `--app-map` : un auto-test l'exige). La préservation reste mesurée par l'outil avant et après écriture : la base `fr` du bloc ne bouge pas, les 7 entités `News` #2182 non plus.

**« Six pages » — ce que le périmètre sert réellement.** « Six pages » est le nom du lot P24-112, hérité de P24-95. Mesuré par le témoin : les 15 clés sont rendues sur **quatre routes** de l'origine — accueil, `/Règles`, `/Argumentation`, `/Téléchargements`. Les deux clés de `/Amis` (`F94D9E30|Text`, `3FEDE42F|Summary`) n'ont reçu que des changements `fr` de typographie ou de casse (grains antérieurs) et ne sont pas dans les 105 cellules ; la boutique est un produit NBrightBuy hors du registre EAV. `/Amis` est donc inclus dans le témoin **comme témoin négatif** : aucune clé du périmètre ne doit y apparaître.

**La jumelle.** `22735AB5|Text` n'est rendue par aucune page des huit langues ; sa sœur `39622E28|Text` (même texte actuel dans les 8 langues) est la clé que l'accueil sert. Pour les sept langues, l'attendu `AVANT` est donc **14 textes d'avant visibles** (15 moins la jumelle, comptée par le texte identique de sa sœur) et 0 texte nouveau. Si le texte ancien de la jumelle apparaissait, le témoin rendrait `INCONCLU` plutôt que d'élargir son hypothèse structurelle. Le `fr` n'a pas changé : il est le **contrôle de stabilité** (15/15 anciens et 15/15 actuels, texte identique), pas un verdict.

## 3. Les portes

Une porte rend `OK`, `ECHEC` ou `NON MESURE` ; une mesure absente ne vaut **jamais** un OK. Une porte bloquante du mode que la passe n'émet pas du tout vaut aussi un `NON CONFORME`, qui la nomme.

| Porte | Ce qu'elle mesure | Bloque en |
| --- | --- | --- |
| `hote` | `hostname` == `--lane` | `check`, `blanc`, `apply`, `apres` |
| `dossier` | journal hors de l'arbre servi et hors chemin réseau ; en `apply`, hors du dépôt | tous — refus immédiat, `exit 2`, rien de créé |
| `go` | `--go` présent | `apply` |
| `fenetre` | heure UTC dans `[00:00, 05:00[` | `apply` |
| `autorisation` | **forme** du feu vert et de l'ordre : deux URL de commentaires GitHub, dernière ligne `*<par>*`, corps nommant `w2-85`, âge entre 0 et 48 h ; un échec `gh` est un refus, jamais un accord | `apply` |
| `journal` | aucun `journal-apply-*.json` déjà dans le dossier de journal — une pose ne se rejoue pas | `apply` |
| `fichiers` | empreintes épinglées de l'outil #2181, du dérivateur, de l'export et du registre officiel (§2) | tous |
| `versionnement` | les trois instruments de la famille valent `HEAD`, retour à la ligne près | `blanc`, `apply` |
| `registre` | registre de course dérivé à l'instant : 676 rangées, 1 192 822 o, `02bef4584974a376` | tous |
| `webconfig` | taille = `--webconfig-size` et âge ≥ 2 h (le fichier n'a pas été touché dans ce tick) | `apply` |
| `garde` | `GARDE OK` `{GARDE_OK: 105, IDENTIQUE: 15}` sur 120 cellules ; `DEJA POSEE` (`IDENTIQUE: 120`) en `apres` | tous |
| `temoin` | `TEMOIN : AVANT` | `blanc`, `apply` |
| `blanc` | l'essai à blanc de l'outil : **égalité du dictionnaire entier** à `{FORCE: 105}` et verdict `plan coherent, pret pour --apply`, `105` écritures et `0` réécriture de base `fr` ; en `apres`, `{SKIP_SAME: 105}` | `blanc`, `apply`, `apres` |
| `garde_apres`, `blanc_apres` | après l'écriture : garde `DEJA POSEE`, plus rien à écrire | `apply` |
| `sauvegardes` | les 5 fichiers de sauvegarde, 105 valeurs d'avant nommées, `fr_prior` lu à `0` (le JSON `reinject-fr-prior-*.json` vide doit exister — absent vaut `None`, jamais 0 par défaut), `preservation_intact = true` : après l'écriture en `apply` ; en `apres`, dans le dossier `--backup-dir` — sans le drapeau, la porte se lit `NON MESURE` et le verdict n'est pas `APRES OK` | `apply`, `apres` |
| `temoin_apres` | **informatif** en `apply` et en `apres` : la mesure HTTP est rapportée, jamais bloquante — les pages peuvent rester `AVANT` tant que le domaine d'application n'a pas été recyclé, et ce recyclage exige une autorisation distincte | non bloquant |

L'égalité exacte du dictionnaire de l'essai à blanc est délibérée : l'outil n'imprime une ligne que pour une opération **présente** dans son plan. Un `INSERT`, un `CONFLICT`, une `FR_DRIFT` ou une cellule sans entité résolue est donc visible **avant** toute écriture, et une opération en plus fait refuser le lanceur.

Codes de sortie : `0` conforme ; `1` non conforme, rien d'écrit ; `2` refus, rien d'écrit ; `3` `--apply` a été lancé et l'issue reste à qualifier — **ne rien rejouer**, lire le journal.

## 4. La répétition réelle, en lecture seule

### 4.1 Les passes

| Passe | Horloge (journal) | Tête | Verdict |
| --- | --- | --- | --- |
| `check` avant commit | `20261222T060740Z` | instruments non commités | `CHECK OK`, `exit 0` — `versionnement` = `ECHEC ABSENT_DE_HEAD` ×3 (non bloquant en `check` : c'est la porte de `blanc` et d'`apply`) |
| `blanc` après commit | `20261222T060905Z` | `be278391` | `BLANC OK -- 105 FORCE, 0 base fr, plan coherent ; rien n'ecrit`, `exit 0` |
| `check` après commit | `20261222T061020Z` | `be278391` | `CHECK OK -- portes mesurables OK, rien n'ecrit`, `exit 0` |

Les deux passes d'après commit sont citées ci-dessous ; elles lisent, dans l'ordre, le même tableau (toutes les portes `OK`) :

| Porte | Mesure |
| --- | --- |
| `hote` | `hote=myia-web2 lane=myia-web2` |
| `dossier` | hors arbre servi (journal sous `<hors dépôt>`, hors dépôt) |
| `fichiers` | `outil=OK derive=OK export=OK officiel=OK` |
| `versionnement` | `2472-w285-garde.py=OK 2472-w285-http.py=OK 2472-w285-pose.py=OK` |
| `registre` | `lignes=676 octets=1192822/1192822 sha256=02bef4584974a376 exit=0` |
| `webconfig` | `octets=76373/76373 sha256=0fdc38098c36e958 mtime=2026-12-10T00:09:18Z age_h=294.0` |
| `garde` | `GARDE OK \| {'GARDE_OK': 105, 'IDENTIQUE': 15} sur 120 cellules \| exit=0` |
| `temoin` | `AVANT \| exit=0` |
| `blanc` | `comptes={'FORCE': 105} attendu={'FORCE': 105} \| verdict=plan coherent, pret pour --apply \| exit=0` |

Aucune ligne `BALAYAGE` : aucun des huit appels de chaque passe n'a rendu de motif secret. L'outil, en essai à blanc, lit les 676 rangées du registre de course, annonce 105 écrasements nommés et 0 réécriture de base `fr` — « Aucune ecriture effectuee ». Le `<web.config servi>` vaut après les passes ce qu'il valait avant : 76 373 o, `0fdc38098c36e958`, mtime 2026-12-10T00:09:18Z. Chaque passe laisse 11 fichiers sous `<hors dépôt>` (journal JSON, registre de course dérivé, témoin HTTP, huit sorties balayées) — non livrés. Les passes ont été lancées en priorité `BelowNormal`, une à la fois.

### 4.2 Le témoin HTTP, seul, sur les pages servies

**Mesuré** le 2026-12-22 à 05:53:58Z (stand-alone, avant les passes du lanceur ; même instrument dans `check` et `blanc`) : 8 langues × 5 routes = **40 requêtes, 40/40 en 200**, 13,8 s ; cultures lues `fr-FR`, `en-US`, `ru-RU`, `pt-BR`, `es-ES`, `ar-SA`, `fa-IR`, `zh-CN`.

| Langue | `anciens` | `nouveaux` | `vues_via_soeur` | Verdict |
| --- | --- | --- | --- | --- |
| `fr` | 15 | 15 (identiques aux anciens) | — | `CONTROLE_OK` |
| `en`, `ru`, `pt`, `es`, `ar`, `fa`, `zh` | 14 chacun | 0 | `22735AB5` | `AVANT` |

Le témoin rend `AVANT (les 7 langues servent 14 textes d'avant P24-112 entiers et aucun texte nouveau ; fr stable ; la jumelle 22735AB5 n'est rendue nulle part)`. `/Amis` : 8/8 en 200, aucune des 15 clés n'y est servie.

## 5. L'auto-test du lanceur — 88/88

`python -I tools/2472-w285-pose.py selftest` : `SELFTEST: 88/88 OK`, `exit 0`, sans base ni réseau (dépôt git jetable pour `versionnement`, lanceur factice pour le reste, simulacre de `courir`). Ce que les 88 cas couvrent :

- **périmètre réel** (1 cas) : 105 noms = 105 forces, 15 GUID, 0 `:fr`, 7 traductions #2181, aucun doublon ;
- **refus du périmètre** (6 cas) : base `fr` changée, seizième clé, registres identiques, cellule vidée, bloc #2181 hors périmètre, registre d'avant hors épingle — chacun `REFUS` nommé et **aucun nom dérivé** ;
- **pose nominale** (8 cas) : `exit 0`, `POSE OK`, l'outil appelé **une seule fois** avec `--apply`, argv exact (105 `--only-cell` puis 105 `--force` dans l'ordre, `--include-preserved-2181` une fois, `--apply --backup-dir <sous-dossier>` en fin), aucun levier interdit, comptes `0/0/105/0`, préservation `True`, sauvegardes 105 + 0 `fr`, contrôles d'après (`garde` `DEJA POSEE`, `blanc` `SKIP_SAME: 105`, `temoin_apres` `INFORMATIF`), journal relu ;
- **une seconde pose** dans le même dossier : refusée avant tout nouvel `--apply` (1 cas) ;
- **`blanc` seul et `check` seul** (2 cas) : `exit 0`, aucun `--apply` ; `check` appelle l'outil une fois de plus, en essai à blanc ;
- **refus sans écrire** (37 cas, `exit 2`, aucun appel avec `--apply`) : sans `--go` ; hôte ; dossier dans le dépôt ou dans l'arbre servi ; hors fenêtre (23:59Z, 05:00Z) ; autorisation absente, autre lane, URL manquante, `gh` en échec ou non JSON, signature d'une autre lane, grain non nommé, âge > 48 h, date dans le futur ; pose déjà journalisée ; outil, registre officiel ou registre dérivé modifiés ; famille modifiée depuis `HEAD` ; instrument absent du disque ; `web.config` autre taille, taille non fournie, touché il y a 10 minutes ; garde en échec, déjà posée ou `exit 1` ; témoin `INCONCLU` ou `APRES` ; `blanc` à 104 écrasements, avec `CONFLICT`, verdict `ECHEC`, 7 traductions écartées faute de levier, `FR_DRIFT`, `MISSING_ENTITY_OR_FIELD` ; 675 rangées dérivées ;
- **bornes** : `check` refuse d'écrire dans l'arbre servi (`exit 2`, rien de créé) ; dans la fenêtre (00:00Z, 04:59Z) la pose passe ; feu vert de 47 h accepté (borne 48 h) ;
- **issue non conforme jamais rejouée** (7 cas, `exit 3`, un seul appel `--apply`) : `FORCE=104`, `FR_UPDATE=1`, ligne `COMMIT OK` absente, `ROLLBACK`, préservation non intacte, verdict à qualifier, `exit 1` avec ligne `COMMIT OK` ;
- **pose commitée, contrôle d'après non conforme** (5 cas, `exit 3`) : sauvegardes absentes, 104 valeurs d'avant, une base `fr` sauvegardée, JSON `fr-prior` vide absent (`fr_prior` reste `None`), une opération encore présente dans le `blanc` d'après ;
- **`apres`** (5 cas) : sans `--backup-dir` → `NON CONFORME (sauvegardes)` (`NON MESURE`) ; pose en place et sauvegardes → `APRES OK`, `temoin_apres` informatif, aucun `--apply` ; 104 valeurs d'avant, dossier absent, rien de posé → `exit 1` nommé ;
- **contrôles de structure** : garde déjà posée refusée en `check` ; une porte bloquante jamais émise est nommée (`NON CONFORME` en lecture seule, `POSE COMMITEE` + `exit 3` en `apply`) ; instruments non commités → `blanc` refuse (`versionnement`) ;
- **balayage** (4 cas) : la source du lanceur ne porte aucun motif secret ; une sortie qui porte un secret n'est pas conservée (le journal garde `n motif(s) secret`), la chaîne de connexion est vue par ses mots-clés seuls, aucune de ses valeurs ne se retrouve dans les journaux ;
- **versionnement réel** (3 cas) sur un dépôt git jetable committé : les trois instruments valent `HEAD` ; un instrument modifié après le commit est nommé `MODIFIE` ; un instrument absent du disque est `ABSENT_DU_DISQUE`, sans exception.

## 6. Ce que cette répétition ne prouve pas

- **Aucun `--apply` réel n'a été joué.** Le chemin d'écriture n'est exercé qu'en simulacre, avec un outil factice. L'attendu d'après est **SUPPOSÉ** d'après le code de l'outil (`458-eav-reinject.py`, blob `dedc48d5d48e8c46` — le même que la pose W2-55) : `COMMIT OK: INSERT=0 UPDATE=0 FORCE=105 FR_UPDATE=0`, `preservation APRES identique a AVANT: True`, `VERDICT: apply termine — preservation OK`, cinq fichiers de sauvegarde dont `reinject-fr-prior-*.json` vide. Il n'a pas été observé ici.
- **Le témoin `APRES` n'a pas été mesuré.** Après la pose, les pages peuvent rester `AVANT` jusqu'au recyclage du domaine d'application, qui exige une autorisation distincte ; c'est pourquoi `temoin_apres` est **informatif** et qu'un tick dédié, en lecture seule, lira les pages.
- **Un témoin daté.** Les portes valent l'arbre et la base à l'instant de la passe. `apply` rejoue lui-même toutes ses portes au moment de la pose : si le registre, le dérivateur ou l'outil bougent d'ici là, elles refusent, et l'essai à blanc est à rejouer et à republier.
- **La porte d'autorisation n'a été exercée que sur des commentaires fabriqués.** Elle vérifie la forme (deux URL, signature, mention du grain, âge) ; le fond se lit.
- **La CI ne joue pas ces auto-tests.** `python-tools-tests.yml` ne nomme ni `2472-w285` ni `w285` (mesuré le 2026-12-22). La preuve d'exécution est la commande du §1, que chaque siège peut rejouer : aucune base, aucun réseau.

## 7. Ce qui reste avant la pose

1. **La contre-revue de po-2024**, autrice de P24-112, puis **la fusion par ai-01** de la PR de ce lot.
2. **Le feu vert nommé d'ai-01** — sa forme est vérifiée par le lanceur (deux URL de commentaires, signature `*ai-01*`, corps nommant `w2-85`, âge ≤ 48 h) ; son fond appartient à la lane.
3. **La fenêtre 00:00–05:00Z** et **un tick distinct des écritures du `<web.config servi>`** (âge du fichier ≥ 2 h, porte `webconfig`).
4. **La garde `GARDE OK` et le témoin `AVANT` à l'instant**, rejoués par `apply` lui-même.

Aucune pose automatique : la seule absence d'un marqueur ou d'un journal ne déclenche rien.

## 8. Rejeu

```bash
# lecture seule — appelle l'outil en essai à blanc (des SELECT sur la base servie), jamais --apply
python -I tools/2472-w285-pose.py check \
    --config <web.config servi> --hors-depot <hors dépôt>/check \
    --lane myia-web2 --webconfig-size 76373

# essai à blanc — lecture seule ; exige les trois instruments commités (porte versionnement)
python -I tools/2472-w285-pose.py blanc \
    --config <web.config servi> --hors-depot <hors dépôt>/blanc \
    --lane myia-web2 --webconfig-size 76373

# la pose — feux verts nommés seulement, fenêtre 00:00–05:00Z
python -I tools/2472-w285-pose.py apply \
    --config <web.config servi> --hors-depot <hors dépôt>/pose \
    --lane myia-web2 --webconfig-size 76373 \
    --autorisation <autorisation.json> --go

# après la pose — inventaire des sauvegardes laissées par apply ; --backup-dir requis
python -I tools/2472-w285-pose.py apres \
    --config <web.config servi> --hors-depot <hors dépôt>/apres \
    --lane myia-web2 --backup-dir <hors dépôt>/pose/sauvegardes-<stamp>
```

Le fichier d'autorisation porte la forme du feu vert, pas son contenu :

```json
{"lane": "myia-web2",
 "feu_vert": "https://github.com/ArgumentumGames/Argumentum/issues/2472#issuecomment-<id>",
 "ordre":    "https://github.com/ArgumentumGames/Argumentum/issues/2472#issuecomment-<id>",
 "par": "ai-01"}
```

En `apply`, le dossier de sauvegarde est choisi par le lanceur (`sauvegardes-<stamp>` sous `--hors-depot`), jamais passé en argument ; le journal d'intention `journal-apply-<stamp>.json` est écrit **avant** l'appel à l'outil, ce qui rend une seconde pose impossible dans le même dossier même si le processus meurt en route. `--backup-dir` n'est lu qu'en `apres`.

## 9. Références

- `2472-p24-112-registre-7-langues-2026-12-18.md` — les 15 clés, les 105 cellules, leur texte avant/après.
- `2471-w255-lanceur-pose-2026-12-13.md` — le lanceur modèle (W2-55), ses portes et ses suites.
- `2181-levier-nomme-base-fr-bloc-2026-11-28.md` — le levier `--fr-force` (ici **non** utilisé) et la préservation du bloc #2181.