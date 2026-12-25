#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du service de journal de `SendMail.cs` de l'autre application 2sxc (W2-99, #2642).

    python tools/test_2642-w299-sendmail-service.py
    python tools/test_2642-w299-sendmail-service.py --racine <arbre>      # un autre arbre (l'ancien doit etre ROUGE)
    python tools/test_2642-w299-sendmail-service.py --bin-2sxc <dossier>  # + compilation contre les assemblages 2sxc servis

POURQUOI CE FICHIER EXISTE. `Portals/1/2sxc/EventsAndCourses6/api/Parts/SendMail.cs` demandait
son service de journal par l'interface `ILogService`, celle que `MobiusForms5` ne demande plus
depuis le 19/12 (#2645, commit 5a306840). L'interface n'est plus referencee par aucun assemblage
2sxc 22 servi : le code leve **apres** l'envoi du mail, au moment de journaliser. Le meme defaut
avait ete corrige sur MobiusForms5 le 19/12 ; rien ne gardait l'autre application — c'est ce
que la regle 5 garde desormais.

Ce contrat porte sur le **texte source** et sur les **sources de toutes les applications 2sxc**
du depot, pas sur une execution : ces fichiers sont compiles a la volee par 2sxc, et nul banc
hors ligne ne peut rejouer le conteneur de services du site. Il epingle donc ce que le code
**demande** et ce qu'il **ecrit**, et chaque regle voit son defaut par mutation (une regle qui ne
peut pas rougir ne prouve rien).

