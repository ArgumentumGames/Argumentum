# P23-72 (#135) — outil de création des 3 cartes `Link` manquantes, page Téléchargements

**Date :** 2026-12-06 · **Grain :** P23-72 du pool #458 · **Lane :** po-2023 · **Exécutant :** web2

## Ce que le grain demande

La page Téléchargements (app 33, onglet 150, module 593, groupe `Content` = entité 10071)
porte six cartes `Link`. Trois cartes Print and Play manquent : **494AB453** (scénarios
complet), **8BF57CB5** (scénarios allégé), **AA9754AF** (sophismes complet). Leurs textes
en 8 langues et leurs URL `v2.1.0-review` sont déjà au registre
(`docs/dnn-localization/eav-content.csv`) ; il manque le geste : créer l'entité et
l'insérer **dans l'ordre du groupe**.

## L'outil

`tools/135-p23-72-create-link-entities.py` — std-lib seule, mode isolé (`-I`), aucune
dépendance externe ; la lecture réutilise le transport éprouvé de
`tools/458-eav-content-export.py` (une requête, `SqlDataReader`, JSON lines).

Trois modes, tous exécutés par **web2** (aucun accès base par po-2023) :

| Mode | Ce qu'il fait | Sortie |
|---|---|---|
| `--plan` | SELECT seuls ; imprime le plan complet (entités, valeurs, dimensions, ordre) | 0 = plan cohérent, 1 = refus nommé |
| `--rehearse` | **une** transaction : écritures, relecture complète in-tx, puis ROLLBACK ; **relit ensuite l'état** et le compare à l'état d'avant | 0 = état rendu à l'avant, 1 = écart |
| `--apply` | la même transaction, COMMIT, après sauvegarde du plan et de l'inverse hors dépôt | 0 = posé |

L'inverse est **écrit avant la pose** et gardé sur la valeur posée : il ne touche une
ligne que si celle-ci vaut encore ce que la pose y a écrit (`THROW 50001` sinon).

## Ce qui est mesuré (dépôt seul, 06/12/2026)

- Les 3 cartes portent **7 champs et 34 valeurs non vides** chacune : 4 champs × 8 langues,
  plus `Image` (fr) et `Window` (fr) ; `Icon` est vide partout, donc aucune valeur n'est
  écrite pour lui.
- Les types de champ (`Title`/`Description`/`Icon`/`LinkText`/`Window` = String,
  `Image`/`Link` = Hyperlink) sont **lus au registre et vérifiés**, jamais supposés.
- Le groupe stocke sa liste ordonnée dans `TsDynDataEntity.Json` (mesure du 26/10,
  `458-newsletter-store-chain-2026-10-26.md`). L'outil y cherche **l'unique** liste dont
  les valeurs sont exactement les GUIDs courants dans l'ordre ; deux candidates, zéro, ou
  une liste d'un seul élément = refus qui **nomme** les candidates.
- La cible **synthétique** (SQLite, construite en mémoire depuis le registre suivi par git)
  joue le plan entier : création des 3 entités, valeurs, dimensions, ordre du groupe,
  relecture valeur par valeur **et** dimension par dimension, puis l'inverse comparé à
  l'instantané d'avant — **l'inverse généré, joué tel quel** (§ *N1 et N2*), portant
  **trois gardes** (§ *Contre-revue*).

## Le self-test (câblé en CI, job `p23-72-create-link-entities`)

**55 contrôles, 0 échec**, **0,14 s** (mesuré : trois lancements du sous-processus, Python
3.13, Windows — 0,14 / 0,14 / 0,13 s), hors ligne :

- création / ordre / relecture / inverse identique à l'instantané d'avant. **L'inverse joué
  est l'inverse généré** — le texte `.sql` que web2 gardera, lu ligne par ligne et traduit
  vers SQLite ; il n'existe plus de seconde lecture écrite en Python ;
