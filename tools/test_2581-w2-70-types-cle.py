#!/usr/bin/env python3
r"""Neutralisation bench of tools/2581-w2-70-types-cle.py (W2-70, #2581).

A self-test counts its controls; a count says nothing about what they SEE. So each mutant
here breaks ONE guard, ONE measure or ONE refusal of the tool, and the tool's own
self-test is played on it. A guard whose removal leaves the suite green had no witness
(AGENTS.md section 6: "Disable the guard -- or remove the line under test -- and re-run:
if the suite stays green, that is a finding").

Every mutant is built IN MEMORY: the tool's source with one exact replacement, or one lot
function wrapped so that ONE of its THROW guards can never fire (`IF 1 = 0 THROW n, ...`).
No mutated file is written, no server is reached, nothing is asked of a base. Offline, a
lot is looked at through its TEXT: the bench shows which controls pin each guard's
condition, not how the server would behave -- that is the dry run's to measure.

Verdict per mutant:
  VU       the self-test went red (exit 1); the names of its red controls are printed
  NON VU   the self-test stayed green -- a finding against the self-test
  CASSE    the anchor is not in the source exactly once, or the replacement changes nothing
  LEVE     the self-test raised instead of going red -- a finding against the self-test

Exit 0 only when the sane self-test is green and every mutant is VU. No silent fallback:
a mutant the process pool cannot play is reported LEVE with its cause.

    python -I tools/test_2581-w2-70-types-cle.py              # the sane suite, then every mutant
    python -I tools/test_2581-w2-70-types-cle.py --mutants    # the mutants only
    python -I tools/test_2581-w2-70-types-cle.py --contrat    # the counts, as JSON

CONDITION D'EXECUTION (cf. en-tete de .github/workflows/python-tools-tests.yml) : std-lib
seule, OFFLINE, aucune base, aucun reseau, aucune ecriture ; lit, dans le checkout, l'outil
et ses trois voisins (2580-types-proposition-vote, 2457-p23-69-app60-schema,
136-p23-60-counts) et les XML que ce dernier ouvre. ~2 s par mutant, quatre au plus a la fois.
"""
import argparse
import builtins
import concurrent.futures
import contextlib
import io
import json
import os
import pathlib
import re
import sys
import time

ICI = pathlib.Path(__file__).resolve().parent
OUTIL = ICI / "2581-w2-70-types-cle.py"
CODES_POSE = range(51201, 51231)      # the 30 guards of the pose lot (10 of them: the rename)
CODES_RETOUR = range(52201, 52228)    # the 27 guards of the rollback lot (5 of them: the rename undone)
LIGNE_ROUGE = re.compile(r"^\s*ROUGE(?: \([^()\n]*\))? : (.*)$")


class Casse(BaseException):
    """The anchor is not where the mutant says, or the replacement changes nothing.
    A BaseException: the fake harness catches Exception and would turn it into a red
    control -- an anchor gone must be CASSE, never VU."""


def dans(source, fonction, ancien, nouveau):
    """`ancien` -> `nouveau` inside the source of ONE top-level function. `ancien` must
    stand there exactly once: a mutant that would land twice is not a mutant."""
    m = re.search(r"^def %s\(.*?(?=^(?:def |class |# -{10})|\Z)" % re.escape(fonction), source, re.S | re.M)
    if not m:
        raise Casse("fonction introuvable : %s" % fonction)
    seg = m.group(0)
    if ancien not in seg:
        raise Casse("%s : ancre absente" % fonction)
    if seg.count(ancien) != 1:
        raise Casse("%s : ancre rencontree %d fois" % (fonction, seg.count(ancien)))
    return source.replace(seg, seg.replace(ancien, nouveau), 1)


def morte(vraie, code):
    """The lot function, its ONE guard `THROW <code>` made dead in the SQL it returns."""
    cible = "THROW %d," % code

    def enveloppe(*args, **kw):
        sql, params = vraie(*args, **kw)
        if sql.count(cible) != 1:
            raise Casse("%s : %s rencontre %d fois dans le lot" % (vraie.__name__, cible, sql.count(cible)))
        return sql.replace(cible, "IF 1 = 0 " + cible), params

    return enveloppe


