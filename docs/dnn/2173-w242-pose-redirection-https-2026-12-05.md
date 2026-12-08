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
| [`2173-w242-pose-redirection-https-autotest.ps1`](2173-w242-pose-redirection-https-autotest.ps1) | le banc : **52 fixtures jetables**, **324 contrôles** sous PowerShell 7 (317 sous 5.1 : le cas P3 y est déclaré non applicable, voir §8) — depuis le 07/12 (§10) ; à la livraison du 05/12 : 43 / 250 et 42 / 243 |
| [`tools/2173-w242-mutant-campaign.py`](../../tools/2173-w242-mutant-campaign.py) | **la campagne de mutants** : **43 mutants** (38 à la livraison, 5 ajoutés le 07/12 — §10.4) ; chaque mutant porte son ancre unique, sa forme mutante et le cas du banc qui doit le tuer. C'est elle qui rend le compte de §7 **rejouable** par une commande |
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
   Le **seam** d'auto-test (`ARGUMENTUM_W242_REGISTRY_ROOT`) retire une trace, mais il peut
   aussi **inventer** un verdict : une ruche factice portant une sous-clé fait conclure
   « module présent » (mesuré, cas P4). En **pose** (`-Apply`), l'outil **refuse** (code 2)
   de poser sur un verdict fabriqué — et le refus **précède la sauvegarde** ; en essai à
   blanc, il **imprime** que ce verdict peut être celui d'une ruche factice, pas de la
   machine.
3. **Idempotence.** Règle déjà présente **au contenu du gabarit** → code 0, aucune écriture.
   Règle du même nom **au contenu différent** → refus (code 3) avec le **diff champ par champ**.
4. **Garde d'identité.** Après insertion, retirer l'insertion redonne **exactement** le texte
   d'origine (comparaison ordinale) ; puis relecture XML, unicité du `<system.webServer>` **de
   racine** (enfant direct de `<configuration>` — les `<location>` en portent d'autres, ignorés :
   §10), unicité de `<rewrite>`, `<rules>`, et sémantique de la règle lue égale à celle du gabarit. La garde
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

**250 contrôles sur 43 fixtures jetables**, PASS sur **PowerShell 7.6.10** et sur **Windows
PowerShell 5.1.26100.9818** (**243 / 42** sous 5.1 : le cas P3 y est déclaré non applicable).
*Mesure du 2026-12-06, à la livraison du banc.* Depuis le 07/12 (§10) : **324 / 52** sous
PowerShell 7.7.0 et **317 / 51** sous Windows PowerShell 5.1.26100.33822.
Chaque refus est **doublé d'un cas positif du même instrument** : un refus ne prouve rien si
l'instrument ne sait pas dire oui.

