# #2652 (P24-153) — Les aperçus de partage des cartes mentales portent titre, description et image, dans la langue de la page

**Auteur** : po-2024 (worker) · **Date** : 2026-12-29 · **Base** : master `128fa0a0`
**Grain** : pool #458 **P24-153** (#2652) — *« quand on partage une carte mentale, le lien montre un titre, une description et une image, dans la langue de la page. Les balises viennent du gabarit des pages, pas d'une retouche à la main des 16 fichiers. L'image est un fichier déjà servi. Fini quand : les 16 pages les portent, un test l'épingle, `behaviour` est vert. Contre-revue web2. »*
**Instruments** : `tools/2654-rewrap-mindmap-wrappers.py` (jumeau Python), `tools/test_2654-rewrap-mindmap-wrappers.py` (banc), `tools/2652-p24-153-mutants-jumeau.py` (batterie de mutants du jumeau), `Argumentum.AssetConverter.Tests/MindmapGeneration/MindmapWrapperShareMetaTests.cs` (27 cas xUnit), `Argumentum.AssetConverter.VisualTests/MindmapWrapperSharePreviewTests.cs` (17 cas Playwright), `Argumentum.AssetConverter.Tests/MindmapGeneration/SiteArgumentationBlock.cs` (lecture du texte du site).

**Révisé le 29/12/2026, après la contre-revue de web2** (commentaire `8196846513`). *Bloquant* : la rangée d'index de cette fiche manquait dans `README.md` — le job `agent-docs-contracts` était rouge ; corrigé. *Trois remarques, toutes traitées* : **un mutant du jumeau — les deux gardes échangées — survivait au banc**, et les onze mutations n'étaient pas rejouables par un tiers : le banc a un troisième arbre synthétique, et les douze mutations sont désormais dans le dépôt (§ 7) ; **la classe xUnit nouvelle joue 27 cas et non 26** (la suite sous le filtre se lit 27 + 27, pas 28 + 26) ; **il y a 17 pages `_ext` et non 18**, et la décomposition des 34 pages est réécrite d'après l'arbre (§ 1) ; **`og:image` est servie par un hôte tiers**, pas par le site (§ 5). *Un écart de plus, trouvé en re-mesurant : la classe Playwright joue 17 cas, le corps de la PR en disait 16.*

**Révisé une seconde fois le 29/12/2026, après la relecture de web2** (commentaire `8199082279`). *L'écart bloquant est fermé, le mutant indépendant de web2 est tué par le troisième arbre, les trois remarques sont traitées.* Il restait **un écart d'une ligne** : la batterie de mutants rendait **2** sur un checkout Windows en CRLF (`core.autocrlf=true`) — ses fragments de plusieurs lignes sont écrits en LF et n'y étaient plus comptés (§ 7). Corrigé : la source du jumeau est ramenée à LF avant la recherche. *Mesuré sur un checkout CRLF* : avant, code 2 et `12 mutants joués, 9 tués` ; après, code 0 et `12 tués`. `master` ayant bougé (`90a14ac9`), il est fusionné dans la branche — sans conflit, jamais rebasée — et les organes sont rejoués sur cet arbre (§ 7).

**Révisé une troisième fois le 29/12/2026 — une phrase fausse retirée.** La révision précédente écrivait que la CI, « sur un runner `windows-latest`, checkout en CRLF d'après `.gitattributes` », aurait vu le défaut du checkout CRLF. *Mesuré* : les 66 jobs de `python-tools-tests.yml` tournent sur `ubuntu-latest`, et `.gitattributes` ne porte aucune règle pour `tools/*.py` (`git ls-files --eol` : `i/lf`, `w/crlf`, `attr/` vide) — le CRLF vient du réglage `core.autocrlf=true` du poste, pas d'une règle du dépôt. La phrase est remplacée (§ 9). Dans le même mouvement, les neuf organes du grain sont rejoués sur un checkout CRLF, à `5193a0cf` : tous verts (§ 7).

---

## 1. Le problème, et pourquoi une retouche à la main aurait été fausse

Les 34 pages de carte mentale commitées (`Cards/Fallacies/Mindmaps/<lang>/`), dont les 16 que le site sert, sont des pages HTML
entières, avec un `<title>` et rien d'autre pour l'aperçu. Partager un lien donnait donc une carte
muette : ni description, ni image, et une locale absente — un aperçu qui parle la langue du
lecteur, ou se tait.

