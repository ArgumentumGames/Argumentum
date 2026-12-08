# #2398 — les deux signatures du journal de `/Amis`, reproduites par le compilateur C# 5 intégré face à 2sxc 22

**Mesures en lecture seule, 2026-11-28 de 22:30Z à 23:05Z, sur la préproduction**
(`D:\Dev\Argumentum\DNNPlatform`, arbre servi de `dnn.argumentum.myia.io`) — rédaction close à 23:04Z
(commit `dd1b0700`) ; complément à 23:12Z (§3.4, §4, §10 : l'identité des gabarits entre prod et préprod
n'est **pas écartée**, elle n'est **pas relevée**) ; **complément du 2026-11-29 00:45Z (§12, §13 : le
défaut trouvé dans le contrôle par la revue de web2, son correctif vérifié, et la composition de l'écart
de taille du `web.config`)**.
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

**La section D détecte un lot dont la classe de page ne se charge pas** (et ne se contente pas de le
constater quand on le sonde) — voir §12. Un lot est retenu par trois signaux indépendants :

| Signal | Ce qu'il voit | Quand il joue |
|---|---|---|
| **S1** | un type chargé nommé `ASP._Page_*Glossary3*` | le lot se charge normalement |
| **S2** | une **exception du chargeur** qui **nomme** un tel type | le cas de production : la classe existe, son `Execute` n'a pas de corps |
| **S3** | une **source générée** du même lot qui mentionne `Glossary3` | quand le chargeur ne nomme rien |

Un assemblage dont des types ne se chargent pas est **toujours compté**, nommé ou non : un `0` n'est une
absence que si l'instrument pouvait voir un `1`.

## 7. Table de décision — indexée sur A1, à relever sur la prod

| A1 sur la prod | Lecture | Geste |
|---|---|---|
| `ABSENT` ou `INBOX_CSHARP` | le compilateur en vigueur est celui du framework — les deux signatures de prod sont alors expliquées | **R1** (§8) : rétablir le nœud `<system.codedom>` Roslyn, dry-run d'abord |
| `ROSLYN` | R1 ne s'applique pas : le fournisseur est déclaré. Vérifier alors `<location>` (un bloc peut fermer le nœud), la DLL du fournisseur et l'identité de la racine servie ; puis relancer A3 — si le lot en cache est déjà sans corps, la piste est **R1b** (§8) | remonter à ai-01 avec la sortie du contrôle |
| `NO_CSHARP_COMPILER` / `WEB_CONFIG_ABSENT` | l'instrument ne sait pas conclure | remonter à ai-01 **avant toute écriture** |

## 8. Remèdes

**R1 — rétablir le nœud Roslyn dans le `web.config` servi.** `2398-remede-codedom.ps1`, dry-run par
défaut ; validé **132 OK / 0 FAIL** sur 5 fichiers synthétiques positifs et 12 négatifs. Propriétés :
insertion du texte exact de la préprod avant le premier `<location>` ; vérification de la cohérence
déclaration d'encodage / octets ; analyse XML du texte résultant ; sauvegarde **hors de l'arbre servi** et
sur le même volume, puis `[System.IO.File]::Replace` ; piège global qui retire le fichier temporaire et
déclare si l'écriture avait eu lieu ; refus (code 2) si le fournisseur intégré est déclaré, si la
sauvegarde est dans l'arbre servi, ou si la cible manque.

⚠️ **Le script a été exécuté sur un `web.config` réel** (prod, 29/11 04:59:43Z, sous feu vert d'ai-01,
c.7250625685) — l'affirmation contraire de la rédaction initiale était fausse. Ce que l'exécution a révélé
n'était pas le contenu, mais les **droits du fichier** : voir §8bis.

```powershell
# 1) dry-run — la sortie se poste AVANT le geste
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <ce dossier>\2398-remede-codedom.ps1 `
  -Root <webroot servi> -BackupDir <dossier hors de l arbre servi, meme volume>
# 2) application, seulement après relecture du dry-run par ai-01
powershell.exe -NoProfile -ExecutionPolicy Bypass -File <ce dossier>\2398-remede-codedom.ps1 `
  -Root <webroot servi> -BackupDir <le meme dossier> -Apply
```

