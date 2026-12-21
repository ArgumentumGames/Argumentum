# W2-82 (#2586) — Poser les descriptions des 5 sous-pages dans les 8 langues : l'outil, le banc, l'essai à blanc

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-21 · **Issue** : #2586 · **Portée** : préparation — **aucune pose** (aucun feu vert nommé d'ai-01) ; essai à blanc joué sur la base servie le 21/12 à 00:41–00:42Z.
**Instruments** : `tools/2586-w282-pose.py` (bibliothèque standard seule) ; banc hors ligne `tools/test_2586-w282-pose.py`. Les 8 fichiers du skin au dépôt portent l'état cible du patch (§ 6).

## La demande

Citée du commentaire d'ai-01 du 20/12 (21:03Z, c.7894502708) sur #2586 :

> **Décision de l'owner, ce soir en direct** : « Publie tous les textes stp, on fera la relecture en prod ». Elle couvre la pose de ces descriptions : il ne reste à nommer que l'outil et la fenêtre.
>
> 1. **L'outil.** Il lit ce registre et pose la description de chaque sous-page, sur l'onglet DNN localisé de chaque langue. Il y a au plus 40 cellules (5 sous-pages × 8 langues) ; le plan dit combien changent, et le `fr` est déjà servi. Il offre `inventaire`, `plan`, essai à blanc, pose et retour arrière, comme les outils de W2-55 et W2-69. Il épingle le blob du registre et la taille du `web.config` servi.
> 2. **Le banc.** Auto-test et mutants : une description posée sur le mauvais onglet ou dans la mauvaise langue est refusée, et un registre dont l'empreinte diffère aussi.
> 3. **L'essai à blanc** sur la base servie, publié ici. ai-01 nomme ensuite la fenêtre, en citant le blob fusionné de l'outil.

## En bref

- **Il n'y a pas d'« onglet DNN localisé » par langue** : la localisation de contenu DNN est désactivée (`PortalSettings.ContentLocalizationEnabled=False`, MESURÉ), une seule ligne `Tabs` par onglet, `CultureCode` NULL. Le geste à 40 cellules se répartit donc ainsi (§ 2) : **5 cellules `fr` dans `dbo.Tabs.Description`** (la description native de DNN), **35 cellules dans 7 resx de culture** (`Meta.Description.Tab<TabID>`), lues par un petit patch de `theme-body.ascx` (repli sur `Meta.Description`).
- **Le `fr` n'est pas déjà servi depuis le registre** : le 21/12 à 00:17Z, les 5 sous-pages `fr` servent encore l'ancien texte partagé de 103 caractères (« Argumentum est un jeu de cartes d'éducation à l'argumentation et de découverte des arguments fallacieux ») ; leurs lignes `Tabs.Description` sont vides (0 o) ou NULL (MESURÉ, § 1). Les 5 cellules `fr` du registre **changent** donc le servi ; le plan le dit (`changent=40`).
- **L'outil** : `inventaire`, `plan`, `blanc` (lecture seule par construction) ; `pose` et `retour-arriere --appliquer` sous `--go`, `--autorisation` (lane, adresse du feu vert, `par: ai-01`, **sha256 de l'outil exécuté**), fenêtre 00:00–05:00Z, siège, taille épinglée du `web.config` servi, blob du registre épinglé. Journal réservé avant toute écriture ; sauvegarde des 8 fichiers ; écriture **sur place** avec SDDL mesuré avant/après ; une transaction de 20 étapes pour les 5 `UPDATE`.
- **Le banc** : `BANC: 18/18 verifications OK | mutants tues 42/42` (21/12 00:39Z, rc 0). Une description posée sur le mauvais onglet, dans la mauvaise langue ou sur un fichier d'une autre empreinte est refusée et classée `inconnu`/`deroge` avant toute écriture ; un registre modifié d'un caractère est refusé.
- **L'essai à blanc sur la base servie** (00:41–00:42Z) : `INVENTAIRE: onglets=avant ; fichiers=avant ; etat=avant` ; `PLAN: 40 cellules (5 fr via Tabs.Description, 35 via resx) ; changent=40 ; deja conformes=0` ; `BLANC: OK` (transaction annulée, 20 étapes attendues, relecture `onglets=avant`, 8/8 copies passent à `apres`, originaux intacts) ; `--simuler-ecart` → la garde fait annuler (`etape 'simu-ecart' : 0 lu, 1 attendu`), `BLANC: OK`.
- **Aucune pose, aucun `web.config`, aucun recyclage forcé.** Le feu vert nommé d'ai-01 reste à venir ; il devra citer le blob fusionné de l'outil (§ 8).

