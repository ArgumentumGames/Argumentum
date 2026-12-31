# #136 — importer la taxonomie des sophismes dans l'application 60 : plan d'import (02/12/2026)

**Plan en lecture seule** sur l'arbre du dépôt et sur le code source public de 2sxc · lane **po-2023** · grain **P23-60** (arbitrage d'ai-01 sur #136, [commentaire `c.7324768342`](https://github.com/ArgumentumGames/Argumentum/issues/136#issuecomment-7324768342)).

**Aucun import n'a été joué. Aucune base n'a été lue par cette lane pour ce grain.** Ce plan dit ce que contient le fichier, ce que fait le code de l'importeur, ce qu'il faut mesurer en base avant d'agir, et ce que la lane recommande. Les comptes en base sont à prendre par **web2** (W2-34) avec l'instrument de la section 11.

Chaque fait porte sa nature : **MESURÉ** (par cette lane, rejouable sans base), **LU** (dans le code source, à la révision nommée — jamais exécuté), **RAPPORTÉ** (par un autre document ou une autre lane), **CALCULÉ** (arithmétique sur des chiffres déjà nommés), **SUPPOSÉ**.

**Révision du 23/12/2026 — la clé du CSV (P23-98, critère 4 de #2581 ; lane ai-01, relais de po-2023).** Le fichier porte `Pk` depuis le 19/12 (#2627). Cette révision dit à quoi sert la clé (section 5.4), ce qui la perdrait sans un mot (section 6), et la condition ajoutée avant l'import (section 10, point 8). L'empreinte du fichier, ses éléments et la taille du corps sont re-mesurés. Le reste du plan ne change pas : **la clé ne change ni l'appariement, ni les comptes de la section 8**.

**Révision du 29/12/2026 — le renommage d'un attribut du type `Scenario` (P24-191, #2581 ; lane po-2024, sur la demande d'ai-01).** Une seule ligne change : le point 8 de la section 10 nomme le renommage de `Smooth talker` en `SmoothTalker`, condition de l'import des scénarios. Rien d'autre ne change dans ce plan, qui porte sur les sophismes.

