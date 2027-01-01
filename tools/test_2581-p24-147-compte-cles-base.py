#!/usr/bin/env python3
"""Banc hors ligne de tools/2581-p24-147-compte-cles-base.py (#2581, P24-147).

Bibliotheque standard seule. Aucune base reelle, aucun reseau : le jeu fictif est
une base SQLite en memoire, jouee par les requetes TELLES QUE l'outil les imprime
(porte des colonnes et garde des instructions traversees).

Chaque mutant est joue sur une COPIE du fichier : un mutant qui survit accuse le
banc, pas l'outil. Un mutant n'est credite tue que si l'autotest de l'outil sain
est vert.

Deux facons de voir un mutant :

- regle d'origine, conservee pour les mutants ANTERIEURS a P24-155 : l'autotest
  de la copie mutee est rouge (code de sortie different de 0) ;
- regle de P24-155 (ATTENDU_P24155) : CHACUN des controles nommes a rougi — un
  controle de l'autotest, une issue precise du chemin de production `report --dir`
  sur des rowset enregistres, ou les deux. Le rouge d'un controle voisin, un
  plantage de l'autotest ou une clause vide ne comptent pas : l'attente porte le
  libelle exact de ce qui devait rougir.

Codes de sortie : 0 (tout vert), 1 (un controle rouge, un mutant survivant ou un
mutant injouable), 2 (le contrat du grain est mal forme : aucun mutant n'est joue).
    python -I tools/test_2581-p24-147-compte-cles-base.py
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import types

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "2581-p24-147-compte-cles-base.py")

with open(OUTIL, encoding="utf-8") as fh:
    SRC = fh.read()

MUT = {}


def mutant(nom, aiguille, remplacement, n=1):
    assert SRC.count(aiguille) == n, (nom, SRC.count(aiguille), aiguille)
    MUT[nom] = (aiguille, remplacement, n)


def instrument(src, ou=None):
    """Le fichier, execute dans son propre module (le mutant n'est jamais ecrit sur
    le disque). `ou` permet de faire croire a l'outil qu'il est seul dans un
    dossier : la garde de P23-69 devient introuvable, ce qui doit etre un refus
    nomme et non un traceback."""
    m = types.ModuleType("compte_cles_2581")
    m.__file__ = ou or OUTIL
    exec(compile(src, m.__file__, "exec"), m.__dict__)
    return m


def autotest(m):
    """Le code de sortie de l'autotest de l'outil (0 = tous les controles verts)
    et sa sortie. Une exception est ROUGE, mais NOMMEE : elle dit que l'autotest
    s'est arrete en plein vol (« AUTOTEST INACHEVE »), ce qui n'est pas la meme
    chose qu'un controle qui a joue et a trouve un ecart."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            rc = m.self_test()
    except BaseException as exc:
        return 1, out.getvalue() + '\nAUTOTEST INACHEVE : %s: %s\n' % (type(exc).__name__, exc)
    return rc, out.getvalue()


NATURES = {0: 'ok', 1: 'ecart', 2: 'refus'}


def cli_issue(m, argv):
    """L'ISSUE d'un appel CLI : ('ok'|'ecart'|'refus'|'plante', rc, out, err).

    Un refus de l'outil (code 2) doit se lire comme tel, avec sa raison ; une
    autre exception est un PLANTAGE nomme, jamais un simple « rc != 0 ». Sans
    cela, le rouge d'un mutant peut tenir a un banc incomplet, et il est pris
    pour une garde qui marche."""
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m.main(list(argv))
    except SystemExit as exc:
        rc = exc.code
    except BaseException as exc:
        return ('plante', None, out.getvalue(),
                err.getvalue() + '\nPLANTE : %s: %s' % (type(exc).__name__, exc))
    return (NATURES.get(rc, 'plante'), rc, out.getvalue(), err.getvalue())


# ------------------------------------------------------------------------ mutants
# Une aiguille par comportement : le mutant coupe une ligne, le controle qui la
# regarde doit rougir.
mutant("absentes-comptees-zero", "    absentes = len(entities - with_key)", "    absentes = 0")
mutant("cle-vide-ignoree", "            vides.add(eid)", "            pass")
mutant("valeur-en-double-invisible", "if len(rows) > 1)", "if False)")
mutant("collision-jamais", "if len(v) > langs}", "if len(v) > 99}")
mutant("releve-partiel-ignore", "    if attendu_entites is not None and len(entities) != attendu_entites:",
       "    if False:")
mutant("distinctes-biaise", "    distinctes = len(valeurs)", "    distinctes = len(valeurs) + 1")
mutant("cle-vide-comptée-comme-une-cle",
       "        if str(val) == '':\n            continue          # une cle vide n'est pas une cle : elle est comptee a part",
       "        if False:\n            continue")
mutant("champ-declare-toujours", "    declare = field in champs", "    declare = True")
mutant("type-absent-ignore", "    if t is None:", "    if False:")
mutant("dml-derriere-le-select", "ORDER BY e.EntityId\"", "ORDER BY e.EntityId; UPDATE TsDynDataValue SET Value = NULL\"")
mutant("attendu-ignore", "    if attendu is not None and distinctes != attendu:",
       "    if False:")
# --- mutants de la revue structurelle du 23/12 (0 P1 / 3 P2 / 3 P3) -------
mutant("attendu-type-inconnu-ignore", "    if inconnus:", "    if False:")
mutant("seuil-collision-inclusif", "if len(v) > langs}", "if len(v) >= langs}")
mutant("sortorder-non-requise",
       "'TsDynDataAttribute': ('AttributeId', 'StaticName', 'Type', 'SortOrder',\n"
       "                                          'ContentTypeId', 'TransDeletedId')},",
       "'TsDynDataAttribute': ('AttributeId', 'StaticName', 'Type',\n"
       "                                          'ContentTypeId', 'TransDeletedId')},")
