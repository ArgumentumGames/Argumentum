#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc hors ligne de la garde anti-robot du formulaire de contact (W2-80, #2642).

Le banc compile TEL QUEL `live/api/Parts/AntiRobot.cs` avec le compilateur C# 5 du cadre
.NET (csc.exe), en lui adjoignant une base `Custom.Hybrid.Code12` vide qui tient lieu de 2sxc,
puis l'exerce au travers de l'enveloppe `AntiRobot.Verdict` -- le meme appel que fait le
controleur (`CreateInstance("Parts/AntiRobot.cs").Verdict(champs, agent, module)`).

Il lit aussi le texte du controleur et des gabarits : le champ leurre porte le meme nom dans
le gabarit et dans la regle, le controleur appelle la garde, et refuse apres la trace du
protocole, avant l'enregistrement du contenu.

Chaque verification est jouee sur le texte sain (doit etre VERTE), puis sur une version mutee
de la ligne qu'elle regarde (doit etre ROUGE) : un mutant qui survit accuse le banc, pas la garde.

Les fixtures sont synthetiques -- ou, pour les deux rafales observees, les chaines aleatoires
qu'un outil a envoyees le 01/12 et le 19/12/2026 : aucun contenu personnel. Les envois reels de
la base servie ne passent PAS ici : ils ne sont joues que sur le siege, en lecture seule, par
l'option `--corpus <fichier>` ; seuls les comptages sont publies.

Sans csc.exe (machine autre que Windows) : sortie 3, « non applicable ».

    python -I tools/test_2642-w280-garde-anti-robot.py [--corpus <fichier de cas>]