**Révision du 31/12/2026 — l'export tel que l'import réel l'accepte (P24-204 ; lane po-2024).** L'import du fichier du 23/12 est refusé : `400, An item with the same key has already been added` (MESURÉ par ai-01, #136 c.8221825075). Une relation ou une valeur non textuelle (`Parent`, `Card`, `Order`, `Category`, `Subcategory`) écrite dans les huit langues tombe deux fois dans le même dictionnaire ; présente en fr-FR et vide ailleurs, elle est refusée aussi, tandis que `[]` ou l'élément absent sont acceptés. L'exporteur n'écrit plus ces valeurs que dans le bloc fr-FR, absent ailleurs ; le GUID d'une rangée dérive de sa clé (`Pk`) et non plus du chemin ; `Card` et `Order` sont désormais écrits. Les sections 3, 4, 5.2, 5.4, 6, 7 et 8 sont re-mesurées ou corrigées en conséquence ; les comptes de blocs, d'entités et de clés ne changent pas.

## 1. En résumé

**Statut : brouillon, ne pas exécuter.** La mesure des références entrantes et une procédure de restauration complète, testée en préproduction, restent à établir ; les chiffres de production sont inconnus.

- **La clé de jointure de l'importeur est le GUID, et lui seul.** L'importeur reconnaît une ancienne entité par son GUID.
- **La clé du CSV, `Pk`, est dans le fichier** : sur les 11 264 blocs, 1 408 valeurs distinctes, égales à celles du CSV (MESURÉ). Elle ne sert pas à l'import ; elle dit au site quelle rangée du CSV une entité est. `path` n'est pas dans le fichier, et ne doit pas servir de clé.
- **Le type `Fallacy` doit déclarer `Pk` avant l'import.** Sinon l'importeur laisse la clé de côté, sans erreur ni message (LU, section 6).
- **Trois GUID sont hérités du fichier de 2021 ; 1 405 sont dérivés de la clé du CSV** (MESURÉ, P24-204 ; jusqu'au 30/12 ils dérivaient du chemin). Leur intersection avec la production reste à mesurer : leur origine ne prouve pas leur absence de l'application.
- **Avec le réglage « ne rien retirer », l'import crée 1 405 entités et en réécrit 3.** Il ne retire rien. Les ≈ 1 010 anciennes restent en place (CALCULÉ sur des chiffres RAPPORTÉS, à confirmer par W2-34).
- **Le retrait des anciennes est un second geste.** La lane le recommande, et il demande l'accord de l'owner : ce sont des entités du contenu du site.
- **Le fichier n'apporte aucun lien externe.** Il ne contient aucun élément `Link` (MESURÉ) et le type n'a pas cet attribut (RAPPORTÉ). Il apporte les dimensions de langue.
- **Une condition bloque tout, pas une partie.** Les langues actives de la zone doivent être exactement les 8 langues du fichier. Sinon l'importeur refuse et n'écrit rien (LU).

## 2. La case et son périmètre

La case demandée par ai-01 : un plan versionné qui nomme **sa clé de jointure** avec ses comptes côté export (unicité, couverture), qui dit **ce que deviennent les anciennes entités** (mises à jour par cette clé, ou retirées et remplacées), la **sauvegarde** (export de l'application 60 avant l'import), le **retour arrière**, et le **script des comptes en base**, en `SELECT` seuls, avec son autotest sur un jeu fictif.

Périmètre : dépôt seul. Aucun accès base par po-2023 pour ce grain. L'écriture en production est web2. La fusion est à ai-01, après contre-relecture de po-2024.

## 3. L'objet

`Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/2sxcContentExport_Argumentum_Fallacies_0.0.1.xml` (MESURÉ le 31/12/2026 sur la tête `d59253eb` de la branche `fix/136-p24-204-export-import-2sxc`) :

| Propriété | Valeur |
|---|---|
| Taille | 5 698 414 octets |
| Empreinte SHA-256 | `742199a152693da3dca6eb0caa296c6764973e151d3d870e40702a7dd0625c2f` |
| Objet Git | `52022b304190777fb47543b23a7456dc6eb9b1a6` |
| Fins de ligne | CRLF dans l'index et dans l'arbre de travail (94 438 CRLF, 0 LF nu) |
| Derniers commits | branche `fix/136-p24-204-export-import-2sxc` (31/12/2026, P24-204 : relations et valeurs non textuelles dans la seule culture fr-FR, GUID dérivé de la clé, `Card` et `Order` écrits), `0999f814` (19/12/2026, #2627 : la clé `Pk`), `1c36a8c9` (27/11/2026, #2411) |
| Généré par | `Dnn2sxcTaxonomyExporter.cs`, à partir de `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv` |

Deux remarques pour qui vérifie ce fichier :

- L'empreinte se prend sur **l'arbre de travail**, pas avec `git hash-object` sans index : cette commande normalise les fins de ligne et rend un autre objet que celui qui est committé.
- Le fichier est réécrit par chaque correction du CSV. **Qui l'utilise relève l'empreinte du fichier qu'il a en main**, et la publie avec ses comptes. L'empreinte du tableau est donc datée, pas tenue par un test ; W2-34 a été joué le 03/12 sur la version précédente (`5f2e57bf…`, 6 009 350 octets, sans `Pk`).

## 4. Ce que contient le fichier (MESURÉ)

Rejouable sans base : `python tools/136-p23-60-counts.py keys`.

- Racine `SexyContentData`. 11 264 blocs enfants, tous de type `Fallacy` (le `Type` est un attribut du bloc).
- **1 408 entités × 8 langues** : ar-SA, en-US, es-ES, fa-IR, fr-FR, pt-BR, ru-RU, zh-CN. Un bloc par langue et par GUID.

| Élément | Blocs avec une valeur | Blocs avec un élément vide | Blocs sans l'élément |
|---|---:|---:|---:|
| `Guid`, `Language`, `Name`, `Description` | 11 264 | 0 | 0 |
| `Pk` | 11 264 | 0 | 0 |
| `Example` | 11 208 | 56 | 0 |
| `Parent` | 1 407 | 0 | 9 857 |
| `Card` | 1 408 | 0 | 9 856 |
| `Order` | 1 407 | 0 | 9 857 |
| `Author`, `Date`, `Difficulty`, `Family`, `Licence`, `Original`, `Subfamily`, `SubsubFamily` | 0 | 6 | 11 258 |

- Absents du fichier : `Link`, `path`, `pk`. (`pk` en minuscules : la clé s'écrit `Pk`, et la casse compte pour l'importeur.)
- **Depuis P24-204 (31/12), les relations et les valeurs non textuelles ne vivent que dans le bloc fr-FR** : `Parent`, `Card` et `Order` sont présents sur les 1 408 blocs fr-FR (la racine exceptée pour `Parent` et `Order`) et absents des 9 856 blocs des sept autres langues (9 857 pour `Parent` et `Order`, en comptant la racine fr-FR). C'est ce qui manquait au fichier du 23/12 : écrits dans les huit langues, ils faisaient refuser l'import (`400, An item with the same key has already been added`).
- `Parent` : 1 407 entités ont un parent, une est la racine (`6b62b0ad-9f21-4caf-a886-62d525a4c06b`), aucun parent ne diffère entre les langues d'une même entité (les blocs des autres langues n'en portent plus), aucune référence ne vise un GUID absent du fichier.
- `Card` : lu dans la colonne `carte` du CSV ; sur les 1 408 blocs fr-FR, 175 `True` (les fiches du jeu) et 1 233 `False`. `Order` : rang parmi les frères, dernier segment du `path` CSV, sur les 1 407 entités qui ne sont pas la racine.
- Les noms français sont propres : 0 entité sans nom, 0 nom non NFC, 0 espace aux extrémités, 0 tabulation ou saut de ligne.

**Les 6 blocs « de 2021 »** (MESURÉ). Les 8 éléments clairsemés ci-dessus ne figurent que sur 6 blocs : ceux des GUID `68cec9b8-b301-4f7b-877f-108be7bbf339`, `6b62b0ad-9f21-4caf-a886-62d525a4c06b`, `a98b9317-3541-45dc-9b75-0cd48e440c8b`, en en-US et en fr-FR. Tous sont vides. Ils viennent du fichier d'import de 2021 (`2sxc Fallacy  Data 20210212131131.xml`, deux espaces dans le nom), que l'exporteur garde comme repli (LU dans `Dnn2sxcTaxonomyExporter.cs`, méthode `Export`). Deux conséquences :

- Depuis P24-204, `Card` et `Order` ne viennent plus du fixture : l'exporteur les écrit sur le bloc fr-FR d'après le CSV. Les trois blocs fr-FR de 2021 portent `Card` = `False` (la racine) et `True`, `True` (les deux autres) ; `Order` = `1` pour les deux autres, absent sur la racine.
- Sur ces blocs, les éléments vides (`Author`, `Date`, `Difficulty`, …) sont transmis au chemin de conversion ; le résultat reste à vérifier sur la version installée (section 14).

## 5. La clé de jointure et ses comptes

### 5.1. La clé de l'importeur : le GUID (LU)

L'importeur lit le GUID dans le bloc (`ImportItemGuidManager.cs` l.25-35) et cherche une entité existante **par ce GUID seulement** (`ImportService.cs` l.313-314). Rien d'autre ne l'apparie : ni le nom, ni le parent, ni un `pk`.

### 5.2. Les comptes côté export (MESURÉ, `keys`)

| Clé | Clés distinctes | Clés en collision | Entités en trop |
|---|---:|---:|---:|
| **GUID** | **1 408** | **0** | **0** |
| Nom français exact | 1 316 | 85 | 92 |
| (Parent, nom français) | 1 408 | 0 | 0 |
| (Parent, nom anglais) | 1 408 | 0 | 0 |
| (Nom français, nom anglais) | 1 324 | 78 | 84 |

Les trois dernières lignes donnent les mêmes comptes sans distinction de casse, et après unification des apostrophes et des espacements.

- Le GUID est **unique et couvre tout** : 1 408 clés pour 1 408 entités.
- Le nom français seul **n'est pas une clé** : 85 noms sont portés par plusieurs entités (92 entités en trop). Exemple de risque : deux nœuds peuvent s'appeler pareil sous deux parents différents.
- Le `path` n'est pas dans le fichier, et depuis P24-204 (31/12) il n'est **plus encodé dans les GUID** : le GUID d'une rangée dérive de sa clé, `Pk` — 1 405 GUID sur 1 408 valent `MD5("Dnn2sxc|Fallacy|key|<Pk>")` (LU, `EntityGuid` ; MESURÉ, `guid_origin`). Les 3 autres sont ceux de 2021. (Jusqu'au 30/12, les 1 405 valaient `MD5("Dnn2sxc|Fallacy|<path>")`.)
- Le `Pk` est dans le fichier depuis le 19/12, unique lui aussi : section 5.4.

### 5.3. La couverture côté application : non mesurée par cette lane

RAPPORTÉ (document du 30/11, préprod, lecture seule) : 1 013 entités de type `Fallacy`, 1 013 GUID distincts, aucune valeur ne porte de dimension de langue, 0 valeur sur `Parent`, `Order`, `Original`, `Family`, `Subfamily`, `SubsubFamily`, `Author`, `Licence`. Ai-01 rapporte 3 GUID communs entre les 1 013 et les 1 408.

**Ce que la lane attend** (CALCULÉ, à confirmer par `report`) : si les 3 GUID communs sont les 3 GUID de 2021, alors 3 entités à réécrire, 1 405 à créer, 1 010 GUID de l'application hors du fichier.

**Ce que la lane n'a pas mesuré** : combien d'anciennes entités ont un homonyme exact dans le fichier. La sortie `report` le donne (section 11, listes 04 et 05). La clé (Parent, nom) est unique côté fichier mais ne peut pas servir tant que l'application n'a pas de `Parent`. L'appariement sur le nom anglais n'est pas calculé par l'instrument.

### 5.4. La clé du CSV : `Pk` (MESURÉ, `pk`)

Décision de coordination du 13/12, révisable par l'owner ([#2581](https://github.com/ArgumentumGames/Argumentum/issues/2581#issuecomment-7679751919)) : chaque entité principale porte la clé de sa rangée dans un champ déclaré de son type. C'est `Pk` pour `Fallacy` et `Virtue`, `ScenarioGuid` pour `Scenario`. Jamais `path`, qui bouge à chaque réorganisation.

| Fichier | Blocs | Blocs sans clé | Entités | Clés distinctes | Clés du CSV |
|---|---:|---:|---:|---:|---:|
| Fallacies | 11 264 | 0 | 1 408 | 1 408 | 1 408 |
| Virtues | 1 784 | 0 | 223 | 223 | 223 |

Rejouable sans base : `python tools/136-p23-60-counts.py pk` (code 0 si tout tient). La commande vérifie aussi que chaque entité porte les noms de la rangée de **sa** clé : 0 jointure croisée.

**L'élément qui porte le nom est lu par taxonomie** (P24-191, #2581, 29/12) : `Title` pour l'export des scénarios, `Name` pour les deux autres (MESURÉ sur les exports committés : 1 568 blocs `Scenario` portent `Title` et aucun `Name` ; 11 264 blocs `Fallacy` et 1 784 blocs `Virtue` portent `Name` et aucun `Title`). Lu une fois pour toutes sous `Name`, la jointure des scénarios ne trouvait aucun nom, sautait ses 167 entités et annonçait une jointure qui tenait : `join_checked` valait `true` et aucune entité n'était confrontée à sa rangée. La commande dit maintenant **combien** d'entités ont été confrontées (`entities_whose_join_is_checked` : 1 408, 223 et 167 pour Fallacies, Virtues et Scenarii, MESURÉ le 29/12), et **une entité dont le nom n'est pas lisible est comptée et fait échouer le rapport** (`entities_whose_names_are_unreadable`) : sans nom lisible, il n'y a rien à confronter à la rangée, et un rapport qui passe là ne prouve rien. Le même élément est lu par l'énoncé `names` de la commande `sql` : visé sur le type `Scenario` (`--type-name Scenario`), il filtrait `Name`, que ce type ne porte pas, et ne renvoyait rien ; il filtre désormais `Title` (MESURÉ le 29/12 : les six énoncés par défaut sont identiques à ceux d'avant, au byte près). Les commandes `keys` et `report` ne lisent que l'export des sophismes : elles refusent tout bloc d'un autre type.