La spec du grain est explicite sur la méthode : *« Les balises viennent du gabarit des pages, pas
d'une retouche à la main des 16 fichiers. »* C'est la bonne contrainte, et elle est vérifiable :
une retouche à la main produit 16 pages que rien ne tient ensemble ; le gabarit produit 34 pages
dont **chacune** porte le même bloc, réécrit à chaque régénération.

Le « 16 pages » de la spec et le « 34 » du dépôt ne se contredisent pas : **16** est l'ensemble
**servi** (8 langues × 2 cartes, la carte des sophismes et celle des vertus, en version `inline`
qui incorpore le SVG), **34** est l'ensemble **commité** des pages. *Mesuré sur l'arbre*
(`git ls-files -- Cards/Fallacies/Mindmaps`) : 34 pages sous `<lang>/` — 7 langues × 4, le `fr` × 6
—, dont **17 `_ext`** (la variante qui référence le SVG par un `<object>`, au lieu de l'incorporer)
et 17 autres (les 16 servies et la « carte des cartes » du `fr`, `Fallacies_cards_fr.html`) ; les
deux gabarits sont deux fichiers de plus : **36 fichiers portent le bloc** (mesuré : 36 sur 36
portent une balise `og:title`). Le grain est « fini quand les 16 pages les portent » : les 34 portent.

## 2. Le bloc de partage

Inséré dans **les deux gabarits** (`included.html`, `external.html`), **17 lignes CRLF**, juste
après `<title>[TITLE]</title>` :

| Balise | Contenu |
|---|---|
| `og:type` | `website` |
| `og:site_name` | `Argumentum` |
| `og:locale` | `[LOCALE]` — la culture que le site sert |
| `og:title` | `[TITLE]` |
| `og:description` | `[DESCRIPTION]` |
| `og:image` | l'URL brute de l'image, sur `raw.githubusercontent.com` — un fichier du dépôt, servi par un hôte tiers et non par le site (§ 5) |
| `og:image:width` / `og:image:height` | `1920` / `1200` |
| `twitter:card` | `summary_large_image` |
| `twitter:title` / `twitter:description` | `[TITLE]` / `[DESCRIPTION]` |
| `twitter:image` | l'URL brute de l'image |

**Ni `og:url`, ni `og:image:alt`** : ce grain ne les demande pas, et une URL d'aperçu qui pointe
vers la page servie serait une promesse que le pipeline ne tient pas (les pages sont servies par
le site, pas par le dépôt). `og:image:alt` exigerait une description d'image dans la langue de la
page — c'est un autre travail, pas un alias de `og:description`.

Les sept jetons sont `[LANGUAGE]`, `[DIRECTION]`, `[LOCALE]`, `[TITLE]`, `[DESCRIPTION]`,
`[SVGPATH]`, `[SVGCONTENT]`. Ils sont posés dans cet ordre : la description passe **après** les
autres valeurs de tête, pour qu'un jeton littéral contenido dans une description reste visible
(le cas est épinglé par un test).

## 3. La locale : la table, et rien de plus

`MindMapHtmlWrapper.OpenGraphLocales` : `ar→ar_SA`, `en→en_US`, `es→es_ES`, `fa→fa_IR`,
`fr→fr_FR`, `pt→pt_BR`, `ru→ru_RU`, `zh→zh_CN`. Une langue inconnue ou vide rend `""` — la page
reste valide, elle perd seulement la locale.

Ces cultures sont **celles que le site sert**, pas une convention de formatage : le tableau les
reprend telles quelles. La table est compilée en C# et **lue depuis la source C#** par les
instruments Python (le jumeau et le banc), pour qu'il n'y ait pas deux vérités à maintenir.

## 4. La description : le texte du site, pas un texte écrit pour le gabarit

Les descriptions **déclarées** viennent de `docs/publication/argumentation-bloc-<lang>.md`, le
bloc « argumentation » du site, dans les huit langues :

- **carte des sophismes** : première phrase du **premier** paragraphe ;
- **carte des vertus** : première phrase du **troisième** paragraphe (celui de la taxonomie des
  vertus) ;
- **carte des cartes** (fr) : première phrase du premier paragraphe.

Règle de coupe : le premier `。` pour le chinois, le premier `". "` ailleurs. **17 entrées
déclarées** au total : 8 (sophismes) + 8 (vertus) + 1 (carte des cartes, fr seulement).

`SiteArgumentationBlock` (projet de tests) relit ce texte **depuis le dépôt** et applique la même
règle : le test « chaque description déclarée est la première phrase du bloc du site » est donc
une confrontation entre deux sources, pas une tautologie.

Ce qui n'est **pas** fait : aucune description n'est écrite à la main pour le gabarit. Les
chaînes C# sont le texte du site, caractère pour caractère.

## 5. L'image : un fichier du dépôt, servi par un hôte tiers, épinglé par son blob

```text
https://raw.githubusercontent.com/ArgumentumGames/Argumentum/6cbbc57da99129a32395a10f0408369c429a42af/docs/publication/articles/illustrations/6e-deux-fables-un-loup.png
```

Le SHA est **complet** (40 hex) : un SHA abrégé dans une URL d'aperçu est une URL qui peut
pointer ailleurs un jour. Le blob `ee97c8985b45faf62412d83f045a5ae63bf812cf` est **identique**
au commit épinglé `6cbbc57d`, à `HEAD` et à `origin/master` (mesuré par `git rev-parse`), et le
fichier est un PNG **1920×1200** (en-tête IHDR lu octet à octet par le test).

**Servie, mais pas par le site** (contre-revue web2 ; *mesuré* à nouveau le 29/12) : un `GET` sur
l'URL rend HTTP 200, `image/png`, 673 494 octets — la taille du blob `ee97c898…` (`git cat-file -s`).
L'hôte est `raw.githubusercontent.com`. L'aperçu de partage dépend donc de cet hôte tiers et de
son acceptation par chaque agrégateur ; aucun agrégateur n'a été interrogé (§ 9). Servir l'image
depuis le site serait plus robuste : c'est une décision du coordinateur et du propriétaire, pas
un défaut de ce grain.

## 6. Les 34 pages : ré-dérivées, pas retouchées

Les 34 pages ont été **ré-dérivées** par le jumeau (`--write`) depuis les deux gabarits, après
le changement de SHA. Contrôle : `wrappers=34 identical=34 drifted=0` (rc 0) — chaque page
committée est **octet pour octet** ce que le gabarit produit. Le diff par page est **exactement
`+17 / −0`**.

## 7. Les instruments, et ce qu'ils peuvent faire échouer

| Instrument | Volume | Ce qu'il épingle |
|---|---|---|
| `MindmapWrapperShareMetaTests` (xUnit) | 27 cas (14 `Fact`, 13 `InlineData`) | le bloc est **une fois** par gabarit et **dans le même ordre** ; la locale ; les 17 descriptions confrontées au texte du site ; le jeton littéral dans une description ; l'image servie et ses dimensions ; **les 34 pages committées** portent leur aperçu ; un **contrôle inverse** : le lecteur d'artefact voit bien chaque fait |
| `MindmapWrapperSharePreviewTests` (Playwright) | 17 cas | les **16 pages servies**, dans leur langue (DOM lu, pas le texte source) + **un contrôle inverse** : le même lecteur est rouge sur trois pages cassées |
| `tools/test_2654-rewrap-mindmap-wrappers.py` | 16 vérifications, 10 mutants | le jumeau ne réécrit pas une page qu'il ne sait pas décrire (`Blind`, sortie 2, rien d'écrit) ; un mutant « balise de description absente » a **survécu** à une première version du banc — le banc a été corrigé, pas le mutant ; un **troisième arbre synthétique**, au gabarit à un seul jeton de partage, où l'échange des deux gardes du jumeau se voit |
| `tools/2652-p24-153-mutants-jumeau.py` | 12 mutants du jumeau | chacun défini dans le dépôt par une chaîne remplacée → une chaîne de remplacement ; tué par un fait, le tueur nommé ; un plantage n'est pas une mise à mort ; **la source du jumeau est lue en LF**, quel que soit le checkout (ci-dessous) |
| `tools/test_458-p24-178-verdicts.py` | 35 contrôles, puis 38 sur l'arbre fusionné | la garde de verdicts (aucun nouveau `test_*.py` n'est ajouté par ce grain : **35/35 vert** sur la base `128fa0a0` ; **38 contrôles, 38 OK** sur l'arbre fusionné — `master` `90a14ac9` + branche —, où la garde a gagné trois contrôles) |

