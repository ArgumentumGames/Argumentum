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
  l'instantané d'avant.

## Le self-test (câblé en CI, job `p23-72-create-link-entities`)

**25 contrôles, 0 échec**, ~1 s, hors ligne :

- création / ordre / relecture / inverse identique à l'instantané d'avant ;
- le **comparateur d'états** qui sert de preuve de ROLLBACK est éprouvé à part :
  état identique rendu conforme ; **un caractère changé à longueur égale** est vu ;
  ordre permuté vu ; et le **contrôle inverse** établit que l'égalité de longueur, seule,
  ne prouve rien (les écarts attendus gardent la même taille quand un GUID en remplace
  un autre : 36 caractères) ;
- **7 refus nommés** : ancre absente de l'ordre, carte déjà présente en base, ordre
  courant introuvable dans le Json, Json sans liste de GUID, deux listes candidates,
  doublon dans le nouvel ordre, type de champ non conforme au content type ;
- **4 mutants**, chacun rougissant **son** verdict : une valeur retirée, une dimension
  débranchée (le premier porteur d'une dimension, pas la première valeur — la ramener à
  zéro ne mutait rien), ordre sans la deuxième carte, valeur altérée.

## Ce que l'outil NE prouve PAS

- **Le schéma réel de production.** Les colonnes sont lues à l'exécution
  (`sys.tables`/`sys.columns`/`sys.types`/défauts) ; toute colonne `NOT NULL` sans
  défaut et sans valeur fournie est un **refus qui la nomme**. Le self-test ne prouve pas
  qu'il n'en existe aucune.
- **L'effet servi** après la pose (cache 2sxc, recyclage du pool) et le rendu visuel.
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