- **À quoi elle sert.** Une proposition venue d'une page du site dit « rangée 412, colonne `text_en` ». Sans clé sur l'entité affichée, la page ne sait pas quelle rangée elle montre.
- **À quoi elle ne sert pas.** L'importeur ne la lit pas pour reconnaître une entité : il ne connaît que le GUID (5.1). Avec ou sans `Pk`, les entités créées et réécrites sont les mêmes.
- **Ce qu'elle a changé (P24-204, 31/12).** Avant, le GUID dérivait du `path` : un nœud déplacé dans l'arbre changeait de GUID, et l'importeur en créait une **seconde** entité, l'ancienne restant en place avec `ClearEntities = None` (CALCULÉ, à partir de la règle LUE) ; les deux portaient alors le même `Pk`. Depuis P24-204 le GUID dérive de la clé : `MD5("Dnn2sxc|Fallacy|key|<Pk>")`. Un nœud déplacé garde donc son GUID, et le ré-import le met à jour au lieu de le dupliquer (éprouvé par `Moving_A_Node_Keeps_Its_Identifier`, `Dnn2sxcRelationCultureContractTests`). Un compte des `Pk` en double après chaque import reste utile : deux rangées du CSV portant la même clé donneraient le même GUID.
- **Type du champ : `String`.** Décision de coordination du 23/12, révisable par l'owner. C'est le type de `Proposition.Pk`, qui reçoit aussi le GUID d'un scénario : les deux se comparent sans conversion. Et la clé `0` existe, c'est la racine : lue comme un nombre, une clé absente peut se confondre avec elle (SUPPOSÉ pour 2sxc, non testé) ; lue comme un texte, non.
- **Les scénarios** : leur clé vient de la colonne `guid` du CSV (18/12, #2628). C'est le grain P24-146 (#2581) qui l'écrit dans `ScenarioGuid`. La racine et les 28 groupes n'en portent pas : ils n'ont pas de rangée au CSV. Ce plan ne porte que sur les sophismes ; l'import des scénarios attend ce grain.

## 6. Ce que fait l'importeur (LU)

Code lu à la révision `5483675d8bcde3b8495165eca3ee1772890c938f` du dépôt `2sic/eav-server`, dernier commit avant l'étiquette `v22.01.00`. **Rien de ce qui suit n'a été exécuté.** Les chemins sont relatifs à la racine de ce dépôt.

| Étape | Ce que fait le code | Où |
|---|---|---|
| Refus avant lecture | Le type de contenu nommé n'existe pas : erreur `InvalidContentType`. | `ToSic.Eav.Work/ImportExport.Sys/XmlList/ImportListXml.cs` l.79-84 |
| Racine | Le document doit avoir une racine `SexyContentData`. Sinon, exception. | `ImportListXml_XmlHandling.cs` l.58-66 |
| Type du fichier | L'attribut `Type` du premier bloc doit égaler le nom du type sans caractère spécial. Sinon, `InvalidContentType`. | l.80-90 |
| Langues admises | Les langues **actives** de la zone. | `ToSic.Eav.WebApi/WebApi.Sys/ImportExport/ContentImportApi.cs` l.86-90 |
| Langue d'un bloc | Elle n'est pas admise : erreur `InvalidLanguage`, le bloc est sauté. | `ImportListXml.cs` l.156-165 |
| Une langue par GUID | Chaque GUID doit porter toutes les langues admises. Sinon, `MissingElementLanguage`. | `ImportListXml_XmlHandling.cs` l.33-41 |
| Attributs lus | Seuls les attributs **du type**. Un élément du fichier qui n'est pas dans le type n'est pas lu. | `ImportListXml.cs` l.173-177 |
| Élément absent ou `[]` | Rien n'est écrit pour cet attribut. | l.179-181 |
| Élément vide (`<X />`) | Passe par le chemin de conversion d'une valeur normale ; le résultat dépend du type et n'a pas été testé. | l.183-190, puis le chemin des valeurs |
| Reconnaissance | Par `EntityGuid` seulement. Une entité reconnue est réenregistrée sous le même `EntityId`. | `ToSic.Eav.ImportExport/ImportExport.Sys/ImportService.cs` l.313-327 |
| Fusion | Un attribut présent dans le fichier **remplace entièrement** l'ancien. Un attribut du type absent du fichier est **conservé**. | `ToSic.Eav.Persistence/Eav.Data.Sys.Save/EntitySaver.cs` l.66-68, l.129-137 |
| Publication | L'état issu de l'import peut remplacer celui de l'entité existante ; vérifier notamment les brouillons avant tout essai. | `EntitySaver.cs` l.83-86, l.129-146, l.288-304 |
| Langue principale | Si le fichier porte des langues : la zone doit en avoir, la langue principale du site doit en faire partie. Sinon, exception, et rien n'est écrit. | `EntitySaver.cs` l.108-116 |
| Lot | 1 408 entités tiennent en un seul lot (seuil 25 000), écrit dans **une transaction**. | `ImportService.cs` l.45-46, l.155-176 |
| Erreur de lecture | Toute erreur du journal arrête tout : **rien n'est écrit**. | `ImportListXml.cs` l.327-331 |
| Relations | Écrites dans un second temps du même lot. Une cible créée dans le lot est trouvée ; un GUID introuvable donne une cible vide, sans message. | `ToSic.Eav.Repository.Efc/Sys.DbParts/DbRelationship.cs` l.87-116 |
| Relations déjà là | Celles de l'attribut importé sont retirées, puis réécrites. Un second passage ne fait pas de doublon. | `DbRelationship.cs` l.22-53 |
| Cache | Purgé après l'import. | `ContentImportApi.cs` l.74-77 |

Cinq précisions qui comptent pour ce fichier :

- **Une relation ou une valeur non textuelle écrite dans plus d'une langue fait refuser le fichier** (MESURÉ par ai-01, #136 c.8221825075 ; P24-204). Le fichier du 23/12 portait `Parent` dans les huit langues : l'import rendait `400, An item with the same key has already been added`. Même refus pour une valeur présente en fr-FR et vide ailleurs ; `[]` ailleurs ou l'élément absent sont acceptés. Depuis P24-204, l'exporteur n'écrit `Parent`, `Card`, `Order`, `Category` et `Subcategory` que dans le bloc fr-FR, absent ailleurs (passe finale `KeepNonTextValuesInTheRelationCultureOnly`, `Dnn2sxcTaxonomyExporter.cs`). Les champs texte gardent leurs huit langues.
- **La condition sur les langues est une égalité.** Chaque GUID du fichier porte ses 8 langues. Le contrôle « une langue par GUID » ne passe que si **toute langue active de la zone figure dans le fichier** (sinon `MissingElementLanguage`). Et un bloc dont la langue n'est pas active donne `InvalidLanguage`. Les deux sont des erreurs, et une erreur veut dire rien écrit. Il faut donc : **langues actives de la zone = les 8 langues du fichier**. La zone a-t-elle fr-FR ? Le document du 30/11 n'en liste que 7, sans fr-FR (RAPPORTÉ, à re-mesurer).
- **Un élément que le type ne déclare pas est perdu sans un mot.** L'importeur parcourt les attributs **du type**, et cherche chacun dans le bloc (`ImportListXml.cs` l.173-177). Un élément du bloc sans attribut du même nom n'est jamais lu : ni erreur, ni ligne de journal. L'aperçu natif ne le montre pas non plus : `AttributeNamesNotImported` liste l'inverse, les attributs du type absents du fichier (`ImportListXml_Stats.cs` l.20-28). C'est le cas de `Pk` tant que le type `Fallacy` ne le déclare pas : l'import réussirait, avec les bons comptes, et aucune entité n'aurait sa clé. Seul l'instrument le voit : `report`, ligne `content_type.export_elements_absent_from_type`. La réparation existe : déclarer le champ, puis rejouer le même fichier (les entités sont reconnues par GUID) ; mais c'est un second import en production, évitable.
- **« Élément vide » n'est pas le marqueur de vide.** L'exporteur transforme son marqueur interne `[]` en chaîne vide avant sérialisation (`StripEmptyMarkers`, `Dnn2sxcTaxonomyExporter.cs`) ; l'importeur ignore un élément dont le contenu littéral est `[]`. Il ne lit l'élément que s'il existe ; quand il existe et qu'il est vide, il le transmet à la conversion : le résultat n'est pas établi pour chaque type. Ici, aucun bloc ne porte `[]` : les absents sont des éléments manquants.
- **Le type de `Parent` décide de la forme de l'arbre.** Les relations ne s'écrivent que pour un attribut de type `Entity` (`DbRelationship.cs` l.258-266). Si `Parent` est un `String`, la valeur est stockée comme du texte et l'arbre n'existe pas dans la base. À mesurer (section 8).

## 7. Ce qui est écrasé, ce qui est retiré

L'import de contenu prend un réglage `ClearEntities` à deux valeurs : `None` et `All`.

| | `ClearEntities = None` | `ClearEntities = All` |
|---|---|---|
| Entités du fichier absentes de l'application (≈ 1 405) | **Créées**, publiées. | Idem. |
| Entités reconnues par GUID (≈ 3) | **Réécrites** : mêmes `EntityId`, mêmes GUID. | Idem. |
| Attributs présents dans le fichier | L'ancienne valeur est remplacée, pour toutes les langues du fichier. | Idem. |
| Attribut du type absent du fichier (aucun pour `Fallacy` depuis P24-204 : `Order` est écrit) | Conservé. | Conservé. |
| Anciennes entités hors du fichier (≈ 1 010) | **Rien** : elles restent. | **Retirées** avant l'import. |
| Si l'import échoue ensuite | Rien n'a été écrit. | **Le retrait est déjà fait.** |

- Avec `None`, l'application passerait de 1 013 à ≈ 2 418 entités de type `Fallacy` (CALCULÉ sur des chiffres RAPPORTÉS). Les anciennes gardent un nom français **sans langue** : elles s'affichent dans toutes les langues. C'est pourquoi la vue de l'explorateur (P23-55) ne doit pas être servie sans filtre entre les deux temps.
- Avec `All`, le retrait a lieu **avant** l'import et **hors de sa transaction** (`ImportListXml.cs` l.335-344). Une entité référencée peut néanmoins être retirée : le chemin de suppression désactive la référence entrante en conservant le GUID externe (`ToSic.Eav.Repository.Efc/Sys.DbEntities/DbEntity_delete.cs` l.54-69). Les conséquences pour les consommateurs doivent être mesurées avant retrait. Le retrait prépare aussi des entrées d'historique (`ToSic.Eav.Work/Apps.Sys/Work/Entity/WorkEntityDelete.cs` l.73-74, l.91-121).

## 8. Ce qu'il faut mesurer avant (W2-34), et les refus possibles

web2 joue l'instrument en production, en lecture seule, et publie la sortie. Puis il compare avec ce plan.

| À mesurer | Attendu | Si différent |
|---|---|---|
| GUID communs (`guid_key.common`) | 3 | Ce ne sont pas les 3 de 2021 : relire la liste 01 avant tout geste |
| Entités à réécrire, à créer | 3, 1 405 | La recommendation des deux temps change de comptes, pas de forme |
| Langues actives de la zone | les 8 du fichier, fr-FR comprise | `InvalidLanguage` ou `MissingElementLanguage` : **l'import refuse tout** |
| Nom du type | `Fallacy` | `InvalidContentType` |
| Attribut `Parent` | type `Entity` | Type `String` : l'arbre n'est pas écrit en base |
| `Card`, `Date`, `Difficulty` | type connu | Les éléments vides passent par conversion ; résultat à vérifier (section 4) |
| `content_type.type_attributes_absent_from_export` | `[]` | Un attribut du type absent du fichier sera conservé sur les 3 réécrites (depuis P24-204, `Order` est dans le fichier : la liste est vide) |
| `content_type.export_elements_absent_from_type` | `[]` | Un élément du fichier sera perdu sans message. `['Pk']` : W2-70 n'est pas passé, **ne pas importer** |
| Attribut `Pk` (`content_type.attributes`) | type `String` | Le relire avec ai-01 avant l'import (section 5.4) |

Deux points que l'instrument **ne voit pas**, et que web2 doit lire par ailleurs :

- **La langue par défaut du site.** Elle doit être l'une des langues de la zone. Sinon, exception à l'enregistrement, rien n'est écrit (LU, `EntitySaver.cs` l.108-116 ; la langue principale vient du site, `EavImportExportEnvironmentBase.cs` l.26, l.42-54).
- **Le point d'entrée et la taille du corps.** L'API est un `POST` qui reçoit le fichier en base64 (`ContentImportApi.cs` l.44-81). Le corps ferait ≈ 8 285 984 caractères (CALCULÉ). Le dialogue d'administration de 2sxc 22.01 qui l'appelle, et la limite de taille de requête du site, ne sont **pas vérifiés** par cette lane.

**L'essai à blanc est le juge.** L'API a un aperçu qui ne écrit rien (`XmlPreview`, l.44-66). Ses comptes doivent être égaux à ceux de l'instrument :

| Aperçu 2sxc | Instrument | Attendu |
|---|---|---|
| `AmountOfEntitiesCreated` | `guid_key.entities_to_create` | 1 405 |
| `AmountOfEntitiesUpdated` | `guid_key.entities_to_update` | 3 |
| `AmountOfEntitiesDeleted` | `guid_key.db_guids_not_in_export` | 1 010, et seulement avec `ClearEntities = All` |
| `DocumentElementsCount` | `keys.blocks` | 11 264 |
| `LanguagesInDocumentCount` | `len(keys.languages)` | 8 |
| `AttributeNamesNotImported` | `content_type.type_attributes_absent_from_export` | `[]` |

Si l'aperçu et l'instrument ne sont pas d'accord, on s'arrête : l'un des deux se trompe, et on ne sait pas lequel.

**Cette section a été jouée le 03/12/2026**, en lecture seule, sur l'installation servie : les lignes attendues à cette date sont **toutes conformes** (les deux lignes sur `Pk` datent du 23/12 et ne sont pas encore jouées ; le type avait 14 champs le 06/12, sans `Pk`), les deux points que l'instrument ne voit pas (langue par défaut du site, taille du corps) sont lus, et l'instrument a été corrigé au passage — il cherchait le type par `StaticName`, que l'installation servie remplit d'un GUID, le nom étant dans `Name`. Sortie, verdict et reproduction : [`136-p23-60-w234-comptes-2026-12-03.md`](136-p23-60-w234-comptes-2026-12-03.md). Depuis le 31/12 (P24-204), l'export écrit `Order` : la ligne `type_attributes_absent_from_export` attend désormais `[]` (l'export du 23/12, qui ne le portait pas, rendait `['Order']`). Ce point n'a pas été rejoué sur l'installation servie.

## 9. Recommandation, alternatives, décision attendue

### 9.1. Recommandation de la lane : deux temps

**Temps 1 proposé — importer le fichier tel quel, avec `ClearEntities = None`.** Rien n'est retiré ; les nombres de créations et de mises à jour restent à confirmer. Ce geste modifie aussi les entités reconnues : ne pas l'exécuter avant d'avoir éprouvé une restauration complète en préproduction et obtenu les autorisations applicables.

**Temps 2 — retirer les anciennes entités hors du fichier** (≈ 1 010). **C'est ce geste qui demande l'accord de l'owner.** La lane recommande de le faire par un **second import de contenu du même fichier, avec `ClearEntities = All`** : même outil, même fichier, un seul geste. Les 1 408 entités du Temps 1 sont reconnues par GUID et réécrites, pas dédoublées.

Pourquoi dans cet ordre : au Temps 2, si l'import échoue après le retrait, les 1 408 entités du Temps 1 sont toujours là. Un import unique avec `All`, sur une application qui ne les contient pas encore, laisserait l'application **vide** de sophismes en cas d'échec.

**Décision attendue** : l'owner dit oui ou non au retrait des ≈ 1 010 anciennes entités (Temps 2). Sans réponse, le Temps 2 attend. Le Temps 1 reste lui-même subordonné aux vérifications et autorisations ci-dessus ; s'il est exécuté, les deux jeux coexistent. Ai-01 porte cette question.

### 9.2. Alternatives, non recommandées

- **Fichier dérivé portant le GUID de l'ancienne entité**, pour les paires anciennes ↔ nouvelles sans ambiguïté (liste 04). Cela mettrait à jour les anciennes en place. La lane ne le recommande pas maintenant : il faudrait choisir une règle pour les 85 noms en collision, et l'effet d'un changement de GUID sur une entité existante n'a pas été lu.
- **Des GUID stables par `pk` dans l'exporteur.** Hors périmètre : c'est un changement de code de l'exporteur, pas un plan d'import.

## 10. Conditions à réunir avant tout import

1. W2-34 a joué l'instrument et ses comptes sont ceux de la section 8.
2. Les 8 langues sont actives dans la zone, fr-FR comprise. Si fr-FR manque, **on ajoute la langue d'abord** : c'est un geste d'administration 2sxc, par web2, à annoncer avant.
3. La langue par défaut du site est l'une des langues de la zone.
4. L'aperçu natif (`XmlPreview`) rend les comptes de la section 8.
5. La sauvegarde de la section 11 bis est faite et vérifiée lisible.
6. Le point d'entrée et la limite de taille du corps sont connus. À défaut, web2 passe par un fichier plus petit ou par un autre chemin, **après l'avoir dit** : la lane n'a vérifié aucun des deux.
7. La préprod a reçu le même geste, et la vue de l'explorateur y a été regardée (section 13).
8. **Le type `Fallacy` déclare `Pk`** (W2-70, par web2, après feu vert nommé), et `report` rejoué ensuite rend `export_elements_absent_from_type = []`. Même règle pour `Virtue` et `Scenario` avant leur propre import. Pour `Scenario`, la même condition couvre **le renommage de l'attribut `Smooth talker` en `SmoothTalker`** (décidé le 29/12 par ai-01 — RAPPORTÉ — et porté par web2 dans le plan de pose de W2-70, sous feu vert nommé). MESURÉ sur l'export des scénarios (`128fa0a0`) : l'élément `SmoothTalker` y est écrit sur 1 560 blocs, vide sur les 224 blocs de nœuds de groupe, parce qu'un nom d'élément XML ne peut pas porter d'espace. RAPPORTÉ (fiche P24-191, section 6) : le type déclare aujourd'hui `Smooth talker`, donc l'importeur perdrait le baratineur sans un mot (section 6).

## 11. Instrument : le script des comptes

`tools/136-p23-60-counts.py` (Python, bibliothèque standard seule). **Il n'ouvre aucune connexion et ne lit aucune chaîne de connexion.**

| Commande | Ce qu'elle fait | Qui |
|---|---|---|
| `sql` | Écrit six `SELECT` et rien d'autre, pour SQL Server ; le dialecte SQLite sert aux tests internes. | web2 |
| `keys` | Les comptes du fichier committé (section 4 et 5.2). Sans base. | tous |
| `pk` | La clé du CSV sur chaque bloc des exports Fallacies et Virtues, et sa jointure avec le CSV (section 5.4). Sans base. | tous |
| `report` | Compare des lignes de base exportées en JSONL avec le fichier, et rend les comptes des sections 7 et 8. | web2 |
| `compare` | Dit si deux exports de lignes sont identiques, ligne à ligne. | web2 |

- **Six `SELECT`** : `app`, `dimensions`, `attributes`, `entities`, `values`, `names`. Les noms de tables et de colonnes sont ancrés sur le modèle de données à `5483675d` (`ToSic.Eav.Persistence.Efc/EavDbContext.cs` l.69-99). La liaison entre les DLL installées en production et cette révision n'est **pas démontrée**.
- **Une garde** refuse toute instruction qui n'est pas un `SELECT` (`assert_select`).
- **Les langues d'une zone** sont les lignes de dimension rattachées à la racine des cultures (`EfcZoneLoaderService.cs` l.42-45). La racine elle-même n'est pas une langue et n'est pas une anomalie.
- **Codes de sortie** : `report` rend 0 (rapport imprimé), 1 (entrée illisible ou incohérente), 2 (rien mesuré : aucune entité du type dans l'application). `compare` rend 0 (identiques), 3 (différents), 1 (entrée incohérente).
- **Listes** (`report --lists <dossier>`) : 01 entités à réécrire par GUID, 02 entités à créer, 03 anciennes hors du fichier, 04 paires de noms, 05 noms en collision partagés, 06 valeurs que l'import remplacera, ligne par ligne.
- **Le type est cherché par `StaticName` ou par `Name`** : l'installation servie remplit `StaticName` d'un GUID pour un type créé par l'administration, et porte le nom dans `Name`. Un rapport qui ne lit qu'une des deux colonnes sort en code 2 sans rien mesurer.
- **Autotest** : `tools/test_136-p23-60-counts.py`, 38 cas sur une base SQLite fictive, dont les chiffres du fichier committé et un contrat qui les compare ligne par ligne aux tableaux de ce plan. `--self-test` applique 22 mutants de l'outil ; les 22 doivent être attrapés. Les deux tournent dans le workflow Python (job `p23-60-import-counts`).

## 11 bis. Sauvegarde

Trois couches, toutes **avant** l'import, toutes par web2 :

1. **Export natif 2sxc de l'application 60** (le dialogue d'administration). C'est la sauvegarde demandée par la case.
2. **Une sauvegarde complète restaurable**, réalisée et éprouvée par web2 selon la procédure autorisée. Les six exports JSONL et la liste 06 sont des inventaires complémentaires : ils ne contiennent pas toutes les valeurs ni les relations et ne constituent pas une sauvegarde complète.
3. **Les listes 01, 02, 03 et 06**, qui disent ce qui sera créé, réécrit et retiré.

Critère de réussite de la sauvegarde : les fichiers existent, se rouvrent, et `report` rend les mêmes comptes sur la copie que sur la lecture directe.

## 12. Retour arrière

| Après quel geste | Que faire | Portée |
|---|---|---|
| Temps 1 | Retirer les entités de la liste 02 (les créées). | Annule tout le Temps 1, sauf les 3 réécrites |
| Temps 1, pour les 3 réécrites | Restaurer leurs valeurs depuis une sauvegarde complète éprouvée ; la liste 06 ne contient que des comptes. | Procédure à établir et tester par web2 |
| Temps 2 | Réimporter la sauvegarde de l'application. | Recrée les entités retirées |

- **Réimporter l'export de l'application par le chemin étudié ne garantit pas de remettre les valeurs écrasées** (LU). Ce chemin laisse les attributs existants tels quels (`ToSic.Eav.ImportExport/ImportExport.Sys/Zip/ZipImport.cs` l.218-227 ; `XmlImport/XmlImportWithFiles_Xml.cs` l.17, l.75 ; puis `EntitySaver.cs` l.94-102). La restauration des entités manquantes et de leurs relations doit être éprouvée ; les exports de comptage ne suffisent pas à restaurer les valeurs.
- **Après le Temps 2**, un réimport recrée les ≈ 1 010 entités par GUID. Leurs `EntityId` seront peut-être différents : SUPPOSÉ, non lu.
- **Depuis l'historique 2sxc** : le retrait écrit une entrée d'historique par entité (section 7), mais la lane n'a pas lu comment on la rejoue. **Non établi.**
- **Critère de fin** : comparer l'état restauré à la sauvegarde initiale, y compris valeurs, dimensions et références entrantes. `compare` est une aide sur ses six jeux de lignes seulement : il ne couvre ni les relations ni nécessairement des identifiants recréés. Une procédure de restauration complète et sa vérification restent à éprouver avant import.

## 13. Répétition sur la préprod d'abord

1. Sauvegarde, `report` avant (avec les listes).
2. Aperçu natif, comparé à l'instrument.
3. Temps 1, puis `report` après et `compare`. Compter les `Pk` distincts des entités du fichier : 1 408 attendus (critère 5 de #2581 ; le `SELECT` de ce compte n'existe pas encore, section 14).
4. Regarder la vue de l'explorateur (P23-55) : les 8 langues, l'arbre, les fiches. Le verdict visuel appartient à ai-01.
5. Temps 2 sur la préprod seulement si l'accord de l'owner est là ; sinon on s'arrête et on publie les comptes.

## 14. Limites : ce qui n'est pas établi

- **Aucun import n'a été exécuté**, ni par cette lane ni sur la préprod. Tout le comportement de l'importeur est lu dans la source, à une révision dont le lien avec les DLL installées n'est pas démontré.
- **Les comptes côté application sont rapportés**, du 30/11, sur la préprod. La production peut différer.
- **Les valeurs vides** sur `Card`, `Date`, `Difficulty` (6 blocs) : ce que devient une chaîne vide dans un attribut booléen, date ou nombre n'est pas établi. Les échecs de conversion sont avalés en valeur brute (`ValueAssembler.cs` l.79-106).
- **La transaction** (`DoInTransaction`) n'a pas été lue. Qu'une exception pendant l'enregistrement annule tout le lot est SUPPOSÉ.
- **Le point d'entrée d'interface dans 22.01 et la limite de taille du corps** ne sont pas vérifiés.
- **La forme des valeurs fr-FR** dans l'application : avec ou sans ligne de dimension. À mesurer par W2-34 (`attribute_dimensions`).
- **L'appariement sur le nom anglais** n'est pas calculé par l'instrument.
- **La clé en base après l'import** (critère 5 de #2581) : aucune des six requêtes ne lit la **valeur** de `Pk`. L'instrument de ce compte reste à écrire avant l'import.
- **Le versionnage** des entités (`Process6Versioning`) n'a pas été lu.

## 15. Correction d'une phrase du document du 30/11

`136-explorateur-sophismes-app-data-2026-11-30.md`, section 5, point 1, disait que l'attribut `Link` serait apporté par cet import. C'est faux : le fichier committé ne contient aucun élément `Link` (MESURÉ, 0 bloc sur 11 264), et le type n'a pas cet attribut (RAPPORTÉ). Cet import apporte les dimensions de langue, pas de lien externe. Une fois `Link` ajouté au type et à l'export, un second import de contenu, reconnu par GUID, pourra l'apporter sans toucher au reste.

## 16. Fichiers

- `tools/136-p23-60-counts.py` — le script des comptes
- `tools/test_136-p23-60-counts.py` — ses 38 cas et ses 22 mutants
- `2581-p24-121-export-cle-pk-2026-12-17.md` — la clé `Pk` dans l'export, et la commande `pk`
- `136-p23-60-w234-comptes-2026-12-03.md` — la sortie de W2-34 jouée sur l'installation servie, comparée à la section 8
- `Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/2sxcContentExport_Argumentum_Fallacies_0.0.1.xml` — le fichier à importer
- `Generation/Converters/Argumentum.AssetConverter/Dnn2sxc/Dnn2sxcTaxonomyExporter.cs` — l'exporteur qui l'écrit
- `136-explorateur-sophismes-app-data-2026-11-30.md` — l'état de l'application 60 au 30/11