mutant("porte-colonnes-muette", "                missing.append('%s.%s' % (table, c))", "                pass")
mutant("ligne-non-objet-toleree", "        if not isinstance(obj, dict):", "        if False:")
mutant("non-utf8-tolere", "    except UnicodeDecodeError as exc:", "    except LookupError as exc:")
mutant("garde-absente-silencieuse", "    if not chemin.is_file():", "    if False:")
mutant("homonymes-ignores", "    if len(vivants) > 1:", "    if False:")
mutant("schema-non-filtre", "  AND TABLE_SCHEMA IN (SCHEMA_NAME(), 'dbo')\\n", "")
mutant("note-casse-absente", "    out.append(NOTE_CASSE)", "    pass")
mutant("utf-16-sans-bom-tolere", "    if '\\x00' in texte:", "    if False:")
# --- mutants de la P24-155 (constat de la contre-revue de #2709 du 24/12) -----
# Un rowset ENREGISTRE peut etre incomplet ou incoherent : la porte des colonnes
# (REQUIRED) regarde le rowset des colonnes AVANT l'emission, rien ne regardait
# les lignes relues. Les cinq mutants ci-dessous retirent UN garde-fou chacun de
# la porte des rowset.
mutant("types-sans-entities-tolere",
       "    'types': ('type_id', 'type_name', 'deleted_id', 'entities'),",
       "    'types': ('type_id', 'type_name', 'deleted_id'),")
mutant("type-supprime-tolere",
       "    'types': ('type_id', 'type_name', 'deleted_id', 'entities'),",
       "    'types': ('type_id', 'type_name', 'entities'),")
mutant("cles-autre-type-tolere", "            if ligne.get('type_name') != type_name:",
       "            if False:")
mutant("colonne-rowset-manquante-toleree",
       "            if manquantes:\n                raise Refusal(", "            if False:\n                raise Refusal(")
# Le CONTROLE des rowset lui-meme : s'il n'est pas appele par rapport(), les
# mutants ci-dessus meurent d'autres causes et le defaut initial revient sans que
# rien ne rougisse. C'est ce mutant qui prouve que la porte est CABLEE.
mutant("controle-rowset-non-appele", "    controler_rowsets(sets)\n", "    pass\n")
# Et le code de sortie : sans le try/except autour de rapport(), un rowset fautif
# fait sortir un traceback — sans code de refus — la ou aucun compte n'a ete rendu.
mutant("refus-rowset-code-1",
       "        try:\n            texte, code = rapport(sets, langs=args.langs, attendus=attendus)\n"
       "        except Refusal as exc:",
       "        try:\n            texte, code = rapport(sets, langs=args.langs, attendus=attendus)\n"
       "        except KeyError as exc:")
# Inverse : la porte ne doit pas devenir « toute colonne que le compte ne lit pas
# est interdite » — un rowset qui porte des colonnes SUPPLEMENTAIRES (celles que
# la requete produit et que le compte ignore : static_name, sort_order,
# value_id...) doit rester lu. Un controle plus strict rendrait l'outil muet sur
# ses propres releves enrichis.
mutant("rowset-colonnes-strictement-fermees",
       "            manquantes = [c for c in colonnes if c not in r]",
       "            manquantes = sorted(set(r) - set(colonnes))")
# Les QUATRE mutants ci-dessous sont les temoins d'inversion d'UN controle chacun
# de l'autotest. Sans eux, ces controles etaient des verifications sans inverse :
# retirer leur clause du banc ne faisait rien rougir d'autre (mesure par
# affaiblissements, sur des copies du banc hors du depot).
#
# La porte exige une colonne que la requete NE PRODUIT PAS : l'outil refuserait
# les rowset qu'il vient lui-meme de produire.
mutant("rowset-exige-une-colonne-non-produite",
       "    'attributes': ('type_id', 'type_name', 'attribute_name', 'deleted_id'),",
       "    'attributes': ('type_id', 'type_name', 'attribute_name', 'deleted_id', 'colonne_fantome'),")
# Le rang de la ligne fautive est NOMME : un refus qui nomme la mauvaise ligne
# n'est pas un refus utile.
mutant("rowset-type-rang-decale",
       "        for rang, ligne in enumerate(sets.get(nom) or [], 1):",
       "        for rang, ligne in enumerate(sets.get(nom) or [], 0):")
# Un type SUPPRIME compte vivant : le temoin « un homonyme supprime ne rend pas
# le type ambigu » est le seul controle qui dit que ce cas reste lisible.
mutant("type-supprime-compte-vivant",
       "            if (t.get('type_name') or '') == nom and not t.get('deleted_id')]",
       "            if (t.get('type_name') or '') == nom]")
# Le controle du type vaut pour CHAQUE fichier de cles : un rowset de Scenario
# sous cles-virtue.jsonl doit etre refuse, pas seulement sous cles-fallacy.jsonl.
mutant("controle-type-un-seul-fichier",
       "    for type_name, _field in TYPES_CLES:\n        nom = 'cles-' + slug(type_name)",
       "    for type_name, _field in TYPES_CLES[:1]:\n        nom = 'cles-' + slug(type_name)")
# --- mutants du 01/01/2027 : le NULL LITTERAL de `sqlcmd` -------------------
# `sqlcmd` imprime `NULL` en clair pour une valeur nulle. Enregistre tel quel
# dans un rowset, ce texte fait passer un type VIVANT pour supprime
# (`deleted_id` : ce texte est vrai) et une entite SANS CLE pour une entite a
# cle (`key_value`). Constat sur la base servie : les trois types semblaient
# absents de l'application 60, alors que la base en portait les trois.
mutant("null-litteral-deleted-id-tolere",
       "for colonne in ('deleted_id', 'key_value'):",
       "for colonne in ('key_value',):")
mutant("null-litteral-key-value-tolere",
       "for colonne in ('deleted_id', 'key_value'):",
       "for colonne in ('deleted_id',):")
# Temoin d'inversion : le refus ne doit porter que sur le TEXTE `NULL`, pas sur
# toute valeur textuelle. Un rowset dont la cle est un nombre en toutes
# lettres reste lu.
mutant("null-litteral-tout-refuse",
       "if cible in ('NULL', '<NULL>', '(NULL)'):",
       "if True:")
