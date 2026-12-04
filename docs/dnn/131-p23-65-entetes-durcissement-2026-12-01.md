# #131 (P23-65) — durcissement des en-têtes de réponse : le remède et son autotest

Mesuré le 2026-12-01 sur `52bdb4a3` (origine `master`), complété le même jour après l'essai à blanc de web2 (`61180ed8`). **Le script n'a été exécuté sur aucun `web.config` réel** — ni production, ni préproduction, ni copie : uniquement sur les fichiers synthétiques de son autotest. L'exécution sur la production appartient à web2, après publication de sa sortie de dry-run sur le dashboard.

## Ce que le script fait

[`131-entetes-durcissement.ps1`](131-entetes-durcissement.ps1) édite le `web.config` d'une racine DNN, sur le modèle de [`2398-remede-codedom.ps1`](2398-remede-codedom.ps1) :

- **dry-run par défaut** ; l'écriture exige `-Apply` et un `-BackupDir` situé hors de la racine servie et sur le même volume ;
- l'encodage déclaré, le BOM et les fins de ligne sont conservés ; le fichier est remplacé de façon atomique, son descripteur de sécurité remis en place (fonctions de [`2398-acl-preserve.ps1`](2398-acl-preserve.ps1), à copier avec le script) ; en cas d'échec, retour à la sauvegarde ;
- il **n'imprime rien du fichier** hormis les lignes qu'il insère.

Les paliers suivent la décision d'ai-01 sur #131 (commentaire 7290824262) :

| Palier | Ce qui est écrit | Commande |
|---|---|---|
| 1 (défaut) | `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin` (valeur paramétrable), et `requireSSL="true"` sur `<httpCookies>` | `-Palier 1` |
| 3 | `Strict-Transport-Security: max-age=N` | `-Palier 3 [-HstsMaxAge 300\|86400\|31536000] [-HstsConfirmeCertificat]` |
| anonymousIdentification (P23-73) | Uniquement `cookieRequireSSL="false"` → `"true"` sur l'unique élément `<anonymousIdentification>` sous `<configuration><system.web>` | `-Palier anonymousIdentification` |

Le palier 2 (CSP en `Report-Only`) n'était **pas** couvert au 2026-12-01 : sa valeur attendait l'inventaire des origines de P23-66. Il l'est depuis le 2026-12-05 — `-Palier 2 [-CspPolicy "<valeur>"]`, valeur de P23-66 par défaut, écrite telle quelle ou refusée (vide, hors ASCII imprimable, caractère impossible dans un attribut XML, pas de `default-src`, directive vide), jamais réparée. Essai à blanc joué sur le fichier servi (lecture seule) le 2026-12-05 ; la pose n'est pas faite.

Pour ce palier isolé, l'élément absent, doublé, mal placé, sans attribut ou portant une valeur différente de `false` est refusé ; la valeur déjà `true` est également refusée, et non traitée comme `DEJA PRESENT`. Le résultat est comparé au document et au texte d'origine avant écriture. L'essai sur le fichier servi et toute pose restent du ressort de web2 ; ce test local ne les constitue pas.

Trois issues, trois codes de sortie :

- **0 — `DEJA PRESENT`** : tout ce qui est demandé est déjà en place (même nom, même valeur) ; rien n'est écrit, aucune sauvegarde n'est ajoutée.
- **0 — `EFFECTUE`** (avec `-Apply`) : les entrées manquantes ont été ajoutées.
- **2 — `REFUSE`** : cas non couvert, fichier intact — pas de `<customHeaders>`, `<customHeaders />` vide, pas de `<httpCookies>`, enfant inconnu dans `<customHeaders>` (autre que `<add>`, `<remove>`, `<clear>`), entrée homonyme présente deux fois, `-Apply` sans `-BackupDir`, sauvegarde dans l'arbre servi, déclaration d'encodage contredisant les octets.

## Le plafond HSTS

Un `max-age` long est retenu par les navigateurs et ne se reprend pas. Le script refuse donc toute valeur supérieure à 300 secondes tant que `-HstsConfirmeCertificat` n'est pas donné — **y compris en dry-run** — et la vérification a lieu avant toute écriture. Il n'écrit jamais `includeSubDomains` ni `preload`.

Le critère de la confirmation (certificat valide sur chaque nom d'hôte desservi) n'a **pas encore été mesuré** : la levée du plafond vers un jour puis un an reste une décision d'ai-01/web2.

## Ce qui le prouve

[`131-entetes-durcissement-autotest.ps1`](131-entetes-durcissement-autotest.ps1) écrit des fichiers `web.config` **fictifs**, portant un faux secret (`SYNTHETIC-SECRET-MARKER`). Les 48 contrôles d'origine couvrent les paliers 1 et 3 :

- C1 dry-run n'écrit rien ; C2 les octets écrits sont exactement ceux attendus, construits indépendamment (BOM et CRLF conservés, une sauvegarde identique à l'original) ;
- C3 idempotence ; C4 valeur différente refusée ; C5 plafond HSTS, avec et sans confirmation ;
- C6 cas refusés ; C7 UTF-16 LE avec BOM et fins de ligne LF ;
- C8 et C9 **mutants** : une copie du script sans le plafond ne refuse plus 86400 ; une copie sans le test d'idempotence écrit une sauvegarde là où le script n'en écrit pas — l'autotest voit bien ce qu'il prétend voir ;
- C11 `<remove>` et `<clear>` dans `<customHeaders>` : laissés en place, les entrées nouvelles arrivent **après le dernier enfant** ; un enfant inconnu reste refusé ; deux mutants de plus (refus de `<remove>` remis ; entrées écrites avant les enfants existants) sont vus ;
- C10 aucune exécution n'a imprimé le faux secret.

