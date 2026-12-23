#!/usr/bin/env python3
"""Banc hors ligne de tools/2579-releve-propositions-votes.py (#2579, #2457) -- bibliotheque standard seule.

Aucun reseau, aucune base reelle : le jeu fictif est une base SQLite en memoire, jouee par les
requetes TELLES QUE l'outil les imprime (porte des colonnes et garde des instructions traversees).

Chaque verification est jouee sur l'outil tel quel (doit etre VERT), puis sur une version mutee de
la ligne qu'elle regarde (doit etre ROUGE) : un mutant qui survit accuse le banc, pas l'outil. Un
mutant n'est credite tue que par une verification verte sur l'outil sain.

    python -I tools/test_2579-releve-propositions-votes.py

Bout a bout (#2579, « Fini quand » 2 et 3) : jeu fictif -> `export` -> tools/2457-p24-78-proposition-pr.py
en essai a blanc sur les CSV reels du depot (--repo), sortie 0, aucune ecriture ; le fichier produit
passe load_proposals et plan sans champ etranger obligatoire.
"""
import contextlib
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
    assert ("hors echelle=1, sans votant=1, orphelin=2, sans lien=1, vote inconnu=1 ; "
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
mutant("json-flottant-arrondi", "rows.append(json.loads(line, parse_float=decimal.Decimal))",
       "rows.append(json.loads(line))")
# --- clef du votant (P3-2)
mutant("normalisation-off",
       '    return " ".join(unicodedata.normalize("NFC", "" if v is None else str(v)).split()).casefold()',
       '    return "" if v is None else str(v).strip()')
mutant("graphies-off", '    stats["graphies_rapprochees"] = sum(len(g) - 1 for g in graphies.values())',
       '    stats["graphies_rapprochees"] = 0')
mutant("multi-cibles-off", "        if len(cibles) > 1:", "        if False:")
# --- refus nommes : sortie 2 (P3-3)
mutant("json-invalide-exit-1", '                raise Refusal("%s:%d : JSON invalide (%s)" % (path, n, exc))',
       '                raise SystemExit("%s:%d : JSON invalide (%s)" % (path, n, exc))')
mutant("out-parent-off", "    if not cible.parent.is_dir():", "    if False:")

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
              "fichier-manquant-off", "json-invalide-exit-1", "out-parent-off"],
    "sortie": ["out-crlf", "out-bom"],
    "ecarts": ["ecart-type-off", "ecart-type-un-sens", "ecart-sans-lien-off"],
    "votant": ["normalisation-off", "graphies-off", "multi-cibles-off"],
})
VERIFS = {"sql": c_sql, "export_sain": c_export_sain, "echelle": c_echelle,
          "rapport_vide": c_rapport_vide, "refus": c_refus, "sortie": c_sortie,
          "ecarts": c_ecarts, "votant": c_votant}
N_MUTANTS_ATTENDUS = 52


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
        try:
            verif(instrument())
            print("PASS %s" % nom)
            ok += 1
            verts.add(nom)
        except Exception as e:   # l instrument tel quel doit etre vert
            print("FAIL %s : %s : %s" % (nom, type(e).__name__, str(e)[:900]))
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
