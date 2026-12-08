# P24-104 — typographie française du reste de la colonne `fr` du registre, et retrait d'une phrase

**Issue :** #2472 (grain P24-104, pool #458) · **Lane :** po-2024 · **Date :** 2026-12-08
**Nature :** registre (`docs/dnn-localization/eav-content.csv`, colonne `fr` seule) — **aucune pose
en base, aucun rendu, aucun geste IIS**. Typographie : corrigée sans demander, dans chaque langue ;
ce grain ne touche que le français, les sept autres langues relèvent de la chaîne #2182.

---

## 1. Ce que le grain fait

Le grain P24-102 a corrigé la typographie des **15 cellules** écrites par P24-95 et du canon. Ce
grain applique la **même règle 7** au **reste de la colonne `fr`** du registre, et retire une
phrase qui pendait dans une cellule écrite :

- **apostrophe typographique `’`** (U+2019) à la place de l'apostrophe droite `'` (U+0027), hors
  balise HTML ;
- **espace insécable U+00A0** à la place de l'espace simple U+0020 **devant** `?` `!` `:` `;`,
  hors balise ;
- **espace insécable dans les guillemets** `« »`, lus sur le **rendu** (littéraux et entités
  `&laquo;` `&raquo;` `&#171;` `&#187;`) ;
- **retrait de la phrase** « Pour savoir lequel choisir, le guide ci-dessous dit à qui s'adresse
  chaque jeu et combien de joueurs il demande. » de `2538A3F0…|Text` — renvoi à un guide qui
  n'existe plus sous ce texte ; la première phrase du paragraphe est conservée.