# (name, function or None for the whole source, exact old text, new text)
TEXTE = (
    # ---- the three verdicts, conjunct by conjunct: a verdict that drops a measure says green
    ("verdict retour : une transaction non supprimee passe", "verdict_retour",
     'ids.get("TransactionDeleted") == 1', 'ids.get("TransactionDeleted") in (0, 1)'),
    ("verdict retour : un lecteur rouge passe", "verdict_retour",
     "and all(c == 0 for c in codes) and (identique is None or identique))",
     "and True and (identique is None or identique))"),
    ("verdict retour : un document apres different de l avant passe", "verdict_retour",
     "and all(c == 0 for c in codes) and (identique is None or identique))",
     "and all(c == 0 for c in codes) and True)"),
    ("verdict retour : dix champs supprimes passent pour onze", "verdict_retour",
     'and ids.get("AttributesDeleted") == N_CHAMPS', 'and ids.get("AttributesDeleted") >= 0'),
    ("verdict retour : un type existant pris pour le type cree passe", "verdict_retour",
     'and ids.get("Type1Id") not in (None, 0, ids.get("CreatedTypeId"))', "and True"),
    ("verdict retour : le type numero 2 pris pour le type cree passe", "verdict_retour",
     'and ids.get("Type2Id") not in (None, 0, ids.get("CreatedTypeId"))', "and True"),
    ("verdict pose : un seul des cinq mesures passe et le verdict est vert", "verdict_pose",
     "and list(codes) == [0, 0, 0] and not ecarts and rangees and ordres and cree", "and True"),
    ("verdict pose : un compteur qui a derive passe", "verdict_pose",
     "and list(codes) == [0, 0, 0] and not ecarts and rangees and ordres and cree",
     "and list(codes) == [0, 0, 0] and rangees and ordres and cree"),
    ("verdict pose : la ligne d un type existant qui a bouge passe", "verdict_pose",
     "and list(codes) == [0, 0, 0] and not ecarts and rangees and ordres and cree",
     "and list(codes) == [0, 0, 0] and not ecarts and ordres and cree"),
    ("verdict pose : une cle posee a un autre ordre passe", "verdict_pose",
     "and list(codes) == [0, 0, 0] and not ecarts and rangees and ordres and cree",
     "and list(codes) == [0, 0, 0] and not ecarts and rangees and cree"),
    ("verdict pose : un type cree non relu hors transaction passe", "verdict_pose",
     "and list(codes) == [0, 0, 0] and not ecarts and rangees and ordres and cree",
     "and list(codes) == [0, 0, 0] and not ecarts and rangees and ordres"),
    ("verdict pose : un lecteur rouge passe", "verdict_pose",
     "and list(codes) == [0, 0, 0] and not ecarts and rangees and ordres and cree",
     "and not ecarts and rangees and ordres and cree"),
    ("verdict pose : moins de onze identites distinctes passent", "verdict_pose",
     'ids.get("DistinctAttributeIds") == N_CHAMPS', 'ids.get("DistinctAttributeIds") >= 0'),
    ("verdict pose : moins de onze champs passes passent", "verdict_pose",
     'ids.get("Attributes") == N_CHAMPS', 'ids.get("Attributes") >= 0'),
    ("verdict pose : le type cree peut etre un type existant", "verdict_pose",
     'ids.get("CreatedTypeId") not in (None, 0, ids.get("Type1Id"), ids.get("Type2Id"))',
     'ids.get("CreatedTypeId") not in (None, 0)'),
    ("verdict pose : un lot qui ne rend pas l identite du champ renomme passe", "verdict_pose",
     'and all(r not in (None, 0) for r in _renommee(ids))', "and True"),
    ("verdict pose : l identite 0 du champ renomme passe", "verdict_pose",
     'all(r not in (None, 0) for r in _renommee(ids))', 'all(r not in (None,) for r in _renommee(ids))'),
    ("verdict repetition : un document hors transaction different passe", "verdict_repetition",
     'rap["document_apres_retour_identique"] and rap["document_hors_transaction_identique"]',
     'rap["document_apres_retour_identique"] and True'),
    ("verdict repetition : un document apres retour arriere different passe", "verdict_repetition",
     'cmp_["ok"] and rap["document_apres_retour_identique"] and', 'cmp_["ok"] and True and'),
    ("verdict repetition : des compteurs differents passent", "verdict_repetition",
     'and rap["compteurs"]["identiques"] and rap["lignes_des_types_vises_identiques"]',
     'and True and rap["lignes_des_types_vises_identiques"]'),
    ("verdict repetition : la ligne d un type vise qui change passe", "verdict_repetition",
     'and rap["compteurs"]["identiques"] and rap["lignes_des_types_vises_identiques"]',
     'and rap["compteurs"]["identiques"] and True'),
    ("verdict repetition : un lecteur rouge hors transaction passe", "verdict_repetition",
     "list(codes) == [0, 0, 0, 0]", "list(codes)[:3] == [0, 0, 0]"),
    ("verdict repetition : une transaction non supprimee passe", "verdict_repetition",
     'ids_retour.get("TransactionDeleted") == 1', 'ids_retour.get("TransactionDeleted") in (0, 1)'),
    ("verdict repetition : dix champs supprimes passent pour onze", "verdict_repetition",
     'ids_retour.get("AttributesDeleted") == N_CHAMPS', 'ids_retour.get("AttributesDeleted") >= 0'),
    ("verdict repetition : dix champs poses passent pour onze", "verdict_repetition",
     'ids_pose.get("Attributes") == N_CHAMPS', 'ids_pose.get("Attributes") >= 0'),
    ("verdict repetition : moins d identites distinctes passe", "verdict_repetition",
     'ids_pose.get("DistinctAttributeIds") == N_CHAMPS', 'ids_pose.get("DistinctAttributeIds") >= 0'),
    ("verdict repetition : le type cree peut etre un type existant", "verdict_repetition",
     'ids_pose.get("CreatedTypeId") not in (None, 0, ids_pose.get("Type1Id"), ids_pose.get("Type2Id"))',
     'ids_pose.get("CreatedTypeId") not in (None, 0)'),
    ("verdict repetition : la mesure hors transaction est ecrite en dur verte", "verdict_repetition",
     '"document_hors_transaction_identique": texte_hors == texte_avant,',
     '"document_hors_transaction_identique": True,'),
    ("verdict repetition : la mesure apres retour arriere est ecrite en dur verte", "verdict_repetition",
     '"document_apres_retour_identique": texte_retour == texte_avant,',
     '"document_apres_retour_identique": True,'),
    ("verdict repetition : la mesure des lignes visees est ecrite en dur verte", "verdict_repetition",
     '"lignes_des_types_vises_identiques": inv_avant["cible"] == inv_apres["cible"],',
     '"lignes_des_types_vises_identiques": True,'),
    ("verdict repetition : la mesure des compteurs est ecrite en dur verte", "verdict_repetition",
     '"identiques": inv_avant["compteurs"] == inv_apres["compteurs"]},', '"identiques": True},'),
    ("verdict repetition : un lot qui ne rend pas l identite du champ renomme passe", "verdict_repetition",
     'and all(r not in (None, 0) for r in _renommee(ids_pose))', "and True"),
    ("verdict repetition : l identite 0 du champ renomme passe", "verdict_repetition",
     'all(r not in (None, 0) for r in _renommee(ids_pose))', 'all(r not in (None,) for r in _renommee(ids_pose))'),
    ("identites : l identite du champ renomme n est plus lue dans celles du lot", "_renommee",
     'ids.get("Renamed%dAttributeId" % k)', "None"),
    ("identites : le lot rend l identite du champ renomme sous un autre nom", "lot_pose",
     'Renamed%dAttributeId" % (k, k)', 'Renamed%d" % (k, k)'),
    ("lot de pose : l identite du champ renomme n est plus lue avant l ecriture", "_lot_renommages_pose",
     '"SELECT @rid%d = AttributeId %s;" % (k, ligne),', '"SELECT @rid%d = 0;" % k,'),
    # ---- the comparator: one label per refusal (a label is pinned by what OPENS the line:
    # `CHAMPS AJOUTES X` would still open as `CHAMPS AJOUTES`, so each mutant changes its head)
    ("comparateur : un bloc PROBLEME du lecteur passe", "comparer_documents",
     'if a["probleme"] or b["probleme"]:', "if False:"),
    ("comparateur : une ligne illisible passe", "comparer_documents",
     'if a["illisible"] or b["illisible"]:', "if False:"),
    ("comparateur : une ligne hors des types qui change passe", "comparer_documents",
     'if a["autres"] != b["autres"]:', "if False:"),
    ("comparateur : le libelle TYPE DISPARU change", "comparer_documents",
     'problemes.append("TYPE DISPARU : %s (id %s)" % (ta["nom"], i))',
     'problemes.append("DISPARU : %s (id %s)" % (ta["nom"], i))'),
    ("comparateur : un type disparu passe", "comparer_documents",
     'problemes.append("TYPE DISPARU : %s (id %s)" % (ta["nom"], i))\n            continue', "continue"),
    ("comparateur : un type renomme passe", "comparer_documents",
     'if (ta["nom"], ta["statique"]) != (tb["nom"], tb["statique"]):', "if False:"),
    ("comparateur : un champ d un ancien type qui change passe", "comparer_documents",
     'elif [_cle(c)[:4] for c in ta["champs"]] != [_cle(c)[:4] for c in tb["champs"]]:',
     "elif False:"),
    ("comparateur : le titre d un champ d un ancien type n est plus compare", "comparer_documents",
     'elif [_cle(c)[:4] for c in ta["champs"]] != [_cle(c)[:4] for c in tb["champs"]]:',
     'elif [_cle(c)[:3] for c in ta["champs"]] != [_cle(c)[:3] for c in tb["champs"]]:'),
    ("comparateur : l ordre d un champ d un ancien type n est plus compare", "comparer_documents",
     'elif [_cle(c)[:4] for c in ta["champs"]] != [_cle(c)[:4] for c in tb["champs"]]:',
     'elif [_cle(c)[:2] for c in ta["champs"]] != [_cle(c)[:2] for c in tb["champs"]]:'),
    ("comparateur : les marques des champs ajoutes ne sont plus comparees", "comparer_documents",
     'if [_cle(c) for c in voulu] != [_cle(c) for c in tb["champs"]]:',
     'if [_cle(c)[:4] for c in voulu] != [_cle(c)[:4] for c in tb["champs"]]:'),
    ("comparateur : un type nouveau autre que celui du plan passe", "comparer_documents",
     'if statiques != [VIRTUE["StaticName"]]:', "if False:"),
    ("comparateur : le nom affiche du type cree n est plus compare", "comparer_documents",
     'if t["nom"] != VIRTUE["Name"]:', "if False:"),
    ("comparateur : les champs du type cree ne sont plus compares au plan", "comparer_documents",
     'if t["champs"] != _champs_voulus(VIRTUE):', "if False:"),
    ("comparateur : une entite sous le type cree passe", "comparer_documents",
     'if t["entites"] != 0:', "if False:"),
    ("comparateur : le critere 3 (la cle) n est plus appele", "comparer_documents",
     "problemes += ecarts_cle(etat_avant, etat_apres, exps)", "problemes += []"),
    ("comparateur : le libelle CHAMPS AJOUTES change", "comparer_documents",
     '"CHAMPS AJOUTES : %s (id %s) doit porter', '"AJOUTES : %s (id %s) doit porter'),
    ("comparateur : le libelle CHAMPS MODIFIES change", "comparer_documents",
     '"CHAMPS MODIFIES : %s (id %s)"', '"MODIFIES : %s (id %s)"'),
    ("comparateur : le libelle NOUVEAUX TYPES change", "comparer_documents",
     '"NOUVEAUX TYPES : %s, attendu %s"', '"NOUVEAUX : %s, attendu %s"'),
    ("comparateur : le libelle NOM DU PLAN change", "comparer_documents",
     '"NOM DU PLAN : %s s affiche << %s >>, attendu << %s >>"', '"NOM : %s s affiche << %s >>, attendu << %s >>"'),
    ("comparateur : le libelle CHAMPS DU PLAN change", "comparer_documents",
     '"CHAMPS DU PLAN : %s porte des champs differents du plan"', '"CHAMPS : %s porte des champs differents du plan"'),
    ("comparateur : le libelle ENTITES NOUVELLES change", "comparer_documents",
     '"ENTITES NOUVELLES : %s porte %s entite(s), attendu 0"', '"ENTITES : %s porte %s entite(s), attendu 0"'),
    ("comparateur : le libelle PROBLEME change", "comparer_documents",
     '"PROBLEME : un document porte un probleme du lecteur"', '"LECTEUR EN PROBLEME : un document porte un probleme du lecteur"'),
    ("comparateur : le libelle ILLISIBLE change", "comparer_documents",
     '"ILLISIBLE : %d ligne(s) non lue(s) ou incoherente(s), la premiere : %s"',
     '"NON LU : %d ligne(s) non lue(s) ou incoherente(s), la premiere : %s"'),
    ("comparateur : le libelle HORS TYPES change", "comparer_documents", '"HORS TYPES : %s"', '"HORS : %s"'),
    ("comparateur : le libelle TYPE RENOMME change", "comparer_documents",
     '"TYPE RENOMME : %s (id %s) -> %s"', '"RENOMME : %s (id %s) -> %s"'),
    # ---- the criterion 3 itself: the state of a key, and the list of undeclared elements
    ("etat cle : une cle non declaree n est plus vue", "etat_cle",
     '"cle_declaree": ex["cle"] in champs,', '"cle_declaree": True,'),
    ("etat cle : les elements non declares sont toujours vides", "etat_cle",
     '"absents_du_type": sorted(set(ex["elements"]) - set(champs))}', '"absents_du_type": []}'),
    ("etat cle : le type n est plus cherche par son StaticName", "_types_du_nom",
     'or (t["statique"] or "").casefold() == nom.casefold()]', "]"),
    ("etat cle : le type n est plus cherche par son Name", "_types_du_nom",
     'if (t["nom"] or "").casefold() == nom.casefold() or (t["statique"]', 'if False or (t["statique"]'),
    ("etat cle : deux types du meme nom passent", "ecarts_cle",
     'if len(a["type_ids"]) > 1 or len(b["type_ids"]) > 1:', "if False:"),
    ("etat cle : une cle deja declaree avant la pose passe", "ecarts_cle", "if deja:", "if False:"),
    ("etat cle : un type du plan deja present avant la pose passe", "ecarts_cle",
     'elif a["type_present"]:', "elif False:"),
    ("etat cle : un type existant absent avant la pose passe", "ecarts_cle",
     'if not a["type_present"]:', "if False:"),
    ("etat cle : une cle non declaree apres la pose passe", "ecarts_cle", 'if not b["cle_declaree"]:', "if False:"),
    ("etat cle : un element d export non declare apres la pose passe", "ecarts_cle", 'if b["absents_du_type"]:', "if False:"),
    # ---- the field identity the comparator compares
    ("champs : les marques ne font plus partie de la cle d un champ", "_cle",
     'return (champ["nom"], champ["type"], champ["ordre"], champ["titre"], champ["marques"])',
     'return (champ["nom"], champ["type"], champ["ordre"], champ["titre"])'),
    ("champs : le titre ne fait plus partie de la cle d un champ", "_cle",
     'return (champ["nom"], champ["type"], champ["ordre"], champ["titre"], champ["marques"])',
     'return (champ["nom"], champ["type"], champ["ordre"], champ["marques"])'),
    ("champs : le type ne fait plus partie de la cle d un champ", "_cle",
     'return (champ["nom"], champ["type"], champ["ordre"], champ["titre"], champ["marques"])',
     'return (champ["nom"], champ["ordre"], champ["titre"], champ["marques"])'),
    ("champs : l ordre ne fait plus partie de la cle d un champ", "_cle",
     'return (champ["nom"], champ["type"], champ["ordre"], champ["titre"], champ["marques"])',
     'return (champ["nom"], champ["type"], champ["titre"], champ["marques"])'),
    ("analyseur : la marque titre n est plus lue", "analyser",
     '"titre": marques == "titre" or marques.startswith("titre · "),', '"titre": False,'),
    ("analyseur : les marques d un champ ne sont plus lues", "analyser", '"marques": marques})', '"marques": ""})'),
    # ---- the guard before any write: one refusal per mutant
    ("garde : l application absente passe", "garde_avant_pose", 'if not inv["application"]:', "if False:"),
    ("garde : un declencheur passe", "garde_avant_pose", 'if inv["declencheurs"]:', "if False:"),
    ("garde : un type de champ non declare passe", "garde_avant_pose", "if manquants:", "if False:"),
    ("garde : une colonne absente passe", "garde_avant_pose", "if absentes:", "if False:"),
    ("garde : le type a creer deja present passe", "garde_avant_pose", "if crees:", "if False:"),
    ("garde : un homonyme d un nom du plan passe", "garde_avant_pose",
     'etrangers = [r for r in inv["homonymes"] if r["type_id"] not in vises]', "etrangers = []"),
    ("garde : un type existant en double passe", "_ligne_unique", "if len(lignes) != 1:", "if len(lignes) < 1:"),
    ("garde : le type a renommer n est plus cherche par la regle des types uniques", "garde_avant_pose",
     'ligne = _ligne_unique(inv, nom)\n        if ligne["n_ancien%d" % k] != 1:',
     'ligne = {"n_ancien1": 1, "n_nouveau1": 0}\n        if ligne["n_ancien%d" % k] != 1:'),
    ("garde : un type existant supprime passe", "garde_avant_pose",
     'if ligne["trans_deleted"] is not None:', "if False:"),
    ("garde : un type existant qui porte deja sa cle passe", "garde_avant_pose",
     'if ligne["n_key%d" % i]:', "if False:"),
    # ---- the rename (D3): its premises are read in the base and refused BEFORE any write
    ("garde : le champ a renommer absent ou double passe", "garde_avant_pose",
     'if ligne["n_ancien%d" % k] != 1:', "if False:"),
    ("garde : un champ a renommer porte deux fois passe", "garde_avant_pose",
     'if ligne["n_ancien%d" % k] != 1:', 'if ligne["n_ancien%d" % k] == 0:'),
    ("garde : le nom nouveau deja porte par le type passe", "garde_avant_pose",
     'if ligne["n_nouveau%d" % k]:', "if False:"),
    ("ordre attendu : la cle prend l ordre du dernier champ au lieu du suivant", "ordre_attendu",
     'return (r["max_order"] or 0) + 1 if r["max_order"] is not None else 0',
     'return (r["max_order"] or 0) if r["max_order"] is not None else 0'),
    # ---- what the inventory reads: a rowset answered [] would have passed
    ("inventaire : les homonymes ne sont plus lus", "lire_inventaire", '"homonymes": res[4]["rows"],', '"homonymes": [],'),
    ("inventaire : les declencheurs ne sont plus lus", "lire_inventaire",
     '"declencheurs": res[7]["rows"],', '"declencheurs": [],'),
    ("inventaire : les colonnes sont prises dans la liste du plan, pas dans la base", "lire_inventaire",
     '"colonnes": {(r["table_name"], r["column_name"]) for r in res[8]["rows"]},', '"colonnes": set(COLONNES_LOTS),'),
    ("inventaire : les types de champ declares sont pris au modele, pas a la base", "lire_inventaire",
     '"declarations": sorted(r["Type"] for r in res[6]["rows"]),', '"declarations": list(modele().TYPES_DECLARES),'),
    ("inventaire : l application est toujours dite presente", "lire_inventaire",
     '"application": res[2]["rows"],', '"application": res[2]["rows"] or [{"AppId": APP_ID}],'),
    ("inventaire : les types vivants ne sont plus comptes", "lire_inventaire",
     '"types_vivants": res[5]["rows"][0]["n_live"],', '"types_vivants": 0,'),
    ("inventaire : les relations ne sont plus lues", "lire_inventaire",
     '"relations": res[9]["rows"][0],', '"relations": {"n_relationship_rows": 0, "n_entity_values": 0},'),
    ("inventaire : la metadata par transaction n est plus lue", "lire_inventaire", '"meta_tx": res[10]["rows"],', '"meta_tx": [],'),
    ("inventaire : les cibles de la metadata ne sont plus lues", "lire_inventaire",
     '"meta_cibles": res[11]["rows"]}', '"meta_cibles": []}'),
    ("inventaire : la cible n est plus lue", "lire_inventaire", '"cible": res[3]["rows"],', '"cible": [],'),
    ("type cree : il n est plus reconnu par son Name", "_type_cree_de",
     'or (r["type_name"] or "").casefold() == VIRTUE["Name"].casefold()', ""),
    # ---- the mark, and the command line
    ("marque : un prefixe etranger passe", "garde_marque", "if not marque.startswith(PREFIXE):", "if False:"),
    ("marque : une marque trop longue passe", "garde_marque", "if len(marque) > LONGUEUR_MARQUE:", "if False:"),
    ("ligne de commande : la marque n est plus gardee", "main", "    garde_marque(marque)\n", ""),
    ("ligne de commande : --dir n est plus exige", "main",
     'if mode in ("inventaire", "repetition", "pose") and not args.dir:', "if False:"),
    ("ligne de commande : --config n est plus exige", "main", "if not args.config:", "if False:"),
    ("ligne de commande : comparer sans --avant ni --apres passe", "main",
     "if not args.avant or not args.apres:", "if False:"),
    ("ligne de commande : retour-arriere applique sans --appliquer", "main",
     "args.appliquer, args.json, args.feu_vert, exps)", "True, args.json, args.feu_vert, exps)"),
    ("ligne de commande : pose sans --appliquer", "main",
     "args.feu_vert, args.appliquer, args.json, exps)", "args.feu_vert, True, args.json, exps)"),
    # ---- the modes: the order of the gestures, and what a verdict is forced to say
    ("inventaire : les lots ne sont plus compiles par le serveur", "inventaire_mode",
     'm.compiler_lots(cs, [("pose", *lot_pose(PREFIXE + "inventaire")), ("retour-arriere", *lot_retour_arriere())])',
     "None"),
    ("inventaire : JSON -- une compilation refusee rend 0", "inventaire_mode",
     '"resultat": code}, ensure_ascii=False, indent=1))\n'
     '        return 0 if code == 0 and garde == "PASSE" and compilation == COMPILATION_OK else 1',
     '"resultat": code}, ensure_ascii=False, indent=1))\n        return 0 if code == 0 else 1'),
    ("inventaire : JSON -- une garde rouge rend 0", "inventaire_mode",
     '"resultat": code}, ensure_ascii=False, indent=1))\n'
     '        return 0 if code == 0 and garde == "PASSE" and compilation == COMPILATION_OK else 1',
     '"resultat": code}, ensure_ascii=False, indent=1))\n'
     '        return 0 if code == 0 and compilation == COMPILATION_OK else 1'),
    ("inventaire : JSON -- un lecteur rouge rend 0", "inventaire_mode",
     '"resultat": code}, ensure_ascii=False, indent=1))\n'
     '        return 0 if code == 0 and garde == "PASSE" and compilation == COMPILATION_OK else 1',
     '"resultat": code}, ensure_ascii=False, indent=1))\n        return 0 if garde == "PASSE" else 1'),
    ("inventaire : texte -- une compilation refusee rend 0", "inventaire_mode",
     'len(texte.splitlines()), code))\n'
     '    return 0 if code == 0 and garde == "PASSE" and compilation == COMPILATION_OK else 1',
     'len(texte.splitlines()), code))\n    return 0 if code == 0 else 1'),
    ("inventaire : texte -- une garde rouge rend 0", "inventaire_mode",
     'len(texte.splitlines()), code))\n'
     '    return 0 if code == 0 and garde == "PASSE" and compilation == COMPILATION_OK else 1',
     'len(texte.splitlines()), code))\n    return 0 if code == 0 and compilation == COMPILATION_OK else 1'),
    ("inventaire : texte -- un lecteur rouge rend 0", "inventaire_mode",
     'len(texte.splitlines()), code))\n'
     '    return 0 if code == 0 and garde == "PASSE" and compilation == COMPILATION_OK else 1',
     'len(texte.splitlines()), code))\n    return 0 if garde == "PASSE" else 1'),
    ("repetition : les lots ne sont plus compiles avant la pose", "repetition_mode",
     '    m.compiler_lots(cs, [("pose", sql_pose, p_pose), ("retour-arriere", sql_retour, p_retour)])\n', ""),
    ("repetition : la garde de l avant-pose n est plus jouee", "repetition_mode",
     "    garde_avant_pose(inv_avant)\n", ""),
    ("repetition : le verdict est force vert", "repetition_mode", "return 0 if ok else 1", "return 0"),
    ("retour arriere : le feu vert nomme n est plus exige", "retour_arriere_mode",
     '    m.garde_feu_vert(feu_vert, "le retour arriere")\n', ""),
    ("retour arriere : le dossier de lecture n est plus exige", "retour_arriere_mode",
     "    if dossier is None:\n", "    if False:\n"),
    ("retour arriere : le lot n est plus compile avant d etre applique", "retour_arriere_mode",
     '    m.compiler_lots(cs, [("retour-arriere", sql, params)])\n\n    data = m.executer(cs, "commit"',
     '    data = m.executer(cs, "commit"'),
    ("retour arriere : le verdict est force vert", "retour_arriere_mode",
     "    ok = verdict_retour(ids, [code_doc] if code_doc is not None else [], identique)", "    ok = True"),
    ("retour arriere : le document n est plus relu apres le lot", "retour_arriere_mode",
     '        texte, code_doc, _c = m.lire_document(cs, lecteur, dossier, dict(empreintes(), mode="retour-arriere"))',
     '        texte, code_doc = "", 0'),
    ("retour arriere : le document d avant n est plus compare", "retour_arriere_mode",
     "            identique = m.lire_texte_document(lecteur, avant)[0] == texte", "            identique = True"),
    ("pose : la repetition annulee n est plus jouee avant le commit", "pose_mode",
     '    if repetition_mode(cs, lecteur, dossier / "repetition", marque + "-repetition", False, exps) != 0:\n'
     '        raise SystemExit("REFUS: la repetition annulee est rouge -- rien n est commite")\n', ""),
    ("pose : la garde de la pose n est plus jouee", "pose_mode", "    garde_avant_pose(inv)\n", ""),
    ("pose : le feu vert nomme n est plus exige", "pose_mode", "    m.garde_feu_vert(feu_vert)\n", ""),
    ("pose : --appliquer absent n empeche plus le commit", "pose_mode", "    if not appliquer:\n", "    if True:\n"),
    ("pose : --appliquer present n est plus lu", "pose_mode", "    if not appliquer:\n", "    if False:\n"),
    ("pose : les lots ne sont plus compiles avant le commit", "pose_mode",
     '    m.compiler_lots(cs, [("pose", sql_pose, params), ("retour-arriere", *lot_retour_arriere())])\n', ""),
    ("pose : les compteurs ne sont plus compares a l attendu", "pose_mode",
     '    ecarts = m.ecarts_compteurs(inv["compteurs"], inv_apres["compteurs"], DELTA_COMPTEURS)', "    ecarts = []"),
    ("pose : la ligne d un type existant qui a bouge passe", "pose_mode",
     "    rangees = _rangees_visees(inv) == _rangees_visees(inv_apres)", "    rangees = True"),
    ("pose : une cle posee a un autre ordre passe", "pose_mode",
     '    ordres_poses = (ids.get("Order1")', '    ordres_poses = (True or ids.get("Order1")'),
    ("pose : le type cree n est plus relu hors transaction", "pose_mode",
     "    cree_lu = (len(poses) == 1", "    cree_lu = (True or len(poses) == 1"),
    ("pose : l inventaire d apres commit n est plus relu", "pose_mode",
     "    inv_apres = inventaire(cs)\n", "    inv_apres = inv\n"),
    ("pose : le document hors transaction n est plus relu", "pose_mode",
     '    apres, code_apres, _c = m.lire_document(cs, lecteur, dossier / "apres", meta)',
     "    apres, code_apres = avant, 0"),
    ("pose : le verdict est force vert", "pose_mode", "return 0 if ok else 1", "return 0"),
    ("comparer : un lecteur rouge passe", "comparer_mode", 'ok = c["ok"] and ca == 0 and cb == 0', 'ok = c["ok"] and ca == 0'),
    ("comparer : un lecteur rouge avant passe", "comparer_mode", 'ok = c["ok"] and ca == 0 and cb == 0', 'ok = c["ok"] and cb == 0'),
    # ---- the plan itself: what the pose appends, what it renames, and the type it creates.
    # The plan poses the KEY of each existing type and nothing else (the coordination's D2 =
    # (a), 2026-12-28), and it RENAMES one field of Scenario (D3): the list of what Scenario
    # leaves outside its type is gone -- the rename is read field by field.
    ("plan : Scenario redemande un element de son export", None,
     '("Scenario", "ScenarioGuid", ()))', '("Scenario", "ScenarioGuid", ("SmoothTalker",)))'),
    ("plan : le renommage declare un autre nom nouveau", None,
     'RENOMMAGES = (("Scenario", "Smooth talker", "SmoothTalker"),)',
     'RENOMMAGES = (("Scenario", "Smooth talker", "SmoothTalker2"),)'),
    ("plan : le renommage declare un autre ancien nom", None,
     'RENOMMAGES = (("Scenario", "Smooth talker", "SmoothTalker"),)',
     'RENOMMAGES = (("Scenario", "Smooth talker!", "SmoothTalker"),)'),
    ("plan : le plan ne compte plus la ligne renommee", None,
     "N_LIGNES = 1 + 1 + N_CHAMPS + len(RENOMMAGES)", "N_LIGNES = 1 + 1 + N_CHAMPS"),
    ("plan : les deux noms du renommage ne sont plus des parametres", "parametres_noms",
     'params["@ra%d" % k] = ancien\n        params["@rn%d" % k] = nouveau\n', ""),
    ("plan : les renommages d un type ne sont plus lus", "renommages_de",
     'return [(ancien, nouveau) for t, ancien, nouveau in RENOMMAGES if t.casefold() == (nom or "").casefold()]',
     "return []"),
    ("plan : la ligne renommee du plan porte un autre ancien nom", "lignes_plan",
     '"renommage_de": ancien', '"renommage_de": nouveau'),
    ("plan : Parent est un String et non une entite", None,
     '("Parent", type_element("Parent"), False),', '("Parent", "String", False),'),
    ("plan : tous les elements d un export sont des String", None, 'ELEMENTS = {"Parent": "Entity"}', "ELEMENTS = {}"),
    ("plan : la cle ajoutee devient le titre du type existant", None,
     "return [(trouve[0], CLE_TYPE, False)] + [(n, type_element(n), False) for n in trouve[1]]",
     "return [(trouve[0], CLE_TYPE, True)] + [(n, type_element(n), False) for n in trouve[1]]"),
    ("plan : la cle est un Number au lieu d un String", None, 'CLE_TYPE = "String"\n', 'CLE_TYPE = "Number"\n'),
    ("plan : les compteurs attendus ne bougent plus", None,
     'DELTA_COMPTEURS = {"n_types": 1, "n_attributes": N_CHAMPS, "n_transactions": 1}',
     'DELTA_COMPTEURS = {"n_types": 1, "n_attributes": N_CHAMPS, "n_transactions": 0}'),
    ("plan : la marque peut deborder de la colonne", None, "LONGUEUR_MARQUE = 255", "LONGUEUR_MARQUE = 300"),
    ("plan : le type cree prend la portee Global", "lot_pose", "VALUES (@sv, @nv, N'Default', @tx, @app, 0);",
     "VALUES (@sv, @nv, N'Default', @tx, @app, 1);"),
    ("plan : le type cree s ecrit sous un StaticName en litteral", "lot_pose",
     "VALUES (@sv, @nv, N'Default', @tx, @app, 0);",
     "VALUES (N'9464c618-6e42-4907-b089-cb6260732a85', @nv, N'Default', @tx, @app, 0);"),
    ("plan : un champ ajoute a un type existant n est plus ecrit sans titre", None, "VALUES (%s, N'%s', @tx, @ct%d, @o%d + %d, 0);",
     "VALUES (%s, N'%s', @tx, @ct%d, @o%d + %d, 1);"),
    ("plan : la cle n est plus posee au premier ordre libre", None,
     "SELECT @o%d = MAX(SortOrder) + 1 FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d;",
     "SELECT @o%d = MAX(SortOrder) FROM TsDynDataAttribute WHERE ContentTypeId = @ct%d;"),
    ("plan : un champ du type cree recoit le titre", None, "1 if titre else 0))", "1 if True else 0))"),
    # ---- the two lots, beyond their guards
    ("lot de pose : une ecriture hors INSERT s ajoute", None, '"SET @tx = CAST(SCOPE_IDENTITY() AS int);",',
     '"SET @tx = CAST(SCOPE_IDENTITY() AS int);", "DELETE FROM TsDynDataTransaction WHERE 1 = 0;",'),
    ("lot de retour : la marque de la pose n est plus verifiee", None, '"AND LEFT([User], LEN(@pre)) = @pre) "',
     '"AND 1 = 1) "'),
    ("lot de retour : un champ est supprime sans avoir ete marque", None,
     '"DELETE FROM TsDynDataAttribute WHERE TransCreatedId = @tx1 AND TransDeletedId = @tx1;",',
     '"DELETE FROM TsDynDataAttribute WHERE TransCreatedId = @tx1;",'),
    ("lot de retour : le marquage n est plus atomique pour les valeurs", None,
     '"AND NOT EXISTS (SELECT 1 FROM TsDynDataValue v WHERE v.AttributeId = TsDynDataAttribute.AttributeId) "\n', ""),
    ("lot de retour : le marquage n est plus atomique pour les relations", None,
     '"WHERE r.AttributeId = TsDynDataAttribute.AttributeId);",', '"WHERE 1 = 1);",'),
    ("lot de retour : la transaction est supprimee sans condition", None,
     '"IF NOT EXISTS (SELECT 1 FROM TsDynDataContentType WHERE TransCreatedId = @tx1 "', '"IF 1 = 1 "'),
    ("lot de retour : la garde de metadata ne voit plus le type cree", None,
     '"OR (md.TargetTypeId = 4 AND md.KeyGuid = TRY_CAST((SELECT ct.StaticName FROM TsDynDataContentType ct "',
     '"OR (md.TargetTypeId = 4 AND 1 = 0 AND md.KeyGuid = TRY_CAST((SELECT ct.StaticName FROM TsDynDataContentType ct "'),
    ("lot de retour : la garde d historique ne nomme plus les identites de la pose", None,
     '"AND (SourceId = @ctv OR SourceId IN (SELECT AttributeId FROM TsDynDataAttribute WHERE TransCreatedId = @tx1)));",',
     '"AND 1 = 0));",'),
    ("lot de retour : le type cree est supprime sans sa marque", None,
     '"DELETE FROM TsDynDataContentType WHERE ContentTypeId = @ctv AND StaticName = @sv AND TransDeletedId = @tx1;",',
     '"DELETE FROM TsDynDataContentType WHERE TransDeletedId = @tx1;",'),
    # ---- the rename (D3): the write of the pose, and the one that gives the name back
    ("lot de pose : le renommage n ecrit plus la transaction de la pose", None,
     "SET StaticName = @rn%d, TransModifiedId = @tx WHERE AttributeId = @rid%d ",
     "SET StaticName = @rn%d WHERE AttributeId = @rid%d "),
    ("lot de pose : le renommage ne nomme plus l etat de la ligne", None,
     '"AND StaticName = @ra%d AND TransModifiedId IS NULL AND TransDeletedId IS NULL;" % (k, k, k),',
     '"AND @ra%d IS NOT NULL AND TransModifiedId IS NULL AND TransDeletedId IS NULL;" % (k, k, k),'),
    ("lot de pose : le renommage ecrit aussi le titre du type", None,
     '"UPDATE TsDynDataAttribute SET StaticName = @rn%d, TransModifiedId = @tx WHERE AttributeId = @rid%d "',
     '"UPDATE TsDynDataAttribute SET StaticName = @rn%d, TransModifiedId = @tx, IsTitle = 0 WHERE AttributeId = @rid%d "'),
    ("lot de retour : le renommage remis garde la transaction de la pose", None,
     "SET StaticName = @ra%d, TransModifiedId = NULL WHERE ContentTypeId = @ct%d ",
     "SET StaticName = @ra%d WHERE ContentTypeId = @ct%d "),
    ("lot de retour : le renommage remis ne nomme plus l etat de la ligne", None,
     '"AND StaticName = @rn%d AND TransModifiedId = @tx1 AND TransDeletedId IS NULL;" % (k, i, k),',
     '"AND StaticName = @rn%d AND TransDeletedId IS NULL;" % (k, i, k),'),
    ("lot de retour : le renommage remis ne nomme plus la transaction de la pose", None,
     '"AND StaticName = @rn%d AND TransModifiedId = @tx1 AND TransDeletedId IS NULL;" % (k, i, k),',
     '"AND StaticName = @rn%d AND TransModifiedId = @tx1;" % (k, i, k),'),
    # ---- what the inventory reads about the rename, and what the plan says of it
    ("inventaire : la cible ne lit plus le nombre de champs sous l ancien nom", "_colonnes_renommages",
     '"AND a.StaticName = @ra%d) AS n_ancien%d, (SELECT COUNT(*) FROM TsDynDataAttribute a WHERE "',
     '"AND a.StaticName = @rn%d) AS n_ancien%d, (SELECT COUNT(*) FROM TsDynDataAttribute a WHERE "'),
    ("inventaire : la cible ne lit plus le nombre de champs sous le nouveau nom", "_colonnes_renommages",
     '"a.ContentTypeId = ct.ContentTypeId AND a.StaticName = @rn%d) AS n_nouveau%d " % (k, k, k, k)',
     '"a.ContentTypeId = ct.ContentTypeId AND a.StaticName = @ra%d) AS n_nouveau%d " % (k, k, k, k)'),
    ("plan : le mode plan ne dit plus que la forme de l ecriture est DERIVEE", "plan_mode",
     "La forme de cette ecriture est DERIVEE", "La forme de cette ecriture est MESUREE"),
    ("plan : le mode plan ne dit plus que la regle stricte laisse rien hors du type", "plan_mode",
     "elements de l export laisses hors du type : aucun (regle stricte)",
     "elements de l export laisses hors du type : ceux de l export"),
    ("plan : le mode plan ne dit plus le renommage ligne par ligne", "plan_mode",
     'print("    %s : %s devient %s -- la ligne existe deja, elle est ecrite (TransModifiedId = transaction de la pose)"',
     'print("    %s : %s devient %s"'),
    ("plan : le type declare apres la pose ne porte plus le champ sous son nouveau nom", "champs_apres",
     '["%s devient %s" % (ancien, nouveau) for ancien, nouveau in renommages_de(type_nom)]', "[]"),
    # ---- criterion 3: the key of each of the three types, the STRICT rule (every element of
    # an export declared by its type), and the rename read before and after the pose. Each
    # rule has its own witness.
    ("etat cle : la cle absente de Scenario passe pour declaree", "etat_cle",
     '"cle_declaree": ex["cle"] in champs,', '"cle_declaree": ex["cle"] in champs or ex["type"] == "Scenario",'),
    ("etat cle : l ancien nom du renommage n est plus exige avant la pose", "ecarts_cle",
     'if ancien not in a["champs"]:', "if False:"),
    ("etat cle : le nom nouveau deja porte avant la pose n est plus dit", "ecarts_cle",
     'if nouveau in a["champs"]:', "if False:"),
    ("etat cle : le nom nouveau absent apres la pose n est plus dit", "ecarts_cle",
     'if nouveau not in b["champs"]:', "if False:"),
    ("etat cle : l ancien nom encore porte apres la pose n est plus dit", "ecarts_cle",
     'if ancien in b["champs"]:', "if False:"),
    ("etat cle : la regle stricte est relachee pour un seul type", "ecarts_cle",
     'if b["absents_du_type"]:', 'if b["absents_du_type"] and ex["type"] != "Scenario":'),
    ("comparateur : le renommage n est plus applique aux champs d avant", "comparer_documents",
     'noms = dict(renommages_de(ta["nom"]))', "noms = {}"),
    ("comparateur : le libelle du renommage dans CHAMPS AJOUTES change", "comparer_documents",
     '" (%s devient %s)"', '" (%s -> %s)"'),
)