CE QUI EST EPINGLE — par listes fermees : ce qui n'est pas nomme est refuse. Une liste de mots
interdits ne garde que l'orthographe des defauts deja vus ; une donnee reintroduite sous un
autre nom passe (contre-revue po-2024 du 24/12 : huit mutants survivaient au banc d'avant).
  1. Le service de journal est demande par `ISystemLogService`, une seule fois, et l'ecriture de
     la plateforme s'ecrit exactement `GetService<ISystemLogService>().Add("SendMail", message);`.
     `ILogService` est banni du code, sous tout nom (qualifie compris). Les commentaires ne
     comptent pas. Les autres services demandes par le fichier sont nommes : `IMailService`.
  2. Le message ecrit dans le journal de la plateforme est une liste fermee : les six lignes
     `Send Mail`, `From`, `To`, `CC`, `Reply`, `Subject`, et rien d'autre. L'ecriture ne porte que
     le message. (Les cinq lignes d'adresses restent : ai-01 l'a tranche le 24/12 sur #2712 — on
     n'y touche pas ; ce journal n'est pas public, et la meme adresse est deja dans la boite de
     reception et dans l'enregistrement du formulaire.)
  3. Les ecritures du journal 2sxc portent des listes fermees : `Log.Call` ne porte que le
     modele et les adresses, `Log.Add` ne porte que des constantes, `Log.Exception` ne porte
     que l'exception, la fermeture `wrapLog(...)` ne porte que des constantes. Est une ecriture de
     journal tout appel de methode sur `Log` ou sur un alias de `Log` — un alias declare sous
     n'importe quelle forme (`var`, `dynamic`, type ecrit).
  4. Perimetre des donnees : le formulaire du visiteur, ses valeurs et le corps du mail ne
     figurent que dans les lignes de `LIGNES_AUTORISEES`, et chacune de ces lignes est dans le
     code. Une ligne nouvelle qui touche une de ces donnees est un defaut, ou qu'elle aille
     ensuite.
  5. Aucune application 2sxc du depot ne demande `ILogService`. La regle vaut pour toutes les
     sources de `Portals/1/2sxc` — 51 au 25/12 (`git ls-files 'DNNPlatform/Portals/1/2sxc/**/*.cs'`),
     pas pour un fichier : une application reparee ne repare pas ses jumelles.

Une chaine interpolee (`$"...{x}..."`) dans une ecriture de journal est un defaut : elle porte
des donnees sans les ecrire comme des arguments.

CE QUE CE TEST NE PROUVE PAS : que `GetService<ILogService>()` leve sur le site. Mesure du
24/12 sur les assemblages servis (2sxc 22.1.0.0) : l'interface `ILogService` existe encore et
n'est referencee par aucun assemblage servi. La levee est le constat du 19/12 sur `SendMail.cs`
de MobiusForms5, meme appel. La regle 4 epingle des NOMS de ce fichier : une donnee lue par un
autre chemin (un parametre nouveau, la requete HTTP) n'est vue que si elle arrive dans une
ecriture de journal (regles 2 et 3).

LIMITES MESUREES (25/12, sur ce banc) : deux formes d'ecriture dans le journal 2sxc ne sont pas
suivies par la regle 3 — un alias de `Log` declare PUIS affecte (`ILog journal; journal = Log;`)
et un enregistreur passe en argument d'une methode. Elles ne sont vues que par la regle 4, et
seulement si elles ecrivent une donnee epinglee ; la meme ecriture portant une autre donnee
(`"horodatage " + DateTime.Now`) n'est vue par aucune regle : c'est la limite d'un contrat
textuel, a nommer plutot qu'a laisser croire couverte. Le journal de la plateforme n'a pas cette
limite : la regle 1 epingle la forme entiere de son ecriture.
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
DOSSIER = "DNNPlatform/Portals/1/2sxc"
CHEMIN = "DNNPlatform/Portals/1/2sxc/EventsAndCourses6/api/Parts/SendMail.cs"

OPTIONS = {"racine": HERE.parent, "bin_2sxc": None, "csc": None}

# Les donnees du visiteur (regle 4) : le formulaire, ses valeurs, le corps du mail.
SENSIBLES = (
    "contactFormRequest",     # le formulaire brut
    "customerMail",           # l'adresse du visiteur, en variable
    "valuesWithMailLabels",   # les valeurs du formulaire, reecrites pour le modele
    "mailBody",               # le corps rendu, donc les valeurs du formulaire
)

# Les seules lignes du fichier qui ont le droit de toucher une de ces donnees (regle 4).
LIGNES_AUTORISEES = frozenset((
    "public void sendMails(Dictionary<string,object> contactFormRequest) {",
    'var customerMail = contactFormRequest["Mail"].ToString();',
    "settings.OwnerMailTemplateFile, contactFormRequest, settings.MailFrom, settings.OwnerMail, settings.OwnerMailCC, customerMail",
    "settings.CustomerMailTemplateFile, contactFormRequest, settings.MailFrom, customerMail, Content.CustomerMailCC, settings.OwnerMail",
    "public bool Send(string emailTemplateFilename, Dictionary<string,object> valuesWithMailLabels, string from, string to, string cc, string replyTo)",
    "var mailBody = mailEngine.Message(valuesWithMailLabels).ToString();",
    "mailService.Send(from: from, to: to, cc: cc, replyTo: replyTo, subject: subject, body: mailBody, attachments: new List<ToSic.Sxc.Adam.IFile>());",
))

# Le message de la plateforme, ligne par ligne (regle 2) : la liste est fermee.
LIGNES_PLATEFORME = (
    '"Send Mail"',
    '"From:    " + from',
    '"To:      " + to',
    '"CC:      " + cc',
    '"Reply:   " + replyTo',
    '"Subject: " + subject',
)

# Les ecritures du journal 2sxc : methode -> (noms permis, noms requis) (regle 3).
JOURNAL_2SXC = {
    "Call": ({"emailTemplateFilename", "from", "to", "cc", "replyTo"},
             {"emailTemplateFilename", "from", "to", "cc", "replyTo"}),
    "Add": (set(), set()),
    "Exception": ({"ex"}, {"ex"}),
}

# Les services que le fichier a le droit de demander (regle 1).
SERVICES_ATTENDUS = ["IMailService", "ISystemLogService"]

# Un alias d'un enregistreur, declare sous n'importe quelle forme (`var`, `dynamic`, type ecrit).
ALIAS = re.compile(r"\b(?:var|dynamic|[A-Za-z_][\w.]*)\s+(\w+)\s*=\s*(\w+)\s*(?:\.\s*\w+\s*(?:\([^()]*\)\s*)?)?;")


# ---------------------------------------------------------------- outils de lecture
# `decoder`, `fermante`, `appels` et `decouper` sont repris du banc de #2712
# (`tools/test_2642-w283-mailchimp-journal.py`) : ils sont eprouves la, et les recopier
# garde chaque banc autonome (stdlib seule, hors ligne, aucun artefact).


def lire(chemin):
    return (OPTIONS["racine"] / chemin).read_bytes().decode("utf-8-sig").replace("\r\n", "\n")


def decoder(texte):
    """Trois vues de `texte`, de meme longueur : un index ou une ligne designe le meme endroit.

    `litteraux` : les commentaires sont vides ; tout le reste est tel quel.
    `code`      : de plus le contenu des chaines est vide. Il n'y reste que du code :
                  un mot qui s'y trouve est une variable, une methode, un type.
    `a_tele`    : de plus le contenu des chaines interpolees (`$"...{x}..."`) est garde :
                  c'est par la qu'une donnee entre dans un texte sans etre ecrite en argument.

    Chaines, chaines verbatim (`@"..."`), chaines interpolees et caracteres sont reconnus :
    le `//` de "https://..." n'ouvre pas un commentaire. Une chaine interpolee est marquee
    `§...§` dans `code` et `a_tele`.
    """
    litteraux, code, a_tele = [], [], []
    etat, profondeur, sous_chaine = "code", 0, False
    vide = lambda c: c if c == "\n" else " "
    i, n = 0, len(texte)
    while i < n:
        c = texte[i]
        if etat == "code":
            if texte[i:i + 2] == "//":
                etat = "ligne"
                litteraux.append(" "), code.append(" "), a_tele.append(" ")
                i += 1
                continue
            if texte[i:i + 2] == "/*":
                etat = "bloc"
                litteraux.append(" "), code.append(" "), a_tele.append(" ")
                i += 1
                continue
            if c == "'":
                etat = "caractere"
            elif c == '"':
                etat = "chaine"
            elif c in "$@":
                j = i
                while j < n and texte[j] in "$@":
                    j += 1
                if j < n and texte[j] == '"':
                    litteraux.extend(texte[i:j + 1])
                    code.extend(texte[i:j])
                    a_tele.extend(texte[i:j])
                    code.append("§" if "$" in texte[i:j] else '"')
                    a_tele.append("§" if "$" in texte[i:j] else '"')
                    etat = "interpolee" if "$" in texte[i:j] else "verbatim" if "@" in texte[i:j] else "chaine"
                    i, profondeur, sous_chaine = j + 1, 0, False
                    continue
            litteraux.append(c), code.append(c), a_tele.append(c)
            i += 1
            continue
        if etat == "ligne":
            litteraux.append(vide(c)), code.append(vide(c)), a_tele.append(vide(c))
            i += 1
            if c == "\n":
                etat = "code"
            continue
        if etat == "bloc":
            if texte[i:i + 2] == "*/":
                litteraux.extend("  "), code.extend("  "), a_tele.extend("  ")
                i, etat = i + 2, "code"
                continue
            litteraux.append(vide(c)), code.append(vide(c)), a_tele.append(vide(c))
            i += 1
            continue
        if etat == "caractere":
            litteraux.append(c), code.append(c), a_tele.append(c)
            i += 1
            if c == "\\" and i < n:
                litteraux.append(texte[i]), code.append(" "), a_tele.append(" ")
                i += 1
            elif c == "'":
                etat = "code"
            continue
        if etat == "chaine":
            litteraux.append(c), code.append(vide(c)), a_tele.append(vide(c))
            i += 1
            if c == "\\" and i < n:
                litteraux.append(texte[i]), code.append(" "), a_tele.append(" ")
                i += 1
            elif c == '"':
                code[-1] = a_tele[-1] = '"'
                etat = "code"
            continue
        if etat == "verbatim":
            litteraux.append(c), code.append(vide(c)), a_tele.append(vide(c))
            i += 1
            if c == '"' and i < n and texte[i] == '"':
                litteraux.append('"'), code.append(" "), a_tele.append(" ")
                i += 1
            elif c == '"':
                code[-1] = a_tele[-1] = '"'
                etat = "code"
            continue
        # etat == "interpolee" : le texte est vide dans `code` ; ce qui est entre accolades
        # simples est du code, il est garde.
        if c == "\n":
            litteraux.append(c), code.append(c), a_tele.append(c)
            i, etat = i + 1, "code"
            continue
        if sous_chaine:
            if c == "\\" and i + 1 < n:
                litteraux.extend((c, texte[i + 1])), code.extend("  "), a_tele.extend("  ")
                i += 2
                continue
            sous_chaine = c != '"'
            litteraux.append(c), code.append(vide(c)), a_tele.append(vide(c))
            i += 1
            continue
        if texte[i:i + 2] in ("{{", "}}"):
            litteraux.extend(texte[i:i + 2]), code.extend("  "), a_tele.extend("  ")
            i += 2
            continue
        if c == "{":
            profondeur += 1
        elif c == "}":
            profondeur -= 1
        elif c == '"' and profondeur == 0:
            litteraux.append(c), code.append("§"), a_tele.append("§")
            i, etat = i + 1, "code"
            continue
        elif c == '"':
            sous_chaine = True
        litteraux.append(c)
        code.append(c if profondeur > 0 else vide(c))
        a_tele.append(c if profondeur > 0 else vide(c))
        i += 1
    return "".join(litteraux), "".join(code), "".join(a_tele)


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


def alias_de(code, source):
    """Les noms qui designent `source` : `Log` et ses alias, declares sous n'importe quelle
    forme (`var journal = Log;`, `dynamic journal = Log;`, `ILog journal = Log;`), fermeture
    transitive comprise."""
    noms, nouveau = {source}, True
    while nouveau:
        nouveau = False
        for cible, depart in ALIAS.findall(code):
            if depart in noms and cible not in noms:
                noms.add(cible)
                nouveau = True
    return noms - {source}


def regle_service(code, litteraux):
    """Regle 1 : le service de journal demande, et l'ecriture de la plateforme.

    L'interface et les services demandes se lisent dans la vue `code` (les chaines sont
    vides) : un nom d'interface ecrit dans une chaine n'est pas une demande. L'ecriture
    epinglee se lit dans `litteraux` : elle porte la chaine "SendMail".
    """
    defauts = []
    if re.search(r"\bILogService\b", code):
        defauts.append("regle 1 : ILogService figure dans le code, sous un nom quelconque")
    demandes = re.findall(r"\bGetService\s*<\s*([^<>]*?)\s*>\s*\(", code)
    if demandes != SERVICES_ATTENDUS:
        defauts.append("regle 1 : appels a GetService<...> lus : %s (attendu : %s)"
                       % (demandes, ", ".join(SERVICES_ATTENDUS)))
    if len(re.findall(r"GetService\s*<\s*ISystemLogService\s*>\s*\(\s*\)\s*\.\s*Add\s*\(\s*"
                       r"\"SendMail\"\s*,\s*message\s*\)\s*;", litteraux)) != 1:
        defauts.append("regle 1 : l'ecriture de la plateforme doit s'ecrire exactement "
                       "`GetService<ISystemLogService>().Add(\"SendMail\", message);` (une seule fois)")
    return defauts


def regle_plateforme(litteraux):
    """Regle 2 : le message de la plateforme est une liste fermee, l'ecriture ne porte que lui."""
    defauts = []
    appends = [argument.strip() for argument in appels(litteraux, ".AppendLine")]
    if appends != list(LIGNES_PLATEFORME):
        defauts.append("regle 2 : le message de la plateforme doit etre exactement %s (lu : %s)"
                       % (", ".join(LIGNES_PLATEFORME), " | ".join(appends) if appends else "rien"))
    ecriture = re.search(r"GetService\s*<\s*ISystemLogService\s*>\s*\(\s*\)\s*\.\s*Add\s*\(([^;]*)\)\s*;",
                          litteraux)
    if ecriture is not None:
        morceaux = decouper(ecriture.group(1))
        if morceaux != ['"SendMail"', "message"]:
            defauts.append("regle 2 : l'ecriture de la plateforme doit porter \"SendMail\" et le "
                           "message seul (lu : %s)" % (morceaux,))
    return defauts


def regle_journal_2sxc(code):
    """Regle 3 : ce que chaque ecriture du journal 2sxc a le droit de porter."""
    defauts = []
    noms = alias_de(code, "Log")
    motif = re.compile(r"\b(Log|" + "|".join(map(re.escape, sorted(noms))) + r")\s*\.\s*(\w+)\s*\(")
    for m in motif.finditer(code):
        fin = fermante(code, m.end() - 1)
        if fin < 0:
            continue
        receveur, methode, arguments = m.group(1), m.group(2), code[m.end():fin]
        if methode not in JOURNAL_2SXC:
            defauts.append("regle 3 : methode de journal non prevue : %s.%s" % (receveur, methode))
            continue
        permis, requis = JOURNAL_2SXC[methode]
        ecrits = set(re.findall(r"[A-Za-z_]\w*", arguments))
        if "§" in arguments:
            defauts.append("regle 3 : chaine interpolee dans l'ecriture de journal %s.%s" % (receveur, methode))
        for nom in sorted(requis - ecrits):
            defauts.append("regle 3 : %s manque dans l'ecriture de journal %s.%s" % (nom, receveur, methode))
        importuns = sorted(ecrits - permis)
        if importuns:
            defauts.append("regle 3 : %s figure dans l'ecriture de journal %s.%s (permis : %s)"
                           % (", ".join(importuns), receveur, methode,
                              ", ".join(sorted(permis)) if permis else "constantes seules"))
    for m in re.finditer(r"\bwrapLog\s*\(", code):
        fin = fermante(code, m.end() - 1)
        if fin < 0:
            continue
        ecrits = set(re.findall(r"[A-Za-z_]\w*", code[m.end():fin]))
        if ecrits:
            defauts.append("regle 3 : l'appel a wrapLog porte autre chose que des constantes : %s"
                           % ", ".join(sorted(ecrits)))
    return defauts


def regle_perimetre(litteraux, a_tele):
    """Regle 4 : les donnees epinglees ne figurent que dans `LIGNES_AUTORISEES`."""
    defauts = []
    ecrites = [ligne.strip() for ligne in litteraux.split("\n")]
    lues = [ligne.strip() for ligne in a_tele.split("\n")]
    for numero, (texte, portee) in enumerate(zip(ecrites, lues), 1):
        touches = [s for s in SENSIBLES if re.search(r"\b" + s + r"\b", portee)]
        if touches and texte not in LIGNES_AUTORISEES:
            defauts.append("regle 4 : la ligne %d porte une donnee du visiteur (%s) hors des lignes "
                           "autorisees : %s" % (numero, ", ".join(sorted(touches)), texte[:60]))
    presentes = set(ecrites)
    for texte in sorted(LIGNES_AUTORISEES):
        if texte not in presentes:
            defauts.append("regle 4 : ligne autorisee absente du code (le fichier a change, la liste "
                           "est a relire) : %s" % texte[:60])
    return defauts


def regle_toutes_applications(arbre):
    """Regle 5 : aucune application 2sxc du depot ne demande `ILogService`."""
    defauts = []
    for chemin in sorted(arbre):
        litteraux, code, a_tele = decoder(arbre[chemin])
        for ligne in code.split("\n"):
            if re.search(r"\bILogService\b", ligne):
                # Le defaut nomme la ligne, pas son numero : une ligne inseree au-dessus ne
                # doit pas faire d'un defaut deja la un defaut « nouveau ».
                defauts.append("regle 5 : %s demande ILogService, retire du graphe 2sxc 22 : %s"
                               % (chemin, ligne.strip()[:60]))
    return defauts


def verifier(arbre):
    """Tous les defauts de l'arbre : le fichier sous test (regles 1 a 4) et toutes les
    applications 2sxc (regle 5)."""
    texte = arbre.get(CHEMIN)
    if texte is None:
        return ["regle 1 : le fichier sous test est absent : %s" % CHEMIN]
    litteraux, code, a_tele = decoder(texte)
    defauts = regle_service(code, litteraux)
    defauts += regle_plateforme(litteraux)
    defauts += regle_journal_2sxc(code)
    defauts += regle_perimetre(litteraux, a_tele)
    defauts += regle_toutes_applications(arbre)
    return defauts


def etiquette(defaut):
    """La regle d'un defaut : `regle 3 : ...`."""
    m = re.match(r"(?:[^:]* : )?regle (\d+)", defaut)
    return "regle %s" % m.group(1) if m else defaut


def muter(texte, avant, apres):
    if texte.count(avant) != 1:
        raise AssertionError("mutation impossible : %d occurrences de %r" % (texte.count(avant), avant[:50]))
    return texte.replace(avant, apres)


# ---------------------------------------------------------------- l'arbre


def charger(racine):
    """Les sources 2sxc de l'arbre : {chemin relatif : texte}."""
    base = racine / DOSSIER
    if not base.is_dir():
        return {}
    sources = {}
    for chemin in sorted(base.rglob("*.cs")):
        rel = str(chemin.relative_to(racine)).replace("\\", "/")
        sources[rel] = chemin.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    return sources


# ---------------------------------------------------------------- les cas


class ContratDuService(unittest.TestCase):
    """Le fichier du depot, et toutes les applications 2sxc, satisfont chaque regle."""

    def test_regles(self):
        arbre = charger(OPTIONS["racine"])
        defauts = verifier(arbre)
        self.assertEqual(defauts, [], "\n".join(defauts))

    def test_l_instrument_voit_le_fichier(self):
        """Un zero n'est une absence que si l'instrument pouvait voir un 1."""
        arbre = charger(OPTIONS["racine"])
        self.assertIn(CHEMIN, arbre, "le fichier sous test n'est pas dans l'arbre lu")
        applications = {chemin[len(DOSSIER) + 1:].split("/")[0] for chemin in arbre}
        self.assertGreaterEqual(len(applications), 5, applications)


class ControlesInverses(unittest.TestCase):
    """Chaque regle voit son defaut : la mutation est appliquee a un fichier de l'arbre, et les
    defauts NOUVEAUX sont exactement ceux des regles attendues — ni une de moins (le mutant
    aurait survecu), ni une de plus (une regle tirerait a cote)."""

    def verifier_mutation(self, regles_attendues, chemin, *mutations):
        arbre = charger(OPTIONS["racine"])
        if chemin not in arbre:
            self.skipTest("le fichier %s n'est pas dans l'arbre examine" % chemin)
        for avant, _ in mutations:
            if avant not in arbre[chemin]:
                self.skipTest("l'ancre de mutation n'est pas presente dans l'arbre examine (arbre anterieur)")
        deja = set(verifier(arbre))
        for avant, apres in mutations:
            arbre[chemin] = muter(arbre[chemin], avant, apres)
        nouveaux = set(verifier(arbre)) - deja
        self.assertTrue(nouveaux, "la mutation n'a produit aucun defaut nouveau : le mutant SURVIT")
        regles = {etiquette(d) for d in nouveaux}
        self.assertEqual(regles, set(regles_attendues), "defauts nouveaux : %s" % sorted(nouveaux))

    # ---- regle 1 : le service demande

    def test_1_ancienne_interface(self):
        self.verifier_mutation(
            ("regle 1", "regle 5"), CHEMIN,
            ('GetService<ISystemLogService>().Add("SendMail", message);',
             'GetService<ILogService>().Add("SendMail", message);'))

    def test_1_interface_ancienne_sous_son_nom_qualifie(self):
        self.verifier_mutation(
            ("regle 1", "regle 5"), CHEMIN,
            ('GetService<ISystemLogService>().Add("SendMail", message);',
             'GetService<ToSic.Sxc.Services.ILogService>().Add("SendMail", message);'))

    def test_1_attendu_dans_un_commentaire(self):
        """L'appel attendu laisse dans un commentaire ne fait pas l'appel."""
        self.verifier_mutation(
            ("regle 1",), CHEMIN,
            ('GetService<ISystemLogService>().Add("SendMail", message);',
             '// GetService<ISystemLogService>().Add("SendMail", message);'))

    def test_1_service_demande_en_double(self):
        self.verifier_mutation(
            ("regle 1",), CHEMIN,
            ("var mailService = GetService<IMailService>();\n",
             "var mailService = GetService<IMailService>();\n    var journal = GetService<ISystemLogService>();\n"))

    def test_1_ecriture_de_la_plateforme_sous_un_alias(self):
        """La forme entiere de l'ecriture de la plateforme est epinglee : un alias la change."""
        self.verifier_mutation(
            ("regle 1",), CHEMIN,
            ('    GetService<ISystemLogService>().Add("SendMail", message);',
             '    var journal = GetService<ISystemLogService>();\n    journal.Add("SendMail", message);'))

    # ---- regle 2 : le message de la plateforme

    def test_2_corps_dans_le_message_de_la_plateforme(self):
        self.verifier_mutation(
            ("regle 2", "regle 4"), CHEMIN,
            ('      .AppendLine("Subject: " + subject)\n',
             '      .AppendLine("Subject: " + subject)\n      .AppendLine("Body: " + mailBody)\n'))

    def test_2_ligne_du_message_modifiee(self):
        self.verifier_mutation(
            ("regle 2",), CHEMIN,
            ('      .AppendLine("From:    " + from)\n',
             '      .AppendLine("From:    " + from + " / " + cc)\n'))

    # ---- regle 3 : le journal 2sxc

    def test_3_donnee_dans_le_log_2sxc(self):
        self.verifier_mutation(
            ("regle 3", "regle 4"), CHEMIN,
            ('    Log.Add("Get MailEngine");\n',
             '    Log.Add("Mail " + mailBody);\n'))

    def test_3_nom_dans_le_log_2sxc(self):
        self.verifier_mutation(
            ("regle 3",), CHEMIN,
            ('    Log.Add("sending...");\n', '    Log.Add("sending " + subject);\n'))

    def test_3_enregistreur_sous_un_alias_dynamique(self):
        """Un alias declare `dynamic` est suivi comme un alias declare `var`."""
        self.verifier_mutation(
            ("regle 3", "regle 4"), CHEMIN,
            ('    Log.Add("Get MailEngine");\n',
             '    Log.Add("Get MailEngine");\n    dynamic journal = Log;\n    journal.Add("corps " + mailBody);\n'))

    def test_3_enregistreur_sous_un_alias_type(self):
        """Un alias declare par son type est suivi comme un alias declare `var`."""
        self.verifier_mutation(
            ("regle 3", "regle 4"), CHEMIN,
            ('    Log.Add("Get MailEngine");\n',
             '    Log.Add("Get MailEngine");\n    ILog journal = Log;\n    journal.Add("corps " + mailBody);\n'))

    def test_3_chaine_interpolee(self):
        self.verifier_mutation(
            ("regle 3",), CHEMIN,
            ('    Log.Add("sending...");\n', '    Log.Add($"sending {subject}");\n'))

    # ---- regle 4 : le perimetre des donnees

    def test_4_donnee_du_visiteur_hors_des_lignes_autorisees(self):
        self.verifier_mutation(
            ("regle 4",), CHEMIN,
            ('    var mailEngine = CreateInstance("../../live/email-templates/" + emailTemplateFilename);\n',
             '    var mailEngine = CreateInstance("../../live/email-templates/" + emailTemplateFilename);\n'
             '    var copie = mailBody;\n'))

    def test_4_journal_de_la_plateforme_portant_le_corps(self):
        """Le corps du mail dans une ecriture de la plateforme, sous un alias : vu par les
        regles 1 (la forme epinglee a disparu) et 4 (la donnee)."""
        self.verifier_mutation(
            ("regle 1", "regle 4"), CHEMIN,
            ('    GetService<ISystemLogService>().Add("SendMail", message);',
             '    var journal = GetService<ISystemLogService>();\n    journal.Add("SendMail", "corps " + mailBody);'))

    # ---- regle 5 : toutes les applications 2sxc

    def test_5_application_jumelle(self):
        """Une autre application 2sxc qui redemande l'interface morte est vue."""
        chemin = "DNNPlatform/Portals/1/2sxc/MobiusForms5/live/api/Parts/SendMail.cs"
        self.verifier_mutation(
            ("regle 5",), chemin,
            ("// 2026-12-19: ILogService removed in 2sxc 22 (threw after the mail was sent)",
             'GetService<ILogService>().Add("SendMail", message);'))

    def test_l_instrument_voit_un_1(self):
        """L'instrument de la regle 5 sait voir un 1 : une source synthetique est vue."""
        arbre = charger(OPTIONS["racine"])
        arbre["DNNPlatform/Portals/1/2sxc/Sonde/api/Parts/X.cs"] = (
            "public class X { void F() { var s = GetService<ILogService>(); } }\n")
        defauts = [d for d in verifier(arbre) if d.startswith("regle 5") and "/Sonde/" in d]
        self.assertEqual(len(defauts), 1, defauts)


class Compilation(unittest.TestCase):
    """Compile le fichier contre les assemblages 2sxc qu'on fournit ; un mutant doit echouer."""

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
        sortie = tempfile.mkdtemp(prefix="w299-")
        commande = [OPTIONS["csc"], "/nologo", "/target:library", "/out:" + str(pathlib.Path(sortie) / "r.dll")]
        commande += self.references() + [source]
        proc = subprocess.run(commande, capture_output=True, text=True)
        shutil.rmtree(sortie, ignore_errors=True)
        return proc.returncode, proc.stdout + proc.stderr

    def test_le_fichier_compile(self):
        code, sortie = self.compiler(str(OPTIONS["racine"] / CHEMIN))
        self.assertEqual((code, "error CS" in sortie), (0, False), sortie[:800])

    def test_le_compilateur_voit_un_defaut(self):
        with tempfile.TemporaryDirectory(prefix="w299-") as dossier:
            chemin = pathlib.Path(dossier) / "mutant.cs"
            chemin.write_text(muter(lire(CHEMIN), "GetService<ISystemLogService>()",
                                    "GetService<ISystemLogServiceInconnu>()"), encoding="utf-8")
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
        setattr(Compilation, "__unittest_skip__why__", "pas de --bin-2sxc : la compilation n'est pas demandee")
    elif not OPTIONS["csc"]:
        setattr(Compilation, "__unittest_skip__", True)
        setattr(Compilation, "__unittest_skip__why__", "compilateur C# du .NET Framework introuvable")
    sys.argv = [sys.argv[0]] + reste
    resultat = unittest.main(exit=False, verbosity=2)
    return 0 if resultat.result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(principal())
