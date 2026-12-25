# Catalogue des cartes Argumentum — formats publiables

> **Source de vérité.** [`WebBasedGeneratorConfig.cs`](../../Generation/Converters/Argumentum.AssetConverter/WebBasedGenerator/WebBasedGeneratorConfig.cs) — section `CardSetDocuments`.
> **Date de l'inventaire.** 2026‑05‑30 (branche `master`) ; colonne « CMYK ? » corrigée le 2026‑12‑25 sur la release v2.0.0 (note ¹).

Argumentum est un jeu **à double deck** : un deck de grandes cartes (sophismes/vertus) et un deck de petites cartes (scénarios). La génération du dépôt produit **huit livrables PDF** activés par défaut, à partir des mêmes sources CSV (`Cards/Fallacies/`, `Cards/Scenarii/`, `Cards/Rules/`).

Côté langues, la configuration (`WebBasedGeneratorConfig.cs`, listes `Translations`) déclare :

- **Cartes** (Tarot, Poker, Print&Play, Web/Poster/Vignettes) → **8 langues** : `fr` (canonique) + `en`, `ru`, `pt`, `es`, `ar`, `fa`, `zh`.
- **Mind maps** → **8 langues** (recompté 2026‑09‑12 ; l'inventaire du 30/05 en comptait 4) : `fr`, `en`, `ru`, `pt`, `es`, `ar`, `fa`, `zh`.

Les données CSV sont remplies pour les 8 langues, mais le rendu des **scripts non latins** — `ar`/`fa` (écriture droite‑à‑gauche) et `zh` (sinogrammes) — **n'a pas encore été validé visuellement** et peut nécessiter des correctifs de police/CSS. Le set de langues effectivement produit pour une release donnée est arbitré au moment de la régénération.

## Tableau récapitulatif

| Livrable | Cartes incluses | Dimensions (mm) | CMYK ? | Page | Public cible |
|---|---|---|---|---|---|
| **Tarot professionnel** (`Argumentum_TarotCards_fr.pdf`) | Rules + Memo×7 + Fallacies | 60×113 | ✅ | Découpe Tarot | Print pro / éditeur |
| **Tarot Vertus** (`Argumentum_TarotCards_Virtues_fr.pdf`) | Virtues | 60×113 | ✅ | Découpe Tarot | Print pro / éditeur |
| **Poker scénarios** (`Argumentum_PokerCards_fr.pdf`) | Scenarii | 63.5×88.9 (2.5″×3.5″ standard) | ✅ | Découpe Poker | Print pro / éditeur |
| **Print&Play Tarot A4** (`Argumentum_TarotCards_Print&Play_A4_fr.pdf`) | Rules + Fallacies + Virtues + Memo×5 | 60×113 | ✅ (release)¹ | A4 | Joueur, imprimante perso |
| **Print&Play Poker A4** (`Argumentum_PokerCards_Print&Play_A4_fr.pdf`) | Scenarii | 63.5×88.9 | ✅ (release)¹ | A4 | Joueur, imprimante perso |
| **Web A4 — Fallacies** (`Argumentum_Fallacies_Web_A4_fr.pdf`) | FallaciesWeb (sans dos) | 66×66 | ✅ (release)¹ | A4 | Découverte / pédagogie |
| **Poster A0 — Fallacies** (`Argumentum_Fallacies_Web_A0_fr.pdf`) | FallaciesWeb (sans dos) | 69×69 — 12 colonnes — entête logo+QR | ✅ | A0 (841×1189) | Affichage mural / éducation |
| **Vignettes A4** (`Argumentum_Fallacies_Web_Thumbnails_A4_fr.pdf`) | FallaciesWebThumbnails | 50×50 (face) / 72×72 (dos) | ✅ (release)¹ | A4 | Index visuel / référence |

> Deux livrables additionnels (`TarotCards_2`, `TarotCards_3`) existent dans le code mais sont **désactivés** (`Enabled = false`). Ils correspondent à des extensions futures de la taxonomie (`Fallacies2`, `Fallacies3`).

> ¹ **CMYK dans la release, RGB dans l'arbre de génération.** L'inventaire du 2026‑05‑30 lisait « RGB » dans ces quatre cellules : vrai de ce qu'écrit `dotnet run`, et vrai encore d'une régénération lancée sans la passe `--pdf-cmyk` ([`build-modes-and-cmyk.md`](../agents/build-modes-and-cmyk.md) ; non remesuré ici). La release publiée **v2.0.0** les livre convertis. Mesuré le 2026‑12‑25 sur l'asset `fr` de chacun des quatre — Print&Play Tarot A4, Print&Play Poker A4, Web A4, Vignettes A4, dans l'ordre du tableau — (sha256 égal au manifeste du bundle ; jetons comptés sur les octets bruts du fichier par `bytes.count` en Python, qui ne lit rien à l'intérieur d'un flux compressé) : `/DeviceCMYK` 325 · 175 · 176 · 176 ; `/DeviceRGB` et `/DeviceGray` 0 dans les quatre, là où le même compte lit 8 et 10 sur deux fichiers RGB de `Cards/Packaging/` ; une intention de sortie `GTS_PDFX` chacun ; producteur `GPL Ghostscript 10.07.1`. Non mesuré : les 28 autres fichiers de ces quatre types (dérivé : 8 langues × 4 types − 4 ; le manifeste du bundle déclare les 80 fichiers comme un seul bundle CMYK) et l'arbre de génération.

## Détails par livrable

### 1. Tarot professionnel — `Argumentum_TarotCards_fr.pdf`

- **Cartes** : Rules (15) + Memo (×7 copies) + Fallacies (taxonomie complète).
- **Dimensions** : 60×113 mm (format tarot standard, sans marge de découpe).
- **Profil couleur** : CMYK (épreuve imprimeur).
- **Volume FR** : 175 cartes Fallacies + 15 Rules + 1 Memo (imprimée ×7) = **191 cartes uniques** (recomptes #438 / #1288 du 05/09/2026 — cf. CLAUDE.md « État actuel par CardSet » ; dos localisés par langue). **Volume de fabrication décidé (14/09/2026, #1187 c.5665864605) : 197 cartes** — la memo y compte ses 7 exemplaires imprimés ; boîte **364** sans Vertues / **495** avec. Les volumes 358/489 du 05/09 sont superseded.
- **Usage** : remise à un imprimeur professionnel pour fabrication d'un deck Tarot.

### 2. Tarot Vertus — `Argumentum_TarotCards_Virtues_fr.pdf`

- **Cartes** : Virtues (223 records).
- **Dimensions** : 60×113 mm — CMYK.
- **Usage** : deck complémentaire dédié aux vertus argumentatives.

### 3. Poker scénarios — `Argumentum_PokerCards_fr.pdf`

- **Cartes** : Scenarii (167 records).
- **Dimensions** : 63.5×88.9 mm (standard poker, 2.5″×3.5″) — CMYK.
- **Usage** : petit deck de scénarios, format poker traditionnel.

### 4. Print&Play Tarot A4 — `Argumentum_TarotCards_Print&Play_A4_fr.pdf`

- **Cartes** : Rules (P&P) + Fallacies (P&P) + Virtues + Memo (×5 P&P).
- **Dimensions cartes** : 60×113 mm. **Couleur** : RGB dans l'arbre de génération, CMYK dans la release (note ¹).
- **Page** : A4.
- **Usage** : imprimer chez soi (laser/jet d'encre), découper et jouer.

### 5. Print&Play Poker A4 — `Argumentum_PokerCards_Print&Play_A4_fr.pdf`

- **Cartes** : Scenarii (P&P).
- **Dimensions cartes** : 63.5×88.9 mm. **Couleur** : RGB dans l'arbre de génération, CMYK dans la release (note ¹).
- **Page** : A4.

### 6. Web A4 — Fallacies — `Argumentum_Fallacies_Web_A4_fr.pdf`

- **Cartes** : FallaciesWeb (variante web sans dos).
- **Dimensions** : 66×66 mm, sans dos (`NoBack = true`). **Couleur** : RGB dans l'arbre de génération, CMYK dans la release (note ¹).
- **Usage** : support pédagogique imprimable sur A4, format carré, à distribuer en classe ou en formation.

### 7. Poster A0 — Fallacies — `Argumentum_Fallacies_Web_A0_fr.pdf`

- **Cartes** : FallaciesWeb (poster monté).
- **Dimensions** : 69×69 mm — **12 colonnes** — CMYK — sans dos — entête `Logo_Argumentum & QRCode.png` — padding 2 mm.
- **Page** : A0 (841×1189 mm — 1 page).
- **Usage** : poster d'affichage (salle de classe, événement, exposition). Le QR code en entête redirige vers le site.

### 8. Vignettes A4 — `Argumentum_Fallacies_Web_Thumbnails_A4_fr.pdf`

- **Cartes** : FallaciesWebThumbnails (mini‑vignettes).
- **Dimensions** : 50×50 mm (face), 72×72 mm (dos), sans dos publié. **Couleur** : RGB dans l'arbre de génération, CMYK dans la release (note ¹).
- **Usage** : index visuel compact, fiche de référence à glisser dans un classeur.

## Règles du jeu (« livret »)

Le **livret de règles** d'Argumentum n'est pas un document séparé : les règles sont imprimées sous forme de **cartes Rules** (15 cartes depuis la refonte #438), intégrées directement dans les decks.

- **Source** : `Cards/Rules/Argumentum Rules - Cards.csv` (+ `… Print and Play.csv`).
- **Où** : incluses dans le **Tarot professionnel** (`Argumentum_TarotCards_fr.pdf`, en tête de deck — cf. issue #119) et dans le **Print&Play Tarot A4**.
- **Volume** : 15 cartes Rules (refonte 24→15, #438).
- **Multilingue** : champ source `Text` → `Text_en` / `Text_ru` / `Text_pt` / … (mêmes 8 langues que les cartes).

> Il n'existe pas de livret PDF/LaTeX autonome (« The Liars' School »). Si un livret relié distinct est produit un jour, cette section sera étendue à ce moment‑là.

## Recommandation par audience et canal

| Audience | Canal | Format recommandé | Raison |
|---|---|---|---|
| Joueur curieux | Web / téléchargement | **Print&Play Tarot A4** + **Print&Play Poker A4** | Imprimable maison, A4 standard ; CMYK dans la release (note ¹) |
| Enseignant / formateur | Salle | **Web A4 Fallacies** + **Vignettes A4** | Pédagogique, distribuable, sans dos |
| Établissement scolaire | Mur / salle | **Poster A0 Fallacies** | Référence permanente, QR vers ressources |
| Éditeur / partenaire commercial | Industrie | **Tarot** + **Tarot Vertus** + **Poker scénarios** | CMYK, dimensions print pro |
| Contributeur traduction | Référence | **Vignettes A4** | Vue d'ensemble pour relecture |
| Bibliothèque associative | Prêt | **Print&Play Tarot A4** + **Poker A4** assemblés et plastifiés | Reproductible à coût marginal |

## Artefacts complémentaires versionnés

Au‑delà des PDF générés, le dépôt versionne plusieurs artefacts directement publiables :

### Mind maps (8 langues ; 5 SVG/langue, 8 en `fr` avec le triplet `cards`)

> Recompté le 2026‑09‑12 — l'inventaire du 30/05 annonçait « 4 langues × 5 fichiers » : les mindmaps sont committées en 8 langues depuis #565/#686, et le triplet `cards` FR‑only est arrivé avec #1269/#1285.

- `Cards/Fallacies/Mindmaps/{fr,en,ru,pt,es,ar,fa,zh}/Fallacies_<lang>{,.content,.links}.svg` (3 vues)
- `Cards/Fallacies/Mindmaps/<lang>/Argumentum_Virtues_MindMap_<lang>.{content,links}.svg` (2 vues — Virtues n'a pas de `.svg` de base)
- Triplet FR‑only : `Cards/Fallacies/Mindmaps/fr/Argumentum_Fallacies_MindMap_cards_fr{,.content,.links}.svg`
- Source FreeMind : `Cards/Fallacies/Mindmaps/fallacy_map.mm`
- Wrappers HTML interactifs : `Fallacies_<lang>.html` + `_ext`, `Argumentation_Virtues_<lang>.html` + `_ext` (4/langue, 6 en `fr` avec `Fallacies_cards_fr`)

### Ontologie OWL

- Cible : ontologie OWL avec annotations SKOS (cf. [CLAUDE.md §Mind Maps & SVGs](../../CLAUDE.md)).

### Packaging boîte

- `Cards/Packaging/FCPM_065 - CLOCHE - 121x126x26mm.svg` — gabarit physique boîte (cloche).
- `Cards/Packaging/FCPM_065 - FOND - 117x122x28mm.svg` — gabarit physique boîte (fond).

## Comment régénérer

Voir [README.md §Generating Cards images and documents](../../README.md) pour les commandes complètes. Résumé :

```bash
dotnet run --project "Generation/Converters/Argumentum.AssetConverter/Argumentum.AssetConverter.csproj"
```

Les PDF générés apparaissent dans `Generation/Converters/Argumentum.AssetConverter/bin/Debug/net9.0/Target/{lang}/Documents/`.

> **Note.** Le pipeline saute les fichiers existants — pour régénérer un livrable précis, supprimer le PDF cible.

## Pour ajouter ou modifier un format

1. **Éditer** `WebBasedGeneratorConfig.cs` (jamais le JSON généré).
2. **Ajouter** une entrée `CardSetDocumentConfig` dans la liste `CardSetDocuments`.
3. **Tester** la génération sur un sous‑ensemble.
4. **Mettre à jour** ce catalogue (`cards-catalog.fr.md` + `cards-catalog.en.md` simultanément).
5. **PR** avec capture d'écran d'une page représentative.