Effet de bord annoncé : **redémarrage du domaine d'application** du site (changement de configuration) —
pas d'`iisreset`. Retour arrière : reprendre la sauvegarde (chemin imprimé par le dry-run, empreinte
sha256 avant/après imprimée par l'application) — la commande imprimée **conserve les droits en place**
(§8bis) ; `Copy-Item -Force` sur le fichier existant ne les toucherait pas.

### 8bis. Les droits du fichier écrit : ce que l'exécution sur la prod a montré, et le correctif

**Ce qui a été mesuré sur la prod** (web2, W2-22, c.7251184258 ; relecture d'exécution, c.7251184519) :
`[System.IO.File]::Replace` — l'appel du script de remède — **ne conserve ni les droits hérités ni le
propriétaire** du fichier remplacé ; le résultat porte ceux du **fichier temporaire**, créé dans le
répertoire de sauvegarde. Sur le `web.config` servi, juste après l'écriture (05:02:23Z) : **6 entrées de
droits → 4**, **plus aucune entrée du pool d'application**, propriétaire `Administrator` → `BUILTIN\Administrators`.
Le site lisait encore son fichier (`BUILTIN\Users` gardait `ReadAndExecute`) et les pages répondaient —
mais le pool n'avait **plus aucun droit sur son propre fichier de configuration**. Réparé sur place à
05:05:46Z (droits hérités du répertoire + propriétaire) : 6 entrées, sha256 de descripteur `ebf8d9c6bb5b2553`
— **identique à celui mesuré sur le fichier lui-même avant le geste** — contenu inchangé.

**Reproduit à blanc** (web2, 7 méthodes d'écriture, 2 runtimes, fichiers jetables hors prod ; sortie
verbatim dans la relecture) : **6 bras sur 7 exécutés** (le bras `File.Move` n'a pas d'encombrement à
3 arguments sur ce runtime), **3 bras perdent l'ACL et le propriétaire** d'avant (les trois
`File.Replace` sur une cible à droits **hérités**). Les autres les conservent : cible à descripteur
**protégé** (droits explicites : identiques), `WriteAllBytes` sur place, `Copy-Item -Force` sur le fichier
existant. La documentation de `ReplaceFile` annonce pourtant la conservation des DACL — elle n'a pas été
observée ici pour la **partie héritée**. C'est sur cette propriété annoncée que reposait le choix de
`File.Replace` (écriture atomique, « garde l'ACL ») : la relecture de code, la mienne comme celle du feu
vert (c.7250625685), ne pouvait pas la démentir — **seule l'exécution l'a fait**.

**Deux conséquences sur le script** (web2) : il ne contrôlait que le **contenu** après l'écriture, et sa
restauration automatique repassait par le même chemin ; surtout, son retour arrière imprimé
(`Copy-Item -Force` sur le fichier existant) conserve les droits **en place** — il aurait restauré le
contenu en **gardant** les mauvais droits.

**Le correctif** (module `2398-acl-preserve.ps1`, partagé par le remède, son banc et le banc du contrôle) :

- **capturer** le descripteur **avant** l'écriture (propriétaire, groupe, héritage, règles explicites), et
  **l'enregistrer** à côté de la sauvegarde (`web.config.<horodatage>.acl.sddl`) — aucune valeur du
  fichier n'est jamais imprimée ;
- **rétablir** le descripteur après **chaque** `File.Replace` — l'écriture *et* la restauration automatique
  — en **reconstruisant** propriétaire, groupe, héritage et règles explicites une par une ;
- **comparer** ensuite le descripteur relu à celui capturé : **« descripteur après == descripteur avant »**
  est une condition de **succès** *et* d'**échec** (trois issues : contenu et droits identiques / contenu
  restauré mais **droits non d'origine** / restauration échouée) ;
- **ne rien écrire** quand le descripteur n'a pas changé (une cible protégée le garde à travers
  `File.Replace`) — ce n'est pas une économie, c'est une condition (§8bis.1) ;
- l'empreinte du descripteur est calculée sur l'**objet ACL** (SID propriétaire, SID groupe, drapeau de
  protection, règles triées `SID|droits|type|hérité`), **pas sur le texte SDDL** : elle ne dépend ni de la
  langue de la machine ni de l'ordre de stockage.

**Ce qui a été mesuré** (hors prod, sur cette machine) :

| Mesure | Résultat |
|---|---|
| Banc `2398-acl-autotest.ps1` (15 contrôles) — Windows PowerShell 5.1 | **15/15** |
| Le même banc — PowerShell 7.6 | **15/15** |
| Banc avec la restauration neutralisée (mutant) | **3 rouges** (A2a/A2b/A2c), rc 1 |
| Banc du remède, chemin `-Apply`, sur un **webroot synthétique** (`web.config` factice, aucun secret) | module réel : **rc 0**, descripteur inchangé ; module mutant : le script **voit** la perte (« les droits du fichier ne sont pas ceux d avant l ecriture », 1 entrée au lieu de 4), **restaure le contenu**, **signale les droits** honnêtement, **rc 1** |

⚠️ **Le propriétaire n'est pas mesuré par le banc** : dans une session non élevée, cible et temporaire
ont le même propriétaire — le banc l'annonce (`NON MESURE : le proprietaire`). Le changement de
propriétaire sur la prod (`Administrator` → `BUILTIN\Administrators`) est la **mesure de web2**, et sa
réparation sur place. L'empreinte **compare** le propriétaire (SID dans le texte haché) : un propriétaire
qui changerait ferait rougir A2a et ferait échouer le remède — mais **le rétablissement du propriétaire
par le script n'a pas été exécuté ici** (il exige le droit de s'en déclarer propriétaire).