# Trou de casse mesure par po-2024 le 01/01/2027 (contre-revue) : `deleted_id`
# est un IDENTIFIANT, aucune valeur textuelle n'y est legitime — le texte d'un
# null s'y reconnait SANS tenir compte de la casse. `null` et `(null)`
# passaient la porte et rendaient le symptome de production. `key_value` est une
# VALEUR : la comparaison y reste exacte (temoin d'inversion ci-dessus).
mutant("null-litteral-casse-toleree",
       "cible = valeur.strip().upper() if colonne == 'deleted_id' else valeur.strip()",
       "cible = valeur.strip()")
# L'inverse du trou : la majuscule ne doit pas passer a `key_value` — la valeur
# `null` en minuscules y est legitime. Une correction excessive (la majuscule
# partout) doit etre VUE par le temoin d'inversion.
mutant("null-litteral-casse-key-value",
       "cible = valeur.strip().upper() if colonne == 'deleted_id' else valeur.strip()",
       "cible = valeur.strip().upper()")
# Temoin : la porte des ROWSET ne doit pas se confondre avec la porte des COLONNES
# (REQUIRED) : sans ce controle, un affaiblissement du premier des deux serait
# credite du refus du second.
assert "COLONNES_ROWSET" in SRC, "le controle des rowset est la constante COLONNES_ROWSET"
assert "'entities'" in SRC.split("COLONNES_ROWSET", 1)[1].split("class Refusal", 1)[0], (
    "la colonne entities est exigee du rowset des types")

# ------------------------------------------------------------ dossiers de `report`
def sans_colonne(colonne):
    return lambda lignes: [{k: v for k, v in r.items() if k != colonne} for r in lignes]


def au_nom_de(type_name):
    return lambda lignes: [dict(r, type_name=type_name) for r in lignes]


# Un ETAT SANS AUCUN ECART, ecrit a la main : les cinq rowset enregistres, les
# colonnes que le compte lit, et deux entites de Fallacy portant la meme cle
# (variantes de langue, sous le seuil). Son compte rend code 0.
ETAT_SANS_ECART = {
    'types': [{'type_id': 376, 'type_name': 'Fallacy', 'static_name': 'fallacy',
               'deleted_id': None, 'entities': 2},
              {'type_id': 380, 'type_name': 'Virtue', 'static_name': 'virtue',
               'deleted_id': None, 'entities': 0},
              {'type_id': 381, 'type_name': 'Scenario', 'static_name': 'scenario',
               'deleted_id': None, 'entities': 0}],
    'attributes': [{'type_id': 376, 'type_name': 'Fallacy', 'attribute_id': 10,
                    'attribute_name': 'Pk', 'attribute_type': 'String',
                    'sort_order': 1, 'deleted_id': None},
                   {'type_id': 380, 'type_name': 'Virtue', 'attribute_id': 12,
                    'attribute_name': 'Pk', 'attribute_type': 'String',
                    'sort_order': 1, 'deleted_id': None},
                   {'type_id': 381, 'type_name': 'Scenario', 'attribute_id': 13,
                    'attribute_name': 'ScenarioGuid', 'attribute_type': 'String',
                    'sort_order': 1, 'deleted_id': None}],
    'cles-fallacy': [{'type_name': 'Fallacy', 'entity_id': 1, 'value_id': 1, 'key_value': '88'},
                     {'type_name': 'Fallacy', 'entity_id': 2, 'value_id': 2, 'key_value': '88'}],
    'cles-virtue': [],
    'cles-scenario': [],
}
HOMONYME_SUPPRIME = {'type_id': 377, 'type_name': 'Fallacy', 'static_name': 'fallacy2',
                     'deleted_id': 5, 'entities': 0}

# Les libelles des dossiers, une fois : le contrat du grain les cite.
L_SAIN = 'sain'
L_SANS_ENTITIES = 'types sans entities'
L_PERDUE = 'types sans entities et une ligne de cles perdue'
L_SANS_DELETED = 'types sans deleted_id'
L_AUTRE_TYPE = 'cles-fallacy au nom de Virtue'
L_RANG_2 = 'cles-fallacy, une seule ligne (rang 2) au nom de Virtue'
L_SCENARIO = 'cles-virtue portant une ligne de Scenario'
L_ETAT = 'etat sans ecart'
E_PERDUE = 'etat sans ecart, types sans entities et une ligne de cles perdue'
E_PERDUE_SEULE = 'etat sans ecart, une ligne de cles perdue (types intacts)'
E_DELETED = 'etat sans ecart, types sans deleted_id'
E_HOMONYME = 'etat sans ecart, un homonyme SUPPRIME du type Fallacy'
E_AUTRE_TYPE = 'etat sans ecart, cles-fallacy au nom de Virtue'
# Le NULL LITTERAL de `sqlcmd` (constat du 01/01/2027 sur la base servie) :
# enregistre tel quel, le texte `NULL` fait passer un type vivant pour
# supprime et une entite sans cle pour une entite a cle. Les deux colonnes
# sont donc un refus nomme, et le refus nomme le fichier, le rang et la
# colonne.
L_NULL_DELETED = 'etat sans ecart, types.jsonl porte le texte NULL dans deleted_id'
L_NULL_KEY = 'etat sans ecart, cles-fallacy.jsonl porte le texte NULL dans key_value'
# Trou de casse (po-2024, 01/01/2027) : le meme texte, en minuscules, dans
# `deleted_id` — un identifiant, ou la casse du null litteral ne dit rien.
L_NULL_MINUSCULES = 'etat sans ecart, types.jsonl porte le texte null (minuscules) dans deleted_id'
# Son inverse : la MEME valeur, en minuscules, dans `key_value` — une valeur
# comme une autre, qui doit rester lue.
L_KEY_NULL_MIN = 'cles-fallacy.jsonl porte la valeur null (minuscules) dans key_value'

