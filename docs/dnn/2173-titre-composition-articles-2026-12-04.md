# #2173 — composition du `<title>` des pages d'article (P23-64)

Date : 04/12/2026 · lane : po-2023 · issue : #2173 · grain du pool #458 : P23-64

## 1. Le symptôme mesuré

Sur la production (lecture seule, 04/12/2026) :

| Page | `<title>` servi |
|---|---|
| `/actus` (liste) | `Actus \| Argumentum` |
| `/actus/details/argumentum-du-jeu-de-cartes-au-depot-reproductible` | `03/11/2026 - Argumentum : du jeu de cartes au dépôt reproductibleActus \| Argumentum` |
| `/actus/details/…` (article de 2023) | `28/02/2023 - On peut commander le jeu de cartes sur ce siteActus \| Argumentum` |

Le nom de l'onglet (`Actus`) est **collé** au titre de l'article : il manque le
séparateur. La liste, elle, est correcte.

Commande de reproduction (lecture seule, hors dépôt) :

    python .tmp/p2364-titre.py     # dans le worktree de la lane

## 2. Qui compose le titre

Deux acteurs, dans cet ordre :

1. **Le skin** — `DNNPlatform/Portals/_default/Skins/2shineBS5/controls/optimize-page-title.ascx`
   (ligne 18) écrit `Page.Title` à partir des fil d'Ariane :
   `String.Join(" | ", …BreadCrumbs…) + separator + PortalName`, soit `Actus | Argumentum`.
   Le séparateur du skin est donc `" | "` (ligne 13).
2. **Le module 2sxc** — `DNNPlatform/Portals/1/2sxc/News5/bs5/_Details.cshtml` (ligne 46) :
   `page.SetTitle(helpers.DateShortGregorian(article.Date) + " - " + article.Title);`

`IPageService.SetTitle(valeur)` **précède** la valeur au titre déjà composé par le skin :
le titre final est `valeur + "Actus | Argumentum"`. C'est la sémantique que les autres
apps 2sxc du dépôt appliquent, et le commentaire y est explicite :

- `DNNPlatform/Portals/1/2sxc/Gallery7/bs5/_Album.cshtml:43` — `page.SetTitle(album.Title + " | "); // will prepend to the existing title`
- `DNNPlatform/Portals/1/2sxc/Glossary3/bs5/_Glossary.PartTermDetails.cshtml:21` — `Kit.Page.SetTitle(fullTermTitle + " | ");  // will prepend to the existing title`

News5 ne passait pas la chaîne terminée par `" | "` : d'où le collage. Le thème servi est
**bs5** (mesure sur la page de production : `bs5` 12 occurrences, `bs4` 0, `data-bs-toggle`
présent, `app-news5` 11), mais **bs3 et bs4 de la même application** portent la même
ligne : elles sont corrigées avec lui.

## 3. Le correctif

Une ligne par vue de détail de l'application News5 :

    page.SetTitle(helpers.DateShortGregorian(article.Date) + " - " + article.Title + " | ");

Titre compose attendu après depot : `03/11/2026 - Argumentum : du jeu de cartes au dépôt
reproductible | Actus | Argumentum`.

## 4. Le contrat

`tools/test_2173-titre-page-articles.py` — std-lib, hors ligne, 3 règles, 3 mutants.

| Règle | Ce qu'elle épingle | Mutant |
|---|---|---|
| `appel` | la vue appelle `page.SetTitle(...)` une fois, expression non vide | l'appel est retiré |
| `date` | le titre commence par la date gregorienne courte, puis `" - "` | la date est retirée |
| `jonction` | au point de jonction module/skin, un `" | "` est présent | le `" \| "` final est retiré |

La règle `jonction` **évalue** l'expression passée à `SetTitle` (et ne la relit pas) :
elle recompose le titre final avec le titre du skin, puis regarde la jonction. Sur la vue
d'origine (`origin/master`), le contrat est **rouge** et recompose exactement le titre
mesuré en production :

    ECHEC jonction [orig-bs5.cshtml] : l'onglet colle le titre de l'article : pas de
    separateur a la jonction (titre compose : '03/11/2026 - Argumentum : du jeu de
    cartes au depot reproductibleActus | Argumentum')

`--self-test` : chaque règle aveuglée doit laisser son mutant survivre **avec** le code 1
(banc de mutants), le contrôle sain doit sortir 0, et le processus lui-même doit sortir 1
sur une vue cassée (sous-processus). 6 contrôles joués, 0 échec.

Câblé dans `.github/workflows/python-tools-tests.yml` (job `page-title-articles-contract`),
avec l'étape de contrôle inverse.

## 5. Ce qui n'est PAS vérifié ici

- Le dépôt en production (web2) et le contrôle au navigateur (ai-01) : le titre composé
  réel après déploiement n'a pas été mesuré — la correction est déduite de la sémantique
  de `SetTitle`, lue dans les autres apps du dépôt.
- La compilation Razor des vues modifiées : hors ligne, elle n'est pas faite ici.
- Le rendu de la balise `<title>` pour les autres applications 2sxc (Blog5, EventsAndCourses6,
  Gallery7, Glossary3) : elles portent déjà le séparateur, le contrat ne les couvre pas.