**§8bis.1 — la limite `SeSecurityPrivilege`** (mesurée le 29/11, session **non élevée**, identique sur
Windows PowerShell 5.1 et PowerShell 7.6) : dès qu'un fichier porte un descripteur **protégé** et
auto-hérité, **toute** écriture ultérieure de ses droits est refusée
(`PrivilegeNotHeldException : SeSecurityPrivilege`). Le contournement retenu : construire un
`FileSecurity` **neuf** (marque d'auto-héritage absente) et **ne pas écrire** quand rien n'a été perdu.
⇒ **limite assumée** : un descripteur protégé qui **aurait été perdu** ne peut être rétabli que depuis une
session élevée. Le cas de la prod (descripteur **hérité**) n'est pas concerné : c'est l'écriture ordinaire
d'un descripteur non protégé.

**Deux défauts d'exécution du contrôle, corrigés eux aussi** (web2, §4 de sa relecture) : la ligne
« N lot(s) … non détaillé(s) » était imprimée **une fois par lot** non détaillé (**476 lignes** sur la
prod, ~60 Ko de sortie) — sortie de la boucle sur les membres, elle est désormais imprimée **une fois par
famille** ; et `-ProbeDll` acceptait un **répertoire**, la sonde D-bis échouant alors sur une valeur nulle
**avant** l'affichage de la section E — ce qui **supprimait le verdict A3**. Le contrôle distingue désormais
`-PathType Container` et `-PathType Leaf`, et la sonde est enveloppée : un échec de sonde ne peut plus
avaler la section E.

**Ce que la relecture d'exécution a rendu sur la prod** (web2, 04:55:06Z puis 05:07:38Z) : avant le geste,
A1 `ABSENT`, A3 `EXECUTE SANS CORPS` sur **489 classes de page sur 493 mesurées**, **490** lots porteurs
de Glossary3, `S2 : 489`, `S3 : 0`, `illisibles : 0`, A4 aucune erreur conservée, A5 **12/12** ; après le
geste, A1 `ROSLYN` (2 compilateurs déclarés), le lot frais `App_Web_spaunckg` (05:02:17Z) porte ses
**4 classes de page `Execute` avec corps**, A4 aucune erreur conservée, A5 **12/12** ; `/Amis` conforme
dans les **8 langues** ; sur le témoin du site entier, **seules les 8 lignes `/Amis`** changent. La
**condition 0** du feu vert est donc **tenue, mesurée sur `74f93690`** — et la cause de l'erreur de la prod
est close par le geste lui-même.

**Ce que la relecture n'a pas vérifié** : le banc `2398-controle-autotest.ps1` rejoué par web2 (annoncé à
11/11 par l'auteur, avant l'ajout de C8) ; le rendu au navigateur (contre-recette d'ai-01) ; les pages
hors témoin ; la préprod.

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

- ~~Rien de ce document n'est mesuré **sur la prod**~~ **c'est faux désormais** : le contrôle **et** le
  remède y ont été **exécutés** le 29/11 (web2, c.7251184519 et c.7251184258). A1, A3 et A5 y sont
  **relevés** (§8bis, dernière sous-section) ; le contrôle **corrigé** a rendu `A1 ABSENT` puis
  `A1 ROSLYN`, `A3 EXECUTE SANS CORPS` (489/493), `A5 12/12`, et le geste a rétabli `/Amis` dans les
  8 langues. Restent **non relevés sur la prod** : l'histogramme des sections du `web.config` de la prod
  (§13) et l'identité de gabarit des 12 templates prod ↔ préprod **à rédaction** (A5 compare les empreintes
  portées par le contrôle, pas la rédaction).
