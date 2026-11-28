# #2398 — les deux signatures du journal de `/Amis`, reproduites par le compilateur C# 5 intégré face à 2sxc 22

**Mesures en lecture seule, 2026-11-28 de 22:30Z à 23:05Z, sur la préproduction**
(`D:\Dev\Argumentum\DNNPlatform`, arbre servi de `dnn.argumentum.myia.io`) — rédaction close à 23:04Z
(commit `dd1b0700`) ; complément à 23:12Z (§3.4, §4, §10 : l'identité des gabarits entre prod et préprod
n'est **pas écartée**, elle n'est **pas relevée**).
Aucune écriture sur la préprod ; aucune sur la production ; aucun `web.config` réel copié, ni exécuté.

Répond aux deux volets du dispatch : *« relevé en lecture seule de la préproduction (Roslyn, CodeDom,
`ToSic.*.dll`, empreintes des gabarits Glossary3), comparé à la prod (c.7244857834, complété par W2-20).
Puis un remède proposé avec sa commande. Aucune écriture. »*

## 0. Réponse courte

Le module 597 de `/Amis` échoue en production avec **deux signatures distinctes dans le même journal**
(RAPPORTÉ par web2, c.7244857834) : `System.TypeLoadException` sur la vue principale — la méthode
`Execute` n'a pas d'implémentation, donc pas de RVA — et `System.Web.HttpCompileException` avec
`CS0570` sur deux vues partielles, à la ligne 12 (`Kit.Page.SetHttpStatus(404);`).

**Les deux signatures sont reproduites par le compilateur C# 5 fourni par le framework .NET, mis face à
l'API de 2sxc 22 — et Roslyn n'en produit aucune.** Les deux ont été reproduites ici, dans la même passe,
sur les sources générées par la préproduction elle-même (§2). Le mécanisme est mesuré jusqu'au type exact
qui déclenche le refus (§3) : deux interfaces publiques de 2sxc 22 portent un accesseur **`internal`** —
une construction C# 8 que le compilateur C# 5 ne sait pas lire. Selon la place de ce type dans la signature
appelée, le compilateur intégré rend une **erreur** (`CS0648`/`CS0570`, les vues partielles) ou un
**succès sans corps** (RVA 0, la vue principale).

Que la production doive ses deux signatures à ce compilateur est une **déduction** : elle devient une
mesure quand A1 (§6), exécuté là-bas, rend `ABSENT` ou `INBOX_CSHARP`.

Ce qui décide du remède n'est donc pas dans le code du site : c'est **quel compilateur est en vigueur sur
la prod**, c'est-à-dire la présence du nœud `<system.codedom>` Roslyn dans le `web.config` **servi**. Sur la
préprod il est présent et le lot est compilé avec corps (§4) ; sur la prod cette mesure **manque** — c'est
A1 du contrôle livré (§6), à exécuter là-bas. Le remède R1 (§8) ne s'applique que si A1 rend ABSENT ou
INBOX_CSHARP ; s'il rend ROSLYN, R1 ne s'applique pas et le tableau de décision §7 bascule sur la piste
suivante.

## 1. Le défaut tel que rapporté (RAPPORTÉ — non re-mesuré depuis ce siège)

| Fait | Valeur | Source |
|---|---|---|
| Page, module, vue | `/Amis`, module **597**, vue `app-glossary3` | web2, c.7244857834 |
| HTTP | **200** avec, à la place du contenu, `dnnFormMessage dnnFormWarning` + `<!--2sxc:error-->Error Showing Content - please login as admin for details.` | web2 |
| Langues touchées | **8/8** (la préprod rend les 8) | web2 |
| Préprod, même page | 8/8 rendue : 3 groupes de lettres (C/D/P), 3 fiches (Chiasma, Drenche, Petits Débrouillards) | web2, po-2023 (c.7241851876) |
| Journal prod `log20261128.resources` | **74** `TypeLoadException` : `Could not load type 'ASP._Page_Portals_1_2sxc_Glossary3_bs5__Glossary_cshtml' … method 'Execute' has no implementation (no RVA)` | web2 |
| Idem | **17** `HttpCompileException` : `…\bs5\_Glossary.PartTermDetails.cshtml(12): error CS0570: 'ToSic.Sxc.Services.ServiceKit14.Page' is not supported by the language` | web2 |
| Ligne 12 du gabarit servi | `Kit.Page.SetHttpStatus(404);` (vérifié dans le `.cshtml` et dans le `.cs` généré, ligne 113) | web2 |
| Persistance | survit au redémarrage du site du 28/11 06:02 | web2 |
| Occurrences par jour | 102 (24/11), 58 (25/11), 155 (26/11), 70 (27/11), 74 (28/11) | web2 |
| `web.config` prod | **74 096 o**, mtime 23/11 10:53 — contre 110 419 o sur la préprod | RAPPORTÉ par web2 (W2-20) ; la source de ce chiffre est à re-vérifier sur le dashboard avant d'être citée hors de ce document |

