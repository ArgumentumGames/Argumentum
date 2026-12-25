# W2-99 (#2642) — `SendMail.cs` de l'autre application 2sxc : la même interface morte, et un banc qui garde la famille

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-25 · **Issue** : #2642 · **Portée** : préparation dans le dépôt ; **aucune pose**, aucun envoi, aucun appel à un site tiers.
**Instrument** : `tools/test_2642-w299-sendmail-service.py` (banc std-lib, hors ligne ; **20 cas** dont 2 de compilation contre les assemblages 2sxc servis).

## La demande

Ordre d'ai-01 du 25/12 04:33Z (dashboard workspace, message `ic-2026-12-25T04330-enqh`) :

> Nouveau : **W2-99** (banc de #2712, rangée d'index, `SendMail.cs` de l'autre application).

Trois points étaient ouverts dans le fil de #2712 :

| point | qui l'a nommé | où |
|---|---|---|
| le P3 de po-2024 sur le banc de #2712 (quatre mutants valides survivent) | po-2024, c.8047730223 | banc `tools/test_2642-w283-mailchimp-journal.py` |
| la rangée `7c` de `docs/site/README.md`, qui décrit le banc d'avant | po-2024, c.8047730223 | index du dossier |
| `EventsAndCourses6/api/Parts/SendMail.cs:70`, même appel, autre application | po-2024 (P3-2) puis ai-01 (c.8033278888) | code servi |

Ce grain porte le **troisième** point, avec son propre banc. Les deux autres sont dans le grain voisin (banc de #2712 resserré, rangée `7c` de l'index).

Sauf mention contraire, les chiffres sont **mesurés** le 25/12 sur ce poste (Windows Server 2025, Python 3.14.7). DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi ; RAPPORTÉ = constaté par un tiers, non re-mesuré ici.

## Ce que le code faisait

### Le fichier

`DNNPlatform/Portals/1/2sxc/EventsAndCourses6/api/Parts/SendMail.cs` — 75 lignes, une seule copie (cette application n'a pas les volets `live/` et `staging/` de MobiusForms5).

Ligne 70, avant :

```csharp
    GetService<ILogService>().Add("SendMail", message);
```

`ILogService` est l'interface que `MobiusForms5` ne demande plus depuis le 19/12 (#2645, commit `5a306840`). L'interface **subsiste** dans `ToSic.Sxc.Dnn.Core.dll` (elle dérive d'`ISystemLogService`, `EditorBrowsable(Never)`) mais **aucun assemblage servi ne la référence** : `GetService<ILogService>()` ne peut donc pas rendre d'enregistreur (mesure du 24/12 sur les DLL servies, rappelée dans la fiche de #2712). La levée sur le site est **RAPPORTÉE** : c'est le constat d'ai-01 du 19/12 sur `SendMail.cs` de MobiusForms5, même appel.

Conséquence du défaut : le mail **part**, puis la levée survient au moment de journaliser — l'erreur est donc levée après l'envoi, et l'exception transformée en message pour le visiteur (« OwnerSend mail failed: … », l. 30 et 39).

### La famille, et ce que le banc d'avant ne voyait pas

`git grep -n "ILogService" -- DNNPlatform/` (25/12, mesuré) : dans le code des applications 2sxc, **une seule** occurrence — `EventsAndCourses6/api/Parts/SendMail.cs:70`. Les autres occurrences sont des commentaires (`MobiusForms5`) ou du JavaScript (MonacoEditor), hors 2sxc. Le défaut de MobiusForms5, corrigé le 19/12, avait laissé sa jumelle intacte : rien ne les liait.

## Le changement

| fichier | ligne | ce qui change |
|---|---|---|
| `DNNPlatform/Portals/1/2sxc/EventsAndCourses6/api/Parts/SendMail.cs` | 70 | `GetService<ILogService>()` → `GetService<ISystemLogService>()`, avec le commentaire qui dit pourquoi (même formulation que le correctif du 19/12) |

**Une seule ligne de code.** Le reste du fichier ne bouge pas : les cinq lignes d'adresses du message de la plateforme (`From`, `To`, `CC`, `Reply`, `Subject`) restent, et le journal 2sxc (`Log.Call("template:… from:… to:… cc:… reply:…")`) reste tel quel. C'est l'arbitrage d'ai-01 du 24/12 (c.8033278888) : *« L'adresse du visiteur dans le journal d'événements de DNN : on n'y touche pas. Ce journal n'est pas public, et la même adresse est déjà dans la boîte de réception et dans l'enregistrement du formulaire. »*

### Le banc : `tools/test_2642-w299-sendmail-service.py`

Dérivé du banc de #2712 (`tools/test_2642-w283-mailchimp-journal.py`), avec les listes fermées et les deux corrections que po-2024 avait proposées mais pas écrites (variantes A et B).

| règle | ce qui est épinglé |
|---|---|
| 1 | le service demandé est `ISystemLogService`, **une seule fois**, et l'écriture de la plateforme s'écrit exactement `GetService<ISystemLogService>().Add("SendMail", message);` ; `ILogService` est banni du code, sous tout nom ; les autres services demandés sont nommés (`IMailService`) |
| 2 | le message de la plateforme est une liste fermée : les six lignes `Send Mail`, `From`, `To`, `CC`, `Reply`, `Subject` — rien d'autre ; l'écriture ne porte que ce message |
| 3 | les écritures du journal 2sxc portent des listes fermées : `Log.Call` (modèle et adresses), `Log.Add` (constantes), `Log.Exception` (l'exception), `wrapLog(...)` (constantes) ; un alias de `Log` est suivi **quelle que soit sa forme de déclaration** (`var`, `dynamic`, type écrit) |
| 4 | le formulaire du visiteur, ses valeurs et le corps du mail ne figurent que dans les sept lignes autorisées, et chacune de ces lignes est dans le code |
| 5 | **aucune** application 2sxc du dépôt ne demande `ILogService` — la règle porte sur les 51 sources de `Portals/1/2sxc`, pas sur un fichier |

La règle 5 est la novelty : elle est ce qui manquait le 19/12. Une application réparée ne répare pas ses jumelles ; ici, la règle est posée sur la famille.

## Mesures

| mesure | résultat | nature |
|---|---|---|
| banc sur l'arbre réparé | **20 cas, 18 joués + 2 sautés**, exit 0 | mesuré |
| banc avec les assemblages 2sxc **servis** (`--bin-2sxc <dossier des assemblages servis>`) | **20 joués, 0 saut**, exit 0 — le fichier **compile** contre le graphe servi, et un mutant d'interface inconnue échoue à compiler | mesuré |
| banc sur l'arbre d'avant (`--racine <dépôt principal>`, commit `ef7bb1cb`) | exit 1 — **4 défauts** : 3 de la règle 1, 1 de la règle 5 | mesuré |
| compilation du fichier contre les DLL servies | rc 0 ; le mutant `GetService<ISystemLogServiceInconnu>()` échoue (`error CS`) | mesuré |
| preuve géométrique : chaque règle neutralisée dans une copie du banc | rc 1 pour les cinq ; les tests rouges sont ceux qui visent la règle neutralisée (6 / 2 / 5 / 6 / 4) | mesuré |
| `git ls-files 'DNNPlatform/Portals/1/2sxc/**/*.cs' \| wc -l` | **51** sources, 11 applications | mesuré |
| l'instrument voit-il un 1 ? | oui : une source synthétique portant `GetService<ILogService>()` est vue (test dédié) ; le fichier sous test est bien dans l'arbre lu, et 11 applications sont parcourues | mesuré |

### Limites mesurées du banc (à nommer, pas à laisser croire couvertes)

Deux formes d'écriture dans le journal 2sxc ne sont **pas** suivies par la règle 3 :

| forme | avec une donnée épinglée | avec une autre donnée |
|---|---|---|
| alias de `Log` **déclaré puis affecté** (`ILog journal; journal = Log;`) | vue par la règle 4 | **survit** |
| enregistreur **passé en argument** d'une méthode | vue par la règle 4 | **survit** |

C'est la limite d'un contrat textuel : elle est écrite dans l'en-tête du banc. Le journal de la plateforme n'a pas cette limite — la règle 1 épingle la forme entière de son écriture.

## Ce que rend le site servi (mesuré le 25/12, lecture seule)

La question « quelle page sert de témoin à la pose ? » a été tranchée par la **base servie**, lue en lecture seule, et non par des essais d'URL.

| mesure | résultat | nature |
|---|---|---|
| applications 2sxc de la zone 3 (= « Argumentum (Portal 1) ») | l'application `EventsAndCourses6` existe bien : dossier **`EventsAndCourses6`**, libellé « Events, Courses and Registration », avec ses données (3 `Event`, 7 `EventDate`, 4 `EventSettings`, 2 `Categories`, 0 `Registration`) | mesuré |
| blocs de contenu posés sur les pages (réglages `TsDynDataContentGroup` des modules 2sxc) | **23 réglages**, un par module ; les **22** qui désignent un bloc existant appartiennent aux applications 33, 35, 47, 49, 52 et 60 — **aucun** à l'application `EventsAndCourses6` ; le 23ᵉ (module « test », instance supprimée) ne désigne plus aucun bloc | mesuré |
| blocs posés qui en référencent un autre (attribut `ContentGroupReference`) | **aucun** sur les 22 | mesuré |
| la propre référence de bloc de l'application (son entité `ContentGroupReference`) | un **gabarit vide** : `App` = « Default », `Title` vide, `ShowTemplateChooser` = vrai — aucune vue n'y est placée | mesuré |
| réglages `TsDynDataApp` des modules 2sxc (12 valeurs) | **aucune** ne désigne l'application `EventsAndCourses6` | mesuré |
| adresses sondées sur le site de production | 12 adresses de pages + 4 routes d'API de l'application : **404** pour les seize | mesuré |
| marqueur de l'application dans la page d'accueil | absent (0 occurrence) | mesuré |

**Conséquence (dérivée de ces mesures) :** aucune page DNN du portail 1 ne rend cette application, et aucune route d'API ne l'atteint. La copie servie de `SendMail.cs` est donc **latente** sur le site : le défaut ne se manifeste pas tant qu'aucun formulaire de cette application n'est posté. Deux conséquences pratiques :

1. **La pose de ce fichier n'a pas de page témoin** — l'outil de pose exige une page servie en 200 avec le texte avant et après ; il n'y en a pas. La liste de pose de W2-99 ne peut donc pas être écrite en l'état ; c'est une décision d'ai-01 (autre forme de témoin, ou report).
2. **Le correctif reste juste** : il répare la même interface morte que MobiusForms5, et la règle 5 du banc empêche qu'une troisième application reparaisse avec le même appel.

## Ce qui n'a pas été vérifié

- **Aucune pose.** La copie **servie** de `EventsAndCourses6/api/Parts/SendMail.cs` est encore celle d'avant la correction (2 758 o, `sha256 91a34b51…`, mtime 2025-05-03) : le dépôt est réparé, le site ne l'est pas encore. La pose demande un **feu vert nommé** et une liste de pose — dont le témoin, qui n'existe pas (mesuré ci-dessus).
- **La levée effective** de `GetService<ILogService>()` sur le site n'est pas re-mesurée ici : c'est le constat d'ai-01 du 19/12 sur MobiusForms5, même appel (RAPPORTÉ).
- Le banc porte sur le **texte source** et sur les **sources du dépôt**, pas sur une exécution : il dit ce que le code demande, pas ce que le conteneur de services rend.

## Suite

1. Décision d'ai-01 sur la pose : le fichier sous test est un `.cs` (témoin `INCHANGE`, comme #2715), mais **aucune page ne rend l'application** (mesuré ci-dessus) — il faut donc une autre forme de témoin, ou le report du grain de pose.
2. Câblage CI du banc (`w299-sendmail-service`), comme pour les cinq bancs déjà câblés par #2714 — avec les compteurs **18 + 2**.
3. Le grain voisin : banc de #2712 resserré (variantes A et B de po-2024) et rangée `7c` de l'index réécrite par l'outil.

*web2*
