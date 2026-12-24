# W2-79 (#2634) — Repointer l'onglet de menu `nav-171` vers la page lisible de l'ontologie : le geste préparé

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-19 · **Issue** : #2634 · **Portée** : préparation ; **aucune pose** — le feu vert nommé d'ai-01 n'est pas donné. · **Mise à jour 17:30Z** : la revue structurelle du 19/12 (09:44Z) est traitée (§ 3) — l'outil et son banc ont changé, l'empreinte de l'outil aussi.
**Instrument** : `tools/2634-w279-repointe-menu-owl.py` (bibliothèque standard seule) ; banc hors ligne `tools/test_2634-w279-repointe-menu-owl.py`.

## La demande

Citée du commentaire d'ai-01 du 19/12 sur #2634 (04:28Z) :

> **Voie retenue : (a1).** L'onglet du menu `nav-171` doit pointer vers `https://argumentumgames.github.io/Argumentum/docs/ontology/` et non plus vers le `.owl` brut. […]
>
> **Ce n'est pas encore un feu vert de pose.** web2 prépare le geste (grain **W2-79**, sur la file web2 de #458) : la ligne de `Tabs` lue sur la base servie (prouvée, et non plus seulement rapportée par W2-42), la commande ou l'outil qui change uniquement cette URL, un essai à blanc, le retour arrière et le témoin servi dans les 8 langues. Le feu vert nommé suivra sur cette issue, avec la commande.
>
> **Les deux copies `.owl` du site** : on les garde telles quelles, car des liens extérieurs peuvent y mener.

## En bref

- **La ligne existe et elle est unique.** `Tabs`, TabID 171 « Ontologie fallacieuse », `Url = http://argumentum.games/argumentum_fallacies.owl` (MESURÉ, §1). Que le menu et la redirection de l'onglet lisent cette colonne est cohérent avec ce que le site sert (§2) ; c'est prouvé par une pose, pas avant.
- **L'outil écrit cette colonne et rien d'autre** (par défaut) ; tout le reste — un autre onglet, une autre colonne, une valeur interpolée — est refusé avant la base (§3).
- **Joué sur la ligne servie, en transaction annulée** (§4) : trois essais à blanc conformes, la garde d'écart annule, la ligne est inchangée après.
- **L'outil ne vide pas le cache de l'application.** Le menu servi ne bascule pas à l'instant de la pose : il suit au prochain démarrage de l'application (§8). Le délai n'est **pas borné** par le réglage de cache, qui est glissant.
- **Revue structurelle du 19/12 (09:44Z) traitée** (§3) : journal réservé avant la transaction (non inscriptible = refus avant toute écriture), verdict imprimé après un commit même si le journal ne se réécrit plus, lecture en liste fermée, résultats contrôlés en nombre et en ordre, harnais épinglé par l'auto-test.

Tous les chiffres sont **mesurés** le 19/12, sauf mention DÉRIVÉ, SUPPOSÉ ou RAPPORTÉ. Les chemins entre chevrons (`<web.config servi>`) sont des paramètres : aucun chemin de machine n'est écrit ici.

## 1. La ligne de l'onglet — base servie, lecture seule

Deux lectures de l'outil, avant et après les essais (06:01:11Z et 06:01:33Z), identiques ; complétées par des `SELECT` jetables (04:58Z–05:05Z, non committés).

| Colonne | Valeur lue |
|---|---|
| `TabID` / `PortalID` | 171 / 1 |
| `TabName` | « Ontologie fallacieuse » |
| `Url` | `http://argumentum.games/argumentum_fallacies.owl` |
| `ParentId` / `TabOrder` / `Level` | 169 (« Argumentation », niveau 0) / 3 / 1 |
| `TabPath` | `//Argumentation//Ontologiefallacieuse` |
| `UniqueId` | `36d80458-2821-4e8d-8b09-1f5792c6ec10` |
| `CultureCode` | NULL |
| `IsVisible` / `IsDeleted` | True / False |
| `LastModifiedOnDate` | 2024-02-14 13:40:42 |

