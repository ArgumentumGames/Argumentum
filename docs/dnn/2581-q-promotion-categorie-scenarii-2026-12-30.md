# Q-PROMOTION — la catégorie de « La promotion ratée » suit celle de ses 30 sœurs (#2581)

**Grain du 30/12/2026 (décision du mainteneur du 29/12, relayée par ai-01).**

## 1. Ce que la décision dit

`Q-PROMOTION`, ouverte au registre le 29/12 et tranchée le 29/12 (réponse reçue à 23:13:00Z, relayée par ai-01) : « **oui**, “La promotion ratée” passe à “vie professionnelle”, dans les 8 langues ».

La rangée `4.2.7` du CSV des scénarios portait, **seule** parmi les 31 rangées de sa famille, une étiquette de famille différente de celle de ses 30 sœurs — dans les **8 langues** de la même façon (ce n’est donc pas un défaut de traduction). Le chemin (`4.2.7`) fait la hiérarchie et n’est pas en cause : c’est l’**étiquette** qui était fausse. La décision aligne l’étiquette sur la majorité.

C’est une **correction de contenu d’une carte**, hors de la portée d’un agent tant que le mainteneur n’a pas tranché : elle est appliquée ici **sur décision**, et rien d’autre n’est touché.

## 2. Ce qui a été fait

**Huit cellules, une seule rangée** : les colonnes de libellé de **famille** de la rangée `4.2.7` — `catégorie`, `category`, `category_ru`, `category_pt`, `category_ar`, `category_es`, `category_zh`, `category_fa` — prennent la valeur majoritaire de leurs 30 sœurs. Les valeurs ne sont pas recopiées de l’écran : elles sont **lues dans le fichier** par un instrument, qui calcule la majorité sur les 30 sœurs et l’affecte à la rangée cible.

Les huit libellés de **groupe** de la même rangée (`sous-catégorie`, `subcategory`, `subcategory_ru`, …) sont **déjà conformes** : la rangée porte « relations au travail » / « Workplace relations » / « Отношения на работе » / « relações no trabalho » / « العلاقات في العمل » / « relaciones laborales » / « 职场关系 » / « روابط در محیط کار », le groupe que comptent **7 autres rangées** de la famille 4. L’instrument le vérifie et **ne les touche pas**.

| | Avant | Après |
|---|---|---|
| `git diff --numstat` | — | **1 / 1** (une rangée ; les fins de ligne CRLF sont intactes) |
| Cellules modifiées | — | **8**, toutes sur la rangée `4.2.7` (ligne 102 du fichier) |
| Fichier | 564 320 o, sha256 `03a4bbe44355862d6e74a2c5548fdf76574fa4c92b0e9739644b320d553e9271` | 564 361 o, sha256 `dd4197b3057b91ac6d208ffb97813b50c51770f83bd9860b64c36c00208518bc` |

Le **témoin de round-trip** : le CSV, relu puis réécrit sans aucune modification, redonne **les mêmes octets** (même sha256) — c’est ce qui autorise l’écriture du fichier modifié sans réécrire les fins de ligne ni le quoting des autres cellules.

## 3. Ce que la correction ne touche pas

**L’export 2sxc est inchangé**, et c’est mesuré, pas supposé :

- le CSV des scénarios n’est pas l’export ; dans l’export, `Category` et `Subcategory` sont des **GUID**, pas des libellés — le libellé de la rangée n’y entre pas ;
- la seule occurrence de « Personal life » dans l’export est le **nœud de la famille 7** (en-US), que rien ne change ;
- le contrat `Regeneration_Matches_The_Committed_Export_Byte_For_Byte` (une théorie par taxonomie) rejoue l’export et le compare à l’octet près : **vert**.

