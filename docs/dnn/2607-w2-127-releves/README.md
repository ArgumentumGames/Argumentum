# Relevés CSP du 02/01/2027 — les rapporteurs (W2-127, #2607)

Ce dossier porte les **rapporteurs** (sorties `--markdown` de l'instrument, verbatim, fins de ligne LF)
des deux passes du relevé complet au **périmètre élargi à 120 URL** — les deux fiches de détail
`/Sophismes/pk/813` et `/Vertus/pk/1` entrent dans la source unique du périmètre — sur lequel la fiche
[`../2607-w2127-fiches-detail-perimetre-csp-2027-01-02.md`](../2607-w2127-fiches-detail-perimetre-csp-2027-01-02.md)
s'appuie. Les JSON et journaux d'origine restent hors dépôt ; les rapporteurs suffisent à relire, pour
chaque passe, la fenêtre, le nombre de page-passes, le verdict, les témoins et la répartition par famille.

Il n'y a **rien à corriger ici** : ce sont des mesures datées. L'instrument est
[`tools/2607-p23-84-releve-csp.py`](../../../tools/2607-p23-84-releve-csp.py).

| Fichier | Relevé | Largeur | Fenêtre (UTC) | Page-passes | Violation attribuée au site | Témoin de lecture |
|---|---|---:|---|---:|---:|---|
| `d-375.md` | périmètre 120 URL + 72 articles | 375 px | 05:15:46Z → 05:34:03Z | 192 | 0 | VERT / VERT |
| `d-1280.md` | périmètre 120 URL + 72 articles, 2 passes | 1280 px | 05:34:04Z → 06:10:06Z | 384 | 0 | VERT / VERT |

Les fenêtres sont celles des journaux d'origine (`DEBUT|<horodatage>`), l'horodatage en tête de chaque
rapporteur étant celui de la fin de la passe. Chaque passe est sortie en code 0. Les lignes
`frame-ancestors` `https://www.google.com` et `script-src` (reCAPTCHA de Google) rapportées par des
documents tiers figurent dans les rapporteurs, comptées à part : ce ne sont pas des refus de notre site.

Aucun des deux fichiers n'a été modifié : ce sont les sorties `--markdown` de l'instrument, copiées telles
quelles (fins de ligne LF à la copie).
