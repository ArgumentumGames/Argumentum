# Le levier nommé de la base fr du bloc #2181 (`--fr-force`) — P24-54

**Date :** 2026-11-28 · **Lane :** po-2024 · **Pool :** #458, grain P24-54 (file de travail du lot)
**Base :** `origin/master` `21d64b7d` · **Outil :** `tools/458-eav-reinject.py`
**Registre :** `docs/dnn-localization/eav-content.csv` (pivot, pas la base)

> **Erratum du 02/12 (P24-81, #135 c.7345303588).** « Un seul nom » a vécu jusqu'à P24-81 : `--fr-force` accepte depuis une **liste fermée de trois noms** — le bloc, et la base fr `Link` des deux cartes de téléchargement. Les §1 à §3 et les figures du §4 décrivent l'état du 28/11 ; le §8 porte l'état du 02/12 et le §9 celui du 03/12 — **la liste en compte cinq depuis P24-87**.

---

## 1. Ce qui bloquait

La prod sert, pour la base fr du bloc « L'argumentation » (app 33, `Content`.`Text`, GUID
`8A8636A4-069A-4692-A139-4773B161931B`), un corps **plus long** que celui du registre : l'arbitrage
du 20/11 (option c) a decide que la base de la prod reste celle de la prod, et `tools/458-eav-reinject.py`
exclut donc cette cellule par defaut (`FR_EXCLUDED`). Aucune option ne levait cette exclusion — ni
l'outil, ni la sortie de l'outil, qui affirmait le contraire : « aucune option ne leve l'exclusion ».

Le grain ajoute **un seul levier, pour un seul nom** : `--fr-force GUID:CHAMP`, qui ne nomme que la
base fr du bloc. Il ne leve pas l'exclusion des sept traductions du bloc (elles restent sous
`--include-preserved-2181`), il ne touche ni aux autres entités, ni au rapport de préservation.

## 2. Ce que le levier fait, et ce qu'il refuse

- `--fr-force GUID:CHAMP` : GUID **complet** (le même validateur `FORCE_GUID_RE` que `--force` et
  `--only-cell` ; 32 hex sans tirets sont refusés), GUID indifferent à la casse, **champ comparé
  à l'identique** (`Text` ; `text` est refusé).
- Quatre refus, dont **trois avant toute lecture** (du registre et de la cible) : nom mal formé ;
  nom qui n'est pas celui du bloc (« n'accepte qu'un nom ») ; la même base nommée aussi par
  `--fr-exclude`. Le quatrième — la base **hors du périmètre** `--only-cell` — se calcule après la
  lecture du registre, avant la connexion. Pour les quatre, la suite épingle qu'aucune requête
  n'est partie.
- Levé sur cette base, l'exclusion devient une réécriture **nommée** : la cellule passe de
  `FR_EXCLUDED` à `FR_FORCE`, et le dry-run l'annonce ligne par ligne (GUID complet, champ, longueurs
  avant/après).
- La valeur d'avant est sauvegardée **avant** l'appel au writer, dans
  `reinject-fr-force-prior-<stamp>.json`.

## 3. Le writer et la garde

**Branche `FR_FORCE` du script writer** — même discipline que `--force` : la rangée est épinglée
(`TOP 1 … ORDER BY v.ValueId DESC`, dimension 0), lue **sous verrou** (`UPDLOCK, HOLDLOCK`) ; la
valeur en base est comparée **ordinalement** à celle du dry-run, sinon refus et `ROLLBACK` ; l'écriture
est `UPDATE … WHERE ValueId=@vid` et doit toucher **exactement une** rangée, sinon refus ; la branche
se termine par `continue` — le chemin `FR_UPDATE` n'est pas pris pour une base nommée.

**Garde « #2181 identique »** — elle n'accepte la réécriture que si **exactement un** `FR_FORCE`
porte le GUID littéral du bloc et le champ `Text` (comparés dans le script, pas dans la charge utile),
que la rangée réécrite est celle du dry-run, et que la base vaut le registre. Sans ce nom, le refus
d'avant (« valeur de base MODIFIEE ») s'applique comme avant.

**Post-contrat après le COMMIT** — la base est sur la rangée du dry-run, elle vaut le registre, elle
diffère de la valeur d'avant, et les sept News #2182 sont intactes. Sinon : verdict
« ⚠️ PRESERVATION A QUALIFIER », code de sortie 1.

## 4. Mesures