Format du fichier de cas (une ligne par cas, champs separes par une tabulation, chaque valeur
en base 64 UTF-8 ; un champ ABSENT s'ecrit `-`) :
    id attendu sujet message nom courriel leurre agent
`attendu` vaut `-` (admis) ou le nom de la regle qui doit refuser.
"""
import base64
import hashlib
import os
import pathlib
import re
import subprocess
import sys

ICI = pathlib.Path(__file__).resolve().parent
RACINE = ICI.parent
APP = RACINE / "DNNPlatform" / "Portals" / "1" / "2sxc" / "MobiusForms5" / "live"
FICHIERS = {
    "garde": APP / "api" / "Parts" / "AntiRobot.cs",
    "controleur": APP / "api" / "FormController.cs",
    "gabarit": APP / "shared" / "_PotDeMiel.cshtml",
    "formulaire": APP / "_Contact Form.cshtml",
}
MODULE = 600
PRIORITE = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
CSC = pathlib.Path(os.environ.get("W280_CSC", r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"))
SORTIE_DEFAUT = RACINE / ".tmp" / "w280-banc"

BASE_2SXC = """namespace Custom { namespace Hybrid { public class Code12 { } } }
"""

HARNAIS = """using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

public static class Harnais
{
  private static string Decoder(string b64)
  {
    return b64 == "-" ? null : Encoding.UTF8.GetString(Convert.FromBase64String(b64));
  }

  public static int Main(string[] args)
  {
    Console.OutputEncoding = new UTF8Encoding(false);
    var lignes = File.ReadAllLines(args[0], Encoding.UTF8);
    foreach (var ligne in lignes)
    {
      if (ligne.Length == 0) continue;
      var f = ligne.Split('\\t');
      var champs = new Dictionary<string, object>();
      string[] cles = { "Subject", "Message", "SenderName", "SenderMail" };
      for (var i = 2; i < 6; i++)
      {
        var v = Decoder(f[i]);
        if (v != null) champs.Add(cles[i - 2], v);
      }
      var leurre = Decoder(f[6]);
      if (leurre != null) champs.Add("Website-" + args[1], leurre);
      var verdict = new AntiRobot().Verdict(champs, Decoder(f[7]), int.Parse(args[1]));
      Console.WriteLine(f[0] + "\\t" + (verdict ?? "-"));
    }
    return 0;
  }
}
"""

AGENT_NAVIGATEUR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36")
# Agent de l'outil du 19/12/2026 : celui d'un navigateur, envoye ENTRE GUILLEMETS (journal IIS ;
# temoin du 19/12 08:22Z : un agent envoye entre guillemets est journalise entre guillemets).
AGENT_ENTRE_GUILLEMETS = ('"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"')

RAFALE_19 = dict(sujet="maTiFbwuZXmJFTXdMEXE", message="zFPjjpEkWyRzZFIqv", nom="BhhQeoejqqZORhaRAsC")
RAFALE_01 = dict(sujet="oKMLZhhCXxidcVUhUBqWEr", message="mxmiFXlRckvjcIBrOrL", nom=None)
COURRIEL = "quelconque@example.com"
BONJOUR = "Bonjour, je souhaite commander deux jeux."

# (id, attendu, sujet, message, nom, courriel, leurre, agent) -- attendu = regle qui refuse, ou None
CAS = [
    # --- les deux rafales observees, telles qu'un outil les envoie (champ leurre absent) ---
    ("rafale-19-1", "message-sans-langue", RAFALE_19["sujet"], RAFALE_19["message"], RAFALE_19["nom"], COURRIEL, None, AGENT_ENTRE_GUILLEMETS),
    ("rafale-19-2", "message-sans-langue", RAFALE_19["sujet"], "  " + RAFALE_19["message"] + " \n", RAFALE_19["nom"], COURRIEL, None, AGENT_NAVIGATEUR),
    ("rafale-01-1", "message-sans-langue", RAFALE_01["sujet"], RAFALE_01["message"], RAFALE_01["nom"], COURRIEL, None, None),
    ("rafale-01-2", "message-sans-langue", RAFALE_01["sujet"], RAFALE_01["message"], RAFALE_01["nom"], COURRIEL, None, ""),
    # --- regle du champ leurre : rempli = refuse, quelle que soit la teneur du message ---
    ("leurre-rempli", "pot-de-miel", "Commande", BONJOUR, "Marie Durand", COURRIEL, "http://exemple.org/", AGENT_NAVIGATEUR),
    ("leurre-et-jeton", "pot-de-miel", RAFALE_19["sujet"], RAFALE_19["message"], RAFALE_19["nom"], COURRIEL, RAFALE_19["sujet"], AGENT_ENTRE_GUILLEMETS),
    ("leurre-espaces", None, "Commande", BONJOUR, "Marie Durand", COURRIEL, "   ", AGENT_NAVIGATEUR),
    ("leurre-vide", None, "Commande", BONJOUR, "Marie Durand", COURRIEL, "", AGENT_NAVIGATEUR),
    # --- regle de l'agent : un guillemet = refuse ; agent absent ou vide = admis ---
    ("agent-guillemets", "agent-utilisateur", "Commande", BONJOUR, "Marie Durand", COURRIEL, None, AGENT_ENTRE_GUILLEMETS),
    ("agent-guillemet-interieur", "agent-utilisateur", "Commande", BONJOUR, "Marie Durand", COURRIEL, None, 'Mozilla/5.0 (Windows NT 10.0) "x" Chrome/148.0.0.0'),
    ("agent-absent", None, "Commande", BONJOUR, "Marie Durand", COURRIEL, None, None),
    ("agent-vide", None, "Commande", BONJOUR, "Marie Durand", COURRIEL, None, ""),
    # --- frontieres de la regle du message : longueur, majuscules interieures, suite de consonnes ---
    ("jeton-12-lettres-suite-6", "message-sans-langue", "Question", "aBCDFGhijKlM", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("jeton-12-lettres-suite-3", None, "Question", "aBcdeFghijKl", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("jeton-11-lettres-suite-6", None, "Question", "aBCDFGhijKl", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("un-espace-suffit", None, "Question", RAFALE_19["message"] + " " + RAFALE_19["sujet"], "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("un-chiffre-suffit", None, "Question", RAFALE_19["message"] + "7", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("un-accent-suffit", None, "Remerciements", "Félicitations", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("majuscules-seules", None, "Remerciements", "FELICITATIONS", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("minuscules-seules", None, "Remerciements", "concatenation", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("minuscules-suite-7", None, "Remerciements", "angstschreeuw", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("initiale-seule-suite-7", None, "Remerciements", "Angstschreeuw", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    # un mot compose garde une suite de 5 consonnes ("Entschuldigung") : les majuscules interieures le protegent
    ("suite-5-une-majuscule-interieure", None, "Gruss", "VerspaetungEntschuldigung", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("suite-5-deux-majuscules-interieures", None, "Gruss", "EntschuldigungBitteHeute", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("trois-majuscules-suite-3", None, "Danke", "DankeSchonFurAlles", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("trois-majuscules-suite-4", None, "Streng", "StrengVertraulichNichtWeitersagen", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("mot-compose-casse", None, "Remerciements", "MerciBeaucoupPourTout", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    ("mot-compose-casse-2", None, "Gruss", "HerzlichWillkommen", "Un nom", COURRIEL, None, AGENT_NAVIGATEUR),
    # --- envois humains, huit langues et formes courtes : tous admis ---
    ("fr", None, "Jeu Argumentum", "Bonjour,\nEst-il encore possible de commander le jeu ?\nMerci d'avance,\nMarie", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("en", None, "Order", "Hello,\nI would like to buy two copies of the game. Is it still available?\nThanks!", "John Smith", COURRIEL, None, AGENT_NAVIGATEUR),
    ("de", None, "Bestellung", "Guten Tag,\nkönnen Sie das Spiel noch liefern? Vielen Dank und schöne Grüße", "Anna Müller", COURRIEL, None, AGENT_NAVIGATEUR),
    ("es", None, "Pedido", "Hola,\n¿Sigue disponible el juego? Muchas gracias.", "Ana García", COURRIEL, None, AGENT_NAVIGATEUR),
    ("pt", None, "Encomenda", "Olá,\ngostaria de saber se o jogo ainda está disponível. Obrigado.", "João Silva", COURRIEL, None, AGENT_NAVIGATEUR),
    ("ru", None, "Заказ", "Здравствуйте!\nПодскажите, пожалуйста, можно ли ещё заказать игру? Спасибо.", "Иван Иванов", COURRIEL, None, AGENT_NAVIGATEUR),
    ("ar", None, "طلب", "مرحباً، هل ما زالت اللعبة متاحة للطلب؟ شكراً لكم.", "محمد علي", COURRIEL, None, AGENT_NAVIGATEUR),
    ("fa", None, "سفارش", "سلام، آیا بازی هنوز برای سفارش در دسترس است؟ متشکرم.", "رضا محمدی", COURRIEL, None, AGENT_NAVIGATEUR),
    ("zh", None, "订单", "您好，请问这款游戏还能订购吗？谢谢！", "王小明", COURRIEL, None, AGENT_NAVIGATEUR),
    ("court-merci", None, "Merci", "Merci", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("court-bravo", None, "Bravo", "Bravo !", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("court-danke", None, "Danke", "Vielen Dank", "Anna Müller", COURRIEL, None, AGENT_NAVIGATEUR),
    ("court-test", None, "Test", "test", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("message-vide", None, "Bonjour", "", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("message-absent", None, "Bonjour", None, "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("rien-que-des-majuscules", None, "MERCI", "MERCI BEAUCOUP POUR CE JEU, MES ELEVES ADORENT", "MARIE DURAND", COURRIEL, None, AGENT_NAVIGATEUR),
    ("lien-seul", None, "Question", "https://exemple.org/une-page?argumentum=1", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("courriel-seul", None, "Question", "quelquun@exemple.org", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("telephone-seul", None, "Rappel", "0612345678", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("reference-chiffree", None, "Commande", "RefABXQRTZKLMNPQR1234", "Marie Durand", COURRIEL, None, AGENT_NAVIGATEUR),
    ("nom-compose-casse", None, "Commande", BONJOUR, "JeanPierreDeLaFontaine", COURRIEL, None, AGENT_NAVIGATEUR),
    ("sujet-compose-casse", None, "UtilisationDeVotreJeuDansUnSpectacle", "Bonjour, puis-je utiliser votre jeu dans un spectacle ?", "Claire Martin", COURRIEL, None, AGENT_NAVIGATEUR),
    ("long", None, "Utilisation de votre jeu en classe",
     "Bonjour,\n" + "Je suis enseignant et j'aimerais utiliser le jeu avec mes élèves de terminale. " * 6
     + "\nAvez-vous un tarif pour les établissements ?\nCordialement,\nPierre",
     "Pierre Martin", COURRIEL, None, AGENT_NAVIGATEUR),
]

# Mutations de la garde : (nom, texte a remplacer, remplacement, None). Un mutant est tue des qu'UNE
# fixture s'ecarte de son attendu -- qu'il oublie de refuser ou qu'il refuse a tort.
MUTATIONS = [
    ("sans-regle-du-leurre",
     "    if (EstRempli(Valeur(champs, nomDuLeurre))) return ReglePotDeMiel;\n", "", None),
    ("sans-regle-du-message",
     "    if (EstJetonAleatoire(Valeur(champs, \"Message\"))) return RegleMessageSansLangue;\n", "", None),
    ("sans-regle-de-l-agent",
     "    if (agentUtilisateur != null && agentUtilisateur.IndexOf('\"') >= 0) return RegleAgentUtilisateur;\n", "", None),
    ("suite-de-consonnes-99",
     "public const int SuiteMinimaleDeConsonnes = 5;", "public const int SuiteMinimaleDeConsonnes = 99;", None),
    ("suite-de-consonnes-4",
     "public const int SuiteMinimaleDeConsonnes = 5;", "public const int SuiteMinimaleDeConsonnes = 4;", None),
    ("longueur-99",
     "public const int LongueurMinimaleDuMessage = 12;", "public const int LongueurMinimaleDuMessage = 99;", None),
    ("majuscules-interieures-1",
     "public const int MajusculesInterieuresMinimales = 3;", "public const int MajusculesInterieuresMinimales = 1;", None),
    ("majuscules-interieures-99",
     "public const int MajusculesInterieuresMinimales = 3;", "public const int MajusculesInterieuresMinimales = 99;", None),
    ("leurre-toujours-rempli",
     "    return !string.IsNullOrEmpty((texte ?? \"\").Trim());\n", "    return true;\n", None),
    ("agent-vide-refuse",
     "    if (agentUtilisateur != null && agentUtilisateur.IndexOf('\"') >= 0) return RegleAgentUtilisateur;\n",
     "    if (string.IsNullOrEmpty(agentUtilisateur)) return RegleAgentUtilisateur;\n", None),
    ("pas-de-casse-melee",
     "    return minuscules > 0 && majusculesInterieures >= MajusculesInterieuresMinimales\n"
     "      && suiteMaximale >= SuiteMinimaleDeConsonnes;\n",
     "    return suiteMaximale >= SuiteMinimaleDeConsonnes;\n", None),
    ("guillemets-autorises",
     "    if (agentUtilisateur != null && agentUtilisateur.IndexOf('\"') >= 0) return RegleAgentUtilisateur;\n",
     "    if (agentUtilisateur == null) return RegleAgentUtilisateur;\n", None),
    ("message-non-tronque",
     "    var t = texte.Trim();\n", "    var t = texte;\n", None),
]

# Mutations du texte (controleur, gabarits) : (nom, fichier, texte a remplacer, remplacement, verification qui doit rougir)
MUTATIONS_TEXTE = [
    ("gabarit-autre-nom", "gabarit", 'var nom = "Website-" + CmsContext.Module.Id;',
     'var nom = "SiteWeb-" + CmsContext.Module.Id;', "le gabarit et la garde nomment le meme champ"),
    ("gabarit-champ-obligatoire", "gabarit", 'tabindex="-1" autocomplete="off"',
     'tabindex="-1" autocomplete="off" required', "le gabarit declare un champ texte, sans obligatoire"),
    ("formulaire-sans-leurre", "formulaire", '    @Html.Partial("shared/_PotDeMiel.cshtml")\n', "",
     "le gabarit du formulaire inclut le champ leurre"),
    ("controleur-sans-appel", "controleur",
     'CreateInstance("Parts/AntiRobot.cs").Verdict(contactFormRequest, AgentUtilisateur(), CmsContext.Module.Id)',
     "null", "le controleur appelle la garde par CreateInstance, comme le reCAPTCHA"),
    ("controleur-sans-refus", "controleur",
     "      throw new HttpResponseException(System.Net.HttpStatusCode.BadRequest);\n", "",
     "le controleur refuse apres la trace du protocole, avant l'enregistrement du contenu"),
    ("controleur-sans-trace-avant-refus", "controleur",
     '    App.Data.Create("SystemProtocol", contactFormRequest);\n', "",
     "le controleur refuse apres la trace du protocole, avant l'enregistrement du contenu"),
    ("controleur-sans-titre-de-refus", "controleur",
     '    if(regleAntiRobot != null) contactFormRequest["Title"] = "Refus anti-robot (" + regleAntiRobot + ") " + DateTime.Now.ToString("s");\n',
     "", "le controleur marque le titre du refus"),
]

APPEL = 'CreateInstance("Parts/AntiRobot.cs").Verdict(contactFormRequest, AgentUtilisateur(), CmsContext.Module.Id)'
TRACE = 'App.Data.Create("SystemProtocol", contactFormRequest);'
REFUS = "throw new HttpResponseException(System.Net.HttpStatusCode.BadRequest);"
CONTENU = "App.Data.Create(workflow.ContentType, contactFormRequest);"


def contrat(textes):
    """Verifications de texte : liste (nom, conforme). Un texte absent rend la verification fausse."""
    garde, gabarit, controleur, formulaire = (textes[k] for k in ("garde", "gabarit", "controleur", "formulaire"))
    prefixe = re.search(r'public const string PrefixeDuLeurre = "([^"]+)";', garde)
    nom_du_gabarit = re.search(r'var nom = "([^"]+)" \+ CmsContext\.Module\.Id;', gabarit)
    memes_noms = (prefixe is not None and nom_du_gabarit is not None
                  and prefixe.group(1) + "-" == nom_du_gabarit.group(1))
    ordre_valide = all(morceau in controleur for morceau in (TRACE, REFUS, CONTENU)) and \
        controleur.index(TRACE) < controleur.index(REFUS) < controleur.index(CONTENU)
    return [
        ("la garde declare le prefixe du leurre", prefixe is not None),
        ("le gabarit compose le nom du leurre avec l'identifiant du module", nom_du_gabarit is not None),
        ("le gabarit et la garde nomment le meme champ", memes_noms),
        ("le gabarit declare un champ texte, sans obligatoire",
         'type="text"' in gabarit and "required" not in gabarit),
        ("le gabarit declare le champ hors ecran et silencieux",
         'aria-hidden="true"' in gabarit and "left:-10000px" in gabarit and 'tabindex="-1"' in gabarit),
        ("le controleur appelle la garde par CreateInstance, comme le reCAPTCHA", APPEL in controleur),
        ("le controleur refuse apres la trace du protocole, avant l'enregistrement du contenu", ordre_valide),
        ("le controleur marque le titre du refus",
         '"Refus anti-robot (" + regleAntiRobot + ") "' in controleur),
        ("le gabarit du formulaire inclut le champ leurre",
         'Html.Partial("shared/_PotDeMiel.cshtml")' in formulaire),
    ]


def b64(texte):
    return "-" if texte is None else base64.b64encode(texte.encode("utf-8")).decode("ascii")


def ecrire_cas(chemin, cas):
    lignes = ["\t".join([c[0], c[1] or "-"] + [b64(v) for v in c[2:]]) for c in cas]
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="\n")


def lire_cas(chemin):
    """Lit un fichier de cas exterieur (option --corpus) ; les valeurs ne sont jamais affichees."""
    cas = []
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        if not ligne.strip():
            continue
        f = ligne.split("\t")
        valeurs = [None if v == "-" else base64.b64decode(v).decode("utf-8") for v in f[2:]]
        cas.append((f[0], None if f[1] == "-" else f[1]) + tuple(valeurs))
    return cas


def compiler(sortie, garde, nom):
    """Compile le harnais + la base vide + la garde (telle quelle) avec csc.exe ; None si refuse."""
    harnais = sortie / "Harnais.cs"
    base = sortie / "Base2sxc.cs"
    cible = sortie / (nom + ".exe")
    harnais.write_text(HARNAIS, encoding="utf-8", newline="\n")
    base.write_text(BASE_2SXC, encoding="utf-8", newline="\n")
    cmd = [str(CSC), "/nologo", "/warn:0", "/target:exe", "/out:" + str(cible), str(harnais), str(base), str(garde)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, creationflags=PRIORITE)
    if proc.returncode != 0 or not cible.exists():
        return None, (proc.stdout + proc.stderr).strip()
    return cible, ""


def jouer(executable, cas, sortie):
    fichier = sortie / "cas.tsv"
    ecrire_cas(fichier, cas)
    proc = subprocess.run([str(executable), str(fichier), str(MODULE)], capture_output=True, text=True,
                          encoding="utf-8", timeout=180, creationflags=PRIORITE)
    verdicts = {}
    for ligne in proc.stdout.splitlines():
        f = ligne.split("\t")
        if len(f) == 2:
            verdicts[f[0]] = None if f[1] == "-" else f[1]
    return verdicts, proc.returncode, proc.stderr


def main():
    arguments = sys.argv[1:]
    corpus = None
    i = 0
    while i < len(arguments):
        if arguments[i] == "--corpus" and i + 1 < len(arguments):
            corpus = pathlib.Path(arguments[i + 1])
            i += 2
        else:
            raise SystemExit("argument inconnu : " + arguments[i])

    if not CSC.exists():
        print("NON APPLICABLE : compilateur C# 5 introuvable (" + str(CSC) + ") ; positionner W280_CSC.")
        return 3
    for cle, fichier in FICHIERS.items():
        if not fichier.exists():
            print("ROUGE : fichier absent : " + fichier.name)
            return 1
    textes = {cle: fichier.read_text(encoding="utf-8") for cle, fichier in FICHIERS.items()}

    sortie = SORTIE_DEFAUT
    sortie.mkdir(parents=True, exist_ok=True)
    rapport, vert = [], True

    # 1. verifications de texte, sur les fichiers sains
    rapport.append("[1] Contrat de texte (%d verifications)" % len(contrat(textes)))
    sains = dict(textes)
    for nom, ok in contrat(textes):
        rapport.append("  %s  %s" % ("VERTE" if ok else "ROUGE", nom))
        vert = vert and ok

    # 2. chaque verification de texte, sur une version mutee de la ligne qu'elle regarde
    rapport.append("[2] Mutations du texte (%d) : chacune doit faire rougir sa verification" % len(MUTATIONS_TEXTE))
    for nom, cle, aiguille, remplacement, visee in MUTATIONS_TEXTE:
        if textes[cle].count(aiguille) != 1:
            rapport.append("  ROUGE  %s : cible introuvable ou non unique (%d)" % (nom, textes[cle].count(aiguille)))
            vert = False
            continue
        empoisonne = dict(textes)
        empoisonne[cle] = textes[cle].replace(aiguille, remplacement)
        rougit = [n for n, ok in contrat(empoisonne) if not ok]
        ok = visee in rougit
        rapport.append("  %s  %s : %s" % ("VERTE" if ok else "ROUGE", nom, "vu" if ok else "INVISIBLE"))
        vert = vert and ok

    # 3. la garde saine sur les fixtures : tout conforme
    rapport.append("[3] Garde saine sur %d fixtures (compilateur C# 5)" % len(CAS))
    executable, erreur = compiler(sortie, FICHIERS["garde"], "Banc_garde")
    if executable is None:
        rapport.append("  ROUGE  compilation refusee : " + erreur[:600])
        vert = False
    else:
        verdicts, code, err = jouer(executable, CAS, sortie)
        non_conformes = [c for c in CAS if verdicts.get(c[0]) != c[1]]
        ok = not non_conformes and code == 0
        rapport.append("  %s  %d/%d verdicts conformes (code de sortie %d)"
                       % ("VERTE" if ok else "ROUGE", len(CAS) - len(non_conformes), len(CAS), code))
        for c in non_conformes:
            rapport.append("    %s : attendu %s, obtenu %s" % (c[0], c[1] or "admis", verdicts.get(c[0], "?") or "admis"))
        if err.strip():
            rapport.append("    stderr : " + err.strip()[:300])
        vert = vert and ok

    # 4. mutants de la garde : chacun doit etre tue par au moins une fixture
    rapport.append("[4] Mutants de la garde (%d) : chacun doit etre tue" % len(MUTATIONS))
    for nom, aiguille, remplacement, _ in MUTATIONS:
        if textes["garde"].count(aiguille) != 1:
            rapport.append("  ROUGE  %s : cible introuvable ou non unique (%d)" % (nom, textes["garde"].count(aiguille)))
            vert = False
            continue
        mutant = sortie / ("Mutant_" + nom + ".cs")
        mutant.write_text(textes["garde"].replace(aiguille, remplacement), encoding="utf-8", newline="\n")
        executable_m, erreur = compiler(sortie, mutant, "Banc_" + nom)
        if executable_m is None:
            rapport.append("  ROUGE  %s : ne compile pas (%s)" % (nom, erreur[:200]))
            vert = False
            continue
        verdicts_m, _, _ = jouer(executable_m, CAS, sortie)
        tues = [c[0] for c in CAS if verdicts_m.get(c[0]) != c[1]]
        rapport.append("  %s  %s : %s%s" % ("VERTE" if tues else "ROUGE", nom, "tue" if tues else "SURVIT",
                                             " par " + ", ".join(tues[:4]) if tues else ""))
        vert = vert and bool(tues)

    # 5. corpus exterieur (optionnel) : comptages seuls
    if corpus is not None:
        rapport.append("[5] Corpus exterieur %s : comptages seuls, aucune valeur affichee" % corpus.name)
        if executable is None:
            rapport.append("  NON JOUE : la garde saine n'a pas compile")
            vert = False
        else:
            externes = lire_cas(corpus)
            verdicts_x, code_x, _ = jouer(executable, externes, sortie)
            comptes = {}
            for c in externes:
                cle = (str(c[1]), str(verdicts_x.get(c[0], "absent")))
                comptes[cle] = comptes.get(cle, 0) + 1
            conforme = code_x == 0 and all(verdicts_x.get(c[0]) == c[1] for c in externes)
            rapport.append("  %s  code de sortie %d ; attendu -> obtenu : nombre"
                           % ("VERTE" if conforme else "ROUGE", code_x))
            for (attendu, obtenu), n in sorted(comptes.items()):
                rapport.append("    %-22s -> %-22s : %d" % (attendu, obtenu, n))
            vert = vert and conforme

    print("\n".join(rapport))
    print("BANC " + ("VERT" if vert else "ROUGE"))
    return 0 if vert else 1


if __name__ == "__main__":
    sys.exit(main())
