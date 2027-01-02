# W2-126 — trois mini-applications de plus : Image Compare, Timeline, FAQ

**Lane** : web2 · **Grain** : W2-126 de #458 · **Issue** : #2865 (briques 7, 8 et 9) · **Date** : 2027-01-02, 15:02Z, corrigée le même jour (erratum, § 5)

La demande de #2865 : « **W2-126 (web2, dépôt seul, prêt) — trois mini-applications de plus.** Image Compare, Timeline et FAQ, prises à leur dernière version publiée, comme la galerie dans #2850. Aucune pose sans feu vert nommé d'ai-01. **Fini quand :** la PR montre que chaque fichier est celui de l'auteur, et dit pour chacune ce que la pose demandera. »

Cette fiche répond aux deux moitiés : **chaque fichier du portage est celui de l'auteur**, et **ce que la pose demandera** est écrit, application par application. La pose, elle, n'est pas faite : elle reste le geste d'ai-01.

## 1. Les trois versions publiées, mesurées au moment de la PR

Les trois dépôts de 2sic publient une version « 21.02 » de chaque application. La mesure est faite **en direct** sur l'API des versions, et non recopiée du relevé P24-207 (daté du 01/01) :

| Application | Dépôt | Balise | Publiée le | Fichiers amont |
|---|---|---|---|---:|
| Image Compare 2.21.2 | `2sic/app-image-compare` | `v02.21.02` | 2026-11-23T13:58:39Z | 47 (hors 4 images de démonstration) |
| Timeline 3.21.2 | `2sic/app-timeline` | `v03.21.02` | 2026-11-23T13:18:07Z | 53 (hors 3 images de démonstration) |
| FAQ 4.21.2 | `2sic/app-faq` | `v04.21.02` | 2026-11-23T13:41:29Z | 59 (hors 1 journal de génération) |

MESURÉ : `gh api repos/2sic/<dépôt>/releases --jq '[.[] | select(.draft==false and .prerelease==false)] | .[0] | "\(.tag_name) \(.published_at)"'`, les trois réponses ci-dessus. Le cache `tools/2815-p24-207-reponses/repos__2sic__app-*__releases.json` (relevé du 01/01T06:11Z) **concorde** : mêmes balises, mêmes ordres.

Les trois balises sont les **dernières** : aucune balise plus récente n'existe (mesuré sur les 12, 10 et 18 versions publiées de chaque dépôt).

## 2. D'où viennent nos applications installées

Nos trois applications sont des versions anciennes, antérieures à la construction vite et à l'« App Code » de 2sxc. Pour nommer leur amont exact, chaque balise candidate a été téléchargée et comparée à l'arbre installé **par sha256 de blob** : c'est la balise dont les fichiers communs sont le plus souvent identiques qui gagne.

| Application installée | Balise d'origine | Fichiers identiques | Fichiers de l'amont | Conclusion |
|---|---|---:|---:|---|
| `ImageCompare2` | `v02.00.01` | 14 / 16 | 17 | l'amont, plus 2 retouches |
| `Timeline3` | `v03.00.00` | 22 / 23 | 24 | l'amont, plus 1 retouche |
| `Faq4` | `v04.01.01` | 48 / 52 | 53 | l'amont, plus 4 retouches |

MESURÉ : les 12, 10 et 18 balises candidates ont été téléchargées (`codeload.github.com`) et comparées fichier par fichier ; le détail est dans `.tmp` de la lane, pas dans le dépôt. La balise voisine (`v02.00.00`, `v03.01.00`, `v04.01.00`) fait **moins** d'identiques : l'écart n'est pas un hasard de version, il porte sur le contenu.

Le fichier `.data/app.xml` de l'amont d'origine n'est **pas** versionné (le dépôt n'en compte aucun, MESURÉ par `git ls-files`) : il est exclu des manifestes, comme `.git` et `node_modules`.

