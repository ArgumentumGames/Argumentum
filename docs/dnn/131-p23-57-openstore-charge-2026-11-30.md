# #131 / #1188 — la charge de maintenance d'OpenStore, chiffrée (30/11/2026)

**Mesures en lecture seule** sur l'arbre du dépôt · lane **po-2023** · grain **P23-57** du bilan P23-54 de #131 (commentaire [`c.7266300343`](https://github.com/ArgumentumGames/Argumentum/issues/131#issuecomment-7266300343)).

## 0. Ce que la case demandait, et ce qu'elle demandait en fait

La case de #131 dit « OpenStore sur DNN 10 ». Cette question n'est plus portée par #131 : #1188 la reprend nommément — « **Trancher l'outil de la boutique : garder, mettre à jour ou passer à Stripe** (question déplacée depuis #131, décision de coordination du 13/11) ». Le numéro de la mise à jour, **4.2.4**, est celui que nommait le commentaire de #131 du 19/10.

Ce qui manquait pour trancher n'était pas un avis : c'était **le poids de ce qu'il faudrait porter** si l'existant est gardé. Ce document le chiffre. Il ne tranche rien.

## 1. Le périmètre mesuré

Cinq dossiers sous `DNNPlatform/DesktopModules/NBright`, comptés fichier par fichier et ligne par ligne :

| Paquet | Version déclarée | Fichiers | Lignes |
|---|---|---|---|
| **OpenStore** (`NBrightBuy`, le module principal) | **4.1.11** | 671 | **197 611** |
| NBrightData | 8.7.2 (nommée `NBrightTemplateSys` dans son manifeste) | 20 | 2 438 |
| OS_Chronopost2 | 1.0.0 | 12 | 1 071 |
| OS_Reports | **aucune — pas de paquet** | 12 | 838 |
| OS_Stripe | 1.0.0 | 11 | 917 |
| **Total** | | **726** | **202 875** |

⚠️ **Piège d'instrument, corrigé ici** : les manifestes des deux packs portent `version="5.0"` sur la balise `dotnetnuke` — c'est la **version du format de manifeste**, pas celle du paquet. La version du paquet est sur la balise `package` : **1.0.0** pour les deux. Une lecture rapide donne « 5.0 » et se trompe d'objet.

Répartition du module principal, par nature : **JavaScript 112 199 lignes** (247 fichiers), **traductions `.resx` 40 482** (142), **CSS 24 852** (37), **vues Razor 14 651** (188), **SQL 3 625** (10), manifeste 1 131, `.ascx` 149 (43 fichiers).

## 2. Ce que l'arbre peut reconstruire — et ce qu'il ne peut pas

**Le schéma : oui, et exactement.** Neuf scripts de mise à jour pour OpenStore (`04.00.00` → `04.01.06`, 158 173 o) et trois pour NBrightData (`03.02.00` → `08.07.02`, 37 121 o). La **parité manifeste ↔ fichiers est exacte dans les deux sens** : 9 déclarés / 9 présents, 3 / 3, **zéro déclaré sans fichier, zéro fichier non déclaré**. La version de module que déclare le manifeste est **4.1.11**, celle que sert la production (mesurée le 30/11 sur la fiche produit). ⇒ une reconstruction du schéma depuis le dépôt atteint l'état de production, sans trou de version.

**Les binaires : non.** Le module principal ne porte **aucun `.cs`** et **aucun `.dll` versionné**. Ses 43 `.ascx` ne totalisent que **149 lignes** — de simples coquilles — et ses 188 vues Razor portent **14 651 lignes de gabarit**, donc du balisage, pas de code : tout le code est compilé dans le paquet. Le seul source .NET porté par la famille est celui de NBrightData (**2 fichiers `.cs`, 567 lignes**). ⇒ **une montée de version est un import de paquet, jamais un correctif de source** ; le projet ne peut ni corriger ni recompiler le module, et toute correction passe par l'éditeur.

**Un des trois packs n'est pas un paquet.** OS_Reports n'a **pas de `.dnn`** : 8 vues Razor et 1 fichier JS, c'est un **dépôt de dossier**, sans chemin d'installation. Sur une montée majeure, il n'existe aucun mécanisme qui le réinstalle.

## 2bis. Les liaisons déclarées — des planchers, jamais un plafond

| Paquet | Dépendance déclarée |
|---|---|
| OpenStore 4.1.11 | `CoreVersion` **≥ 08.00.04** |
| OS_Stripe 1.0.0 | `CoreVersion` **≥ 08.00.04** + `managedPackage` **OS_ProductView ≥ 4.0.0** |
| OS_Chronopost2 1.0.0 | **aucune** |
| NBrightData 8.7.2 | **aucune** |