| Figure | Nature | Comment la re-mesurer |
|---|---|---|
| Base fr du bloc au registre : **6 687 caractères** | **mesuré** | `read_registry` + `build_fr_plan` de l'outil sur `docs/dnn-localization/eav-content.csv` (hors ligne) |
| Empreinte de cette valeur : `ae3f216e504ec7c923d8dfa9a750971c9a9645669f0b98944e023d234a5d30d4` | **mesuré** | `sha256` des octets **UTF-8** de la valeur (la même convention que le chiffre rapporté) — en UTF-16-LE : `1f44148c8896c50e9567b8c7fa1bd127d58fe6c8f86026cc20950da0ac143081` |
| Base fr du bloc servie : **6 709 caractères**, `9bd05ea5ae5d…`, ValueId 27 942 | **rapporté** (web2, #2181 c.7218258887) | non re-mesuré par cette lane (ni base, ni préprod) |
| Écart : **22 caractères** | **dérivé** (6 709 rapporté − 6 687 mesuré) | idem |
| Suite de gardes : **93 cas, tous verts**, ~2 s | **mesuré** | `python tools/test_458-eav-reinject-guards.py` |
| Batterie de mutations : **témoin 93/93, 59 mutants sur 59 vus** par le cas nommé d'avance | **mesuré** | `python tools/2181-reinject-mutations.py` (hors CI) |
| Script writer : 18 222 caractères / 264 lignes (master : 14 573 / 217) | **mesuré** | `len(WRITER_PS)` — sous la limite de ligne de commande Windows (32 767) ; un cas de la suite l'épingle |

La valeur du registre contient 41 LF nus et aucun CR : ce sont des fins de ligne **de contenu**
(le corps est du HTML `<p>`), pas du transport. La comparaison du writer est donc une égalité de
chaîne, pas une égalité de lignes. L'empreinte de l'outil lui-même (celle de sa sonde de préservation)
est en UTF-16-LE, l'encodage natif d'une colonne `nvarchar` ; celle du tableau est en UTF-8, la
convention du chiffre rapporté — les deux se calculent, aucune ne vaut « la » bonne.

## 5. « Sans le levier, le comportement de master est inchangé » — mesuré

Douze scénarios du même banc synthétique (périmètre vide, drapeau du bloc, les 7 traductions, la base
fr nommée, la passe de 11 cellules de W2-09, une base qui dérive hors bloc, un apply refusé, un apply
avec capteur) rejoués avec l'outil de `master` puis avec celui de la branche, **sans `--fr-force`** :

- **8 scénarios sur 12 sont identiques** — même code de retour, même sortie, même rapport JSON, et
  même contenu transmis au writer (contrôle par un capteur) ;
- les 4 autres ne diffèrent que par **deux phrases** : celles qui affirmaient chez master qu'« aucune
  option ne lève l'exclusion » — devenues fausses avec le levier ;
- le rapport JSON ne porte **aucune** section du levier tant qu'il n'a pas servi (`fr_named` n'existe
  que s'il y a une réécriture nommée), et le fichier de résultat `reinject-result-*.json` ne porte sa
  clé (`base_fr_2181_reecrite_nommee`) que si le plan nomme la base : sans lui, l'un et l'autre sont
  ceux de master, octet pour octet ;
- `run_writer` lui-même, joué sans le levier avec un writer factice (`subprocess.run` remplacé) :
  même code de retour, même sortie, même charge utile, mêmes fichiers dans le dossier de sauvegarde et
  même contenu — le fichier de résultat y compris.

La comparaison rejoue le même banc avec les deux versions de l'outil chargées depuis leur chemin
(`importlib`), et normalise le seul élément qui diffère par construction : le dossier temporaire.
**Le banc de comparaison est un script de mesure local, non commité** : ces 12 scénarios ne se
rejouent pas depuis le dépôt seul. Ce qui est commité et rejouable hors ligne, ce sont la suite
(93 cas) et la batterie (59 mutations).

## 6. Ce qui n'a **pas** été vérifié

- **La branche `FR_FORCE` du writer n'a jamais été exécutée contre une base** (ni base, ni
  transaction, ni `apply` réel) : ses lignes sont lues, et les lignes de *décision* de la garde
  « #2181 identique » sont jouées sous PowerShell sur une charge utile factice. L'exécution réelle
  reste à la lane qui sert la base.
- La présence de `pwsh` sur l'image `ubuntu-latest` n'est pas présumée : le job CI installe un shell
  s'il n'y en a pas, et le cas « garde jouée sous powershell » **rougit** en CI au lieu de se sauter
  (un contrat aveugle ne doit pas être vert).
- Le chiffre servi (6 709 caractères, empreinte, ValueId) est **rapporté**, pas re-mesuré ici.
- Le dry-run sur la base servie n'a pas été rejoué par cette lane.
- La comparaison « sans le levier » du §5 a été jouée **une fois**, sur l'état final des fichiers,
  par un banc local non commité : elle n'est pas gardée par la CI, seulement rapportée ici.

## 7. Reproduire, hors ligne

```bash
python tools/test_458-eav-reinject-guards.py     # 93 cas, aucune connexion
python tools/2181-reinject-mutations.py          # témoin 93/93, puis 59 mutations, chacune vue par son cas
```

Le levier se joue sur le banc synthétique de la suite :

```bash
python tools/458-eav-reinject.py --config <web.config cible> --fr-force 8A8636A4-069A-4692-A139-4773B161931B:Text
python tools/458-eav-reinject.py --config <web.config cible> --fr-force 8A8636A4-069A-4692-A139-4773B161931B:Text --apply --backup-dir <hors-depot>
```

Le premier passage est à blanc (aucune écriture) : il annonce la réécriture nommée, sa ligne, et les
longueurs avant/après. Le second exige `--backup-dir` hors du dépôt, sauvegarde la valeur d'avant, et
n'écrit qu'après les refus du writer.

---

## 8. P24-81 (02/12) — la liste fermée, et les deux cartes de téléchargement

**Date :** 2026-12-02 · **Pool :** #458, grain P24-81 · **Décision :** coordination du 02/12, #135 c.7345303588 (révisable par l'owner) — la page Cartes passe sur la pré-version `v2.1.0-review`.

### 8.1 Le levier accepte trois noms, pas un de plus

`FR_FORCE_NAMES`, dans `tools/458-eav-reinject.py` : une entrée par nom, portant la décision qui l'y met.

| Nom (`GUID` complet, champ) | Carte | Décision |
|---|---|---|
| `8A8636A4-069A-4692-A139-4773B161931B`, `Text` | le bloc « L'argumentation » | #2181 c.7218258887 ; #2181 c.7256008446 (décision 2) |
| `6A24AE92-8177-44EF-841B-6A7C41937597`, `Link` | Print and Play léger | #135 c.7345303588 |
| `C50AC298-0283-46F8-A86D-72E5115F7BF5`, `Link` | affiche A0 | #135 c.7345303588 |

- Tout autre nom est un **REFUS avant toute lecture** ; le refus imprime la liste entière, décision par décision.
- **Le bloc s'écrit seul.** Nommé avec une autre base : REFUS avant toute lecture. La garde de préservation (writer et post-contrat) ne cède que pour **un seul** `FR_FORCE`, le sien — nommé avec une carte, la transaction aurait été écrite puis roulée.
- **Nommer une carte ne lève pas l'exclusion du bloc** : il reste `FR_EXCLUDED`. La généralisation naïve (`if named:` au lieu de `if levier in named:`) la levait : la base du bloc passait en `FR_DRIFT`, et un `--apply` non borné l'aurait réécrite par le chemin commun, sans que personne l'ait demandé (mutant N104).
- **Chaque nom doit être dans le plan** — hors du périmètre `--only-cell`, ou base vide au registre : REFUS, qui nomme les absents et eux seuls. L'ancienne ligne ne refusait que si *aucun* nom n'y était : un nom de trop passait sans un mot.
- La sauvegarde d'avant (`reinject-fr-force-prior-*.json`) porte, pour chaque base nommée, **sa** rangée (`base_value_id` : le `ValueId` maximal lu au dry-run). Elle portait celle du bloc pour toute base (mutant N106) : un retour arrière lu dessus réécrivait la rangée du bloc pour une carte. Ce `ValueId` **renseigne** — le writer choisit et vérifie sa rangée dans la transaction, sous verrou, et ne compare pas cet identifiant.
- **Constat** : sans `--fr-force`, les deux cartes ne sont pas exclues par défaut. Leur base fr dérive (`FR_DRIFT`) et suit le chemin commun. Le levier les **nomme** ; il ne les autorise pas.

### 8.2 Le registre et le dérivateur

- **Registre** (`docs/dnn-localization/eav-content.csv`) : les 8 cellules de `C50AC298-…|Link` visent `https://github.com/ArgumentumGames/Argumentum/releases/download/v2.1.0-review/Argumentum_Fallacies_Web_A0_<lang>.pdf` (avant : une archive ZIP servie, en fr seul). La ligne `6A24AE92-…|Link` portait déjà ses 8 URL `-review` : inchangée.
- **Dérivateur** (`tools/458-derive-run-registry.py`) : il conserve désormais la ligne `6A24AE92-…|Link` (673 → 21 retirées → 652 conservées) et n'admet que les 16 URL `-review` **exactes** de ces deux lignes, chacune dans la colonne de sa langue. Toute autre chaîne `-review` dans ce qui reste est un STOP. L'arbitrage du 22/11 (aucune URL de pré-release n'atteint le site) est donc desserré pour ces deux cartes, et elles seules.

### 8.3 Mesures (02/12)

| Figure | Nature | Comment la re-mesurer |
|---|---|---|
| Registre : **1 ligne modifiée**, aucune autre | **mesuré** | `git show --numstat --format= <commit du grain> -- docs/dnn-localization/eav-content.csv` → `1 1` |
| Registre : **1 092 408 octets** (avant 1 091 631 : +777), sha256 `f6e002faf4897bc8…` | **mesuré** | `git show <ref>:docs/dnn-localization/eav-content.csv \| sha256sum` (et `\| wc -c`) — sur le blob, jamais sur la copie de travail |
| BOM absente ; 216 CRLF et 5 333 LF, inchangés (une ligne remplacée par une ligne) | **mesuré** | lecture binaire du blob : `raw.count(b"\r\n")`, `raw.count(b"\n")` |
| Dérivée : 673 → **21 → 652** ; sha256 `0890b5f523d2ae95…`, **1 083 582 octets** (avant : 22 → 651, `d920e65d…`, 1 081 676) | **mesuré** | `python -I tools/458-derive-run-registry.py docs/dnn-localization/eav-content.csv <out.csv>` |
| Entre les deux dérivées (outil et registre d'avant, puis d'après) : **1 ligne ajoutée** (`6A24AE92-…\|Link`), **8 cellules modifiées** (`C50AC298-…\|Link`, les 8 langues), rien d'autre | **mesuré**, script de session non commité | comparer les deux sorties, clé par clé puis cellule par cellule |
| Suite de gardes : **192 cas** (avant 174) | **mesuré** | `python tools/test_458-eav-reinject-guards.py` |
| Batterie : **105 mutants sur 105 vus** par leur cas (avant 99) ; les six nouveaux par assertion | **mesuré** | `python tools/2181-reinject-mutations.py` |
| Contrat du dérivateur : **6 cas** (avant 5) | **mesuré** | `python tools/test_458-derive-run-registry.py` |
| Les 16 URL répondent **200** à une requête `HEAD` | **mesuré** le 02/12, ponctuel | `curl -sIL -o /dev/null -w "%{http_code}" <URL>` |

### 8.4 W2-36 — ce qui est attendu, et par qui

Après fusion, l'essai borné appartient à **web2** : périmètre `--only-cell` réduit aux 16 cellules des deux cartes, plus les deux noms `--fr-force`. Plan attendu : **2 `FR_FORCE`** (les deux bases fr), **14 `INSERT`** (les 7 traductions de chaque carte), **0 autre écriture**. La suite rejoue ce plan hors ligne, sur une cible synthétique (`LevierListeFermee`) : c'est ce que l'apply **transmet** qui est affirmé, pas un effet en base.

### 8.5 Ce qui n'a **pas** été vérifié

- **Aucune base n'a été lue ni écrite** par cette lane : ni dry-run, ni apply, ni dépôt de la copie d'exécution pour le staging.
- Le script writer n'est pas exécuté (aucune base) : sa branche `FR_FORCE` est lue, et les lignes de décision de la garde « #2181 identique » sont jouées sous PowerShell devant deux `FR_FORCE` de cartes — le bloc intact passe, modifié il refuse.
- Les 16 URL ont répondu 200 le 02/12 : une mesure ponctuelle, pas une garantie de disponibilité.

---

## 9. P24-87 (03/12) — les deux bases fr de W2-40

**Date :** 2026-12-03 · **Pool :** #458, grain P24-87 · **Décision :** ai-01 du 03/12, #2173 c.7378251852 (volet (a), révisable par l'owner) — les 9 cellules de W2-40 se posent par cet outil, et l'outil n'écrit une base française que par `--fr-force`.

### 9.1 Ce qui a changé

`FR_FORCE_NAMES` compte désormais **cinq** noms : le bloc, les deux cartes de téléchargement (§8), et les deux **cellules françaises de base** de W2-40.

| Nom (`GUID` complet, champ) | Cellule | Décision |
|---|---|---|
| `830C93A5-68F0-423B-B385-20E72251A3CC`, `Link` | le lien « En savoir plus » de la page des sophismes (app 33) | #2173 c.7378251852 (décision d'ai-01 du 03/12) |
| `857B89C4-AE62-4376-AC23-C728213800D9`, `Content` | le corps de l'actu « Lancement d'Argumentum » (app 52) | #2173 c.7378251852 (décision d'ai-01 du 03/12) |

- Les deux sont des **bases** (dim-0) : la colonne `fr` du registre. Le lien n'a qu'une cellule — un lien ne se traduit pas ; le corps de l'actu en a huit (la base et ses sept traductions). De là les **9 cellules** de W2-40.
- Tout autre nom reste un **REFUS avant toute lecture** ; le refus imprime la liste entière, décision par décision (désormais cinq lignes).
- Le bloc s'écrit toujours **seul** ; nommer une base ne lève pas son exclusion par défaut.

### 9.2 Les cas de contrat

La suite de gardes gagne une classe, `LevierW240` (huit cas), sur un banc synthétique **completé** de W2-40 :

- une **ancre** dans l'app 33 et une dans l'app 52, dont la base servie vaut le registre : sans elles, G2 ne reconnaîtrait pas ces apps (une app dont la seule cellule de base dérive est `irrésolvable` — cf. P24-67), et le banc ne mesurerait qu'un refus de carte ;
- les deux cellules de W2-40, au registre et sur la cible, avec une base fr **servie différente** — c'est la dérive que le levier nomme.

| Cas | Ce qu'il fixe |
|---|---|
| l'ancre | les deux noms désignent des cellules **réelles** du registre officiel (app 33 / app 52 ; la base du lien seule, la base de l'actu et ses sept traductions) ; le cas se saute hors du dépôt (copie de batterie) |
| sans le levier | les deux bases suivent la règle commune : `FR_DRIFT: 2`, pas `FR_FORCE` |
| le levier | les deux bases nommées : `FR_FORCE: 2` |
| le plan attendu | 9 `--only-cell` + 2 `--fr-force` → `FR_FORCE: 2`, 7 `INSERT`, ni conflit ni cible manquante, « plan coherent » — le plan que la décision attend de l'essai à blanc |
| l'apply | le writer reçoit exactement cela : 7 `INSERT` (les sept dimensions du corps de l'actu) et 2 `FR_FORCE`, chacune dans **son** app (33 et 52) |
| un nom hors liste | un quasi-identique (un chiffre de différence), la même entité sous un autre champ : REFUS **avant toute lecture**, la liste des cinq imprimée |
| la mutation | la garde de liste neutralisée : le quasi-identique meurt plus loin, sur un **autre** message — le rouge du cas de liste est ce qui prouve que la garde mord |
| une entrée retirée | le nom de l'entrée retirée est refusé, l'autre passe encore |