- **Une seule ligne porte ce `UniqueId`** (1 ligne lue, `DefaultLanguageGuid` NULL) : l'onglet n'a pas de variante par culture.
- **Un seul onglet du portail a une URL en `.owl`** : celui-ci (lu par l'outil).
- Portail 1 : 32 lignes de `Tabs` à culture NULL (3 supprimées), 1 en `fr-FR`.
- `TabUrls` : une ligne système pour 171, `/Argumentation/Ontologie-fallacieuse`, `HttpStatus` 301. `TabSettings` de 171 : `AllowIndex = True`, `LinkNewWindow = False`. Aucun réglage d'onglet dont le nom contient `Cache` (0 ligne).
- Colonne `Tabs.Url` : `nvarchar(510)` ; la nouvelle adresse a 56 caractères (DÉRIVÉ : elle y tient).

Rejouer : `python -I tools/2634-w279-repointe-menu-owl.py lecture --config "<web.config servi>"` — attendu `etat=avant`, `AUTRES ONGLETS A URL .owl : 1`.

## 2. Ce que le site sert aujourd'hui — témoin d'avant

`python -I tools/2634-w279-repointe-menu-owl.py temoin` (06:01Z) → `BASCULE: avant (avant=8 ; chemin avant)` :

- Les 8 pages d'accueil répondent 200 et portent **chacune 2 ancres `nav-171` vers l'ancienne adresse**. Libellés : « Ontologie fallacieuse », « Fallacy ontology », « Онтология софизмов », « Ontologia das falácias », « Ontología de falacias », « أنطولوجيا المغالطات », « هستی‌شناسی مغالطه », « 谬误本体 ».
- Le chemin de l'onglet, `/Argumentation/Ontologie-fallacieuse`, répond **302 vers `http://argumentum.games/argumentum_fallacies.owl`**.
- La cible, `https://argumentumgames.github.io/Argumentum/docs/ontology/` : 200, `text/html; charset=utf-8`, 5 602 octets, titre « Argumentum — OWL ontologies ».
- Les deux copies du site, `/argumentum_fallacies.owl` et `/argumentum_virtues.owl` : 200 chacune (`HEAD`). L'outil ne les touche pas.

W2-78 a compté la même ancre sur 128 pages, 2 par page (RAPPORTÉ, [`2634-w278-liens-owl-servis-2026-12-18.md`](2634-w278-liens-owl-servis-2026-12-18.md)). Le témoin de cet outil ne lit que les 8 accueils.

## 3. L'outil

`tools/2634-w279-repointe-menu-owl.py` — modes `selftest`, `lecture`, `temoin` (lecture seule) ; `blanc`, `pose`, `retour-arriere` (écriture).

- **Ce qui est écrit** : un `UPDATE` paramétré de la seule colonne `Url`, à la condition que la ligne soit encore exactement celle qui a été relevée (`TabID`, `UniqueId`, non supprimée, **et `Url` encore égale à l'ancienne valeur**). `--horodater` ajoute `LastModifiedOnDate = GETDATE()` et `LastModifiedByUserID = -1` (ce que DNN écrit pour « le système ») ; par défaut ces deux colonnes ne sont pas touchées.
- **Quatre étapes, une transaction** : remplacer (1 ligne attendue), relire la cible (1), rejouer le remplacement (0 attendu : l'inverse), relire l'ancienne valeur (0). **Un écart est levé par le harnais, qui annule.** L'outil contrôle ensuite que le harnais rend **une entrée par étape, dans l'ordre, sous son libellé** (un résultat tronqué, vide ou décalé est un écart), puis relit les nombres et la ligne.
- **Lecture en liste fermée** : la base n'est ouverte par le harnais de lecture que pour l'un des **deux lots constants** de l'outil (`SQL_ETAT`, `SQL_LECTURE`) ; tout autre texte est refusé avant la base. Par-dessus, chaque lot doit commencer par `SELECT` ou `WITH` et ne porter aucun mot d'écriture (`INTO`, `OPENQUERY`, `OPENROWSET`, `OPENDATASOURCE`, `OPENXML`, `DBCC`, `SHUTDOWN`, `WAITFOR`, …, hors littéraux). L'auto-test épingle aussi le texte du harnais : `Commit()` une fois, dans la branche `mode -eq "commit"` ; `Rollback()` deux fois dans l'écrivain (`catch` et mode non-commit) ; `READ UNCOMMITTED` puis un `Rollback()` unique, sans `Commit()`, dans le lecteur.
- **Refus avant la base** (`pose`, `retour-arriere --appliquer`) : `--go` ; lane et siège ; fenêtre 00:00–05:00Z ; autorisation JSON qui cite la lane, l'adresse d'un commentaire du feu vert, `ai-01` comme signataire et **l'empreinte sha256 de l'outil exécuté** ; taille épinglée du `web.config` servi ; journal à créer, hors de tout dépôt git. Une ligne qui n'est plus « avant » est refusée ; une ligne déjà « après » rend « DEJA POSE » sans écrire.
- **Journal** : un fichier JSON **réservé avant la transaction** (création exclusive : un journal déjà présent, un dossier impossible ou non inscriptible sont des refus — rien n'est alors écrit en base), d'abord au verdict `RESERVE` ; il est complété après le commit (ligne avant, ligne après, étapes, autorisation, empreinte de l'outil, verdict). Si cette complétion échoue après un commit, le verdict et l'état relu sont **imprimés quand même**, avec `JOURNAL INCOMPLET` et le retour arrière (rc 1), et le journal réservé reste. Un échec du harnais est suivi d'une **relecture de la ligne** : la réservation n'est gardée que si la ligne porte déjà la cible (verdict `NON CONSTATEE`) ; sinon elle est retirée et l'erreur repart. La chaîne de connexion n'est jamais imprimée ni écrite.
- **Auto-test** : `python -I tools/2634-w279-repointe-menu-owl.py selftest` → `SELFTEST W279: 63/63 OK` (19/12, 17:23Z).

Empreinte de l'outil, à celle du blob près : `git show <ref>:tools/2634-w279-repointe-menu-owl.py | sha256sum` → `6ba1606a5a94f6f85188dc0b6bf268ecc98e098a6d9c0ec965b5734588f131a4` (50 423 octets, fins de ligne LF). Celle de l'outil relu (`f3188b1a`) était `6e486934150771fc233686a632cdec42d7f2b29b830e714723cadc71d78a0a69` (41 193 octets).

### Le banc

`python -I tools/test_2634-w279-repointe-menu-owl.py` → `BANC: 27/27 verifications OK | mutants tues 51/51` (19/12, 17:24Z, Windows, priorité basse, rc 0). Hors ligne : une table `Tabs` SQLite de trois lignes joue le SQL même de l'outil ; un site sévère (toute URL non prévue fait échouer) sert le témoin. Chaque vérification est verte sur l'outil et rouge sur une version dont une ligne est changée : 51 mutants, un par garde ou par calcul — entre autres une colonne de plus dans l'`UPDATE`, l'ancienne valeur gardée hors du `WHERE`, un refus inerte (`--go`, fenêtre, blob, siège, journal), un compteur du témoin qui range l'ancienne adresse dans la nouvelle, une page sans ancre lue « après ».

Le banc **imite** le harnais PowerShell, il ne le joue pas. Il a été rouge plusieurs fois avant d'être vert : à chaque fois un défaut du banc, aucun de l'outil — le plus sérieux étant un harnais imité qui rendait une erreur sans la lever, ce que la base imitée voyait alors comme un commit.

### La revue structurelle du 19/12 (09:44Z) — ce qui a été corrigé

Revue reçue sur la pull request, sur la tête `f3188b1a` (outil d'empreinte `6e486934…`) : elle rejoue l'outil (auto-test 48/48) et le banc (21/21, 39/39) sans écart, et lève un point P2 et quatre points P3. Tous sont traités ici ; la décision reste au mainteneur, la pose reste sans feu vert.

| Point | Reproche | Traitement | Preuve au banc |
|---|---|---|---|
| P2 | Journal écrit **après** le commit : dossier en lecture seule ou parent impossible ⇒ exception après une écriture committée, rc 1, pas de ligne de verdict, pas de trace. | Journal réservé **avant** la transaction (création exclusive, verdict `RESERVE`) : non inscriptible = `REFUS` avant toute écriture. Après un commit, le verdict est calculé et imprimé avant la complétion du journal ; si elle échoue : `JOURNAL INCOMPLET`, état relu, retour arrière, rc 1. Un échec du harnais déclenche une relecture de la ligne au lieu de supposer que rien n'a été écrit. | `journal_reserve`, `journal_refus`, `journal_incomplet`, `harnais_muet` ; mutants `reservation-absente`, `journal-echec-sans-refus`, `journal-incomplet-tu`, `reserve-non-retiree`, `echec-suppose-avant` |
| P3-1 | Rien n'épinglait la branche `commit` du harnais PowerShell : un harnais qui commet toujours survivait à l'auto-test et au banc. | L'auto-test lit le texte du harnais : `Commit()` dans la branche `commit` seulement, deux `Rollback()` dans l'écrivain, `READ UNCOMMITTED` et un `Rollback()` unique dans le lecteur. | `harnais` ; mutants `harnais-commit-toujours`, `harnais-lecture-commit`, `harnais-ecrivain-sans-rollback-mode` |
| P3-2 | La garde des lots de lecture laissait passer `SELECT … INTO`, `WITH … SELECT … INTO`, `OPENQUERY(lnk, 'DELETE …')`, `OPENROWSET(BULK …)`. | Liste fermée des deux lots constants, puis forme `SELECT`/`WITH` sans mot d'écriture, `INTO`, `OPENQUERY`, `OPENROWSET`, `OPENDATASOURCE`, `OPENXML`, `DBCC`, `SHUTDOWN`, `WAITFOR` ajoutés. | `lecture_seule` ; mutants `lecture-tout-lot`, `mots-into-absent`, `mots-openquery-absent` |
| P3-3 | Résultats zippés sans contrôle de longueur : 3, 1 ou 0 entrées pour 4 étapes donnaient `ecarts=[]`. | Une entrée par étape, dans l'ordre, sous son libellé. | `resultats_tronques` ; mutants `longueur-non-controlee`, `ordre-non-controle` |
| P3-4 | Le feu vert n'est jamais lu sur GitHub : la garde compare le JSON de l'autorisation, un JSON citant `#issuecomment-1` passe. | Comportement inchangé, conforme à la demande ; c'est désormais **dit en § 5**. | — |

Avant : auto-test 48/48 (05:54Z), banc 21/21, mutants 39/39 (05:57Z). Après : auto-test **63/63** (17:23Z), banc **27/27**, mutants **51/51** (17:24Z, rc 0) — 13 mutants ajoutés, un retiré (`journal-existant`, devenu équivalent en comportement : la réservation refuse aussi un journal déjà présent). Le banc d'après, joué sur l'outil d'avant (`6e486934…`, même banc) : **20/27**, mutants tués **39/51**, rc 1 — les vérifications nouvelles sont rouges tant que l'outil n'est pas corrigé.

## 4. Essai à blanc joué sur la ligne servie (06:01:12Z–06:01:33Z)

Priorité basse. Ces essais ont été joués le matin avec l'outil **d'avant la revue** (`6e486934…`) ; `lecture`, rejouée à 17:29Z avec l'outil corrigé, rend `etat=avant (ligne unique, identite conforme)`, rc 0, même ligne qu'en §1. Les `blanc` n'ont pas été rejoués avec l'outil corrigé : le harnais et la transaction sont inchangés, seul le contrôle des résultats est plus strict (une entrée par étape, dans l'ordre, sous son libellé — ce que le harnais émet, `foreach ($step in $plan.steps)` puis `$results.Add($entry)`, lu dans l'outil). Rien n'est committé.

| Commande (avec `--config "<web.config servi>"`) | Sortie | rc |
|---|---|---|
| `blanc` | `remplace=1 relit-cible=1 controle-inverse=0 relit-residu=0`, relecture `etat=avant`, `BLANC: OK` | 0 |
| `blanc --simuler-ecart` | `garde d'ecart : JOUE -- ECRITURE ANNULEE: W279: REFUS -- etape 'simu-ecart' : 0 lu, 1 attendu`, relecture `avant`, `BLANC: OK` | 0 |
| `blanc --horodater` | mêmes nombres, `BLANC: OK` | 0 |
| `retour-arriere` (sans `--appliquer`) | plan imprimé, puis `REFUS: la ligne est « apres » ; ce geste exige qu'elle porte encore https://argumentumgames.github.io/Argumentum/docs/ontology/` | 1 |
| `pose` (sans `--go`) | un seul `REFUS`, qui nomme les cinq gardes absentes ; aucune base ouverte | 1 |

La lecture finale est identique à la première (`Url` et `LastModifiedOnDate` inchangés) ; le `web.config` servi : 76 373 octets.

## 5. La pose — à faire sous feu vert nommé, dans la fenêtre 00:00–05:00Z

```bash
python -I tools/2634-w279-repointe-menu-owl.py lecture --config "<web.config servi>"      # attendu : etat=avant
python -I tools/2634-w279-repointe-menu-owl.py pose --go --lane myia-web2 --config "<web.config servi>" \
  --webconfig-size 76373 --autorisation "@<feu-vert.json>" --journal "<dossier hors dépôt et hors arbre servi>/journal-pose-<date>.json"
python -I tools/2634-w279-repointe-menu-owl.py lecture --config "<web.config servi>"      # attendu : etat=apres
python -I tools/2634-w279-repointe-menu-owl.py temoin
```

`<feu-vert.json>` : `{"lane": "myia-web2", "feu_vert": "https://github.com/ArgumentumGames/Argumentum/issues/2634#issuecomment-<id>", "par": "ai-01", "blob": "<empreinte du blob fusionné>"}`.

- Succès : `POSE CONSTATE`, rc 0, puis `lecture` → `etat=apres`.
- **Le feu vert n'est pas lu par l'outil.** La garde compare le JSON `--autorisation` (lane, adresse du commentaire, signataire `ai-01`, empreinte du blob) : elle contrôle ce que l'opérateur déclare, pas le commentaire cité sur GitHub. C'est l'opérateur qui rapproche l'adresse et l'empreinte du commentaire de feu vert, et le compte rendu le dit.
- **Journal** : `POSE CONSTATE` ⇒ journal complété. Un journal dont le `verdict` lit encore `RESERVE` (processus interrompu, complétion impossible, état non relu) : la pose a pu être jouée ou non — relire la ligne (`lecture`) avant toute décision, ne rien rejouer à l'aveugle. `JOURNAL INCOMPLET` (rc 1) : le verdict et l'état relu sont dans la sortie ; garder cette sortie.
- **Arrêt sans rien écrire** sur tout `REFUS` ou `ECRITURE ANNULEE`. Sur `POSE NON CONSTATE` (rc 1) : ne rien rejouer, lire le journal, exécuter le retour arrière sous son propre feu vert.
- **76373** est la taille lue le 19/12 ; si le `web.config` servi a changé, le feu vert nomme la nouvelle épingle.
- Le dossier du journal est celui des journaux des grains W2 précédents, sous un nouveau sous-dossier `w2-79-<date>-pose/` (l'outil le crée). Un chemin dans un dépôt git est refusé.

## 6. Le retour arrière

Mêmes gardes que la pose ; il exige que la ligne porte encore la nouvelle adresse.

```bash
python -I tools/2634-w279-repointe-menu-owl.py retour-arriere --config "<web.config servi>"     # plan + essai à blanc
python -I tools/2634-w279-repointe-menu-owl.py retour-arriere --appliquer --go --lane myia-web2 \
  --config "<web.config servi>" --webconfig-size 76373 --autorisation "@<feu-vert-retour.json>" --journal "<dossier>/journal-retour-<date>.json"
```

Attendu : `RETOUR ARRIERE CONSTATE`. **Joué où** : en entier dans le banc (base en mémoire) ; sur la base servie, seulement sa branche de refus (§4 : rien à défaire). Son essai à blanc sur la ligne servie ne peut être joué qu'après une pose.

## 7. Le témoin servi — dans les 8 langues

`python -I tools/2634-w279-repointe-menu-owl.py temoin` lit, pour chaque langue, le code HTTP et les ancres `nav-171` de la page d'accueil ; la redirection du chemin de l'onglet, sans la suivre ; la cible ; les deux copies (HEAD). Attendu après bascule : `BASCULE: apres (apres=8 ; chemin apres)` — 8 pages à 2 ancres vers la nouvelle adresse, chemin en 302 vers elle. Tout le reste (une page en erreur, sans ancre, ou mixte, un chemin qui ne suit pas) donne `partiel`.

## 8. Entre la pose et le menu servi : le cache d'onglets

- `HostSettings.PerformanceSetting = 3` (MESURÉ). Dans l'assembly servi `DotNetNuke` 10.4.1.0, `TabCacheTimeOut = 20` ; dans `DotNetNuke.Abstractions` 10.4.1.0, `ModerateCaching = 3` (lus par réflexion).
- **La collection d'onglets est mise en cache pour 20 × 3 = 60 minutes, avec expiration glissante.** DÉRIVÉ : lu dans la source publique de DNN (branche `develop` — `TabController` → `CBO.GetCachedObject` → `DataCache` : `timeOut = CacheTimeOut × performance`, insertion avec `Cache.NoAbsoluteExpiration` et `TimeSpan.FromMinutes(timeOut)`), non décompilé depuis l'assembly servi.
- **Une mise à jour directe en SQL ne vide pas ce cache** : c'est `TabController.UpdateTab` qui appelle `ClearCache` (même source ; DÉRIVÉ). L'outil ne le vide pas non plus.
- **Conséquence** : après la pose, `lecture` dit `apres` tout de suite, et `temoin` peut encore dire `avant`. Une expiration glissante est repoussée à chaque lecture : **il n'y a pas de délai maximal**. Le menu bascule au prochain démarrage de l'application.
- **Prochain démarrage naturel** : le pool `Argumentum` redémarre sur `recycling.periodicRestart.time = 1.05:00:00` (29 h) et s'arrête après `idleTimeout = 00:20:00` sans requête (MESURÉ par `appcmd`, 06:09Z). Un seul processus de travail, démarré le 18/12 à 18:02:26Z (MESURÉ, 06:08Z). D'où, s'il n'est pas arrêté plus tôt : redémarrage vers le 19/12 23:02Z, puis vers le **20/12 04:02Z** (DÉRIVÉ de ces deux valeurs).

## 9. Ce que cette préparation ne prouve pas

- **La branche `COMMIT` du harnais n'a pas été jouée.** Les essais de la §4 sont tous en `ROLLBACK`. Que le commit ne soit pas atteint après une erreur se lit dans l'ordre des instructions du harnais (désormais épinglé par l'auto-test), cela ne se joue pas. Les chemins d'échec après un commit (journal incomplet, harnais muet) sont joués au banc contre le harnais **imité**, pas contre le vrai. Aucun second serveur SQL sur ce siège ne permet de jouer le vrai hors production (`sqllocaldb` : commande absente, MESURÉ). Le premier vrai commit est la pose.
- **Le menu et la redirection lisent `Tabs.Url`** : cohérent avec la §2 (les deux adresses sont celles de la colonne), prouvé par la pose seule. Un éditeur du site passerait par ailleurs sans doute par d'autres tables (`TabUrls`, réglages de peau) : non lu.
- **Les libellés traduits** alors que la ligne est à culture NULL : mécanisme non établi, non nécessaire au changement d'URL.
- **Le banc imite le harnais** ; il ne prouve ni le PowerShell, ni que ses fixtures ressemblent au site. Ce qui a été joué sur le site l'a été par l'outil lui-même (§2, §4).
- **Hors de ce geste** : les 120 pages qui ne sont pas des accueils (non relues par cet outil), le rendu dans un navigateur, le sort des deux copies `.owl`, `VersionGuid` et `LocalizedVersionGuid` de la ligne (non touchées ; non vérifié qu'un éditeur DNN les changerait).
- **Le banc n'est pas dans la CI** (`python-tools-tests.yml`) : le jeton d'écriture de cette lane n'a pas la portée `workflow`.

## 10. Demande de feu vert — en forme fermée

Pour ai-01, sur #2634 :

1. **OUI / NON** — poser par cet outil (blob fusionné d'empreinte `6ba1606a…`, l'outil corrigé après la revue du 19/12 ; à recalculer après fusion si le fichier diffère), une nuit nommée, fenêtre 00:00–05:00Z, avec la commande de la §5. L'empreinte de l'outil relu (`6e486934…`) n'est plus celle de l'outil exécuté : un feu vert la citant serait refusé par la garde.
2. **a / b** — **(a)** l'URL seule, par défaut, conforme à « uniquement cette URL » ; **(b)** `--horodater`, qui écrit aussi la date et l'auteur de modification. Recommandation : **(a)**.
3. **a / b** — le délai d'affichage. **(a)** aucun recyclage commandé : le menu bascule au prochain démarrage de l'application (vers 04:02Z dans la nuit du 19 au 20/12, DÉRIVÉ ; constaté au tick suivant). **(b)** un recyclage du pool nommé par le feu vert, après les poses de la nuit : bascule immédiate, quelques secondes d'indisponibilité. Recommandation : **(a)**, sauf besoin d'un affichage immédiat.
4. **Condition d'arrêt** : tout refus, tout écart, tout `POSE NON CONSTATE` — rien n'est réessayé ; retour arrière sous son propre feu vert.

La question est close quand un commentaire d'ai-01 sur #2634 nomme le blob, la nuit et les deux choix ; elle est morte sans réponse tant qu'aucun tel commentaire n'existe.

Ordre avec W2-69 (posé la même nuit, tables 2sxc) : indifférent — les deux gestes ne touchent pas les mêmes tables ; l'un et l'autre sont servis au prochain démarrage de l'application.

*web2*