def mutants():
    """Every mutant of the bench: (famille, nom, charge)."""
    out = [("texte", nom, (fonction, ancien, nouveau)) for nom, fonction, ancien, nouveau in TEXTE]
    out += [("garde morte", "lot de pose : la garde THROW %d ne peut plus se declencher" % c, ("lot_pose", c))
            for c in CODES_POSE]
    out += [("garde morte", "lot de retour arriere : la garde THROW %d ne peut plus se declencher" % c,
             ("lot_retour_arriere", c)) for c in CODES_RETOUR]
    return out


def jouer(spec):
    """One mutant, in memory: -> (verdict, nom, detail)."""
    famille, nom, charge = spec
    try:
        source = OUTIL.read_text(encoding="utf-8")
    except OSError as exc:
        return ("CASSE", nom, "outil illisible : %s" % exc)
    enveloppes = []
    try:
        if famille == "texte":
            fonction, ancien, nouveau = charge
            if ancien == nouveau:
                raise Casse("le remplacement ne change rien")
            if fonction is None:
                if source.count(ancien) != 1:
                    raise Casse("ancre rencontree %d fois dans le source" % source.count(ancien))
                source = source.replace(ancien, nouveau, 1)
            else:
                source = dans(source, fonction, ancien, nouveau)
        else:
            enveloppes.append(charge)
        ns = {"__name__": "p2581_mutant", "__file__": str(OUTIL), "__builtins__": builtins}
        exec(compile(source, str(OUTIL), "exec"), ns)
        for fonction, code in enveloppes:
            ns[fonction] = morte(ns[fonction], code)
    except Casse as exc:
        return ("CASSE", nom, str(exc))
    except SyntaxError as exc:
        return ("CASSE", nom, "le mutant ne compile pas : %s" % exc)
    tampon = io.StringIO()
    try:
        with contextlib.redirect_stdout(tampon):
            code = ns["selftest"]()
    except BaseException as exc:  # noqa: BLE001 -- a suite that raises is reported, never hidden
        if isinstance(exc, Casse):
            return ("CASSE", nom, str(exc))
        if isinstance(exc, SystemExit) and exc.code in (0, None):
            return ("VU", nom, [], 0, "le mutant sort par SystemExit(0) : aucun controle rouge")
        return ("LEVE", nom, "%s: %s" % (type(exc).__name__, str(exc).splitlines()[0][:200] if str(exc) else ""))
    lignes = tampon.getvalue().splitlines()
    rouges = [m.group(1) for m in map(LIGNE_ROUGE.match, lignes) if m]
    bilan = next((l for l in reversed(lignes) if l.startswith("SELFTEST:")), "?")
    if code == 0:
        return ("NON VU", nom, bilan)
    if not rouges:
        return ("VU", nom, [], code, "bilan rouge sans controle nomme : %s" % bilan)
    return ("VU", nom, rouges, code, bilan)


