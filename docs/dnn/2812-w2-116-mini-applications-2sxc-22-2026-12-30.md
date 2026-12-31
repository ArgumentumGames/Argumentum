# W2-116 — les dix mini-applications 2sxc face à notre pile (DNN 10.4.1 + 2sxc 22.01)

**Mesures en lecture seule** sur l'arbre servi et sur les archives publiées · lane **web2** · grain **W2-116** de #2812. Contre-revue attendue : **po-2023**.

La question de #2812 : « quelles mini-applications marchent avec 2sxc 22 ? ». Une mini-application neuve s'installe dans sa dernière version publiée ; la question est donc double : **la dernière version publiée tient-elle sur notre pile**, et **celle que nous avons tient-elle encore**.

Réponse courte : **neuf versions publiées sur dix passent le banc sans une erreur** ; la dixième, Mobius Forms 6.24.3, compile aussi, mais deux de ses neuf vues sont **refusées par le parseur Razor** du site — le banc déclare alors l'application `INCOMPATIBLE`. Les huit applications dont le cache ne porte aucune source n'ont **aucune** erreur, dans les deux versions.

## 1. Ce qui est mesuré, et comment

- **L'arbre servi** : `Portals/1/2sxc/<application>` de l'arbre en service. Lecture seule : rien n'y est écrit, ni dans le site, ni dans son cache, ni dans la base.
- **L'archive publiée** : la balise `v*` du dépôt 2sic de chaque application (GitHub, `codeload`), extraite dans un dossier de travail ; le code que l'application publie avec elle (son dossier `AppCode`) est compilé **avec** ses vues, comme en service.
- **Le compilateur** : celui du site — moteur Razor (`bin/System.Web.Razor.dll`) et Roslyn (`bin/roslyn`), 259 références réelles de `bin/` et l'`App_global.asax` du cache. Le **témoin** est obligatoire : une source que le site a générée pour une vue en service, compilée avec les mêmes références ; sans lui, la mesure est nulle et le banc s'arrête.
- **D'où viennent le lot et le témoin** : le pilote cherche dans le cache ASP.NET le lot de sources générées qui porte les vues de l'application (directives `#line …\2sxc\<application>\…`), préfère un lot que le site a compilé (DLL présente) et, à égalité, le plus récent ; le témoin est la première classe déclarée par sa source. Ce lot propre n'existe que pour **deux** applications : News5 (`App_Web_bom33yzq`, témoin `_Page_Portals_1_2sxc_News5_bs5__List_archive_cshtml`) et Mobius Forms (`App_Web_10j0m05z`, témoin `_Page_Portals_1_2sxc_MobiusForms5_staging_shared__Recaptcha_cshtml`) — les deux seules dont le site compile les vues (§6). Pour les **huit autres**, dont le cache ne porte aucune source, le pilote **replie** sur un lot historique du même cache, `App_Web_i3dn0dne` (fichier écrit le 22/12/2026), dont le témoin est `__RulesExplorer_RuleList_cshtml` : la source générée par le site pour `Portals/1/2sxc/Argumentum/_RulesExplorer_RuleList.cshtml`, une vue en service d'une **autre** application. Le repli a joué pour ces **huit applications, dans les deux états** — 16 des 20 états mesurés ; le témoin est vert dans les 20 (MESURÉ : champs `lot` et `temoin` de `detail.json`, colonne `temoin` du tableau). Portée : pour ces huit, le témoin prouve que le lot compile avec les références et le moteur du site, **pas** que le site compile leurs vues — il ne l'a pas fait dans le cache actuel (§6).
- **L'instrument** : `tools/2812-w2-116-banc-mini-apps.py` (pilote) et `docs/dnn/136-compilation-vue-hors-ligne.ps1` (banc de compilation). Contrat : `tools/test_2812-w2-116-banc-mini-apps.py` — 14 cas, 14 mutants, tous morts.
- **Deux états par application** : `inst` (les vues installées) et `pub` (les vues de la dernière version publiée).

Ce que le banc voit : les erreurs de type sur l'API (membre inexistant, mauvais argument) et les refus du parseur Razor. Ce qu'il ne voit pas : l'affichage, les valeurs, et le nom d'un attribut, qui reste une chaîne.

## 2. L'état installé

*Versions installées : RAPPORTÉ par ai-01 dans #2815 — non remesurées ici (le banc mesure les vues présentes dans l'arbre, pas un numéro de version). Le reste : MESURÉ le 30/12/2026.*