**Le test d’épinglage a vu la correction venir**, comme prévu : `The_Label_Is_Constant_On_Every_Path_Except_The_Pinned_Ones` (hérité de la PR #2805, §7) épinglait les deux rangées minoritaires. Après la correction du corpus, il **rougit**, et c'est **compté par rejeu** (30/12 : le fichier de test de `master` posé sur le CSV corrigé, puis retiré **par copie** — sha256 du fichier identique avant et après, arbre propre) : **1 cas rouge sur 19** dans sa classe (filtre `FullyQualifiedName~Dnn2sxcScenariiExportContractTests` : 18 réussis, 1 non réussi, code de sortie 1) et **1 rouge sur 92** avec le filtre large `FullyQualifiedName~Scenarii` (91 réussis, 1 non réussi). Le cas rouge est l'assertion de la famille « 4 », qui ne porte plus deux étiquettes. *(Correction du 30/12, après la contre-revue de web2 : cette ligne annonçait « 1 échec sur 90 cas » — un compte que ni la classe (19 cas) ni le filtre large (92 cas) ne reproduit, et dont je n'ai pas retrouvé le relevé d'origine ; il est remplacé par les comptes mesurés ci-dessus.)* — le test est mis à jour dans le même mouvement :

- la famille « 4 » porte désormais **une seule étiquette** dans les 8 langues : les deux assertions sur la famille passent à « vide » ;
- le groupe « 7.2 » **porte encore deux étiquettes** et la rangée `7.2.1` reste la minoritaire : elle est **épinglée**, en attendant `Q-MUFFIN` ;
- le test est **renommé** (`…_Except_The_Pinned_Ones`, au singulier) : son nom disait « two », il n’en reste qu’une ;
- **les remarques de classe** du fichier sont alignées sur ce renommage (remarque de la contre-revue de web2, 30/12) : elles disaient « les **deux** rangées » et portaient un `<see cref>` vers l’ancien nom du test — une référence morte, que le compilateur ne signale pas ici (le projet de tests ne produit pas de fichier de documentation) ; elles disent « la rangée » et visent le nom actuel.

**La suite complète est verte sur le corpus corrigé** : `dotnet test` du projet de tests — **réussis 5230, échecs 0, ignorés 6, total 5236**, code de sortie **0** (2 min 26 s). C’est le même instrument qui avait rougi avant la mise à jour du test : c’est le **fait** qui a changé, pas la mesure.

## 4. Ce qui n’est **pas** fait

- **`Q-MUFFIN` (a)** — le déplacement de « Le muffin au cannabis » (`7.2.1`) dans « famille et enfance » : grain **dédié**, il change le chemin, les coordonnées et l’export.
- **`Q-REMARQUES` (b)** — les trois dernières corrections de remarque : grain dédié, sur le CSV des sophismes.
- **La régénération des cartes imprimées** : le PDF de « La promotion ratée » affichera désormais « vie professionnelle » dans les 8 langues. La régénération demande CardPen et Chromium : elle n’est pas jouable sur ce poste, elle est **annoncée**, pas faite.
- **Le site** : rien n’y est posé. L’export 2sxc est inchangé, donc l’arbre du site est inchangé.
- **`Cards/Scenarii/Archive/2022/`** : c’est la référence imprimée, elle n’est pas modifiée.

## 5. L’ordre de fusion

**Cette pull request d’abord**, puis **#2805** : la fiche de #2805 nomme le test d’épinglage et décrit les deux anomalies du §7 ; elle est mise à jour dans le même mouvement, pour qu’elle soit juste au moment où elle fusionne.

## 6. Les commandes qui re-mesurent

```bash
# la famille 4 (31 rangées) : un seul libellé par langue, et le groupe de 4.2.7
python -I - <<'PY'
import csv, io, collections
p = "Cards/Scenarii/Argumentum Scenarii - Cards.csv"
rows = list(csv.reader(io.StringIO(open(p, encoding="utf-8").read(), newline="")))
h, data = rows[0], rows[1:]
col = {c: i for i, c in enumerate(h)}
fam = [r for r in data if r[col["path"]].startswith("4.")]
for c in ("catégorie","category","category_ru","category_pt",
          "category_ar","category_es","category_zh","category_fa"):
    k = dict(collections.Counter(r[col[c]] for r in fam))
    print(c, len(k), "libellé(s) sur", len(fam), "rangées ->", list(k))
tgt = next(r for r in fam if r[col["path"]] == "4.2.7")
print("4.2.7 ->", tgt[col["sous-catégorie"]], "/", tgt[col["subcategory"]])
PY

# le contrat d'export, octet pour octet
dotnet test "Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj" \
  --filter "FullyQualifiedName~Dnn2sxc"

# le test d'épinglage
dotnet test "Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj" \
  --filter "FullyQualifiedName~The_Label_Is_Constant"
```
