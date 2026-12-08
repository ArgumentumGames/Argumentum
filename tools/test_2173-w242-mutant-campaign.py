#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du HARNAIS de campagne de mutants W2-44 (#2173, grain P24-93) - stdlib, hors ligne.

    python tools/test_2173-w242-mutant-campaign.py

POURQUOI CE FICHIER EXISTE. Le harnais `tools/2173-w242-mutant-campaign.py` decide, pour
chaque mutant, s'il est JOUABLE ici ou HORS PERIMETRE. Ce verdict se lit sur la ligne de
bilan que le banc PowerShell ecrit :

    AUTOTEST: PASS (46 controles, 12 fixtures) — PowerShell 7.4.6, Windows

Defaut mesure (P24-93) : la lecture exigeait le TIRET CADRATIN. Une console en page de
code 437/850 (celle de Windows PowerShell 5.1 en France) ne le represente pas et le
transcode en `?` ; la regex ne trouvait plus rien, rendait `(None, None)`, et
`hors_perimetre()` comparait `None != "Windows"` -> les six mutants Windows-only partaient
en HORS PERIMETRE pendant que la campagne annoncait `PASS`. Un PASS a compte nul : les six
cas tueurs n'avaient pas ete joues.

CE QUI EST EPINGLE :
  1. La ligne de bilan est lue avec le tiret cadratin, avec `?` (cp437), avec `-`, et avec
     `autre OS` : la plateforme et la version se lisent CHACUNE de son cote.
  2. Une lecture partielle est rendue partielle (`(None, 7)`), jamais inventee.
  3. `hors_perimetre()` sur une plateforme inconnue LEVE (controle inverse du defaut : il
     rendait une raison d'exclusion, donc un mutant ecarte sans avoir ete joue).
  4. `main()` REFUSE (Echec -> exit 2) quand la plateforme ou la version manque, AVANT de
     classer le moindre mutant : aucune ligne `MUTANT` n'est produite.
  5. Sur une ligne lisible `Windows` + PowerShell 7, les SIX mutants Windows-only sont
     JOUES (`0 hors perimetre`) ; sur `autre OS`, ils sont bien ecartes. Les deux sens dans
     la meme suite : une suite qui refuserait ou exclurait toujours rougirait.

Condition d'execution : std-lib seule, hors ligne, aucun artefact, AUCUN PowerShell
(`run_banc` et le miroir sont remplaces) - donc jouable en CI ubuntu.
"""
import contextlib
import importlib.util
import pathlib
import unittest

HARNESS = pathlib.Path(__file__).resolve().parent / "2173-w242-mutant-campaign.py"

# La ligne telle que le banc l'ecrit (docs/dnn/2173-w242-pose-redirection-https-autotest.ps1,
# dernier Write-Output) : bilan entre parentheses, tiret cadratin, version, plateforme.
BILAN = "AUTOTEST: PASS (46 controles, 12 fixtures) — PowerShell {version}.4.6, {plateforme}"
WINDOWS = BILAN.format(version=7, plateforme="Windows")
AUTRE_OS = BILAN.format(version=5, plateforme="autre OS")


def charger():
    spec = importlib.util.spec_from_file_location("campagne_w242", HARNESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


campagne = charger()


class _ShutilFactice:
    """`shutil` remplace : aucun interpreteur cherche, aucune copie, aucun effacement."""

    def which(self, name):
        return "pwsh"

    def rmtree(self, *args, **kwargs):
        pass

    def copyfile(self, *args, **kwargs):
        raise AssertionError("build_mirror est remplace : aucune copie ne doit partir")


def harnais_joue(bilan, code_mutant=1, sortie_mutant=""):
    """Joue `main()` sur un banc factice ; rend (code de retour ou Echec, lignes de log).

    Le banc rend `bilan` pour le temoin (une seule fois), puis (code_mutant,
    sortie_mutant) pour chaque mutant. Le miroir, l'application du mutant et sa
    restauration sont remplaces : ce qui est mesure ici est la CLASSIFICATION, pas la
    chirurgie de fichiers.
    """
    lignes = []
    appels = []

    def faux_banc(mirror, shell):
        appels.append(mirror)
        if len(appels) == 1:
            return 0, bilan
        return code_mutant, sortie_mutant

    with contextlib.ExitStack() as pile:
        pile.enter_context(_remplace(
            shutil=_ShutilFactice(),
            log=lignes.append,
            build_mirror=lambda root: root,
            run_banc=faux_banc,
            apply_mutation=lambda path, entry: None,
            restore=lambda path, pristine: None,
            read_text=lambda path: "",
        ))
        try:
            code = campagne.main([])
        except campagne.Echec as exc:
            code = exc
    return code, lignes


@contextlib.contextmanager
def _remplace(**attributs):
    sauves = {nom: getattr(campagne, nom) for nom in attributs}
    try:
        for nom, valeur in attributs.items():
            setattr(campagne, nom, valeur)
        yield
    finally:
        for nom, valeur in sauves.items():
            setattr(campagne, nom, valeur)


def ids_windows():
    return [e["id"] for e in campagne.CAMPAGNE if e.get("plateforme") == "windows"]


class TestLectureDeLaLigneDeBilan(unittest.TestCase):
    def test_1_ligne_nominale(self):
        self.assertEqual(campagne.plateforme_de(WINDOWS), ("Windows", 7))

    def test_2_tiret_transcode_par_une_console_cp437(self):
        # La console ne represente pas U+2014 : elle ecrit `?`. Ancienne regex : (None, None).
        self.assertEqual(campagne.plateforme_de(WINDOWS.replace("—", "?")), ("Windows", 7))

    def test_3_tiret_ascii(self):
        self.assertEqual(campagne.plateforme_de(WINDOWS.replace("—", "-")), ("Windows", 7))

    def test_4_autre_os_et_powershell_5(self):
        self.assertEqual(campagne.plateforme_de(AUTRE_OS), ("autre OS", 5))

    def test_5_lecture_partielle_rendue_partielle(self):
        # Sans le mot de plateforme : la version se lit quand meme, et reste lisible.
        self.assertEqual(campagne.plateforme_de("AUTOTEST: PASS (3 controles, 1 fixtures) — PowerShell 7.4.6"),
                         (None, 7))
        self.assertEqual(campagne.plateforme_de("AUTOTEST: PASS (3 controles, 1 fixtures), Windows"),
                         ("Windows", None))

    def test_6_ligne_sans_bilan(self):
        self.assertEqual(campagne.plateforme_de("AUTOTEST: PASS"), (None, None))
        self.assertEqual(campagne.plateforme_de(""), (None, None))


class TestPerimetreDUnMutant(unittest.TestCase):
    windows_only = {"id": "x1", "plateforme": "windows"}
    pwsh7 = {"id": "p3", "plateforme": "toutes", "pwsh_min": 6}

    def test_7_jouable_sur_windows(self):
        self.assertIsNone(campagne.hors_perimetre(self.windows_only, "Windows", 7))

    def test_8_ecarte_sur_un_autre_os(self):
        raison = campagne.hors_perimetre(self.windows_only, "autre OS", 5)
        self.assertIn("Windows seulement", raison)

    def test_9_plateforme_inconnue_leve_au_lieu_d_exclure(self):
        # CONTROLE INVERSE du defaut P24-93 : l'ancien predicat rendait ici une raison
        # d'exclusion (`None != "Windows"`), donc un mutant ecarte sans avoir ete joue.
        with self.assertRaises(campagne.Echec):
            campagne.hors_perimetre(self.windows_only, None, None)

    def test_10_version_inconnue_leve_quand_un_pwsh_min_est_declare(self):
        with self.assertRaises(campagne.Echec):
            campagne.hors_perimetre(self.pwsh7, "Windows", None)

    def test_11_pwsh_min_respecte_dans_les_deux_sens(self):
        self.assertIn("PowerShell 5", campagne.hors_perimetre(self.pwsh7, "Windows", 5))
        self.assertIsNone(campagne.hors_perimetre(self.pwsh7, "Windows", 6))


class TestCampagneSurUnBancFactice(unittest.TestCase):
    def test_12_ligne_sans_plateforme_refuse_avant_de_classer(self):
        code, lignes = harnais_joue("AUTOTEST: PASS (3 controles, 1 fixtures)")
        self.assertIsInstance(code, campagne.Echec, lignes)
        message = str(code)
        self.assertIn("la plateforme", message)
        self.assertIn("la version de PowerShell", message)
        self.assertIn("lecture absente", message)
        self.assertFalse([l for l in lignes if l.startswith("MUTANT")],
                         "aucun mutant ne doit etre classe quand le perimetre est illisible")

    def test_13_sur_windows_les_six_mutants_windows_sont_joues(self):
        code, lignes = harnais_joue(WINDOWS)
        # Le banc factice ne produit aucun libelle rouge : tous survivent, la campagne
        # rend 1. Ce que ce cas mesure est la CLASSIFICATION, pas le verdict.
        self.assertEqual(code, 1, lignes)
        self.assertFalse([l for l in lignes if "HORS PERIMETRE" in l],
                         "sur Windows, aucun mutant ne doit etre ecarte")
        for ident in ids_windows():
            self.assertIn("MUTANT %s : SURVIT" % ident, "\n".join(lignes),
                          "le mutant Windows-only %s doit etre joue" % ident)
        self.assertTrue(any(l.endswith("0 hors perimetre)") for l in lignes), lignes)

    def test_14_sur_un_autre_os_les_six_sont_bien_ecartes(self):
        code, lignes = harnais_joue(AUTRE_OS)
        self.assertEqual(code, 1, lignes)
        journal = "\n".join(lignes)
        for ident in ids_windows():
            self.assertIn("MUTANT %s : HORS PERIMETRE" % ident, journal)
        # Une entree NI Windows-only NI soumise a un pwsh_min n'est jamais ecartee :
        # l'exclusion reste celle que l'entree declare, pas une classe par defaut.
        # (p3, qui declare pwsh_min 6, est ecarte AUSSI sous PowerShell 5 — c'est voulu.)
        for entry in campagne.CAMPAGNE:
            if entry.get("plateforme") != "windows" and not entry.get("pwsh_min"):
                self.assertNotIn("MUTANT %s : HORS PERIMETRE" % entry["id"], journal)

    def test_15_le_profil_tous_rejoue_ce_qui_est_hors_perimetre(self):
        lignes = []
        appels = []

        def faux_banc(mirror, shell):
            appels.append(mirror)
            return (0, AUTRE_OS) if len(appels) == 1 else (1, "")

        with _remplace(shutil=_ShutilFactice(), log=lignes.append, build_mirror=lambda r: r,
                       run_banc=faux_banc, apply_mutation=lambda p, e: None,
                       restore=lambda p, q: None, read_text=lambda p: ""):
            code = campagne.main(["--profil", "tous"])
        self.assertEqual(code, 1)
        self.assertTrue(any(l.endswith("0 hors perimetre)") for l in lignes), lignes)
        for ident in ids_windows():
            self.assertIn("MUTANT %s : SURVIT" % ident, "\n".join(lignes))


if __name__ == "__main__":
    unittest.main(verbosity=2)
