# Relevé « module → page → vue → fichier servi » (P23-104, 30/12/2026)

Ce dossier est le **relevé** du recensement décrit dans
[`../2607-p23-104-census-module-vue-2026-12-30.md`](../2607-p23-104-census-module-vue-2026-12-30.md) :
les données brutes, sans interprétation, sur lesquelles la fiche s'appuie.

Il n'y a **rien à corriger ici** : ce sont des mesures datées. Le tool qui les exploite est
[`tools/2607-p23-104-census-module-vue.py`](../../../tools/2607-p23-104-census-module-vue.py) ;
son contrat est [`tools/test_2607-p23-104-census-module-vue.py`](../../../tools/test_2607-p23-104-census-module-vue.py).

## Ce que contient le dossier

| Fichier | Rangées | Ce qu'il porte |
|---|---:|---|
| `reglages.jsonl` | 40 | les réglages `TsDynData*` des modules 2sxc (23 `ContentGroup`, 12 `App`, 5 `Preview`) |
| `modules.jsonl` | 35 | les modules dont la **définition** est `2sxc` ou `2sxc-app` |
| `poses.jsonl` | 97 | les poses de ces modules (`TabModules`), avec leur ordre et leur titre |
| `onglets.jsonl` | 32 | les pages (`Tabs`) qui portent au moins une de ces poses |
| `applications.jsonl` | 59 | les applications 2sxc (`TsDynDataApp`) : identifiant, zone, nom |
| `entites-application.jsonl` | 75 | les entités « application » et leur dossier servi (l'entité « fantôme » y est) |
| `groupes-contenu.jsonl` | 51 | les groupes de contenu et le GUID du gabarit qu'ils désignent |
| `contenus-groupe.jsonl` | 63 | les contenus rattachés à chaque groupe |
| `vues.jsonl` | 310 | les gabarits 2sxc : nom, chemin, type, localisation |
| `servi.jsonl` | 256 | les vues `.cshtml` de l'**arbre servi** : chemin, taille, sha256, API Razor, inclusions |

Chaque ligne est un objet JSON, une ligne par objet (JSONL), UTF-8 sans BOM, fins de ligne LF.

## Comment ce relevé a été fait

- **Base** : les neuf `SELECT` de l'outil (`python tools/2607-p23-104-census-module-vue.py sql`),
  joués **en lecture seule** sur la base servie le **30/12/2026 à 06:36Z**. Une instruction par
  appel, transaction annulée, valeurs rendues en chaînes, aucune valeur d'identification
  consignée : seuls des GUID et des identifiants.
- **Arbre** : `inventaire` a parcouru l'arbre servi du portail 1 le **30/12/2026 à 06:36Z**
  (256 vues `.cshtml`, 26 dossiers d'application). Les fichiers situés sur un point d'analyse
  (jonction) sont écartés et nommés — il n'y en a pas eu ici.
- **Contrôle d'exécution** : hors de ce dossier. Six pages publiques ont été demandées une fois
  chacune, le **30/12/2026 à 06:56Z**, pour vérifier la présence des modules posés dans le HTML
  servi ; le détail et ses témoins sont dans la fiche, §5.

## Re-dériver le recensement

```bash
python tools/2607-p23-104-census-module-vue.py census --releves docs/dnn/releve-2607-census-module-vue-2026-12-30
```

La commande n'ouvre **aucune connexion** : elle lit les dix fichiers de ce dossier. Les chiffres
de la fiche sont ancrés dessus par le contrat (`python tools/test_2607-p23-104-census-module-vue.py`).