- **Le remède n'est plus un script « jamais exécuté »** : il l'a été, sur la prod, et son premier effet de
  bord mesuré concernait les **droits** du fichier, pas son contenu (§8bis). La version de l'arbre **corrigée
  de ce défaut** n'a, elle, **pas** été exécutée sur la prod — elle ne l'est que sur des webroots
  synthétiques (§8bis, tableau des mesures).
- **Un A3 relevé en prod avec la version du contrôle du commit `dd1b0700` décrit un lot périmé, pas le
  lot qui échoue** (§12) : la version corrigée est celle du même dossier, à rejouer avant toute
  conclusion sur l'état du cache.
- La reproduction hors ligne utilise les sources **générées par la préprod** ; une source générée par la
  prod pourrait différer (gabarits non comparés à rédaction, autre compilateur) — la conclusion « Roslyn ne
  produit aucune des deux signatures » tient sur les deux jeux.
- Le chiffre `web.config` prod (74 096 o) est RAPPORTÉ, pas re-mesuré ici (§1, §13).
- Le verdict `Execute SANS CORPS` n'est prononcé que si le **message du chargeur** le dit ; sinon le lot
  reste `NON MESURE` (§12.6). Un `NON MESURE` est un trou d'instrument, pas une absence de défaut.

## 11. Qui fait quoi

| Lane | Rôle |
|---|---|
| **po-2023** (ce document) | a mesuré, reproduit, livré le contrôle, son **autotest** et le remède ; **n'exécute rien** sur la prod ni sur la préprod ; a repris, le 29/11, le **défaut de droits** trouvé par web2 (§8bis) — module de descripteur, banc à 15 contrôles, correctif du remède et des deux défauts d'exécution du contrôle |
| **web2** | seul exécuteur de la prod : relève A1…A5 (lecture seule) avec le contrôle **corrigé** (§12), produit l'histogramme des sections du `web.config` de la prod (§13 — **toujours non produit**), poste la sortie, applique R1 **après** relecture du dry-run par ai-01 — **fait le 29/11** (04:59:43Z), puis constate et répare l'effet de bord sur les droits (§8bis) |
| **ai-01** | relit le dry-run, tranche entre R1 et R1b sur la sortie du contrôle, arbitre toute écriture — feu vert donné le 29/11 04:23Z sous **6 conditions**, dont la condition 0 (contrôle corrigé) **tenue** (§8bis) |

## 12. Le défaut trouvé dans le contrôle par la revue de web2, et son correctif

**Rapporté par web2 (c.7247813360, revue de la PR #2427) : *« A3 ne voit pas le lot qui échoue. »***
Vérifié ici : le défaut est réel, et il porte sur l'instrument que j'avais livré, pas sur le site.

### 12.1 Le mécanisme, en une phrase

La boucle de découverte du contrôle ne gardait que les types **qui se chargent**
(`$_.Exception.Types | Where-Object { $_ -ne $null }`) ; or **la classe de page d'un lot sans corps est
exactement l'entrée `null`** de cette liste — le type existe, il n'a pas de corps, le chargeur ne peut
pas le charger et le rend donc `null`. Le lot qui échoue n'était donc **jamais candidat**, et le compteur
des lots illisibles n'était jamais incrémenté. Sur la prod, A3 décrivait un lot **périmé** (celui du
1er octobre) au lieu du lot qui échoue ; sans ce lot périmé, A3 aurait rendu **« AUCUN LOT GLOSSARY3 EN
CACHE »** — un `0` qui n'aurait pas pu voir un `1`.