# Les dossiers que le chemin de PRODUCTION `report --dir` relit. Un cas :
# (libelle, jeu, {rowset: mutation des lignes}, ATTENDU) — `jeu` vaut 'banc' pour
# les rowset des requetes de l'outil sur le jeu fictif, 'etat' pour ETAT_SANS_ECART.
#
# ATTENDU dit ce que l'OUTIL SAIN doit rendre :
#   ('refus', mots)            code 2, un refus qui NOMME chacun des mots, aucun
#                              compte rendu ;
#   ('compte', code, mots)     un compte (code 0 ou 1), sans refus, dont la
#                              sortie contient chacun des mots.
#
# L'attente est epinglee sur l'outil sain ET rejouee sous mutant ( voir `satisfaite`) :
# un dossier refuse POUR UNE AUTRE CAUSE que la sienne n'est pas une detection.
#
# Pourquoi le jeu fictif rend code 1 : il porte PAR CONSTRUCTION des ecarts nommes
# (entite sans cle, cle vide, valeur en double). L'etat sans ecart, lui, rend 0 :
# c'est la que le defaut initial se lit le mieux — un dossier fautif passe en
# CODE 0, « tout va bien », quand la porte est muette.
DOSSIERS = (
    (L_SAIN, 'banc', {}, ('compte', 1, ())),
    (L_SANS_ENTITIES, 'banc', {'types': sans_colonne('entities')},
     ('refus', ('types.jsonl', 'entities'))),
    (L_PERDUE, 'banc', {'types': sans_colonne('entities'),
                        'cles-fallacy': lambda lignes: lignes[:-1]},
     ('refus', ('types.jsonl', 'entities'))),
    (L_SANS_DELETED, 'banc', {'types': sans_colonne('deleted_id')},
     ('refus', ('types.jsonl', 'deleted_id'))),
    (L_AUTRE_TYPE, 'banc', {'cles-fallacy': au_nom_de('Virtue')},
     ('refus', ('cles-fallacy.jsonl', 'Virtue', 'Fallacy'))),
    (L_RANG_2, 'banc', {'cles-fallacy': lambda lignes: [lignes[0]] + au_nom_de('Virtue')(lignes[1:])},
     ('refus', ('cles-fallacy.jsonl', 'Virtue', 'Fallacy', 'rang 2'))),
    (L_SCENARIO, 'banc', {'cles-virtue': lambda lignes: [
        {'type_name': 'Scenario', 'entity_id': 7, 'value_id': 106, 'key_value': 'S1'}]},
     ('refus', ('cles-virtue.jsonl', 'Virtue', 'Scenario'))),
    (L_ETAT, 'etat', {}, ('compte', 0, ())),
    (E_PERDUE, 'etat', {'types': sans_colonne('entities'),
                        'cles-fallacy': lambda lignes: lignes[:-1]},
     ('refus', ('types.jsonl', 'entities'))),
    # Temoin du scenario de la contre-revue : la MEME ligne perdue, `entities`
    # present, est NOMMEE (releve partiel, code 1). C'est la colonne absente qui
    # la rendait invisible.
    (E_PERDUE_SEULE, 'etat', {'cles-fallacy': lambda lignes: lignes[:-1]},
     ('compte', 1, ('PARTIEL',))),
    (E_DELETED, 'etat', {'types': sans_colonne('deleted_id')},
     ('refus', ('types.jsonl', 'deleted_id'))),
    # Temoin de la porte : un homonyme SUPPRIME, dont le deleted_id est present,
    # se compte sans rendre le type ambigu.
    (E_HOMONYME, 'etat', {'types': lambda lignes: list(lignes) + [dict(HOMONYME_SUPPRIME)]},
     ('compte', 0, ())),
    (E_AUTRE_TYPE, 'etat', {'cles-fallacy': au_nom_de('Virtue')},
     ('refus', ('cles-fallacy.jsonl', 'Virtue', 'Fallacy'))),
    (L_NULL_DELETED, 'etat', {'types': lambda lignes: [dict(r, deleted_id='NULL') for r in lignes]},
     ('refus', ('types.jsonl', 'deleted_id', 'NULL'))),
    (L_NULL_KEY, 'etat', {'cles-fallacy': lambda lignes: [dict(r, key_value='NULL') for r in lignes]},
     ('refus', ('cles-fallacy.jsonl', 'key_value', 'NULL'))),
    (L_NULL_MINUSCULES, 'etat',
     {'types': lambda lignes: [dict(r, deleted_id='null') for r in lignes]},
     ('refus', ('types.jsonl', 'deleted_id', 'null'))),
    (L_KEY_NULL_MIN, 'banc',
     {'cles-fallacy': lambda lignes: [dict(r, key_value='null') for r in lignes]},
     ('compte', 1, ())),
)
ATTENTE = {cas[0]: cas[3] for cas in DOSSIERS}
assert len(ATTENTE) == len(DOSSIERS), 'deux dossiers portent le meme libelle'


def dossier_de(libelle, jeux, base):
    """Le dossier d'un cas, ecrit sous `base` : les rowset du jeu, enregistres en
    JSONL, tels quels ou mutes."""
    for i, (nom, jeu, mutations, _attendu) in enumerate(DOSSIERS):
        if nom == libelle:
            d = os.path.join(base, 'cas%d' % i)
            os.makedirs(d, exist_ok=True)
            for rowset, lignes in jeux[jeu].items():
                if rowset == 'columns':
                    continue
                lignes = mutations.get(rowset, lambda x: x)(lignes)
                with open(os.path.join(d, rowset + '.jsonl'), 'w', encoding='utf-8', newline='\n') as fh:
                    for r in lignes:
                        fh.write(json.dumps(r, ensure_ascii=False) + '\n')
            return d
    raise KeyError(libelle)


def satisfaite(libelle, nature, code, out, err):
    """L'issue rendue satisfait-elle l'attente de l'OUTIL SAIN pour ce dossier ?
    Trois vecteurs : (ok, pourquoi_c_est_vrai, ce_qui_manque)."""
    attendu = ATTENTE[libelle]
    if attendu[0] == 'refus':
        mots = attendu[1]
        absents = [m for m in mots if m not in err]
        ok = (nature == 'refus' and not absents and 'Traceback' not in err and 'RESULTAT' not in out)
        return ok, 'code 2, refus qui nomme %s' % ', '.join(mots), (
            absents and 'le refus ne nomme pas %s' % absents or 'lu %s' % nature)
    _c, code_attendu, mots = attendu
    absents = [m for m in mots if m not in out]
    ok = (nature in ('ok', 'ecart') and code == code_attendu and not absents
          and 'RESULTAT: %d' % code_attendu in out and 'REFUS' not in err)
    return ok, 'un compte, code %d%s' % (code_attendu, (' qui nomme %s' % ', '.join(mots)) if mots else ''), (
        absents and 'le compte ne nomme pas %s' % absents or 'lu %s, code %s' % (nature, code))