Le palier `anonymousIdentification` (P23-73) ajoute **53 contrôles**, mesurés le 2026-12-03 sous Windows PowerShell 5.1, toujours sur fichiers fictifs :

- à blanc : rien d'écrit, plan, taille, empreinte du résultat et écart mesuré ;
- avec `-Apply` : octets écrits identiques à un attendu construit indépendamment (UTF-8 avec et sans BOM, CRLF et LF ; UTF-16 LE avec BOM), sauvegarde et empreinte conformes ;
- refus (sortie 2, fichier intact, pas de sauvegarde) : élément absent, en double, hors de `<system.web>`, attribut absent ou d'une autre valeur, déjà à `true` même avec `-Apply`, `-Apply` sans `-BackupDir` ; un palier inconnu est refusé par le paramètre lui-même ;
- cas pièges : espaces autour de `=`, guillemets simples, `>` dans une valeur, sosies dans un commentaire et dans la valeur d'un autre attribut ; le palier s'applique sans `<customHeaders>` ni `<httpCookies>` ; le palier 1, sur un fichier qui porte l'élément, n'y touche pas ;
- un contrôle inverse : la comparaison d'octets voit un écart d'un bit ;
- six **mutants** exécutés avec `-Apply` : aucun n'écrit sur son cas. Cinq sont arrêtés par une autre garde du script, le sixième refuse un cas que le script traite. Les deux derniers injectent un défaut que la comparaison des arbres XML ne voit pas ou tolère : l'écart textuel et la valeur de l'attribut sont ainsi chacun nommés par le contrôle qui les refuse. Les messages de refus sont bâtis en chaînes (`[string]`), car sous Windows PowerShell 5.1 `int + chaîne` levait `PSInvalidCastException` avant le refus nommé. Ils montrent que ces contrôles voient le changement, pas qu'une écriture fautive aurait eu lieu.

L'autotest est appelé par la suite xUnit (`DnnHeadersHardeningContractTests`) sous Windows PowerShell 5.1. Les contrats lisent aussi dans le source le plafond HSTS et les deux changements d'attributs distincts ; les octets sont vérifiés par l'autotest, pas par ces recherches textuelles.

## Correctif de contre-lecture (2026-12-03, po-2024, #2462 c.7363407742)

Le premier banc laissait vert un plantage de diagnostic : ses contrôles cherchaient un fragment présent aussi dans le texte d'une exception. Ils exigent désormais `REFUSE (1) : le document resultant` et l'absence d'`ARRET INATTENDU`. Deux mutations externes rejouées contre les deux nouvelles assertions : le refus de l'écart textuel neutralisé (`if ($false) { Refuse`) → le mutant 9 seul échoue ; la valeur forcée (`$anValueOk = $true -or …`) → le mutant 10 seul échoue. Dans les deux cas : 101 contrôles, 1 échec, sortie 1, aucun `ARRET INATTENDU`.

## Incident du 2026-12-01 : l'outil a refusé le fichier servi

Première version (PR #2447, fusionnée `934d44f0`) : tout enfant de `<customHeaders>` autre que `<add>` était refusé. L'essai à blanc de web2 sur le fichier servi (W2-31) a donc rendu `REFUSE (2)` — **aucun fichier écrit**. Le fichier ouvert par trois `<remove>` : l'autotest n'avait jamais eu ce cas sous les yeux, et ses 40 contrôles ne voyaient pas ce qu'ils ne contenaient pas. Correctif (PR de suivi) : `<remove>` et `<clear>` sont acceptés et laissés à leur place ; les entrées vont après le dernier enfant.

## Limites et pièges

- **Modèle à un seul cas d'espacement** : l'autotest place les entrées existantes sur des lignes propres, indentées. Le script traite le cas de la balise fermante en fin de ligne, mais il n'est pas éprouvé sur un `web.config` minifié.
- **PowerShell 5.1 lancé depuis PowerShell 7** : le `PSModulePath` hérité cache les cmdlets (`Get-FileHash`, `Get-Acl`… « non reconnu »). Le test retire cette variable de l'environnement enfant ; un opérateur qui lance le script depuis `pwsh` doit faire de même ou partir de `powershell.exe`.
- **Scripts sans BOM** : les deux fichiers sont en ASCII pur — un littéral accentué y changerait de sens entre un poste en page de codes 65001 et un runner en 1252 (cf. P23-56, PR #2445, incident de CI du 30/11).
- Contre-revue du script : po-2024. Fusion : ai-01. Exécution : web2.
