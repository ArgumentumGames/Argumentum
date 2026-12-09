#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la copie d'exécution du registre EAV (#458, P23-30) - stdlib, hors ligne.

    python tools/test_458-derive-run-registry.py

POURQUOI CE FICHIER EXISTE. L'arbitrage ai-01 du 22/11 (option iii) interdit qu'une
URL de pré-release atteigne le site : l'apply du staging se fait sur une COPIE
d'exécution du registre officiel, jamais sur le registre lui-même. Le geste doit
pouvoir se rejouer partout, parce que le dépôt est public et que le jour J repose
sur le registre intact. Ce test éprouve l'outil ``458-derive-run-registry.py``
contre le registre committé, sans toucher à la base.

CE QUI EST ÉPINGLÉ :
  1. Le registre officiel committé passe : 673 corps -> 21 retirées -> 652
     conservées, et l'empreinte de sortie est EXACTEMENT celle mesurée sur le
     registre committé (``bf261cc0…``, 1 104 544 octets depuis P24-100 (#2471) le 09/12 —
     16 cellules de l'article 6, +19 222 octets, les deux rangées conservées ;
     avant ``1ab5d009…``, 1 085 322 octets (P24-107 (#2472) le 08/12) ;
     avant ``e96671d6…``, 1 085 458 octets (P24-104) ; ``e4db39b2…``, 1 085 058 octets
     depuis P24-95 (#2472) le 06/12 ;
     avant ``f22e43ca…``, 1 083 600 octets (W2-52, #2471, 06/12) ;
     ``8b6e9136…``, 1 083 600 octets (P24-83 suite, #2472, 04/12) ;
     ``6e30b8c4…``, 1 083 600 octets (P24-83, #2472, 03/12) ;
     ``9f13c45b…``, 1 083 600 octets (P24-82, #2173, 02/12) ;
     ``0890b5f5…``, 1 083 582 octets (P24-81, 02/12) ; ``d920e65d…``, 1 081 676 octets (P24-73, 01/12) ;
     ``2d8eb368…`` (P24-65, 29/11) ;
     ``03bb92ae…``, 1 187 152 octets depuis #2399 le 26/11 ;
     ``ef3eaa6a…``, 1 187 696 octets ; ``a130a663…``, 1 166 868 octets avant
     l'append P23-36 du 25/11 ; ``92bf1e06…``, 1 166 864 octets avant la correction
     typographique P24-32 du 24/11) - toute dérive du registre officiel rougit ici
     AVANT d'atteindre le staging.
  2. Les 21 clés retirées sont nommées : les 3 entités P&P absentes de prod
     (7 champs chacune). Jusqu'à P24-73 : 22, avec la ligne ``6A24AE92-…|Link``.
  3. La carte 6A24AE92 garde TOUS ses champs, ``Link`` compris depuis P24-81 : la
     décision de coordination du 02/12 (#135 c.7345303588) prévoit le passage de la
     page sur la pré-version v2.1.0-review ; ce test ne réalise aucun déploiement.
  4. Seules les 16 URL autorisées des deux cartes de téléchargement contiennent
     ``-review`` dans la sortie - chacune exacte, dans la colonne de sa langue.
  5. Contrôle inverse : une entrée qui n'est pas le registre officiel (un octet
     muté) est refusée par l'épinglage d'empreinte d'entrée - exit non nul, jamais
     une copie dérivée d'un faux registre.
  6. Une URL ``-review`` non autorisée est un STOP nommé : sur une autre ligne
     conservée ; sur les deux cartes, l'URL de l'autre carte, celle d'une autre
     langue, l'URL exacte plus un espace ; ``-review`` hors colonne de langue.
     Contrôle inverse : la MÊME mutation, la garde neutralisée dans une copie du
     dérivateur, dérive - le refus vient bien de cette garde. L'empreinte d'entrée
     de la copie est réépinglée sur le registre muté : sans cela, le STOP viendrait
     de l'empreinte d'entrée et n'éprouverait pas la garde des URL.
"""
import csv
import hashlib
import io
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "458-derive-run-registry.py"
REGISTRY = HERE.parent / "docs" / "dnn-localization" / "eav-content.csv"

OFFICIAL_IN = "60364f183bcd4dff"
EXPECTED_OUT_SHA = "bf261cc03328b2b8bffb2cfbd50e75f768be3bf23133eccaf6a1295b3f84cfcb"
EXPECTED_OUT_BYTES = 1104544

MISSING_ENTITIES = {
    "494AB453-EC8B-4372-A6F7-A4A13A142153",
    "8BF57CB5-4AC3-4E21-902C-32700B3C66BC",
    "AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F",
}
EXISTING_CARD = "6A24AE92-8177-44EF-841B-6A7C41937597"
A0_CARD = "C50AC298-0283-46F8-A86D-72E5115F7BF5"
LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
BASE = "https://github.com/ArgumentumGames/Argumentum/releases/download/v2.1.0-review/"
URL = {"Light": BASE + "Argumentum_TarotCards_Print.Play_Light_A4_",
       "A0": BASE + "Argumentum_Fallacies_Web_A0_"}
STOP_URL = "STOP: unauthorized -review cell"
# La ligne de garde du dérivateur, et sa forme neutralisée (mutant).
GUARD_HEAD = "assert (r[ki] in allowed and lang in langs and"
GUARD_HEAD_OFF = "assert (True or r[ki] in allowed and lang in langs and"


def run_tool(src, dst, tool=TOOL):
    return subprocess.run(
        [sys.executable, "-I", str(tool), str(src), str(dst)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


def read_rows(raw):
    return list(csv.reader(io.StringIO(raw.decode("utf-8"), newline="")))


def write_registry(path, rows):
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\r\n").writerows(rows)
    path.write_bytes(buf.getvalue().encode("utf-8"))
    return buf.getvalue().encode("utf-8")


def derive_mutated(mutate_cell, guard_on):
    """Un registre à UNE cellule mutée, et une copie du dérivateur.

    L'empreinte d'entrée de la copie est réépinglée sur le registre muté : sans cela, le
    STOP viendrait de l'empreinte d'entrée et n'éprouverait pas la garde des URL. Avec
    ``guard_on=False``, la garde des URL est neutralisée dans la copie (contrôle inverse).

    Renvoie (proc, octets de sortie — vides si rien n'a été écrit).
    """
    raw = REGISTRY.read_bytes()
    rows = read_rows(raw)
    hdr, body = rows[0], rows[1:]
    key_i = {k: i for i, k in enumerate(hdr)}
    hits = [i for i, r in enumerate(body) if r[hdr.index("key")] == mutate_cell[0]]
    assert len(hits) == 1, (mutate_cell[0], len(hits))
    row = body[hits[0]]
    before = row[key_i[mutate_cell[1]]]
    row[key_i[mutate_cell[1]]] = mutate_cell[2]
    assert row[key_i[mutate_cell[1]]] != before
    tool_src = TOOL.read_text(encoding="utf-8")
    assert tool_src.count("== '%s'" % OFFICIAL_IN) == 1
    assert tool_src.count(GUARD_HEAD) == 1
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        src, dst, tool = td / "mutated.csv", td / "out.csv", td / "derive.py"
        mutated = write_registry(src, rows)
        pinned = hashlib.sha256(mutated).hexdigest()[:16]
        tool_src = tool_src.replace("== '%s'" % OFFICIAL_IN, "== '%s'" % pinned)
        if not guard_on:
            tool_src = tool_src.replace(GUARD_HEAD, GUARD_HEAD_OFF)
        tool.write_text(tool_src, encoding="utf-8", newline="")
        proc = run_tool(src, dst, tool)
        return proc, (dst.read_bytes() if dst.exists() else b"")


class DeriveRunRegistryContract(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.out = pathlib.Path(cls._tmp.name) / "run.csv"
        cls.proc = run_tool(REGISTRY, cls.out)
        cls.out_bytes = cls.out.read_bytes() if cls.out.exists() else b""

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_1_official_registry_passes_with_the_pinned_output(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)
        self.assertIn(f"input sha256[:16] {OFFICIAL_IN}", self.proc.stdout)
        self.assertIn(f"output sha256 {EXPECTED_OUT_SHA}", self.proc.stdout)
        self.assertEqual(len(self.out_bytes), EXPECTED_OUT_BYTES)
        self.assertEqual(hashlib.sha256(self.out_bytes).hexdigest(), EXPECTED_OUT_SHA)

    def test_2_exactly_21_rows_dropped_and_652_kept(self):
        self.assertIn("removed 21", self.proc.stdout)
        self.assertIn("kept rows 652", self.proc.stdout)
        rows = list(csv.reader(io.StringIO(self.out_bytes.decode("utf-8"), newline="")))
        body = rows[1:]
        self.assertEqual(len(body), 652)
        keys = {r[rows[0].index("key")] for r in body}
        for guid in MISSING_ENTITIES:
            self.assertFalse(any(k.startswith(guid) for k in keys), guid)
        # P24-81 : la ligne Link de la carte existante est conservée.
        self.assertIn(f"{EXISTING_CARD}|Link", keys)
        self.assertIn(f"{A0_CARD}|Link", keys)

    def test_3_existing_card_keeps_all_its_fields(self):
        rows = list(csv.reader(io.StringIO(self.out_bytes.decode("utf-8"), newline="")))
        keys = {r[rows[0].index("key")] for r in rows[1:]}
        kept_fields = sorted(k.split("|")[1] for k in keys if k.startswith(EXISTING_CARD))
        self.assertIn("LinkText", kept_fields)
        # P24-81 : le lien lui-même est conservé pour le passage prévu à la pré-version.
        self.assertIn("Link", kept_fields)

    def test_4_only_the_16_authorized_prerelease_urls_survive(self):
        rows = list(csv.reader(io.StringIO(self.out_bytes.decode("utf-8"), newline="")))
        hdr, body = rows[0], rows[1:]
        seen = {(r[hdr.index("key")], hdr[i]): c for r in body for i, c in enumerate(r) if "-review" in c}
        prefixes = {f"{EXISTING_CARD}|Link": "Argumentum_TarotCards_Print.Play_Light_A4_",
                    f"{A0_CARD}|Link": "Argumentum_Fallacies_Web_A0_"}
        expected = {(k, lang): BASE + prefixes[k] + lang + ".pdf"
                    for k in prefixes for lang in LANGS}
        self.assertEqual(seen, expected)

    def test_5_inverse_control_mutated_input_is_refused(self):
        raw = REGISTRY.read_bytes()
        # Un octet muté dans une cellule conservée (ajout d'un espace en fin de
        # dernière ligne) : ce n'est plus le registre officiel -> STOP, exit non nul.
        mutated = raw[:-2] + b" \r\n" if raw.endswith(b"\r\n") else raw + b" "
        with tempfile.TemporaryDirectory() as td:
            src = pathlib.Path(td) / "mutated.csv"
            dst = pathlib.Path(td) / "out.csv"
            src.write_bytes(mutated)
            proc = run_tool(src, dst)
            self.assertNotEqual(proc.returncode, 0, "un registre muté doit être refusé")
            self.assertIn("STOP", proc.stderr)
            self.assertFalse(dst.exists(), "aucune sortie ne doit être écrite")

    def test_6_review_non_autorise_est_refuse_et_la_garde_est_necessaire(self):
        rows = read_rows(REGISTRY.read_bytes())
        hdr, body = rows[0], rows[1:]
        key, guid = hdr.index('key'), hdr.index('entity_guid')
        other = next(r[key] for r in body if r[guid].upper() not in MISSING_ENTITIES
                     and r[key] not in (f'{EXISTING_CARD}|Link', f'{A0_CARD}|Link'))
        cases = [(other, 'en', URL['A0'] + 'en.pdf'),
                 (f'{A0_CARD}|Link', 'fr', URL['Light'] + 'fr.pdf'),
                 (f'{A0_CARD}|Link', 'en', URL['A0'] + 'fr.pdf'),
                 (f'{A0_CARD}|Link', 'fr', URL['A0'] + 'fr.pdf '),
                 (f'{EXISTING_CARD}|Link', 'field_type', 'Hyperlink-review')]
        for case in cases:
            with self.subTest(case=case):
                proc, out = derive_mutated(case, guard_on=True)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(STOP_URL, proc.stderr)
                self.assertEqual(out, b'')
                proc, out = derive_mutated(case, guard_on=False)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertTrue(out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