# ----------------------------------------------------------------- contrat du grain
# Les mutants du grain P24-155 : chacun doit etre vu PAR DES CONTROLES NOMMES, et
# nommes ici. Une clause ('auto', libelle) = un controle ROUGE de l'autotest dont
# le libelle contient `libelle` ; une clause ('cli', dossier, issue) = le chemin
# de production `report --dir` rend exactement cette issue sur ce dossier de
# DOSSIERS, ET cette issue ne satisfait plus l'attente de l'outil sain (un refus
# rendu pour une autre cause, ou identique, n'est pas une detection).
# Toutes les clauses doivent tenir.
ATTENDU_P24155 = {
    # sans la colonne exigee : les dossiers ou elle manque ne sont plus refuses —
    # un compte est rendu, et le scenario de la contre-revue y lit CODE 0.
    'types-sans-entities-tolere': (
        ('auto', 'rowset : un types.jsonl sans la colonne entities'),
        ('cli', L_SANS_ENTITIES, 'ecart'),
        ('cli', E_PERDUE, 'ok')),
    # sans `deleted_id`, un type supprime compterait vivant : le dossier ou elle
    # manque n'est plus refuse — code 0 sur un etat sans ecart.
    'type-supprime-tolere': (
        ('auto', 'rowset : un types.jsonl sans deleted_id est REFUSE'),
        ('cli', L_SANS_DELETED, 'ecart'),
        ('cli', E_DELETED, 'ok')),
    # ce mutant ne change pas le compte (memes entites, autre type porte) : il
    # est vu par son controle d'autotest, et par le dossier que l'outil sain
    # refuse et qui rend desormais un compte.
    'cles-autre-type-tolere': (
        ('auto', 'rowset : un fichier de cles dont les lignes portent un AUTRE type'),
        ('cli', L_AUTRE_TYPE, 'ecart'),
        ('cli', E_AUTRE_TYPE, 'ok')),
    # le refus de la porte des colonnes est coupe (celui du type reste).
    'colonne-rowset-manquante-toleree': (
        ('auto', 'porte des rowset : chaque colonne lue'),
        ('cli', L_SANS_ENTITIES, 'ecart'),
        ('cli', L_SANS_DELETED, 'ecart'),
        ('cli', E_PERDUE, 'ok')),
    'controle-rowset-non-appele': (
        ('auto', 'rowset : un types.jsonl sans la colonne entities'),
        ('cli', L_SANS_ENTITIES, 'ecart'),
        ('cli', E_PERDUE, 'ok'),
        ('cli', L_AUTRE_TYPE, 'ecart'),
        ('cli', E_AUTRE_TYPE, 'ok')),
    'rowset-colonnes-strictement-fermees': (
        ('auto', 'rowset temoin : une colonne SUPPLEMENTAIRE'),
        ('cli', L_SAIN, 'refus')),
    # Le refus traverse AUSSI l'autotest (bloc 12 de l'outil : main(), pas
    # rapport()) : c'est ce controle qui tue le mutant sans le banc.
    'refus-rowset-code-1': (
        ('auto', 'CLI report --dir : types sans entities + une ligne de cles perdue'),
        ('auto', 'CLI report --dir : cles-fallacy au nom de Virtue'),
        ('cli', L_SANS_ENTITIES, 'plante'),
        ('cli', L_AUTRE_TYPE, 'plante'),
        ('cli', E_PERDUE, 'plante'),
        ('cli', E_DELETED, 'plante'),
        ('cli', E_AUTRE_TYPE, 'plante')),
    'rowset-exige-une-colonne-non-produite': (
        ('auto', 'porte des rowset : toute colonne exigee est produite par la requete de l outil'),
        ('cli', L_SAIN, 'refus')),
    # L'issue ne bouge pas (code 2 dans les deux cas) : c'est le rang nomme qui
    # distingue le refus de l'outil sain de celui du mutant.
    'rowset-type-rang-decale': (
        ('auto', 'rowset : UNE SEULE ligne d un autre type'),
        ('cli', L_RANG_2, 'refus')),
    'type-supprime-compte-vivant': (
        ('auto', 'rowset temoin : un homonyme SUPPRIME, son deleted_id present, '
            'ne rend pas le type ambigu'),
        ('cli', E_HOMONYME, 'ecart')),
    'controle-type-un-seul-fichier': (
        ('auto', 'rowset : le controle du type vaut pour CHAQUE fichier de cles'),
        ('cli', L_SCENARIO, 'ecart')),
    # --- grains du 01/01/2027 : le NULL LITTERAL de `sqlcmd` ------------------
    # Sans le refus, le type VIVANT compte supprime et l'entite sans cle compte
    # entite a cle : le dossier que l'outil sain refuse rend un compte, et le
    # compte dit « TYPE ABSENT DE L'APP 60 » — le symptome exact du constat du
    # 01/01/2027 (la base porte les trois types, le rowset les dit supprimes).
    'null-litteral-deleted-id-tolere': (
        ('auto', 'rowset : le NULL imprime par sqlcmd dans deleted_id est un refus nomme'),
        ('cli', L_NULL_DELETED, 'ecart')),
    'null-litteral-key-value-tolere': (
        ('auto', 'rowset : le NULL imprime par sqlcmd dans key_value est un refus nomme'),
        ('cli', L_NULL_KEY, 'ok')),
    # Temoin d'inversion : le refus ne doit pas devenir « toute valeur
    # textuelle est interdite » — l'etat sans ecart (cle `88`) doit rester lu.
    'null-litteral-tout-refuse': (
        ('auto', "rowset temoin : la valeur null en minuscules n'est PAS un refus"),
        ('cli', L_ETAT, 'refus')),
    # Trou de casse (contre-revue de po-2024, 01/01/2027) : sans la mise en
    # majuscules sur `deleted_id`, le dossier aux minuscules n'est plus refuse
    # et le compte rend le symptome de production.
    'null-litteral-casse-toleree': (
        ('auto', 'rowset : le texte null dans deleted_id (null litteral, sans tenir compte '
            'de la casse) est un refus nomme'),
        ('cli', L_NULL_MINUSCULES, 'ecart')),
    # L'inverse du trou : la majuscule sur `key_value` aussi serait une
    # correction excessive — la valeur `null` (minuscules) y est legitime. Le
    # temoin d'inversion doit voir cette derive.
    'null-litteral-casse-key-value': (
        ('auto', "rowset temoin : la valeur null en minuscules n'est PAS un refus"),
        ('cli', L_KEY_NULL_MIN, 'refus')),
}