C'est la même famille que « un `0` n'est une absence que si l'instrument pouvait voir un `1` » : le
contrôle était vérifié sur la préprod, où le lot en cache est sain — **un instrument contrôlé sur un
hôte sain est aveugle à son propre trou**.

### 12.2 Ce qui a été changé dans le contrôle

1. **Trois signaux de détection** (S1 type chargé / S2 message du chargeur / S3 source générée), pour
   qu'aucun lot puisse être silencieusement invisible ;
2. **le verdict est lu dans l'exception du chargeur** : quand le message dit que la méthode n'a pas
   d'implémentation, le lot est classé `Execute SANS CORPS` — c'est une **mesure**, plus un « verdict
   peut être incomplet » ;
3. **les types non chargés sans nom exploitable sont comptés** et annoncés, jamais absorbés ;
4. **regroupement par famille** (`-MaxLotsPerFamily`, défaut 5) : un lot en échec laisse une assembly
   par requête (465 sur la prod) ; tous les lots sont **mesurés**, cinq seulement sont détaillés ;
5. **les compteurs de la section D et la ligne A3 ont été rapprochés** (voir §12.4).

### 12.3 La vérification — un banc d'essai qui tient par un test

`2398-controle-autotest.ps1` (livré dans le même dossier) monte un **cache fictif** à partir des
artefacts réels de la reproduction hors ligne : un lot sain (Roslyn, servi par un marqueur `.compiled`)
et **N lots en échec d'identité distincte**, compilés par le compilateur intégré, **sans marqueur** —
le cas de la production. Onze contrôles, dont un **mutant** et un **contrôle inverse** :

| Contrôle | Attendu | Mesuré le 2026-11-29 00:41Z |
|---|---|---|
| C1 le lot qui échoue est vu | ≥ 1 verdict `Execute SANS CORPS` | **4** |
| C2a S2 = nombre de lots en échec | 4 | **4** |
| C2b les deux compteurs concordent | section D = A3 | **4 = 4** |
| C3 aucun lot illisible | 0 | **0** |
| C4 verdict A3 | `EXECUTE SANS CORPS` | `EXECUTE SANS CORPS sur 4 classe(s) de page sur 8 mesuree(s)` |
| C5 le lot sain reste lu avec corps | ≥ 1 | **4 classes** |
| **C6 mutant** — l'ancienne règle rejouée sur le même cache | **0** lot en échec vu | **0 sur 4** (la règle actuelle en voit 4) |
| C7 contrôle inverse (motif / autre type) | vu / non vu | **OK / OK** |

Le mutant est ce qui rend le test crédible : sans lui, un test qui passe ne prouve qu'une fois.

**Le bras sain n'a pas bougé** — contrôle rejoué sur le **cache réel de la préprod** le 2026-11-29
00:43Z, valeurs **identiques** à celles du §4 : `A3 … LOT COMPILE AVEC CORPS (4/4 classe(s) de page)`,
`S2 : 0`, `illisibles : 0`, `A5 12/12`.

### 12.4 Un second défaut, trouvé par le même banc d'essai

La première exécution a rendu `S2 : 1` dans la section D et `S2 : 2` dans la ligne A3. Cause : au niveau
d'un script PowerShell, `$byLoader` **et** `$script:ByLoader` sont **la même variable** — le compteur
était donc compté deux fois. Les compteurs locaux portent maintenant un nom distinct. *(Rappel
d'instrument : un `0` qui n'aurait pas pu voir un `1`, et un `1` qui en cache un autre.)*

### 12.5 Ce que web2 doit attendre de la relecture sur la prod

- **A3 ne pourra plus rendre « AUCUN LOT GLOSSARY3 EN CACHE »** : soit il rend `EXECUTE SANS CORPS`
  (le lot en échec est dans le cache et il est désormais vu), soit il rend `PARTIELLEMENT MESURE` avec
  le nombre de types non chargés ;
- la ligne A3 porte désormais le détail de la détection :
  `lots porteurs de Glossary3 : … | decouverts par le message du chargeur (S2) : … | par la source generee (S3) : …` ;
