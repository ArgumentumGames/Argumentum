# #131 — les applications 2sxc **réellement servies** : l'état par application (30/11/2026)

**Mesures en lecture seule** sur l'arbre du dépôt et sur les pages publiques · lane **po-2023** · grain **P23-58** du bilan P23-54 de #131 (commentaire [`c.7266300343`](https://github.com/ArgumentumGames/Argumentum/issues/131#issuecomment-7266300343)).

Ce document est le **compte rendu de la revue** que la case « Review and update 2sxc content apps » de #131 demande. Il ne fait qu'une chose : dire **quelles** applications sont en service, **sous quelle API** elles tournent, et **ce que la migration coûterait** — application par application.

## 0. Le périmètre réel est plus petit que l'appartenance

L'arbre contient **26 applications** sous `DNNPlatform/Portals/1/2sxc`. Le site n'en sert pas 26. Critère de service retenu, mesuré sur les pages publiques le 30/11 : **les assets ou les vues de l'application figurent dans le HTML servi**.

**Critère et ses limites** : une application dont les vues sont rendues par un module (Glossary3, appelé par `/Amis`) n'apparaît pas dans le HTML sous forme de feuille de style ; elle est **en service par un autre chemin**. C'est pourquoi la table distingue « assets statiques servis » et « vues rendues ».

## 1. L'état par application

| Application | Assets statiques servis | Vues rendues | Vues `.cshtml` | API (`@inherits`) | Répertoires |
|---|---|---|---|---|---|
| **Argumentum** | — (le site ne charge pas de feuille de l'app) | **oui** — les 4 vues sont les pages du site (explorateur de sophismes, règles, album, liste) | 4 | **Razor14 ×4** | `dist`, `src` |
| **Accordion4** | **oui** (`bs5/dist/styles.min.css`) | non | 9 | Razor12 ×9 | `bs3`, `bs4`, `bs5`, `src` |
| **Content** | **oui** (`bs5/dist/styles.min.css`) | non | 76 | Razor12 ×67 · **Razor14 ×7** · sans héritage ×2 | `bs3`, `bs4`, `bs5`, `src` |
| **MobiusForms5** | **oui** (`live/dist/styles.min.css`) | non | 24 | Razor12 ×24 | `live`, `src`, `staging` |
| **News5** | **oui** (`bs5/dist/styles.min.css`) | non | 24 | Razor12 ×19 · **Razor14 ×5** | `bs3`, `bs4`, `bs5`, `shared`, `src` |
| **Glossary3** | non (ses feuilles ne sont pas dans le HTML servi) | **oui** — module de `/Amis` | 12 | **Razor14 ×12** | `bs3`, `bs4`, `bs5`, `src` |
| les 20 autres | non | non | — | **Razor12** (22 applications entièrement en Razor12, sur 26) | — |

**Le compte global** : sur les **255** vues `.cshtml` des 26 applications de l'arbre, **0** n'hérite du composant obsolète `ToSic.Sxc.Dnn.RazorComponent` ; **225 vues sont en Razor12**, **28 en Razor14** (Argumentum ×4, Glossary3 ×12, Content ×7, News5 ×5) et **2 sans `@inherits`** (toutes deux dans Content). **24 applications** ont au moins une vue Razor12 ; **22** y sont **entièrement**. Seules **4 applications** comptent au moins une vue Razor14 : Argumentum, Glossary3, Content, News5.

## 2. Le point de migration — et le précédent qui le chiffre

**Razor12** = l'API 2sxc pour .NET 6/8 ; **Razor14** = l'API pour .NET 9, la cible de la montée DNN 10.4.1 / 2sxc 22.01 (plan du 31/10). Les quatre applications servies hors Argumentum sont **encore en Razor12** : 9 + 67 + 24 + 19 = **119 vues**.

**Ce n'est pas une question de goût, et le précédent est déjà payé** : [#2398](https://github.com/ArgumentumGames/Argumentum/issues/2398) (CLOSED) est deux vues Razor12 compilées par le compilateur C# 5 intégré, mis face à l'API 2sxc 22, qui **échouent** — `CS0570` sur les vues partielles, `TypeLoadException` sur la vue principale — parce que deux interfaces publiques de 2sxc 22 portent un accesseur `internal`. Le remède a été la **bascule en Razor14** (Glossary3 est aujourd'hui à 12 vues Razor14), pas une correction de style. Le détail des deux signatures est dans [`2398-compilation-glossary3-2026-11-28.md`](2398-compilation-glossary3-2026-11-28.md).

⇒ Les 119 vues Razor12 des quatre applications servies sont **la même famille de surface** que celle qui a déjà cassé en production, et elles n'ont pas été revues depuis la montée 2sxc 22 / DNN 10.4.1.

**Ce qui est mesuré** : le compte de vues par application et par API, le fait que le site les rend (les pages qui les chargent répondent en **200 dans les 8 langues**, avec l'attribut `lang` et l'orientation corrects), le précédent #2398, et l'absence d'héritage obsolète dans l'arbre.

**Ce qui est supposé** : qu'une bascule en Razor14 serait sans obstacle pour chacune de ces applications. **C'est précisément ce que la revue doit établir, application par application** — par une compilation à blanc, pas par une affirmation.

## 3. Cohérence avec la peau servie

La production sert la peau **2shineBS5** et les applications 2sxc servies chargent leur **`bs5`** : le couple peau / feuilles de style est cohérent (mesuré le 30/11). Accordion4 est par ailleurs l'objet du contrat Node du bundle BS5 (#2317), éprouvé par un job dédié du workflow `python-tools-tests.yml`.

## 4. Ce que la revue doit produire, application par application

Pour chacune des **quatre** applications servies hors Argumentum :

1. la **liste nominative** des vues Razor12, et ce qu'une bascule en Razor14 toucherait ;
2. un **contrôle de compilation à blanc** (compilation sans écriture en service) ;
3. le **point de non-retour**, si la bascule en a un ;
4. le **compte rendu** publié sur l'issue, avec la mesure.

## 5. Ce que ce document ne fait pas

- ⛔ **Aucune écriture** : ni en production, ni en préproduction, ni en base, ni dans l'arbre.
- ⛔ Il **ne réconcilie pas** les 20 applications non servies : elles ne sont pas dans le site, les revoir serait du travail sans effet.
- ⛔ Il **ne décide pas** de la bascule : le rapport fournit les faits, la décision appartient à l'arbitrage.
- Il ne dit rien de la **contenance** des feuilles `bs3`/`bs4` livrées en plus de `bs5` : c'est une autre question, et elle n'a pas été mesurée ici.

**Related** : [`2026-10-31-montee-dnn1041-2sxc2201-plan.md`](2026-10-31-montee-dnn1041-2sxc2201-plan.md) · [`2398-compilation-glossary3-2026-11-28.md`](2398-compilation-glossary3-2026-11-28.md) · [`136-gabarits-2sxc-2026-11-16.md`](136-gabarits-2sxc-2026-11-16.md)
