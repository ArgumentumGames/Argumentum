# #2865 — P24-217 : les articles qui citent les fiches, et la fiche qui cite ses articles

**Issue :** #2865 · **Grain :** P24-217 · **Lane :** `myia-po-2024:Argumentum` · **Date :** 2027-01-02
**Instrument :** [`tools/2865-p24-217-liens-articles-cartes.py`](../../tools/2865-p24-217-liens-articles-cartes.py)
**Banc :** [`tools/test_2865-p24-217-liens-articles-cartes.py`](../../tools/test_2865-p24-217-liens-articles-cartes.py) — harnais : [`tools/2865-p24-217-harness/`](../../tools/2865-p24-217-harness/)
**Liste :** [`docs/dnn-localization/articles-cartes-liens.csv`](../dnn-localization/articles-cartes-liens.csv) — **données de l'application :** [`DNNPlatform/Portals/1/2sxc/Argumentum/data/articles-cartes.tsv`](../../DNNPlatform/Portals/1/2sxc/Argumentum/data/articles-cartes.tsv)
**Brique :** [`AppCode/Encyclopedia/ArticleCitations.cs`](../../DNNPlatform/Portals/1/2sxc/Argumentum/AppCode/Encyclopedia/ArticleCitations.cs) · vue : [`_FallacyDetail_Root.cshtml`](../../DNNPlatform/Portals/1/2sxc/Argumentum/_FallacyDetail_Root.cshtml) · libellés : [`EntryLabels.cs`](../../DNNPlatform/Portals/1/2sxc/Argumentum/AppCode/Encyclopedia/EntryLabels.cs)

## 1. La demande

La page d'une fiche (sophisme ou vertu) ne disait rien des articles qui la citent ; l'article ne disait rien des fiches qu'il cite. Le grain P24-217 demande trois choses :

1. la **liste**, pour chaque article publié, des sophismes et des vertus dont il parle, avec leur clé, et la phrase qui le prouve ;
2. **où ranger ce lien** dans la mini-application News ;
3. la **vue « Dans nos articles »** sur la fiche.

Et une règle : « rien n'est deviné : pas de phrase, pas de ligne. » La liste porte donc, pour chaque citation, la **phrase verbatim** et le **numéro de ligne** ; l'outil la relit contre les sources et sort en rouge si les deux ne concordent plus.

## 2. Ce qui compte comme une mention (la règle, et elle est mesurée)

Une mention est :

1. un **nom de carte entre guillemets** (« Faux dilemme ») ;
2. ou le **nom d'un nœud d'un chemin cité** dans la phrase (`7.3.1.2 : Obstruction, puis Ad hominem, puis Procès en incohérence, puis Homme de paille`).

Un mot qui se trouve être aussi un nom de carte n'est **pas** une mention : l'en-tête du tableau de l'article 5 porte « Couverture », et « Couverture » n'est ni entre guillemets ni dans un chemin cité. La règle le dit, et le banc la vérifie (un mutant qui la rend aveugle est rouge).

Un **nom ambigu** — plusieurs nœuds portent le même nom — est départagé dans cet ordre :

1. le **chemin cité dans la phrase** ;
2. sinon l'**unique nœud dont la carte est imprimée** (colonne `carte` non vide pour les sophismes, `card` pour les vertus) ;
3. sinon la mention reste ambiguë : **elle n'est pas citée**, et l'outil la signale.

**Mesuré le 2027-01-02** (`python -I tools/test_2865-p24-217-liens-articles-cartes.py`, ligne `MESURES` de sa sortie) : 1 631 nœuds portent un nom (1 408 sophismes, 223 vertus) ; **85** noms sont portés par plus d'un nœud ; **9** articles sont publiés. Trois mentions citées portent un nom ambigu, et les trois sont départagées — le banc les redérive par sa propre lecture (`mentions_attendues`) :

| Article | Mention | Nœuds de ce nom | Nœud retenu | Règle |
|---|---|---:|---|---|
| 3 (L23) | Homme de paille | 3 | `fallacy 1365` (7.3.1.2) | le chemin cité dans la phrase |
| 8 (L23) | Pétition de principe | 2 | `fallacy 698` (4.1.1) | l'unique carte imprimée |
| 8 (L25) | Sophisme du vrai Écossais | 3 | `fallacy 813` (5.1.2.2.3) | l'unique carte imprimée |

**Mention restée ambiguë : 0.** Les trois articles qui ne citent aucune fiche sont les 5, 6 et 7 — ils ne sont pas dans le tableau § 3.