Tous les chiffres sont **mesurés** sur ce siège le 21/12 (00:17–00:42Z), sauf mention DÉRIVÉ, SUPPOSÉ ou RAPPORTÉ. Les chemins entre chevrons (`<web.config servi>`, `<arbre servi>`) sont des paramètres : aucun chemin de machine n'est écrit ici.

## 1. État mesuré sur la base servie — 21/12, avant toute écriture

`python -I tools/2586-w282-pose.py inventaire --config "<web.config servi>" --webconfig-size 76373` (00:41:41Z, lecture seule) :

- **Registre** : `docs/dnn-localization/page-descriptions.csv`, sha256 `4ed430bd219be9d419593714d4a224dd8e1ad3756e9085573d217316f50c2c5d`, **7 866 o** (LF), blob `2e413be1ca5059268a84fa15f261eea1e3bcf6ab`, 40 cellules — identique au blob fusionné de #2632.
- **`web.config` servi** : **76 373 o** (épinglé 76 373, concorde) ; `ContentLocalizationEnabled=False`.
- **Onglets (`dbo.Tabs`, 5 lignes lues, `PortalID` 1, `IsDeleted` False, `CultureCode` NULL)** :

| TabID | `TabName` | `UniqueId` | `Description` lue | état |
|---:|---|---|---|---|
| 169 | Argumentation | `29b81c4d-8f1b-4b8b-ab38-48a5b622bfd6` | vide (0 o) | `avant` |
| 152 | Règles | `ffdde5bf-1ed3-494c-9086-a3fa29c5de0b` | vide (0 o) | `avant` |
| 150 | Téléchargements | `d80d093f-6cd8-4860-801e-d37313541f73` | NULL | `avant` |
| 151 | Amis | `bfc87e54-b93b-4f09-aedd-419935b22f49` | NULL | `avant` |
| 148 | Actus | `7f5474b9-0561-49b1-81b5-4788facccc77` | vide (0 o) | `avant` |

- **Les 8 fichiers du skin dans `<arbre servi>`** : tous à l'état `avant` (empreinte LF épinglée) —
  `theme-body.ascx` 28 861 o (sha256 `7c37ee85…`, **CRLF** sur disque, le contenu normalisé LF est celui du blob) ; `2shine.en-US.resx` 2 181 o (`333bbf60…`) ; `ru-RU` 3 092 o (`4cb23993…`) ; `pt-BR` 2 833 o (`de65c9f2…`) ; `es-ES` 2 843 o (`1100d47f…`) ; `ar-SA` 3 021 o (`6362d3dd…`) ; `fa-IR` 2 998 o (`be8c75e4…`) ; `zh-CN` 2 757 o (`f023d3f3…`). Les 7 resx portent `Meta.Description` (oui) et **0 clé `Meta.Description.Tab*`** ; `fr-FR` (1 804 o, sans `Meta.*`) n'entre pas dans le geste.
- **Témoin servi d'avant** — `tools/2586-seo-sondes.py --routes / /Argumentation /Règles /Téléchargements /Amis /Actus` (00:17:51Z, 48 lignes, 48 réponses 200, `desc_n=1`, `hreflang=9`, `RESULT|OK`) : en `fr`, l'accueil porte son texte propre (95 caractères) et **les 5 sous-pages partagent encore l'ancien texte de 103 caractères** ; dans les 7 autres langues, les 6 routes portent la description de l'accueil. C'est l'écart N12 que la pose doit fermer.

## 2. La conception — pourquoi `Tabs.Description` pour `fr` et une clé de resx par onglet pour les 7 autres

Mécanisme lu dans les sources DNN (DÉRIVÉ, non exécuté ici) : `Default.aspx` prend `PortalSettings.ActiveTab.Description` s'il est non vide, sinon `PortalSettings.Description` (`dnn_defaultpage.cs` 712-718), et l'émet dans `<meta name="description">` (424-435). Par-dessus, `theme-body.ascx` (`OnPreRender`) appelle `LocalizeMetaTag("description", "Meta.Description")` : quand la page sert déjà une meta non vide, le skin la remplace par la valeur du resx de la culture si elle existe.