- **le compte 465** est le nombre d'assemblies que web2 a relevées ; s'il les rejoue avec le contrôle
  corrigé, le compteur `S2` doit approcher ce nombre (les lots sont regroupés par famille, tous
  mesurés, cinq détaillés) ;
- si web2 Constate `illisibles : N` non nul, **ce sont des lots que le contrôle n'a pas pu lire** :
  c'est un trou àInstrumenter, pas un verdict.

> **Suite donnée (29/11).** Ces quatre points ont été relevés sur la prod par web2 : A3 rend
> `EXECUTE SANS CORPS` sur **489 classes de page sur 493 mesurées** (490 lots porteurs de Glossary3,
> `S2 : 489`, `S3 : 0`), **`illisibles : 0`**, et la ligne A3 porte le détail annoncé (§8bis). Le
> compteur S2 (489) est **proche** des 465 relevés par web2 auparavant — l'écart tient aux lots disparus au
> redémarrage du domaine d'application (149 assemblages examinés au lieu de 652, 2 lots au lieu de 490).
> L'histogramme des sections du `web.config` de la prod, lui, reste **non relevé** (§13).

### 12.6 Limites nouvelles (à énoncer, pas à cacher)

- **Le message du chargeur est localisé** (« no RVA » en anglais, « pas de RVA » en français). La
  détection **ne s'appuie pas sur la formulation** : elle s'appuie sur le **nom du type**, qui ne change
  jamais. La formulation ne sert qu'à **qualifier** le verdict ; dans une langue tierce, le lot reste
  `NON MESURE` — le contrôle n'invente jamais un verdict qu'il n'a pas lu ;
- **S3 dépend des sources générées** encore présentes dans le cache ; sans elles, et sans nom dans le
  message du chargeur, un lot reste `NON MESURE` — mais il est désormais **annoncé** ;
- un lot dont la classe est **non chargeable et non nommée** n'est pas un verdict : c'est un compte.

## 13. L'écart de taille du `web.config` : de quoi il est fait

**Question posée par web2 (c.7247810733, §5.2) :** le `web.config` de la prod pèse 74 096 o contre
110 419 o sur la préprod — **36 323 o d'écart** ; est-ce que cet écart peut concerner la compilation ?

**Mesuré sur la préprod** le 2026-11-29 avec `2398-webconfig-sections.ps1` (lecture seule : **aucune
valeur** n'est lue, affichée ou copiée — seulement des noms de sections, des plages de lignes et des
poids en octets) :

| Section (enfant direct de `<configuration>`) | Blocs | Lignes | Octets | Part |
|---|---:|---:|---:|---:|
| `runtime` | 1 | 615 | **70 240** | **64 %** |
| `dotnetnuke` | 1 | 159 | 10 091 | 9 % |
| `system.web` | 1 | 104 | 7 637 | 7 % |
| `system.webServer` | 1 | 70 | 6 801 | 6 % |
| `location` | 19 | 135 | 4 473 | 4 % |
| `configSections` | 1 | 33 | 4 069 | 4 % |
| `appSettings` | 1 | 33 | 2 136 | 2 % |
| **`system.codedom`** | 1 | 6 | **816** | 0,7 % |
| `connectionStrings` | 1 | 7 | 517 | 0,5 % |
| `resizer` | 1 | 8 | 331 | 0,3 % |
| `system.web.webPages.razor` | 1 | 8 | 280 | 0,3 % |

Lecture : **l'écart est dominé par `<runtime>`** — les *binding redirects* d'un arbre de développement
(70 240 o, 615 lignes) — et non par les réglages de compilation. Le nœud que R1 insère pèse **816 o** ;
le `<system.web>` (qui porte `<compilation>`) pèse 7 637 o. **L'écart de 36 323 o ne met donc pas R1 en
doute** : il est d'une autre nature que la compilation.

**Ce qui manque pour clore la question** : le même histogramme **sur la prod**. Il se produit avec le
même instrument, en lecture seule, sur la machine de web2 :

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File <ce dossier>\2398-webconfig-sections.ps1 -Path <web.config de la prod>
```

Les deux histogrammes se mettent bout à bout ; si `<runtime>` domine des deux côtés, l'écart estclos et
sans effet sur la compilation. ⚠️ Le chiffre de 74 096 o pour la prod reste **RAPPORTÉ** (web2), non
re-mesuré ici.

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