⚠️ **Ce que cela veut dire pour une montée** : tous les planchers sont satisfaits par DNN 10.4.1 (08.00.04 est bien en dessous) et **aucun paquet ne déclare de plafond de compatibilité**. Un import sur 10.4.1 **passerait donc sans garde** : rien dans l'arbre ne dit que le module a été éprouvé contre cette version. C'est un risque qui ne se lit ni dans un test, ni dans un manifeste — seulement dans l'absence de plafond.

Deux effets de bord des liaisons : **OS_Stripe ne peut pas être importé avant la version 4.0.0 d'`OS_ProductView`** (plancher déclaré), et **OS_Chronopost2 ne déclare rien** — il s'installerait sur n'importe quoi, y compris ce sur quoi il ne fonctionne pas.

## 3. L'accroche aux API DNN — ce qui décidera du coût réel d'une montée

Fichiers portant l'API, comptés sur `.cshtml` + `.ascx` + `.cs` de la famille :

| API | Fichiers |
|---|---|
| `DotNetNuke.Entities.Users` | **76** |
| `System.Web.UI` | 23 |
| `Globals.NavigateURL` | 7 |
| `DotNetNuke.Common.Utilities` | 2 |
| `DataProvider.Instance` | **0** |
| `ModuleController.Instance` | **0** |

⚠️ **Ce que ce tableau ne dit pas** : il ne dit pas si ces API changent en DNN 10.4.1 — ce point n'est **pas** mesuré ici. Ce qui est mesuré : **76 fichiers** touchent l'API utilisateurs, et c'est là que se concentre le risque d'une montée. Les deux zéros sont une bonne nouvelle mesurée : **aucune vue n'accède à la base par `DataProvider.Instance`** — le SQL vit dans les 12 scripts, pas dans les gabarits.

## 4. Ce que cela pèse dans l'arbitrage de #1188

| Option | Ce que la mesure en dit |
|---|---|
| **Garder l'existant** | 202 875 lignes tierces à porter, dont 112 199 de JavaScript ; 12 scripts de schéma en parité exacte ; **aucun source** ⇒ toute correction dépend de l'éditeur |
| **Monter en 4.2.4** | un import de paquet + les 12 scripts ; le risque se lit au §3 (76 fichiers sur l'API utilisateurs) et dans le fait que la **production** sert déjà une 4.1.11 fonctionnelle — mais **l'import n'a pas été essayé**, et ce document ne prétend pas le contraire. ⚠️ Le §2bis ajoute un point qui compte pour cette option : **aucun paquet ne déclare de plafond de compatibilité**, donc l'import ne serait arrêté par aucune garde si le module est incompatible |
| **Stripe natif** | hors de ce document (scoping #445) ; il ne supprime pas le pack Chronopost |

## 5. L'instrument — rejouable en une commande

`tools/131-p23-57-openstore-charge.py` (bibliothèque standard, **lecture seule**, aucun accès base ni site) :

- `--self-test` — **hors arbre** : construit un paquet synthétique, éprouve les trois mesures et leurs **mutants** (un script retiré du disque doit ressortir « déclaré sans fichier » ; le marqueur d'API retiré d'un fichier doit rendre 0). 10 assertions, vertes le 30/11.
- sans option — rejoue le **census**, la **parité manifeste ↔ scripts** et le **census d'API** sur l'arbre, et reproduit chaque chiffre de ce document.

## 6. Ce que ce document ne fait pas

- ⛔ **Aucune écriture** : ni production, ni préproduction, ni base, ni arbre. Aucun import de paquet, aucun script exécuté.
- ⛔ Il **ne rend pas de verdict** d'arbitrage : il donne le chiffre qui manquait.
- Il ne mesure pas la **qualité** du module (couverture, correctifs amont), ni son **état de sécurité** des dépendances JavaScript — 112 199 lignes de JS tierces n'ont pas été auditées ici, et le tableau de bord Dependabot ne les voit pas.

**Related** : [`2398-compilation-glossary3-2026-11-28.md`](2398-compilation-glossary3-2026-11-28.md) (le précédent de la montée 2sxc 22 / DNN 10.4.1) · [`2026-10-31-montee-dnn1041-2sxc2201-plan.md`](2026-10-31-montee-dnn1041-2sxc2201-plan.md) · [`445-eshop-stripe-scoping.md`](445-eshop-stripe-scoping.md)