- **`fr`** : le resx `fr-FR` ne porte aucun `Meta.*` (contrat `SkinResxMetaContractTests` : les pages `fr` servent leur meta native, `Tabs.138` sur `/`, `PortalLocalization` sur `/Actus`) ; le skin n'y touche donc pas. Écrire `Tabs.Description` de chaque onglet suffit : `ActiveTab.Description` devient non vide et la page `fr` sert le texte du registre. **5 cellules.**
- **Les 7 autres langues** : `ContentLocalizationEnabled=False` → pas de ligne `Tabs` par culture où poser 7 textes. Le resx de culture porte déjà `Meta.Description` (texte de l'accueil), que le skin applique à tout onglet non-`fr` : c'est précisément l'écart N12. Le geste ajoute donc à chaque resx **5 clés `Meta.Description.Tab<TabID>`** (une par sous-page, valeur = cellule de la langue) et patche `theme-body.ascx` pour demander d'abord cette clé, puis **retomber** sur `Meta.Description` : un onglet sans clé propre (accueil 138, autres onglets) garde exactement ce qu'il servait. **35 cellules.**
- **`theme-body.ascx` — 4 ancres, chacune exigée unique** : (1) le bloc de commentaire `#1946` reçoit 3 lignes `#2586 W2-82` ; (2) l'appel devient `LocalizeMetaTag("description", "Meta.Description.Tab" + PortalSettings.ActiveTab.TabID, "Meta.Description")` ; (3) la signature gagne `string fallbackKey = null` ; (4) le corps lit le repli quand la clé par onglet est vide et n'écrit que si `s != resxKey && s != fallbackKey`. L'appel `keywords` reste à deux arguments.
- **Ce qui n'est pas touché** : `2shine.fr-FR.resx`, `2shine.de-DE.resx` (culture hors des 8 langues du jeu), les autres onglets (138, 149, 171…), `web.config`, aucune autre colonne de `Tabs`, aucun autre fichier. Le contrat `SkinResxMetaContractTests` reste satisfait : `fr-FR` sans `Meta.*` ; les 7 cultures gardent `Meta.Description` ; les clés `Menu.*` intactes.

## 3. L'outil — `tools/2586-w282-pose.py`

Empreinte : **86 759 o** (LF), sha256 `701f4e27a39588da2696f8db38f1db181adbc41a15deb4bc9f47383ad44d9703`. Auto-test : `SELFTEST W282: 52/52 OK`.

- **Modes** : `selftest`, `inventaire`, `plan`, `blanc` (jamais d'écriture durable) ; `pose`, `retour-arriere` (écriture ; le retour n'écrit qu'avec `--appliquer`).
- **Registre** : lu par défaut dans le dépôt, normalisé LF, **trois empreintes épinglées** (sha256, nombre d'octets, blob git) comparées avant usage ; forme vérifiée (en-tête, 5 lignes dans l'ordre des onglets, cellule non vide, sans espace de bord ni `< >`, unique).
- **Classement des fichiers du skin** : chaque fichier est normalisé (refus BOM, CR isolé, fins de ligne mixtes), son empreinte LF est comparée aux épingles `AVANT`/`APRES` du fichier ; elle tombe sur `avant`, `apres`, sinon **`inconnu`** (et le détail dit pourquoi). Une description posée sur le **mauvais onglet** ou dans la **mauvaise langue** ne tombe sur aucune épingle : l'ensemble est `inconnu` et le geste est refusé avant la base. Même logique côté SQL : chaque ligne `Tabs` doit porter le `TabID`, le `UniqueId`, `PortalID = 1`, `IsDeleted = 0`, `CultureCode` NULL, le `TabName` attendu, et `Description` ∈ {NULL, '', cellule `fr` de **sa** route} — toute autre valeur rend `deroge` (ou `melange`).
- **`plan`** : 40 cellules (langue, route, onglet, porteur, avant, après, change) ; compte `changent` / `deja conformes`.
- **`blanc`** : vérifie la taille épinglée du `web.config`, l'état `avant` des deux côtés, calcule et vérifie les 8 patchs sur **copie temporaire** (relue à l'état `apres`), joue les **20 étapes** SQL (`pose-<tab>` 1 ligne attendue, `relit-<tab>` 1, `inverse-<tab>` 0, `vide-<tab>` 0 ; par onglet) dans **une transaction TOUJOURS annulée**, puis relit les onglets hors transaction (`avant` exigé). `--simuler-ecart` joint une 21ᵉ étape fausse : la garde du harnais doit annuler, sinon `GARDE INERTE`.
- **`pose`** — refus **avant la base** : `--go` ; `--lane` (défaut `myia-web2`) ; siège (`hote()` = lane) ; fenêtre 00:00–05:00Z (borne haute exclue) ; `--autorisation` JSON : `{"lane": "myia-web2", "feu_vert": "<URL d'un commentaire #issuecomment-N de l'issue ou d'une PR>", "par": "ai-01", "blob": "<sha256 de l'outil exécuté>"}` (pour un commentaire d'issue, préfixer `--autorisation @<fichier>` ou coller le JSON) ; taille du `web.config` servi égale à `--webconfig-size` (défaut 76 373) ; `--journal` à créer, hors de tout dépôt git et de l'arbre servi ; `--bacas` absent ou vide, hors dépôt et hors arbre servi. Puis : sauvegarde des 8 fichiers (`<nom>.orig`, relus égaux), **réservation du journal en création exclusive** (un journal déjà présent est un refus ; rien n'est écrit avant), SDDL mesuré avant, écriture **sur place** des 7 resx puis de l'ascx (mêmes droits : SDDL comparé après), transaction `commit` des 20 étapes, relecture des 8 fichiers et des 5 lignes, SDDL, verdict imprimé **`POSE CONSTATE`** (rc 0) ou `POSE NON CONSTATE` (rc 1). Le journal porte : outil, empreinte de l'outil, hôte, UTC, registre, taille du `web.config`, autorisation, chemins, 8 fichiers (octets et sha256 avant/après), 5 lignes (avant_null, avant, après), SDDL avant/après, verdict.
- **`retour-arriere`** : sans `--appliquer`, simple blanc (sauvegardes relues, transaction annulée, état comparé). Avec `--appliquer` : mêmes gardes que `pose` (journal existant), sauvegardes **relues et comparées à l'empreinte du journal avant toute écriture**, fichiers remis depuis les sauvegardes là où ils ne sont pas déjà `avant`, transaction de retour (NULL / `''` / ancien texte selon la ligne d'origine), relecture, verdict **`RETOUR ARRIERE CONSTATE`** ; un état partiellement déjà revenu n'empêche pas le retour (seules les étapes nécessaires sont jouées).
- **Harnais** : lecteur PowerShell, transaction `READ UNCOMMITTED`, toujours annulée, texte en **liste fermée** (2 lots constants) ; écrivain PowerShell, étapes paramétrées préparées, une transaction, `COMMIT` seulement en mode `commit`, tout écart d'un `attendu` lève et annule. Chaque étape d'écriture appartient à une liste fermée de 9 formes ; aucune valeur n'est interpolée dans le SQL. La chaîne de connexion n'est jamais imprimée ni écrite (masquée dans les erreurs).
- **Ce que l'outil ne fait pas** : aucun recyclage d'application, aucun `web.config`, aucune clé hors des 5 sous-pages, aucune autre écriture. Les resx et l'ascx sont recompilés par le cache de dépendance de fichier de DNN/ASP.NET ; `Tabs.Description` suit à l'expiration du cache d'onglets ou au recyclage suivant.

## 4. Le banc — `tools/test_2586-w282-pose.py`

`python -I tools/test_2586-w282-pose.py` → **`BANC: 18/18 verifications OK | mutants tues 42/42`** (21/12, 00:39:56Z, priorité basse, rc 0). 49 046 o, sha256 `1640e2abc864756cb64ec2c6ab37c3c99a5f61d4277d91777cc87e917caa919e`.

- **Hors ligne, bibliothèque standard seule** : une table `Tabs` SQLite (les 5 onglets dans leur état mesuré — `''` sauf 150/151 NULL —, la page d'accueil 138, deux onglets hors périmètre, le réglage `ContentLocalizationEnabled`) joue le SQL **même** de l'outil ; un arbre temporaire porte les 8 fichiers (ascx en CRLF, resx en LF), construits par le banc à partir de ses **propres** ancres et blocs attendus, avec ses propres épingles injectées dans le module instrumenté — le banc ne lit ni les ancres ni les épingles de l'outil. Le harnais est **imité** (et sait mentir : `simulacre` rend l'attendu sans rien jouer).
- **18 vérifications vertes sur l'outil**, chacune **rouge sur une version dont une ligne est changée** — 42 mutants, un par garde ou calcul : registre sans contrôle d'empreinte ; appel `LocalizeMetaTag` remis à 2 arguments ; repli retiré du corps ascx ; valeurs resx prises dans la mauvaise langue ; échappement XML retiré ; contrôle du bloc inséré neutralisé ; table des cultures `en → ru-RU` ; onglet 169 → 152 ; classement d'état acceptant toute valeur ou ignorant `UniqueId` ; `blanc` en `commit` ; copie temporaire non écrite ; réservation de journal retirée ; `DEJA POSE` inerte ; verdict constaté sans relecture ; gardes `--go`, lane, blob, `par`, forme du feu vert, siège, taille du `web.config`, journal absent / déjà présent / en dépôt, bacas — neutralisées une à une ; fenêtre inerte ; retour : `NULL` remis en `''`, vérification des sauvegardes retirée, constat sans contrôle d'état, blanc en `commit` ; SDDL ignoré ; fins de ligne mixtes acceptées ; empreinte sans normalisation CRLF ; masque inerte ; liste fermée du lecteur élargie ou retirée ; formes d'écriture élargies ; texte du harnais (un seul `Commit()` dans la branche `commit`, `Rollback()` ×2, `READ UNCOMMITTED` sans `Commit()` dans le lecteur).
- **Ce que le banc n'épingle pas** : le PowerShell réel (il est imité). Le harnais réel a été joué sur la base servie par l'essai à blanc (§ 5) et l'erreur forcée `--simuler-ecart` ; le chemin `commit` du harnais réel n'a été joué que sur fixtures synthétiques.
- **Non câblé en CI** : le jeton GitHub de ce siège n'a pas la portée `workflow` ; ajouter un pas à `python-tools-tests.yml` reste à faire par qui l'a (commande : `python -I tools/test_2586-w282-pose.py`).

## 5. L'essai à blanc sur la base servie — 21/12, 00:41–00:42Z

Toutes les commandes sous priorité basse (`BELOW_NORMAL`), `python -X utf8 -I tools/2586-w282-pose.py <mode> --config "<web.config servi>" --webconfig-size 76373` :

| Heure UTC | Mode | Sortie (extraits) | rc |
|---|---|---|---:|
| 00:41:41 | `inventaire` | `INVENTAIRE: onglets=avant ; fichiers=avant ; etat=avant` ; `web.config servi : 76373 o (epingle 76373 ; concorde) ; ContentLocalizationEnabled=False` ; `Tab*=0` sur les 7 resx | 0 |
| 00:41:54 | `plan` | `PLAN: 40 cellules (5 fr via Tabs.Description, 35 via resx) ; changent=40 ; deja conformes=0` | 0 |
| 00:42:00 | `blanc` | `BLANC W282 -- transaction ROLLBACK, 20 etapes ; 8 fichiers patchs verifies sur COPIE` ; `transaction : rollback ; etapes lues : pose-169=1 relit-169=1 inverse-169=0 vide-169=0 … pose-148=1 relit-148=1 inverse-148=0 vide-148=0` ; `relecture hors transaction : onglets=avant` ; `copies : 8/8 fichiers passent a l'etat apres (empreinte epinglee), originaux intacts` ; `BLANC: OK` | 0 |
| 00:42:13 | `blanc --simuler-ecart` | `21 etapes` ; `garde d'ecart : JOUE -- ECRITURE ANNULEE: W282: REFUS -- etape 'simu-ecart' : 0 lu, 1 attendu` ; `relecture hors transaction : onglets=avant` ; `BLANC: OK` | 0 |

Lecture : les 5 `UPDATE` touchent chacun exactement 1 ligne (l'`inverse` en retrouve 0 : la condition d'ancienne valeur est jouée), la transaction est annulée et la base relue reste `avant` ; les 8 patchs tombent sur les empreintes `APRES` épinglées ; la garde d'écart du harnais réel annule bien la transaction. **Aucune écriture n'a été committée** : ni en base, ni dans `<arbre servi>`, ni dans le `web.config`.

## 6. Ce que la PR change au dépôt

- `tools/2586-w282-pose.py` (86 759 o) et `tools/test_2586-w282-pose.py` (49 046 o).
- **Les 8 fichiers du skin au dépôt passent à l'état cible du patch** (`git diff --numstat` : `theme-body.ascx` 7/3 lignes ; les 7 resx 17/0 chacun — le bloc de commentaire et 5 clés) ; leurs blobs valent les épingles `APRES` de l'outil :

| Fichier | o (LF) | sha256 (LF) |
|---|---:|---|
| `theme-body.ascx` | 29 343 | `ee63125c75f2a90f16513b7295cc0f53a55e00688cf28d65e4ec76e55dfbfc9a` |
| `2shine.en-US.resx` | 3 601 | `2680f1244e1f136dd8a5e6f64900dd322c520d15766a16e1de1d38c73c65fcee` |
| `2shine.ru-RU.resx` | 5 126 | `f63a28a405b622f0c5975b2fc2e31cd5a69bac4b2506f0b9832a09fa7dfd8c01` |
| `2shine.pt-BR.resx` | 4 268 | `eb2bcb9d3b64637d46834442333ec38da004d8cd0967719d9803f69bd8fba168` |
| `2shine.es-ES.resx` | 4 303 | `91b2980c652f58696f0d501bdc0000cec411bb5279c6d3346e757c2e508b4374` |
| `2shine.ar-SA.resx` | 4 713 | `a15c3eb3d25aaa10a2fa8c30adb7dc3a4f582e327c628e61664a51a540882f8a` |
| `2shine.fa-IR.resx` | 4 913 | `084403f8379432526c798fbf2cbe9c2769fda253330eae4d32d6fc7ca05998b3` |
| `2shine.zh-CN.resx` | 4 117 | `ebc2616a9f565a66e499fa71975787cdbd77e1ea2a44324f4e8c6c8a6138eeb4` |

  Le dépôt porte donc **l'état cible**, vérifiable par `git show <ref>:<chemin> | sha256sum` ; `<arbre servi>` reste à l'état `avant` jusqu'à la pose (l'outil y écrit le même patch, depuis `<arbre servi>` lui-même).
- La fiche (ce document) et sa ligne d'index au `README.md` du dossier.

Effet de bord assumé : après la pose, `<arbre servi>` = état `APRES` = dépôt. Un `retour-arriere --appliquer` remet `<arbre servi>` à `AVANT` sans toucher au dépôt, qui reste alors en avance (divergence à connaître avant toute copie dépôt → arbre).

## 7. Ce qui n'a pas été vérifié

- **Aucune pose** : ni en base, ni dans `<arbre servi>`. L'effet servi des descriptions (que `/Argumentation`, `/Règles`, `/Téléchargements`, `/Amis`, `/Actus` servent le texte du registre dans les 8 langues, en `fr` par `Tabs.Description`, ailleurs par `Meta.Description.Tab<TabID>`) est **DÉRIVÉ** des sources DNN et du skin ; il sera mesuré après la pose par `tools/2586-seo-sondes.py` (0 écart N12).
- **Le délai de bascule** : les resx/ascx suivent au rechargement du cache de dépendance de fichier ; `Tabs.Description` suit à l'expiration du cache d'onglets ou au recyclage suivant (aucun recyclage forcé par cet outil).
- Le banc **imite** le harnais PowerShell ; il n'est pas câblé en CI (§ 4).
- Le build .NET n'a pas été rejoué sur ce siège (1 vCPU) ; les contrats C# qui lisent les 8 fichiers ne changent pas de verdict par lecture (`SkinResxMetaContractTests` : `fr-FR` sans `Meta.*`, `Meta.Description` présent dans les 7 cultures, clés `Menu.*` intactes) — CI à confirmer.

## 8. Le feu vert attendu

Pour que `pose` puisse écrire, il faut un commentaire d'ai-01 qui : nomme la **fenêtre** (00:00–05:00Z) et **cite le blob fusionné de l'outil** — `git show <ref>:tools/2586-w282-pose.py | sha256sum` → `701f4e27a39588da2696f8db38f1db181adbc41a15deb4bc9f47383ad44d9703` — puis la commande, par exemple :

```
python -I tools/2586-w282-pose.py pose --config "<web.config servi>" --webconfig-size 76373 \
  --go --autorisation '{"lane":"myia-web2","feu_vert":"https://github.com/ArgumentumGames/Argumentum/issues/2586#issuecomment-<id>","par":"ai-01","blob":"701f4e27a39588da2696f8db38f1db181adbc41a15deb4bc9f47383ad44d9703"}' \
  --journal "<fichier hors dépôt et hors arbre servi, à créer>" --bacas "<dossier absent ou vide, hors dépôt et hors arbre servi>"
```

Après la pose : rejouer `tools/2586-seo-sondes.py` (attendu : 0 écart N12 sur les sous-pages), lire le verdict et le journal, et publier sur #2586.

Avant la fenêtre : la prévol du § 9, avec les vrais chemins de `--journal` et `--bacas`. Aucun des 8 fichiers du skin n'est recopié vers `<arbre servi>` avant la pose (§ 9).

## 9. Prévol et états à connaître avant le feu vert

Ces points viennent de la revue structurelle de la PR (21/12 : aucun P1, aucun P2, cinq P3 et une question). L'outil n'a pas changé (empreinte du § 8).

**Prévol sans effet de bord.** Sans `--go`, `pose` refuse avant de lire la base, de réserver le journal ou d'écrire une sauvegarde : `gardes_production` est sa première instruction, et elle rend la liste complète des écarts en une ligne.

```
python -I tools/2586-w282-pose.py pose --config "<web.config servi>" --webconfig-size 76373 \
  --journal "<fichier de la pose>" --bacas "<dossier de la pose>"
```

Mesuré le 21/12 à 14:56:40Z (siège web2, outil de tête de PR, priorité basse, sans `--autorisation`) : `REFUS: --go absent ; hors fenetre 00:00-05:00Z (2026-12-21 14:56:40Z) ; autorisation : objet JSON attendu, absent`, sortie 1, rien créé. Il ne reste que les trois écarts attendus hors feu vert : les gardes de lane, de siège, de taille du `web.config` (76 373 o), de chemin du journal et de `--bacas` sont levées. Le soir de la pose, dans la fenêtre et avec l'autorisation du feu vert mais toujours sans `--go`, la ligne attendue est `REFUS: --go absent` seule ; tout autre écart se lève avant de jouer la commande du § 8.

- **`--autorisation` est auto-déclarée.** La garde en vérifie la forme (adresse d'un commentaire de l'issue, `lane`, `par` = `ai-01`, `blob` = sha256 de l'outil exécuté) ; elle ne lit pas le commentaire. C'est une garde procédurale : le feu vert cite le sha256 (§ 8), la lane le recopie dans `--autorisation`, et le rapport de pose redonne l'adresse du commentaire et l'empreinte.
- **État partiel si le harnais SQL échoue après les fichiers.** Les 8 fichiers sont écrits sur place avant le `COMMIT`. Sur échec du harnais, l'état lu est `fichiers=apres ; onglets=avant` : les 7 langues autres que `fr` ont leur description propre (resx et skin), pas le `fr` (DÉRIVÉ des sources, non mesuré). Alors `pose` refuse (il exige l'état `avant`) et `retour-arriere --appliquer` porte la même fenêtre 00:00–05:00Z : ni reprise ni retour avant la nuit suivante. Conduite à tenir : ne rien rejouer ; passer `inventaire`, lire le journal, publier sur #2586 et attendre la décision d'ai-01.
- **Aucune copie dépôt → arbre servi entre la fusion et la pose.** Une recopie des 8 fichiers du skin hors outil mettrait `<arbre servi>` à l'état `apres` sans journal : `pose` refuserait et `retour-arriere` n'aurait rien à lire. Aucun pipeline du dépôt ne touche `<arbre servi>` (`static.yml` ne déploie que GitHub Pages).
- **`de-DE`.** Le resx `2shine.de-DE.resx` n'est pas modifié et ne porte aucune clef `Meta.*` (6 `<data>`, 0 `Meta.*` ; le fichier de base `2shine.resx` non plus : 8 et 0). Sous cette culture, `CultureString("Meta.Description.Tab<TabID>")` rendrait `null`, son repli sur `Meta.Description` aussi, et la balise `description` resterait ce que `master` sert : aucun changement de comportement. `de-DE` n'est pas une des langues du portail (9 `alternate` servis = 8 langues + `x-default` d'après la revue, non re-mesuré ici).
- **Banc non câblé en CI** (§ 7). Le pas `python -I tools/test_2586-w282-pose.py` se place à la suite de `test_2586-page-descriptions.py` dans `.github/workflows/python-tools-tests.yml` ; il reste à porter par un compte qui a la portée `workflow`.

*web2*