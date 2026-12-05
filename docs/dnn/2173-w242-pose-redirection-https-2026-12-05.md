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
| [`2173-w242-pose-redirection-https-autotest.ps1`](2173-w242-pose-redirection-https-autotest.ps1) | le banc : 17 fixtures jetables, **85 contrôles** |
| [`2398-acl-preserve.ps1`](2398-acl-preserve.ps1) | le module de descripteur, **réutilisé** (une seule implémentation, déjà éprouvée) |

Le gabarit lu est `DNNPlatform/web.config.example` ; la règle écrite est **la tranche de ce
gabarit**, indentation comprise — l'outil ne reformate rien.

## 3. Ce que l'outil fait

1. **Essai à blanc par défaut.** Sans `-Apply`, aucune écriture : l'outil imprime la position
   d'insertion, la longueur du texte inséré (octet pour octet la tranche du gabarit), et les deux
   empreintes SHA-256 (avant / après calculée).
2. **Sonde du module URL Rewrite** en lecture seule (registre, schéma IIS, `appcmd`).
   Module **absent** → refus. Sonde **inexécutable** → refus aussi (**fail-closed**, jamais un feu
   vert muet).
3. **Idempotence.** Règle déjà présente **au contenu du gabarit** → code 0, aucune écriture.
   Règle du même nom **au contenu différent** → refus (code 3) avec le **diff champ par champ**.
4. **Garde d'identité.** Après insertion, retirer l'insertion redonne **exactement** le texte
   d'origine (comparaison ordinale) ; puis relecture XML, unicité de `<system.webServer>`,
   `<rewrite>`, `<rules>`, et sémantique de la règle lue égale à celle du gabarit.
5. **Fins de ligne et encodage.** Refus si le fichier servi est en style différent du gabarit
   (pas de fichier à fins de ligne mixtes) ; BOM détecté et **reproduit** (UTF-8, UTF-16, sans BOM).
6. **Sauvegarde hors de l'arbre servi**, même volume, empreinte vérifiée **avant** toute écriture.
7. **Écriture atomique** par le module `2398-acl-preserve.ps1` : descripteur de sécurité capturé,
   remis et vérifié (propriétaire, groupe, héritage, règles explicites).
8. **Vérification après écriture** : octets attendus, XML relu. Tout écart **restaure la
   sauvegarde** et sort en code 4 — en disant si la restauration a été **vérifiée** ou non.
9. **Retour arrière imprimé**, avec l'empreinte à retrouver (voir §6).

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
| `4` | écriture ou vérification échouée — **sauvegarde restaurée** (vérifiée ou non, c'est écrit) |

Sortie : lignes `[INFO]` / `[OK]` / `[REFUS]` / `[CONFLIT]` / `[ERREUR]`, `SHA256_AVANT`,
`SHA256_APRES`, `RETOUR_ARRIERE:`, puis `RESULTAT: <code>`.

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

**85 contrôles sur 17 fixtures jetables**, PASS sur **PowerShell 7.6.10** et sur **Windows
PowerShell 5.1.26100.9818**. Chaque refus est **doublé d'un cas positif du même instrument** : un
refus ne prouve rien si l'instrument ne sait pas dire oui.

Fixtures de refus (mutants exigés par le grain en gras) :

| Fixture | Attendu |
|---|---|
| **M1** module URL Rewrite absent | refus (500.19) |
| **M2** règle de même nom, contenu différent | refus code 3, champ nommé |
| **M3** exemption ACME — **deux formes** (négation inversée, condition retirée) | refus |
| M4 | sauvegarde **dans** l'arbre servi → refus |
| M5 | XML invalide → refus |
| M6 | deux sections `<rewrite>` → refus |
| M7 | fins de ligne différentes du gabarit → refus |
| M8 | sonde du module inévaluable → refus (fail-closed) |
| M9 | `web.config` absent → refus |
| M10 | règle déjà posée **mais** module absent → refus |

Cas positifs : essai à blanc sans écriture · pose octet pour octet · idempotence · `<rewrite>`
préexistant (insertion dans le `<rules>` le plus proche) · ancre de repli sans `</httpProtocol>` ·
fichier sans BOM · fichier UTF-16LE · BOM UTF-8 reproduit · descripteur de sécurité inchangé.

### Les mutants d'implémentation — 7 essayés, **6 tués**, 1 survivant par construction

| Mutation de l'outil | Tuée par |
|---|---|
| attente ACME inversée | M3a |
| conflit accepté | M2 |
| insertion décalée d'un caractère | A2 (30 rouges) |
| tranche altérée | « A2 bloc insere IDENTIQUE » |
| idempotence cassée | A3 |
| BOM perdu | « A2 BOM UTF-8 preserve » |
| refus sur module absent désactivé | M1 |

Un huitième mutant — la garde d'identité interne de l'outil désactivée — **survit par
construction** : il retire un contrôle **redondant** avec la comparaison de tranche, sans changer
un seul artefact. C'est écrit ici plutôt que compté comme tué.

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

- **Que le module URL Rewrite est installé sur la cible** : le banc **injecte** les trois modes ;
  la sonde réelle (registre / schéma / `appcmd`) ne sera lue qu'au jour J.
- **Qu'un site sert en HTTPS après la pose** : c'est la sonde HTTP de W2-42 étape 3, pas l'outil.
- **Que la règle posée suffit au parc** : W2-44 définit le contrat (nom, conditions, refus
  `www.`/`myia.org`, exemption ACME) ; l'outil écrit la tranche du gabarit, il ne juge pas le
  contrat — `tools/test_2173-w244-https-rewrite.py` le juge.
- **Rien n'est posé.** Le `web.config` servi reste celui de web2, inchangé.

## 9. État

| Élément | État |
|---|---|
| Outil + banc + fiche | dans cette branche, PR ouverte |
| CI | entrée 27 de `.github/workflows/python-tools-tests.yml` + job `w2-42-pose-redirection-autotest` |
| Banc exécuté | 85/85 vert sur PowerShell 7.6.10 **et** Windows PowerShell 5.1 ; mutant ACL rouge sur les deux |
| Pose en production | **non faite** — geste de web2, après essai à blanc |