| Mini-application | Version installée | Vues installées | Classe de base des vues | Résultat | Erreur citée |
| --- | --- | --- | --- | --- | --- |
| Image Gallery | 7.1.2 | 8 | Razor12 ×8 | 8 / 8 | aucune |
| Timeline | 3.0.0 | 4 | Razor12 ×4 | 4 / 4 | aucune |
| Image Hotspots | 3.0.1 | 3 | Razor12 ×3 | 3 / 3 | aucune |
| Image Compare | 2.0.1 | 2 | Razor12 ×2 | 2 / 2 | aucune |
| PodCast | 2.1.2 | 6 | Razor12 ×6 | 6 / 6 | aucune |
| FAQ | 4.1.1 | 6 | Razor12 ×6 | 6 / 6 | aucune |
| Counter | 2.1.1 | 6 | Razor12 ×6 | 6 / 6 | aucune |
| QR Code | 2.0.2 | 1 | Razor12 ×1 | 1 / 1 | aucune |
| News | 5.0.2 | 24 | Razor12 ×19, Razor14 ×5 | **20 / 24** | CS0115 sur 4 vues `bs3` |
| Mobius Forms | 5.3.2 | 25 | Razor12 ×25 | 25 / 25 | aucune |

Total : **85 vues installées**, 81 compilent.

## 3. L'état publié

*Versions publiées : RAPPORTÉ par ai-01 dans #2815 (balises `v*` des dépôts 2sic). Le reste : MESURÉ le 30/12/2026.*

| Mini-application | Version publiée | Vues publiées | Classe de base des vues | Résultat | Erreur citée |
| --- | --- | --- | --- | --- | --- |
| Image Gallery | 7.21.2 | 3 | `AppCode.Razor.AlbumRazor` ×2, RazorTyped ×1 | 3 / 3 | aucune |
| Timeline | 3.21.2 | 3 | `AppCode.Razor.AppRazor` ×2, RazorTyped ×1 | 3 / 3 | aucune |
| Image Hotspots | 3.21.2 | 3 | `AppCode.Razor.AppRazor` ×2, `AppCode.Razor.AppRazor<ImageWithHotspots>` ×1 | 3 / 3 | aucune |
| Image Compare | 2.21.2 | 2 | RazorTyped ×1, `AppCode.Razor.AppRazor` ×1 | 2 / 2 | aucune |
| PodCast | 2.21.2 | 3 | RazorTyped ×1, `AppCode.Razor.AppRazor<Episode>` ×1, `AppCode.Razor.AppRazor` ×1 | 3 / 3 | aucune |
| FAQ | 4.21.2 | 2 | `AppCode.Razor.AppRazor` ×1, RazorTyped ×1 | 2 / 2 | aucune |
| Counter | 2.21.2 | 2 | RazorTyped ×2 | 2 / 2 | aucune |
| QR Code | 2.21.3 | 1 | `AppCode.Razor.AppRazor` ×1 | 1 / 1 | aucune |
| News | 5.21.2 | 8 | `AppCode.Razor.AppRazor` ×4, `AppCode.Razor.AppRazor<News>` ×1, RazorTyped ×1, `AppCode.Razor.DetailRazor` ×1, `AppCode.Razor.PagingRazor` ×1 | 8 / 8 | aucune |
| Mobius Forms | 6.24.3 | 9 | `AppCode.Razor.MobiusRazorBase` ×5, `AppCode.Razor.DynamicFormBase` ×3, RazorTyped ×1 | 9 / 9 compilent, **2 refusées par le parseur** (verdict `INCOMPATIBLE`) | refus du parseur Razor (cité §5) |

Total : **36 vues publiées** ; les 36 compilent, et **2 d'entre elles sont en outre refusées par le parseur** — leur application sort alors `INCOMPATIBLE` (§5).