**Le banc n'est pas un témoin de façade — et il a fallu une contre-revue pour le prouver.** Les
onze mutations du jumeau vivaient dans un scratch, hors dépôt : un relecteur ne pouvait pas les
rejouer, et l'une des siennes a **survécu** — les deux gardes du jumeau échangées (`[LOCALE]` et
`[DESCRIPTION]`). *Rejoué ici, sur le banc d'avant* : `BATTERIE : 12 mutants joués, 11 tués`, code 1,
le douzième laissant le banc à `15/15` et `9/9`. Tous les gabarits que le banc jouait portaient les
deux jetons : sur un gabarit à un seul jeton, le mutant lit la locale là où il devrait lire la
description, pose une description vide et réécrit la page. *Mesuré sur le troisième arbre* (une
page sans sa description, qui garde sa balise de locale, puis `--write`) : l'outil committé rend
code 2, dit `BLIND` et n'écrit rien ; le mutant rend code 0 et réécrit **les deux pages qui
inlinent** (`rewritten=2`), la description vidée — `og:description content=""`.

**Le correctif tient en deux gestes.** Le banc a un **troisième arbre synthétique**, dont le
gabarit `included.html` porte `[DESCRIPTION]` et pas `[LOCALE]` : arbre sain — 4 pages, 4
identiques (12a) ; puis la page perd sa description en gardant sa balise de locale — l'outil dit
`Blind`, code 2, et n'écrit rien. Et les douze mutations sont **dans le dépôt** :
`tools/2652-p24-153-mutants-jumeau.py`, une ligne chacune (chaîne remplacée → chaîne de
remplacement). *Mesuré après correctif* : `BANC: 16/16 verifications OK | mutants tues 10/10`,
puis `BATTERIE : 12 mutants joués, 12 tués`, code 0. Tueur de M12 : `12a` (deux pages dérivent),
puis l'aveugle du troisième arbre. Tueurs des onze autres, inchangés — M1/M2/M6/M8/M9/M10 → `1a`,
M3 → `blind-description`, M4 → `blind-locale`, M5/M7 → `10a`, M11 → `blind` sur `_ext`.