# Les mutants du grain, NOMMES : l'appartenance au grain ne se deduit pas d'un
# suffixe de nom. Chacun a son contrat dans ATTENDU_P24155, et chacun seulement.
MUTANTS_GRAIN = (
    'types-sans-entities-tolere',
    'type-supprime-tolere',
    'cles-autre-type-tolere',
    'colonne-rowset-manquante-toleree',
    'controle-rowset-non-appele',
    'refus-rowset-code-1',
    'rowset-colonnes-strictement-fermees',
    'rowset-exige-une-colonne-non-produite',
    'rowset-type-rang-decale',
    'type-supprime-compte-vivant',
    'controle-type-un-seul-fichier',
    'null-litteral-deleted-id-tolere',
    'null-litteral-key-value-tolere',
    'null-litteral-tout-refuse',
    'null-litteral-casse-toleree',
    'null-litteral-casse-key-value',
)


def valider_contrat(contrat=None, grain=None):
    """Les defauts de forme du contrat du grain (vide = contrat bien forme),
    verifies AVANT le premier mutant. Une liste vide declarerait un mutant « vu »
    par rien, une clause de forme inattendue est refusee aussi.

    `contrat` et `grain` ne sont donnes que par les temoins de forme du banc
    (TEMOINS_FORME) : ils jouent, en memoire, des contrats mal formes."""
    contrat = ATTENDU_P24155 if contrat is None else contrat
    grain = MUTANTS_GRAIN if grain is None else grain
    problemes = []
    if set(grain) != set(contrat):
        problemes.append('MUTANTS_GRAIN et ATTENDU_P24155 ne portent pas les memes mutants '
                         '(contrat sans mutant : %s ; mutant sans contrat : %s)'
                         % (sorted(set(contrat) - set(grain)), sorted(set(grain) - set(contrat))))
    if not set(grain) <= set(MUT):
        problemes.append('mutant du grain inconnu de MUT : %s' % sorted(set(grain) - set(MUT)))
    for nom in sorted(set(grain) & set(contrat)):
        clauses = contrat[nom]
        if not isinstance(clauses, tuple) or not clauses:
            problemes.append('%s : liste de clauses vide (le mutant serait « vu » par rien)' % nom)
            continue
        if any(not isinstance(c, tuple) for c in clauses):
            # `((a), (b))` est un tuple de deux clauses ; `(a)` sans virgule est
            # l'expression a elle-meme, iteree element par element.
            problemes.append('%s : clause qui n est pas un tuple %r (virgule de separation manquante ?)'
                             % (nom, clauses))
            continue
        if not any(c[0] == 'auto' for c in clauses):
            problemes.append('%s : aucun controle de l autotest nomme (l autotest SEUL doit le voir)' % nom)
        if not any(c[0] == 'cli' for c in clauses):
            problemes.append('%s : aucune issue du chemin de production nommee' % nom)
        for c in clauses:
            if c[0] == 'auto' and (len(c) != 2 or not isinstance(c[1], str) or not c[1]):
                problemes.append('%s : clause auto mal formee %r' % (nom, c))
            elif c[0] == 'cli' and (len(c) != 3 or c[1] not in ATTENTE or c[2] not in NATURES.values()
                                    and c[2] != 'plante'):
                problemes.append('%s : clause cli mal formee %r' % (nom, c))
            elif c[0] not in ('auto', 'cli'):
                problemes.append('%s : nature de clause inconnue %r' % (nom, c))
    return problemes


# La garde de forme est elle-meme GARDEE : treize contrats mal formes, joues en
# memoire. Chaque defaut doit etre refuse ET nomme — une garde qui ne refuserait
# rien ne passerait pas. Mesure du 24/12, avant ces temoins : une liste de clauses
# vide declarait un mutant « vu » par rien et le banc restait vert ; une clause
# sans virgule arretait le banc sans ligne de bilan.
# Une garde qui refuserait TOUT n a pas de controle dedie : il serait toujours
# vert, `main` rendant le code 2 AVANT d imprimer les controles. Sur le contrat
# reel du banc, elle fait justement sortir `main` en code 2, nommee, avant tout
# mutant joue. L'inverse de ces controles — la garde de forme MUTEE, une mutation
# par controle, celle-la comprise — est joue par
# tools/2581-p24-155-temoins-contrat-banc.py (hors CI : trois minutes).
M_TEMOIN = 'types-sans-entities-tolere'
BIEN_FORMEE = (('auto', 'un controle'), ('cli', L_SAIN, 'refus'))


def contrat_de(mutant, clauses):
    """Le contrat du banc, celui d'UN mutant remplace."""
    return dict(ATTENDU_P24155, **{mutant: clauses})