**Légende des classes de base** — `Razor12` = `Custom.Hybrid.Razor12`, `Razor14` = `Custom.Hybrid.Razor14`, `RazorTyped` = `Custom.Hybrid.RazorTyped` : trois classes de 2sxc (leurs noms de types sont relevés dans les chaînes de `bin/ToSic.Sxc.Dnn.Razor.dll`, MESURÉ par lecture d'octets) ; le sens de chacune est celui que donne P23-58, [`131-apps-2sxc-servees-2026-11-30.md`](131-apps-2sxc-servees-2026-11-30.md) — Razor12 est l'API 2sxc pour .NET 6/8, Razor14 celle de .NET 9. `AppCode.Razor.*` = une classe que l'application publie avec elle (son dossier `AppCode`), que le banc compile avec ses vues.

**Le changement de classe de base est la règle, pas l'exception** : les vues installées héritent d'une classe fournie par 2sxc — `Custom.Hybrid.Razor12` pour 80 d'entre elles, `Razor14` pour les 5 autres (toutes dans News) ; les vues publiées de 2026 héritent d'une classe de leur propre application (`AppCode.Razor.*`) ou de `RazorTyped`. Une vue publiée ne compile pas seule : elle a besoin du code que son application publie.

**Plancher 2sxc** (lu dans le `readme.md` de chaque archive publiée, MESURÉ) : neuf applications exigent `2sxc v17.07.00`, Mobius Forms `v19.00.00`. Notre 22.01.00 satisfait les dix.

## 4. News installée : quatre vues qui ne compilent pas

Erreur citée, identique sur les quatre vues `bs3` (`_List`, `_List-Columns`, `_List-Columns-without-images`, `_List-archive`) :

```text
error CS0115: '_Page_bs3___List.CustomizeSearch(Dictionary<string, List<ISearchItem>>, IModule, DateTime)': no suitable method found to override
```

La ligne du journal du banc, **sans son préfixe** (fichier et position) ; ce préfixe est `bs3___List.cshtml(53,24)`, et les trois autres vues portent la même erreur à `(49,24)` (journal conservé : `banc7/inst/News5/journal.txt`, lignes 19, 10, 13 et 16 dans cet ordre).

**Cette position est celle de la source Razor, pas de la source générée.** `csc` compile bien du code généré (`bench\src\bs3___List.generated.cs`), et c'est sa ligne 61, colonne 24, qui porte `public override void CustomizeSearch(…)` ; mais la source générée place `#line 45 "bs3___List.cshtml"` à sa ligne 52, si bien que le compilateur rapporte la position **ramenée à la vue** : la ligne 53 de la source générée correspond à la ligne 45 de la vue, donc la ligne 61 à la ligne 53 ; colonne 24 = le `CustomizeSearch` que déclare `bs3___List.cshtml` (l. 53, col. 24 — MESURÉ sur `vues/bs3___List.cshtml`, copie de `News5/bs3/_List.cshtml`). Même calcul pour les trois autres : source générée l. 57, `#line 45`, source Razor l. 49, col. 24 — le même `CustomizeSearch` dans les trois vues.

- **Couche** : API DNN. 2sxc 22.01 ne déclare aucun `CustomizeSearch`, et DNN 10.4.1 n'a pas de `DotNetNuke.Entities.Modules.ISearchable`.
- **Le site ne compile pas ces quatre vues** : les 33 sources que le cache ASP.NET conserve pour News5 ne portent que 11 vues distinctes — 6 en `bs5`, 5 en `shared` (MESURÉ : directives `#line` des sources générées). Aucune n'est en `bs3`. Le cache ne gardant que les dernières compilations, ce n'est pas une preuve d'absence historique.
- **La configuration du module News** pointe, elle, vers `bs4/_List.cshtml` (MESURÉ : le groupe de contenu des modules `//Actus` et `//Argumentum` renvoie vers le modèle `bs4/_List.cshtml` de l'application 52) — une vue qui compile. L'écart `bs3`/`bs4`/`bs5` de News mérite donc d'être regardé avant toute pose.
- **Conséquence pour la mise à jour** : la News installée ne recompile pas en entier ; la version publiée, elle, compile 8 / 8 et ne contient plus le dossier `bs3`. La mise à jour de News est donc un **nettoyage**, pas une réparation d'un écran cassé.

## 5. Mobius Forms publié : deux vues refusées par le parseur Razor

Le code généré compile, mais le **parseur** du site refuse deux vues. Le banc compte l'épreuve d'une telle vue en échec (code de sortie 1) alors même que sa compilation passe, et le pilote déclare l'application `INCOMPATIBLE` :

```text
Dynamic Data.cshtml(12,3) : Expected a "{" but found a "return". Block statements must be enclosed in "{" and "}". You cannot use single-statement control-flow statements in CSHTML pages. […]

Dynamic Form with Stepper.cshtml(52,10) : Unexpected "if" keyword after "@" character. Once inside code, you do not need to prefix constructs like "if" with "@".
```

Deux lignes du journal du banc, chacune citée en entier pour la seconde et tronquée après sa troisième phrase pour la première (le « […] » n'est pas de l'outil : la suite est un exemple de code Razor).

- Ce sont deux vues de l'archive publiée (`Dynamic Data.cshtml`, `Dynamic Form with Stepper.cshtml`) ; l'application installée (5.3.2) n'a pas ces vues et compile 25 / 25.
- Une vue que le parseur refuse n'est pas servable en l'état : **c'est une déduction**, la conséquence en navigateur n'a pas été vérifiée (le banc compile, il n'affiche pas).
- C'est le seul point où la **version publiée** est moins bonne que la version installée. Les sept autres vues de Mobius Forms 6.24.3 compilent.

## 6. Ce que le site fait des dix aujourd'hui

- **Vues compilées par le site** (cache ASP.NET, MESURÉ) : News5 **33** sources, MobiusForms5 **73** ; les huit autres **0**.
- Les huit autres n'ont donc **aucune source compilée** dans le cache actuel : leurs vues installées compilent hors ligne contre les mêmes références (elles ne sont pas cassées), mais rien ne prouve qu'elles s'affichent. Le cache ne conservant que les dernières compilations, il ne dit rien d'un historique.
- **Modules DNN de type « App »** (application 2sxc) non supprimés, relevés dans la base servie (MESURÉ) : **News5** sur `//Actus` et `//Argumentum`, **QrCode2** sur `//Tests//QRCodes`, l'application **Argumentum** sur `//Règles`, **Glossary3** sur `//Amis`, et une application (types `Accordion` et `TestContent`) posée sur 27 emplacements de pages. Le lien entre le module et l'application est établi par le contenu, pas par le nom du dossier : le réglage `TsDynDataApp` du module donne l'identifiant de l'application, et le modèle de cette application (entité « Template ») nomme la vue rendue — `bs4/_List.cshtml` pour News, `_QRCode.cshtml` pour QR Code ; chacune de ces deux vues n'existe que dans un seul dossier de l'arbre servi (`News5/`, `QrCode2/`). Pour `//Amis` et `//Règles`, l'application est reconnue à ses types de contenu (`Term` ; `Fallacy`, `Scenario`).
- **Écart avec P23-58** (30/11) : l'arbre portait alors 26 applications et 255 vues, il en porte 27 et 256 aujourd'hui. L'application neuve est `zz-essai-sophismes` (l'application d'essai, 0 vue) ; la vue de plus est chez MobiusForms5 (24 → 25). Le site est en service, il bouge.

## 7. Les trois applications à prendre en premier

Critères : (1) la version publiée passe le banc sans blocage ; (2) l'application est en service, ou nommée par le prochain geste de l'owner ; (3) la version installée passe le banc aussi, donc la pose est un essai et non un sauvetage — **une exception assumée est écrite au point concerné**.

1. **Image Gallery (7.21.2)** — le prochain geste nommé dans #2812 : « une galerie d'illustrations sur trois fiches (images déjà au dépôt) ». L'installée compile 8 / 8, la publiée 3 / 3, aucune erreur. Attention : la version publiée est « Bootstrap 5 obligatoire » (RAPPORTÉ par ai-01 dans #2815) — ses trois vues sont toutes en `bs5` (`Album`, `Albums`, `Assets`).
2. **News (5.21.2)** — **exception assumée au critère 3** : l'installée ne passe pas le banc entier (20 / 24 ; les quatre vues `bs3`, §4). News reste au rang 2 parce qu'elle est en service et que la version publiée supprime le dossier `bs3` des quatre vues en échec (ses 8 vues sont toutes en `bs5`) : la mise à jour efface l'échec au lieu de l'hériter. Avec Mobius Forms, c'est la seule des dix dont le site compile les vues (33 sources, MESURÉ) ; la version publiée compile 8 / 8. Sur une application en service, la mise à jour est d'abord un nettoyage. Deux réserves : le module actuel est réglé sur `bs4/_List.cshtml` (§4), dossier qui n'existe plus dans la version publiée (ses 8 vues sont toutes en `bs5`) ; et les retouches locales de l'installée ne sont pas reprises ici — #2815 relève « 21 des 24 dossiers ont reçu des commits depuis juin (14 pour Mobius Forms, 13 pour News, 4 pour la galerie) » et prévient : « Une mise à jour qui remplace les fichiers les perd. »
3. **Timeline (3.21.2)** — le deuxième bloc de la page telle que #2812 la décrit (« galerie, chronologie, points sur image, comparaison d'images, podcast, questions fréquentes »). L'installée compile 4 / 4, la publiée 3 / 3, aucune erreur. Comme la galerie, sa version publiée a besoin d'une classe que l'application publie avec elle (`AppCode.Razor.AppRazor`, là où la galerie publie `AppCode.Razor.AlbumRazor`) : l'installer juste après la galerie éprouve deux fois la même voie d'installation.

**Mobius Forms en dernier.** 6.24.3 réorganise l'application : 9 vues à la racine, contre 25 réparties en trois endroits dans l'installée (12 à la racine, 7 dans `live/`, 6 dans `staging/` ; MESURÉ) ; elle exige 2sxc ≥ 19, et deux de ses vues publiées sont refusées par le parseur (§5). Son installation marche aujourd'hui (73 sources compilées par le site) : passer de 5.3.2 à 6.24.3 est une **migration**, pas une mise à jour. Elle déplacerait aussi l'exemple que #2812 donne à P23-119, `MobiusForms5/live/api/FormController.cs` : dans 6.24.3, ce fichier est en `AppCode/Api/` (MESURÉ).

**Les six autres** (Image Hotspots, Image Compare, PodCast, FAQ, Counter, QR Code) ne présentent **aucune** erreur dans les deux versions : ils ne bloquent rien, et se prendront au rythme où la page en aura besoin. QR Code est à part : ce n'est pas un bloc de la page, mais c'est la plus petite des dix (une vue, 1 / 1 dans les deux versions), et son module de `//Tests//QRCodes` est déjà réglé sur `_QRCode.cshtml` (§6) — l'essai le moins coûteux de la voie « installer la nouvelle version à côté de l'ancienne ».

## 8. Ce que cette fiche ne dit pas

- **Aucun rendu** : le banc compile, il n'affiche pas. Une vue peut compiler et n'afficher rien.
- **Les archives mesurées sont celles des balises `v*`** des dépôts 2sic ; ce n'est pas nécessairement l'archive que servirait un clic sur « installer » dans l'administration 2sxc, dont le catalogue peut porter autre chose.
- **Le compilateur du site n'est pas vérifié** : le banc utilise le Roslyn de `bin/` ; le site peut en employer un autre (cf. #2398 : le compilateur C# 5 de la boîte contre Roslyn). Le témoin prouve que le lot compile avec cet outillage, pas que le site l'emploie.
- **Le témoin de repli** : pour les huit applications sans lot propre au cache (§1), le témoin est la source générée d'une vue d'une autre application (lot historique `App_Web_i3dn0dne`) ; il atteste l'outillage, pas la compilation de leurs vues par le site.
- **Les versions installées** sont RAPPORTÉES par ai-01 (#2815) ; cette mesure ne les revalide pas.
- **Les retouches locales des applications installées** ne sont pas inventoriées ici : #2815 en relève sur 21 des 24 dossiers, et le banc compile l'installée telle qu'elle est dans l'arbre, sans dire ce qu'elle doit à ces retouches.
- **Le cache n'est pas un historique** : ASP.NET n'y garde que les dernières compilations. L'absence d'une source n'y prouve pas qu'une vue n'a jamais été rendue ; le nombre de sources ne dit pas combien de fois.
- **Le lien module → application** (§6) est établi pour cinq modules (dont deux fois News), par leur modèle ou par leurs types de contenu ; il ne dit rien des blocs à venir de la page d'un sophisme.
- **Rien n'a été écrit** sur l'arbre servi, dans le cache ni dans la base : les seules écritures sont sous `.tmp/`, dans des dossiers neufs.

## 9. Reproduire la mesure

Depuis la racine du dépôt :

```bash
# le banc (lecture seule sur l'arbre servi ; --sortie doit etre un dossier INEDIT)
python -I tools/2812-w2-116-banc-mini-apps.py \
    --racine "<racine de l'arbre servi>" \
    --cache "<racine du cache ASP.NET du site>" \
    --sortie "<dossier de sortie, nouveau>" \
    --archives "<dossier des archives deja telechargees>" --sans-telechargement

# le contrat de l'outil, et son controle inverse
python -I tools/test_2812-w2-116-banc-mini-apps.py
python -I tools/test_2812-w2-116-banc-mini-apps.py --self-test
```

Sortie : un tableau TSV (une ligne par état mesuré, avec la colonne `vues_parse`) et un `detail.json` (erreurs citées, couche de chacune ; champs `lot` et `temoin` de chaque état, où se lit le repli du §1).

**La colonne « Classe de base des vues » des §2 et §3 n'est pas produite par cette recette ; elle n'est pas non plus dans le TSV ni dans `detail.json`.** Elle a été relevée à part, sur les mêmes fichiers que le pilote : la première directive `@inherits` de chaque vue (expression `^\s*@inherits\s+(.+?)\s*$`) — sur l'arbre servi pour `inst`, sur les archives extraites pour `pub` (`node_modules`, `.git`, `src` et `dist` exclus pour les vues publiées, comme le pilote). Les 20 états ont été relevés ainsi : aucune vue sans `@inherits`. La commande qui refait un relevé pour un dossier de vues :

```bash
grep -rhoE '^\s*@inherits\s+.+' "<dossier des vues>" | sed 's/^ *//' | sort | uniq -c
```

Le script jetable qui a fait ce relevé pendant la mesure n'est pas dans la PR ; la commande ci-dessus et ce périmètre suffisent à le refaire. La classe relevée dans la vue est celle que le générateur écrit dans le code : `bs3___List.cshtml` déclare `@inherits Custom.Hybrid.Razor14` et sa source générée porte `public class _Page_bs3___List : Custom.Hybrid.Razor14`.

## 10. Ce que cette mesure a corrigé dans l'instrument

Quatre défauts de mon propre outillage, trouvés en faisant la mesure :

1. **Le verdict disait `OK` là où le banc sortait en 1** : les erreurs de parse Razor étaient comptées mais jamais citées, et le pilote les ignorait. Le banc cite maintenant l'erreur (ligne, colonne, message), le pilote la compte (colonne `vues_parse`) et la fait entrer dans le verdict — une vue refusée par le parseur donne `INCOMPATIBLE`.
2. **Une faute de frappe dans la ligne du tableau** (`enregistration`) passait tous les cas d'alors : aucun ne lisait cette ligne — seule une vraie mesure l'a vue. La ligne est devenue une fonction pure (`ligne_tableau`), avec son propre cas et son mutant.
3. **Le crash des `@helper`** : l'hôte Razor de base ne nomme aucun type de retour, le générateur tombe alors sur `typeName` à la première vue qui porte un `@helper`, et les vues qui suivent ne sont plus mesurées. Le banc nomme maintenant `System.Web.WebPages.HelperResult`, comme une source générée par le site.
4. **Le message de parse était rogné** : le pilote retirait du message la longueur du préfixe **non** rongé, si bien que les six premiers caractères du nom de la vue disparaissaient — `Dynamic Data.cshtml(12,3)` devenait `c Data.cshtml(12,3)`. Le contrat ne le voyait pas : il cherchait une *fin* de message (`assertIn`). Le contrôle qui échoue sans la correction est écrit (le message **exact**), le mutant « troncature » est tué, et les **20 journaux** du banc final rejoués avec le lecteur corrigé donnent les **mêmes comptes** (vues, vues compilées, vues refusées) et les **mêmes messages** — sauf ces deux lignes de parse, qui regagnent leurs six caractères. Les deux citations du § 5 sont donc celles que l'instrument produit.

Deux **limites du banc**, à ne pas confondre avec des défauts des vues : sans `-Code`, une vue publiée qui hérite de `AppCode.Razor.*` échoue sur cette classe absente ; et la compilation se fait avec le Roslyn de `bin/`, pas avec le compilateur que le site emploie peut-être. Une troisième, de lecture : le pilote relit le journal du banc dans l'encodage du poste — les erreurs citées ici sont en ASCII, un nom de vue accentué y arriverait abimé sur un poste d'une autre page de codes.

## 11. Suite

- **Contre-revue po-2023** sur cette fiche et sur l'instrument.
- **La pose** (installer une version publiée à côté de l'ancienne, dans l'application d'essai) n'est pas le geste de web2 : c'est ai-01 qui pose et rend le verdict visuel. Cette fiche ne prépare que le choix.
- **A01-20** (ai-01) dira quelles applications sont affichées sur une page : c'est de quoi confirmer ou corriger le troisième rang, choisi ici sur le texte de l'owner.
- **Avant de remplacer une application installée** : inventorier ses retouches locales (#2815), et comparer le modèle réglé sur ses modules aux vues de la version publiée (§4).

Refs #2812 · Refs #2457 · Refs #136 · Refs #2815
