#!/usr/bin/env python3
"""Banc hors ligne de tools/2579-releve-propositions-votes.py (#2579, #2457) -- bibliotheque standard seule.

Aucun reseau, aucune base reelle : le jeu fictif est une base SQLite en memoire, jouee par les
requetes TELLES QUE l'outil les imprime (porte des colonnes et garde des instructions traversees).

Chaque verification est jouee sur l'outil tel quel (doit etre VERT), puis sur une version mutee de
la ligne qu'elle regarde (doit etre ROUGE) : un mutant qui survit accuse le banc, pas l'outil. Un
mutant n'est credite tue que par une verification verte sur l'outil sain.

P24-144 (#2579) : le banc voit aussi les gardes defensives de l'outil -- porte des colonnes,
filtres des cinq requetes (autre application, lignes supprimees), lecture des types, emission,
entrees mal formees, bulletin sans valeur, gardes Python de l'export, dossier des rowsets et
sortie. Une comparaison de rowsets se fait contre l'outil SAIN (reference()), jamais contre un
rowset que l'outil mis a l'epreuve aurait produit lui-meme. Une verification laisse le module qu'elle
a recu tel qu'elle l'a trouve (main() compare ses fonctions avant et apres) : les verifications se
jouent alors dans n'importe quel ordre, sur un module partage.

    python -I tools/test_2579-releve-propositions-votes.py

Bout a bout (#2579, « Fini quand » 2 et 3) : jeu fictif -> `export` -> tools/2457-p24-78-proposition-pr.py
en essai a blanc sur les CSV reels du depot (--repo), sortie 0, aucune ecriture ; le fichier produit
passe load_proposals et plan sans champ etranger obligatoire.
"""
import contextlib
import copy
import decimal
import hashlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import types

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
OUTIL = os.path.join(ICI, "2579-releve-propositions-votes.py")
OUTIL_PR = os.path.join(ICI, "2457-p24-78-proposition-pr.py")

with open(OUTIL, encoding="utf-8") as fh:
    SRC = fh.read()

MUT = {}       # nom -> (aiguille, remplacement, nombre d occurrences attendu)
LIAISON = {}   # nom de la verification -> [mutants qu elle doit tuer]


def mutant(nom, aiguille, remplacement, n=1):
    assert SRC.count(aiguille) == n, (nom, SRC.count(aiguille), aiguille)
    MUT[nom] = (aiguille, remplacement, n)


def instrument(src=SRC):
    m = types.ModuleType("releve2579")
    m.__file__ = OUTIL
    exec(compile(src, OUTIL, "exec"), m.__dict__)
    return m


def fonctions(m):
    """Identite des fonctions du module : une verification doit le laisser tel qu elle l a trouve."""
    return {k: id(v) for k, v in vars(m).items() if isinstance(v, types.FunctionType)}