## 3. Nos retouches locales, et leur verdict : sept, toutes à abandonner

| Application | Fichier retouché | Ce que la retouche est | Verdict | Pourquoi (mesuré) |
|---|---|---|---|---|
| Image Compare | `package.json` | `optimize-css-assets-webpack-plugin` `^5.0.4` → `^6.0.1` | **à abandonner** | la dépendance **n'existe plus** dans l'amont cible (qui construit avec vite) |
| Image Compare | `package-lock.json` | verrou régénéré (npm 7, `lockfileVersion` 3) | **à abandonner** | l'amont cible a regénéré son verrou : la chaîne locale n'est plus celle de la cible |
| Timeline | `package-lock.json` | verrou régénéré (npm 7, `lockfileVersion` 3) | **à abandonner** | idem |
| FAQ | `bs3/_FAQ.cshtml`, `bs4/_FAQ.cshtml`, `bs5/_FAQ.cshtml` | `ToSic.Sxc.Blocks` → `ToSic.Sxc.Services` | **à abandonner** | ces trois fichiers **n'existent plus** dans l'amont cible : les vues ont été réécrites |
| FAQ | `package-lock.json` | verrou régénéré (npm 7, `lockfileVersion` 3) | **à abandonner** | idem |

Les trois vues retouchées de la FAQ sont le cas le plus intéressant : notre correction visait l'espace de noms `IRenderService`, que 2sxc a renommé. **L'amont 4.21.2 n'emploie plus ni l'un ni l'autre** : mesuré, `ToSic.Sxc.Blocks` et `ToSic.Sxc.Services` apparaissent **0 fois** dans les trois arbres amont, et les vues FAQ 4.21.2 sont des vues Razor typées (`@inherits AppCode.Razor.AppRazor`, `Kit.Toolbar`, `As<ViewConfiguration>`) qui ne rendent plus par ce service. **Notre retouche n'a plus d'objet** : il n'y a rien à reporter.

Le verdict est **déduit**, pas écrit : l'outil compare la retouche à l'amont cible (la dépendance existe-t-elle encore ? le fichier existe-t-il encore ? la chaîne de construction a-t-elle changé ?) et en déduit « à abandonner » ou « à reporter ». La fiche dit « à abandonner » pour les sept ; l'outil refuse tout autre verdict.

## 4. Le portage : ce qu'il est, fichier par fichier

Trois arbres sont posés **à côté** des applications installées, qui ne sont pas touchées :

| Dossier | Fichiers | Octets | Plus gros blob | GUID de l'application |
|---|---:|---:|---:|---|
| `DNNPlatform/Portals/1/2sxc/ImageCompare2_2_21_2/` | 47 | 411 409 | 91 610 | `82dfdaa1-13a4-4c57-853a-1c26a26c23cd` |
| `DNNPlatform/Portals/1/2sxc/Timeline3_3_21_2/` | 53 | 409 713 | 98 996 | `faffd4a0-2106-4786-9c8d-d588f1a00364` |
| `DNNPlatform/Portals/1/2sxc/Faq4_4_21_2/` | 59 | 623 723 | 210 031 | `16518e43-2b0e-46c8-902b-88a23db9bcbc` |

MESURÉ : `git ls-tree -r -l HEAD` sur les trois dossiers. Aucun blob ne dépasse 2 Mio (le garde du dépôt).

**Chaque fichier est celui de l'auteur, à une ligne près.** L'unique écart est le `<App Guid="…">` de `App_Data/app.xml`, remis pour que les deux applications soient distinguables. L'outil le vérifie en **restituant** le GUID amont dans le portage et en comparant le résultat au sha256 du fichier amont : la différence est donc prouvée nulle, et non supposée.