- le **comparateur d'états** qui sert de preuve de ROLLBACK est éprouvé à part :
  état identique rendu conforme ; **un caractère changé à longueur égale** est vu ;
  ordre permuté vu ; et **C11 construit le comparateur naïf** (`length_only`) puis le
  confronte à `compare_states` sur le **même** couple d'états : les deux doivent
  diverger, sinon l'égalité caractère par caractère ne porte pas le verdict ;
- **7 refus nommés, chacun vérifié par son message** (le motif est exigé ; une exception
  autre que `SystemExit` compte comme **échec du contrôle**, pas comme un refus) : ancre
  absente de l'ordre, carte déjà présente en base, ordre courant introuvable dans le
  Json, Json sans liste de GUID, deux listes candidates, doublon dans le nouvel ordre,
  type de champ non conforme au content type ;
- **les trois gardes de l'inverse, chacune par un état qui la fait parler** : le rejeu pose,
  mute l'état, joue le SQL généré, puis exige un refus qui **nomme la ligne mutée** (champ,
  dimension, entité) et un état intact — la preuve qu'aucune écriture n'a précédé le refus.
  Valeur éditée (C12, C13) ; entité absente (C14) ; dimension changée (C20) ; Json du groupe
  modifié (C21) ; entité passée dans un autre app (C22) ; content type renommé (C23) ou
  passé dans un autre app (C29) ; valeur éditée **sous un joker** `LIKE` (`_`, `%`) d'une
  valeur posée — plan fabriqué, car le registre peut ne pas en porter (C24) ; deux valeurs
  de la même carte qui changent de champ (C27) ; attribut supprimé logiquement (C28) ;
  valeur disparue de l'app mais portée par un **homonyme du GUID** dans un autre app — état
  fabriqué (C30). Un état **sain** rend l'état d'avant (R10) : une garde qui refuserait
  toujours rougit là. Un énoncé hors des formes connues est refusé sans rien écrire (C25) ;
  un texte posé portant un saut de ligne est refusé **à la génération** (C26) ;
- le SQL **généré** porte une garde `50001`, une `50002` par entité et une `50003` par
  valeur, **toutes avant le premier `DELETE`** (C15, C16) — le compte et l'ordre disent
  qu'elles sont là, les contrôles ci-dessus disent ce qu'elles comparent ;
- **la lecture d'après une répétition** : dans l'état « cartes présentes » (celui d'un
  ROLLBACK raté), `read_live` refuse en nommant les cartes, et la **même** lecture avec
  `preconditions=False` passe — le verdict de ROLLBACK peut donc parler ;
- **4 mutants**, chacun rougissant **son** verdict **par le mécanisme attendu** (le seau
  est exigé) : une valeur retirée, une dimension débranchée (le premier porteur d'une
  dimension, pas la première valeur — la ramener à zéro ne mutait rien), ordre sans la
  deuxième carte, valeur altérée. Un **accident** du payload (champ inconnu) n'est pas
  compté comme mutant tué : il rougit le contrôle.

Chaque correction de la contre-revue a son **contrôle inverse**, rejoué sur une copie du
fichier : comparateur dégradé → C9 **et** C11 rougissent ; messages de `_current_order`
vidés → C4 et C5 rougissent ; mutant remplacé par un accident → C17 rougit ;
`preconditions` ignoré → C19 rougit ; garde `50003` retirée → C15 rougit ; condition de
valeur aveuglée dans le SQL généré → C12, C13, C24 et C27 rougissent ; garde d'entité
retirée → C14 rougit.

## Contre-revue po-2024 (06/12) — quatre constats, tous traités ici