def appel(m, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = m.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


def jeu(m, data=None, empty=False):
    """Rowsets du jeu fictif ; l'outil sain doit les produire sans refus."""
    _db, sets, refused = m.fixture_sets(data, empty)
    assert refused is None, "temoin rouge : %s" % refused
    return sets


def refus(fn):
    """Joue fn et rend 'NomDuRefus: message', ou None si rien n'est refuse."""
    try:
        fn()
        return None
    except Exception as exc:
        return "%s: %s" % (type(exc).__name__, exc)


def ecrire_sets(directory, sets):
    for name in ("columns", "types", "attributes", "values", "relationships"):
        with open(os.path.join(directory, name + ".jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for row in sets.get(name, []):
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def lignes_de(m, sets):
    return m.preparer_export(sets["types"], sets["attributes"], sets["values"], sets["relationships"])


# ------------------------------------------------------------------ verifications
def c_sql(m):
    sets = jeu(m)
    cols = m.columns_by_table(sets["columns"])
    assert {"ParentEntityId", "ChildEntityId"} <= cols["TsDynDataRelationship"], sorted(cols["TsDynDataRelationship"])
    # garde des instructions (P23-69) : deux instructions refusees
    r = refus(lambda: m.one_select("essai", "SELECT 1; UPDATE TsDynDataValue SET Value = NULL"))
    assert r is not None and r.startswith("Refusal:") and "garde des instructions" in r, r
    # porte des colonnes : ChildEntityId absente
    vu = {k: set(v) for k, v in cols.items()}
    vu["TsDynDataRelationship"] = vu["TsDynDataRelationship"] - {"ChildEntityId"}
    r = refus(lambda: m.emit(["relationships"], vu, "sqlite", sets["types"], sets["attributes"]))
    assert r is not None and r.startswith("Refusal:") and "TsDynDataRelationship.ChildEntityId" in r, r
    # garde des champs : absent, supprime, mauvais type, type absent
    attrs_sans_reason = [x for x in sets["attributes"] if x.get("attribute_name") != "Reason"]
    r = refus(lambda: m.emit(["values"], cols, "sqlite", sets["types"], attrs_sans_reason))
    assert r is not None and r.startswith("Refusal:") and "Reason" in r and "ChangeProposal" in r, r
    attrs_deleted = [dict(x, deleted_id=5) if x.get("attribute_name") == "Reason" else x
                     for x in sets["attributes"]]
    r = refus(lambda: m.garde_champs(sets["types"], attrs_deleted))
    assert r is not None and r.startswith("Refusal:") and "Reason" in r, r
    attrs_mauvais = [dict(x, attribute_type="String") if x.get("attribute_name") == "Proposal" else x
                     for x in sets["attributes"]]
    r = refus(lambda: m.emit(["relationships"], cols, "sqlite", sets["types"], attrs_mauvais))
    assert r is not None and r.startswith("Refusal:") and "Proposal" in r and "Entity" in r, r
    types_sans_vote = [x for x in sets["types"] if x.get("static_name") != m.TYPE_VOTE]
    r = refus(lambda: m.garde_champs(types_sans_vote, sets["attributes"]))
    assert r is not None and r.startswith("Refusal:") and "Vote" in r, r
    # CLI sql : seuls des SELECT nus sortent, et la garde les relit
    with tempfile.TemporaryDirectory() as td:
        ecrire_sets(td, sets)
        rc, out, err = appel(m, ["sql", "--only", "columns"])
        blocs, mauvais = m.lecteur().printed_statements(out)
        assert rc == 0 and len(blocs) == 1 and not mauvais, (rc, mauvais)
        rc, out, err = appel(m, ["sql", "--only", "columns", "--dialect", "sqlite"])
        blocs, mauvais = m.lecteur().printed_statements(out)
        assert rc == 0 and len(blocs) == 1 and not mauvais, (rc, mauvais)
        rc, out, err = appel(m, ["sql", "--columns-json", os.path.join(td, "columns.jsonl")])
        blocs, mauvais = m.lecteur().printed_statements(out)
        assert rc == 0 and [n for n, _ in blocs] == ["types", "attributes"] and not mauvais, \
            (rc, [n for n, _ in blocs], mauvais)
        rc, out, err = appel(m, ["sql", "--columns-json", os.path.join(td, "columns.jsonl"),
                                 "--types-json", os.path.join(td, "types.jsonl"),
                                 "--attributes-json", os.path.join(td, "attributes.jsonl")])
        blocs, mauvais = m.lecteur().printed_statements(out)
        assert rc == 0 and [n for n, _ in blocs] == ["values", "relationships"] and not mauvais, \
            (rc, [n for n, _ in blocs], mauvais)
        rc, out, err = appel(m, ["sql", "--only", "values", "--columns-json", os.path.join(td, "columns.jsonl"),
                                 "--types-json", os.path.join(td, "types.jsonl"),
                                 "--attributes-json", os.path.join(td, "attributes.jsonl")])
        blocs, mauvais = m.lecteur().printed_statements(out)
        assert rc == 0 and len(blocs) == 1 and not mauvais \
            and "CONVERT(nvarchar(64), e.EntityGuid)" in out, (rc, mauvais, err)
        rc, out, err = appel(m, ["sql", "--only", "values", "--columns-json", os.path.join(td, "columns.jsonl")])
        assert rc == 2 and "types-json" in err, (rc, err)
        rc, out, err = appel(m, ["sql"])
        assert rc == 2 and "columns-json" in err, (rc, err)
        sans_path = os.path.join(td, "attrs-sans-reason.jsonl")
        with open(sans_path, "w", encoding="utf-8", newline="\n") as fh:
            for row in attrs_sans_reason:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        rc, out, err = appel(m, ["sql", "--only", "relationships", "--columns-json",
                                 os.path.join(td, "columns.jsonl"), "--types-json",
                                 os.path.join(td, "types.jsonl"), "--attributes-json", sans_path])
        assert rc == 2 and "Reason" in err and "ChangeProposal" in err, (rc, err)


def c_export_sain(m):
    sets = jeu(m)
    lignes, rapport = lignes_de(m, sets)
    assert len(lignes) == 3 and [l["pk"] for l in lignes] == ["0", "1", "2"], [l.get("pk") for l in lignes]
    l1, l2, l3 = lignes
    assert l1["dataset"] == "Fallacies" and l1["column"] == "text_fr", l1
    assert l1["current_value"] == "Argument fallacieux", l1["current_value"]
    assert l1["proposed_value"] == "Argument fallacieux (propose)", l1["proposed_value"]
    assert l1["reason"] == "reformulation proposee" and l1["state"] == "open", l1
    assert l1["author"] == "Auteur Test", l1
    assert l1["proposal_id"] == "11111111-1111-4111-8111-000000000001", l1
    assert l1["votes"] == 5 and l1["votes_against"] == 1, (l1["votes"], l1["votes_against"])
    assert l2["votes"] == 4 and l2["votes"] < 5, l2["votes"]
    assert l3["state"] == "threshold-reached" and l3["votes"] == 5 and "author" not in l3, l3
    assert {l["state"] for l in lignes} == {"open", "threshold-reached"}, [l["state"] for l in lignes]
    assert all(l["proposal_id"] != "11111111-1111-4111-8111-000000000007" for l in lignes)
    assert all("variante dimensionnee" not in json.dumps(l, ensure_ascii=False) for l in lignes)
    assert "ChangeProposal 6 entite(s) vivante(s)" in rapport and "Vote 25 entite(s) vivante(s)" in rapport, rapport
    assert "valeurs vues : ChangeProposal 6 entite(s) ; Vote 25 entite(s)" in rapport, rapport
    assert "pr-open=1" in rapport and "closed=1" in rapport and "(absent)=1" in rapport, rapport
    assert ("hors echelle=1, sans valeur=0, sans votant=1, orphelin=2, sans lien=1, vote inconnu=1 ; "
            "graphies rapprochees=0, multi-cibles=0") in rapport, rapport
    assert "contradictoire=1" in rapport and "pour=15, contre=1" in rapport, rapport
    # ecarts en tete du rapport (revue du 20/12 sur #2649, P2) : le jeu sain porte quatre anomalies
    # temoins, chacune nommee a sa place, puis le bilan -- une ligne absente ne se confond pas avec
    # un bloc absent
    assert rapport.splitlines()[1:6] == [
        "  ECART Vote : 1 entite(s) sans lien Proposal dans relationships.jsonl"
        " (vote enregistre sans sa relation, ou rowset relationships incomplet)",
        "  ECART relations : 2 lien(s) vers une proposition absente de values.jsonl"
        " (proposition supprimee, ou rowset values incomplet)",
        "  ECART relations : 1 lien(s) depuis un vote absent de values.jsonl"
        " (vote supprime, ou rowset values incomplet)",
        "  ECART Vote : 1 bulletin(s) sans votant (attribut Voter vide ou absent dans values.jsonl)",
        "  ecarts : 4 (un releve complet et coherent n en montre aucun)"], rapport
    # aucune identite de votant dans le fichier ni dans le rapport
    mots = {w.lower() for w in re.findall(r"[A-Za-z0-9_]+", json.dumps(lignes, ensure_ascii=False) + " " + rapport)}
    noms = {"alice", "bob", "carol", "dave", "erin", "frank", "gina", "henry", "ines", "jacques", "zoe",
            "ivan", "jules", "kim", "leo", "nina", "omar", "paul", "quinn", "rosa", "sam", "mira"}
    assert not (mots & noms), sorted(mots & noms)
    assert all("voter" not in k.lower() for l in lignes for k in l)
    # lien Vote.Proposal : parent = vote, enfant = proposition ; l'inverse ne compte rien
    rel_swapped = [dict(r, parent_entity_id=r["child_entity_id"], child_entity_id=r["parent_entity_id"])
                   for r in sets["relationships"]]
    lignes_s, _ = m.preparer_export(sets["types"], sets["attributes"], sets["values"], rel_swapped)
    assert all(l["votes"] == 0 and l["votes_against"] == 0 for l in lignes_s), [l["votes"] for l in lignes_s]


def c_echelle(m):
    assert m.VOTE_POUR == 1 and m.VOTE_CONTRE == -1
    for v in ("1", "+1", "1.0", " 1 ", 1, 1.0):
        assert m.valeur_echelle(v) == m.VOTE_POUR, v
    for v in ("-1", "-1.0", -1):
        assert m.valeur_echelle(v) == m.VOTE_CONTRE, v
    for v in ("0", "2", "abc", "", True, False, None, "nan", []):
        assert m.valeur_echelle(v) is None, v
    # revue du 20/12 sur #2649 (P3-1) : la grammaire d'un vote n'est PAS celle de float(). Formes
    # annoncees : [+-]?1 et [+-]?1.0...0, espaces de bord ASCII ignores ; tout le reste est hors echelle.
    for v in ("1.00", "+1.0", "\t1\n", "1.000"):
        assert m.valeur_echelle(v) == m.VOTE_POUR, v
    assert m.valeur_echelle("-1.000") == m.VOTE_CONTRE
    for v in ("1e0", "-1e0", "01", "-01", "+01", "1.", ".1", "0.99999999999999999", "1 ", "−1",
              "1,0", "١", "１", "١.٠"):
        assert m.valeur_echelle(v) is None, v
    # un nombre JSON est lu en decimal exact : 1e0 vaut exactement 1 ; 0.99999999999999999 n'est pas 1
    assert m.valeur_echelle(decimal.Decimal("1.0")) == m.VOTE_POUR
    assert m.valeur_echelle(decimal.Decimal("1E+0")) == m.VOTE_POUR
    assert m.valeur_echelle(decimal.Decimal("-1.00")) == m.VOTE_CONTRE
    assert m.valeur_echelle(decimal.Decimal("0.99999999999999999")) is None
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "v.jsonl")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write('{"entity_id": 9, "value": 0.99999999999999999}\n'
                     '{"entity_id": 10, "value": 1e0}\n'
                     '{"entity_id": 11, "value": 1}\n')
        rows = m.read_jsonl(p)
    assert [m.valeur_echelle(r["value"]) for r in rows] == [None, m.VOTE_POUR, m.VOTE_POUR], \
        [repr(r["value"]) for r in rows]


def c_rapport_vide(m):
    sets = jeu(m, empty=True)
    lignes, rapport = lignes_de(m, sets)
    assert lignes == [] and "0 proposition" in rapport, rapport
    assert rapport.splitlines()[1] == "  ecarts : aucun", rapport
    assert "ChangeProposal 0 entite(s) vivante(s)" in rapport and "Vote 0 entite(s) vivante(s)" in rapport, rapport
    with tempfile.TemporaryDirectory() as td:
        ecrire_sets(td, sets)
        out_path = os.path.join(td, "propositions.jsonl")
        rc, out, err = appel(m, ["export", "--dir", td, "--out", out_path])
        assert rc == 0 and os.path.isfile(out_path), (rc, err)
        assert open(out_path, "rb").read() == b"", "un fichier vide pour 0 proposition"
        assert "0 proposition" in out and "ChangeProposal 0 entite(s) vivante(s)" in out \
            and "Vote 0 entite(s) vivante(s)" in out and "lignes ecrites : 0" in out, out


def c_refus(m):
    sets = jeu(m)
    vals = sets["values"]
    vals_sans_reason = [r for r in vals
                        if not (str(r.get("entity_id")) == "1" and r.get("attribute_name") == "Reason")]
    r = refus(lambda: m.preparer_export(sets["types"], sets["attributes"], vals_sans_reason, sets["relationships"]))
    assert r is not None and r.startswith("Refusal:") and "Reason" in r, r
    vals_dup = list(vals) + [dict(vals[0], value="doublon")]
    r = refus(lambda: m.preparer_export(sets["types"], sets["attributes"], vals_dup, sets["relationships"]))
    assert r is not None and r.startswith("Refusal:") and "multiple" in r, r
    r = refus(lambda: m.preparer_export(sets["types"], sets["attributes"], [], sets["relationships"]))
    assert r is not None and r.startswith("Refusal:") and "aveugle" in r, r
    with tempfile.TemporaryDirectory() as td:
        ecrire_sets(td, sets)
        avant = open(os.path.join(td, "values.jsonl"), "rb").read()
        rc, out, err = appel(m, ["export", "--dir", td, "--out", os.path.join(td, "values.jsonl")])
        assert rc == 2 and "ecraserait" in err, (rc, err)
        assert open(os.path.join(td, "values.jsonl"), "rb").read() == avant
        dir2 = os.path.join(td, "sans-reason")
        os.makedirs(dir2)
        ecrire_sets(dir2, dict(sets, values=vals_sans_reason))
        jamais = os.path.join(td, "jamais.jsonl")
        rc, out, err = appel(m, ["export", "--dir", dir2, "--out", jamais])
        assert rc == 2 and "Reason" in err and not os.path.exists(jamais), (rc, err)
        os.unlink(os.path.join(dir2, "types.jsonl"))
        rc, out, err = appel(m, ["export", "--dir", dir2, "--out", jamais])
        assert rc == 2 and "types.jsonl" in err, (rc, err)
        # revue du 20/12 sur #2649 (P3-3) : deux refus nommes sortaient 1, sans prefixe ; ils sortent 2
        ecrire_sets(dir2, sets)
        sous_absent = os.path.join(td, "absent", "p.jsonl")
        rc, out, err = appel(m, ["export", "--dir", dir2, "--out", sous_absent])
        assert rc == 2 and err.startswith("REFUS: ") and "repertoire parent introuvable" in err, (rc, err)
        assert not os.path.exists(os.path.join(td, "absent"))
        with open(os.path.join(dir2, "values.jsonl"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write('{"entity_id": 1, "attribute_name":\n')
        try:
            rc, out, err = appel(m, ["export", "--dir", dir2, "--out", jamais])
            sortie = None
        except BaseException as exc:   # SystemExit : le mutant de ce cas sort sans passer par main()
            rc, out, err, sortie = None, "", "", type(exc).__name__
        assert rc == 2 and sortie is None and err.startswith("REFUS: ") and "JSON invalide" in err \
            and ":%d :" % (len(sets["values"]) + 1) in err, (rc, sortie, err)
        assert not os.path.exists(jamais)


def c_sortie(m):
    sets = jeu(m)
    with tempfile.TemporaryDirectory() as td:
        ecrire_sets(td, sets)
        out_path = os.path.join(td, "propositions.jsonl")
        rc, out, err = appel(m, ["export", "--dir", td, "--out", out_path])
        assert rc == 0, (rc, err)
        raw = open(out_path, "rb").read()
        assert not raw.startswith(b"\xef\xbb\xbf"), "BOM"
        assert b"\r" not in raw and raw.endswith(b"\n"), raw[:40]
        lues = [json.loads(l) for l in raw.decode("utf-8").splitlines()]
        assert len(lues) == 3 and [l["pk"] for l in lues] == ["0", "1", "2"]
        assert all(k in l for l in lues for k in ("dataset", "pk", "column", "current_value",
                                                  "proposed_value", "reason", "votes", "state"))
        assert "lignes ecrites : 3" in out and "ChangeProposal 6 entite(s) vivante(s)" in out, out
        # P24-144 : sans --out, le fichier va DANS --dir -- pas dans le repertoire courant d'ou
        # la commande est lancee (la racine du depot, par exemple)
        d2 = os.path.join(td, "jeu")
        os.makedirs(d2)
        ecrire_sets(d2, sets)
        ailleurs = os.path.join(td, "ailleurs")
        os.makedirs(ailleurs)
        attendu = os.path.join(d2, "propositions.jsonl")
        cwd = os.getcwd()
        os.chdir(ailleurs)
        try:
            rc, out, err = appel(m, ["export", "--dir", d2])
        finally:
            os.chdir(cwd)
        assert rc == 0 and os.path.isfile(attendu) and os.listdir(ailleurs) == [], (rc, out[-200:], err[:200])
        assert ("ecrit : %s (3 ligne(s))" % attendu) in out, out[-200:]


def c_ecarts(m):
    """Revue du 20/12 sur #2649 (P2) : un releve partiel exporte sans refus, mais chaque ecart entre
    ce que types.jsonl annonce et ce que les autres rowsets montrent est nomme en tete du rapport,
    avec son sens. Les chiffres attendus sont comptes sur le jeu fictif, non lus sur la sortie."""
    sets = jeu(m)

    def sans(rows, ids, champ="entity_id"):
        return [r for r in rows if str(r.get(champ)) not in ids]

    def prep(types=None, values=None, rels=None):
        return m.preparer_export(types or sets["types"], sets["attributes"],
                                 values or sets["values"], rels or sets["relationships"])

    # 1. values.jsonl sans trois bulletins de P1 (carol, dave, erin) : votes tombe de 5 a 2
    lignes, rapport = prep(values=sans(sets["values"], {"103", "104", "105"}))
    assert lignes[0]["votes"] == 2, lignes[0]["votes"]
    assert ("  ECART Vote : 22 entite(s) vue(s) dans values.jsonl pour 25 vivante(s) selon types.jsonl"
            " -- 3 non vue(s)") in rapport, rapport
    # 2. relationships.jsonl sans trois liens (bob, carol, dave) : meme chute ; l'ecart porte sur les liens
    lignes, rapport = prep(rels=sans(sets["relationships"], {"102", "103", "104"}, "parent_entity_id"))
    assert lignes[0]["votes"] == 2 and "sans lien=4" in rapport, (lignes[0]["votes"], rapport)
    assert "  ECART Vote : 4 entite(s) sans lien Proposal dans relationships.jsonl" in rapport, rapport
    # 3. values.jsonl sans les deux premieres propositions : elles quittent l'export -- une proposition
    #    au-dessus du seuil disparait, sans refus ; l'ecart est nomme deux fois
    lignes, rapport = prep(values=sans(sets["values"], {"1", "2"}))
    assert [l["pk"] for l in lignes] == ["2"], [l.get("pk") for l in lignes]
    assert ("  ECART ChangeProposal : 4 entite(s) vue(s) dans values.jsonl pour 6 vivante(s) selon types.jsonl"
            " -- 2 non vue(s)") in rapport, rapport
    assert "  ECART relations : 18 lien(s) vers une proposition absente de values.jsonl" in rapport, rapport
    # 4. le bulletin « contre » d'un votant contradictoire perd son Voter : le votant compte « pour » (6) ;
    #    les comptes d'entites ne bougent pas -- seul l'ecart « sans votant » le dit
    valeurs = [r for r in sets["values"]
               if not (str(r.get("entity_id")) == "111" and r.get("attribute_name") == m.CHAMP_VOTANT)]
    lignes, rapport = prep(values=valeurs)
    assert lignes[0]["votes"] == 6 and "sans votant=2" in rapport, (lignes[0]["votes"], rapport)
    assert "  ECART Vote : 2 bulletin(s) sans votant" in rapport, rapport
    # 5. types.jsonl qui annonce moins que values.jsonl ne montre (releve types plus vieux) : l'autre sens
    types = [dict(t, entities=24) if t.get("static_name") == m.TYPE_VOTE else t for t in sets["types"]]
    _lignes, rapport = prep(types=types)
    assert ("  ECART Vote : 25 entite(s) vue(s) dans values.jsonl pour 24 vivante(s) selon types.jsonl"
            " -- 1 de trop") in rapport, rapport
    # par la CLI : ce n'est pas un refus -- sortie 0, le fichier est ecrit, l'ecart est en tete
    with tempfile.TemporaryDirectory() as td:
        ecrire_sets(td, dict(sets, values=sans(sets["values"], {"103", "104", "105"})))
        rc, out, err = appel(m, ["export", "--dir", td, "--out", os.path.join(td, "p.jsonl")])
        assert rc == 0 and out.splitlines()[1].startswith("  ECART Vote : 22 entite(s) vue(s)") \
            and "lignes ecrites : 3" in out, (rc, out, err)


def c_votant(m):
    """Revue du 20/12 sur #2649 (P3-2) : « un votant ne compte qu'une fois » se lit sur une clef normalisee
    (NFC, casse, blancs). Deux graphies d'un meme nom font un votant, et le rapport compte les graphies
    rapprochees ; un bulletin lie a plusieurs propositions compte pour chacune, et le rapport le
    compte. Les homoglyphes ne sont pas rapproches : limite nommee ici et dans la fiche."""
    clef = m.clef_votant
    assert clef("Alice") == clef(" ALICE ") == clef("alice"), (clef("Alice"), clef(" ALICE "))
    assert clef("Alice  Smith") == clef("alice\tsmith"), (clef("Alice  Smith"), clef("alice\tsmith"))
    assert clef("Élise") == clef("Élise"), "NFC et NFD d'un meme nom"
    assert clef(None) == "" and clef("   ") == "" and clef(42) == "42"
    assert clef("Alice") != clef("Alicе") and clef("Alice") != clef("Alic​e"), \
        "homoglyphes : la limite est nommee, elle n est pas franchie"
    # cinq bulletins, cinq graphies d'un seul nom : un votant ; P3 passe de 5 a 1
    sets = jeu(m)
    ids = sorted({"120", "121", "122", "123", "124"})
    graphies = ["Élise", "Élise", "ÉLISE", " élise ", "élise "]
    valeurs = [dict(r, value=graphies[ids.index(str(r.get("entity_id")))])
               if (str(r.get("entity_id")) in ids and r.get("attribute_name") == m.CHAMP_VOTANT) else r
               for r in sets["values"]]
    lignes, rapport = lignes_de(m, dict(sets, values=valeurs))
    assert lignes[2]["votes"] == 1, [l["votes"] for l in lignes]
    assert "graphies rapprochees=4, multi-cibles=0" in rapport, rapport
    # un bulletin lie a deux propositions compte pour chacune : P1 passe de 5 a 6, et le rapport le dit
    rel_125 = [r for r in sets["relationships"] if str(r.get("parent_entity_id")) == "125"]
    assert len(rel_125) == 1, len(rel_125)
    lignes, rapport = lignes_de(m, dict(sets, relationships=list(sets["relationships"])
                                         + [dict(rel_125[0], child_entity_id=1)]))
    assert lignes[0]["votes"] == 6 and "multi-cibles=1" in rapport, (lignes[0]["votes"], rapport)


# ------------------------------------------------------- P24-144 : le banc voit ses gardes
# Jusqu'ici le banc ne voyait pas la plupart des gardes defensives de l'outil : neutralisees, elles
# laissaient le banc vert. Chaque verification ci-dessous regarde une famille de gardes, avec les
# lignes de fixture qu'il fallait pour cela (autre application, type et attribut supprimes, nom en
# double, GUID divergent, --out relatif, entrees mal formees).

# Lignes temoins : ce que les cinq requetes doivent LAISSER DEHORS.
HORS_RELEVE = (
    # application 61 : types de memes noms, leurs attributs, entites, valeurs et relation
    "INSERT INTO TsDynDataContentType VALUES (500,'ChangeProposal','Change Proposal',61,NULL)",
    "INSERT INTO TsDynDataContentType VALUES (501,'Vote','Vote',61,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (5000,'Reason','String',0,0,500,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (5100,'Proposal','Entity',0,0,501,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (5101,'Voter','String',1,0,501,NULL)",
    "INSERT INTO TsDynDataEntity VALUES (501,'55555555-5555-4555-8555-000000000501',500,61,NULL)",
    "INSERT INTO TsDynDataEntity VALUES (502,'55555555-5555-4555-8555-000000000502',501,61,NULL)",
    "INSERT INTO TsDynDataValue VALUES (5011,501,5000,'raison d une autre application')",
    "INSERT INTO TsDynDataValue VALUES (5021,502,5101,'votant d une autre application')",
    "INSERT INTO TsDynDataRelationship VALUES (5100,502,501,0)",
    # une entite de l'application 61 qui porte le type 400 de l'application 60 (cle par identifiant)
    "INSERT INTO TsDynDataEntity VALUES (503,'55555555-5555-4555-8555-000000000503',400,61,NULL)",
    "INSERT INTO TsDynDataValue VALUES (5031,503,4006,'proposition d une autre application')",
    # une entite de l'application 60 qui porte le type 500 de l'application 61
    "INSERT INTO TsDynDataEntity VALUES (504,'55555555-5555-4555-8555-000000000504',500,60,NULL)",
    "INSERT INTO TsDynDataValue VALUES (5041,504,5000,'proposition d un type d une autre application')",
    # une valeur de l'entite 1 (ChangeProposal) portee par un attribut du type Vote
    "INSERT INTO TsDynDataValue VALUES (91,1,4101,'valeur d un attribut d un autre type')",
    # une relation du type Vote par un autre attribut que Proposal ; d'un autre type, par un attribut Proposal
    "INSERT INTO TsDynDataAttribute VALUES (4103,'Comment','Entity',9,0,401,NULL)",
    "INSERT INTO TsDynDataRelationship VALUES (4103,101,2,0)",
    "INSERT INTO TsDynDataAttribute VALUES (4202,'Proposal','Entity',9,0,402,NULL)",
    "INSERT INTO TsDynDataRelationship VALUES (4202,8,1,0)",
)

# Lignes temoins : ce qui est supprime (TransDeletedId = 5) ne compte ni ne se lit.
SUPPRIMES = (
    # types supprimes de l'application 60 : un ChangeProposal, un Vote, avec un attribut chacun
    "INSERT INTO TsDynDataContentType VALUES (410,'ChangeProposal','ChangeProposal',60,5)",
    "INSERT INTO TsDynDataContentType VALUES (411,'Vote','Vote',60,5)",
    "INSERT INTO TsDynDataAttribute VALUES (4130,'Proposal','Entity',0,0,411,NULL)",
    "INSERT INTO TsDynDataAttribute VALUES (4131,'Voter','String',1,0,411,NULL)",
    "INSERT INTO TsDynDataEntity VALUES (150,'22222222-2222-4222-8222-000000000150',411,60,NULL)",
    "INSERT INTO TsDynDataValue VALUES (1501,150,4131,'vote d un type supprime')",
    "INSERT INTO TsDynDataRelationship VALUES (4130,150,1,0)",
    # attributs supprimes sur des types vivants : Reason sur ChangeProposal ; Voter et Proposal sur Vote
    "INSERT INTO TsDynDataAttribute VALUES (4010,'Reason','String',9,0,400,5)",
    "INSERT INTO TsDynDataAttribute VALUES (4110,'Voter','String',9,0,401,5)",
    "INSERT INTO TsDynDataAttribute VALUES (4111,'Proposal','Entity',9,0,401,5)",
    "INSERT INTO TsDynDataValue VALUES (90,1,4010,'raison d un attribut supprime')",
    "INSERT INTO TsDynDataValue VALUES (9101,101,4110,'votant d un attribut supprime')",
    "INSERT INTO TsDynDataRelationship VALUES (4111,101,1,0)",
)

# Les entrees mal formees de P24-144 : (nom, forme du fichier depuis le rowset sain en octets,
# mots attendus dans le refus). Toute ligne ajoutee porte « alice » ou « bob » : le refus ne doit
# jamais les recopier.
ENTREES_MAL_FORMEES = (
    ("utf-16-le", lambda s: b"\xff\xfe" + s.replace(b"\n", b"\r\n").decode("utf-8").encode("utf-16-le"),
     ("UTF-16 LE",)),
    ("utf-16-be", lambda s: b"\xfe\xff" + s.decode("utf-8").encode("utf-16-be"), ("UTF-16 BE",)),
    ("utf-32-le", lambda s: b"\xff\xfe\x00\x00" + s.decode("utf-8").encode("utf-32-le"), ("UTF-32 LE",)),
    ("utf-16-sans-bom", lambda s: s.decode("utf-8").encode("utf-16-le"), ("attendu : UTF-8",)),
    ("octet-hors-utf8", lambda s: s + b'{"entity_id": 1, "value": "\xe9"}\n', ("octet hors UTF-8",)),
    ("ligne-liste", lambda s: s + b'["alice", "bob"]\n', ("ligne mal formee", "une liste")),
    ("ligne-null", lambda s: s + b"null\n", ("ligne mal formee", "vu null")),
    ("ligne-chaine", lambda s: s + b'"alice"\n', ("ligne mal formee", "une chaine")),
    ("ligne-nombre", lambda s: s + b"42\n", ("ligne mal formee", "un nombre")),
)

# La reference d'une comparaison de rowsets est produite par l'outil SAIN, jamais par l'outil qu'une
# verification met a l'epreuve : un mutant compare a ses propres rowsets est toujours « identique ».
_SAIN = instrument()
_REFERENCE = {}


def reference():
    """Les rowsets du jeu de base, tels que l'outil sain les emet (une copie a chaque appel)."""
    if "jeu" not in _REFERENCE:
        _db, sets, refused = _SAIN.fixture_sets()
        assert refused is None, refused
        _REFERENCE["jeu"] = sets
    return copy.deepcopy(_REFERENCE["jeu"])


def c_colonnes(m):
    """La porte des colonnes, requete par requete : une table absente est NOMMEE et la boucle passe
    a la table suivante (un refus nomme, pas une trace) ; une colonne absente est nommee ; aucune
    des quatre requetes ne s'emets sans passer la porte."""
    sets = jeu(m)
    vu = {k: set(v) for k, v in m.columns_by_table(sets["columns"]).items()}

    def refuse(nom, cols):
        return refus(lambda: m.emit(nom, cols, "sqlite", sets["types"], sets["attributes"]))

    assert len(m.emit(["types", "attributes", "values", "relationships"], vu, "sqlite",
                      sets["types"], sets["attributes"])) == 4, "temoin : la porte complete laisse passer"
    # 1. table absente : nommee -- et la deuxieme aussi (la boucle n'a pas plante sur la premiere)
    sans_rel = dict(vu)
    del sans_rel["TsDynDataRelationship"]
    r = refuse(["relationships"], sans_rel)
    assert r is not None and r.startswith("Refusal:") and "TsDynDataRelationship (table absente)" in r, r
    sans_deux = dict(vu)
    del sans_deux["TsDynDataEntity"]
    del sans_deux["TsDynDataContentType"]
    r = refuse(["types"], sans_deux)
    assert r is not None and r.startswith("Refusal:") and "TsDynDataContentType (table absente)" in r \
        and "TsDynDataEntity (table absente)" in r, r
    # 2. colonne absente, une par requete : nommee table.colonne
    for nom, table, colonne in (("types", "TsDynDataEntity", "AppId"),
                                ("attributes", "TsDynDataAttribute", "Type"),
                                ("values", "TsDynDataValue", "ValueId"),
                                ("relationships", "TsDynDataRelationship", "ChildEntityId")):
        cols = dict(vu)
        cols[table] = cols[table] - {colonne}
        r = refuse([nom], cols)
        assert r is not None and r.startswith("Refusal:") and "%s.%s" % (table, colonne) in r, (nom, r)


def c_filtres_sql(m):
    """Ce que les requetes LAISSENT DEHORS : l'autre application (types, attributs, entites,
    valeurs, relations), les types poses seuls, l'attribut du type de l'entite, la seule relation
    Vote.Proposal. Le jeu fictif est complete d'une ligne temoin par filtre ; sur l'outil sain,
    chaque rowset est celui de la REFERENCE (l'outil sain sur le jeu de base), plus ce que les
    temoins de l'application 60 ajoutent legitimement (deux attributs). Un filtre qui lache laisse
    entrer sa ligne temoin."""
    ref = reference()
    temoin = lignes_de(_SAIN, ref)
    _db, sets_h, refuse = m.fixture_sets(list(_SAIN.fixture_data()) + list(HORS_RELEVE))
    assert refuse is None, "temoin rouge : %s" % refuse
    temoins = {4103, 4202}
    assert sets_h["types"] == ref["types"], [r for r in sets_h["types"] if r not in ref["types"]]
    assert [r for r in sets_h["attributes"] if r["attribute_id"] not in temoins] == ref["attributes"], \
        [r for r in sets_h["attributes"] if r["attribute_id"] not in temoins and r not in ref["attributes"]]
    assert {r["attribute_id"] for r in sets_h["attributes"]} \
        == {r["attribute_id"] for r in ref["attributes"]} | temoins, "les temoins de l'autre application sont emis"
    assert sets_h["values"] == ref["values"], [r for r in sets_h["values"] if r not in ref["values"]]
    assert sets_h["relationships"] == ref["relationships"], \
        [r for r in sets_h["relationships"] if r not in ref["relationships"]]
    assert lignes_de(m, sets_h) == temoin


def c_supprimes(m):
    """Un type, un attribut ou une entite supprime(e) ne compte pas : ni dans les attributs emis
    (type supprime), ni dans les valeurs (entite, type ou attribut supprime), ni dans les relations
    (type ou attribut supprime). Les types et attributs supprimes sont LISTES avec leur deleted_id
    (la lecture Python les ecarte) : les lignes temoins le montrent. Le jeu de base porte deja une
    entite supprimee : les vivants sont ceux de la REFERENCE."""
    ref = reference()
    temoin = lignes_de(_SAIN, ref)
    _db, sets_s, refuse = m.fixture_sets(list(_SAIN.fixture_data()) + list(SUPPRIMES))
    assert refuse is None, "temoin rouge : %s" % refuse
    assert {(r["type_id"], r["deleted_id"]) for r in sets_s["types"] if r["deleted_id"]} == {(410, 5), (411, 5)}, \
        sets_s["types"]
    assert [r for r in sets_s["types"] if not r["deleted_id"]] == ref["types"], sets_s["types"]
    assert {(r["attribute_id"], r["deleted_id"]) for r in sets_s["attributes"] if r["deleted_id"]} \
        == {(4010, 5), (4110, 5), (4111, 5)}, sets_s["attributes"]
    assert [r for r in sets_s["attributes"] if not r["deleted_id"]] == ref["attributes"], \
        [r for r in sets_s["attributes"] if not r["deleted_id"] and r not in ref["attributes"]]
    assert sets_s["values"] == ref["values"], [r for r in sets_s["values"] if r not in ref["values"]]
    assert sets_s["relationships"] == ref["relationships"], \
        [r for r in sets_s["relationships"] if r not in ref["relationships"]]
    assert lignes_de(m, sets_s) == temoin


def c_types(m):
    """Gardes Python sur les rowset types et attributes : un type supprime de meme nom ne rend pas
    la pose ambigue ; deux types vivants de meme nom refusent ; un type pose absent est NOMME par
    les deux lectures ; la garde des champs sans ses deux arguments est un refus nomme ; un champ
    exige se lit sur SON type ; tolerance ecrite -- un champ exige au type d'attribut NULL (vu
    None) n'est pas tenu pour porte par un autre type d'attribut."""
    sets = jeu(m)
    types, attrs = sets["types"], sets["attributes"]

    def type_ligne(statique):
        return next(r for r in types if r["static_name"] == statique)

    def refus_champs(t, a):
        r = refus(lambda: m.garde_champs(t, a))
        return r if r is None else r.split(": ", 1)[1]

    # 1. un type supprime de meme nom : la pose n'est pas ambigue
    assert refus_champs(types + [dict(type_ligne(m.TYPE_PROPOSITION), type_id=410, deleted_id=5)], attrs) is None
    # 2. deux types VIVANTS de meme nom : refus qui nomme le type et dit l'ambiguite
    r = refus_champs(types + [dict(type_ligne(m.TYPE_VOTE), type_id=499)], attrs)
    assert r is not None and m.TYPE_VOTE in r and "ambigu" in r, r
    # 3. type pose absent : les deux lectures le nomment
    sans_vote = [t for t in types if t["static_name"] != m.TYPE_VOTE]
    r = refus_champs(sans_vote, attrs)
    assert r is not None and r.startswith("type pose absent du releve : %s" % m.TYPE_VOTE), r
    r = refus(lambda: m.compter_entites(sans_vote))
    assert r is not None and r.startswith("Refusal: type pose absent du releve : %s" % m.TYPE_VOTE), r
    # 4. la garde des champs sans ses deux arguments : refus nomme, pas une trace
    r = refus(lambda: m.garde_champs(None, None))
    assert r is not None and r.startswith("Refusal:") and "types-json" in r and "attributes-json" in r, r
    # 5. un champ exige se lit sur SON type : un Reason porte par News ne masque pas son absence
    reason = next(a for a in attrs if a["attribute_name"] == "Reason")
    attrs_autre = [a for a in attrs if a["attribute_name"] != "Reason"] \
        + [dict(reason, type_id=402, attribute_id=4202)]
    r = refus_champs(types, attrs_autre)
    assert r is not None and r.startswith("champ(s) exige(s) absent(s) du type pose %s : Reason"
                                          % m.TYPE_PROPOSITION), r
    # 6. tolerance ecrite : un champ exige au type d'attribut NULL n'est pas « porte par un autre type »
    proposal = next(a for a in attrs if a["attribute_name"] == m.RELATION_PROPOSAL)
    assert refus_champs(types, [dict(a, attribute_type=None) if a is proposal else a for a in attrs]) is None


def c_emission(m):
    """Un seul point d'emission, les deux gardes : une requete qui ne passerait pas la garde des
    instructions ne sort pas, meme par emit() ; une requete inconnue est un refus qui la nomme ;
    la CLI nomme les requetes qui demandent types et attributes ; un dialecte hors liste est
    refuse par argparse avant toute lecture."""
    sets = jeu(m)
    vu = m.columns_by_table(sets["columns"])
    r = refus(lambda: m.emit(["colonnes"], vu, "sqlite"))
    assert r is not None and r.startswith("Refusal: requete inconnue: colonnes"), r
    with tempfile.TemporaryDirectory() as td:
        ecrire_sets(td, sets)
        rc, out, err = appel(m, ["sql", "--only", "values", "--columns-json", os.path.join(td, "columns.jsonl")])
        assert rc == 2 and out == "" \
            and err.startswith("REFUS: les requetes values et relationships demandent --types-json"), (rc, out, err)
        # un dialecte hors liste : argparse le refuse avant toute lecture -- usage sur stderr, rien
        # sur stdout, sortie 2. Le temoin ne lit que le squelette du refus : l argument, la valeur
        # refusee, la mention des choix, les deux dialectes proposes dans l ordre -- mesure sur
        # 3.12.3, 3.13.16 et 3.14.4. Les guillemets des choix ne sont pas exiges : CPython 3.14.4 ne
        # les ecrit pas (mesure ; gh-117766, puis gh-130750, restaure le 4 mai 2026), 3.12.3 et
        # 3.13.16 les ecrivent (mesure) -- les exiger rougit le temoin sur l outil sain, au runner
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = m.main(["sql", "--dialect", "oracle"])
            except SystemExit as exc:
                code = exc.code
        assert code == 2 and out.getvalue() == "", (code, out.getvalue()[:200])
        assert re.search(r"argument --dialect: invalid choice: 'oracle' \(choose from '?tsql'?, '?sqlite'?\)",
                         err.getvalue()), err.getvalue()[:300]
    # le piege : la requete relationships devient deux instructions ; emit() la refuse. La fonction
    # remplacee est remise en place : la verification laisse le module tel qu elle l a trouve
    # (main() le controle) -- un module piege laisse en place fait rougir toute verification jouee
    # apres, sur le meme module
    saine = m.query_relationships
    m.query_relationships = lambda: "SELECT 1; UPDATE TsDynDataValue SET Value = NULL"
    try:
        r = refus(lambda: m.emit(["relationships"], vu, "sqlite", sets["types"], sets["attributes"]))
    finally:
        m.query_relationships = saine
    assert r is not None and r.startswith("Refusal:") and "garde des instructions" in r \
        and "relationships" in r, r


def c_entrees(m):
    """Une entree mal formee est un REFUS nomme (sortie 2), jamais une trace Python -- par forme,
    par fichier lu et par sous-commande. Le refus dit la nature de l'entree (encodage, octet, nature
    de la ligne) et ne recopie jamais son contenu ; rien n'est ecrit. Ce qui n'est PAS mal forme se
    lit : un BOM UTF-8, des lignes vides."""
    attendu = m.ATTENDU_UTF8
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "v.jsonl")
        with open(p, "wb") as fh:
            fh.write(b"\xef\xbb\xbf" + b'{"a": "1"}\n' + b"\n" + b"  \r\n" + b'{"a": "2"}\n\n')
        try:
            lus = m.read_jsonl(p)
        except BaseException as exc:   # un fichier sain que l outil refuse : le refus n est jamais une lecture
            lus = "%s: %s" % (type(exc).__name__, exc)
    assert lus == [{"a": "1"}, {"a": "2"}], lus
    sets = jeu(m)
    formes = [(nom, forme, tuple(attendu if mot == "attendu : UTF-8" else mot for mot in mots))
              for nom, forme, mots in ENTREES_MAL_FORMEES]
    # (sous-commande, fichier qu'elle lit) : export lit quatre rowsets, sql en lit trois
    lus = [("export", f) for f in m.ENTREES_EXPORT] + [("sql", f) for f in ("columns", "types", "attributes")]
    with tempfile.TemporaryDirectory() as td:
        for nom, forme, mots in formes:
            d = os.path.join(td, nom)
            os.makedirs(d)
            ecrire_sets(d, sets)
            for commande, fichier in lus:
                p = os.path.join(d, fichier + ".jsonl")
                with open(p, "rb") as fh:
                    sain = fh.read()
                with open(p, "wb") as fh:
                    fh.write(forme(sain))
                if commande == "export":
                    argv = ["export", "--dir", d, "--out", os.path.join(d, "p.jsonl")]
                else:
                    argv = ["sql", "--columns-json", os.path.join(d, "columns.jsonl"),
                            "--types-json", os.path.join(d, "types.jsonl"),
                            "--attributes-json", os.path.join(d, "attributes.jsonl")]
                try:
                    rc, out, err = appel(m, argv)
                except (Exception, SystemExit) as exc:
                    # ni refus nomme ni sortie 2 : l exception que main() laisse sortir (la trace Python)
                    rc, err = None, "%s: %s" % (type(exc).__name__, exc)
                assert rc == 2 and err.startswith("REFUS: "), \
                    (nom, fichier, commande, rc, out[:160], err[:240])
                assert "alice" not in err and "bob" not in err, (nom, fichier, commande, err[:240])
                assert all(mot in err for mot in mots), (nom, fichier, commande, mots, err[:240])
                assert not os.path.exists(os.path.join(d, "p.jsonl")), (nom, fichier, commande)
                with open(p, "wb") as fh:
                    fh.write(sain)


def c_sans_valeur(m):
    """Un bulletin sans valeur de vote (ligne Value absente, nulle ou blanche) est un ecart nomme,
    comme un bulletin sans votant : il ne compte ni pour ni contre, et il ne se confond ni avec
    « hors echelle » (une valeur LUE, hors de l'echelle) ni avec « sans votant »."""
    sets = jeu(m)
    valeur = m.CHAMP_VALEUR_VOTE

    def ligne(entite, champ):
        return next(r for r in sets["values"]
                    if str(r.get("entity_id")) == entite and r.get("attribute_name") == champ)

    def avec(rows, cibles, nouvelle):
        cibles = {id(r) for r in cibles}
        return [dict(r, value=nouvelle) if id(r) in cibles else r for r in rows]

    def sans(cible):
        return [r for r in sets["values"] if r is not cible]

    # 1. la ligne Value de bob (102 -> P1) manque : ecart nomme en tete, P1 passe de 5 a 4,
    #    et « hors echelle » reste a 1 (gina, valeur 0)
    lignes, rapport = lignes_de(m, dict(sets, values=sans(ligne("102", valeur))))
    assert "hors echelle=1, sans valeur=1, sans votant=1, orphelin=2" in rapport, rapport
    assert rapport.splitlines()[5] == "  ECART Vote : 1 bulletin(s) sans valeur (attribut Value vide ou absent" \
        " dans values.jsonl)", rapport
    assert "  ecarts : 5 (" in rapport and lignes[0]["votes"] == 4, (lignes[0]["votes"], rapport)
    # 2. une valeur NULLE, puis une valeur BLANCHE : meme ecart, meme compte (1)
    for nouvelle in (None, " "):
        _l, rapport = lignes_de(m, dict(sets, values=avec(sets["values"], (ligne("115", valeur),), nouvelle)))
        assert "hors echelle=1, sans valeur=1, sans votant=1" in rapport \
            and "  ECART Vote : 1 bulletin(s) sans valeur" in rapport, (repr(nouvelle), rapport)
    # 3. temoin : un bulletin sans votant NI valeur reste « sans votant » (un bulletin, un ecart)
    _l, rapport = lignes_de(m, dict(sets, values=sans(ligne("109", valeur))))
    assert "sans valeur=0, sans votant=1" in rapport and "  ecarts : 4 (" in rapport, rapport


def c_garde_export(m):
    """Gardes Python de l'export sur des rowset donnes a la main (un dossier peut etre compose
    autrement que par `sql`) : une ligne d'un type hors releve est ignoree ; deux EntityGuid pour une
    entite refusent, une ligne sans GUID apres une ligne qui le porte ne refuse pas, une premiere
    ligne sans GUID est completee ; une relation d'un autre attribut, d'un autre type ou incomplete
    est ignoree ; le rapport dit les votes et les liens lus ; un GUID blanc ne porte pas de
    proposal_id ; et l'export JOUE la garde des champs."""
    sets = jeu(m)
    temoin = lignes_de(m, sets)

    def ligne(entite, champ):
        return next(r for r in sets["values"]
                    if str(r.get("entity_id")) == entite and r.get("attribute_name") == champ)

    def valeurs(cibles, **changements):
        cibles = {id(r) for r in cibles}
        return [dict(r, **changements) if id(r) in cibles else r for r in sets["values"]]

    # 1. une ligne d'un type hors releve est ignoree (ni lue, ni un plantage)
    hors = dict(ligne("1", "Reason"), type_static_name="News", entity_id=8,
                attribute_name="Title", value="Une actualite")
    avec_hors = dict(sets, values=list(sets["values"]) + [hors])
    assert refus(lambda: lignes_de(m, avec_hors)) is None, "une ligne hors releve fait echouer l export"
    assert lignes_de(m, avec_hors) == temoin
    # 2. deux EntityGuid pour une meme entite : refus qui la nomme
    r = refus(lambda: lignes_de(m, dict(sets, values=valeurs((ligne("1", "State"),),
                                                             entity_guid="99999999-9999-4999-8999-000000000001"))))
    assert r is not None and r.startswith("Refusal:") and "deux EntityGuid" in r and "entite 1 (" in r, r
    # 3. une ligne sans GUID apres une ligne qui le porte : rien ; la PREMIERE ligne sans GUID : il est complete
    sans_apres = dict(sets, values=valeurs((ligne("2", "Reason"),), entity_guid=None))
    assert refus(lambda: lignes_de(m, sans_apres)) is None, "un GUID absent apres un GUID lu est pris pour un conflit"
    assert lignes_de(m, sans_apres) == temoin
    premiere = next(r for r in sets["values"] if str(r.get("entity_id")) == "1")
    assert lignes_de(m, dict(sets, values=valeurs((premiere,), entity_guid=None)))[0] == temoin[0]
    # 4. relations : un autre attribut, un autre type, une ligne incomplete -- ignorees
    autre_attribut = dict(sets["relationships"][0], type_static_name=m.TYPE_VOTE, attribute_name="Category",
                          parent_entity_id=8, child_entity_id=1)
    autre_type = dict(sets["relationships"][0], type_static_name="News", attribute_name=m.RELATION_PROPOSAL,
                      parent_entity_id=8, child_entity_id=1)
    incomplete = [dict(sets["relationships"][0], child_entity_id=None),
                  dict(sets["relationships"][0], parent_entity_id=None)]
    assert lignes_de(m, dict(sets, relationships=list(sets["relationships"])
                             + [autre_attribut, autre_type] + incomplete)) == temoin
    # 5. le rapport dit les votes et les liens lus : 25 bulletins, 24 liens (le bulletin 112 n'en a pas)
    assert "  votes : 25 entite(s) ; 24 lien(s) lu(s) ; " in temoin[1], temoin[1]
    # 6. une proposition au GUID blanc ne porte pas de proposal_id (une trace vide tromperait P24-78) ;
    #    les deux autres gardent le leur
    lignes, _r = lignes_de(m, dict(sets, values=valeurs([r for r in sets["values"] if str(r.get("entity_id")) == "2"],
                                                        entity_guid="  ")))
    assert [l["pk"] for l in lignes if "proposal_id" not in l] == ["1"], \
        [(l["pk"], l.get("proposal_id")) for l in lignes]
    assert [l["proposal_id"] for l in lignes if l["pk"] != "1"] \
        == ["11111111-1111-4111-8111-000000000001", "11111111-1111-4111-8111-000000000003"], lignes
    # 7. l'export joue la garde des champs : un type pose sans un champ exige est refuse, meme quand
    #    aucune proposition exportee ne le porte (toutes fermees)
    attrs = [a for a in sets["attributes"] if a.get("attribute_name") != "Reason"]
    fermes = valeurs([r for r in sets["values"] if r.get("attribute_name") == "State"], value="closed")
    r = refus(lambda: m.preparer_export(sets["types"], attrs, fermes, sets["relationships"]))
    assert r is not None and r.startswith("Refusal: champ(s) exige(s) absent(s) du type pose %s : Reason"
                                          % m.TYPE_PROPOSITION), r


def c_dossier(m):
    """Gardes de `export --dir` : dossier introuvable ; une sortie qui vise une entree par un chemin
    RELATIF, ou ecrit « sous/.. » (le resolve() des deux cotes) ; temoin : un --out relatif qui n'est
    pas une entree s'ecrit, lu depuis le repertoire courant ; une entree introuvable et une sortie
    qui est un repertoire sortent 1 sans trace Python."""
    sets = jeu(m)
    with tempfile.TemporaryDirectory() as td:
        rc, out, err = appel(m, ["export", "--dir", os.path.join(td, "absent"), "--out", os.path.join(td, "p.jsonl")])
        assert rc == 2 and err.startswith("REFUS: repertoire introuvable"), (rc, err)
        assert not os.path.exists(os.path.join(td, "p.jsonl"))
        d = os.path.join(td, "jeu")
        os.makedirs(d)
        ecrire_sets(d, sets)
        os.makedirs(os.path.join(d, "sous"))
        with open(os.path.join(d, "values.jsonl"), "rb") as fh:
            avant = fh.read()
        # 2. --out relatif, la commande lancee DEPUIS le dossier des rowsets : il vise l'entree values.jsonl
        cwd = os.getcwd()
        os.chdir(d)
        try:
            rc, out, err = appel(m, ["export", "--dir", d, "--out", "values.jsonl"])
            # 4. temoin : un --out relatif qui n'est pas une entree s'ecrit, depuis le repertoire courant
            rc_t, out_t, err_t = appel(m, ["export", "--dir", d, "--out", "p.jsonl"])
        finally:
            os.chdir(cwd)
        assert rc == 2 and "ecraserait" in err, (rc, err)
        with open(os.path.join(d, "values.jsonl"), "rb") as fh:
            assert fh.read() == avant, "l'entree values.jsonl a ete ecrasee"
        assert rc_t == 0 and os.path.isfile(os.path.join(d, "p.jsonl")), (rc_t, err_t)
        # 3. --dir ecrit « jeu/sous/.. » et --out absolu : le meme fichier, deux ecritures
        rc, out, err = appel(m, ["export", "--dir", os.path.join(d, "sous", ".."),
                                 "--out", os.path.join(d, "values.jsonl")])
        assert rc == 2 and "ecraserait" in err, (rc, err)
        with open(os.path.join(d, "values.jsonl"), "rb") as fh:
            assert fh.read() == avant, "l'entree values.jsonl a ete ecrasee"
        # 5. une sortie qui est un repertoire : code 1, message nomme. Sans la garde, main() laisse
        #    sortir l OSError -- la trace Python, sans prefixe
        try:
            rc, out, err = appel(m, ["export", "--dir", d, "--out", os.path.join(d, "sous")])
        except OSError as exc:
            rc, err = None, "sortie de main() : %s: %s" % (type(exc).__name__, exc)
        assert rc == 1 and err.startswith("ERREUR : "), (rc, err)
        # 6. sql : une entree introuvable : code 1, message nomme, sans trace
        try:
            rc, out, err = appel(m, ["sql", "--columns-json", os.path.join(td, "rien.jsonl")])
        except OSError as exc:
            rc, err = None, "sortie de main() : %s: %s" % (type(exc).__name__, exc)
        assert rc == 1 and err.startswith("ERREUR entree : "), (rc, err)


# ------------------------------------------------------------------------ mutants
mutant("etats-pr-open-admis", 'ETATS_EXPORTES = ("open", "threshold-reached")',
       'ETATS_EXPORTES = ("open", "threshold-reached", "pr-open", "closed")')
mutant("etats-threshold-retire", 'ETATS_EXPORTES = ("open", "threshold-reached")',
       'ETATS_EXPORTES = ("open",)')
mutant("filtre-etat-off", "        if etat not in ETATS_EXPORTES:", "        if False:")
mutant("vote-pour", "VOTE_POUR = 1\n", "VOTE_POUR = 2\n")
mutant("vote-contre", "VOTE_CONTRE = -1\n", "VOTE_CONTRE = 0\n")
mutant("echelle-booleen", "    if v is None or isinstance(v, bool):", "    if v is None:")
mutant("votant-distinct-off",
       '            urnes[pid][votant].add("pour" if sens == VOTE_POUR else "contre")',
       '            urnes[pid][vid].add("pour" if sens == VOTE_POUR else "contre")')
mutant("contre-compte-pour",
       '            urnes[pid][votant].add("pour" if sens == VOTE_POUR else "contre")',
       '            urnes[pid][votant].add("pour")')
mutant("contradictoire-compte", "            if len(sens) > 1:", "            if len(sens) > 99:")
mutant("hors-echelle-compte", "            if sens is None:", "            if sens is None and False:")
mutant("sans-votant-compte", "            if not votant:", "            if not votant and False:")
mutant("orphelin-compte", "            if pid not in props:", "            if pid not in props and False:")
mutant("lien-inverse",
       '        parent = ident(r.get("parent_entity_id"))\n        child = ident(r.get("child_entity_id"))',
       '        parent = ident(r.get("child_entity_id"))\n        child = ident(r.get("parent_entity_id"))')
mutant("champs-inverses",
       '    ("CurrentValue", "current_value"),\n    ("ProposedValue", "proposed_value"),',
       '    ("CurrentValue", "proposed_value"),\n    ("ProposedValue", "current_value"),')
mutant("trace-off", '        ligne["proposal_id"] = str(guid)', '        ligne["proposal_id"] = "?"')
mutant("against-off", '        ligne["votes_against"] = len(compte["contre"])',
       '        ligne["votes_against"] = 0')
mutant("fuite-votants", '        ligne["votes_against"] = len(compte["contre"])',
       '        ligne["votes_against"] = len(compte["contre"])\n        ligne["voters"] = sorted(compte["pour"])')
mutant("compteur-stocke", '        ligne["votes"] = len(compte["pour"])',
       '        ligne["votes"] = int(attrs.get("Votes") or len(compte["pour"]))')
mutant("author-forcent", "        if auteur is not None and str(auteur).strip():", "        if True:")
mutant("dimension-off",
       r"  AND NOT EXISTS (SELECT 1 FROM TsDynDataValueDimension vd WHERE vd.ValueId = v.ValueId)\n",
       "")
mutant("supprime-off", "AND e.TransDeletedId IS NULL AND t.TransDeletedId IS NULL",
       "AND t.TransDeletedId IS NULL")
mutant("rapport-0-proposition", 'lignes_r.append("  propositions : 0 proposition")',
       'lignes_r.append("  propositions : aucune")')
mutant("rapport-entites", '"%s %d entite(s) vivante(s)" % (t, compte[t]) for t in TYPES_RELEVES))',
       '"%s %d entite(s) vivante(s)" % (t, 0) for t in TYPES_RELEVES))')
mutant("ecrit-ligne-vide", "        for ligne in lignes:", "        for ligne in lignes or [{}]:")
mutant("champ-manquant-off",
       "        manquants = [champ for champ, _cle in CORRESPONDANCE if attrs.get(champ) is None]\n"
       "        if manquants:\n"
       '            raise Refusal("champ(s) exige(s) manquant(s) sur la proposition %s (etat %s) : %s"',
       "        manquants = [champ for champ, _cle in CORRESPONDANCE if attrs.get(champ) is None]\n"
       "        if False:\n"
       '            raise Refusal("champ(s) exige(s) manquant(s) sur la proposition %s (etat %s) : %s"')
mutant("champ-multiple-off",
       '        if attr in ent["attrs"]:\n'
       '            raise Refusal("valeur multiple pour l\'attribut %s de l\'entite %s (%s)"',
       '        if False:\n'
       '            raise Refusal("valeur multiple pour l\'attribut %s de l\'entite %s (%s)"')
mutant("aveugle-off", "        if compte[t] > 0 and vues[t] == 0:", "        if False:")
mutant("out-ecrase-off", '        if (d / ("%s.jsonl" % name)).resolve() == cible:', "        if False:")
mutant("garde-instructions-off",
       "    problem = lecteur().single_statement_problem(sql)\n    if problem:\n"
       '        raise Refusal("requete «%s» refusee par la garde des instructions : %s" % (name, problem))',
       "    problem = lecteur().single_statement_problem(sql)\n    if False:\n"
       '        raise Refusal("requete «%s» refusee par la garde des instructions : %s" % (name, problem))')
mutant("gate-colonnes-off", "    if missing:", "    if missing and False:")
mutant("gate-champs-off",
       "        if manquants:\n"
       '            raise Refusal("champ(s) exige(s) absent(s) du type pose %s : %s"',
       "        if False:\n"
       '            raise Refusal("champ(s) exige(s) absent(s) du type pose %s : %s"')
mutant("gate-champs-type-off", "        if mauvais:", "        if mauvais and False:")
mutant("gate-champs-supprime", '== cible and not r.get("deleted_id")', "== cible and True")
mutant("type-absent-off",
       '        if t is None:\n            raise Refusal("type pose absent du releve : %s (champs exiges : %s)"',
       '        if False:\n            raise Refusal("type pose absent du releve : %s (champs exiges : %s)"')
mutant("out-crlf", 'with open(out, "w", encoding="utf-8", newline="\\n") as fh:',
       'with open(out, "w", encoding="utf-8", newline="\\r\\n") as fh:')
mutant("out-bom", 'with open(out, "w", encoding="utf-8", newline="\\n") as fh:',
       'with open(out, "w", encoding="utf-8-sig", newline="\\n") as fh:')
mutant("fichier-manquant-off", "        if not p.is_file():", "        if False:")
# --- revue NanoClaw du 20/12 sur #2649 : ecarts en tete du rapport (P2)
mutant("ecart-type-off", "        if vues[t] != compte[t]:", "        if False:")
mutant("ecart-type-un-sens", "        if vues[t] != compte[t]:", "        if vues[t] < compte[t]:")
mutant("ecart-sans-lien-off", '    if stats_votes["sans_lien"]:', "    if False:")
mutant("ecart-orphelin-off", '    if stats_votes["orphelins"]:', "    if False:")
mutant("ecart-vote-inconnu-off", '    if stats_votes["vote_inconnu"]:', "    if False:")
mutant("ecart-sans-votant-off", '    if stats_votes["sans_votant"]:', "    if False:")
mutant("ecart-lignes-off",
       '    for e in ecarts:\n        lignes_r.append("  " + e)',
       '    for e in []:\n        lignes_r.append("  " + e)')
mutant("ecart-bilan-off",
       '("aucun" if not ecarts else "%d (%s)" % (len(ecarts), ECART_AVIS))', '("aucun")')
# --- grammaire exacte du vote (P3-1)
mutant("grammaire-large", 'FORME_VOTE = re.compile(r"^[+-]?1(?:\\.0+)?$")',
       'FORME_VOTE = re.compile(r"^\\s*[+-]?(?:[0-9]+\\.?[0-9]*|\\.[0-9]+)(?:[eE][+-]?[0-9]+)?\\s*$")')
mutant("json-flottant-arrondi", "            row = json.loads(line, parse_float=decimal.Decimal)",
       "            row = json.loads(line)")
# --- clef du votant (P3-2)
mutant("normalisation-off",
       '    return " ".join(unicodedata.normalize("NFC", "" if v is None else str(v)).split()).casefold()',
       '    return "" if v is None else str(v).strip()')
mutant("graphies-off", '    stats["graphies_rapprochees"] = sum(len(g) - 1 for g in graphies.values())',
       '    stats["graphies_rapprochees"] = 0')
mutant("multi-cibles-off", "        if len(cibles) > 1:", "        if False:")
# --- refus nommes : sortie 2 (P3-3)
mutant("json-invalide-exit-1", '            raise Refusal("%s:%d : JSON invalide (%s)" % (path, n, exc))',
       '            raise SystemExit("%s:%d : JSON invalide (%s)" % (path, n, exc))')
# --- P24-144 : une ligne JSON invalide est refusee, jamais sautee
mutant("json-invalide-ignore", "        except ValueError as exc:\n            raise Refusal(",
       "        except ValueError as exc:\n            continue\n            raise Refusal(")
mutant("out-parent-off", "    if not cible.parent.is_dir():", "    if False:")

# --- P24-144 : le banc voit ses gardes. Une verification par famille, et pour chaque garde un
# mutant qui la retire (jamais qui la remplace par une autre attente).
# porte des colonnes
mutant("gate-table-absente-nommee",
       '            missing.append("%s (table absente)" % table)\n            continue\n',
       '            continue\n')
mutant("gate-table-absente-continue",
       '            missing.append("%s (table absente)" % table)\n            continue\n',
       '            missing.append("%s (table absente)" % table)\n')
mutant("gate-types-off", '            gate("types", seen)\n', '            pass\n')
mutant("gate-attributes-off", '            gate("attributes", seen)\n', '            pass\n')
mutant("gate-values-off", '            gate("values", seen)\n', '            pass\n')
mutant("gate-relationships-off", '            gate("relationships", seen)\n', '            pass\n')
# requetes : ce qu'elles doivent laisser dehors (le texte des requetes est le meme pour T-SQL et SQLite).
# Chaque remplacement garde un SQL valide ET le nombre de arguments de format : un mutant qui leverait
# TypeError a la premiere requete serait tue pour une raison qui n est pas son filtre.
mutant("sql-types-app-off", r'"WHERE ct.AppId = %d\n"', r'"WHERE (ct.AppId = %d OR 1 = 1)\n"')
mutant("sql-types-entite-autre-app-off", r'WHERE e.ContentTypeId = ct.ContentTypeId AND e.AppId = ct.AppId\n"',
       r'WHERE e.ContentTypeId = ct.ContentTypeId\n"')
mutant("sql-types-entite-supprimee-off", r'AND e.TransDeletedId IS NULL) AS entities\n"',
       r'AND 1 = 1) AS entities\n"')
mutant("sql-attributes-app-off", r'"WHERE ct.AppId = %d AND ct.TransDeletedId IS NULL\n"',
       r'"WHERE (ct.AppId = %d OR 1 = 1) AND ct.TransDeletedId IS NULL\n"')
mutant("sql-attributes-type-supprime-off", r'"WHERE ct.AppId = %d AND ct.TransDeletedId IS NULL\n"',
       r'"WHERE ct.AppId = %d\n"')
mutant("sql-attributes-attribut-du-type-off",
       r'"LEFT JOIN TsDynDataAttribute a ON a.ContentTypeId = ct.ContentTypeId\n"',
       r'"LEFT JOIN TsDynDataAttribute a ON 1 = 1\n"')
mutant("sql-values-type-autre-app-off", r't.ContentTypeId = e.ContentTypeId AND t.AppId = %d\n"',
       r't.ContentTypeId = e.ContentTypeId AND (t.AppId = %d OR 1 = 1)\n"')
mutant("sql-values-entite-autre-app-off",
       r'"WHERE e.AppId = %d AND e.TransDeletedId IS NULL AND t.TransDeletedId IS NULL\n"',
       r'"WHERE (e.AppId = %d OR 1 = 1) AND e.TransDeletedId IS NULL AND t.TransDeletedId IS NULL\n"')
mutant("sql-values-type-supprime-off", "AND e.TransDeletedId IS NULL AND t.TransDeletedId IS NULL",
       "AND e.TransDeletedId IS NULL AND 1 = 1")
mutant("sql-values-attribut-supprime-off", r'  AND a.TransDeletedId IS NULL\n"', r'  AND 1 = 1\n"')
mutant("sql-values-deux-types-off", r"  AND t.StaticName IN ('ChangeProposal', 'Vote')\n", r"  AND 1 = 1\n")
mutant("sql-values-attribut-du-type-off", r'a.AttributeId = v.AttributeId AND a.ContentTypeId = t.ContentTypeId\n"',
       r'a.AttributeId = v.AttributeId\n"')
mutant("sql-relations-type-autre-app-off", r't.ContentTypeId = a.ContentTypeId AND t.AppId = %d\n"',
       r't.ContentTypeId = a.ContentTypeId AND (t.AppId = %d OR 1 = 1)\n"')
mutant("sql-relations-supprimes-off", r'"WHERE t.TransDeletedId IS NULL AND a.TransDeletedId IS NULL\n"',
       r'"WHERE 1 = 1\n"')
mutant("sql-relations-attribut-supprime-off", r'"WHERE t.TransDeletedId IS NULL AND a.TransDeletedId IS NULL\n"',
       r'"WHERE t.TransDeletedId IS NULL\n"')
mutant("sql-relations-type-supprime-off", r'"WHERE t.TransDeletedId IS NULL AND a.TransDeletedId IS NULL\n"',
       r'"WHERE a.TransDeletedId IS NULL\n"')
mutant("sql-relations-vote-proposal-off", r"  AND t.StaticName = 'Vote' AND a.StaticName = 'Proposal'\n",
       r"  AND 1 = 1\n")
mutant("sql-relations-filtre-attribut-off", r"  AND t.StaticName = 'Vote' AND a.StaticName = 'Proposal'\n",
       r"  AND t.StaticName = 'Vote'\n")
mutant("sql-relations-filtre-type-off", r"  AND t.StaticName = 'Vote' AND a.StaticName = 'Proposal'\n",
       r"  AND a.StaticName = 'Proposal'\n")
# lecture des types et des champs
mutant("type-supprime-compte", '    return [r for r in rows if not r.get("deleted_id")]', '    return list(rows)')
mutant("type-ambigu-off", "    if len(vivants) > 1:", "    if len(vivants) > 99:")
mutant("type-absent-ligne", "    if not vivants:\n        return None\n",
       '    if not vivants:\n        return {"type_id": None}\n')
mutant("champs-sans-args-off", "    if types_rows is None or attributes_rows is None:", "    if False:")
mutant("champs-hors-type", '            if ident(r.get("type_id")) == cible and not r.get("deleted_id")\n',
       '            if not r.get("deleted_id")\n')
mutant("champs-vu-none", "            if vu is not None and vu != attendu:", "            if vu != attendu:")
mutant("compter-type-absent-off",
       '        if t is None:\n            raise Refusal("type pose absent du releve : %s" % statique)',
       '        if False:\n            raise Refusal("type pose absent du releve : %s" % statique)')
# emission et CLI
mutant("requete-inconnue-off", '            raise Refusal("requete inconnue: %s" % name)', "            pass")
mutant("emit-sans-garde-instructions", "        out.append((name, one_select(name, sql)))",
       "        out.append((name, sql))")
mutant("sql-sans-args-off",
       '            if any(n in ("values", "relationships") for n in noms) and (types_rows is None or attributes_rows is None):',
       "            if False:")
mutant("dialect-sans-choices", 'p_sql.add_argument("--dialect", choices=DIALECTES, default="tsql")',
       'p_sql.add_argument("--dialect", default="tsql")')
# entrees mal formees
mutant("bom-utf8-refuse", "    if brut.startswith(BOM_UTF8):", "    if False:")
mutant("ligne-vide-refusee", "        line = line.strip()\n        if not line:\n            continue\n",
       "        line = line.strip()\n        if False:\n            continue\n")
mutant("utf16-bom-accepte", "    for bom, nom in BOMS_MULTIOCTETS:", "    for bom, nom in ():")
mutant("octet-hors-utf8-trace",
       '        raise Refusal("%s : octet hors UTF-8 a la position %d %s" % (path, exc.start, ATTENDU_UTF8))',
       "        raise")
mutant("nul-accepte", '    if "\\x00" in texte:', "    if False:")
mutant("objet-exige-off", "        if not isinstance(row, dict):", "        if False:")
mutant("objet-exige-exit-1",
       '            raise Refusal("%s:%d : ligne mal formee : attendu un objet JSON, vu %s"',
       '            raise SystemExit("%s:%d : ligne mal formee : attendu un objet JSON, vu %s"')
mutant("objet-exige-recopie", "% (path, n, nature_json(row)))", "% (path, n, row))")
# bulletin sans valeur
mutant("sans-valeur-compte-off", '                stats["sans_valeur"] += 1\n', "                pass\n")
mutant("sans-valeur-dans-hors-echelle", "            if sens is None and sans_valeur(valeur):", "            if False:")
mutant("sans-valeur-avec-hors-echelle", "            if sens is None and sans_valeur(valeur):", "            if sens is None:")
mutant("ecart-sans-valeur-off", '    if stats_votes["sans_valeur"]:', "    if False:")
mutant("rapport-sans-valeur-off",
       '                       stats_votes["sans_valeur"], stats_votes["sans_votant"], stats_votes["orphelins"],',
       '                       0, stats_votes["sans_votant"], stats_votes["orphelins"],')
# gardes Python de l'export
mutant("valeurs-hors-type-off", '        if t not in ents:\n            continue\n',
       '        if False:\n            continue\n')
mutant("deux-guid-off", '            if g is not None and ent["guid"] is not None and g != ent["guid"]:',
       "            if False:")
mutant("guid-none-declenche", '            if g is not None and ent["guid"] is not None and g != ent["guid"]:',
       '            if ent["guid"] is not None and g != ent["guid"]:')
mutant("guid-complete-off", '            if ent["guid"] is None:\n                ent["guid"] = g\n',
       '            if False:\n                ent["guid"] = g\n')
mutant("liens-autre-attribut", '        if r.get("attribute_name") != RELATION_PROPOSAL:\n            continue\n',
       '        if False:\n            continue\n')
mutant("liens-autre-type", '        if r.get("type_static_name") not in (None, TYPE_VOTE):\n            continue\n',
       '        if False:\n            continue\n')
mutant("liens-incomplet", "        if parent is None or child is None:\n            continue\n",
       "        if False:\n            continue\n")
mutant("liens-lus-off", '            stats["liens"] += 1\n', "            pass\n")
mutant("votes-entites-off", '    stats["votes"] = len(votes)\n', '    stats["votes"] = 0\n')
mutant("guid-vide-trace", '        if guid is not None and str(guid).strip():', "        if guid is not None:")
mutant("export-garde-champs-off",
       "    \"\"\"Rend (lignes, rapport). N'ecrit rien : main() ecrit apres, et seulement si ceci reussi.\"\"\"\n"
       "    garde_champs(types_rows, attributes_rows)\n",
       "    \"\"\"Rend (lignes, rapport). N'ecrit rien : main() ecrit apres, et seulement si ceci reussi.\"\"\"\n"
       "    pass\n")
# dossier des rowsets et sortie
mutant("dossier-introuvable-off", "    if not d.is_dir():", "    if False:")
mutant("out-resolve-cible", "    cible = out.resolve()", "    cible = out")
mutant("out-resolve-entree", '        if (d / ("%s.jsonl" % name)).resolve() == cible:',
       '        if (d / ("%s.jsonl" % name)) == cible:')
mutant("sql-oserror-trace",
       '        except OSError as exc:\n            print("ERREUR entree : %s" % exc, file=sys.stderr)\n            return 1\n',
       '        except ZeroDivisionError as exc:\n            print("ERREUR entree : %s" % exc, file=sys.stderr)\n            return 1\n')
mutant("export-oserror-trace",
       '        except OSError as exc:\n            print("ERREUR : %s" % exc, file=sys.stderr)\n            return 1\n',
       '        except ZeroDivisionError as exc:\n            print("ERREUR : %s" % exc, file=sys.stderr)\n            return 1\n')
mutant("out-defaut-cwd", "    return pathlib.Path(out) if out else pathlib.Path(dossier) / NOM_SORTIE",
       "    return pathlib.Path(out) if out else pathlib.Path(NOM_SORTIE)")
# la sortie est creee (vide) avant la verification du dossier et la lecture des entrees : un refus
# (dossier introuvable, entree mal formee, sortie qui vise une entree) laisse alors un fichier
mutant("sortie-creee-avant-lecture",
       '    if not d.is_dir():\n        raise Refusal("repertoire introuvable : %s" % d)\n',
       '    open(chemin_sortie(d, out), "w").close()\n'
       '    if not d.is_dir():\n        raise Refusal("repertoire introuvable : %s" % d)\n')

LIAISON.update({
    "sql": ["garde-instructions-off", "gate-colonnes-off", "gate-champs-off", "gate-champs-type-off",
            "gate-champs-supprime", "type-absent-off"],
    "export_sain": ["etats-pr-open-admis", "etats-threshold-retire", "filtre-etat-off", "vote-pour",
                    "vote-contre", "votant-distinct-off", "contre-compte-pour", "contradictoire-compte",
                    "hors-echelle-compte", "sans-votant-compte", "orphelin-compte", "lien-inverse",
                    "champs-inverses", "trace-off", "against-off", "fuite-votants", "compteur-stocke",
                    "author-forcent", "dimension-off", "supprime-off", "rapport-entites",
                    "ecart-orphelin-off", "ecart-vote-inconnu-off", "ecart-sans-votant-off",
                    "ecart-lignes-off", "ecart-bilan-off"],
    "echelle": ["vote-pour", "vote-contre", "echelle-booleen", "grammaire-large", "json-flottant-arrondi"],
    "rapport_vide": ["rapport-0-proposition", "ecrit-ligne-vide"],
    "refus": ["champ-manquant-off", "champ-multiple-off", "aveugle-off", "out-ecrase-off",
              "fichier-manquant-off", "json-invalide-exit-1", "json-invalide-ignore", "out-parent-off"],
    "sortie": ["out-crlf", "out-bom", "out-defaut-cwd"],
    "ecarts": ["ecart-type-off", "ecart-type-un-sens", "ecart-sans-lien-off"],
    "votant": ["normalisation-off", "graphies-off", "multi-cibles-off"],
    # --- P24-144
    "colonnes": ["gate-table-absente-nommee", "gate-table-absente-continue", "gate-types-off",
                 "gate-attributes-off", "gate-values-off", "gate-relationships-off"],
    "filtres_sql": ["sql-types-app-off", "sql-types-entite-autre-app-off", "sql-attributes-app-off",
                    "sql-attributes-attribut-du-type-off", "sql-values-type-autre-app-off",
                    "sql-values-entite-autre-app-off", "sql-values-deux-types-off",
                    "sql-values-attribut-du-type-off", "sql-relations-type-autre-app-off",
                    "sql-relations-vote-proposal-off", "sql-relations-filtre-attribut-off",
                    "sql-relations-filtre-type-off"],
    "supprimes": ["sql-types-entite-supprimee-off", "sql-attributes-type-supprime-off",
                  "sql-values-type-supprime-off", "sql-values-attribut-supprime-off",
                  "sql-relations-supprimes-off", "sql-relations-attribut-supprime-off",
                  "sql-relations-type-supprime-off"],
    "types": ["type-supprime-compte", "type-ambigu-off", "type-absent-ligne", "champs-sans-args-off",
              "champs-hors-type", "champs-vu-none", "compter-type-absent-off"],
    "emission": ["requete-inconnue-off", "sql-sans-args-off", "dialect-sans-choices",
                 "emit-sans-garde-instructions"],
    "entrees": ["bom-utf8-refuse", "ligne-vide-refusee", "utf16-bom-accepte", "octet-hors-utf8-trace",
                "nul-accepte", "objet-exige-off", "objet-exige-exit-1", "objet-exige-recopie",
                "sortie-creee-avant-lecture"],
    "sans_valeur": ["sans-valeur-compte-off", "sans-valeur-dans-hors-echelle",
                    "sans-valeur-avec-hors-echelle", "ecart-sans-valeur-off", "rapport-sans-valeur-off"],
    "garde_export": ["valeurs-hors-type-off", "deux-guid-off", "guid-none-declenche", "guid-complete-off",
                     "liens-autre-attribut", "liens-autre-type", "liens-incomplet", "liens-lus-off",
                     "votes-entites-off", "guid-vide-trace", "export-garde-champs-off"],
    "dossier": ["dossier-introuvable-off", "out-resolve-cible", "out-resolve-entree", "sql-oserror-trace",
                "export-oserror-trace", "sortie-creee-avant-lecture"],
})
VERIFS = {"sql": c_sql, "export_sain": c_export_sain, "echelle": c_echelle,
          "rapport_vide": c_rapport_vide, "refus": c_refus, "sortie": c_sortie,
          "ecarts": c_ecarts, "votant": c_votant,
          "colonnes": c_colonnes, "filtres_sql": c_filtres_sql, "supprimes": c_supprimes,
          "types": c_types, "emission": c_emission, "entrees": c_entrees, "sans_valeur": c_sans_valeur,
          "garde_export": c_garde_export, "dossier": c_dossier}
N_MUTANTS_ATTENDUS = 120


# ------------------------------------------------------------------ bout a bout
def chemin_csv():
    spec = importlib.util.spec_from_file_location("p2478", OUTIL_PR)
    pr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pr)
    return pr


def empreintes():
    pr = chemin_csv()
    out = {}
    for ds in pr.DATASETS:
        p = os.path.join(RACINE, pr.DATASETS[ds]["path"])
        out[ds] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def bout_en_bout():
    """Jeu fictif -> export (CLI) -> P24-78 en essai a blanc sur les CSV reels -> plan."""
    m = instrument()
    data = list(m.fixture_data())
    # le jeu du bout a bout : P2 recoit un 5e votant distinct (mira) pour que les trois
    # propositions exportees franchissent le seuil 5 de P24-78
    data.append("INSERT INTO TsDynDataEntity VALUES (126,'22222222-2222-4222-8222-000000000126',401,60,NULL)")
    data.append("INSERT INTO TsDynDataValue VALUES (11261,126,4101,'mira')")
    data.append("INSERT INTO TsDynDataValue VALUES (11262,126,4102,'1')")
    data.append("INSERT INTO TsDynDataRelationship VALUES (4100,126,2,0)")
    _db, sets, refused = m.fixture_sets(data)
    assert refused is None, refused
    lignes, _ = m.preparer_export(sets["types"], sets["attributes"], sets["values"], sets["relationships"])
    assert [l["votes"] for l in lignes] == [5, 5, 5], [l["votes"] for l in lignes]
    avant = empreintes()
    with tempfile.TemporaryDirectory() as td:
        ecrire_sets(td, sets)
        out_path = os.path.join(td, "propositions.jsonl")
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", OUTIL,
                            "export", "--dir", td, "--out", out_path],
                           capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, (r.returncode, r.stdout[-500:], r.stderr[-500:])
        assert os.path.isfile(out_path)
        # 2. l'outil P24-78 en essai a blanc sur les CSV reels du depot : sortie 0, aucune ecriture
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", OUTIL_PR, "--proposals", out_path,
                            "--repo", RACINE, "--min-votes", "5"],
                           capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, (r.returncode, r.stdout[-1200:], r.stderr[-1200:])
        assert "essai a blanc : aucun fichier modifie" in r.stdout, r.stdout[-400:]
        assert empreintes() == avant, "un CSV du depot a bouge pendant l'essai a blanc"
        # 3. le fichier produit passe load_proposals et plan sans champ etranger obligatoire
        pr = chemin_csv()
        props = pr.load_proposals(out_path)
        assert len(props) == 3, len(props)
        assert all("proposal_id" in p and "votes_against" in p for p in props)
        # plan regroupe par jeu de donnees : un seul plan Fallacies, trois changements
        plans = pr.plan(props, RACINE, 5, set())
        assert len(plans) == 1 and sum(len(pl["changes"]) for pl in plans) == 3, \
            (len(plans), [len(pl["changes"]) for pl in plans])
        sans_trace = [{k: v for k, v in p.items() if k not in ("proposal_id", "votes_against")}
                      for p in props]
        plans2 = pr.plan(sans_trace, RACINE, 5, set())
        assert [c["p"]["pk"] for pl in plans2 for c in pl["changes"]] == ["0", "1", "2"]
    return "3 propositions exportees, plan P24-78 : 3 changement(s), sortie 0, CSV intacts"