Écarté par web2, en lecture seule : les données (exactement 3 entités `Term` publiées, 8 `Title` non vides),
le disque (125,1 Go libres), les DLL de taille nulle dans `Temporary ASP.NET Files`, le site précompilé
(`PrecompiledApp.config` absent), un reliquat 2sxc 21 (la copie fantôme de `ToSic.Sxc.Services.dll` est
identique au `bin/`), une seconde copie de cette assembly, un `ToSic.Sxc` en dur dans `web.config`.

En revanche sa conclusion — *« fournisseur Roslyn présent (`bin\roslyn\csc.exe` 4.100.22.11411,
`Microsoft.CodeDom.Providers.DotNetCompilerPlatform` 4.1.20305.0) ⇒ **pas** un compilateur C# 5 »* —
repose sur la **présence des fichiers sur le disque**, qui n'établit pas le fournisseur **en vigueur** (§5).

## 2. La reproduction hors ligne — livrée, rejouable en une commande

`2398-reproduction-hors-ligne.ps1` copie les sources générées du lot Glossary3 déjà présent dans le cache,
puis compile **quatre variantes** avec les deux compilateurs et les 259 références réelles du site (42 du
framework + 216 assemblies managées de `bin/` + `Global.asax`). Sortie mesurée le 2026-11-28 22:41:47Z,
code retour 0, ≈15 s (`repro-4.out`) :