| Constat | Ce qui était faux | Correction | Contrôle qui le tient |
|---|---|---|---|
| **F1** | C11 n'appelait jamais `compare_states` : un comparateur « longueurs seules » laissait C11 **verte** (c'est C9 qui portait la preuve) | `length_only()` construit et confronté à `compare_states` sur le même couple | C11 rougit quand `compare_states` est dégradé |
| **F2** | « 7 refus nommés » et « chacun son verdict » n'étaient pas mesurés : messages vidés → 25/0 ; un accident comptait comme mutant tué | `refuses(name, fn, motif)` et `mutant(name, mutate, seau)` asservissent le message et le seau ; toute exception qui n'est pas un `SystemExit` **échoue** | C4/C5 rougissent sur messages vidés ; C17 et le mutant « accident » |
| **F3** | une répétition dont le ROLLBACK a échoué sortait par « carte(s) déjà présente(s) » : le verdict de ROLLBACK était inatteignable | `read_live(..., preconditions=False)` pour la lecture d'après, et un refus de relecture devient un `VERDICT: ECHEC` nommé | C18 (refus nommé) et C19 (la lecture d'après passe) |
| **F4** | `inverse_sql` n'avait **qu'une** garde (Json du groupe) là où sa docstring en annonçait trois ; les `DELETE` ne portaient que GUID+AppId | gardes `50002` (entité présente) et `50003` (valeur, attribut, content type, dimension), **toutes avant la première écriture** | C12, C13, C14, C15, C16 — et, depuis le delta ci-dessous, **C20 à C30** pour leurs conditions |

Deux chiffres corrigés au passage, sur la mesure et non sur la description : la durée du
self-test est **0,14 s** (la fiche, l'entrée de registre et le corps de PR disaient « ~1 s »),
et les mutants du banc de rendu `2173-p23-74` n'ont rien à voir avec ceux-ci (autre grain).

## Contre-revue po-2024 du delta — N1 et N2 (06/12), traités dans le même grain

Sur `56dc5072`, po-2024 a reproduit F1–F4 avec ses propres mutants, puis a relevé que **les
conditions des gardes générées n'étaient tenues par aucun contrôle** : C15 comptait les
`THROW`, C16 ordonnait les `DELETE`, et **six mutants** gardant compte et ordre laissaient la
suite verte (`33 contrôles, 0 échec`). N2 : la garde rejouée (Python) et la garde générée
(T-SQL) n'étaient pas la même — `ct.Name` manquait au rejeu.

**Traitement** : le rejeu ne passe plus par une lecture parallèle. `play_generated` joue
**l'inverse généré tel quel** — un énoncé par ligne, chaque forme reconnue, tout le reste
refusé nommément — sur la cible synthétique. Il n'y a plus deux gardes à aligner : il n'y en
a qu'une. Chaque refus de valeur est asservi à **sa ligne** (champ, dimension, entité) : le
motif « ne vaut plus ce que la pose y a écrit » est commun aux gardes `50001` et `50003`, et
une garde qui jette toujours l'aurait satisfait.

Les six mutants de po-2024, rejoués sur des **copies** de l'outil (substitution exacte,
processus entier), et dix autres écrits pour tenir chaque condition du texte généré :

| Mutant sur l'outil | Ce que ferait l'artefact que web2 jouerait | Contrôles rouges |
|---|---|---|
| `AND v.Value = %s` → `v.Value = v.Value` | supprime une valeur éditée | C12, C13, C24, C24b, C27, C27b |
| `COALESCE(vd.DimensionId, 0) = %d` → `%d IS NOT NULL` | ne compare plus la dimension | C20, C20b |
| `Json <> %s` → `Json <> N'jamais'` | refuse toujours | R10 |
| `Json <> %s` → `Json <> Json` | ne refuse jamais : écrase le Json d'un groupe modifié | C21, C21b |
| garde `50002` : `AppId = %d` → `AppId = AppId AND %d IS NOT NULL` | accepte une entité d'un autre app | C22 |
| garde `50002` : `EntityGuid = %s` → `EntityGuid = EntityGuid` | n'identifie plus l'entité | C14, C22 |
| garde `50002` → `IF N'toujours' IS NOT NULL OR 33 = 33` | jette toujours | R10 |
| `v.Value = %s` → `v.Value LIKE %s` | la comparaison devient un motif | C24, C24b |
| garde `50003` : `ct.Name = %s AND ct.AppId = %d` → deux `IS NOT NULL` (N2) | ne reconnaît plus le content type | C23, C23b, C29, C29b |
| garde `50003` : `a.StaticName = %s` → `%s IS NOT NULL` | ne compare plus l'attribut | C27, C27b |
| garde `50003` : `a.TransDeletedId IS NULL` retiré | ignore un attribut supprimé | C28, C28b |
| garde `50003` : `ct.AppId = %d` → `%d IS NOT NULL` | ignore l'app du content type | C29, C29b |
| garde `50003` : `e.AppId = %d` → `%d IS NOT NULL` | un homonyme du GUID dans un autre app tient lieu de la valeur posée | C30, C30b |
| le rejeu **avale** les énoncés illisibles | une garde qui jette toujours passe pour jouable | C25 (deux lignes) |
| le rejeu ne lit plus le verdict d'une garde | toutes les gardes sont aveuglées | 22 contrôles |
| refus du saut de ligne retiré | un inverse illisible ligne par ligne est écrit | C26 |