# -------------------------------------------------------------------------- main

def main():
    ok, total, tues, verts = 0, 0, set(), set()
    assert sorted(MUT) == sorted(set(sum(LIAISON.values(), []))), "un mutant sans verification, ou l inverse"
    for nom, verif in VERIFS.items():
        total += 1
        m = instrument()
        avant = fonctions(m)
        vert = True
        try:
            verif(m)   # l instrument tel quel doit etre vert
        except Exception as e:
            vert = False
            print("FAIL %s : %s : %s" % (nom, type(e).__name__, str(e)[:900]))
        # une verification ne laisse ni fonction remplacee, ni ajoutee, ni retiree : sur un module
        # partage, tout ce qui est joue apres lit un outil piege (constat du 26/12 : emission)
        apres = fonctions(m)
        if apres != avant:
            vert = False
            print("FAIL %s : la verification laisse le module modifie : %s" % (nom, ", ".join(
                "%s %s" % (k, "remplacee" if k in apres and k in avant else
                           ("ajoutee" if k in apres else "retiree"))
                for k in sorted(set(avant) | set(apres)) if avant.get(k) != apres.get(k))))
        if vert:
            print("PASS %s" % nom)
            ok += 1
            verts.add(nom)
    for mn, (aiguille, remplacement, _n) in sorted(MUT.items()):
        tue_par = []
        for nom in [v for v, ms in LIAISON.items() if mn in ms]:
            if nom not in verts:
                print("INFO mutant %s : NON CONCLUANT -- la verification %s est rouge sur l outil sain" % (mn, nom))
                continue
            total += 1
            try:
                mute = instrument(SRC.replace(aiguille, remplacement))
            except SyntaxError as e:   # mutant mal forme : il n est pas tue, il est faux
                print("FAIL mutant %s : MAL FORME pour %s (ne compile pas : %s)" % (mn, nom, e))
                continue
            try:
                VERIFS[nom](mute)
                print("FAIL mutant %s : SURVIT a %s" % (mn, nom))
            except Exception as e:
                tue_par.append("%s (%s)" % (nom, type(e).__name__))
                ok += 1
        if tue_par:
            tues.add(mn)
            print("PASS mutant %s : tue par %s" % (mn, ", ".join(tue_par)))
    e2e_ok, e2e_detail = False, ""
    try:
        e2e_detail = bout_en_bout()
        e2e_ok = True
    except Exception as e:
        e2e_detail = "%s : %s" % (type(e).__name__, str(e)[:900])
    print("BOUT A BOUT: %s (%s)" % ("PASS" if e2e_ok else "FAIL", e2e_detail))
    vert = (ok == total and len(MUT) == N_MUTANTS_ATTENDUS and tues == set(MUT) and verts == set(VERIFS)
            and e2e_ok)
    print("BANC: %d/%d assertions OK | %d verifications | mutants tues %d/%d | non distinguables sur cet hote : %d"
          % (ok, total, len(VERIFS), len(tues), len(MUT), 0))
    sys.exit(0 if vert else 1)


if __name__ == "__main__":
    main()