Un mutant qui ne compile pas ou qui plante ne compte pas comme tué : la batterie le nomme
« PLANTÉ » et rend 2. Chacun de ses quatre verdicts — TUÉ, SURVIT, PLANTÉ, NON APPLIQUÉ — est
atteint par un témoin joué, et le plancher du banc rougit quand on retire l'un des deux apports
du troisième arbre (rejoué hors dépôt).

**La batterie ne comptait plus ses fragments sur un checkout en CRLF** (relecture web2 sur
`d4e9c1dc`). Trois mutations portent un fragment de plusieurs lignes — M3, M4, M11 —, écrit
avec des fins de ligne LF. La batterie lisait la source du jumeau octet pour octet : sur un
checkout Windows en CRLF (`core.autocrlf=true`), le fragment n'y est plus, il est « compté 0
fois », et la batterie rend 2 avec « NON APPLIQUÉ » sur ces trois mutants. *Mesuré ici, sur un
checkout CRLF* (worktree de vérification, créé par `git -c core.autocrlf=true worktree add`) :
à `d4e9c1dc`, code 2, `BATTERIE : 12 mutants joués, 9 tués` ; après le correctif, sur le même
checkout, code 0, `BATTERIE : 12 mutants joués, 12 tués`. Sur un checkout LF, les deux états
rendent 12/12. Le correctif tient en une ligne : la source lue est ramenée à LF
(`.replace("\r\n", "\n")`) avant la recherche. Rejoués sur l'arbre fusionné
(`master` `90a14ac9` + branche) : banc `16/16`, `10/10` ; batterie `12/12`, code 0 ; salle de test de l'outil
d'insertion **40 tests, `OK`** (l'outil a changé sur `master`) ; `check` **VERT** ; contrat des
index **10 tests, `OK`**. La suite .NET est jouée en Release sur ce même arbre, localement
(`dotnet restore`, `dotnet build -c Release`, `dotnet test`, comme le job `build`) :
**5236 tests, 5230 réussis, 6 ignorés, 0 rouge**, code 0.

**Les neuf organes, sur un checkout CRLF, à `5193a0cf`** (le worktree de vérification ci-dessus,
avancé à cette tête). *Mesuré* : banc `16/16` et `10/10` ; batterie `12/12`, code 0 ; salle de test
de l'outil d'insertion **40 tests, `OK`** ; `check` **VERT** ; garde des verdicts **38 contrôles,
38 OK** ; contrat des index **10 tests, `OK`** ; suite 1460 **8 `OK`** ; round-trip **`PASS`** ;
gardes EAV **23 `OK`** ; arbre de travail inchangé avant et après (`git -c core.autocrlf=true status
--short` : 0 ligne). Les six fichiers que lisent ces instruments sont en CRLF sur le disque, leurs
blobs en LF (`git ls-files --eol`).

## 8. La suite de comportement