| Groupe | Fixtures | Ce qu'il éprouve |
|---|---|---|
| **A** | 6 (12 depuis le 07/12) | cas positifs : essai à blanc sans écriture, pose octet pour octet, idempotence et descripteur inchangé (rejoués sur la fixture d'A2), `<rewrite>` préexistant, ancre de repli sans `</httpProtocol>`, fichier sans BOM, fichier UTF-16LE, BOM UTF-8 reproduit ; depuis le 07/12, **A8 à A11 : la règle se pose dans le `<system.webServer>` de racine d'un fichier servi qui en porte un par `<location>`** (§10.3) |
| **M** | 22 (25 depuis le 07/12) | **un refus par garde** : M1 module absent (500.19) · M2 conflit de nom (code 3) · M3 exemption ACME en **deux** formes · M4 sauvegarde dans l'arbre servi · M5 XML cassé · M6 deux `<rewrite>` · M7 fins de ligne · M8 sonde indéterminée · M9 `web.config` absent · M10 règle déjà posée sans module · M11 `-Apply` sans `-BackupDir` · M12 dossier de sauvegarde inexistant · M13 gabarit introuvable · M14 racine absente · M15 gabarit à deux `<rewrite>` · M16 sans `<system.webServer>` · M17 sans `<rules>` · M18 deux règles de même nom · M19 fins de ligne mixtes · M20 ancre ambiguë · M21 octets non décodables · M22 module de droits absent · depuis le 07/12, **M23 racine pas seule sur sa ligne · M24 deux `<system.webServer>` de racine · M25 `<system.webServer>` seulement sous `<location>`** (§10.3) |
| **P** | 6 | la sonde **réelle** (`-ModuleProbe auto`) sur un dossier Windows et une ruche de registre **factices** : schéma présent, rien du tout, ni `windir`, clé de registre seule, et **P5 le seam d'auto-test défini pendant une POSE** (refus), doublé de son contrôle positif — sans la variable, la même pose passe |
| **G** | 3 | la garde « `web.config` suivi par git » : dépôt réel (refus), `git` **absent du PATH** (non évaluable, imprimé, pas de refus), `.git` **fichier** pointant vers un gitdir absent |
| **R** | 6 | le retour arrière, par un module de droits **factice** : R1 remplacement fait puis échec · R2 refus **avant** écriture · R3 droits non remissables · R4 octets dérivés · **R5 droits perdus SILENCIEUSEMENT** (la remise ne fait rien et ne lève pas : seule la relecture peut le dire) · **R6 le module rend la main SANS lever** (aucun signal ne vient de lui : seul le descripteur **relu par l'outil** peut le dire) |

Un **plancher anti-effondrement** ferme le banc : si le nombre de contrôles joués tombait sous
le plancher — une condition devenue fausse, une plateforme qui saute un bloc — le banc rougirait
au lieu de compter moins en silence. Il ne s'ajoute pas au total : il **porte** sur lui. Deux
planchers, deux mesures : **200 sur Windows** (250 joués), **160 sur la CI ubuntu** (196 joués,
**mesurés** au run 47671489255 du 2026-12-06 — voir §9 — le bloc descripteur, A2/M22/P4/R1–R6, y
est déclaré non applicable). Depuis le 07/12 (§10.5) : **274 sur Windows** (324 et 317 joués),
**234 sur la CI** (270 attendus, dérivés jusqu'à la mesure de la PR). Un
plancher unique de 200 rougissait la CI sur un banc **sain** : mesuré le 2026-12-06 (run
47594772661, 175/175 verts, seul le plancher rouge) — c'est le plancher qui était faux, pas le banc.

### Les mutants d'implémentation — **43 mutants, rejouables par une commande** (38 mesurés le 2026-12-06, 5 ajoutés le 2026-12-07)

La fiche annonçait « 37 joués, 37 tués » sans dire **comment** on recompte ce chiffre : aucun
fichier du dépôt ne portait l'ancre de chaque mutant, sa forme mutante, ni le cas qui doit le
tuer. Ce harnais comble ce manque : [`tools/2173-w242-mutant-campaign.py`](../../tools/2173-w242-mutant-campaign.py).

```bash
python -I tools/2173-w242-mutant-campaign.py                    # la campagne complète (siège)
python -I tools/2173-w242-mutant-campaign.py --shell powershell  # sous Windows PowerShell 5.1
python -I tools/2173-w242-mutant-campaign.py --profil ci        # le sous-ensemble rejoué en CI
python -I tools/2173-w242-mutant-campaign.py --ids x1-relecture-descripteur-desactivee
python -I tools/2173-w242-mutant-campaign.py --profil tous      # tout, y compris ce que le harnais déclare hors périmètre (§10.5)
```

Le dépôt n'est **jamais** touché : l'outil, le banc, le module de droits et le gabarit sont
copiés dans un temporaire **hors de tout dépôt git** (un `.git` dans un ancêtre réveillerait
les cas qui mesurent le dépôt de l'outil — mesuré : une copie **dans** le dépôt joue 4
contrôles de moins). Le banc joue d'abord un **témoin** (la copie non mutée) : s'il n'est pas
vert, la campagne s'arrête — une campagne jouée sur un banc rouge ne prouve rien. Chaque
mutant est ensuite appliqué sur la copie, le banc rejoue, la copie est restaurée. Un mutant
est **tué** quand le banc sort en code non nul **ET** qu'un libellé rouge porte le cas
attendu : un `rc≠0` seul ne compte pas (le banc peut mourir d'une autre cause). Une ancre
fausse **avorte** la campagne au lieu de muter le mauvais endroit. Un cas tueur qui n'existe
que sur Windows rend le mutant **hors périmètre** ailleurs — pas « survivant ».

*Mesuré le 2026-12-06 sur le siège, sous PowerShell 7.6.10 : **38 mutants joués, 38 tués, 0
hors périmètre** (témoin vert : 250 contrôles, 43 fixtures) — dont
`x1-relecture-descripteur-desactivee`, **rouge sur R6**. Sous Windows PowerShell 5.1 :
**37 mutants joués, 37 tués, 1 hors périmètre** (témoin vert : 243 contrôles, 42 fixtures) —
le mutant `p3-branche-hors-windows-retiree` est **hors périmètre** : son cas tueur (P3) est
déclaré non applicable sous 5.1.*

| Mutant | Fichier | Ce qu'il change | Doit rougir sur | Où |
|---|---|---|---|---|
| `x1-relecture-descripteur-desactivee` | outil | La RELECTURE du descripteur par l outil desactivee : seul temoin du quadrant « module rend la main, droits non remis » | `R6` | Windows |
| `c3-seam-refus-desactive` | outil | Le refus de poser sur un verdict FABRIQUE (seam d auto-test) transforme en Write-Output : la pose passe | `P5` | toutes (CI) |
| `c1-git-motif-sensible-a-la-casse` | outil | Motif git sensible a la casse : la garde se tait sur un depot qui porte `Web.config` | `G4` | toutes (CI) |
| `m1-refus-module-absent-desactive` | outil | Refus « module absent » desactive : la regle se pose sur un site ou IIS refusera le fichier entier | `M1` | toutes |
| `m5-xml-illisible-traite-vide` | outil | Le refus « XML invalide » devient un simple ecrit : la cause n est plus nommee par la ligne de refus | `M5` | toutes |
| `m6-deux-rewrite-acceptes` | outil | Deux sections <rewrite> acceptees | `M6` | toutes |
| `m8-sonde-indeterminee-acceptee` | outil | Sonde INDETERMINE acceptee (le garde ne decide plus) | `M8` | toutes |
| `m9-cible-absente-acceptee` | outil | Une cible sans web.config est acceptee | `M9` | toutes |
| `m10-deja-posee-sans-module-accepte` | outil | Regle deja posee MAIS module absent : l etat degrade n est plus signale | `M10` | toutes |
| `m11-apply-sans-backupdir-accepte` | outil | -Apply sans -BackupDir accepte : la pose n aurait pas de retour arriere | `M11` | toutes |
| `m12-dossier-de-sauvegarde-absent-accepte` | outil | Repertoire de sauvegarde inexistant accepte | `M12` | toutes |
| `m13-gabarit-introuvable-accepte` | outil | Gabarit introuvable accepte | `M13` | toutes |
| `m14-racine-absente-acceptee` | outil | Racine absente acceptee | `M14` | toutes |
| `m15-gabarit-a-deux-rewrite-ajoute` | outil | Gabarit a deux sections <rewrite> accepte | `M15` | toutes |
| `m16-sans-systemwebserver-accepte` | outil | Fichier servi sans <system.webServer> accepte | `M16` | toutes |
| `m17-rewrite-sans-rules-accepte` | outil | <rewrite> sans <rules> accepte | `M17` | toutes |
| `m18-nom-multiple-accepte` | outil | Deux regles de meme nom acceptees | `M18` | toutes |
| `m19-fins-de-ligne-mixtes-acceptees` | outil | Fins de ligne mixtes acceptees | `M19` | toutes |
| `m20-ancre-ambigue-acceptee` | outil | Ancre ambigue acceptee (le refus devient un ecrit) | `M20` | toutes |
| `m21-octets-non-decodables-acceptes` | outil | Octets non decodables acceptes : l outil reecrirait le fichier avec U+FFFD | `M21` | toutes |
| `m21-identite-comparee-sur-les-chaines` | outil | Garde d identite des octets neutralisee ($sameBytes toujours vrai) : la relecture octet par octet disparait, la garde ne peut plus jamais refuser | `M21` | toutes |
| `m22-module-de-droits-absent-accepte` | outil | Module de preservation des droits absent accepte : File.Replace perd les droits (incident du 2026-11-29) | `M22` | Windows |
| `p1-schema-iis-force-absent` | outil | Le schema IIS factice ne decide plus : le temoin de P1 disparait | `P1` | toutes |
| `p2-sonde-auto-annonce-present` | outil | La sonde annonce « present » sans lire le disque : le refus « module absent » ne vient plus | `P2` | toutes |
| `p3-branche-hors-windows-retiree` | outil | La branche « hors Windows » retiree : l etat devient determinable alors qu il ne l est pas (fail-closed perdu) | `P3` | toutes (pwsh >= 6) |
| `p4-registre-ignore` | outil | La ruche factice n est plus lue : le registre decide (le temoin de P4 change) | `P4` | Windows |
| `fail-closed-refus-retire` | outil | Le fail-closed devient un simple ecrit : l etat n est plus decide | `M8\|P3` | toutes |
| `g1-garde-suivi-par-git-desactivee` | outil | La garde « web.config suivi par git » desactivee | `G1` | toutes |
| `g23-etat-git-inconnu-non-imprime` | outil | L etat NON EVALUABLE n est plus imprime : la garde se tait sans le dire | `G2\|G3` | toutes |
| `r12-remise-du-descripteur-jamais-tentee` | outil | Le retour arriere ne remet plus les DROITS : il ne rend que les octets | `R1` | Windows |
| `r13-octets-de-la-sauvegarde-jamais-rendus` | outil | Les octets ne sont jamais rendus : le retour arriere n annule rien | `R1\|R3` | Windows |
| `r5-droits-annonces-sans-relecture` | outil | Les droits sont annonces remis SANS relecture : une restauration promise, non lue | `R5` | Windows |
| `a1-insertion-decalee-d-un-caractere` | outil | Sur l ANCRE DE REPLI (sans </httpProtocol>), la regle est inseree un caractere plus loin : plus la tranche du gabarit, et l outil refuse | `A6` | toutes |
| `a1-insertion-collee-a-httpProtocol` | outil | Sur l ancre principale, la regle est collee a </httpProtocol> sans le saut de ligne : ce n est plus la tranche du gabarit a sa position | `A1\|A2` | toutes |
| `acme-attente-inversee` | outil | L attente ACME est inversee dans l outil : le gabarit sans exemption passe | `A1\|M3` | toutes |
| `tranche-ecrite-sans-son-saut-de-ligne` | outil | La tranche ecrite perd son saut de ligne final | `A2\|A6` | toutes |
| `bom-perdu-a-l-ecriture` | outil | Le BOM du fichier servi est perdu a l ecriture | `A2` | toutes |
| `rejeu-traite-comme-conflit` | outil | Le rejeu est traite comme un conflit : l idempotence est cassee | `A3\|A5` | toutes |
| `l1-racine-lue-par-axe-descendant` | outil | Avant le 07/12 : tous les descendants lus comme racine (17 dans le fichier de production, refuse en code 2) | `A8` | toutes (CI) |
| `l2-racine-relue-par-axe-descendant` | outil | Relecture apres insertion sur l axe descendant : la pose juste est refusee en code 4 | `A8` | toutes (CI) |
| `l3-ancres-cherchees-dans-tout-le-fichier` | outil | Ancres cherchees hors de la racine : ancre ambigue, ou DERNIER `</rewrite>` du fichier pris (celui d un `<location>`) | `A8` | toutes (CI) |
| `l4-tranche-de-racine-non-verifiee` | outil | La premiere paire bien formee est prise pour la racine : un `<system.webServer>` en commentaire devient la racine | `A11` | toutes |
| `l5-racine-introuvable-acceptee` | outil | Refus devenu un ecrit : l outil continue sans tranche de racine | `M23` | toutes |

Trois mutations ont dû être **écrites autrement** pour pouvoir rougir, et c'est une mesure en
soi : le mutant qui **supprime** le `Fail` d'un garde laisse le message imprimé et un garde
ultérieur rendre le même code 2 (`m5-xml-illisible-traite-vide`, `m6-deux-rewrite-acceptes`,
`m8-sonde-indeterminee-acceptee`) — d'où les cas qui lisent la **ligne de refus** (§8).

Une mutation a dû être **élargie** : `$sameBytes = $true` seul ne suffit pas, la relecture
octet par octet qui suit rattrape la différence (`m21-identite-comparee-sur-les-chaines`) —
c'est le **bloc entier** qu'il faut neutraliser pour que la garde d'identité ne puisse plus
jamais refuser.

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
- **Ce que la CI ubuntu ne voit pas** : le descripteur de sécurité (A2), M22, P4 et R1 à R6 sont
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
  désormais les **octets** ; le mutant `m21-identite-comparee-sur-les-chaines`, qui neutralise la
  relecture octet par octet, est rouge (mesuré : c'est le **bloc entier** qu'il faut couper —
  `$sameBytes = $true` seul est rattrapé par la boucle qui suit).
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

**Les trois points qui restaient à instruire sont traités** (grain P24-93, contre-revue
po-2024 du 2026-12-06, branche `fix/2173-banc-g4-r6`) :

- **C2 — le quadrant « module rend la main, droits non remis »** est couvert par le cas
  **R6** : un module factice remplace le fichier, **ne remet pas les droits et rend la main
  sans lever**. Aucun signal ne vient de lui : le seul témoin est l'outil, qui **relit** le
  descripteur après le remplacement. Le mutant **X1** (cette relecture désactivée) est rouge
  sur R6 — avant ce cas, il **survivait vert**, et rien ne s'en apercevait.
- **C3 — le seam d'auto-test** : la docstring affirmait « il ne peut que RETIRER des
  témoignages, jamais en inventer ». C'est **faux** : une ruche factice qui porte une
  sous-cle fait conclure « module présent » (le cas P4 s'en sert). Une pose ne peut pas
  s'appuyer sur un verdict fabriqué — sans module réel, IIS refuse le fichier entier
  (500.19). En pose (`-Apply`), le seam est donc **refusé** (code 2), et le refus **précède
  la sauvegarde**. En essai à blanc il reste autorisé, et l'outil **imprime** que ce
  verdict peut être celui d'une ruche factice et non de la machine. Le cas **P5** couvre
  les deux moitiés (refus en pose ; contrôle positif — sans la variable, la même pose
  passe).
- **C4 — le « 37 joués / 37 tués » n'était pas rejouable** : rien dans le dépôt ne portait
  l'ancre de chaque mutant. `tools/2173-w242-mutant-campaign.py` porte désormais la
  campagne : chaque mutant y a son **ancre unique** (vérifiée avant toute écriture : une
  ancre fausse avorte la campagne), sa **forme mutante** et le **cas du banc qui doit le
  tuer**. Le compte de §7 est donc celui que la commande affiche.

## 9. État

| Élément | État |
|---|---|
| Outil + banc + fiche | première livraison fusionnée sur `master` (PR #2516, grain P23-83) ; la révision du 2026-12-06 (C2, C3, C4 — grain P24-93) est portée par la **PR #2541** (branche `fix/2173-banc-g4-r6`) |
| CI | entrée 27 de `.github/workflows/python-tools-tests.yml` + job `w2-42-pose-redirection-autotest`, qui rejoue le banc **puis** le sous-ensemble CI de la campagne de mutants (`python -I tools/2173-w242-mutant-campaign.py --profil ci`) |
| Banc exécuté | **250 contrôles / 43 fixtures** verts sous PowerShell 7.6.10, **243 / 42** sous Windows PowerShell 5.1 (mesuré le 2026-12-06 après P5 et R6 : +19 contrôles, +3 fixtures par rapport à 231 / 40) ; la campagne de mutants se rejoue par `python -I tools/2173-w242-mutant-campaign.py`, compte en §7 |
| Ce que la CI garde, et ce qu'elle ne garde pas | le job `w2-42-pose-redirection-autotest` rejoue le banc sous **pwsh sur ubuntu**, où **196 contrôles** s'exécutent (**mesuré** au run 47671489255 du 2026-12-06 : `AUTOTEST: PASS (196 controles, 35 fixtures)`, témoin vert de la campagne inclus ; avant ce run, le chiffre était **dérivé** — 185 mesurés dans le log du job de la tête du 2026-12-06, run 47619055723, + les 11 contrôles de P5, qui ne dépendent pas de la plateforme) : il ne voit **ni** la moitié descripteur (A2, M22, R1 à R6 : Windows seulement), **ni** Windows PowerShell 5.1. Les chiffres ci-dessus sont une **mesure du siège**, pas ce que la CI rejoue. Un **plancher anti-effondrement** (200 sur Windows, 160 sur la CI) empêche en revanche une CI verte qui compterait moins. La CI rejoue en outre **deux mutants de la campagne** (le motif git insensible à la casse et le refus de poser sur un verdict fabriqué) — mesurés sur ubuntu au même run : `CAMPAGNE: PASS (2 mutants joues, 2 tues, 0 hors perimetre)` ; la campagne complète reste une commande locale : elle est lente |
| Pose en production | **non faite** — geste de web2, après essai à blanc |
| Révision du 07/12 — W2-42 (3) | le `<system.webServer>` de **racine** : outil (trois sites), banc (+9 fixtures, +74 contrôles), campagne (+5 mutants) — branche `fix/2173-w242-pose-racine-system-webserver` (web2), contre-revue po-2024 ; détail §10 |
| Banc exécuté (07/12) | **324 contrôles / 52 fixtures** sous PowerShell 7.7.0 et **317 / 51** sous Windows PowerShell 5.1.26100.33822, mesurés sur le siège web2 ; la CI attend **270 / 44** (**dérivés**, §10.5) |
| Épingles du fichier servi (07/12, lecture seule) | 75 733 o ; `<system.webServer>` de racine L80–143 ; `</httpProtocol>` L142 ; seize `<location>` (L982 à L1092) ; essai à blanc de l'outil corrigé : code 0, `position : ligne 142, juste apres </httpProtocol>`, 640 caractères, et « 16 autre(s), non enfants directs de <configuration> : ignores » — §10.6 |

## 10. Addendum du 2026-12-07 — W2-42 (3) : le `<system.webServer>` de **racine**

**Grain web2**, sur la décision d'ai-01 du 07/12 (#458, ligne W2-42 (3)) : web2 corrige les XPath de
l'outil — le `system.webServer` **enfant direct de `<configuration>`** — et ajoute dans la même PR
le cas de banc (`system.webServer` sous `<location>`) et le mutant qui tue la régression ;
contre-revue po-2024, propriétaire du banc. **Rien n'est posé** : l'outil corrigé doit être fusionné
avant la pose (§5).

### 10.1 Le défaut, mesuré

L'essai à blanc du 06/12 sur le fichier servi a rendu `[REFUS] on attend exactement un
<system.webServer> (trouve 17). RESULTAT: 2`. Ce fichier porte **un** `<system.webServer>` enfant
direct de `<configuration>` et **seize** autres, un par `<location>` : une forme saine, que le banc
ne connaissait pas — toutes ses fixtures n'en avaient qu'un.

### 10.2 Trois sites, pas deux

La décision nomme deux lignes, les deux XPath. Le code en comptait **trois** : corrigés les deux
premiers, le troisième aurait refusé juste après, sur le fichier servi (dix-sept lignes
`<system.webServer>`, dix-sept lignes `</system.webServer>`).

| Site | Avant le 07/12 | Depuis le 07/12 |
|---|---|---|
| Lecture (XPath) | `//*[local-name()="system.webServer"]` — tous les descendants : 17 sur le fichier servi | `/*[local-name()="configuration"]/*[local-name()="system.webServer"]` — l'enfant direct. Les autres sont comptés à part et nommés par une ligne `[INFO]` quand le compte de racine est mauvais |
| Plan d'insertion (texte) | une seule ligne `<system.webServer>` et une seule `</system.webServer>` dans **tout** le fichier, refus sinon ; ancres `</httpProtocol>`, `</rewrite>`, `</rules>` cherchées dans **tout** le fichier | la tranche de racine est **identifiée** — chaque paire (ouvrante, fermante) est essayée, une paire n'est retenue que si sa tranche, analysée seule, est exactement l'élément que le XML a trouvé ; les ancres se cherchent dans cette tranche seule |
| Relecture après insertion (XPath) | même axe descendant | même axe qu'à la lecture |

Deux conséquences, l'une et l'autre visées par un cas de banc. Avec le seul XPath de lecture
corrigé, un fichier servi portant un `</httpProtocol>` **dans un `<location>`** aurait été refusé
(ancre ambiguë) ; portant un `<rewrite>` dans un `<location>` placé **après** la racine, la règle
aurait été composée **dans ce `<location>`** — le plan prenait le dernier `</rewrite>` du fichier —,
ce que la relecture refusait en code 4.

Un refus est **nouveau** : le `<system.webServer>` de racine introuvable en texte — pas seul sur sa
ligne —, code 2, cause nommée (M23). Deux refus **disparaissent** (« ouvrant introuvable ou
multiple », « fermant introuvable ou multiple ») : ils n'avaient ni cas ni mutant, et refusaient
précisément le fichier de production.

**Limite, dite.** Si un commentaire porte une copie **octet pour octet** de l'élément de racine,
placée avant lui, la copie est retenue pour la racine ; la relecture après insertion refuse alors la
pose (code 4, aucune écriture) : l'outil se trompe du côté **fermé**. Aucune fixture ne fabrique ce
cas.

### 10.3 Cas de banc ajoutés — 9 fixtures, 74 contrôles

| Cas | Fixture | Ce qu'il éprouve |
|---|---|---|
| **A8** | racine sans `<rewrite>` ; un `<location>` portant un `</httpProtocol>`, un autre un `<rewrite>` | essai à blanc, pose, rejeu : la règle est dans la **racine**, à la ligne du `</httpProtocol>` de racine — numéro **calculé sur la fixture avant l'appel** ; retirer l'insertion redonne l'original, `<location>` compris ; les règles des `<location>` sont intactes |
| **A9** | `<rewrite>` en racine ; un `<location>` **avant** et un **après**, tous deux avec des règles | la règle est ajoutée au `<rules>` de **racine** (le deuxième `</rules>` du fichier) ; celles des `<location>` sont intactes |
| **A10** | règle de même nom **dans un `<location>` seulement** | ni conflit ni « déjà posée » : la règle se pose en racine, celle du `<location>` n'est pas touchée, le rejeu dit « déjà posée » |
| **A11** | `<system.webServer>` **en commentaire avant** la racine | la racine identifiée est la vraie (deuxième paire) ; l'insertion tombe après la fin du commentaire |
| **M23** | racine pas seule sur sa ligne | refus, cause nommée |
| **M24** | deux `<system.webServer>` enfants directs | refus « (trouvé 2) » ; celui du `<location>` est compté à part |
| **M25** | `<system.webServer>` **seulement** sous `<location>` | refus « (trouvé 0) » — avant, l'axe descendant en lisait un et prenait un `<location>` pour la racine |

Deux défauts de **l'instrument**, trouvés et corrigés en écrivant ces cas (ils sont dans les
commentaires du banc) : un assistant qui rend une valeur **par le pipeline** capture les `[ROUGE]`
de ses propres assertions — le cas plantait sans dire pourquoi ; et les variables PowerShell étant
insensibles à la casse, un paramètre `[ref]$Doc` et une locale `$doc` n'en font qu'une — le cas
rougissait sur « XML valide » alors que le fichier l'était.

### 10.4 Mutants ajoutés — 5, la campagne en compte 43

| Mutant | Ce qu'il remet | Doit rougir sur | Mesuré le 07/12 (PowerShell 7.7.0) |
|---|---|---|---|
| `l1-racine-lue-par-axe-descendant` | l'axe descendant à la lecture — **le défaut d'origine** | `A8` | tué : `A8 essai a blanc : sortie 2, attendue 0` |
| `l2-racine-relue-par-axe-descendant` | l'axe descendant à la relecture | `A8` | tué : `A8 essai a blanc : sortie 4, attendue 0` |
| `l3-ancres-cherchees-dans-tout-le-fichier` | les ancres cherchées dans tout le fichier | `A8` | tué : `A8 essai a blanc : sortie 2, attendue 0` |
| `l4-tranche-de-racine-non-verifiee` | la première paire bien formée prise pour la racine | `A11` | tué : `A11 essai a blanc : sortie 4, attendue 0` |
| `l5-racine-introuvable-acceptee` | le refus devenu un écrit | `M23` | tué : `M23 : refus : sortie -1, attendue 2` |

Mesure du 07/12 sur le siège web2 (PowerShell 7.7.0), sur la version finale, en deux passages :

- la campagne complète (`python -X utf8 -I tools/2173-w242-mutant-campaign.py`, 20:46:54 → 21:02:10 UTC) :
  `CAMPAGNE: PASS (37 mutants joues, 37 tues, 6 hors perimetre)`, témoin vert (**324 contrôles, 52 fixtures**). Les
  cinq mutants `l` sont tués, avec les libellés du tableau ; les six écartés sont les mutants à cas tueur Windows
  seulement, que le harnais n'a pas joués sur ce siège (§10.5) ;
- ces six, rejoués à part (`--profil tous --ids x1-relecture-descripteur-desactivee,m22-module-de-droits-absent-accepte,`
  `p4-registre-ignore,r12-remise-du-descripteur-jamais-tentee,r13-octets-de-la-sauvegarde-jamais-rendus,`
  `r5-droits-annonces-sans-relecture`, 21:09:41 → 21:12:31 UTC) : `CAMPAGNE: PASS (6 mutants joues, 6 tues,`
  `0 hors perimetre)`.

Soit **43 mutants joués, 43 tués**, mesurés en deux passages sur ce siège. `l1`, `l2` et `l3` portent `ci: True` :
le sous-ensemble rejoué en CI passe de deux mutants à cinq.

### 10.5 Comptes

| Mesure | Livraison (05/12–06/12) | 07/12, siège web2 |
|---|---|---|
| Banc, PowerShell 7 | 250 contrôles / 43 fixtures (7.6.10) | **324 / 52** (7.7.0), mesuré |
| Banc, Windows PowerShell 5.1 | 243 / 42 | **317 / 51** (5.1.26100.33822), mesuré |
| Banc, CI ubuntu | 196 / 35, mesuré | 270 / 44, **dérivés** : +74 contrôles et +9 fixtures, aucune partie réservée à Windows — la mesure de la PR fait foi |
| Plancher anti-effondrement | 200 (Windows) / 160 (CI) | **274 / 234** |
| Campagne | 38 mutants | **43 mutants** ; 43 joués, 43 tués sur le siège web2 (37 + 6, §10.4) |

À recompter : `pwsh -NoProfile -File docs/dnn/2173-w242-pose-redirection-https-autotest.ps1` (ligne
`AUTOTEST:` finale), `powershell.exe -NoProfile -File` pour 5.1, puis la campagne (§7).

**Trouvé en mesurant, hors de ce grain — signalé à po-2024 (propriétaire du harnais, P24-93).** Sur le siège
web2, le harnais lit la plateforme comme `PowerShell None, None` et **ne joue pas** les six mutants à cas tueur
Windows seulement — sur une machine Windows : mesuré sur la campagne complète ci-dessus (`6 hors perimetre`), et
isolément (`--ids m22-module-de-droits-absent-accepte` : `HORS PERIMETRE`, puis `CAMPAGNE: PASS (0 mutants joues,
0 tues, 1 hors perimetre)`). **Cause mesurée** (les octets de la ligne de bilan du banc, 07/12) : la source du banc
imprime `— PowerShell` (tiret cadratin) ; la sortie émise par `pwsh` comme par `powershell.exe` ne contient **aucun
octet au-dessus de 127** et porte `fixtures) - PowerShell 7.7.0, Windows`. PowerShell transcode sa sortie dans la page
de code de la console (ici `GetOEMCP` = 437, où le tiret cadratin n'existe pas : il devient un tiret ASCII), alors que
`plateforme_de()` exige le cadratin. Cela ne dépend pas de l'option `-X utf8` de Python (mesuré dans les deux cas).
Deux remèdes, à la main du propriétaire de la campagne : lire la ligne de bilan **sans dépendre de ce caractère**, et
**refuser** une plateforme illisible au lieu de déclarer les mutants Windows hors périmètre. D'ici là, `--profil tous`
les joue.

### 10.6 Épingles re-mesurées sur le fichier servi (lecture seule, 07/12, 20:33–20:34 UTC)

Faits de structure seulement — ni valeur, ni contenu, ni empreinte. Instrument : lecture binaire,
puis l'essai à blanc de l'outil corrigé **sans `-Apply`** ; le fichier servi est relu après et
comparé octet pour octet (identique).

| Épingle | Mesure |
|---|---|
| Taille | 75 733 octets (l'épingle 1105), BOM UTF-8, CRLF, 1 094 lignes |
| `<system.webServer>` de racine | ouvrant L80, fermant L143 |
| Autres `<system.webServer>` | 16, un par `<location>` (L983 à L1088) |
| `</httpProtocol>` | une seule ligne, **L142** ; aucun `<rewrite>` ni `<rules>` dans le fichier |
| Outil corrigé, essai à blanc | code 0 — `[INFO] servi : <system.webServer> de racine : lignes 80 a 143 ; 16 autre(s), non enfants directs de <configuration> : ignores`, `[INFO] position : ligne 142, juste apres </httpProtocol>`, `[INFO] insere : 640 caracteres`, `[INFO] module URL Rewrite : present` (sonde réelle : registre, schéma IIS, `appcmd`), `[OK] essai a blanc concluant` |
| Après la pose — **dérivé**, à re-mesurer | 76 373 octets (75 733 + 640, la tranche insérée est ASCII), 1 107 lignes (+13) ; la racine ferme L156 ; les `<location>` commencent à L995 |

La pose reste un geste de fenêtre de web2, **après** la fusion de l'outil corrigé : sauvegarde hors
de l'arbre servi, module contrôlé **avant** le geste (procédure du gel #972), `http://` → `301`
vers `https://`, `/.well-known/acme-challenge/` non redirigé. Effet de bord annoncé : la taille
servie change, l'épingle 1105 (`75733`) est à mettre à jour **après** la pose, et la sonde
`tools/2173-http-https-probe.py` change de verdict.
