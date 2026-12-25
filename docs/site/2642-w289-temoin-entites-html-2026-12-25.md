# W2-89 — la page témoin se lit décodée : une page servie encode ses accents en entités HTML

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-25 · **Issue** : #2642 (outil de #2438) · **Portée** : dépôt seul ; **aucune pose**, aucun envoi de formulaire, aucune écriture sur l'arbre servi.
**Instrument** : `tools/test_2438-w289-pose-liste.py` (banc std-lib, hors ligne).

## La demande

Ordre d'ai-01 du 25/12 05:08Z (dashboard workspace) :

> Le témoin de la fiche produit doit décoder les entités (`bo&#238;te`), à mettre dans W2-99.

Deux instruments portent ce défaut, et ils n'ont pas la même portée :

| instrument | où | portée |
|---|---|---|
| témoin HTTP de la fiche produit (hors dépôt, dossier de travail de la nuit) | page `/Acheterlejeu` | témoin **déjà joué** (W2-92) ; instrument de lecture |
| `tools/2438-w289-pose-liste.py` (`controle_temoin`) | dépôt | outil de pose **encore à venir** (W2-83 le 26/12, W2-87, W2-91) |

Les deux lisaient le **corps brut** de la page ; or une page servie encode ses caractères accentués en entités (`boîte` → `bo&#238;te`). Le littéral attendu n'était donc pas dans le texte lu : l'instrument concluait « absent ».

## La mesure, sur la production

Lecture seule, sur `https://www.argumentum.games` (l'hôte de production ; la sonde refuse tout autre hôte).

| mesure | résultat | nature |
|---|---|---|
| corps de `/Acheterlejeu` | HTTP 200, **39 101 o** | mesuré |
| occurrences de `&#238;` dans le corps brut | **4** | mesuré |
| occurrences de `boîte` dans le corps brut | **0** | mesuré |
| occurrences de `boîte` dans le corps **décodé** | **4** | mesuré |
| entités HTML du corps | **33** | mesuré |

Le même corps, deux instruments, une seule différence (le décodage) :

| témoin | verdict | code |
|---|---|---:|
| version d'avant (corps brut) | `/Acheterlejeu` : **« boite cible = 0, attendu au moins 1 »** → 1 écart | 1 |
| version corrigée (corps décodé) | `/Acheterlejeu` : `boite 0 -> 4`, 33 entités → **conforme** ; **0 écart** sur les 8 langues, `/Argumentation` et `/Acheterlejeu` | 0 |

L'écart d'avant n'était pas une page non conforme : c'était un instrument qui ne lisait pas ce que le navigateur lit. Un témoin hors réseau (`--selftest`, cinq cas dont l'entité hexadécimale et le `&amp;` non redécodé) couvre désormais la correction ; il est vert (0 échec).

## Le défaut dans l'outil de pose

`tools/2438-w289-pose-liste.py`, fonction `controle_temoin` : **quatre** gardes comparaient le littéral de la liste au corps brut.

| garde | ce qu'elle refusait |
|---|---|
| `temoin-avant-texte` | pose refusée (« texte AVANT absent ») alors que la page porte le texte |
| `temoin-apres-texte` | après la pose, **retour par copie** d'une pose correcte (« texte APRES absent ») |
| `temoin-avant-neuf` | refus à tort, ou refus manquant |
| `temoin-apres-ancien` | idem |

Le second cas est le dangereux : sur une pose juste, l'outil aurait **annulé la pose** parce que la page servie rend le texte sous forme d'entité.

Le correctif tient en deux lignes de logique : le littéral est cherché dans le corps brut **puis**, s'il ne s'y trouve pas, dans le **corps décodé** (les entités résolues, comme le fait un navigateur). Le brut passe en premier : quand il porte le littéral, le décodage ne change rien au résultat.

## Le banc

`tools/test_2438-w289-pose-liste.py` — quatre tests et une mutation de comportement de plus.

| test | ce qu'il prouve |
|---|---|
| `test_flux_reperage_entites_html` | le monde encodé : `check` avant la pose → 0 ; la pose → **1 écriture, code 0** (pas de retour par copie) ; le témoin « cible » → 0 |
| `test_flux_reperage_entites_html_ecart_reel` | un littéral absent du rendu décodé reste absent → refus « texte AVANT absent » (le décodage n'efface pas un écart réel) |
| `test_flux_reperage_entites_html_neuf` | le texte APRÈS encodé, déjà porté avant la pose → refus « texte APRES deja present avant la pose » |
| `test_flux_reperage_entites_html_apres_ancien` | le texte AVANT encodé, encore porté après la pose → **retour par copie** (code 3, 2 écritures) |

La mutation `entites-html` (« rendu decode ignore », le `or litteral in rendu` retiré) **ne survit pas** : le test qui la couvre rougit. Elle rejoint les deux mutations de comportement qu'ai-01 avait jouées sur #2704 et qui avaient survécu au banc.

## ⚠️ Ordre de fusion — l'outil s'épingle lui-même

L'outil vérifie que **ses propres octets** sont ceux que `origin/master` porte au chemin de l'outil, et que ce blob est celui que l'autorisation épingle (gardes `outil-blob-master` et `outil-blob-execute`). Ce correctif **change le blob de l'outil**.

Conséquence, à mesurer avant toute fusion : une autorisation qui épingle l'ancien blob voit l'outil **refuser** (rien n'est écrit, code 2). C'est un refus sûr, mais il bloque la pose.

- **W2-83** (feu vert du 26/12 12:17Z, pose la nuit du 26 au 27) : son autorisation épingle le blob courant. Soit la pose est jouée **avant** cette fusion, soit l'autorisation est ré-écrite avec le nouveau blob.
- **Les listes à venir ne sont pas en danger** : les textes témoins des listes au dépôt sont ASCII (mesuré : 0 octet non-ASCII sur la liste de W2-83 et sur le lot de 40 de W2-87 ; aucun texte témoin dans le lot de 40). Le défaut était donc **latent** pour les poses au dépôt — il ne l'est plus.

## Ce qui n'a pas été vérifié

- **Aucune pose** : ni sur l'arbre servi, ni dans le monde synthétique au-delà des quatre tests. Le contrat « page témoin » n'a pas été rejoué sur une page réelle après correction (les pages de la liste de W2-83 répondent 404 pour l'adresse du fichier et 200 pour la page témoin ; le texte y est un marqueur HTML sans accent).
- La correction porte sur **les entités HTML** ; elle ne normalise ni les espaces insécables (`&nbsp;`, `&#160;`) ni les guillemets typographiques, que le corps brut porte déjà littéralement sous forme d'entités — un littéral de liste qui contiendrait `&nbsp;` serait, lui, cherché dans le corps brut et dans le rendu décodé, où il devient un espace insécable : **incompatible**. Aucun lot au dépôt ne porte ce cas ; il est à traiter si un lot en porte un.
- Le témoin HTTP de la fiche produit reste **hors dépôt** : il n'est pas versionné, et sa correction (décodage + banc hors réseau) ne sera pas rejouée par un tiers sur cette machine.

## Suite

1. Fusionner **après** la pose de W2-83, ou faire ré-écrire son autorisation avec le nouveau blob (décision d'ai-01 : l'ordre des poses et des fusions lui revient).
2. Câbler le banc de l'outil dans le workflow CI (comme les bancs câblés par #2720) si la portée du grain le demande.
3. Grain voisin : la pose de W2-87 (42 fichiers), qui attend la liste d'ai-01.

*web2*