**Mesuré** sur la tête de branche, Chromium chaud, sur le filtre exact de la CI
(`FullyQualifiedName~MindmapWrapper`) : **161 cas, 0 rouge, 0 ignoré, 13 min 30 s**
(`Nombre total de tests : 161` · `Réussi(s) : 161` · `Durée totale : 13,4976 Minutes`).

Attribution **mécanique**, lue sur les compteurs par méthode du run :
`MindmapWrapperTests` (28, inchangé) + `MindmapWrapperCapabilitiesTests` (114 → **116**) +
`MindmapWrapperSharePreviewTests` (17). Les **+2** de la classe capabilities **ne viennent pas de
ce grain** : ce sont les deux lignes `InlineData` de #2678 (`0893ae24`), fusionnées après la
mesure des 142 cas du 21/12 — comptées fichier par révision
(`git show <rev>:<fichier>` → lignes `InlineData` : 114 à `46c7a3cd`, 116 à `0893ae24` et à
`master`).

**Une première tentative de ce run a calé** : au bout de 66 min, le fichier de sortie ne portait
que l'en-tête de VSTest, et ses deux processus `dotnet` totalisaient 2,9 s et 1,5 s de CPU
(inactifs, pas lents) pendant que son Chromium tournait à 0 %. Le run a été arrêté, son Chromium
tué (le navigateur MCP de l'utilisateur `myia-agent` n'a **pas** été touché), puis refait avec
`--logger "console;verbosity=detailed"` et `--blame-hang --blame-hang-timeout 4m
--blame-hang-dump-type none` : les chiffres ci-dessus viennent de ce second run.

Le `timeout-minutes` du job passe de **20 à 30** dans la même PR (le filtre à 142 cas mesurait
14 min 35 s le 21/12, celui à 161 cas 13 min 30 s aujourd'hui ; un job tué par son délai **annule
le run sans qu'aucun job ne soit rouge**).

Registre : [`visual-tests-release-gate.md`](visual-tests-release-gate.md).

## 9. Ce qui n'a **pas** été vérifié

- **Le rendu réel d'un crawleur** (Facebook, X, Slack, WhatsApp) : aucun partage n'a été
  soumis à un service de prévisualisation. Ce qui est mesuré, c'est la présence et la valeur des
  balises dans le DOM servi.
- **L'hôte de l'image** : `og:image` est servie par `raw.githubusercontent.com`, pas par le site
  (§ 5). Seuls sont mesurés la réponse de cet hôte (HTTP 200, `image/png`, 673 494 octets) et
  l'égalité de taille avec le blob du dépôt.
- **La batterie de mutants n'est pas jouée par la CI** : c'est un instrument à la demande (une
  commande, § 7) ; le banc, lui, l'est. Un mutant du jumeau qui survivrait à une prochaine poussée
  ne rougirait donc pas tout seul — candidat suite : la câbler, avec son plancher. Le défaut du
  checkout CRLF (§ 7) ne peut pas être vu par la CI des bancs : les 66 jobs de
  `python-tools-tests.yml` tournent sur `ubuntu-latest` (*mesuré* à `5193a0cf`). Le câblage qui
  veut le voir doit passer par un job `windows-latest` — arbre de travail en CRLF, d'après les
  commentaires des règles `text eol=lf` de `.gitattributes` —, avec le plancher des 12 tués.
- **Le rendu de l'aperçu par un navigateur** : l'image est vérifiée par son en-tête et son blob,
  pas par une capture composite d'un agrégateur.
- **La CI Linux** : les mesures sont locales, Windows, Chromium chaud.
- **`og:url` et `og:image:alt`** : absents, délibérément (§2).
- **Le texte chinois** : la description `zh` est le texte du site, coupé au premier `。` ; sa
  qualité stylistique n'a pas été relue par un locuteur.
- **La connexion connective « à son tour »** de la description des vertus (fr/en) : cosmétique,
  reprise du texte du site, non retouchée.

## 10. Ce qui reste à d'autres

- **Contre-revue web2** : **faite** (commentaire du 29/12) — un écart bloquant, la rangée d'index
  manquante (job `agent-docs-contracts` rouge), et quatre remarques ; tous traités par la révision
  du même jour. **Sa relecture de la poussée `d4e9c1dc` est faite** (commentaire `8199082279`) : écart bloquant fermé, son mutant indépendant tué, remarques traitées ; restait la ligne du checkout CRLF (§ 7), corrigée depuis. **La relecture de cette seconde correction est attendue.**
- **Validation visuelle** : elle appartient à ai-01 (le skill de coordination).