**Pourquoi cette remise est nécessaire.** MESURÉ : le GUID amont est **le même** avant et après la montée — `6676ab99-…` pour Image Compare (`v02.00.01` et `v02.21.02`), `f7b4714c-…` pour Timeline (`v03.00.00` et `v03.21.02`), `468b2772-…` pour FAQ (`v04.01.01` et `v04.21.02`). 2sic n'a pas remis le GUID à la manière de sa v6 (« Reset the GUID so it has a new ID now - allowing side-by-side installation with older versions », readme de la galerie). Sans remise, l'administration verrait deux applications de même GUID : le « restaurer » de l'une chargerait les données de l'autre.

**Ce qui n'est pas versionné**, comme pour la galerie : les images de démonstration (`App_Data/SiteFiles/…`, 4 fichiers pour Image Compare, 3 pour Timeline) et le journal de génération de la FAQ (`AppCode/code-generator.log`, que le dépôt ignore par `*.log`). Les six manifestes d'amont portent la liste des exclusions.

**Les six manifestes** (`tools/2865-w2-126-amont-*.json`) portent, pour chaque fichier, son **sha256** et sa **taille**, plus le contenu du `package.json` (pour le verdict des dépendances) et le GUID amont. Ils sont la **témoin** du contenu amont : l'outil se rejoue **hors ligne**, sans réseau, sur les blobs versionnés.

## 5. Ce que la pose demandera, application par application

La pose n'est pas le geste de cette PR. Voici ce qu'elle exigera, mesuré sur les fichiers du paquet.

### Image Compare 2.21.2

- **Type de contenu** : `CompareImages`, avec les champs `LeftImage`, `RightImage`, `LabelLeft`, `LabelRight`, `ShowLabels`, `DescriptionText`, `Title` (MESURÉ : `AppCode/Data/CompareImages.Generated.cs`).
- **Vues** : `ImageCompare.cshtml` et `Assets.cshtml`, **à la racine** de l'application (pas de dossier `bs5`).
- **Réglages de l'application** : `Title`, `MsgImageSettings`. Ressources : aucune.
- **Donnée** : deux images par item (avant / après) ; sans image, la brique n'a rien à montrer.

### Timeline 3.21.2

- **Type de contenu** : `Timeline`, avec les champs `Date`, `Icon`, `Image`, `Text`, `Title` (MESURÉ : `AppCode/Data/Timeline.Generated.cs`).
- **Vues** : `bs5/Timeline.cshtml`, `bs5/IconAndImage.cshtml`, `bs5/Assets.cshtml`.
- **Feuille de thème** : `bs5/theme/theme.css` n'est incluse que **si** `Kit.Css.Is("bs5")` (cité dans `bs5/Assets.cshtml`) : sur une page qui n'est pas en Bootstrap 5, la frise perd sa feuille de thème. Le site l'est (ci-dessous) : cas normal.
- **Réglages et ressources** : aucun réglage, aucune ressource.

### FAQ 4.21.2

- **Types de contenu** : `Question` (`Question`, `Answer`, `AnswerInnerContent`, `Icon`, `InitiallyExpanded`, `InternalTitle`, `Priority`) et `Category` (`Key`, `Name`) (MESURÉ : `AppCode/Data/Question.Generated.cs` et `Category.Generated.cs`).
- **Vues** : `bs5/FAQ.cshtml` et `shared/Assets.cshtml`.
- **Réglages** : `UseCategories`, `GoogleRichSearchResults`. Ressources : `LabelShowAll`, `GroupAdmin`, `MessageNotInitialized`, `MessageNoResultsForCategory`.
- **Donnée** : une question par item, et une catégorie si `UseCategories` est actif.

### Bootstrap 5 : ce que les applications demandent, ce que le site sert

Les trois applications publiées en « 21.02 » ont **supprimé** le support de Bootstrap 3 et 4, et le disent :