### 9.3 Mesures (03/12)

| Figure | Nature | Comment la re-mesurer |
|---|---|---|
| Liste fermée : **5 noms** | **mesuré** | `python -I -c "import importlib.util as u; s=u.spec_from_file_location('t','tools/458-eav-reinject.py'); m=u.module_from_spec(s); s.loader.exec_module(m); print(len(m.FR_FORCE_NAMES))"` |
| Registre : `830C93A5…\|Link` (app 33, base seule) et `857B89C4…\|Content` (app 52, base + 7 traductions) | **mesuré** | `grep -n "830C93A5-68F0-423B-B385-20E72251A3CC\|Link\|857B89C4-AE62-4376-AC23-C728213800D9\|Content" docs/dnn-localization/eav-content.csv` |
| Suite de gardes : **200 cas** (avant 192), tous verts | **mesuré** | `python -I tools/test_458-eav-reinject-guards.py` |
| Batterie : **témoin 200/200** (aucun rouge), **107 mutants sur 107 vus** par le cas nommé d'avance (avant 105) ; `N107` et `N108` — une entrée de W2-40 retirée chacune — rougissent **23 cas** | **mesuré** | `python -I tools/2181-reinject-mutations.py` (hors CI) — verdict « chaque mutation est vue par son cas », code de sortie 0 |

### 9.4 Ce qui n'a **pas** été vérifié

- **Aucune base n'a été lue ni écrite** par cette lane : ni dry-run, ni apply, ni la pose de W2-40, qui reste à web2.
- L'essai à blanc de l'outil sur la base servie **n'a pas été joué** : le plan ci-dessus est celui d'un banc synthétique, pas celui de la base. C'est web2 qui le joue, et c'est lui qui pose si le plan est exactement celui-là (décision d'ai-01 du 03/12, volet (a)).
- Le script writer n'est pas exécuté (aucune base) : sa branche `FR_FORCE` n'est pas jouée pour ces deux noms.
- La garde « #2181 identique » n'est pas rejouée devant ces deux `FR_FORCE` : elle ne cède que pour le nom du bloc (§3), et les deux noms de W2-40 ne la concernent pas.