TEMOINS_FORME = (
    ('une liste de clauses VIDE', contrat_de(M_TEMOIN, ()), MUTANTS_GRAIN, 'liste de clauses vide'),
    ('une clause sans virgule (le tuple de clauses EST la clause)',
     contrat_de(M_TEMOIN, BIEN_FORMEE[0]), MUTANTS_GRAIN, 'n est pas un tuple'),
    ('une clause de nature inconnue', contrat_de(M_TEMOIN, (('sql', 'rien'),) + BIEN_FORMEE),
     MUTANTS_GRAIN, 'nature de clause inconnue'),
    ('un controle d autotest au libelle vide', contrat_de(M_TEMOIN, (('auto', ''), BIEN_FORMEE[1])),
     MUTANTS_GRAIN, 'clause auto mal formee'),
    ('un controle d autotest sans libelle (un seul element)', contrat_de(M_TEMOIN, (('auto',), BIEN_FORMEE[1])),
     MUTANTS_GRAIN, 'clause auto mal formee'),
    ('une issue sur un dossier que le banc n ecrit pas',
     contrat_de(M_TEMOIN, (BIEN_FORMEE[0], ('cli', 'dossier fantome', 'ok'))),
     MUTANTS_GRAIN, 'clause cli mal formee'),
    ('une clause cli incomplete (deux elements au lieu de trois)',
     contrat_de(M_TEMOIN, (BIEN_FORMEE[0], ('cli', L_SAIN))), MUTANTS_GRAIN, 'clause cli mal formee'),
    ('une issue qui n est pas une nature de sortie de l outil',
     contrat_de(M_TEMOIN, (BIEN_FORMEE[0], ('cli', L_SAIN, 'peut-etre'))),
     MUTANTS_GRAIN, 'clause cli mal formee'),
    ('un mutant sans controle d autotest', contrat_de(M_TEMOIN, BIEN_FORMEE[1:]),
     MUTANTS_GRAIN, 'aucun controle de l autotest nomme'),
    ('un mutant sans issue du chemin de production', contrat_de(M_TEMOIN, BIEN_FORMEE[:1]),
     MUTANTS_GRAIN, 'aucune issue du chemin de production nommee'),
    ('un contrat sans son mutant', {n: c for n, c in ATTENDU_P24155.items() if n != M_TEMOIN},
     MUTANTS_GRAIN, 'ne portent pas les memes mutants'),
    ('un mutant sans contrat', ATTENDU_P24155, tuple(n for n in MUTANTS_GRAIN if n != M_TEMOIN),
     'mutant sans contrat'),
    ('un mutant du grain inconnu du banc', dict(ATTENDU_P24155, **{'mutant-fantome': BIEN_FORMEE}),
     MUTANTS_GRAIN + ('mutant-fantome',), 'mutant du grain inconnu de MUT'),
)
assert all(len(t) == 4 for t in TEMOINS_FORME), 'un temoin de forme est un quadruple'


# Avant ce grain, trois mutants tuaient l'autotest PAR PLANTAGE : un controle sain
# appelait une fonction que la mutation rend defaillante. La regle du banc pour
# les mutants ANTERIEURS reste « rouge, plantage compris » — nommer l'issue de
# chacun de ces controles est un grain separe, rapporte comme constat.
PLANTAGES_HERITES = {
    'dml-derriere-le-select', 'non-utf8-tolere', 'type-absent-ignore',
}