| Application | Ce que dit son readme (cité) |
|---|---|
| Image Compare 2.21.2 | « Removed Bootstrap 4 support; the app is now Bootstrap 5 only » — « For Bootstrap 4, use v02.21.01 » |
| Timeline 3.21.2 | « Removed Bootstrap 3 and Bootstrap 4 support; the app is now Bootstrap 5 only » — « For Bootstrap 3 or Bootstrap 4, use v03.21.01 » |
| FAQ 4.21.2 | « Removed Bootstrap 3 and Bootstrap 4 support; the app is now Bootstrap 5 only » — « For Bootstrap 3 or Bootstrap 4, use v04.21.01 » |

MESURÉ dans nos trois portages : seule la **FAQ** dépend de l'API Bootstrap 5 — sa vue porte `data-bs-toggle`, `data-bs-target` et les classes `accordion-item`, `accordion-button`, `accordion-header`, `accordion-collapse` (Bootstrap 4 attend `data-toggle` et `card`) : **sur une page Bootstrap 4, l'accordéon de la FAQ ne s'ouvrirait pas**. Timeline y perdrait sa feuille de thème (le `if (Kit.Css.Is("bs5"))` ci-dessus). Image Compare garde son propre CSS et son JS (beer-slider), mais l'amont déclare lui-même Bootstrap 4 non supporté. Les trois `Assets.cshtml` demandent en outre la fonctionnalité `Bootstrap5` de 2sxc quand le thème est inconnu : `@Kit.Page.Activate(condition: Kit.Css.IsUnknown, features: "Bootstrap5")` (cité).

**Le site est déjà en Bootstrap 5 : les versions « 21.02 » sont dans leur cas normal, il n'y a rien à migrer.** Mesuré deux fois le 02/01 :

- **de l'extérieur, par ai-01** (RAPPORTÉ : son commentaire du 02/01 sur #2875, mesure de 12:48Z à 12:50Z) : la page d'accueil charge `/Portals/_default/skins/2shinebs5/dist/lib/bootstrap.bundle.min.js`, dont l'en-tête dit « Bootstrap v5.2.0 » ; sur les 18 adresses françaises du plan du site, les 14 qui répondent en 200 ont toutes ce thème, et les 4 autres (`/Activity-Feed…`) répondent 404, avec le thème par défaut de DNN ;
- **sur l'arbre servi, par web2** (le site de production, en lecture seule) : `Portals/_default/Skins/2shineBS5/koi.json` déclare `"cssFramework": "bs5"` — c'est ce que 2sxc lit pour répondre à `Kit.Css.Is("bs5")` —, l'en-tête de `dist/lib/bootstrap.bundle.min.js` dit « Bootstrap v5.2.0 », et le `koi.json` du dépôt est identique ; la page d'accueil, relue depuis cette machine (statut 200), charge ce bundle et porte 5 occurrences de `data-bs-`, 0 de `data-toggle=`.

**Erratum.** La version de 12:43Z de cette fiche écrivait que le thème du portail est `Bootstrap4` (« MESURÉ »), et en faisait la réserve la plus lourde de la pose. La mesure portait sur un dossier du dépôt, pas sur le site : `DNNPlatform/Portals/1/Themes/Bootstrap4` tient 4 fichiers, tous des gabarits de la boutique — `Checkout_pageinject.cshtml`, `FullCart_pageinject.cshtml`, `Payment_pageinject.cshtml`, `ProductDisplayDetail.cshtml` (MESURÉ : `git ls-tree -r --name-only origin/master`). Le thème des pages est `Portals/_default/Skins/2shineBS5`. Ce qui reste à voir est le rendu, à la pose : l'accordéon de la FAQ et la feuille de thème de la frise.

### Les autres gestes que la pose exigera

