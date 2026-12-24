#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du journal de `MailChimp.cs` (W2-83, #2642) — stdlib, hors ligne.

    python tools/test_2642-w283-mailchimp-journal.py
    python tools/test_2642-w283-mailchimp-journal.py --racine <arbre>      # un autre arbre (l'ancien doit etre ROUGE)
    python tools/test_2642-w283-mailchimp-journal.py --bin-2sxc <dossier>  # + compilation contre les assemblages 2sxc servis

POURQUOI CE FICHIER EXISTE. `api/Parts/MailChimp.cs` (MobiusForms5, `live/` et `staging/`)
journalisait, dans le journal de la plateforme, le corps de la requete envoyee a Mailchimp —
donc l'adresse du visiteur — et le contenu de la reponse — donc l'enregistrement de l'abonne.
Il demandait aussi son service de journal par l'interface `ILogService`, celle que
`SendMail.cs` ne demande plus depuis le 19/12 (#2645, commit 5a306840).

Ce contrat porte sur le **texte source** des deux copies, pas sur une execution : le fichier
est compile a la volee par 2sxc, et nul banc hors ligne ne peut rejouer le conteneur de
services du site. Il epingle donc ce que le fichier **demande** et ce qu'il **ecrit**, et
chaque regle voit son defaut par mutation (une regle qui ne peut pas rougir ne prouve rien).

CE QUI EST EPINGLE :
  1. Le service de journal est demande par `ISystemLogService` ; `GetService<ILogService>()`
     a disparu.
  2. Le journal de la requete porte la methode et l'adresse de la liste, jamais le corps, ni
     l'adresse du membre (son segment est l'empreinte MD5 de l'adresse du visiteur).
  3. Le journal de la reponse porte le code de statut seul, jamais le contenu.
  4. Aucune ecriture de journal ne porte le nom ni l'adresse du visiteur.
  5. Chaque appel a `MailchimpRequest` donne l'adresse de la liste comme adresse journalisee.
  6. L'appel a Mailchimp reste intact : la requete part toujours a l'adresse du membre
     (empreinte MD5 comprise), jamais a l'adresse journalisee.
  7. Les deux copies sont un miroir : une fois la qualification `System.Net.Http.` retirees,
     elles sont identiques octet pour octet.

CE QUE CE TEST NE PROUVE PAS : que `GetService<ILogService>()` leve sur le site. Mesure du
24/12 sur les assemblages servis (2sxc 22.1.0.0) : les deux fichiers compilent, l'interface
`ILogService` existe encore et n'est referencee par aucun assemblage servi. La levee est le
constat du 19/12 sur `SendMail.cs`, meme application, meme appel.
"""
import argparse
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
DOSSIER = pathlib.PurePosixPath("DNNPlatform/Portals/1/2sxc/MobiusForms5")
CHEMINS = [str(DOSSIER / v / "api/Parts/MailChimp.cs") for v in ("live", "staging")]

OPTIONS = {"racine": HERE.parent, "bin_2sxc": None, "csc": None}


# ---------------------------------------------------------------- outils de lecture


def lire(chemin):
    return (OPTIONS["racine"] / chemin).read_bytes().decode("utf-8-sig").replace("\r\n", "\n")


def fermante(texte, ouverture):
    """Index de la parenthese qui ferme celle ouverte a `ouverture` (les chaines sont ignorees)."""
    profondeur, chaine, i = 0, False, ouverture
    while i < len(texte):
        c = texte[i]
        if chaine:
            if c == "\\":
                i += 1
            elif c == '"':
                chaine = False
        elif c == '"':
            chaine = True
        elif c == "(":
            profondeur += 1
        elif c == ")":
            profondeur -= 1
            if profondeur == 0:
                return i
        i += 1
    return -1


def appels(texte, marqueur):
    """Arguments de chaque appel `<marqueur>( ... )` de `texte`, dans l'ordre.

    Le marqueur est donne SANS la parenthese : `re.escape` l'echappe deja, y ajouter
    `\\(` chercherait deux parentheses.
    """
    trouves = []
    for m in re.finditer(re.escape(marqueur) + r"\(", texte):
        fin = fermante(texte, m.end() - 1)
        if fin < 0:
            continue
        trouves.append(texte[m.end():fin])
    return trouves


def decouper(arguments):
    """Decoupe une liste d'arguments au niveau superieur (virgules hors parentheses)."""
    morceaux, prof, chaine, debut, i = [], 0, False, 0, 0
    while i < len(arguments):
        c = arguments[i]
        if chaine:
            if c == "\\":
                i += 1
            elif c == '"':
                chaine = False
        elif c == '"':
            chaine = True
        elif c in "([{":
            prof += 1
        elif c in ")]}":
            prof -= 1
        elif c == "," and prof == 0:
            morceaux.append(arguments[debut:i])
            debut = i + 1
        i += 1
    morceaux.append(arguments[debut:])
    return [m.strip() for m in morceaux]


# ---------------------------------------------------------------- les regles (rendent une liste de defauts)


def regle_service(texte):
    defauts = []
    if "GetService<ISystemLogService>()" not in texte:
        defauts.append("regle 1 : l'appel GetService<ISystemLogService>() manque")
    if "GetService<ILogService>()" in texte:
        defauts.append("regle 1 : l'appel GetService<ILogService>() subsiste")
    return defauts


def _journal(texte, marqueur, attendus, interdits, numero):
    defauts = []
    trouves = [a for a in appels(texte, ".Add") if marqueur in a]
    if len(trouves) != 1:
        return [f"regle {numero} : {len(trouves)} ecritures de journal portant {marqueur!r} (attendu 1)"]
    for attendu in attendus:
        if not re.search(r"\b" + re.escape(attendu) + r"\b", trouves[0]):
            defauts.append(f"regle {numero} : {attendu} manque dans le journal {marqueur!r}")
    for interdit in interdits:
        if re.search(interdit, trouves[0]):
            defauts.append(f"regle {numero} : {interdit} figure dans le journal {marqueur!r}")
    return defauts


def regle_journal_requete(texte):
    return _journal(
        texte, "will send", ["method", "logUrl"],
        [r"\bbody\b", r"\burl\b", r"\br\.Response\b", r"\bemail\b", r"\bapiKey\b"], 2)


def regle_journal_reponse(texte):
    return _journal(
        texte, "got response", ["r.StatusCode"],
        [r"\br\.Response\b", r"\bbody\b", r"\burl\b", r"\bemail\b"], 3)


def regle_nom_visiteur(texte):
    defauts = []
    for arguments in appels(texte, ".Add"):
        if re.search(r"\bSender(Name|LastName|Mail)\b", arguments):
            defauts.append("regle 4 : une ecriture de journal porte le nom ou l'adresse du visiteur : " + arguments[:60])
    return defauts


def regle_adresse_journalisee(texte):
    defauts = []
    for arguments in appels(texte, "MailchimpRequest"):
        morceaux = decouper(arguments)
        if morceaux and morceaux[0].startswith("string "):
            if len(morceaux) != 5 or morceaux[4] != "string logUrl":
                defauts.append("regle 5 : la declaration de MailchimpRequest doit porter un 5e parametre `string logUrl`")
            continue
        if len(morceaux) != 5:
            defauts.append(f"regle 5 : appel a MailchimpRequest a {len(morceaux)} arguments (attendu 5)")
        elif morceaux[4] != "baseUrl":
            defauts.append(f"regle 5 : l'adresse journalisee est {morceaux[4]!r}, attendu `baseUrl`")
    if not defauts and len(appels(texte, "MailchimpRequest")) != 4:
        defauts.append("regle 5 : il doit y avoir la declaration et trois appels a MailchimpRequest")
    return defauts


def regle_appel_intact(texte):
    defauts = []
    for attendu in (
        'var subscriberUrl = baseUrl + "/" + CreateMD5(email.ToLower());',
        'MailchimpRequest(subscriberUrl, "GET"',
        "var requestMessage = new HttpRequestMessage(httpMethod, url);",
        "client.SendAsync(requestMessage)",
    ):
        if attendu not in texte:
            defauts.append(f"regle 6 : manque {attendu!r}")
    return defauts


def regle_miroir(live, staging):
    """Les deux copies ne doivent differer que par la qualification `System.Net.Http.`."""
    normalise = live.replace("System.Net.Http.", "")
    if normalise != staging:
        a, b = normalise.split("\n"), staging.split("\n")
        for n, (x, y) in enumerate(zip(a, b), 1):
            if x != y:
                return [f"regle 7 : live et staging different ligne {n}"]
        return [f"regle 7 : live et staging ont {len(a)} et {len(b)} lignes"]
    return []


REGLES = [
    regle_service, regle_journal_requete, regle_journal_reponse, regle_nom_visiteur,
    regle_adresse_journalisee, regle_appel_intact,
]


def verifier(texte_live, texte_staging):
    defauts = []
    for variante, texte in (("live", texte_live), ("staging", texte_staging)):
        for regle in REGLES:
            defauts += [f"{variante} : {d}" for d in regle(texte)]
    return defauts + regle_miroir(texte_live, texte_staging)


def muter(texte, avant, apres):
    if texte.count(avant) != 1:
        raise AssertionError(f"mutation impossible : {texte.count(avant)} occurrences de {avant[:50]!r}")
    return texte.replace(avant, apres)


# ---------------------------------------------------------------- les cas


class ContratDuJournal(unittest.TestCase):
    """Les deux copies du depot satisfont chaque regle."""

    def test_regles(self):
        defauts = verifier(lire(CHEMINS[0]), lire(CHEMINS[1]))
        self.assertEqual(defauts, [], "\n".join(defauts))


class ControlesInverses(unittest.TestCase):
    """Chaque regle voit son defaut : la mutation est appliquee aux deux copies, le defaut attendu doit apparaitre."""

    def verifier_mutation(self, avant, apres, regle_attendue):
        for chemin in CHEMINS:
            if avant not in lire(chemin):
                self.skipTest(f"l'ancre de mutation n'est pas presente dans {chemin} (arbre anterieur)")
        deja = set(verifier(lire(CHEMINS[0]), lire(CHEMINS[1])))
        apres = set(verifier(muter(lire(CHEMINS[0]), avant, apres), muter(lire(CHEMINS[1]), avant, apres)))
        nouveaux = apres - deja
        self.assertTrue(nouveaux, "la mutation n'a produit aucun defaut nouveau")
        self.assertTrue(
            all(d.split(" : ")[1].startswith(regle_attendue) for d in nouveaux),
            f"defauts inattendus pour {regle_attendue} : {sorted(nouveaux)}")

    def test_1_ancienne_interface(self):
        self.verifier_mutation("GetService<ISystemLogService>()", "GetService<ILogService>()", "regle 1")

    def test_2_corps_dans_le_journal(self):
        self.verifier_mutation(
            '+ " request to " + logUrl);', '+ " request to " + logUrl + " with body " + body);', "regle 2")

    def test_2_adresse_du_membre_dans_le_journal(self):
        self.verifier_mutation('+ " request to " + logUrl);', '+ " request to " + url);', "regle 2")

    def test_3_contenu_dans_le_journal(self):
        self.verifier_mutation(
            '+ " - got response: " + r.StatusCode);', '+ " - got response: " + r.StatusCode + " with content " + r.Response);',
            "regle 3")

    def test_4_nom_dans_le_journal(self):
        self.verifier_mutation(
            "    // 2026-12-24: the visitor's name is no longer written to the log (W2-83)\n",
            '    Log.Add("Name:" + SenderName + ", LastName:" + SenderLastName);\n', "regle 4")

    def test_5_adresse_du_membre_comme_adresse_journalisee(self):
        self.verifier_mutation(
            'MailchimpRequest(subscriberUrl, "GET", "", apiKey, baseUrl)',
            'MailchimpRequest(subscriberUrl, "GET", "", apiKey, subscriberUrl)', "regle 5")

    def test_6_empreinte_absente(self):
        self.verifier_mutation(
            'CreateMD5(email.ToLower())', 'email.ToLower()', "regle 6")

    def test_6_requete_envoyee_a_l_adresse_journalisee(self):
        self.verifier_mutation(
            "new HttpRequestMessage(httpMethod, url)", "new HttpRequestMessage(httpMethod, logUrl)", "regle 6")

    def test_7_copies_qui_divergent(self):
        if "logs the status code only" not in lire(CHEMINS[1]):
            self.skipTest("l'ancre de mutation n'est pas presente dans l'arbre examine (arbre anterieur)")
        deja = set(verifier(lire(CHEMINS[0]), lire(CHEMINS[1])))
        apres = set(verifier(
            lire(CHEMINS[0]), muter(lire(CHEMINS[1]), "logs the status code only", "logs the status")))
        nouveaux = apres - deja
        self.assertTrue(any(d.startswith("regle 7") for d in nouveaux), f"aucun defaut regle 7 : {sorted(apres)}")


class Compilation(unittest.TestCase):
    """Compile les deux copies contre les assemblages 2sxc qu'on fournit ; un mutant doit echouer."""

    @classmethod
    def references(cls):
        dossier = pathlib.Path(OPTIONS["bin_2sxc"])
        refs = sorted(
            str(p) for p in dossier.glob("*.dll")
            if re.match(r"(ToSic|Eav|Microsoft\.Extensions|Microsoft\.Web)", p.name))
        cadre = pathlib.Path(OPTIONS["csc"]).parent
        refs += [str(cadre / n) for n in (
            "System.dll", "System.Core.dll", "System.Net.Http.dll", "Microsoft.CSharp.dll", "System.Xml.dll",
            "System.Data.dll", "System.Web.dll", "System.Configuration.dll", "System.Runtime.Serialization.dll",
            "System.ServiceModel.dll")]
        return ["/r:" + r for r in refs]

    def compiler(self, source):
        sortie = tempfile.mkdtemp(prefix="w283-")
        commande = [OPTIONS["csc"], "/nologo", "/target:library", "/out:" + str(pathlib.Path(sortie) / "r.dll")]
        commande += self.references() + [source]
        proc = subprocess.run(commande, capture_output=True, text=True)
        shutil.rmtree(sortie, ignore_errors=True)
        return proc.returncode, proc.stdout + proc.stderr

    def test_les_deux_copies_compilent(self):
        for chemin in CHEMINS:
            code, sortie = self.compiler(str(OPTIONS["racine"] / chemin))
            self.assertEqual((code, "error CS" in sortie), (0, False), f"{chemin}\n{sortie[:800]}")

    def test_le_compilateur_voit_un_defaut(self):
        with tempfile.TemporaryDirectory(prefix="w283-") as dossier:
            chemin = pathlib.Path(dossier) / "mutant.cs"
            chemin.write_text(muter(lire(CHEMINS[0]), "GetService<ISystemLogService>()", "GetService<ISystemLogServiceInconnu>()"), encoding="utf-8")
            code, sortie = self.compiler(str(chemin))
        self.assertNotEqual(code, 0, sortie[:400])
        self.assertIn("error CS", sortie)


def principal():
    parseur = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parseur.add_argument("--racine", type=pathlib.Path, default=None, help="racine d'un autre arbre a verifier")
    parseur.add_argument("--bin-2sxc", type=pathlib.Path, default=None, help="dossier des assemblages 2sxc servis (active la compilation)")
    parseur.add_argument("--csc", default=None, help="chemin du compilateur C# du .NET Framework")
    args, reste = parseur.parse_known_args()
    OPTIONS["racine"] = (args.racine or HERE.parent).resolve()
    OPTIONS["bin_2sxc"] = args.bin_2sxc
    cadre = None
    if os.environ.get("WINDIR"):
        cadre = pathlib.Path(os.environ["WINDIR"]) / "Microsoft.NET" / "Framework64" / "v4.0.30319"
    candidat = str(cadre / "csc.exe") if cadre and (cadre / "csc.exe").exists() else None
    OPTIONS["csc"] = args.csc or candidat
    if not OPTIONS["bin_2sxc"]:
        setattr(Compilation, "__unittest_skip__", True)
        setattr(Compilation, "__unittest_skip_why__", "pas de --bin-2sxc : la compilation n'est pas demandee")
    elif not OPTIONS["csc"]:
        setattr(Compilation, "__unittest_skip__", True)
        setattr(Compilation, "__unittest_skip_why__", "compilateur C# du .NET Framework introuvable")
    sys.argv = [sys.argv[0]] + reste
    resultat = unittest.main(exit=False, verbosity=2)
    return 0 if resultat.result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(principal())