Aucune substitution ne touche une lettre : seuls l'apostrophe droite et l'espace simple changent,
**1 caractère → 1 caractère**, hors balise (le `:` de `style="font-weight: 400;"` et l'apostrophe
d'un attribut ne sont pas du texte). La phrase retirée est un retrait déclaré, pas une substitution.

## 2. Périmètre : mesuré, et réconcilié avec le dispatch

Population : les cellules `fr` non vides du registre, **hors** les 15 déjà corrigées (P24-102) et
**hors** les 4 cellules réservées à l'owner (`KEPT`). Mesure par `typography_problems` (règle 7)
sur le registre committé avant écriture.

| Marque | Occurrences | Octets |
|---|---:|---:|
| Apostrophe droite U+0027 → U+2019 | **130** | +260 |
| Espace simple devant `?!:;` → U+00A0 | **31** | +31 |
| Espace simple dans `« »` (rendu) → U+00A0 | **16** | +16 |
| **Sous-total substitutions** | **177** | **+307** |
| Retrait de la phrase (`2538A3F0…\|Text`) | — | **−122** |
| **Net registre** | — | **+185** |

**55 cellules** distinctes pour les substitutions, **+1** pour le retrait de phrase = **56 cellules
modifiées**.

### Réconciliation du compte du dispatch (136) avec la fiche P24-102 (133)

La fiche P24-102 (§7) annonçait **133** apostrophes droites hors des 15 cellules ; le dispatch
d'ai-01 rapportait **136**. Mesuré au démarrage de P24-104 : **136** apostrophes droites sur tout
le registre. L'écart de **3** s'explique : la fusion de **P24-103 (#2552)**, postérieure à la
mesure de la fiche, a ajouté **3** apostrophes droites dans les nouvelles descriptions des deux
jeux Print and Play. **133 + 3 = 136** : l'écart est résorbé, ce n'était pas une erreur de mesure.

Sur ces 136 : **6** appartiennent aux 4 cellules réservées `KEPT` (non touchées, voir §6), **130**
au périmètre P24-104.

## 3. Les 55 cellules : toutes nommées

Chaque cellule modifiée (clé `guid|champ`), avec son nombre d'apostrophes et d'insécables :

| Cellule (`fr`) | Apos | Inséc |
|---|---:|---:|
| `0167188C…` \| Content | 0 | 1 |
| `01DE974C…` \| AdditionalNotes | 1 | 0 |
| `0BC8950D…` \| Text | 0 | 1 |
| `15939744…` \| Content | 6 | 0 |
| `15939744…` \| Teaser | 4 | 0 |
| `15939744…` \| Title | 1 | 0 |
| `2231FDC4…` \| MessageCustomerMailSend | 1 | 0 |
| `2231FDC4…` \| MessageFormIncomplete | 1 | 0 |
| `2231FDC4…` \| MessageMailFromError | 3 | 0 |
| `2231FDC4…` \| MessageMailOwnerError | 2 | 0 |
| `2231FDC4…` \| MessageNewsletterSuccess | 1 | 0 |
| `2231FDC4…` \| MessageNewsletterUnexpectedError | 1 | 0 |
| `2231FDC4…` \| MessageRecaptchaMissing | 1 | 0 |
| `2231FDC4…` \| MessageSendError | 3 | 0 |
| `2231FDC4…` \| MessageSending | 1 | 0 |
| `2231FDC4…` \| TermsLabel | 1 | 0 |
| `2538A3F0…` \| Title | 1 | 0 |
| `28DEB2E1…` \| Content | 13 | 0 |
| `2E10F534…` \| Content | 0 | 2 |
| `34D3610A…` \| Name | 1 | 0 |
| `39355C1D…` \| Content | 0 | 3 |
| `3B1B930B…` \| Text | 0 | 2 |
| `3B1B930B…` \| Title | 1 | 0 |
| `3F913BF3…` \| Content | 0 | 3 |
| `430DEE14…` \| Content | 3 | 0 |
| `44088360…` \| Text | 5 | 0 |
| `52D955A3…` \| Title | 1 | 0 |
| `6CEAD752…` \| Summary | 1 | 0 |
| `6E579FA2…` \| Title | 1 | 0 |
| `857B89C4…` \| Content | 6 | 0 |
| `857B89C4…` \| Teaser | 3 | 0 |
| `857B89C4…` \| Title | 1 | 0 |
| `8A8636A4…` \| Title | 1 | 0 |
| `8B35E162…` \| Text | 0 | 1 |
| `8EC968E1…` \| Content | 0 | 9 |
| `92F7AAD9…` \| Text | 0 | 1 |
| `A4E2C6C3…` \| Text | 0 | 1 |
| `AE1EDEFA…` \| Content | 0 | 2 |
| `AE1EDEFA…` \| Installation | 0 | 1 |
| `AE1EDEFA…` \| Title | 1 | 0 |
| `AE1EDEFA…` \| Variants | 0 | 2 |
| `BEB4C155…` \| Title | 2 | 0 |
| `C43A15A6…` \| Content | 19 | 0 |
| `C43A15A6…` \| Teaser | 3 | 0 |
| `C43A15A6…` \| Title | 1 | 0 |
| `CB214139…` \| Title | 1 | 0 |
| `CFE7E2D1…` \| Content | 7 | 0 |
| `D4D9773B…` \| GlossaryMenu | 1 | 0 |
| `D6A2A0CF…` \| Content | 0 | 5 |
| `DBED8812…` \| Text | 31 | 0 |
| `F2D87598…` \| Content | 0 | 3 |
| `F94D9E30…` \| Title | 1 | 0 |
| `FB989A3B…` \| Text | 3 | 0 |
| `FDC308CB…` \| Text | 0 | 1 |
| **`2538A3F0…` \| Text (retrait de phrase)** | — | — |

> Le tableau ci-dessus est la **source** ; les compteurs du §2 en sont la somme (130 / 31 / 16).
> `CA1C2089…|Description` et `830C93A5…|Description` sont **réservées** (KEPT) : listées par la
> mesure brute, elles ne sont **pas** corrigées (§6).

## 4. Preuves

Chirurgie **par span de champ CSV** (machine d'états, jamais `csv.writer` sur le fichier entier) :
le registre n'est pas réécrit, les octets hors des cellules visées sont ceux de l'original. Un
vérificateur **indépendant** de l'outil d'écriture (ancien blob via `git show HEAD:…`, seconde
implémentation du découpage hors balise) contrôle cinq propriétés :

| # | Preuve | Mesure |
|---|---|---|
| P1 | seules diffèrent des lignes physiques appartenant aux cellules visées | `git diff --numstat` = **90 / 90**, toutes dans les 56 cellules (les cellules à LF internes comptent une ligne physique par ligne de texte) |
| P2 | seules diffèrent des cellules `(clé visée, fr)` ; colonne `fr` seule | **56** cellules, 0 colonne non-`fr` touchée |
| P3 | chaque écart hors balise = **1 caractère → 1 caractère** (U+0027→U+2019 ou U+0020→U+00A0), + le retrait exact de la phrase | **130 + 47**, aucun autre écart |
| P4 | BOM, CRLF, LF inchangés ; delta d'octets = `2×apos + insécables − octets(phrase)` | sans BOM, **216 CRLF / 5 335 LF** inchangés ; `2×130 + 47 − 122 = 185`, mesuré **+185** (1 094 551 → **1 094 736**) |
| P5 | état final : **0** violation sur le rendu dans les cellules visées | **0** |

Empreinte du registre (sha256[:16]) : `4c1a35e4ad140a3e` → **`38ac3d526acc67f3`**.

## 5. Les gardes : ré-épinglées, et la règle 7 étendue à toute la colonne

- **Contrat `tools/2495-six-pages-fr-check.py`** :
  - `2538A3F0…|Text` ré-épinglé (`314685303a4d3397` → **`5d78ae37141b09b3`**) : retrait de phrase.
  - `DIGEST_FR_KEPT` ré-épinglé (`070c29e7…` → **`5c1efa7454b169c4…`**) : les 55 cellules du reste
    de la colonne ont changé. `DIGEST_OTHER` **inchangé** (mesuré : seules des cellules `fr` ont
    bougé).
  - **Règle 7 étendue** : la typographie est désormais vérifiée sur **toute la colonne `fr`**, pas
    seulement sur les cellules écrites — seules les 4 cellules `KEPT` en sont exemptées. Toute
    apostrophe droite, espace simple devant `?!:;` ou dans `« »` ailleurs rougit.
  - **Mutant M10 ajouté** à l'auto-test : une apostrophe droite remise dans une cellule **non
    écrite, non réservée** ; le sha et le digest `fr_kept` sont surchargés pour absorber la
    mutation, donc **seule la règle 7 étendue** peut la voir. Contrôle direct mesuré : la règle la
    voit (`2538A3F0…|Title : apostrophe droite U+0027 (position 12)`), et disparaît quand
    `use_typo=False`.
- **Dérivateur `tools/458-derive-run-registry.py`** : empreinte d'entrée ré-épinglée
  (`38ac3d526acc67f3`), sortie re-mesurée (`e96671d6881a1096…`, **1 085 458** octets). Les 55
  cellules sont **toutes en rangée conservée** : la sortie suit de **+185** (1 085 273 → 1 085 458),
  phrase incluse. `673 → 21 → 652` inchangé. Son test suit (`tools/test_458-derive-run-registry.py`,
  6/6).
- **Garde C# `DnnDownloadCardsCanonGuardTests`** : **inchangée, 51/51 vertes**. Elle ne couvre que
  les 4 cartes de téléchargement et le canon (déjà corrigés en P24-102) ; les 55 cellules de ce
  grain sont hors de son périmètre, le canon n'a pas bougé. Aucune retouche C# nécessaire.

## 6. Ce qui n'est pas fait — et pourquoi

- **Aucun rendu, aucune pose** : le grain est dépôt seul. La pose en base se fait par une mise à
  jour **nommée** (`tools/458-eav-reinject.py --force GUID:CHAMP:fr`), après le `[HEAVY-END]` de la
  relance P23-71, pas par ce grain. La suite côté site est **W2-54b** (lane web2).
- **Les 4 cellules réservées à l'owner** (`KEPT`) gardent **6 apostrophes droites** (mesuré) :
  `830C93A5…|Description` (5) et `CA1C2089…|Description` (1). L'owner n'a pas donné de texte à y
  retoucher ; la règle 7 étendue les exempte explicitement.
- **Les sept autres langues** ne sont pas touchées : 0 cellule hors `fr`. La typographie de chaque
  langue appartient à la chaîne de traduction (#2182).
- **La forme d'entité** `&rsquo;` / `&nbsp;` déjà présente n'est **pas** convertie en littéral :
  c'est la même marque rendue, la convertir changerait des octets hors du périmètre sans changer un
  pixel.

## 7. Suites exécutées

| Suite | Résultat |
|---|---|
| `python -I tools/2495-six-pages-fr-check.py` / `--self-test` | VERT / VERT (12 mutants, dont M10) |
| `python -I tools/test_458-derive-run-registry.py` | 6/6 |
| `python -I tools/test_458-eav-export-guards.py` | vert |
| `python -I tools/test_458-eav-reinject-guards.py` | vert (exit 0 ; libellés REFUS = contrôles inverses) |
| `python -I tools/test_458-p24-97-insert.py` | vert (exit 0 ; libellé conflit = contrôle inverse) |
| `python -I tools/test_1460-structure-charpente-pilot.py` | vert |
| `python -I tools/dnn_i18n/test_roundtrip.py` | vert |
| `python -I tools/test_docs-index-contract.py` | vert |
| `dotnet test --filter FullyQualifiedName~DnnDownloadCardsCanonGuardTests` | **51/51** |

*po-2024*