1. **Le nom du dossier** : `ImageCompare2_2_21_2`, `Timeline3_3_21_2`, `Faq4_4_21_2` sont des **propositions** (même convention que `Gallery7_7_21_2`) : le nom final est celui que 2sxc donne à l'installation, et il appartient à ai-01.
2. **Le chemin des vues** : les vues ont été renommées et déplacées (la FAQ passe de `bs3|bs4|bs5/_FAQ.cshtml` à `bs5/FAQ.cshtml` ; Timeline gagne `bs5/IconAndImage.cshtml`). Un module réglé sur l'ancien chemin ne rend plus rien, et **ce réglage vit dans la base servie, pas dans le dépôt** : il est à relever avant la pose.
3. **Le schéma des contenus** : `ModuleVersion` passe à `22.01.00`, `MinimumRequiredVersion` reste `07.04.02` (MESURÉ dans les trois `app.xml`). Notre site est en DNN 10.4.1 et 2sxc 22.01 (RAPPORTÉ : `docs/dnn/README.md`), donc la cible nous convient.
4. **Les images de démonstration** ne sont pas dans le dépôt : une brique sans contenu n'affiche rien, et l'installation n'apportera pas d'exemples.

## 6. Ce que la fiche ne dit pas

- **La base servie n'est pas lue ici.** Les réglages des modules, l'état des items, et la liste des pages qui affichent ces briques sont **rapportés** de W2-116 (`docs/dnn/2812-w2-116-mini-applications-2sxc-22-2026-12-30.md`, mesuré le 30/12) : les modules de type « App » relevés alors ne nommaient pas ces trois applications. Ce que la fiche dit de l'affichage vient de là, pas d'une mesure de ce cycle.
- **Aucun rendu.** La compilation des vues de l'amont contre notre pile a été mesurée par W2-116 ; elle n'est pas rejouée ici, et le portage **n'est ni installé, ni testé, ni activé**.
- **Le GUID de l'application installée** n'est pas lisible hors ligne (nos applications installées n'ont pas de `app.xml` dans le dépôt : leur identifiant vit dans la base). Ce que la fiche donne est le GUID **amont** du tag d'origine, qui est très probablement celui de l'installée, mais ce n'est pas vérifié.
- **Le câblage CI du banc est fait, par ai-01.** La lane web2 ne peut pas pousser un fichier de `.github/workflows/` (mesuré le 02/01 : le compte `MyIA-Web1` n'a que la portée `pull` sur le dépôt, et le jeton de `jsboige` n'a pas la portée `workflow`). Le commit `df555635` d'ai-01, poussé sur la branche de cette PR, pose le job par l'outil d'insertion, qui lui donne son slot (`a9`, déduit du sha256 de la clé) :

  ```bash
  python -I tools/458-p24-97-insert.py ci-job .github/workflows/python-tools-tests.yml \
      --name p2865-w2-126-portage \
      --title "Portage des trois mini-applications 2sxc (#2865, W2-126)" \
      --run "python -I -X utf8 tools/test_2865-w2-126-portage.py" \
      --comment "10 cas, std-lib seule, hors ligne : le banc joue un depot de synthese versionne dans un depot git jetable, l outil y lit les blobs comme en CI ; aucun reseau, aucune ecriture dans le depot." \
      --comment "La campagne de mutants (--mutants) reste un geste a la main : 9 mutants, chacun nomme par le cas qui le tue."
  ```

  et retire l'exemption `tools/test_2865-w2-126-portage.py` de `EXEMPTIONS`, dans `tools/test_458-p24-178-verdicts.py`. Rien d'autre : l'outil `tools/2865-w2-126-portage.py` n'est pas cité dans l'item `run:` (seul le banc l'est), il n'entre donc pas dans `SCRIPTS_HORS_TEST`.

  Rejoué par web2 sur `df555635`, le 02/01 : `tools/458-p24-97-insert.py check` VERT ; 87 → 88 jobs, le job écrit devant l'ancre `# --- slots a8-ab ---`, aucune inversion d'ordre de slot nouvelle ; garde des verdicts 47 joués, 47 OK (89 bancs joués, 1 exempté) ; banc 10 sur 10, mutants 9 sur 9 ; GitHub a joué le job sur cette tête (`Portage des trois mini-applications 2sxc (#2865, W2-126)` : succès à 12:54:31Z ; 93 contrôles au rollup de la PR, tous en succès). **Contre-preuve du branchement** : la ligne `run:` du job retirée de la copie de travail du workflow, puis le fichier restauré **par copie** (jamais par `git checkout --`), la garde **rougit** et nomme le banc — « 1 test_\*.py suivi(s) par git qu'AUCUN workflow ne joue » (47 joués, 45 OK, 2 rouges).