**16 mutants, 16 tués**, chacun par un contrôle nommé.

Deux corrections faites avant publication, par cette batterie et non par lecture :

- un premier contrôle « valeur réduite à un préfixe » **ne tuait pas** le mutant `LIKE` (un
  préfixe plus court ne correspond pas au motif complet) : remplacé par l'édition **sous un
  joker**, sur un plan fabriqué ;
- C25 construisait son énoncé illisible à partir du texte de la garde `50002` : sous le
  mutant « jette toujours », c'est le contrôle lui-même qui plantait. Il part depuis la
  première garde du texte généré.

## Ce que l'outil NE prouve PAS

- **Le schéma réel de production.** Les colonnes sont lues à l'exécution
  (`sys.tables`/`sys.columns`/`sys.types`/défauts) ; toute colonne `NOT NULL` sans
  défaut et sans valeur fournie est un **refus qui la nomme**. Le self-test ne prouve pas
  qu'il n'en existe aucune.
- **L'effet servi** après la pose (cache 2sxc, recyclage du pool) et le rendu visuel.
- **La sémantique T-SQL de l'inverse.** Le rejeu joue le texte généré sur SQLite : il prouve
  les conditions des gardes, leur ordre et le fait qu'un refus n'écrit rien. Il ne joue ni
  `THROW`, ni `XACT_ABORT`, ni le **classement** de la base : en production, une comparaison
  de texte suit le classement de la colonne (insensible à la casse par défaut sur SQL
  Server) ; le rejeu compare octet par octet. Un écart de casse seul est donc vu par le
  rejeu et ne l'est pas forcément en production. Même réserve, **non mesurée par cette
  lane** (aucun accès base) pour les espaces de fin : la documentation de SQL Server décrit
  une comparaison d'égalité qui les ignore. Les deux écarts sont de même sens — la garde
  de production est **moins** stricte que son rejeu. Une comparaison binaire exacte
  (`COLLATE … BIN2`, longueurs égales) la rendrait exacte ; ce n'est pas fait ici, et c'est
  une décision à poser à web2 avant la pose, pas un défaut du rejeu.
- **La pose elle-même** : aucun accès base par po-2023 ; `--plan`, `--rehearse` et
  `--apply` sont joués par web2, sur feu vert d'ai-01.

## Commandes (web2)

    python -I tools/135-p23-72-create-link-entities.py --config <web.config> --plan
    python -I tools/135-p23-72-create-link-entities.py --config <web.config> --rehearse
    python -I tools/135-p23-72-create-link-entities.py --config <web.config> --apply --backup-dir <hors depot>

`--config` pointe le `web.config` servi (lecture de `SiteSqlServer`). `--group-key` nomme
la liste d'ordre quand le Json en porte plusieurs (l'outil refuse sans elle plutôt que de
deviner) ; `--after` déplace l'ancre d'insertion ; `--order` change l'ordre des trois.

## Ordre proposé

Par défaut les trois cartes suivent **6A24AE92** (« Print and Play allégée », existante) :
sophismes complet, puis scénarios complet, puis scénarios allégé — soit les quatre cartes
Print and Play groupées en tête de page. `--after` et `--order` permettent de changer sans
toucher au code.