## 3. La liste

**19 citations** (18 sophismes, 1 vertu), sur 6 articles : 1 (1), 2 (3), 3 (4), 4 (1), 8 (9), 9 (1). La colonne « phrase » est le texte **verbatim** de l'article ; la colonne « ligne » est son numéro de ligne dans le fichier.

| Article | Fiche | Nom | Chemin | Ligne |
|---|---|---|---|---|
| 1 | `fallacy 2` | Argument bâclé | `1.1` | 3 — !\[Dix-neuf lignes de la taxonomie, à gauche ; la carte « Argument bâclé » qu’elles produisent, à droite\](https://raw.githubusercontent.com/ArgumentumGames/Argumentum/1c426377/docs/publication/articles/illustrations/1a-du-texte-a-la-carte.png) |
| 2 | `fallacy 1023` | Raisonnement biaisé | `6.3` | 25 — Douze questions écrites à ce jour couvrent ainsi des groupes entiers : « Raisonnement biaisé », 257 nœuds, l’est par dix questions posées à sa tête, à ses trois enfants et à six de ses petits-enfants ; « Procédé rhétorique » le devient par deux, dont celle-ci, posée au nœud « Humour » : |
| 2 | `fallacy 176` | Procédé rhétorique | `2.1` | 25 — Douze questions écrites à ce jour couvrent ainsi des groupes entiers : « Raisonnement biaisé », 257 nœuds, l’est par dix questions posées à sa tête, à ses trois enfants et à six de ses petits-enfants ; « Procédé rhétorique » le devient par deux, dont celle-ci, posée au nœud « Humour » : |
| 2 | `fallacy 219` | Humour | `2.1.2` | 25 — Douze questions écrites à ce jour couvrent ainsi des groupes entiers : « Raisonnement biaisé », 257 nœuds, l’est par dix questions posées à sa tête, à ses trois enfants et à six de ses petits-enfants ; « Procédé rhétorique » le devient par deux, dont celle-ci, posée au nœud « Humour » : |
| 3 | `fallacy 1365` | Homme de paille | `7.3.1.2` | 23 — La carte « Homme de paille » vit au chemin 7.3.1.2 : Obstruction, puis Ad hominem, puis Procès en incohérence, puis Homme de paille. |
| 3 | `fallacy 1361` | Procès en incohérence | `7.3.1` | 23 — La carte « Homme de paille » vit au chemin 7.3.1.2 : Obstruction, puis Ad hominem, puis Procès en incohérence, puis Homme de paille. |
| 3 | `fallacy 1360` | Ad hominem | `7.3` | 23 — La carte « Homme de paille » vit au chemin 7.3.1.2 : Obstruction, puis Ad hominem, puis Procès en incohérence, puis Homme de paille. |
| 3 | `fallacy 1280` | Obstruction | `7` | 23 — La carte « Homme de paille » vit au chemin 7.3.1.2 : Obstruction, puis Ad hominem, puis Procès en incohérence, puis Homme de paille. |
| 4 | `virtue 0` | Argument valable | `0` | 27 — - \[\*\*Les vertus\*\*\](https://github.com/jsboige/CoursIA/blob/main/MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-Onto-03-Vertus-SKOS-Python.ipynb) — lui ouvre \`argumentum\_virtues.owl\`, le pôle positif du jeu, comme un thésaurus SKOS, un vocabulaire standard pour publier des classifications : 2 897 triplets, racine « Argument valable ». |
| 8 | `fallacy 814` | Faux dilemme | `5.1.2.2.4` | 3 — !\[Les cartes « Faux dilemme » et « Juste milieu », reliées par une double flèche « est le miroir de »\](https://raw.githubusercontent.com/ArgumentumGames/Argumentum/1c426377/docs/publication/articles/illustrations/6c-deux-cartes-un-miroir.png) |
| 8 | `fallacy 673` | Juste milieu | `3.3.1.2.2` | 3 — !\[Les cartes « Faux dilemme » et « Juste milieu », reliées par une double flèche « est le miroir de »\](https://raw.githubusercontent.com/ArgumentumGames/Argumentum/1c426377/docs/publication/articles/illustrations/6c-deux-cartes-un-miroir.png) |
| 8 | `fallacy 829` | Définition circulaire | `5.1.3.2` | 23 — À l’autre bout, « reflète » n’apparaît qu’une fois : la « Définition circulaire » reflète la « Pétition de principe ». |
| 8 | `fallacy 698` | Pétition de principe | `4.1.1` | 23 — À l’autre bout, « reflète » n’apparaît qu’une fois : la « Définition circulaire » reflète la « Pétition de principe ». |
| 8 | `fallacy 146` | Anachronisme | `1.3.1.3.1` | 25 — L’« Anachronisme » \*inverse\* l’« Archaïsme », et réciproquement. |
| 8 | `fallacy 150` | Archaïsme | `1.3.1.3.3` | 25 — L’« Anachronisme » \*inverse\* l’« Archaïsme », et réciproquement. |
| 8 | `fallacy 469` | Humiliation | `2.3.2.3.1.4.2` | 25 — L’« Humiliation » \*exploite\* l’« Abus verbal ». |
| 8 | `fallacy 470` | Abus verbal | `2.3.2.3.1.4.3` | 25 — L’« Humiliation » \*exploite\* l’« Abus verbal ». |
| 8 | `fallacy 813` | Sophisme du vrai Écossais | `5.1.2.2.3` | 25 — Le « Sophisme du vrai Écossais » \*dénonce\* une seconde entrée qui porte le même nom, dans une autre branche de l’arbre. |
| 9 | `fallacy 1314` | Fausse piste | `7.2.1.1` | 3 — !\[La carte « Fausse piste » dans les huit langues du jeu : français, anglais, espagnol, portugais, russe, arabe, persan et chinois\](https://raw.githubusercontent.com/ArgumentumGames/Argumentum/b0dd38d8/docs/publication/articles/illustrations/9a-fausse-piste-huit-langues.png) |

Le fichier de la liste est [`docs/dnn-localization/articles-cartes-liens.csv`](../dnn-localization/articles-cartes-liens.csv) ; il est écrit par l'outil (`--mode construire`) et relu par lui (`--mode verifier`, qui sort en rouge si la liste s'écarte des sources).

## 4. Où ranger le lien dans la mini-application News

### 4.1 La décision

**Le lien tient dans un champ du type `News`** — un champ texte nouveau, `CardKeys`, une entrée par ligne, au format `genre:clé` (`fallacy:1023`). Les valeurs sont celles du tableau § 4.2 ; l'outil les produit, la pose les recopie.

Pourquoi là, et pas ailleurs :

- **Le corps de l'article ne peut pas porter le lien.** Le rendu de l'article est celui de l'application News5 (`_Details.cshtml` : `render.All(article, field: "InnerContent", merge: article.Content)`), et le contenu vient du registre : le contrat de #2864 (P24-192) dit que le texte de l'article est celui du registre à l'octet près, dans les huit langues. Un lien inséré dans le texte le casserait, et il ne serait dans aucune langue autre que celle de la source.
- **Une relation vers les types `Fallacy` et `Virtue`** serait plus propre, mais elle attend que ces types soient posés sur le site avec leur clé (W2-70, #2581) et que la relation soit créée sur le type `News` : deux poses de plus pour un gain nul, la clé suffit à construire l'adresse `/Sophismes/pk/<clé>`.
- **L'application News est tierce et installée** (News 5.0.2, 24 vues installées ; version publiée 5.21.2 — mesuré dans [`2812-w2-116-mini-applications-2sxc-22-2026-12-30.md`](2812-w2-116-mini-applications-2sxc-22-2026-12-30.md) § 2 et § 3). La modifier la ferait diverger de la version publiée, et son rechargement la remplacerait. La lecture du côté fiche se fait donc dans **notre** application (Argumentum), qui lit le fichier de données de l'app.

### 4.2 Les valeurs à poser

| Article | Titre | `CardKeys` |
|---|---|---|
| 1 | Argumentum : du jeu de cartes au dépôt reproductible | `fallacy:2` |
| 2 | Chaque sophisme à sa place : l’ontologie d’Argumentum et le format AIF | `fallacy:1023 ; fallacy:176 ; fallacy:219` |
| 3 | La descente guidée dans l’arbre : le plugin Argumentum du projet Epita | `fallacy:1365 ; fallacy:1361 ; fallacy:1360 ; fallacy:1280` |
| 4 | Des carnets de cours lisent le jeu : Argumentum dans CoursIA | `virtue:0` |
| 5 | Sophismes × scénarios : le jeu comme jeu de données | *(vide)* |
| 6 | La dette d’irréversibilité du discours : une prédiction posée sur le corpus d’Argumentum | *(vide)* |
| 7 | Le site Argumentum, en huit langues | *(vide)* |
| 8 | Au-delà de l’arbre : les liens transverses entre sophismes | `fallacy:814 ; fallacy:673 ; fallacy:829 ; fallacy:698 ; fallacy:146 ; fallacy:150 ; fallacy:469 ; fallacy:470 ; fallacy:813` |
| 9 | Argumentum 2.0 : le jeu entier, dans votre langue | `fallacy:1314` |

*Les séparateurs (` ; `) sont ceux du tableau ; dans le champ, une entrée par ligne.*

### 4.3 Ce que ce grain ne fait pas — et pourquoi

- **Il ne pose pas le champ sur le site.** C'est une pose (base servie + type), donc un geste d'ai-01 ou de web2, pas de cette lane.
- **Il ne rend pas le champ dans la page de l'article.** Le rendu de l'article est celui de News5 : le faire suppose soit de modifier l'application tierce (divergence à chaque rechargement), soit de poser un bloc `SnippetInject` sur le type `News`. C'est un **arbitrage de la coordination**, pas un geste de cette lane ; la fiche, elle, est livrée.

La dérive entre les deux côtés est **détectable** : les valeurs du § 4.2 sont produites par l'outil à partir de la même liste que le fichier de données ; rejouer `python -I tools/2865-p24-217-liens-articles-cartes.py --mode liste` et comparer à la valeur posée suffit.

## 5. La vue « Dans nos articles »

**Le code** — [`AppCode/Encyclopedia/ArticleCitations.cs`](../../DNNPlatform/Portals/1/2sxc/Argumentum/AppCode/Encyclopedia/ArticleCitations.cs) : `ArticleCitations.For(path, cardKind, cardKey, lang)` lit le fichier TSV (UTF-8, tabulations), ignore l'en-tête, exige les 4 + 8 colonnes, **filtre sur le genre ET la clé de la fiche**, prend le titre dans la langue du visiteur et **retombe sur `fr`** si la cellule est vide, **ignore** une citation sans titre, et rend un **état** (`FileMissing`) — jamais une exception — si le fichier est absent ou illisible. C# 7.3, .NET Framework 4.8 : pas de `System.Text.Json`, comme le reste du dossier `AppCode/Encyclopedia`.

**Un défaut trouvé en écrivant le banc, corrigé avant la première poussée.** Les deux taxonomies **partagent leurs clés** : les 223 clés des vertus (de 0 à 222) sont toutes aussi des clés de sophismes (mesuré : `cles communes aux deux taxonomies 223`, ligne `MESURES` de la sortie du banc). La première version de la brique filtrait sur la clé seule : la page de la vertu 2 aurait montré l'article qui cite le sophisme 2, sans aucune erreur. La fiche se demande maintenant par son **genre et sa clé**, dans la vue (`kind` vaut `"fallacy"` ou `"virtue"` selon la vue qui sert la page) comme dans la brique. Le banc joue les **six homonymes** des fiches citées sous l'autre genre — les vertus 146, 150, 176, 2 et 219, et le sophisme 0 — et attend d'eux une liste vide ; le mutant qui retire le filtre sur le genre est tué par ces six demandes (`6 demande(s) en écart`, dans la table des mutants du § 6).

**La vue** — [`_FallacyDetail_Root.cshtml`](../../DNNPlatform/Portals/1/2sxc/Argumentum/_FallacyDetail_Root.cshtml) : la section est écrite **seulement** si la fiche a des citations (`if (citations.Items.Count > 0)`) ; une fiche que personne ne cite **n'écrit rien**. Le titre est le libellé « Dans nos articles », dans les huit langues (`EntryLabels.ArticlesTexts`). Les titres sont écrits en texte, avec `data-article` et `data-url-key` : **aucun `href` ni `src` n'est ajouté**, donc le contrat 2457 (`check_markup`, ensemble `ALLOWED_TARGETS` exact) reste vert. L'erreur n'est affichée que pour un administrateur du contenu.

**Les données** — [`data/articles-cartes.tsv`](../../DNNPlatform/Portals/1/2sxc/Argumentum/data/articles-cartes.tsv) : 19 lignes plus l'en-tête (`card_key`, `card_kind`, `article`, `url_key`, puis les titres dans les huit langues). Les titres viennent du registre `docs/dnn-localization/eav-content.csv` (entités `News` de l'application 52, rapprochées des articles du dépôt par leur titre français) ; l'`url_key` vient de la ligne `UrlKey` du même registre.

**Le déploiement** : le fichier vit dans le dossier de l'application Argumentum, servi par 2sxc ; le préfixe est le même que celui des illustrations (`App.Folder.Url + "/images/…"`). Il doit être déployé **avec** l'application — geste de web2, hors de ce grain.

## 6. Le banc

[`tools/test_2865-p24-217-liens-articles-cartes.py`](../../tools/test_2865-p24-217-liens-articles-cartes.py) — quatre contrôles :

| Contrôle | Ce qu'il prouve |
|---|---|
| **A — la liste** | la liste du dépôt est celle que les sources donnent : le banc redérive les mentions **indépendamment** (son propre code, pas celui de l'outil) et compare ; chaque phrase citée est relue dans sa ligne |
| **B — les données** | le fichier TSV est la projection de la liste, et ses titres sont ceux du registre |
| **C — le code** | `ArticleCitations.cs` est **compilé** (C# 7.3) et **exécuté** par le harnais : 39 demandes (trois sophismes cités et la vertu citée, chacun dans les huit langues ; une fiche que personne ne cite ; les six homonymes de l'autre genre), un fichier absent à part, et les mutants du code |
| **D — la vue** | la vue garde la section seulement s'il y a des citations, elle demande la fiche par son genre et sa clé, et le libellé existe dans les huit langues |

**Résultat mesuré le 2027-01-02** (`python -I tools/test_2865-p24-217-liens-articles-cartes.py`, sortie intégrale dans le journal du job) :

```text
BATTERIE : 9 mutants joues, 9 tues, 0 non vus, 0 casses, 0 leves
VERDICT : VERT
CAS : 110
MESURES : articles 9 ; noeuds 1631 (sophismes 1408, vertus 223) ; noms portes par plusieurs noeuds 85 ; cles communes aux deux taxonomies 223
HOMONYMES : 6 fiche(s) citee(s) jouee(s) sous l'autre genre
banc des articles qui citent les fiches : VERT (19 citation(s) relues, 9 mutant(s) joue(s), 9 tue(s))
```

La table des mutants, **recopiée de la sortie de la campagne** :

```text
MUTANT | une citation porte la mauvaise ligne | tue | l'outil voit la mutation : il sort en rouge
MUTANT | une citation porte une phrase coupee | tue | l'outil voit la mutation : il sort en rouge
MUTANT | le fichier de donnees perd une citation | tue | l'outil voit la mutation : il sort en rouge
MUTANT | l'outil ne departage plus les noms ambigus | tue | l'outil voit la mutation : il sort en rouge
MUTANT | le code rend toujours le titre francais | tue | 28 demande(s) en ecart ; la fiche fallacy 1023 en en : le code rend 1 titre(s) ['Chaque sophisme à sa place\xa0: l’ontologie d’Argumentum et le format AIF'], attendu 1 titre(s) ['Every fallacy in its 
MUTANT | le code ne filtre plus sur la cle de la fiche | tue | 31 demande(s) en ecart ; la fiche fallacy 1023 en fr : le code rend 18 titre(s) ['Argumentum\xa0: du jeu de cartes au dépôt reproductible', 'Chaque sophisme à sa place\xa0: l’ontologie d’Argumentum et
MUTANT | le code ne filtre plus sur le genre de la fiche | tue | 6 demande(s) en ecart ; la fiche virtue 146 en fr : le code rend 1 titre(s) ['Au-delà de l’arbre\xa0: les liens transverses entre sophismes'], attendu 0 titre(s) []; la fiche virtue 150 en fr : le cod
MUTANT | la vue rend la section sans citation | tue | la vue ne garde la section que s'il y a des citations
MUTANT | la vue demande les citations de la fiche comme de celles d'un sophisme | tue | la vue ne demande pas les citations de la fiche par son genre et sa cle
```

Un mutant **cassé** — compilation en échec, ou une mutation dont l'ancre a bougé — n'est pas un mutant tué : la campagne compte les cassés à part et le verdict est rouge s'il en reste. Une ancre absente fait lever la mutation au lieu de laisser survivre un mutant vide ; trois contrôles de l'auto-test du banc portent ce point.

**Le défaut d'origine rejoué** — témoin joué sur l'arbre de travail : le filtre sur la clé seule remis dans `ArticleCitations.cs`, le banc lancé, puis l'arbre restauré par copie (sha256 du fichier identique avant et après). Le banc sort en rouge, code 1, et nomme les six fiches qui héritent :

```text
banc des articles qui citent les fiches : ROUGE (7 ecart(s))
  - la fiche virtue 146 en fr : le code rend 1 titre(s) ['Au-delà de l’arbre\xa0: les liens transverses entre sophismes'], attendu 0 titre(s) []
  - la fiche virtue 150 en fr : le code rend 1 titre(s) ['Au-delà de l’arbre\xa0: les liens transverses entre sophismes'], attendu 0 titre(s) []
  - la fiche virtue 176 en fr : le code rend 1 titre(s) ['Chaque sophisme à sa place\xa0: l’ontologie d’Argumentum et le format AIF'], attendu 0 titre(s) []
  - la fiche virtue 2 en fr : le code rend 1 titre(s) ['Argumentum\xa0: du jeu de cartes au dépôt reproductible'], attendu 0 titre(s) []
  - la fiche virtue 219 en fr : le code rend 1 titre(s) ['Chaque sophisme à sa place\xa0: l’ontologie d’Argumentum et le format AIF'], attendu 0 titre(s) []
  - la fiche fallacy 0 en fr : le code rend 1 titre(s) ['Des carnets de cours lisent le jeu\xa0: Argumentum dans CoursIA'], attendu 0 titre(s) []
  - la batterie de mutants n'est pas soldee : 0 non vus, 2 casse(s)
EXIT_BANC=1 RESTAURE=True ECARTS_HOMONYMES=True MUTANT_GENRE_CASSE=True
TEMOIN : VU (le banc est rouge sur le défaut, l'arbre est restauré)
```

**Le contrat 2457 a été rejoué** après la modification de la vue (`python -I tools/test_2457-p23-70-fallacy-detail.py`, exit 0) : « pages executees : 41 scenarios, 174 attendus ; 28 envois, 4 comptes ; corpus : 1631 fiches » et « OK : 10 regles textuelles, 38 mutants de texte, 26 mutants d'execution » ; son auto-test (`--self-test`, exit 0) : « self-test : 17 controles joues, 0 echecs ». La vue n'ajoute ni `href` ni `src`, donc l'ensemble `ALLOWED_TARGETS` du contrat reste respecté.

**Les deux blocs `run:` du job CI** (`p24-217-liens-articles-cartes`) ont été rejoués depuis le texte du YAML, sous Git Bash : les blocs réels sortent en 0 (« cas 110 (plancher 110) | mutants tues 9/9 » et « SELFTEST: 14/14 ») ; sept témoins cassent un plancher chacun et sortent en 1 (pas de verdict, batterie non soldée, plancher de cas, auto-test incomplet, journal vide, un mutant retiré, un mutant cassé) ; le témoin positif sort en 0.

## 7. Ce qui n'est **pas** vérifié

- **Le rendu par le vrai moteur du site** : la vue est lue et contrôlée par le banc, pas exécutée par 2sxc. Le rendu réel de la page d'une fiche a été mesuré par le vrai moteur dans [`2812-a01-26-page-sophisme-2026-12-31.md`](2812-a01-26-page-sophisme-2026-12-31.md) — **avant** cette section ; il faudra une page d'essai pour voir « Dans nos articles » dans les huit langues.
- **La pose du champ `CardKeys`** sur le site : elle n'est pas faite (geste de pose, § 4.3), et le rendu du côté article n'est pas fait (arbitrage à donner).
- **Les traductions du libellé** (« Dans nos articles ») et des titres d'articles sont relues par l'outil, pas par un locuteur natif.
- **Le lien vers l'article** : la section écrit les titres, avec `data-article` et `data-url-key` ; elle ne porte pas d'`href`. Le faire suppose de connaître l'adresse du détail d'une entité `News` — une valeur du site que cette lane ne détient pas.
- **La phrase** d'une citation est celle de la **version française** de l'article ; les sept autres versions de l'article ne sont pas relues (le dépôt ne les publie pas).

## 8. La suite

- P24-218 (#2865) : la page des scénarios, sur le modèle de la page des sophismes.
- L'arbitrage du § 4.3 (rendre le champ `CardKeys` dans la page de l'article : `SnippetInject`, ou modification de News5) revient à la coordination.
- Hors de ce grain, à proposer : une rangée dans la table des échecs silencieux de `CLAUDE.md` — « désigner une fiche par sa clé seule » —, puisque les clés des deux taxonomies se recouvrent (§ 5) et que rien ne signale le mélange.

*po-2024*