def saine():
    """The sane tool's own self-test, IN MEMORY: the bench must see it green before it
    calls anything VU -- a battery that prints red for everything would pass for a proof."""
    source = OUTIL.read_text(encoding="utf-8")
    ns = {"__name__": "p2581_sain", "__file__": str(OUTIL), "__builtins__": builtins}
    exec(compile(source, str(OUTIL), "exec"), ns)
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        code = ns["selftest"]()
    lignes = tampon.getvalue().splitlines()
    return code, [m.group(1) for m in map(LIGNE_ROUGE.match, lignes) if m], (lignes[-1] if lignes else "?")


def affiche(r):
    verdict, nom, detail = r[0], r[1], r[2]
    if verdict == "VU":
        rouges = detail
        if len(r) > 4:
            return "VU     %s\n         (%s)" % (nom, r[4])
        vus = " ; ".join(rouges[:3]) + (" ; ... (+%d)" % (len(rouges) - 3) if len(rouges) > 3 else "")
        return "VU     %s\n         rouge : %s" % (nom, vus)
    return "%-6s %s\n         %s" % (verdict, nom, detail)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Neutralisation bench of tools/2581-w2-70-types-cle.py (W2-70, #2581).")
    ap.add_argument("--mutants", action="store_true", help="les mutants seuls")
    ap.add_argument("--contrat", action="store_true", help="les comptes, en JSON")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1), help="mutants joues en parallele")
    args = ap.parse_args(argv)
    if not OUTIL.is_file():
        print("outil introuvable : %s" % OUTIL)
        return 2
    specs = mutants()
    if args.contrat:
        print(json.dumps({"mutants": len(specs), "gardes": len(CODES_POSE) + len(CODES_RETOUR),
                          "texte": len(TEXTE)}, ensure_ascii=False))
        return 0
    if not args.mutants:
        debut = time.time()
        code, rouges, bilan = saine()
        print("outil sain : %s (exit %d) -- %.1f s" % (bilan, code, time.time() - debut))
        for r in rouges:
            print("  ROUGE : " + r)
        if code != 0:
            print("BATTERIE : l outil sain est ROUGE -- aucun mutant ne peut etre juge")
            return 1
    debut = time.time()
    resultats = []
    if args.workers <= 1:
        for spec in specs:
            resultats.append(jouer(spec))
            print(affiche(resultats[-1]), flush=True)
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
            for r in pool.map(jouer, specs):
                resultats.append(r)
                print(affiche(r), flush=True)
    vus = sum(1 for r in resultats if r[0] == "VU")
    non_vus = [r[1] for r in resultats if r[0] == "NON VU"]
    casses = [r[1] for r in resultats if r[0] == "CASSE"]
    leves = [r[1] for r in resultats if r[0] == "LEVE"]
    print("")
    for r in resultats:
        if r[0] != "VU":
            print("  %s : %s" % (r[0], r[1]))
    print("BATTERIE : %d mutants joues, %d tues, %d non vus, %d casses, %d leves -- %.1f s (%d processus)"
          % (len(resultats), vus, len(non_vus), len(casses), len(leves), time.time() - debut, max(1, args.workers)))
    return 0 if not non_vus and not casses and not leves else 1


if __name__ == "__main__":
    sys.exit(main())
