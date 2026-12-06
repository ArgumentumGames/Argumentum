# W2-42 étape 3 — poser la règle « HTTP to HTTPS » dans le `web.config` servi

**Grain** P23-83 (#2173 / pool #458), pour **W2-42 étape 3**. **Livré le 2026-12-05.**
Auteur du contrat : `po-2023` (auteur de W2-44). Ce document est la fiche d'exploitation : il dit
ce que l'outil fait, ce qu'il refuse, comment on l'exécute, et **ce qu'il ne prouve pas**.

> **Rien n'a été posé en production.** L'arbre servi de `argumentum.games` est porté par **web2** ;
> cette lane livre l'outil, son banc et cette fiche. La pose est un geste de web2 (ou d'un mandat
> explicite), précédé de l'essai à blanc ci-dessous.

---

## 1. Le problème

W2-44 a écrit la règle de redirection HTTP → HTTPS dans le **seul porteur versionné** de la
configuration IIS du site, `DNNPlatform/web.config.example` — le fichier vivant n'est **jamais
suivi** (#972 / #1049, invariant contrôlé par `tools/test_2173-w244-https-rewrite.py`). Écrire dans
le gabarit ne change donc rien au site : il faut la **poser** dans le `web.config` servi.

La pose à la main est une famille d'incidents connue :

| Geste à la main | Conséquence |
|---|---|
| coller la règle sans vérifier le module URL Rewrite | IIS refuse **tout** le fichier → **500.19 sur tout le site** |
| ré-indenter, recopier à la main | la règle posée n'est plus celle du gabarit ; la prochaine revue ne peut plus comparer |
| écraser un `<rewrite>` existant | perte silencieuse d'autres règles |
| perdre l'exemption `/.well-known/acme-challenge/` | le renouvellement du certificat casse à la prochaine échéance (panne différée de plusieurs semaines) |
| écrire par `File.Replace` (ou éditeur) | perte des droits NTFS hérités et du propriétaire — incident **mesuré** le 2026-11-29 sur ce même site (#2398) |
| pas de sauvegarde hors de l'arbre servi | retour arrière impossible une fois IIS rechargé |

## 2. Ce qui est livré

| Fichier | Rôle |
|---|---|
| [`2173-w242-pose-redirection-https.ps1`](2173-w242-pose-redirection-https.ps1) | **l'outil de pose** — essai à blanc par défaut, `-Apply` écrit |
| [`2173-w242-pose-redirection-https-autotest.ps1`](2173-w242-pose-redirection-https-autotest.ps1) | le banc : **40 fixtures jetables**, **231 contrôles** sous PowerShell 7 (224 sous 5.1 : le cas P3 y est déclaré non applicable, voir §8) |
| [`2398-acl-preserve.ps1`](2398-acl-preserve.ps1) | le module de descripteur, **réutilisé** (une seule implémentation, déjà éprouvée) |

Le gabarit lu est `DNNPlatform/web.config.example` ; la règle écrite est **la tranche de ce
gabarit**, indentation comprise — l'outil ne reformate rien.

## 3. Ce que l'outil fait

1. **Essai à blanc par défaut.** Sans `-Apply`, aucune écriture : l'outil imprime la position
   d'insertion, la longueur du texte inséré (octet pour octet la tranche du gabarit), et les deux
   empreintes SHA-256 (avant / après calculée).
2. **Sonde du module URL Rewrite** en lecture seule (registre, schéma IIS, `appcmd`).
   Module **absent** → refus. Sonde **inexécutable** → refus aussi (**fail-closed**, jamais un feu
   vert muet). L'état est **tri-valué** (`tracee` / `absente` / `indeterminee`) et le refus dit
   **pourquoi** : la trace nomme les trois sources interrogées et celle qui a manqué. Le banc
   exerce la sonde `auto` — pas seulement les modes injectés — sur un dossier Windows et une ruche
   de registre **factices** (variables du processus, remises après chaque cas).
3. **Idempotence.** Règle déjà présente **au contenu du gabarit** → code 0, aucune écriture.
   Règle du même nom **au contenu différent** → refus (code 3) avec le **diff champ par champ**.
4. **Garde d'identité.** Après insertion, retirer l'insertion redonne **exactement** le texte
   d'origine (comparaison ordinale) ; puis relecture XML, unicité de `<system.webServer>`,
   `<rewrite>`, `<rules>`, et sémantique de la règle lue égale à celle du gabarit. La garde
   d'encodage compare des **octets**, pas des chaînes : décoder puis ré-encoder peut rendre la
   même chaîne en ayant perdu un octet (U+FFFD), et une garde écrite sur les chaînes ne pouvait
   donc **jamais** refuser — mesuré le 2026-12-06, cf. §7.
5. **Fins de ligne et encodage.** Refus si le fichier servi est en style différent du gabarit
   (pas de fichier à fins de ligne mixtes) ; BOM détecté et **reproduit** (UTF-8, UTF-16, sans BOM).
6. **Sauvegarde hors de l'arbre servi**, même volume, empreinte vérifiée **avant** toute écriture.
7. **Garde « `web.config` servi suivi par git »** (#972 / #1049) : refus si le fichier servi est
   suivi — une pose sur un fichier suivi rend la revue incapable de comparer. Cette garde est
   **fail-open assumée** : quand l'état ne peut pas être tranché (`git` absent du `PATH`, `.git`
   pointant vers un gitdir absent), l'outil **imprime** `suivi git : NON EVALUABLE (<mot>)` et
   poursuit — refuser bloquerait la pose sur une machine sans git, et l'invariant est tenu par
   l'essai à blanc posté en revue. Les deux issues sont mesurées (G1 refus ; G2 et G3 trace).
8. **Écriture atomique** par le module `2398-acl-preserve.ps1` : descripteur de sécurité capturé,
   remis et vérifié (propriétaire, groupe, héritage, règles explicites).
9. **Vérification après écriture** : octets attendus, XML relu, **et relecture du descripteur**.
   Tout écart **restaure la sauvegarde** et sort en code 4, en imprimant l'état **mesuré** du
   retour arrière — quatre formes, aucune ne dit « restaurée » sans avoir relu :
   octets **et** droits vérifiés · octets seuls (aucun descripteur capturé) · octets restaurés
   mais **droits non remis** (l'écart est nommé) · restauration **non vérifiée**, avec le chemin
   de la sauvegarde à remettre à la main.
10. **Retour arrière imprimé**, avec l'empreinte à retrouver (voir §6).

## 4. Usage

```powershell
# 1. Essai à blanc (aucune écriture) — à poster tel quel dans la revue
.\docs\dnn\2173-w242-pose-redirection-https.ps1 -Root 'D:\...\webroot'

# 2. Pose, sauvegarde hors de l'arbre servi
.\docs\dnn\2173-w242-pose-redirection-https.ps1 -Root 'D:\...\webroot' `
    -Apply -BackupDir 'D:\Sauvegardes\webconfig-2026-12-XX'

# 3. Sonde d'effet (séparée : l'outil ne la fait pas)
curl.exe -sI http://argumentum.games/ | Select-String -Pattern '^HTTP/|^Location:'
```

| Code | Sens |
|---:|---|
| `0` | posée · déjà posée (idempotence) · essai à blanc concluant |
| `2` | refus — environnement, gabarit, structure, encodage, arguments |
| `3` | conflit — règle de même nom, **autre contenu** (le champ différent est nommé) |
| `4` | écriture ou vérification échouée — **retour arrière joué**, son état est **mesuré et imprimé** (octets et droits / octets seuls / droits non remis / non vérifiée) |

Sortie : lignes `[INFO]` / `[OK]` / `[REFUS]` / `[CONFLIT]` / `[ERREUR]`, `SHA256_AVANT`,
`SHA256_APRES`, `RETOUR_ARRIERE:`, puis `RESULTAT: <code>`.

Deux détails d'usage qui refusent plutôt que de deviner : **`-BackupDir` doit déjà exister**
(l'outil ne crée pas de répertoire — un chemin absent est un refus, code 2), et le nom de
sauvegarde porte l'horodatage **à la seconde** : deux poses dans la même seconde sont refusées
plutôt que de s'écraser l'une l'autre (une sauvegarde existante n'est jamais écrasée).

## 5. Séquence de fenêtre conseillée (web2)

1. **Essai à blanc** sur l'arbre servi → doit sortir `0`. Un `2` ou `3` ici se traite **avant** la
   fenêtre, pas pendant.
2. **Contrôle HTTP de l'exemption ACME** (avant pose) : la règle doit laisser passer
   `http://<hôte>/.well-known/acme-challenge/<jeton>`. Elle est dans le gabarit ; l'outil refuse si
   elle a été inversée ou retirée — deux mutants le prouvent (§7).
3. **Pose** avec `-BackupDir` hors de l'arbre servi, dans la fenêtre, sauvegarde vérifiée.
4. **Sonde d'effet immédiate** : `http://` → `301` vers `https://`, y compris avec query string ;
   l'ACME reste joignable ; une page déjà en HTTPS ne boucle pas.
5. **Journal** : `SHA256_AVANT` / `SHA256_APRES` / chemin de sauvegarde dans le compte rendu.

## 6. Retour arrière

L'outil imprime la commande exacte :

```powershell
Copy-Item -LiteralPath '<sauvegarde>\web.config.<horodatage>.bak' -Destination '<servi>\web.config' -Force
(Get-FileHash -LiteralPath '<servi>\web.config' -Algorithm SHA256).Hash -eq '<SHA256_AVANT>'
```

La seconde ligne **est** le contrôle : chaque sauvegarde est vérifiée par empreinte avant la pose.

## 7. Le banc — et ce qui le rend capable de voir un vrai défaut

**231 contrôles sur 40 fixtures jetables**, PASS sur **PowerShell 7.6.10** et sur **Windows
PowerShell 5.1.26100.9818** (**224 / 39** sous 5.1 : le cas P3 y est déclaré non applicable).
Chaque refus est **doublé d'un cas positif du même instrument** : un refus ne prouve rien si
l'instrument ne sait pas dire oui.

| Groupe | Fixtures | Ce qu'il éprouve |
|---|---|---|
| **A** | 6 | cas positifs : essai à blanc sans écriture, pose octet pour octet, idempotence et descripteur inchangé (rejoués sur la fixture d'A2), `<rewrite>` préexistant, ancre de repli sans `</httpProtocol>`, fichier sans BOM, fichier UTF-16LE, BOM UTF-8 reproduit |
| **M** | 22 | **un refus par garde** : M1 module absent (500.19) · M2 conflit de nom (code 3) · M3 exemption ACME en **deux** formes · M4 sauvegarde dans l'arbre servi · M5 XML cassé · M6 deux `<rewrite>` · M7 fins de ligne · M8 sonde indéterminée · M9 `web.config` absent · M10 règle déjà posée sans module · M11 `-Apply` sans `-BackupDir` · M12 dossier de sauvegarde inexistant · M13 gabarit introuvable · M14 racine absente · M15 gabarit à deux `<rewrite>` · M16 sans `<system.webServer>` · M17 sans `<rules>` · M18 deux règles de même nom · M19 fins de ligne mixtes · M20 ancre ambiguë · M21 octets non décodables · M22 module de droits absent |
| **P** | 4 | la sonde **réelle** (`-ModuleProbe auto`) sur un dossier Windows et une ruche de registre **factices** : schéma présent, rien du tout, ni `windir`, clé de registre seule |
| **G** | 3 | la garde « `web.config` suivi par git » : dépôt réel (refus), `git` **absent du PATH** (non évaluable, imprimé, pas de refus), `.git` **fichier** pointant vers un gitdir absent |
| **R** | 5 | le retour arrière, par un module de droits **factice** : R1 remplacement fait puis échec · R2 refus **avant** écriture · R3 droits non remissables · R4 octets dérivés · **R5 droits perdus SILENCIEUSEMENT** (la remise ne fait rien et ne lève pas : seule la relecture peut le dire) |

Un **plancher anti-effondrement** ferme le banc : si le nombre de contrôles joués tombait sous
le plancher — une condition devenue fausse, une plateforme qui saute un bloc — le banc rougirait
au lieu de compter moins en silence. Il ne s'ajoute pas au total : il **porte** sur lui. Deux
planchers, deux mesures : **200 sur Windows** (231 joués), **160 sur la CI ubuntu** (175 joués —
le bloc descripteur, A2/M22/P4/R1–R5, y est déclaré non applicable). Un plancher unique de 200
rougissait la CI sur un banc **sain** : mesuré le 2026-12-06 (run 47594772661, 175/175 verts,
seul le plancher rouge) — c'est le plancher qui était faux, pas le banc.

### Les mutants d'implémentation — **37 joués, 37 tués** (mesure 2026-12-06)

(*un seul — la branche « hors Windows » — ne rougit que sous PowerShell 7 : le cas P3 est déclaré
non applicable sous 5.1, par construction, voir §8*)

Chaque mutant est construit depuis une **ancre vérifiée** (le texte d'origine est comparé avant
toute écriture, une ancre fausse avorte la campagne), joué sur une **copie miroir** de l'outil, du
banc et du module — le dépôt n'est jamais touché — sous **les deux interpréteurs**. Un mutant est
**tué** quand au moins un cas rouge porte le libellé de la garde qu'il devait casser ; un `rc≠0`
seul ne compte pas (voir §8).

| Ce que le mutant change dans l'outil | Rouge sur |
|---|---|
| insertion décalée d'un caractère (`$anchor.Start`) | A1 (position, essai à blanc), A2 — **46 libellés** |
| attente ACME inversée (`Negate = 'false'`) | A1, A2, M3a — **24 libellés** |
| tranche écrite sans son saut de ligne final | A2 « bloc présent », A6 « bloc identique au gabarit » |
| BOM perdu à l'écriture | A2 « BOM UTF-8 préservé » — 24 libellés |
| rejeu traité comme conflit (idempotence cassée) | A3 et A5 « DÉJÀ POSÉE » — 14 libellés |
| **M1** refus sur module absent désactivé (poser) | M1 : refus, cause, 500.19, fichier inchangé — 22 libellés |
| **M5** XML illisible traité comme configuration **vide** | M5 « nomme la cause » |
| **M6** deux `<rewrite>` acceptés | M6 « nomme le compte » |
| **M8** sonde indéterminée acceptée | M8 « nomme l'état » (`etat INDETERMINE`) |
| **M9** cible sans `web.config` acceptée | M9 : refus **et** cause (l'outil plante, code `-1`) |
| **M10** règle déjà posée **sans** module acceptée | M10 « signale l'état dégradé », « 500.19 » |
| **M11** `-Apply` sans `-BackupDir` accepté | M11 : refus et cause (code `-1`) |
| **M12** dossier de sauvegarde absent accepté | M12 : refus et cause (code `-1`) |
| **M13** gabarit introuvable accepté | M13 : refus et cause (code `-1`) |
| **M14** racine absente acceptée | M14 : refus et cause (code `-1`) |
| **M15** gabarit à deux `<rewrite>` accepté | M15 : refus et cause (code `-1`) |
| **M16** sans `<system.webServer>` accepté | M16 : refus et cause (code `-1`) |
| **M17** `<rewrite>` sans `<rules>` accepté | M17 : refus et cause (code `-1`) |
| **M18** nom multiple accepté | M18 : code attendu 3, « 2 règles portent déjà le nom » |
| **M19** fins de ligne mixtes acceptées | M19 « nomme la cause » |
| **M20** ancre ambiguë acceptée | M20 : refus et cause (code `-1`) |
| **M21** octets non décodables acceptés | M21 : refus, cause, fichier inchangé |
| **M21** garde d'identité d'octets désactivée | M21 : refus (`sortie 0, attendue 2`) |
| **M22** module de droits absent accepté | M22 : refus et cause (code `-1`) |
| **P1** le schéma IIS forcé absent | P1 : présent, témoin du schéma |
| **P1/P2** sonde `auto` neutralisée | P1 (témoins) et P2 (refus attendu) |
| **P4** registre ignoré | P4 : présent, ruche factice lue |
| **P3** branche « hors Windows » retirée | P3 (cause, état, fail-closed) — **sous PowerShell 7 seulement**, par construction (§8) |
| **fail-closed** désactivé (`-not $module.Determined`) | M8, P3 |
| **G1** garde « suivi par git » désactivée | G1 : refus, cause, `#1049` |
| **G2/G3** état git `unknown` non imprimé | G2 `NON EVALUABLE (…)`, G3 `code 128` sous 7 / mot de git sous 5.1 |
| **R1/R2** remise du descripteur jamais tentée | R1 et R2 : message mesuré, descripteur d'origine |
| **R1/R3** octets de la sauvegarde jamais remis | R1 : empreinte, descripteur ; R3 : message |
| **R5** droits annoncés remis **sans relecture** (`$rightsOk = $true`) | R5 : « DROITS NON REMIS » exigé |

Trois mutations ont dû être **écrites autrement** pour pouvoir rougir, et c'est une mesure en soi :
le mutant qui **supprime** le `Fail` d'un garde laisse le message imprimé et un garde ultérieur
rendre le même code 2 (`m05`, `m06`, `m08`) — d'où les cas qui lisent la **ligne de refus**
(§8).

### La mesure qui a rendu A2 capable de voir l'incident du 2026-11-29

Premier jet : le mutant « `File.Replace` nu à la place du module » **passait** — donc la fixture ne
savait pas perdre. Mesuré sur fichiers jetables (2026-12-05), trois formes (héritage seul, ACE
explicite, explicite protégé) : **« perte detectee : False »**. Raison : le dossier servi et le
dossier de sauvegarde héritent **les mêmes** droits du même parent ; le remplacement échange deux
descripteurs identiques.

L'incident du 29/11 n'est donc **visible que par asymétrie**. Reproduit en donnant au dossier de
sauvegarde une ACE héritée supplémentaire — le temporaire naît là, et `File.Replace` **ajoute**
cette ACE au fichier servi (`D:AI(A;ID;FR;;;S-1-5-…-1001)(A;ID;FA;;;BA)…`, « perte detectee :
True »). La fixture A2 porte désormais cette asymétrie : le mutant (remplacement nu) est **rouge**
sur les deux interpréteurs à `A2 descripteur de securite inchange`, l'outil reste **vert 85/85**.

**Tolérance mesurée, documentée dans le banc** : le SDDL brut diffère d'un seul drapeau de
conteneur, `D:` → `D:AI`, une fois le descripteur remis — propriétaire, groupe, 4 ACE et héritage
identiques, y compris l'empreinte du module. L'assertion neutralise ce drapeau et rien d'autre.

## 8. Ce que rien ici ne prouve

- **Que le module URL Rewrite est installé sur la cible** : le banc **injecte** les modes
  `present` / `absent` / `broken`, et la sonde `auto` n'est exercée que sur un dossier Windows et
  une ruche de registre **factices**. Aucune fixture ne fabrique un `appcmd` : le bras `appcmd`
  de la sonde n'a donc **pas de cas positif** — il est seulement vu *absent* (P1, P2, P3).
- **Qu'un site sert en HTTPS après la pose** : c'est la sonde HTTP de W2-42 étape 3, pas l'outil.
- **Que la règle posée suffit au parc** : W2-44 définit le contrat (nom, conditions, refus
  `www.`/`myia.org`, exemption ACME) ; l'outil écrit la tranche du gabarit, il ne juge pas le
  contrat — `tools/test_2173-w244-https-rewrite.py` le juge.
- **Ce que la CI ubuntu ne voit pas** : le descripteur de sécurité (A2), M22, P4 et R1 à R5 sont
  Windows seulement et s'y déclarent « non applicable » ; Windows PowerShell 5.1 n'y existe pas.
  Ces cas ne sont mesurés que sur la machine, sur les deux interpréteurs.
- **Le module de droits doit rester MUET sur le flux de succès.** `Restore-BackupToTarget` rend son
  état *mesuré* comme valeur de retour ; un objet émis dans son corps s'y ajoute et l'appelant
  n'a plus un objet mais un tableau (`propriété « Detail » introuvable`). Le module réel ne
  s'imprime pas (« Nothing is printed »), mais un remplaçant bavard casse l'outil — mesuré le
  2026-12-06 en écrivant R5, dont le premier jet émettait une ligne : le banc rendait `-1`.
- **P3 sous Windows PowerShell 5.1** : le cas (ni `windir` ni `SystemRoot`) y est déclaré non
  applicable — sans `SystemRoot`, `Get-FileHash` ne charge plus son fournisseur sous .NET
  Framework (mesure 2026-12-06). Il tourne sous PowerShell 7 et sur ubuntu.
- **Une sauvegarde sur un autre volume** : le contrat dit « même volume » ; aucune fixture ne
  fabrique un second volume, donc ce refus n'est pas joué.
- **La relecture XML après écriture** n'a pas de mutant : le contenu écrit a déjà été validé
  avant l'écriture, et un fichier corrompu *après* coup relève de la vérification d'octets, qui a
  le sien (R4). C'est une redondance **par construction**, pas une garde mesurée.

### Deux défauts trouvés en écrivant les cas (2026-12-06)

- **La garde d'identité ne pouvait jamais refuser.** Elle comparait des **chaînes** :
  `GetString(GetBytes($text)) -ceq $text`. Un octet non décodable devient U+FFFD, qui se
  ré-encode et se relit à l'identique — mesuré : un fichier portant `0xFF` sortait en **code 0**,
  donc l'outil aurait **posé** en réécrivant l'octet invalide, hors de toute pose. Elle compare
  désormais les **octets** ; le mutant `identite-octets-desactivee`, la désactivant, est rouge.
- **Deux cas de refus ne voyaient pas leur garde.** Une mutation qui remplace le `Fail` d'un garde
  par un simple `Write-Output` laisse le **message** imprimé, et un garde ultérieur rend le même
  code 2 : les cas restaient **verts** alors que le garde visé ne décidait plus rien (mesuré : deux
  mutants survivants). Les cas lisent maintenant la **ligne de refus** (`[REFUS]` / `[CONFLIT]`),
  que `Fail` seul écrit. Le banc gagne aussi un filet : un mutant qui fait **planter** l'outil
  laisse un cas rouge (`EXCEPTION NON INTERCEPTEE`, code `-1`) au lieu de tuer le banc.

Un troisième garde est **redondant par construction** : supprimer le `Fail` du « web.config servi
n'est pas du XML valide » laisse le **même** code 2, le **même** message imprimé et **aucune**
écriture — le garde suivant (`<system.webServer>` unique) refuse un document resté vide (mesuré
2026-12-06). Il n'est pas compté comme tué : son mutant ne change aucun artefact. Ce qu'il apporte
est la **cause nommée**, et c'est cela que M5 vérifie.

- **Rien n'est posé.** Le `web.config` servi reste celui de web2, inchangé.

### Un troisième défaut, trouvé par la contre-revue po-2024 — la garde git se taisait (2026-12-06)

La garde « `web.config` suivi par git » interrogeait `git ls-files --error-unmatch -- 'web.config'`.
Le dépôt suivi écrit **`Web.config`** (majuscule : `DNNPlatform/` en porte à sa racine et dans ses
sous-dossiers), le fichier servi s'écrit **`web.config`**. Un motif **sensible à la casse** rend
code 1, lu comme « non suivi » : la garde se taisait donc exactement dans le cas qu'elle existe
pour refuser.

- **Correctif** : motif `':(icase)web.config'`. Le commentaire du code dit pourquoi.
- **Cas G4** (nouveau) : la fixture fabrique une entrée d'index au nom **MAJUSCULE** sans toucher
  au fichier sur disque (`git hash-object -w` puis `update-index --cacheinfo`), et vérifie d'abord
  les deux moitiés de l'instrument — le motif `icase` **voit** l'entrée, le motif sensible à la
  casse **ne la voit pas**.
- **Mutant mesuré** : en remettant le motif d'origine, le banc rend **3 rouges**, tous les trois sur
  G4 (`refus : sortie 0, attendue 2`, la cause, `#1049`) — les autres cas restent verts. Le défaut
  est donc réel, et le cas le voit.

**Restent à instruire, acceptés comme condition de mon accord avant toute pose réelle** (grains
proposés par po-2024) : **C2** le quadrant « module rend la main, droits non remis » n'est pas
couvert (son mutant X1 survit vert) ; **C3** la docstring du seam d'auto-test peut annoncer un
`present` qu'elle n'a pas mesuré ; **C4** le « 37 joués / 37 tués » n'est pas rejouable faute de
harnais de campagne. Ces trois points ne sont **pas** traités dans ce commit.

## 9. État

| Élément | État |
|---|---|
| Outil + banc + fiche | dans cette branche, PR ouverte |
| CI | entrée 27 de `.github/workflows/python-tools-tests.yml` + job `w2-42-pose-redirection-autotest` |
| Banc exécuté | **231 contrôles / 40 fixtures** verts sous PowerShell 7.6.10, **224 / 39** sous Windows PowerShell 5.1 ; mutants joués hors CI, tableau en §7 |
| Ce que la CI garde, et ce qu'elle ne garde pas | le job `w2-42-pose-redirection-autotest` rejoue le banc sous **pwsh sur ubuntu**, où **175 contrôles** s'exécutent : il ne voit **ni** la moitié descripteur (A2, M22, R1 à R5 : Windows seulement), **ni** Windows PowerShell 5.1. Les chiffres ci-dessus sont une **mesure du siège**, pas ce que la CI rejoue. Un **plancher anti-effondrement** (200 sur Windows, 160 sur la CI) empêche en revanche une CI verte qui compterait moins |
| Pose en production | **non faite** — geste de web2, après essai à blanc |