| Variante | Compilateur | rc | Erreurs | Assembly | `Execute` |
|---|---|---:|---:|---|---|
| `R-complet` — les 5 sources | Roslyn 4.100.22.11411 | 0 | 0 | **25 600 o** | **4/4 classes de page avec corps** (3821 / 2502 / 558 / 2801 octets d'IL) |
| `R-principale` — vue principale seule | Roslyn | 0 | 0 | 12 800 o | 1/1 avec corps |
| `C-complet` — les 5 sources | **intégré C# 5** | **1** | **7 × CS0570** | aucune | — |
| `C-principale` — vue principale seule | **intégré C# 5** | **0** | **0** | 3 584 o | **rva=0x0 — aucun corps** ; « 1 type NON CHARGÉ … pas de RVA » |

Les trois premières erreurs de `C-complet` tombent exactement là où la prod les rapporte :
`_Glossary.PartTermDetails.cshtml(12,9)`, puis (21,7) et (24,7) ; puis `PartAssets` (6,9), (9,7), (12,70),
(13,54) — toutes `CS0570`, symbole localisé dans `DNNPlatform\bin\ToSic.Sxc.Services.dll`.
Et `C-principale` rend **la même** signature que le `TypeLoadException` de prod : un lot « compilé » dont la
classe de page ne porte aucun `Execute` chargeable.

Les nombres de comparaison utiles : le lot sain déjà en cache sur la préprod est
`App_Web_l5egy2fs.dll | 25 600 o | 2026-11-03 01:27:59Z | sha256-16 28710652a87a5fd9` ; `R-complet` sort
**la même taille** (25 600 o, sha256-16 `c0ecb26744a4bd1d` — octets différents, chemins différents, même
surface) avec les **mêmes longueurs d'IL** par méthode.

Commande (les chemins de sortie ne doivent exister ni dans l'arbre servi, ni dans le cache) :

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File <ce dossier>\2398-reproduction-hors-ligne.ps1 `
  -Root <webroot> -BatchDir <cache du lot Glossary3> -Out <dossier neuf hors de l'arbre servi>
```

## 3. Pourquoi — la chaîne, mesurée jusqu'au construct

### 3.1 Deux types de 2sxc 22 que le compilateur C# 5 refuse

Lecture des métadonnées par `System.Reflection.Metadata` (rien n'est chargé pour exécution) :

| Type | Assembly | Tare relevée | Preuve |
|---|---|---|---|
| `ToSic.Sxc.Services.IPageService` | `ToSic.Sxc.Core` 22.1.0.0 | accesseur `get_FeatureKeysAdded` avec `attrs Assembly` (**internal**) ; 19 méthodes, toutes abstraites et **aucune avec un corps** (pas d'implémentation par défaut), 0 `static abstract` | `sigdump2.out` |
| `ToSic.Sxc.Edit.Toolbar.ITweakButton` | `ToSic.Sxc.Data` 22.1.0.0 | accesseur `get_UiMerge` avec `attrs Assembly` (**internal**) | `sigdump-itweakbutton.out` |

Ce sont des **membres d'interface non publics** — une construction C# 8, impossible à exprimer en C# 5
(« les modificateurs d'accès sur les membres d'interface »). La chaîne d'appel réelle :
`ServiceKit14.Page` → `IPageService` ; `ServiceKit14.Toolbar` → `IToolbarService` (lui **nommable**) →
`Default(Object target = null, NoParamOrder npo = default, Func<ITweakButton, ITweakButton> tweak = null,
Object ui = null, Object parameters = null, Object prefill = null)` → `IToolbarBuilder`.

### 3.2 Ce que le compilateur intégré en fait (sur les vraies assemblies)

| Cas | Intégré C# 5 | Roslyn |
|---|---|---|
| nommer `ToSic.Sxc.Services.IPageService` | **CS0648** « type non pris en charge par le langage » | 0 erreur |
| `k.Page` (lecture de la propriété) | **CS0570** | 0 erreur |
| `k.Page.SetHttpStatus(404)` (la ligne 12) | **CS0570** | 0 erreur |
| `k.PageShield` (témoin, propriété sœur) | 0 erreur | 0 erreur |
| réflexion seule (`typeof(...).GetProperty("Page")`) | 0 erreur | 0 erreur |
| nommer `ITweakButton` | **CS0648** | 0 erreur |
| `var t = Kit.Toolbar;` | 0 erreur, **corps présent** | corps |
| `var t = Kit.Toolbar.Default();` | 0 erreur, **`Execute` rva=0x0** | corps |
| `Kit.Toolbar.Default(null, default(npo), null)` (argument explicite) | 0 erreur, **`Execute` rva=0x0** | corps |
| `Kit.Toolbar.Default().Data("Term", default(npo), null)` | 0 erreur, **`Execute` rva=0x0** | corps |
| `Write("x")`, `Html.Partial(…)`, `dynamic`, `WriteAttribute(…)`, `GroupBy` | corps présent | corps |

Deux conséquences, mesurées :

1. **Ce n'est pas la classe `ServiceKit14`** : la propriété sœur `PageShield` compile, la réflexion compile.
   C'est le **type de retour** qui est refusé, et nommer ce type rend `CS0648`.
2. **La vue principale n'a pas besoin de `Kit.Page`** pour casser : la seule instruction
   `var termToolbar = Kit.Toolbar.Default().Data("Term");` suffit au compilateur intégré pour rendre **rc 0,
   zéro erreur, et un `Execute` sans corps**. ⇒ Un remède de type R3 (contourner `Kit.Page` dans les
   gabarits) ne suffirait pas : il laisserait la vue principale avec un `Execute` vide.

### 3.3 Le construct est suffisant : réplique synthétique (témoin appareillé)

Deux interfaces synthétiques, compilées par Roslyn, une seule différence :

| Cas | `ISvc` | Intégré C# 5 | Roslyn |
|---|---|---|---|
| G1 | `IG Default(object target = null, Func<IBad, IBad> tweak = null)` où `IBad` porte `internal int X { get; }` | **rc 0, 0 erreur, `Execute` rva=0x0** | corps |
| G2 (témoin) | même forme, `Func<IG, IG>` avec `IG` publique ordinaire | corps | corps |
| G4 | `IBad Give();` | **CS0570** | corps |
| G5 | `IG Take(IBad b);` | **CS0570** | corps |
| F2 | `static IBad Get()` appelé | **CS0570** | corps |

⇒ Le construct « membre `internal` dans une interface publique » est **présent dans les types réels**
(§3.1) **et suffit** à reproduire le silence (§3.3) ; le témoin G2 prouve que c'est bien lui, pas la forme
de l'appel.

### 3.4 Ce qui reste non établi

- **Pourquoi** le compilateur intégré déclare un tel type « non pris en charge » (sa règle interne) ;
- **pourquoi** il omet le corps de la méthode au lieu de signaler une erreur (un succès silencieux est un
  comportement anormal, pas une conséquence logique du refus de type) ;
- la **topologie des lots sur la prod** : le journal montre une assembly compilée pour la vue principale
  *et* des erreurs de compilation pour les partielles — deux lots, ou une compilation non batchée ; c'est
  la section D du contrôle (§6) qui le dira, là-bas ;
- l'**identité des gabarits entre la prod et la préprod** : A5 relève, sur la préprod, la préprod contre ses
  propres empreintes — 12/12 y est vrai par construction et n'exclut rien. La comparaison se lit par la
  section C du contrôle **sur la prod** (ou par W2-20). Seul indice concordant à ce jour : la ligne 12 de
  `PartTermDetails.cshtml` porte la même expression des deux côtés (web2, §1 ; reproduction, §2) — un numéro
  de ligne, pas l'empreinte de 12 fichiers.

### 3.5 Écarté par la mesure (pour ne pas y revenir)

| Hypothèse | Mesure |
|---|---|
| Données manquantes | 3 entités `Term` publiées, 8 `Title` non vides (web2) |
| Chaîne Roslyn absente/incomplète sur la préprod | 318/318 fichiers de `bin/` conformes au manifeste + 32/32 dans `bin\roslyn\` (A2) |
| Une référence manquante | sans `ToSic.Sxc.Core`, les **deux** compilateurs rendent CS0012 — jamais CS0570 |
| Version de langage Roslyn | `/langversion:7.3` : 0 erreur |
| Membres d'interface par défaut / `static abstract` | `IPageService` : 0 méthode avec corps, 0 static abstract |
| La classe de base ou `dynamic` | `Custom.Hybrid.Razor14` + `dynamic` compilent avec corps sous les deux |
| `= default` sur un paramètre de type valeur | 7 formes synthétiques, **toutes acceptées** par le compilateur intégré |
| Assembly « ref-only » chargée à la place de l'originale (piste d'ai-01) | produit CS0012 sous les deux compilateurs, jamais CS0570 — ne rend pas ces signatures |

## 4. La préprod — relevé du contrôle (verbatim)

`2398-controle-compilation.ps1`, exécuté le 2026-11-28 22:35:48Z sur `D:\Dev\Argumentum\DNNPlatform` :

```
A1 compilateur C# declare par le web.config servi : ROSLYN
A2 chaine Roslyn sur le disque : COMPLET | fichiers de chaine bin\ differents de la preprod : 0
A3 lot Glossary3 en cache : LOT COMPILE AVEC CORPS (4/4 classe(s) de page)
A4 erreurs de compilation conservees : aucune erreur conservee
A5 gabarits Glossary3 identiques a la preprod : 12/12
-> le web.config declare deja Roslyn : R1 ne s applique pas ; le tableau de decision du document 2398 prend le relais
```

Sur A5 : les 12 empreintes de référence que porte le contrôle sont celles de la préprod. Relevé sur la
préprod, A5 ne peut donc rendre que 12/12 — il atteste que la référence est juste, pas que la prod y
conforme (§3.4).

Le nœud `<system.codedom>` de la préprod (812 caractères, deux compilateurs, version `4.1.0.0`) est la
référence exacte du remède R1. Le cache (`…\Temporary ASP.NET Files\root\23eddc7c\8192315e`) porte le lot
`App_Web_l5egy2fs` sain (25 600 o, 2026-11-03, sha256-16 `28710652a87a5fd9`), 419 marqueurs `.compiled`,
30 fichiers `.err` dont **aucun** ne mentionne Glossary3.

## 5. Présence n'établit pas fournisseur en vigueur

Le `web.config` racine du framework
(`%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\Config\web.config`, lignes 34-42) déclare **lui-même** un
fournisseur pour `language="c#;cs;csharp"` : `Microsoft.CSharp.CSharpCodeProvider, System, Version=4.0.0.0`.
`machine.config` n'a pas de `<system.codedom>`. Donc, **sans nœud au niveau de l'application, le
compilateur effectif est celui du framework** — quel que soit le contenu de `bin\roslyn\`.

Ce compilateur se nomme lui-même (`csc.exe`, bannière citée verbatim) :

> Microsoft (R) Visual C# Compiler version 14.8.10001.0 for C# 5 … This compiler is provided as part of the
> Microsoft (R) .NET Framework, but only supports language versions up to C# 5 …

(`%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe`, 2 569 576 o, sha256-16 `eca02e6b15cde930`.)

Conséquence pour le comparatif demandé par web2 (c.7244857834 : *« le comparatif qui nommerait le `CS0570`
est la version de `bin\roslyn\csc.exe` et du fournisseur CodeDom des deux côtés »*) : **les versions sont
identiques des deux côtés** — production `4.100.22.11411` / `4.1.20305.0` (RAPPORTÉ par web2), préprod
mêmes valeurs (MESURÉ, A2 : 32/32 fichiers de `bin\roslyn\`, 318/318 dans `bin/`). La version ne discrimine
donc pas ce défaut ; ce qui le discrimine, c'est la **déclaration** du fournisseur dans le `web.config`
servi — ce que lit A1.

## 6. Le contrôle — commande et lecture

`2398-controle-compilation.ps1` (lecture seule, ≈2 s sous `powershell.exe` 5.1) :

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File <ce dossier>\2398-controle-compilation.ps1 `
  -Root <webroot servi> -BinManifest <manifeste bin attendu> -CacheRoots <cache ASP.NET> [-FullBin]
```

| Section | Ce qu'elle lit | Verdicts |
|---|---|---|
| A | `<compilation>`, `<system.codedom>`, ordre des enfants | `codedomState` ∈ `ABSENT` / `INBOX_CSHARP` / `ROSLYN` / `NO_CSHARP_COMPILER` / `WEB_CONFIG_ABSENT` |
| B | empreintes de `bin/` contre le manifeste + `bin\roslyn` | `COMPLET` / fichiers divergents nommés |
| C | les 12 gabarits Glossary3 | identiques / divergents |
| D | cache : marqueurs, lots, verdict `Execute`, `.cmdline`, `.err` | `Execute avec corps` / `Execute SANS CORPS` / erreurs conservées |
| E | synthèse | A1…A5 + pointeur de décision |

## 7. Table de décision — indexée sur A1, à relever sur la prod

| A1 sur la prod | Lecture | Geste |
|---|---|---|
| `ABSENT` ou `INBOX_CSHARP` | le compilateur en vigueur est celui du framework — les deux signatures de prod sont alors expliquées | **R1** (§8) : rétablir le nœud `<system.codedom>` Roslyn, dry-run d'abord |
| `ROSLYN` | R1 ne s'applique pas : le fournisseur est déclaré. Vérifier alors `<location>` (un bloc peut fermer le nœud), la DLL du fournisseur et l'identité de la racine servie ; puis relancer A3 — si le lot en cache est déjà sans corps, la piste est **R1b** (§8) | remonter à ai-01 avec la sortie du contrôle |
| `NO_CSHARP_COMPILER` / `WEB_CONFIG_ABSENT` | l'instrument ne sait pas conclure | remonter à ai-01 **avant toute écriture** |

## 8. Remèdes

**R1 — rétablir le nœud Roslyn dans le `web.config` servi.** `2398-remede-codedom.ps1`, dry-run par
défaut ; validé **132 OK / 0 FAIL** sur 5 fichiers synthétiques positifs et 12 négatifs (jamais exécuté sur
un `web.config` réel). Propriétés : insertion du texte exact de la préprod avant le premier `<location>` ;
vérification de la cohérence déclaration d'encodage / octets ; analyse XML du texte résultant ; sauvegarde
**hors de l'arbre servi** et sur le même volume, puis `[System.IO.File]::Replace` ; piège global qui retire
le fichier temporaire et déclare si l'écriture avait eu lieu ; refus (code 2) si le fournisseur intégré est
déclaré, si la sauvegarde est dans l'arbre servi, ou si la cible manque.

```powershell
# 1) dry-run — la sortie se poste AVANT le geste
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <ce dossier>\2398-remede-codedom.ps1 `
  -Root <webroot servi> -BackupDir <dossier hors de l arbre servi, meme volume>
# 2) application, seulement après relecture du dry-run par ai-01
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <ce dossier>\2398-remede-codedom.ps1 `
  -Root <webroot servi> -BackupDir <le meme dossier> -Apply
```

Effet de bord annoncé : **redémarrage du domaine d'application** du site (changement de configuration) —
pas d'`iisreset`. Retour arrière : recopier la sauvegarde (chemin imprimé par le dry-run, empreinte
sha256 avant/après imprimée par l'application).

**R1b — invalider un lot compilé périmé (conditionnel, SUPPOSÉ).** Si A1 rend ROSLYN et A3 un lot sans
corps, le remède n'est plus la déclaration mais le cache : toucher le `LastWriteTime` des gabarits, ou
déplacer marqueurs et DLL du lot vers un dossier de sauvegarde **hors du cache**. La décision se prend en
relançant le contrôle, pas à l'avance.

**R3 — contourner `Kit.Page` dans les gabarits : écarté** (§3.2) : la vue principale casse sans `Kit.Page`.

## 9. Validation d'un remède

1. Relancer le **contrôle** : A3 doit rendre `LOT COMPILE AVEC CORPS (4/4)` et A4 `aucune erreur conservée` ;
2. **Témoin HTTP** sur `/Amis` dans les 8 langues (`dnn-page-witness.py --env prod`) : aucun
   `2sxc:error`, 3 groupes (C/D/P), 3 fiches, 3 logos ;
3. Le journal doit cesser de produire les deux familles (`TypeLoadException`, `CS0570`) au cycle suivant.

## 10. Limites

- Rien de ce document n'est mesuré **sur la prod** : le compilateur effectif (A1), l'état du lot en cache
  (A3) et l'identité des 12 gabarits avec la préprod (A5) y restent à relever — c'est le geste qui manque,
  et il est en lecture seule.
- La reproduction hors ligne utilise les sources **générées par la préprod** ; une source générée par la
  prod pourrait différer (gabarits non comparés à rédaction, autre compilateur) — la conclusion « Roslyn ne
  produit aucune des deux signatures » tient sur les deux jeux.
- Le chiffre `web.config` prod (74 096 o) est RAPPORTÉ, pas re-mesuré ici (§1).

## 11. Qui fait quoi

| Lane | Rôle |
|---|---|
| **po-2023** (ce document) | a mesuré, reproduit, livré le contrôle et le remède ; **n'exécute rien** sur la prod ni sur la préprod |
| **web2** | seul exécuteur de la prod : relève A1…A5 (lecture seule) avec le contrôle, poste la sortie, applique R1 **après** relecture du dry-run par ai-01 |
| **ai-01** | relit le dry-run, tranche entre R1 et R1b sur la sortie du contrôle, arbitre toute écriture |

## Annexe — empreintes de référence (préprod)

| Objet | Taille | sha256-16 |
|---|---:|---|
| `bin\ToSic.Sxc.Services.dll` (22.1.0.0) | 162 816 o | `5c3dfdaaba72792c` |
| `bin\ToSic.Sxc.Core.dll` (22.1.0.0) — y vit `IPageService` | 77 312 o | `7f91f46453b209c1` |
| `bin\ToSic.Sxc.Data.dll` (22.1.0.0) — y vivent `ITweakButton`, `IToolbarBuilder` | 176 640 o | `e1db3344d9ff0183` |
| `bin\ToSic.Sxc.Edit.dll` (22.1.0.0) — y vit `IToolbarService` | 95 744 o | `088a5a0f177f7454` |
| `bin\roslyn\csc.exe` (4.100.22.11411) | 60 528 o | `5a2ba3114312ca5b` |
| `bin\roslyn\Microsoft.CodeAnalysis.CSharp.dll` | 6 420 120 o | `dc98e2308ea0ea76` |
| `bin\Microsoft.CodeDom.Providers.DotNetCompilerPlatform.dll` (4.1.20305.0) | 37 312 o | `6c6010122934ff63` |
| Lot Glossary3 sain en cache | 25 600 o | `28710652a87a5fd9` |
| `web.config` préprod | 110 419 o | — (2026-11-17 15:36:26Z, CR 1205 / LF 1205) |
| Gabarits Glossary3 (12 fichiers : 3 éditions × 4 vues) | — | empreintes portées par le contrôle (section C) ; comparaison prod ↔ préprod **non relevée** à rédaction |

Manifeste de référence : [`montee-2026-11-02/bin-manifest.tsv`](montee-2026-11-02/bin-manifest.tsv) (318 entrées).
