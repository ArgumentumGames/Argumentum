# W2-123 — le français d'une fiche enregistrée depuis l'écran d'édition du site : lu sur la rangée fr-FR, écriture refusée en nommant la fiche (#2457)

**Grain :** W2-123 (#458), pour #2457. **Lane :** web2. **Date :** 2027-01-01.
**Nature :** deux outils corrigés, deux bancs étendus, et des lectures de la base servie. Aucune écriture dans la base, aucun fichier servi touché, **aucun ré-export du registre** : `docs/dnn-localization/eav-content.csv` n'est pas modifié.

## 1. La demande

ai-01, 01/01 01:59Z ([c.8270650833](https://github.com/ArgumentumGames/Argumentum/issues/2457#issuecomment-8270650833)) : « Quand 2sxc enregistre une fiche, le français quitte la rangée sans langue pour celle de `fr-FR`. `tools/458-eav-content-export.py` lit alors un français vide, et `tools/458-eav-reinject.py` répond `MISSING_ENTITY_OR_FIELD`. Un ré-export du registre viderait ces textes dans le dépôt. »

« Fini quand » : (1) les deux outils lisent le français sur la rangée sans langue, sinon sur celle de `fr-FR` ; (2) l'écriture refuse ces fiches par un message qui les nomme, au lieu de `MISSING` ; (3) le banc a une fiche déplacée, une fiche non déplacée, et un mutant qui rougit ; (4) `verify` contre la base servie ne compte plus aucun français vide à tort.

## 2. Ce que la base servie porte (lecture seule)

Sonde du 01/01 à 03:50Z : un `SELECT` sur les valeurs du périmètre d'export (la liste blanche de l'outil d'export), **avant** son filtre de champs.

| Mesure | Valeur | Nature |
|---|---:|---|
| lignes (entité, champ) | 704 | MESURÉ |
| — sur la seule rangée sans langue | 689 | MESURÉ |
| — sur la seule rangée `fr-FR` (fiches déplacées) | 15 | MESURÉ |
| — sur les deux rangées | 0 | MESURÉ |
| — sur aucune | 0 | MESURÉ |
| valeurs `NULL` sur la rangée sans langue | 0 | MESURÉ |
| dimension `fr-FR` | id 30, zone 3 | MESURÉ |

Les 15 lignes déplacées sont celles de **cinq actualités de l'app 52** (type `News`) et de trois champs (`Title`, `Teaser`, `Content`). Les autres champs de ces cinq fiches (`CropAnchor`, `Image`, `UrlKey`) restent sur la rangée sans langue.

## 3. Les deux outils, avant et après, sur la même base

Même base, même registre — celui de `master` `d9647bfc`, extrait par `git show` —, la même matinée. L'outil d'avant est le blob de `master` (`b95abb72` pour l'export, `cc46a308` pour l'injection), lancé depuis une copie extraite par `git show`. L'outil après est celui de cette branche (`1bec3c2a`, `45e3b1bc`). Aucun `--apply`.

| Commande | Outil d'avant (05:14Z, 05:15Z) | Outil après (05:19:51Z → 05:20:14Z) |
|---|---|---|
| `458-eav-content-export.py --config <web.config servi> verify --csv <registre de master> --classify` | Base : 682 lignes ; Écarts : 16 ; `registre_avance` : **15** (`db=0c`) ; `base_avance` : 0 ; `conflit` : 1 ; `VERDICT: ÉCHEC` | Base : 682 lignes, **dont 15 français lu(s) sur la rangée fr-FR** ; Écarts : **1** ; `registre_avance` : **0** ; `base_avance` : 0 ; `conflit` : 1 ; `VERDICT: ÉCHEC` |
| `458-eav-reinject.py --config <web.config servi> --registry <registre de master> --report-dir <dossier hors dépôt>` (essai à blanc) | app 52 : fr reconnu **101/116** ; `MISSING_ENTITY_OR_FIELD` : 105 ; `FR_MISSING` : 15 ; `VERDICT: ECHEC (conflits ou cibles manquantes a arbitrer)` ; sortie 1 | app 52 : fr reconnu **116/116**, « dont 15 lue(s) sur la rangee fr-FR » ; `DEPLACEE` : 105 ; `FR_DEPLACEE` : 15 ; cinq fiches nommées ; `VERDICT: ECHEC (5 fiche(s) au francais deplace sur la rangee fr-FR — l apply les refuse)` ; sortie 1 |

Toutes les figures du tableau sont MESURÉES (sorties complètes conservées hors dépôt). Lecture :

- **« Fini quand » 1 et 4** : les 15 français que l'outil d'avant lisait vides (`db=0c`, classés `registre_avance`) sont lus sur la rangée `fr-FR` ; `verify` ne compte plus aucun français vide à tort.
- **« Fini quand » 2** : la carte reconnaît les 116 cellules de l'app 52 (101 avant) ; l'injection ne parle plus de cible absente pour ces fiches, elle les refuse en les nommant (§ 4).
- Le `VERDICT: ÉCHEC` de `verify` **reste**, pour deux causes que ce changement ne touche pas (§ 6) : un conflit typographique et trois clés absentes de la base, identiques dans les deux colonnes.

## 4. Ce que l'outil d'injection refuse, et comment

Le refus de l'essai à blanc, tel qu'imprimé (05:20Z) :

```text
5 fiche(s) au francais DEPLACE sur la rangee fr-FR (enregistree(s) depuis l ecran d edition du site) — 15 base(s) fr et 105 traduction(s) refusees : le writer n ecrit le francais que sur la rangee sans langue
  - 2E10F534-92EC-41FD-A9BE-767FD992DB78 News : base fr = Title (=registre), Teaser (=registre), Content (=registre) ; traductions = 21 cellule(s)
  - 8241F383-3DEC-46E1-AA03-D5D1921F649E News : …
  - 857B89C4-AE62-4376-AC23-C728213800D9 News : …
  - 8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF News : …
  - B9492027-7B72-44CE-82C0-937C491B44EC News : …
DRY-RUN: 0 ecriture(s) dimensionnees prevues (0 INSERT + 0 UPDATE) + 1 REECRITURE(S) de base fr (FR_DRIFT non exclues). Aucune ecriture effectuee.
VERDICT: ECHEC (5 fiche(s) au francais deplace sur la rangee fr-FR — l apply les refuse)
```

- Les cinq fiches sont nommées ; pour chacune des 15 bases, le français lu sur la rangée `fr-FR` **est celui du registre** (comparaison ordinale : 15 sur 15, `same_as_registry` dans la clé `fr_moved_refused` du rapport) ; la rangée sans langue en porte zéro (`dim0: absente`, MESURÉ).
- L'écrivain n'écrit le français que sur la rangée sans langue. Écrire à côté du français servi, ou une traduction sans sa base comparée, n'est pas un geste que l'outil sait faire : il refuse, **avant** l'exclusion (`--fr-exclude`) et **avant** la nomination (`--fr-force`), et `--apply` refuse avant tout dossier de sauvegarde et avant tout appel de l'écrivain (joué par un capteur, banc D3).
- Rien n'est jamais écrit sur la rangée `fr-FR`.
- Les autres fiches s'écrivent : `--only-cell` borne l'**évaluation** aux cellules nommées, une fiche déplacée hors du périmètre ne bloque ni l'essai à blanc ni l'écriture des autres (banc D6).

## 5. Les bancs

Hors ligne, stdlib seul, aucune base ni PowerShell. Chaque garde a son contrôle inverse et son mutant, joué sur une **copie** du source (`mutated_source`).

| Banc | Cas | Résultat | Nature |
|---|---:|---|---|
| `tools/test_458-eav-export-guards.py` | 35 (12 nouveaux, classe `FrenchOfAMovedFicheIsRead`) | `Ran 35 tests … OK` | MESURÉ |
| `tools/test_458-eav-reinject-guards.py` | 246 (21 nouveaux, classe `FicheFrDeplacee`) | `Ran 246 tests … OK` | MESURÉ |

Joués le 01/01 (05:24:23Z → 05:24:55Z, sur les octets de cette branche), sous la **forme exacte de la CI** (chemin relatif `tools/<banc>.py`, dossier courant écrit en minuscule) et sous un chemin absolu écrit comme sur le disque : même verdict aux deux formes, sortie 0.

```bash
python tools/test_458-eav-export-guards.py
python tools/test_458-eav-reinject-guards.py
```

- « Fini quand » 3 : la cible synthétique porte une fiche déplacée (`DEPLACEE`), une fiche non déplacée de la même cible (classée comme avant : `FR_SAME`, `FR_DRIFT`), et six mutants qui rougissent — lecture aveugle à la rangée `fr-FR` (base absente, base vide), base déclarée déplacée alors que les deux rangées portent le même français, verdict sans nom, `--apply` qui laisse passer, et la carte aveugle à la rangée `fr-FR` (joué dans le cas de l'app dont tout le français est déplacé). Chaque cas épingle la **différence** entre l'outil et sa copie mutée sur le même registre.
- L'outil d'export a de plus son mutant « aveugle à la rangée fr-FR » : il lit un français vide — le défaut mesuré sur la base servie.
- L'aiguille du mutant de la **mesure des GUID communs** (G4, `test_mutation_les_guids_communs_sont_l_overlap`) a été adaptée à la nouvelle expression de `common` ; `mutated_source` échoue bruyamment sur une aiguille périmée (« aiguille de mutation introuvable »), ce qui est arrivé ici : le sens de la mutation n'a pas changé.

## 6. Ce que ce changement ne règle pas

Tous points MESURÉS, identiques avec l'outil d'avant :

- **`export` et `selftest` refusent sur la base servie** — et c'est indépendant de W2-123. Le témoin positif `(48, HtmlFragment).Html` doit commencer par `<!-- Begin Sendinblue Form -->` ; l'entité 10181 existe toujours, mais son `Html` servi commence désormais par `<p><iframe style="display: block; …` (447 caractères ; une seule empreinte pour la rangée sans langue et les sept rangées de traduction, et aucun commentaire HTML dans la valeur — MESURÉ à 05:22Z). L'outil d'avant refuse de même (`témoin absent`, 05:13Z), l'outil après aussi (05:12Z). Les deux lancements d'`export` de cette séance citaient un dossier temporaire **hors dépôt** ; aucun fichier n'a été écrit, le registre du dépôt n'a jamais été une cible. Le témoin épingle un contenu que web2 ne décide pas : il n'est pas modifié ici.
- **Un conflit typographique** : la cellule `DBED8812-9575-4BE4-90F4-D32CB9F3EC0A|Text [fr]` (5 463 caractères des deux côtés) diffère par 31 caractères — l'apostrophe `’` au registre, `'` en base. C'est la réécriture de base fr (`FR_DRIFT`) que l'essai à blanc propose.
- **Trois clés absentes de la base** : les cellules `Icon` de trois entités `Link` de l'app 33 (le registre en a 21 lignes pour ces trois entités ; 18 sont en base).

## 7. Ce qui n'a pas été vérifié

- **La règle de rendu de 2sxc** : laquelle des deux rangées le site affiche quand elles portent deux français différents n'a pas été mesuré. L'outil ne choisit pas : une telle cellule est refusée et dite (SUPPOSÉ : pour la culture `fr-FR`, la valeur dimensionnée l'emporte sur celle sans langue).
- **Les formes non observées sur la base servie** (aucune fiche sur les deux rangées, aucune valeur `NULL`) : « vide sans langue + fr-FR », « `NULL` sans langue + fr-FR », « deux français différents » et « même français sur les deux rangées » sont des gardes sur la **règle**, jouées par le banc seul.
- Le reste de la carte d'apps (174/175 pour l'app 33, 39/39, 31/31, 5/5, 1/1, 61/61, 24/24, 17/17, 61/61) est inchangé et n'a pas été réinterprété ici.
- La CI de cette tête : à lire sur la PR quand tous les travaux auront fini.

## 8. Deux conséquences à arbitrer (ai-01)

1. **Le témoin de l'outil d'export** (§ 6) : tant qu'il demande le bloc Sendinblue, aucun `export` ni `selftest` ne passe sur la base servie. Choisir le nouveau début de valeur à épingler — et par qui — n'appartient pas à ce grain.
2. **La cellule `857B89C4-AE62-4376-AC23-C728213800D9:Content` (W2-40)** est l'une des cinq fiches mesurées déplacées. Son nom figure dans la liste fermée de `--fr-force` (P24-81, décision du 02/12) : le levier nommé écrirait un français sans langue à côté de celui que porte la rangée `fr-FR`. Désormais il est refusé (`FR_DEPLACEE`, banc D1) : la pose de cette cellule par cet outil n'est plus possible.
