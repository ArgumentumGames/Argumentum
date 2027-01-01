# Relevés CSP des 01/01/2027 — les rapporteurs (W2-124, #2607)

Ce dossier porte les **rapporteurs** (sorties `--markdown` de l'instrument, verbatim, fins de ligne LF)
des deux relevés complets à zéro sur lesquels la fiche
[`../2607-w2124-perimetre-releve-csp-2027-01-01.md`](../2607-w2124-perimetre-releve-csp-2027-01-01.md)
s'appuie : le **second** (01:17Z → 02:02Z) et le **troisième** (05:37Z → 06:26Z), plus la sonde des
pages de fiche qui les a suivis. Les JSON et journaux d'origine restent hors dépôt ; les rapporteurs
suffisent à relire, pour chaque passe, la fenêtre, le nombre de page-passes, le verdict, les témoins
et la répartition par famille.

Il n'y a **rien à corriger ici** : ce sont des mesures datées. L'instrument est
[`tools/2607-p23-84-releve-csp.py`](../../../tools/2607-p23-84-releve-csp.py).

| Fichier | Relevé | Largeur | Fenêtre (UTC) | Page-passes | Violation attribuée au site | Témoin de lecture |
|---|---|---:|---|---:|---:|---|
| `b-375.md` | second, périmètre 88 URL + 72 articles | 375 px | 01:17:04Z → 01:32:04Z | 160 | 0 | VERT / VERT |
| `b-1280.md` | second, périmètre 88 URL + 72 articles, 2 passes | 1280 px | 01:32:04Z → 02:02:41Z | 320 | 0 | VERT / VERT |
| `c-375.md` | troisième, périmètre **104 URL** + 72 articles | 375 px | 05:37:08Z → 05:53:42Z | 176 | 0 | VERT / VERT |
| `c-1280.md` | troisième, périmètre 104 URL + 72 articles, 2 passes | 1280 px | 05:53:43Z → 06:26:24Z | 352 | 0 | VERT / VERT |
| `f-375.md` | troisième, sonde des seize adresses de fiche | 375 px | 06:37:38Z → 06:43:33Z | 64 | 0 | VERT / VERT |
| `f-1280.md` | troisième, sonde des seize adresses de fiche | 1280 px | 06:43:33Z → 06:49:24Z | 64 | 0 | VERT / VERT |

Les fenêtres sont celles des journaux d'origine (`DEBUT|<horodatage>`), l'horodatage en tête de chaque
rapporteur étant celui de la fin de la passe. Chaque passe est sortie en code 0. Les lignes
`frame-ancestors` `https://www.google.com` rapportées par le cadre de Google figurent dans les
rapporteurs, comptées à part : ce ne sont pas des refus de notre site.

Aucun des six fichiers n'a été modifié, hors la normalisation des fins de ligne (CRLF → LF) à la copie.