## 7. Reproduire

```bash
# le verdict, en Markdown ou en JSON
python -I -X utf8 tools/2865-w2-126-portage.py
python -I -X utf8 tools/2865-w2-126-portage.py --format json
python -I -X utf8 tools/2865-w2-126-portage.py --app faq

# le contrat de l'outil
python -I -X utf8 tools/test_2865-w2-126-portage.py

# la campagne de mutants (geste à la main)
python -I -X utf8 tools/test_2865-w2-126-portage.py --mutants

# le job de CI du banc, et la garde qui l'exige
python -I -X utf8 tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml
python -I -X utf8 tools/test_458-p24-178-verdicts.py
```

L'outil se lit sur l'arbre **versionné** : il compare `HEAD` aux manifestes. Sortie **0** quand toutes les invariantes tiennent, **1** sinon (toutes les fautes sont nommées, pas seulement la première), **2** pour un manifeste illisible.

## 8. Le banc

**10 cas**, std-lib seule, hors ligne, aucun artefact, aucun réseau. Le banc joue un dépôt de synthèse (une application installée, un portage, deux manifestes) versionné dans un dépôt git jetable : l'outil y lit les blobs, comme en CI.

Ce qui est épinglé : le dépôt sain est vert ; un fichier du portage **manquant**, **en trop** ou **modifié** est nommé ; un portage qui garde le GUID amont est refusé ; un `app.xml` qui diffère par autre chose que le GUID est refusé ; une retouche qui n'est pas celles annoncées est refusée ; un manifeste illisible est une anomalie (2) ; une dépendance qui existe encore dans la cible donne le verdict « à reporter », et la fiche le refuse ; **deux fautes sont nommées toutes les deux**.

La campagne de mutants désactive une règle à la fois, sur une copie en mémoire de l'outil (le fichier du dépôt n'est jamais écrit) : **9 mutants joués, 9 tués, 0 survivant**, chacun nommant le cas qui le tue.

| Mutant | Tué par |
|---|---|
| le sha256 des fichiers n'est pas comparé | le dépôt sain (les retouches ne sont plus vues) |
| les fichiers manquants ne sont pas vus | le cas « fichier manquant » |
| les fichiers en trop ne sont pas vus | le cas « fichier en trop » |
| le GUID amont passe | le cas « même GUID » |
| la restauration du GUID n'est pas vérifiée | le cas « app.xml modifié » |
| la liste des retouches annoncées n'est pas vérifiée | le cas « retouche en plus » |
| le verdict n'est pas vérifié | le cas « dépendance vivante » |
| seule la première faute est nommée | le cas « deux fautes » |
| le portage n'est pas comparé au manifeste cible | le cas « fichier modifié » |

## 9. Suite

- **po-2024** : la contre-revue complète de cette fiche et de l'outil, sur la tête qui porte les corrections du 02/01 (arbitrage d'ai-01 sur #2875).
- **ai-01** : la pose (installer à côté, sous le nom que 2sxc donne, avec le GUID de cette PR) et le relevé du réglage des modules. Le thème n'est plus une décision : le site est en Bootstrap 5 (§ 5).
- **A01-34** (la galerie) et **A01-33** (la correction dans la carte) : sans changement ; les briques 7, 8 et 9 ne s'ajoutent qu'après la pose.

Refs #2865 · Refs #2815 · Refs #458

*web2*