def main(contrat=None, grain=None, temoins=True):
    """`contrat`, `grain` et `temoins` ne servent qu'aux temoins de forme : un
    contrat fautif y est joue en memoire, sans rejouer les temoins eux-memes."""
    checks = []

    def check(label, ok, detail=''):
        checks.append((label, bool(ok), detail))

    if temoins:
        # La garde de forme, elle-meme gardee (TEMOINS_FORME) : ces controles sont
        # joues les premiers, une garde mutee ne doit pas laisser le banc vert.
        # Une garde qui PLANTE sur un contrat joue n'est pas une garde : le
        # plantage est rendu comme un probleme, et le temoin rougit lisiblement.
        def problemes_de(c, g):
            try:
                return valider_contrat(c, g)
            except Exception as exc:                              # noqa: BLE001 - nomme le plantage
                return ['PLANTE sur un contrat joue : %s: %s' % (type(exc).__name__, exc)]

        for libelle, c, g, mot in TEMOINS_FORME:
            problemes = problemes_de(c, g)
            check('forme du contrat : %s -> refuse, le defaut NOMME' % libelle,
                  bool(problemes) and mot in ' '.join(problemes), problemes)
        sans_temoin = {n: c for n, c in ATTENDU_P24155.items() if n != M_TEMOIN}
        rendu = io.StringIO()
        with contextlib.redirect_stdout(rendu):
            rc_forme = main(contrat=sans_temoin, temoins=False)
        check('forme du contrat : un contrat fautif fait sortir le banc en CODE 2, avant tout mutant',
              rc_forme == 2 and '0 mutants joues' in rendu.getvalue() and 'MAL FORME' in rendu.getvalue(),
              (rc_forme, rendu.getvalue()[-240:]))

    # La FORME du contrat est verifiee avant de jouer quoi que ce soit : une
    # clause vide ou mal parenthesee rend le banc FAUX et nomme, jamais vert par
    # vacuite. Le code 2 est distinct du 1 (« un controle a joue et a rougi »).
    problemes = valider_contrat(contrat, grain)
    if problemes:
        for p in problemes:
            print('[ROUGE] ANOMALIE DU BANC : %s' % p)
        print('')
        print('BANC: FAIL (%d controles, %d rouges, 0 mutants joues, 0 survivants)'
              % (len(problemes), len(problemes)))
        print('  ANOMALIE : le contrat du grain est MAL FORME, aucun mutant n a ete joue')
        return 2

    sain = instrument(SRC)
    rc, out = autotest(sain)
    check("outil sain : autotest vert (%d controles)" % out.count('[OK]'), rc == 0,
          out[-400:] if rc else '')
    jeux = {'banc': sain.fixture_sets()[1], 'etat': ETAT_SANS_ECART}

    survivors = []
    anomalies = []
    joues = 0
    tmp = tempfile.mkdtemp(prefix="p24155-banc-")
    try:
        # ---- outil SAIN, chemin de production `report --dir` : chaque dossier rend
        #      l'issue attendue de l'outil sain. Temoin de completude du banc : sans
        #      lui, un dossier que l'outil refuse ou lit pour une raison etrangere a
        #      la garde testee ne se verrait pas.
        for libelle in ATTENTE:
            d = dossier_de(libelle, jeux, os.path.join(tmp, 'sain'))
            nature, code, o, e = cli_issue(sain, ['report', '--dir', d])
            ok, attendu, manque = satisfaite(libelle, nature, code, o, e)
            check('outil sain : report --dir, %s -> %s' % (libelle, attendu), ok,
                  (manque, e[:300], o[-160:]))

        for nom in sorted(MUT):
            aiguille, remplacement = MUT[nom][:2]
            src = SRC.replace(aiguille, remplacement)
            if src == SRC:
                anomalies.append('%s : la mutation n\'a rien change' % nom)
                check('mutant %s : la mutation change la source' % nom, False)
                continue
            try:
                m = instrument(src)
            except BaseException as exc:
                # Un mutant MAL FORME (indentation perdue, try/except casse) n'est
                # pas un defaut de l'outil : le banc le nomme et ne mesure rien.
                anomalies.append('%s : source MAL FORMEE (%s)' % (nom, type(exc).__name__))
                check('mutant %s : la source mutee se compile' % nom, False,
                      '%s: %s' % (type(exc).__name__, exc))
                continue
            joues += 1
            rc, out = autotest(m)
            inacheve = 'AUTOTEST INACHEVE' in out
            rouges = [l for l in out.splitlines() if l.startswith('[ROUGE]')]

            if nom in MUTANTS_GRAIN:
                # mutant du grain : vu = CHACUN de ses controles nommes a rougi
                vus, manquants = [], []
                for clause in ATTENDU_P24155[nom]:
                    if clause[0] == 'auto':
                        vu = any(clause[1] in l for l in rouges)
                        texte = 'autotest « %s »' % clause[1]
                    else:
                        d = dossier_de(clause[1], jeux, os.path.join(tmp, 'mutants', nom))
                        nature, code, o, e = cli_issue(m, ['report', '--dir', d])
                        encore_sain, _a, _m = satisfaite(clause[1], nature, code, o, e)
                        vu = nature == clause[2] and not encore_sain
                        texte = 'report --dir, %s -> %s' % (clause[1], clause[2])
                    (vus if vu else manquants).append(texte)
                if inacheve:
                    manquants.append(out[out.rfind('AUTOTEST INACHEVE'):][:200].strip())
                if manquants:
                    survivors.append('%s : NON VU par %s' % (nom, ' ; '.join(manquants)))
                check('mutant %s : VU par ses controles nommes (%s)'
                      % (nom, ' ; '.join(vus) or 'AUCUN'), not manquants, manquants)
            else:
                # regle d'origine, conservee : l'autotest de la copie mutee est rouge
                if rc == 0:
                    survivors.append('%s : SURVIVANT (autotest vert, %d controles)'
                                     % (nom, out.count('[OK]')))
                herite = nom in PLANTAGES_HERITES
                check('mutant %s : rouge, %s'
                      % (nom, 'par un controle nomme (autotest acheve)' if not inacheve else
                         'par PLANTAGE de l autotest (%s)' % ('herite, constat a part' if herite
                                                              else 'A LIRE')),
                      rc != 0 and (not inacheve or herite), out[-300:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # Le témoin « un rowset enregistre par l outil n est jamais refuse » ne vaut
    # que si le dossier contient bien les CINQ rowset attendus.
    d = dossier_de(L_SAIN, jeux, os.path.join(tempfile.mkdtemp(prefix="p24155-temoin-"), 'd'))
    try:
        presents = sorted(os.path.basename(p) for p in os.listdir(d))
    finally:
        shutil.rmtree(os.path.dirname(d), ignore_errors=True)
    check('dossier temoin : les 5 rowset attendus y sont ecrits',
          presents == ['attributes.jsonl', 'cles-fallacy.jsonl', 'cles-scenario.jsonl',
                       'cles-virtue.jsonl', 'types.jsonl'], presents)

    # la ligne de commande elle-meme — chaque appel rend son ISSUE : un refus
    # attendu doit etre un REFUS nomme, jamais une exception deguisee en code 2.
    nature, rc, out, err = cli_issue(sain, ['sql', '--only', 'columns'])
    check('CLI sql --only columns : code 0, un SELECT',
          nature == 'ok' and out.startswith('-- columns') and 'INFORMATION_SCHEMA.COLUMNS' in out,
          (nature, rc, err[:120]))
    nature, rc, out, err = cli_issue(sain, ['sql'])
    check('CLI sql sans --columns-json : code 2, refus nomme',
          nature == 'refus' and 'columns-json' in err, (nature, rc, err[:120]))
    nature, rc, out, err = cli_issue(sain, ['report', '--dir', os.path.join(ICI, 'dossier-inexistant')])
    check('CLI report sur un dossier absent : code 2, refus nomme',
          nature == 'refus' and 'REFUS' in err, (nature, rc, err[:120]))

    # l'outil SEUL dans son dossier : la garde de P23-69 est introuvable. Cela
    # doit etre un refus nomme (code 2), jamais un traceback qui sortirait 1 —
    # le code d'un controle rouge, alors qu'aucun controle n'a tourne.
    seul = instrument(SRC, os.path.join(ICI, 'dossier-sans-garde', os.path.basename(OUTIL)))
    nature, rc, out, err = cli_issue(seul, ['--self-test'])
    check('outil sans la garde P23-69 : refus nomme (code 2), pas un traceback',
          nature == 'refus' and 'REFUS' in err and 'Traceback' not in err, (nature, rc, err[:160]))
    nature, rc, out, err = cli_issue(seul, ['sql', '--only', 'columns'])
    check('outil sans la garde P23-69 : sql --only columns refuse en nommant la garde',
          nature == 'refus' and 'REFUS' in err and 'P23-69' in err, (nature, rc, err[:160]))

    # un --attendu dont le nom de type est inconnu : refuse, pas ignore en silence
    refuse, msg = False, ''
    try:
        sain.valider_attendus({'Falacy': 99})
    except sain.Refusal as exc:
        refuse, msg = True, str(exc)
    check('--attendu sur un type inconnu : refus nomme (le type est nomme)',
          refuse and 'Falacy' in msg and 'Fallacy' in msg, msg[:160])

    failed = [c for c in checks if not c[1]]
    for label, ok, detail in checks:
        print('%s %s%s' % ('[OK]  ' if ok else '[ROUGE]', label,
                           ('  (' + str(detail) + ')') if detail and not ok else ''))
    print('')
    print('BANC: %s (%d controles, %d rouges, %d mutants joues, %d survivants)'
          % ('PASS' if not failed and not anomalies else 'FAIL', len(checks), len(failed), joues,
             len(survivors)))
    for s in survivors:
        print('  SURVIVANT : %s' % s)
    for a in anomalies:
        print('  ANOMALIE : %s' % a)
    return 0 if not failed and not anomalies else 1


if __name__ == '__main__':
    sys.exit(main())
