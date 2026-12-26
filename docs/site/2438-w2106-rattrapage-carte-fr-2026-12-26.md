# W2-106 (#2438) — Rattrapage de la carte mentale française des sophismes après #2748

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-26 · **Issues** : #2438, #2642 (grain W2-106), #2748 (P24-150) · **Portée** : préparation de la liste de pose ; **aucune pose**, aucune écriture dans l'arbre servi.

Sauf mention contraire, chiffres **mesurés** le 26/12 depuis `master` `0de2e4dd` (`origin/master`, `#2748` fusionnée en `ea635dc4`), arbre servi `staging-1041\DNNPlatform` lu par disque et par HTTP (`https://www.argumentum.games/`), les deux identiques à l'octet. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## La demande

Verdict visuel d'ai-01 du 26/12 (#2438, c.8093168484) : « #2748 vient d'être fusionnée et change les espaces de la carte française des sophismes. Le site sert encore la version d'avant. Prépare la liste des fichiers français touchés (même forme que `tools/2438-w289-lot-40.txt`) ; je nommerai la pose après W2-105. Dis aussi si `ontologie_fr.html` se pose avec elle. »

## Les six fichiers `fr` de #2748 et leur état dans l'arbre servi

La PR #2748 (P24-150) change six fichiers `fr` sous `Cards/Fallacies/Mindmaps/fr/` (les sept autres langues sont inchangées ; `docs/quality/134-p24-150-sophismes-espaces-insecables-2026-12-26.md` § 3). État servi mesuré :

| Fichier du dépôt (`Cards/Fallacies/Mindmaps/fr/`) | Servi à la racine | Servi (sha256) | Cible `origin/master` (sha256) | Verdict |
| --- | --- | --- | --- | --- |
| `Fallacies_fr.html` | `fallacies_fr.html` | 2 907 743 o, `a98b72e7…` = blob d'avant #2748 (cible W2-87) | 2 913 530 o, `af13890f…` | **en retard → dans la liste** |
| `Fallacies_fr.content.svg` | `Fallacies_fr.content.svg` | 2 746 751 o, `7614e573…` = blob d'avant #2748 (cible W2-87) | 2 752 538 o, `31881b8e…` | **en retard → dans la liste** |
| `Fallacies_fr.links.svg` | `fallacies_fr.links.svg` | 1 552 866 o, `e47d5c6a…` | 1 934 033 o, `7c41b5e5…` (avant #2748 : 1 934 024 o, `47adbc47…`) | **écart — hors liste** (voir ci-dessous) |
| `Fallacies_fr_ext.html` | `Fallacies_fr_ext.html` | 171 524 o, `50a20809…` | 171 524 o, `50a20809…` | à jour (non touché par #2748) |
| `Fallacies_cards_fr.html` | absent de l'arbre servi | — | 6 330 955 o | non servi → hors liste |
| `Argumentum_Fallacies_MindMap_cards_fr.content.svg` | absent de l'arbre servi | — | 6 169 963 o | non servi → hors liste |
| `Argumentum_Fallacies_MindMap_cards_fr.links.svg` | absent de l'arbre servi | — | 5 351 656 o | non servi → hors liste |

L'arbre servi a été parcouru en entier (`os.walk` sous `staging-1041\DNNPlatform`) : aucune occurrence de `cards_fr` ni de `MindMap_cards`.

## L'écart `fallacies_fr.links.svg`

Le fichier servi (1 552 866 o, `e47d5c6a…`, servi 200 par HTTP) **n'est pas le blob du dépôt** : ni celui d'avant #2748 (`47adbc47…`, 1 934 024 o) ni celui d'après (`7c41b5e5…`). Aucun des 20 blobs historiques du chemin `Cards/Fallacies/Mindmaps/fr/Fallacies_fr.links.svg` ne porte son empreinte ; sa déclaration XML est `encoding="utf-16"`, celle du dépôt `encoding="utf-8"`. Aucune page servie ne le référence (`fallacies_fr.html`, `Fallacies_fr.content.svg`, `Fallacies_fr_ext.html` : 0 occurrence de `links.svg`). Le poser depuis le dépôt remplacerait un objet d'une autre provenance, au-delà du rattrapage #2748 : il est **hors liste** et signalé à ai-01.

## `ontologie_fr.html` — non, elle ne se pose pas avec elle

Servi `ontologie_fr.html` : 447 128 o, sha256 `4ad67421…` = blob `docs/site/ontologie_fr.html` de `origin/master` (mesuré, identique avant et après #2748). Elle est **à jour** : rien à poser. #2748 change `docs/ontology/argumentum.owl` et `docs/ontology/index.html`, qui ne sont pas cette page ; le `argumentum_fallacies.owl` servi à la racine (`85e4c593…`) n'est pas non plus le blob `docs/ontology/argumentum.owl` du dépôt (`53fcae78…`, 6 010 980 o) — hors de la question, non posé.

## La liste

`tools/2438-w289-lot-41.txt` (même forme que `lot-40` : chemin dépôt | sha256 servi attendu | sha256 cible | chemin servi), 2 lignes, sha256 de la liste (blob, LF) `3125efb5776b68dba651b73a3b907021969baea390ee97cea47db1ee3822b649` (907 o). Cibles au commit `0de2e4dd59deb6916341f5bb32ccff7fa1cf393e`. Pose sur feu vert nommé d'ai-01 seulement.

## Ce qui n'a pas été vérifié

- Aucune pose, aucune écriture dans l'arbre servi ; aucun verdict visuel de la carte après #2748 (il appartient à ai-01).
- La provenance du `fallacies_fr.links.svg` servi n'est pas établie (seule son empreinte est mesurée).
- Les trois fichiers `cards_fr` ne sont pas servis ; leur sort (PDF, impression) n'est pas examiné ici.
