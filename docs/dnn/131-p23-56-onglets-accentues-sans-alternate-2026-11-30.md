# #131 — P23-56 : les deux onglets accentués n'avaient aucun `rel=alternate`

Grain P23-56 du bilan de #131. Date : 2026-11-30. Auteur : po-2023.

## Ce qui était observé

Sur le site public, `/Règles` (onglet 152) et `/Téléchargements` (onglet 150) sortaient
**0** lien `rel="alternate" hreflang`, en `fr` comme en `en`, alors que `/` et
`/Argumentation` en ont 9. Même peau, même variante, sur toutes les pages : le défaut
n'était donc pas dans la peau mais dans ce que la peau reçoit pour ces deux pages.

## Cause (mesurée)

La peau n'émet les alternate que sur une « vue nue » : quand le chemin demandé est égal
au chemin de l'URL de la culture courante. Les deux membres étaient comparés tels quels,
et ils n'arrivent pas sous la même forme :

- IIS remet le chemin de la requête **décodé** : `/Règles` ;
- `new Uri(url).AbsolutePath` le remet **codé en pourcentage** : `/R%C3%A8gles`.

Vérifié sur .NET Framework et sur .NET 8 : `new Uri("https://x/Règles").AbsolutePath`
rend `/R%C3%A8gles`. L'égalité tombe donc en faux sur les seuls onglets dont le nom porte
un accent — les deux qui manquaient. Les URL que DNN compose lui-même sont décodées
(sitemap `https://www.argumentum.games/Règles`, sélecteur de langue `…/ar/Règles`), donc
l'écart vient du `Uri`, pas de DNN.

## Correctif

Dans `theme-body.ascx` (émetteur), les deux membres sont passés par un même helper avant
la comparaison :

- `DecodedForComparison(v)` = `Uri.UnescapeDataString(v).Normalize()` ;
- appliqué à `requestPath.TrimEnd('/')` et à `currentUrl.TrimEnd('/')`.

La forme décodée ne sert **qu'à la comparaison**. Aucune URL écrite dans la page ne passe
par ce helper : `tabPath` et la composition des hreflang sont inchangés. La normalisation
Unicode et le comportement sous IIS en expression régulière sont **supposés** et couverts
par le banc, pas observés dans un navigateur.

## Prouvé par quoi

| Affirmation | Instrument | Résultat (2026-11-30) |
|---|---|---|
| Un onglet accentué est lu comme vue nue, requête décodée ou codée | `2435-alias-choice-harness.ps1`, clé `ACCENT` (texte de l'émetteur coupé de la peau, compilé par le compilateur C# 5 interne) | `cases=9\|failures=0` |
| La règle d'avant reproduisait le défaut | même banc, clé `ACCENT-OLD` | `old_bare=false\|new_bare=true` |
| Sans décodage le défaut revient | mutant `return value;` | `RESULT\|FAIL\|accent\|cases=9\|failures=4`, rc 1 |
| La forme du source est la bonne | `SkinHreflangContractTests` (prédicats + mutants + banc) | 26/26 |

## Ce que ce correctif ne fait pas

- **Il n'est pas servi** : la peau de production est inchangée. Déploiement = web2.
- **Aucun verdict navigateur** : lire les alternate sur `/Règles` et `/Téléchargements`
  dans les 8 langues après déploiement = ai-01.
- Ne touche pas à la liste des onglets, ni aux alias, ni aux URL elles-mêmes.

## Incident de CI (#2445, première poussée)

Vert sur mon poste, rouge sur le runner (3 tests, `Build` en Debug et en Release). Le banc
n'a pas de BOM, et Windows PowerShell 5.1 lit un fichier sans BOM avec la page de codes ANSI
de la machine : 65001 chez moi (lecture juste), 1252 sur le runner. Les littéraux accentués
de mes cas y étaient déformés, et le cas « accent combinant » (U+0300) n'existe pas en 1252.
Reproduit chez moi en relisant le script comme le runner le fait : `failures=1` sur la
première poussée, `RESULT|OK` après correction. Les caractères accentués des cas sont
désormais écrits en échappements C# (`è`, `é`, `̀`).

## Fichiers

- `DNNPlatform/Portals/_default/Skins/2shineBS5/controls/theme-body.ascx` — émetteur.
- `docs/dnn/2435-alias-choice-harness.ps1` — deux coupes, `TabPath`, `Bare`, `Accent`, `AccentOld`.
- `Generation/Converters/Argumentum.AssetConverter.Tests/SkinHreflangContractTests.cs` —
  prédicat `DecodesBothSidesBeforeComparing`, 2 tests de comportement, 2 littéraux mis à jour.
