# P24-200 (#654) — l'écriture de `mnemonics_to_latin.py --apply` n'est plus qu'une réécriture du corpus

> **Objet du grain.** La file de #458 porte, depuis le 29/12, la ligne « **P24-200** : ton grain réservé derrière #2793 ». L'objet est celui que po-2024 a lui-même écrit dans le corps de [#2793](https://github.com/ArgumentumGames/Argumentum/pull/2793) (et repris dans celui de [#2808](https://github.com/ArgumentumGames/Argumentum/pull/2808)) :
>
> > « `tools/mnemonics_to_latin.py --apply` n'est pas exact au bit près sur le corpus d'aujourd'hui : l'outil re-sérialise le fichier entier, et le témoin de round-trip échoue (932 035 octets au lieu de 932 041). **Signalé, non corrigé : c'est un autre grain, qui touche l'outil et pas ce corpus.** »
>
> **Il touche l'outil, et pas le corpus.** Aucun CSV n'est modifié par cette PR.

## Le défaut, mesuré

`apply_plan` re-sérialisait le **fichier entier** avec `csv.writer` (`QUOTE_MINIMAL`, `CRLF`) au lieu d'éditer les seules cellules visées. Deux conséquences, mesurées le 01/01/2027 :

| Cas | Commande | Avant | Après |
|---|---|---|---|
| Plan **vide** (le corpus est converti : plus rien à convertir) | copie hors dépôt du CSV des Vertus, puis `--apply` | **932 041 → 932 035 octets**, sha256 `1795301f…` → `23cb971f…`, **exit 0**, message « Applied 0 replacement(s) » | **0 octet changé**, sha256 identique, exit 0 |
| Plan **non vide** | CSV synthétique dont les champs vides sont écrits `""` (guillemets superflus, cas réel du corpus) | les `""` des cellules **non visées** perdent leurs guillemets, la cellule visée les perd aussi : **le diff porte des octets qu'aucune cellule n'a demandés** | **seuls les octets de la cellule visée** changent |

La première ligne est un **défaut silencieux** : un outil qui réécrit le corpus pour zéro conversion, sans erreur, sans code de sortie non nul. La règle du dépôt sur les CSV de données est l'édition chirurgicale, Preservation des octets ([`AGENTS.md`](../../AGENTS.md) § 4) ; un outil qui réécrit le fichier entier n'est pas cette édition.

La seconde ligne montre le même défaut quand l'outil a quelque chose à faire : la ré-sérialisation normaleise le quoting de toutes les cellules du fichier, pas seulement de celle visée.

## Le correctif

L'écriture devient **chirurgicale et exacte au bit** :

- le fichier est découpé en **enregistrements** (coupe respectueuse des guillemets) et chaque champ est **localisé à l'octet** dans son enregistrement ;
- seule la plage d'octets de la **cellule visée** est remplacée ; tous les autres octets — quoting, délimiteurs, fins de ligne, BOM — sont recopiés tels quels ;
- la valeur remplacée garde le **style de guillemets** de la cellule d'origine.

Trois garde-fous, tous dans `apply_plan` :

1. **le scanneur doit décoder comme la bibliothèque standard** : chaque enregistrement est comparé à `csv.reader` ; si les deux divergent, **rien n'est écrit** (`ValueError`) ;
2. **une cellule n'est réécrite que si sa sérialisation se rejoue exactement** (`serialize_field(valeur, guillemets) == octets trouvés`) ; sinon, refus ;
3. **un plan vide n'ouvre pas le fichier en écriture** : le corpus reste identique.

La coupe d'enregistrements et le scan de champs sont écrits dans l'outil (`split_records`, `scan_fields`, `serialize_field`) ; ils sont vérifiés contre `csv.reader` sur **tout** le fichier à chaque écriture.

## Les contrôles

Trois contrôles ajoutés au contrat `tools/test_mnemonics_to_latin.py` (**35 → 38 cas**), tous dans les deux sens :

| Contrôle | Ce qu'il voit |
|---|---|
| `test_apply_with_an_empty_plan_leaves_the_file_byte_identical` | un plan vide ne change **aucun** octet (fixture synthétique, champs vides écrits `""`) |
| `test_apply_changes_only_the_bytes_of_the_target_cell` | un plan non vide change **seulement** les octets de la cellule visée (les guillemets des cellules non visées restent) |
| `test_apply_on_the_real_corpus_changes_no_byte` | sur le **corpus réel** copié hors dépôt : taille et octets identiques après `--apply` |

#### Contrôle inverse, rejoué le 01/01/2027

L'outil d'avant (`origin/master`, `tools/mnemonics_to_latin.py`) remis en place par copie : le banc donne **3 rouges sur 3** (`FAILED (failures=3)`, 35 autres cas verts). L'outil restauré par copie, sha256 identique à celui du départ : banc **38 cas, `OK`, exit 0**. Les trois contrôles mordent donc, ils ne sont pas verts par construction.

Le plan de la CI (`mnemonics-to-latin`) suit le nombre de cas : **plancher 35 → 38**.

## Ce qui n'est pas vérifié ici

- **Aucun CSV n'est modifié** : le corpus est lu et copié, jamais réécrit ; la régression est rejouée sur une copie hors dépôt.
- **La régression `csv.reader` n'est pas rejouée sur un CSV qui contient une cellule à ligne(s) intégrée** : le scanneur les accepte (une cellule guillemetée peut contenir un saut de ligne, il reste dans son enregistrement), mais **le CSV des Vertus n'en contient aucune** — mesuré : 224 rangées, **0** cellule à ligne intégrée — et la garde 1 (comparaison avec `csv.reader`) la couvre si un jour il y en a une.
- **Le gain de l'outil n'est pas rejoué sur les 66 cellules de #2328** : la conversion elle-même n'est pas modifiée ; ce qui change, c'est la façon dont le fichier est écrit.
- **Le runner GitHub** : le job est joué par la CI de la PR ; le verdict du run reste à lire sur la tête.
- **Le contenu des cartes** n'est pas touché : ni le CSV, ni l'export 2sxc, ni les rendus.
- Le **brouillon [#2808](https://github.com/ArgumentumGames/Argumentum/pull/2808)** (Q-REMARQUES) attend la réponse du mainteneur ; il touche le même fichier de test (35 → 40 cas) et le même plancher de CI : l'ordre de fusion appartient à ai-01.

## Le lien

- Issue de l'outil : #654 ; PR de la conversion du corpus : #2328 (`30f33429`) ; grain qui a repinné le contrat : P24-199 ([#2793](https://github.com/ArgumentumGames/Argumentum/pull/2793)), fiche `docs/quality/654-p24-199-jetons-latlins-mnemoniques-2026-12-29.md`.
- Grain P24-200 de #458 ; garde d'inventaire : #2769 (P24-178).

*po-2024*
