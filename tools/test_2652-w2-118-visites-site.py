#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc hors ligne de tools/2652-w2-118-visites-site.py (W2-118, #2652) : verifications + mutants.

Ce banc regarde
---------------
1. LA REGLE, palier par palier, sur des journaux W3C synthetiques : un lecteur qui charge ses
   feuilles de style est compte ; un robot, un user-agent incomplet, un aspirateur qui ne prend
   que le HTML, un client mecanique (trois langues, cinq requetes de scanner, cent cinquante
   pages) et un rendu incomplet ne le sont pas ; le cache chaud d'un client qui revient passe ;
   deux navigateurs derriere la meme adresse ne se pretent pas leurs ressources ; une page sans
   parametre `language` est lue en francais ; une page de connexion n'est pas une lecture ; au
   premier palier, un robot porte le nom d'une messagerie (Twitterbot, Slackbot) ou non : il est
   un robot, et un lien ouvert dans une application (Slack/4.0, WhatsApp/2.19) est compte a part.
2. LE TEMOIN : une visite faite expres se retrouve dans le tableau, et celle qui n'a pas charge
   ses ressources dit a quel palier elle s'arrete.
3. LES CODES DE SORTIE : 0 rendu, 2 journaux illisibles, 3 si une adresse allait sortir.
4. LA GARDE : aucune adresse ne sort -- ni d'un referent, ni d'un marqueur ; une adresse qui
   devrait sortir fait sortir l outil en 3, sans rien ecrire.
5. LES MUTANTS : chaque ligne de la regle est remplacee une fois dans une copie en memoire de
   l'outil, et le controle nomme doit la voir. Un mutant que rien ne voit est signale ; un mutant
   tue par un plantement n'est pas compte ; un mutant dont le texte ne figure plus dans l'outil
   n'a pas ete joue -- il met le banc en rouge, il ne compte pas pour une mise a mort.

Un temoin rouge => les mutants ne sont pas juges : un « tue » par des controles rouges ne prouve
rien. Std-lib seule, hors ligne, aucun journal reel, aucun reseau. Sortie : 0 si tout est vert.

Les adresses des journaux synthetiques sont construites, jamais ecrites en clair (AGENTS.md §6 :
aucune adresse dans un diff) ; ce sont des adresses de documentation (RFC 5737).
"""

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest

OUTIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "2652-w2-118-visites-site.py")

ENTETE = ("#Fields: date time s-ip cs-method cs-uri-stem cs-uri-query s-port cs-username c-ip "
          "cs(User-Agent) cs(Referer) sc-status sc-substatus sc-win32-status cs-bytes cs-bytes time-taken")

NAVIGATEUR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/%s Safari/537.36" % ".".join(("131", "0", "0", "0")))
ROBOT = "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)"
INCOMPLET = "Mozilla/5.0"
LECTURE = "/Default.aspx"
PAGE_ACCUEIL = "TabId=138&language=fr-FR"
GOOGLE = "https://www.google.com/"
SERVEUR = ".".join(str(n) for n in (192, 0, 2, 1))   # adresse de documentation, construite
IPV6_DOC = ":".join(("2001", "db8", "", "1"))         # idem, en IPv6


def adresse(n):
    """Une adresse client de documentation (RFC 5737), construite : jamais ecrite en clair."""
    return ".".join(str(x) for x in (198, 51, 100, n))


def ligne(jour, ip, chemin, ua=NAVIGATEUR, requete="-", referer="-", statut="200", heure="10:00:00",
          methode="GET"):
    ref = referer if referer == "-" else '"' + referer + '"'
    return "%s %s %s %s %s %s 443 - %s \"%s\" %s %s 0 0 500 40000 100" % (
        jour, heure, SERVEUR, methode, chemin, requete, ip, ua.replace(" ", "+"), ref, statut)


def ressources(ip, n, jour="2026-10-05", ua=NAVIGATEUR):
    """n ressources statiques chargees par un client."""
    return [ligne(jour, ip, "/Resources/Styles/feuille%d.css" % i, ua, heure="10:00:%02d" % (1 + i))
            for i in range(n)]


class MutationNonPortee(Exception):
    """La mutation ne porte sur aucun texte de l'outil : elle n'a pas ete jouee.

    Elle ne doit JAMAIS etre comptee comme une mise a mort : un mutant jamais joue ne prouve
    rien, et une `AssertionError` de chargement se confondait avec l'echec du controle.
    """


def charger(mutations=()):
    """Charge l'outil, au besoin mute : chaque mutation doit porter sur un texte unique."""
    with io.open(OUTIL, encoding="utf-8") as f:
        source = f.read()
    for ancien, nouveau in mutations:
        if source.count(ancien) != 1:
            raise MutationNonPortee("mutation portee par %d occurrences, une attendue : %r" % (
                source.count(ancien), ancien[:60]))
        source = source.replace(ancien, nouveau)
    espace = {"__name__": "outil_w2_118", "__file__": OUTIL}
    exec(compile(source, OUTIL, "exec"), espace)
    return espace


def journal(lignes, entete=ENTETE, nom="u_ex261005.log"):
    """Un dossier de journaux synthetiques. Rend le dossier."""
    dossier = tempfile.mkdtemp(prefix="w2-118-")
    with io.open(os.path.join(dossier, nom), "w", encoding="utf-8", newline="\n") as f:
        f.write("#Software: Microsoft Internet Information Services 10.0\n")
        if entete:
            f.write(entete + "\n")
        for l in lignes:
            f.write(l + "\n")
    return dossier


def jouer(mod, dossier, *options):
    sortie, erreurs = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreurs):
        code = mod["main"](list(options) + ["--dossier", dossier])
    return code, sortie.getvalue(), erreurs.getvalue()


def json_de(mod, dossier, *options):
    code, sortie, erreurs = jouer(mod, dossier, "--json", *options)
    assert code == 0, "code %s : %s" % (code, erreurs)
    return json.loads(sortie)


def enleve(dossier):
    """Retire le dossier de travail, fichiers nommes : jamais de suppression recursive."""
    for nom in os.listdir(dossier):
        os.remove(os.path.join(dossier, nom))
    os.rmdir(dossier)


RE_V4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")


# --------------------------------------------------------------------------- controles (noms des mutants)

def controle_lecteur_compte(mod):
    """Un lecteur : sa page et ses feuilles de style, il est compte une fois."""
    d = journal([ligne("2026-10-05", adresse(1), LECTURE, requete=PAGE_ACCUEIL, referer=GOOGLE)]
                + ressources(adresse(1), 12))
    try:
        j = json_de(mod, d)
    finally:
        enleve(d)
    m = j["mois"]["2026-10"]
    assert m["visites"] == 1, m
    assert m["clients"] == 1, m
    assert m["par_langue"] == {"fr": 1}, m
    assert m["par_origine"] == {"google.com": 1}, m
    assert m["par_page"] == {"TabId=138 (accueil)": 1}, m
    assert m["par_categorie"] == {"lecture": 1}, m


def controle_statut_200(mod):
    """Seul un 200 est une visite : un 404, un 301, un 500 ne le sont pas."""
    ip = adresse(2)
    l = [ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL, statut="404", heure="09:00:00"),
         ligne("2026-10-05", ip, LECTURE, requete="TabId=148&language=fr-FR", statut="301", heure="09:00:01"),
         ligne("2026-10-05", ip, LECTURE, requete="TabId=150&language=fr-FR", statut="500", heure="09:00:02"),
         ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL, heure="09:00:03")] + ressources(ip, 12)
    d = journal(l)
    try:
        m = json_de(mod, d)["mois"]["2026-10"]
        assert m["visites"] == 1, m
        assert m["par_page"] == {"TabId=138 (accueil)": 1}, m
        _, texte, _ = jouer(mod, d)
        assert "| 2026-10 | 1 | 1 | 1 | 1 | 1 | **1** | 1 |" in texte, texte
    finally:
        enleve(d)


def controle_robot_non_compte(mod):
    ip = adresse(3)
    d = journal([ligne("2026-10-05", ip, LECTURE, ROBOT, PAGE_ACCUEIL)] + ressources(ip, 12, ua=ROBOT))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 0
        _, texte, _ = jouer(mod, d)
        assert "| 2026-10 | 1 | 0 | 0 | 0 | 0 | **0** | 0 |" in texte, texte
    finally:
        enleve(d)


def controle_user_agent_incomplet(mod):
    ip = adresse(4)
    d = journal([ligne("2026-10-05", ip, LECTURE, INCOMPLET, PAGE_ACCUEIL)] + ressources(ip, 12, ua=INCOMPLET))
    try:
        _, texte, _ = jouer(mod, d)
        assert "| 2026-10 | 1 | 1 | 0 | 0 | 0 | **0** | 0 |" in texte, texte
    finally:
        enleve(d)


def controle_aspirateur_leger(mod):
    """Un client qui prend le HTML sans aucune ressource : arrete au palier 3."""
    d = journal([ligne("2026-10-05", adresse(5), LECTURE, requete=PAGE_ACCUEIL)])
    try:
        _, texte, _ = jouer(mod, d)
        assert "| 2026-10 | 1 | 1 | 1 | 0 | 0 | **0** | 0 |" in texte, texte
    finally:
        enleve(d)


def controle_rendu_incomplet(mod):
    """Trois feuilles : pas un rendu complet a 10, un rendu complet a 3."""
    ip = adresse(6)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)] + ressources(ip, 3))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 0
        assert json_de(mod, d, "--seuil", "3")["mois"]["2026-10"]["visites"] == 1
        _, texte, _ = jouer(mod, d)
        assert "| 2026-10 | 1 | 0 | 0 | 0 | 0 |" in texte, texte   # sensibilite : seuils 1, 5, 10, 20, 30
    finally:
        enleve(d)


def controle_cache_chaud(mod):
    """Un lecteur qui revient le lendemain, cache chaud (aucune ressource ce jour-la) : compte."""
    ip = adresse(7)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)] + ressources(ip, 12)
                + [ligne("2026-10-06", ip, LECTURE, requete="TabId=152&language=fr-FR",
                         referer="https://www.argumentum.games/Default.aspx?TabId=138")])
    try:
        j = json_de(mod, d)
        assert sorted(j["mois"]) == ["2026-10"], j
        assert j["mois"]["2026-10"]["visites"] == 2, j
        # dans un autre mois, le meme client repart de zero : octobre ne rechauffe pas novembre
        d2 = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)] + ressources(ip, 12)
                     + [ligne("2026-11-06", ip, LECTURE, requete=PAGE_ACCUEIL)])
        try:
            j = json_de(mod, d2)
            assert sorted(j["mois"]) == ["2026-10", "2026-11"], j
            assert j["mois"]["2026-10"]["visites"] == 1, j
            assert j["mois"]["2026-11"]["visites"] == 0, j
        finally:
            enleve(d2)
    finally:
        enleve(d)


def controle_client_porte_user_agent(mod):
    """Derriere une meme adresse : le lecteur charge ses feuilles, l'aspirateur n'en charge aucune."""
    ip = adresse(8)
    autre = NAVIGATEUR.replace(".".join(("131", "0", "0", "0")), ".".join(("130", "0", "0", "0")))
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL),
                 ligne("2026-10-05", ip, LECTURE, autre, requete="TabId=148&language=fr-FR", heure="11:00:00")]
                + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 1
    finally:
        enleve(d)


def controle_trois_langues(mod):
    ip = adresse(9)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete="TabId=138&language=%s" % lg, heure="10:00:0%d" % i)
                 for i, lg in enumerate(("fr-FR", "en-US", "de-DE"))] + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 0
    finally:
        enleve(d)


def controle_cinq_scanner(mod):
    ip = adresse(10)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)]
                + [ligne("2026-10-05", ip, "/wp-login.php", statut="404", heure="09:00:0%d" % i) for i in range(5)]
                + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 0
    finally:
        enleve(d)


def controle_cent_cinquante_pages(mod):
    ip = adresse(11)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete="TabId=%d&language=fr-FR" % (100 + i),
                       heure="10:%02d:%02d" % (i // 60, i % 60)) for i in range(150)] + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 0
    finally:
        enleve(d)


def controle_langue_par_defaut(mod):
    """Sans parametre `language`, la page est en francais ; le reste se lit dans l'URL."""
    a, b = adresse(12), adresse(13)
    d = journal([ligne("2026-10-05", a, LECTURE, requete="TabId=138"),
                 ligne("2026-10-05", a, "/fallacies/fallacies.html", heure="10:02:00"),
                 ligne("2026-10-05", b, LECTURE, requete="TabId=138&language=pt-BR", heure="10:03:00"),
                 ligne("2026-10-05", b, "/fallacies_zh.html", heure="10:04:00")]
                + ressources(a, 12) + ressources(b, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["par_langue"] == {
            "fr": 1, "pt": 1, "zh": 1, "(sans langue)": 1}
    finally:
        enleve(d)


def controle_exclure_une_trace(mod):
    """`--exclure` retire les requetes marquees -- documents ET ressources -- et rien d'autre.

    Une verification laisse des traces dans les journaux. Ici trois clients derriere la meme
    adresse (trois user-agents) rendent chacun une page : sans option, 3 visites ; avec un
    marqueur, 2 ; avec les deux, il ne reste que le lecteur.
    """
    a = adresse(28)
    trace_un = NAVIGATEUR + " w2-118-trace-un"
    trace_deux = NAVIGATEUR + " w2-118-trace-deux"
    d = journal([ligne("2026-10-05", a, LECTURE, requete=PAGE_ACCUEIL)] + ressources(a, 12)
                + [ligne("2026-10-05", a, LECTURE, trace_un, requete="TabId=148&language=fr-FR",
                         heure="11:00:00")] + ressources(a, 12, ua=trace_un)
                + [ligne("2026-10-05", a, LECTURE, trace_deux, requete="TabId=152&language=fr-FR",
                         heure="12:00:00")] + ressources(a, 12, ua=trace_deux))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 3
        assert json_de(mod, d, "--exclure", "w2-118-trace-un")["mois"]["2026-10"]["visites"] == 2
        j = json_de(mod, d, "--exclure", "w2-118-trace-un", "--exclure", "w2-118-trace-deux")
        m = j["mois"]["2026-10"]
        assert (m["visites"], m["par_page"]) == (1, {"TabId=138 (accueil)": 1}), m
        # un marqueur absent ne retire rien
        assert json_de(mod, d, "--exclure", "marqueur-absent")["mois"]["2026-10"]["visites"] == 3
        # et le tableau dit combien il a retire : un compte qui ne s'imprime pas est un compte muet
        assert json_de(mod, d, "--exclure", "w2-118-trace-un")["exclues"] == 13
        _, texte, _ = jouer(mod, d, "--exclure", "w2-118-trace-un")
        assert "13 requete(s) de trace de verification exclue(s) par --exclure" in texte, texte
    finally:
        enleve(d)


def controle_etendue_des_journaux(mod):
    """Le tableau dit d'abord ce que couvrent les journaux : fichiers, volume, premier et dernier
    jour, et les jours qui ne portent aucune ligne -- en plages."""
    a = adresse(27)
    d = journal([ligne("2026-10-05", a, LECTURE, requete=PAGE_ACCUEIL)] + ressources(a, 12)
                + [ligne("2026-10-06", a, LECTURE, requete="TabId=152&language=fr-FR", heure="09:00:00"),
                   ligne("2026-10-09", a, LECTURE, requete="TabId=150&language=fr-FR", heure="09:00:00")])
    try:
        j = json_de(mod, d)["journaux"]
        assert (j["fichiers"], j["premier_jour"], j["dernier_jour"], j["jours_couverts"]) == (
            1, "2026-10-05", "2026-10-09", 3), j
        assert j["jours_sans_ligne"] == ["2026-10-07", "2026-10-08"], j
        assert j["octets"] > 0, j
        _, texte, _ = jouer(mod, d)
        assert ("des lignes du 2026-10-05 au 2026-10-09, sur 3 jour(s) ; 2 jour(s) sans aucune ligne "
                "entre les deux (2026-10-07 a 2026-10-08).") in texte, texte
        # deux plages separees
        d2 = journal([ligne("2026-10-05", a, LECTURE, requete=PAGE_ACCUEIL),
                      ligne("2026-10-07", a, LECTURE, requete=PAGE_ACCUEIL, heure="09:00:00"),
                      ligne("2026-10-11", a, LECTURE, requete=PAGE_ACCUEIL, heure="09:00:00")])
        try:
            assert json_de(mod, d2)["journaux"]["jours_sans_ligne"] == [
                "2026-10-06", "2026-10-08", "2026-10-09", "2026-10-10"]
            _, texte, _ = jouer(mod, d2)
            assert "4 jour(s) sans aucune ligne entre les deux (2026-10-06, 2026-10-08 a 2026-10-10)" in texte, texte
        finally:
            enleve(d2)
        # un seul jour : aucune ligne « sans ligne »
        d3 = journal([ligne("2026-10-05", a, LECTURE, requete=PAGE_ACCUEIL)])
        try:
            assert json_de(mod, d3)["journaux"]["jours_sans_ligne"] == []
            _, texte, _ = jouer(mod, d3)
            assert "sur 1 jour(s)." in texte and "sans aucune ligne" not in texte, texte
        finally:
            enleve(d3)
        # le filtre --mois ne change pas l'etendue : elle decrit les journaux, pas le mois choisi
        assert json_de(mod, d, "--mois", "2026-10")["journaux"] == j
    finally:
        enleve(d)


def controle_chemin_par_defaut(mod):
    """Le dossier par defaut est un chemin absolu, jamais `C:inetpub` (relatif au lecteur).

    Le defaut est construit a partir de la racine, quel que soit le systeme : la CI joue ce
    banc sous Linux, ou `os.path.join` ne reproduit pas le piege de Windows. Le piege lui-meme
    est verifie ici sous la forme qui compte partout : la racine et `inetpub` sont separes.
    """
    for racine in ("Z:", "Z:\\", "/var/log"):
        chemin = mod["chemin_journaux"](racine, 2)
        assert chemin == racine.rstrip("\\/") + "/inetpub/logs/LogFiles/W3SVC2", chemin
        assert not re.match(r"^[A-Za-z]:[^/]", chemin), "chemin relatif a la racine du lecteur : %r" % chemin
    # et le defaut reel, quand la machine donne sa racine
    racine = os.environ.get("SystemDrive")
    if not racine:
        try:
            mod["chemin_par_defaut"](2)
        except mod["JournauxIllisibles"]:
            return
        raise AssertionError("sans SystemDrive, le dossier par defaut devrait etre inconnu")
    chemin = mod["chemin_par_defaut"](2)
    assert chemin.endswith("/inetpub/logs/LogFiles/W3SVC2"), chemin
    if os.name == "nt":
        assert os.path.isabs(chemin), "chemin relatif : %r" % chemin


def controle_connexion_pas_lecture(mod):
    """Connexion, erreur, administration et lecture sont quatre categories ; aucune des trois
    premieres n'est une lecture.

    L'onglet d'administration demande avec `ctl=Login` (ce qu'un visiteur non connecte recoit)
    reste une page d'administration : il ne passe pas a la categorie « connexion ».
    """
    ip = adresse(14)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete="TabId=163&ctl=login&returnurl=%2fDefault.aspx"),
                 ligne("2026-10-05", ip, LECTURE, requete="TabId=141", heure="10:02:00"),
                 ligne("2026-10-05", ip, LECTURE, requete="TabId=20", heure="10:03:00"),
                 ligne("2026-10-05", ip, LECTURE, requete="TabId=20&ctl=Login&portalid=0", heure="10:03:30"),
                 ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL, heure="10:04:00")] + ressources(ip, 12))
    try:
        m = json_de(mod, d)["mois"]["2026-10"]
        assert m["visites"] == 5, m
        assert m["par_categorie"] == {"connexion": 1, "erreur": 1, "administration": 2, "lecture": 1}, m
        assert m["par_page"] == {"TabId=138 (accueil)": 1}, m
        _, texte, _ = jouer(mod, d)
        assert "administration 2, connexion 1, erreur 1, lecture 1" in texte, texte
    finally:
        enleve(d)


def controle_referent_adresse_masquee(mod):
    ip = adresse(15)
    referent = "http://%s/page.html" % ".".join(str(n) for n in (203, 0, 113, 9))
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL, referer=referent)] + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["par_origine"] == {"(hote masque)": 1}
    finally:
        enleve(d)


def controle_origines(mod):
    ip = adresse(16)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL, referer=GOOGLE),
                 ligne("2026-10-05", ip, LECTURE, requete="TabId=152&language=fr-FR",
                       referer="https://www.argumentum.games/Default.aspx", heure="10:01:00"),
                 ligne("2026-10-05", ip, LECTURE, requete="TabId=150&language=fr-FR", heure="10:02:00"),
                 ligne("2026-10-05", ip, LECTURE, requete="TabId=151&language=fr-FR",
                       referer="https://mail.google.co.uk/mail/u/0/", heure="10:03:00"),
                 ligne("2026-10-05", ip, LECTURE, requete="TabId=169&language=fr-FR",
                       referer="android-app://com.slack/", heure="10:04:00")] + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["par_origine"] == {
            "google.com": 1, "interne": 1, "direct": 1, "google.co.uk": 1, "application android": 1}
    finally:
        enleve(d)


def controle_champs_cites(mod):
    """Le user-agent entre guillemets (format IIS) se lit comme celui encode en plus."""
    ip = adresse(17)
    brut = ligne("2026-10-05", ip, LECTURE, requete="TabId=152&language=fr-FR", heure="10:05:00")
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL), brut.replace("+", " ")]
                + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 2
    finally:
        enleve(d)


def controle_garde_referent(mod):
    """Aucune adresse ne sort : pas celle du serveur, pas celle du client, pas celle d'un referent."""
    ip = adresse(18)
    referent = "http://%s/page.html" % ".".join(str(n) for n in (203, 0, 113, 9))
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL, referer=referent)] + ressources(ip, 12))
    try:
        code, texte, erreurs = jouer(mod, d)
        assert code == 0, (code, erreurs)
        assert not RE_V4.search(texte), "une adresse est sortie"
        assert not RE_V4.search(erreurs), "une adresse est sortie sur stderr"
    finally:
        enleve(d)


def controle_temoin_compte(mod):
    marqueur = "w2-118-temoin-banc"
    ip = adresse(19)
    ua = NAVIGATEUR + " " + marqueur
    d = journal([ligne("2026-10-05", ip, LECTURE, ua, requete="TabId=152&language=fr-FR")]
                + ressources(ip, 12, ua=ua))
    try:
        code, texte, _ = jouer(mod, d, "--temoin", marqueur)
        assert code == 0
        assert ("Temoin « %s » : 1 requete(s) de document, 12 ressource(s) statique(s) chargee(s) -- "
                "2026-10 (fr, TabId=152 (regles), lecture) : COMPTEE au palier P5" % marqueur) in texte, texte
    finally:
        enleve(d)


def controle_temoin_dit_son_palier(mod):
    marqueur = "w2-118-temoin-leger"
    ip = adresse(20)
    ua = NAVIGATEUR + " " + marqueur
    d = journal([ligne("2026-10-05", ip, LECTURE, ua, requete=PAGE_ACCUEIL)])
    try:
        _, texte, _ = jouer(mod, d, "--temoin", marqueur)
        assert "2026-10 (fr, TabId=138 (accueil), lecture) : arretee au palier P3" in texte, texte
        _, texte, _ = jouer(mod, d, "--temoin", "marqueur-absent")
        assert "aucune requete de document trouvee" in texte, texte
    finally:
        enleve(d)


def controle_garde_sortie_3(mod):
    """Un marqueur qui est une adresse : la garde sort en 3 et n'ecrit rien."""
    ip = adresse(21)
    marqueur = ".".join(str(n) for n in (192, 0, 2, 44))
    ua = NAVIGATEUR + " " + marqueur
    d = journal([ligne("2026-10-05", ip, LECTURE, ua, requete=PAGE_ACCUEIL)] + ressources(ip, 12, ua=ua))
    try:
        code, texte, erreurs = jouer(mod, d, "--temoin", marqueur)
        assert code == 3, (code, texte)
        assert texte == "", texte
        assert "garde interne" in erreurs and "1 adresse(s) IPv4" in erreurs, erreurs
        assert not RE_V4.search(erreurs), "la garde a imprime ce qu'elle dit cacher"
    finally:
        enleve(d)


def controle_heure_pas_une_adresse(mod):
    """Une heure n'est pas une adresse : la garde ne doit pas se declencher sur `15:45:12`."""
    assert mod["adresses_dans"]("a 15:45:12 et 2026-10-05") == (0, 0)
    assert mod["adresses_dans"](IPV6_DOC) == (0, 1)
    assert mod["adresses_dans"]("voir %s" % ".".join(str(n) for n in (192, 0, 2, 7))) == (1, 0)


def controle_journaux_illisibles(mod):
    vide = tempfile.mkdtemp(prefix="w2-118-vide-")
    try:
        code, _, erreurs = jouer(mod, vide)
        assert code == 2 and "journaux illisibles" in erreurs, (code, erreurs)
    finally:
        enleve(vide)
    d = journal([ligne("2026-10-05", adresse(22), LECTURE, requete=PAGE_ACCUEIL)], entete=None)
    try:
        code, _, erreurs = jouer(mod, d)
        assert code == 2 and "illisibles" in erreurs, (code, erreurs)
    finally:
        enleve(d)
    code, _, erreurs = jouer(mod, os.path.join(tempfile.gettempdir(), "w2-118-absent"))
    assert code == 2 and "dossier absent" in erreurs, (code, erreurs)


def controle_journaux_lisibles_code_0(mod):
    ip = adresse(23)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)] + ressources(ip, 12))
    try:
        code, texte, _ = jouer(mod, d)
        assert code == 0 and texte.startswith("Visites du site servi"), code
    finally:
        enleve(d)


def controle_mois_choisi(mod):
    a, b = adresse(24), adresse(25)
    d = journal([ligne("2026-10-05", a, LECTURE, requete=PAGE_ACCUEIL)] + ressources(a, 12)
                + [ligne("2026-11-05", b, LECTURE, requete=PAGE_ACCUEIL)] + ressources(b, 12, jour="2026-11-05"))
    try:
        assert sorted(json_de(mod, d)["mois"]) == ["2026-10", "2026-11"]
        assert sorted(json_de(mod, d, "--mois", "2026-11")["mois"]) == ["2026-11"]
    finally:
        enleve(d)


def controle_ligne_hors_sujet(mod):
    """POST, page sans tabid, ligne tronquee apres le statut : aucun n'est un document ; le reste est compte.

    La ligne tronquee garde tous les champs que l'outil lit (jusqu'au referent) : un outil qui
    l'accepterait la compterait, sans planton -- c'est le compte qui doit le voir.
    """
    ip = adresse(26)
    tronquee = " ".join(ligne("2026-10-05", ip, LECTURE, requete="TabId=148&language=fr-FR",
                              heure="10:06:00").split(" ")[:12])
    assert tronquee.endswith(" 200"), tronquee
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL, methode="POST"),
                 ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL, heure="10:04:00"),
                 ligne("2026-10-05", ip, "/Default.aspx", requete="ctl=view", heure="10:05:00"),
                 tronquee]
                + ressources(ip, 12))
    try:
        m = json_de(mod, d)["mois"]["2026-10"]
        assert m["visites"] == 1, m
        assert m["par_page"] == {"TabId=138 (accueil)": 1}, m
        _, texte, _ = jouer(mod, d)
        assert "| 2026-10 | 1 | 1 | 1 | 1 | 1 |" in texte, texte
    finally:
        enleve(d)


def controle_clients_distincts(mod):
    """Deux pages d'un meme client : deux visites, un client. Le compte de clients n'est pas
    le compte de visites."""
    ip = adresse(30)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL),
                 ligne("2026-10-05", ip, LECTURE, requete="TabId=152&language=fr-FR", heure="11:00:00")]
                + ressources(ip, 12))
    try:
        m = json_de(mod, d)["mois"]["2026-10"]
        assert (m["visites"], m["clients"]) == (2, 1), m
        _, texte, _ = jouer(mod, d)
        assert "| 2026-10 | 2 | 2 | 2 | 2 | 2 | **2** | 1 |" in texte, texte
    finally:
        enleve(d)


def controle_revalidation_304(mod):
    """Une revalidation (304) est une ressource : le lecteur qui revient a la page a bien rendu."""
    ip = adresse(31)
    revalidations = [ligne("2026-10-05", ip, "/Resources/Styles/feuille%d.css" % i, statut="304",
                           heure="10:%02d:00" % (1 + i)) for i in range(12)]
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)] + revalidations)
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 1
    finally:
        enleve(d)


def controle_scanner_repondu_200(mod):
    """Cinq requetes de scanner repondues 200 : le client est mecanique. La page d'erreur du
    site est servie en 200 : c'est le chemin qui fait la preuve, pas le statut."""
    ip = adresse(32)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)]
                + [ligne("2026-10-05", ip, "/wp-login.php", statut="200", heure="09:00:0%d" % i)
                   for i in range(5)] + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 0
    finally:
        enleve(d)


def controle_404_hors_scanner(mod):
    """Cinq URL manquantes hors chemin de scanner : elles font aussi un client mecanique."""
    ip = adresse(33)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)]
                + [ligne("2026-10-05", ip, "/actualites/2026/10/05/article", statut="404",
                         heure="09:00:0%d" % i) for i in range(5)] + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 0
    finally:
        enleve(d)


def controle_vendeur_p1(mod):
    """Un navigateur integre a une application : ecarte au premier palier, et nomme comme tel."""
    ip, autre = adresse(34), adresse(43)
    ua = NAVIGATEUR + " Slack/4.0"
    d = journal([ligne("2026-10-05", ip, LECTURE, ua, requete=PAGE_ACCUEIL)]
                + ressources(ip, 12, ua=ua)
                + [ligne("2026-10-05", autre, LECTURE, requete=PAGE_ACCUEIL, heure="11:00:00")]
                + ressources(autre, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 1
        _, texte, _ = jouer(mod, d)
        assert "1 navigateur(s) integre(s) a une application" in texte, texte
    finally:
        enleve(d)


def controle_robot_nomme_d_une_messagerie(mod):
    """Un robot qui porte le nom d'une messagerie est un robot, pas un navigateur integre.

    Six agents portent les deux jetons (`Twitterbot`, `Slackbot`, `Discordbot`, `LinkedInBot`,
    `Pinterestbot`, `TelegramBot`). Testes dans le mauvais ordre, ils atterrissent dans le seau
    « navigateur integre a une application » : aucun total ne bouge, mais la repartition publiee
    est fausse (contre-revue po-2024 du 30/12)."""
    for ua in ("Twitterbot/1.0", "Slackbot-LinkExpanding 1.0", "Discordbot/2.0",
               "LinkedInBot/1.0", "Pinterestbot", "TelegramBot"):
        assert mod["motif_robot"](ua) == "robot", ua
    for ua in ("Slack/4.0", "WhatsApp/2.19"):
        assert mod["motif_robot"](NAVIGATEUR + " " + ua) == "vendeur", ua
    ip_robot, ip_vendeur, ip_lecteur = adresse(60), adresse(61), adresse(62)
    d = journal([ligne("2026-10-05", ip_robot, LECTURE, ua="Twitterbot/1.0",
                        requete=PAGE_ACCUEIL, heure="10:00:00"),
                 ligne("2026-10-05", ip_vendeur, LECTURE, ua=NAVIGATEUR + " Slack/4.0",
                       requete=PAGE_ACCUEIL, heure="10:00:00"),
                 ligne("2026-10-05", ip_lecteur, LECTURE, requete=PAGE_ACCUEIL, heure="10:00:00")]
                + ressources(ip_lecteur, 12))
    try:
        _, texte, _ = jouer(mod, d)
        assert "1 robot(s), 1 navigateur(s) integre(s) a une application" in texte, texte
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 1
    finally:
        enleve(d)


def controle_p3_document_statique(mod):
    """Un document statique sans ressource passe le palier 3 (il est le contenu) mais pas le
    palier 5 (le rendu complet se mesure en ressources)."""
    ip = adresse(35)
    d = journal([ligne("2026-10-05", ip, "/fallacies/fallacies.html", heure="10:00:00")])
    try:
        _, texte, _ = jouer(mod, d)
        assert "| 2026-10 | 1 | 1 | 1 | 1 | 1 | **0** | 0 |" in texte, texte
    finally:
        enleve(d)


def controle_lignes_ecartees(mod):
    """Une ligne qui porte plus de champs que l'en-tete est ecartee, et le compte le dit."""
    ip = adresse(36)
    trop = ligne("2026-10-05", ip, LECTURE, requete="TabId=152&language=fr-FR") + " un champ en trop"
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL), trop] + ressources(ip, 12))
    try:
        assert json_de(mod, d)["mois"]["2026-10"]["visites"] == 1
        j = json_de(mod, d)["journaux"]
        assert (j["lignes_analysees"], j["lignes_courtes"], j["lignes_irregulieres"]) == (13, 0, 1), j
        _, texte, _ = jouer(mod, d)
        assert "1 ecartee(s)" in texte and "1 avec plus de champs que l'en-tete" in texte, texte
    finally:
        enleve(d)


def controle_notes_hors_francais(mod):
    """Six langues a quatre visites : les notes sous le mois paraissent."""
    l = []
    for i, lg in enumerate(("fr-FR", "en-US", "es-ES", "ar-SA", "fa-IR", "ru-RU")):
        ip = adresse(37 + i)
        for j in range(4):
            l.append(ligne("2026-10-05", ip, LECTURE, requete="TabId=138&language=%s" % lg,
                           heure="10:%02d:%02d" % (i, j)))
        l.extend(ressources(ip, 12))
    d = journal(l)
    try:
        _, texte, _ = jouer(mod, d)
        assert "visites hors francais : 20" in texte, texte
    finally:
        enleve(d)


def controle_garde_port(mod):
    """Une adresse suivie d'un port est une adresse : la garde ne l'avale pas."""
    assert mod["adresses_dans"]("%s:8080" % adresse(9)) == (1, 0)
    assert mod["adresses_dans"]("%s:80" % adresse(10)) == (1, 0)
    assert mod["adresses_dans"]("15:45:12") == (0, 0)
    assert mod["adresses_dans"](adresse(11)) == (1, 0)


def controle_url_manquantes(mod):
    """Les URL manquantes sont nommees par leur chemin, avec qui les demande, et sans adresse."""
    a, b = adresse(38), adresse(39)
    d = journal([ligne("2026-10-05", a, LECTURE, requete=PAGE_ACCUEIL)]
                + [ligne("2026-10-05", a, "/sitemap.xml", statut="404", heure="09:00:01"),
                   ligne("2026-10-05", b, "/sitemap.xml", statut="404", heure="09:00:02"),
                   ligne("2026-10-05", b, "/actualites/2026/10/05/pierres", statut="404",
                         heure="09:00:03"),
                   ligne("2026-10-05", b, "/x/%s/y" % adresse(40), statut="404", heure="09:00:04")]
                + ressources(a, 12))
    try:
        _, texte, _ = jouer(mod, d)
        assert "4 requete(s) GET en 404, 3 chemin(s)" in texte, texte
        assert "`/sitemap.xml` | 2 | 2 |" in texte, texte
        assert "<adresse>" in texte, texte
        assert not RE_V4.search(texte), "une adresse est sortie"
    finally:
        enleve(d)


def controle_cache_chaud_part(mod):
    """Une visite retenue par le cache chaud d'un autre jour : le tableau le dit, et la
    sensibilite a une borne montre ce que la clause ajoute."""
    ip = adresse(41)
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)] + ressources(ip, 12)
                + [ligne("2026-10-06", ip, LECTURE, requete="TabId=152&language=fr-FR",
                         heure="09:00:00")])
    try:
        _, texte, _ = jouer(mod, d)
        assert ("Cache chaud : 1 visite(s) retenue(s) sur 2 passent le palier 5 par un autre "
                "jour du mois") in texte, texte
        assert "| 2026-10 | 1 | 2 | 2 | 2 | 2 | 2 | 2 |" in texte, texte
    finally:
        enleve(d)


def controle_ecartes_par_palier(mod):
    """Chaque palier dit ce qu'il a retire, et le premier palier dit par quel motif."""
    ip = adresse(42)
    d = journal([ligne("2026-10-05", ip, LECTURE, ROBOT, PAGE_ACCUEIL)]
                + [ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL)] + ressources(ip, 12))
    try:
        _, texte, _ = jouer(mod, d)
        assert ("Ecartes : P1 1 robot(s), 0 navigateur(s) integre(s) a une application, "
                "0 user-agent(s) vide") in texte, texte
    finally:
        enleve(d)


def controle_statut_des_lignes_ecartees(mod):
    """Une ligne ecartee pour trop de champs : son statut se lit malgre tout, a sa place.

    La charge utile qui casse le decoupage est dans le user-agent : elle est donc avant le statut,
    et les derniers champs de la ligne restent intacts -- le statut se lit depuis la fin.
    """
    ip = adresse(43)
    charge = 'Mozilla/5.0 (compatible; "x")'
    trop = ('2026-10-05 10:00:00 %s GET /Default.aspx - 443 - %s "%s" - 404 0 0 500 40000 100'
            % (SERVEUR, ip, charge))
    d = journal([ligne("2026-10-05", ip, LECTURE, requete=PAGE_ACCUEIL), trop] + ressources(ip, 12))
    try:
        j = json_de(mod, d)["journaux"]
        assert j["lignes_irregulieres"] == 1, j
        assert j["statuts_irregulieres"] == {"404": 1}, j
        _, texte, _ = jouer(mod, d)
        assert "1 ligne(s) ecartee(s) pour trop de champs" in texte, texte
        assert "404 : 1" in texte, texte
    finally:
        enleve(d)


def controle_bornes_statiques(mod):
    """Ce que la regle du palier 5 ecarte de documents statiques, et la borne haute du mois."""
    ip, autre = adresse(44), adresse(45)
    d = journal([ligne("2026-10-05", autre, LECTURE, requete=PAGE_ACCUEIL)]
                + ressources(autre, 12)
                + [ligne("2026-10-05", ip, "/fallacies/fallacies.html", heure="10:00:00")])
    try:
        j = json_de(mod, d)["mois"]["2026-10"]["bornes_statiques"]
        assert j == {"visites": 1, "clients": 1, "visites_si_retenues": 2, "clients_si_retenues": 2}, j
        _, texte, _ = jouer(mod, d)
        assert ("Documents statiques : 1 visite(s) ecartee(s) au palier 5 par 1 client(s)"
                in texte), texte
        assert "compterait 2 visite(s) et 2 client(s) distinct(s)" in texte, texte
    finally:
        enleve(d)


# --------------------------------------------------------------------------- mutants

MUTANTS = (
    ("statut_200_inverse", 'if statut != "200":\n            continue', 'if statut == "200":\n            continue',
     controle_statut_200),
    ("robot_jamais_retire", '        motif = d["motif"]\n        if motif is not None:',
     '        motif = d["motif"]\n        if False:', controle_robot_non_compte),
    ("navigateur_tout_admis",
     'return u.startswith("Mozilla/5.0") and bool(MOTEUR.search(u))', 'return True',
     controle_user_agent_incomplet),
    ("rendu_et_cache_chaud_ignores",
     'if d["defaut"] and ressources[d["client"]] == 0 and chaud == 0:', 'if False:',
     controle_aspirateur_leger),
    ("seuil_de_rendu_ignore", 'if (ressources[d["client"]] >= seuil', 'if (True or ressources[d["client"]] >= seuil',
     controle_rendu_incomplet),
    ("cache_chaud_ignore", 'or meilleure.get((d["mois"], adresse, ua), 0) >= seuil', 'or False',
     controle_cache_chaud),
    # le client doit perdre son user-agent aux TROIS endroits ou il est construit ; ailleurs,
    # l'outil plante au lieu de compter faux -- et un plantement n'est pas une mise a mort
    ("client_sans_user_agent",
     ("client_jour = (date, adresse, ua)", '"client": (date, adresse, ua),',
      "for (jour, adresse, ua), n in ressources.items():"),
     ("client_jour = (date, adresse)", '"client": (date, adresse),',
      "for (jour, adresse), n in ressources.items():"),
     controle_client_porte_user_agent),
    ("trois_langues_a_quatre", 'len(langues_jour[d["client"]]) >= 3', 'len(langues_jour[d["client"]]) >= 4',
     controle_trois_langues),
    ("cinq_scanner_a_six", 'scans[d["client"]] >= 5', 'scans[d["client"]] >= 6', controle_cinq_scanner),
    ("cent_cinquante_a_cent_cinquante_et_un", 'pages_jour[d["client"]] >= 150',
     'pages_jour[d["client"]] >= 151', controle_cent_cinquante_pages),
    ("sans_langue_autre_que_francais", '                return v[:2].lower()\n        return "fr"',
     '                return v[:2].lower()\n        return "en"', controle_langue_par_defaut),
    ("separateur_apres_la_racine_perdu",
     'racine.rstrip("\\\\/") + "/" + "inetpub/logs/LogFiles/W3SVC%d" % site_id',
     'racine.rstrip("\\\\/") + "inetpub/logs/LogFiles/W3SVC%d" % site_id',
     controle_chemin_par_defaut),
    ("trace_jamais_exclue", "        if exclure and any(m in ua for m in exclure):", "        if False:",
     controle_exclure_une_trace),
    ("jour_saute_dans_l_etendue", "        j += timedelta(days=1)\n        if j not in vus:",
     "        j += timedelta(days=2)\n        if j not in vus:", controle_etendue_des_journaux),
    ("connexion_est_lecture", '        return "connexion"', '        return "lecture"', controle_connexion_pas_lecture),
    # l'onglet d'administration doit l'emporter sur `ctl` : le formulaire de connexion rendu sur
    # l'URL d'un onglet d'administration reste une demande d'administration
    ("administration_est_connexion", '            return "administration"', '            return "connexion"',
     controle_connexion_pas_lecture),
    ("referent_adresse_pas_masque", '        return "(hote masque)"', '        return hote',
     controle_referent_adresse_masquee),
    ("guillemets_gardes", 'return [c[1:-1] if len(c) > 1 and c.startswith(\'"\') and c.endswith(\'"\') else c',
     'return [c', controle_champs_cites),
    ("garde_desactivee", "    if n4 or n6:", "    if False:", controle_garde_sortie_3),
    ("garde_sort_en_0", "        return 3", "        return 0", controle_garde_sortie_3),
    ("illisibles_sortent_en_0", '        return 2\n    if compte["fichiers_sans_entete"]:',
     '        return 0\n    if compte["fichiers_sans_entete"]:', controle_journaux_illisibles),
    ("garde_aveugle_aux_ipv4", "                n4 += 1", "                n6 += 1", controle_garde_sortie_3),
    ("version_dadresse_mal_lue", "if version == 4:", "if True:", controle_heure_pas_une_adresse),
    ("mois_court_de_six_caracteres", "    return jour[:7]", "    return jour[:6]", controle_cache_chaud),
    ("user_agent_non_decode", "unquote_plus(p[i_ua])", "p[i_ua]", controle_champs_cites),
    ("temoin_toujours_compte", 'arret or "COMPTEE au palier P5"', '"COMPTEE au palier P5"',
     controle_temoin_dit_son_palier),
    ("methode_ignoree", '        if methode != "GET":\n            continue', '        if False:\n            continue',
     controle_ligne_hors_sujet),
    ("ligne_courte_acceptee", 'if len(p) < n:', 'if False:', controle_ligne_hors_sujet),
    # --- ce que la contre-revue de po-2024 (30/12) a demande : chaque comportement nomme ---
    ("clients_comptes_en_visites",
     ('clients = len({d["adresse"] for d in p5})', '"clients": len({d["adresse"] for d in p5}),'),
     ('clients = len(p5)', '"clients": len(p5),'),
     controle_clients_distincts),
    ("revalidation_non_comptee",
     'if statut[:1] in ("2", "3") and os.path.splitext(bas)[1] in RESSOURCES:',
     'if statut[:1] == "2" and os.path.splitext(bas)[1] in RESSOURCES:',
     controle_revalidation_304),
    ("chemin_du_scanner_ignore", 'if statut == "404" or any(x in bas for x in SCANNER):',
     'if statut == "404":', controle_scanner_repondu_200),
    ("404_du_scanner_ignore", 'if statut == "404" or any(x in bas for x in SCANNER):',
     'if any(x in bas for x in SCANNER):', controle_404_hors_scanner),
    ("jetons_de_vendeurs_retires", '    if any(t in bas for t in VENDEURS):', '    if False:',
     controle_vendeur_p1),
    # l'ordre des deux motifs se voit : un robot nomme d'un nom de messagerie porte les deux
    # jetons, et il doit tomber dans le seau des robots (contre-revue po-2024 du 30/12)
    ("ordre_des_motifs_inverse",
     '    if any(t in bas for t in ROBOTS):\n        return "robot"\n'
     '    if any(t in bas for t in VENDEURS):\n        return "vendeur"',
     '    if any(t in bas for t in VENDEURS):\n        return "vendeur"\n'
     '    if any(t in bas for t in ROBOTS):\n        return "robot"',
     controle_robot_nomme_d_une_messagerie),
    ("exemption_statique_du_p3_retiree",
     'if d["defaut"] and ressources[d["client"]] == 0 and chaud == 0:',
     'if ressources[d["client"]] == 0 and chaud == 0:', controle_p3_document_statique),
    ("ligne_en_trop_acceptee", 'if len(p) > n:', 'if False:', controle_lignes_ecartees),
    ("notes_non_fr_jamais", '    if len(hors) < 20:', '    if True:', controle_notes_hors_francais),
    ("port_ignore_par_la_garde", '            for morceau in jeton.split(":"):',
     '            for morceau in []:', controle_garde_port),
    ("url_manquantes_jamais_comptees", '            if statut == "404":', '            if False:',
     controle_url_manquantes),
    ("cache_chaud_borne_ignore",
     'borne is None or abs(date.fromisoformat(j).toordinal() - origine) <= borne', 'True',
     controle_cache_chaud_part),
    ("motifs_du_p1_jamais_nommes", '"robots": motifs["robot"]', '"robots": 0',
     controle_ecartes_par_palier),
    ("traces_exclues_jamais_comptees", '            compte["exclues"] += 1', '            pass',
     controle_exclure_une_trace),
    # --- la mesure des lignes ecartees et la borne haute des documents statiques ---
    ("statut_des_lignes_ecartees_jamais_publie",
     'compte["statut_irregulier_%s" % p[pos]] += 1', 'compte["statut_irregulier_illisible"] += 1',
     controle_statut_des_lignes_ecartees),
    ("statut_des_lignes_ecartees_mal_place",
     'pos = len(p) - (n - i_statut)', 'pos = len(p) - 1', controle_statut_des_lignes_ecartees),
    ("borne_haute_des_statiques_jamais_calculee",
     '"visites_si_retenues": len(p5) + len(statiques)', '"visites_si_retenues": len(p5)',
     controle_bornes_statiques),
    ("clients_de_la_borne_haute_jamais_reunis",
     '"clients_si_retenues": len(clients_p5 | {d["adresse"] for d in statiques})',
     '"clients_si_retenues": len(clients_p5)', controle_bornes_statiques),
)


class RegleContract(unittest.TestCase):
    """Chaque palier, avec la ligne de l'outil qui le porte."""

    def test_lecteur_compte(self):
        controle_lecteur_compte(charger())

    def test_statut_200(self):
        controle_statut_200(charger())

    def test_robot_non_compte(self):
        controle_robot_non_compte(charger())

    def test_user_agent_incomplet(self):
        controle_user_agent_incomplet(charger())

    def test_aspirateur_leger(self):
        controle_aspirateur_leger(charger())

    def test_rendu_incomplet_et_sensibilite(self):
        controle_rendu_incomplet(charger())

    def test_cache_chaud(self):
        controle_cache_chaud(charger())

    def test_client_porte_user_agent(self):
        controle_client_porte_user_agent(charger())

    def test_trois_langues(self):
        controle_trois_langues(charger())

    def test_cinq_scanner(self):
        controle_cinq_scanner(charger())

    def test_cent_cinquante_pages(self):
        controle_cent_cinquante_pages(charger())

    def test_langue_par_defaut(self):
        controle_langue_par_defaut(charger())

    def test_connexion_pas_lecture(self):
        controle_connexion_pas_lecture(charger())

    def test_chemin_par_defaut(self):
        controle_chemin_par_defaut(charger())

    def test_etendue_des_journaux(self):
        controle_etendue_des_journaux(charger())

    def test_exclure_une_trace(self):
        controle_exclure_une_trace(charger())

    def test_origines(self):
        controle_origines(charger())

    def test_champs_cites(self):
        controle_champs_cites(charger())

    def test_mois_choisi(self):
        controle_mois_choisi(charger())

    def test_ligne_hors_sujet(self):
        controle_ligne_hors_sujet(charger())


class TemoinContract(unittest.TestCase):

    def test_temoin_compte(self):
        controle_temoin_compte(charger())

    def test_temoin_dit_son_palier(self):
        controle_temoin_dit_son_palier(charger())


class GardeContract(unittest.TestCase):
    """Aucune adresse ne sort de la machine."""

    def test_referent_adresse_masquee(self):
        controle_referent_adresse_masquee(charger())

    def test_aucune_adresse_en_sortie(self):
        controle_garde_referent(charger())

    def test_garde_sort_en_3_sans_rien_ecrire(self):
        controle_garde_sortie_3(charger())

    def test_heure_n_est_pas_une_adresse(self):
        controle_heure_pas_une_adresse(charger())


class SortieContract(unittest.TestCase):

    def test_journaux_illisibles(self):
        controle_journaux_illisibles(charger())

    def test_journaux_lisibles_code_0(self):
        controle_journaux_lisibles_code_0(charger())

    def test_le_banc_ne_porte_aucune_adresse_en_clair(self):
        """Le banc lui-meme construit ses adresses : aucune n'est ecrite dans le fichier."""
        with io.open(os.path.abspath(__file__), encoding="utf-8") as f:
            source = f.read()
        hors = [l for l in source.splitlines() if RE_V4.search(l)]
        self.assertEqual(hors, [], "adresse(s) ecrite(s) en clair dans le banc")


class ContreRevueContract(unittest.TestCase):
    """Ce que les contre-revues de po-2024 (30/12, 17:34Z puis 18:43Z) ont demande : des
    comportements que rien ne tenait, un trou dans la garde des adresses, et des comptes qui
    n'etaient pas publies."""

    def test_clients_distincts(self):
        controle_clients_distincts(charger())

    def test_revalidation_304(self):
        controle_revalidation_304(charger())

    def test_scanner_repondu_200(self):
        controle_scanner_repondu_200(charger())

    def test_404_hors_scanner(self):
        controle_404_hors_scanner(charger())

    def test_vendeur_ecarte_au_p1(self):
        controle_vendeur_p1(charger())

    def test_robot_nomme_d_une_messagerie_est_un_robot(self):
        controle_robot_nomme_d_une_messagerie(charger())

    def test_p3_document_statique(self):
        controle_p3_document_statique(charger())

    def test_lignes_ecartees(self):
        controle_lignes_ecartees(charger())

    def test_notes_hors_francais(self):
        controle_notes_hors_francais(charger())

    def test_garde_voit_une_adresse_avec_un_port(self):
        controle_garde_port(charger())

    def test_url_manquantes(self):
        controle_url_manquantes(charger())

    def test_cache_chaud_publie(self):
        controle_cache_chaud_part(charger())

    def test_ecartes_par_palier(self):
        controle_ecartes_par_palier(charger())

    def test_statut_des_lignes_ecartees(self):
        controle_statut_des_lignes_ecartees(charger())

    def test_bornes_statiques(self):
        controle_bornes_statiques(charger())


class MutantsContract(unittest.TestCase):
    """Chaque mutant est vu par SON controle nomme, sur un temoin vert."""

    def test_tue_par_son_controle(self):
        """Un mutant tue par un plantement ne prouve qu'un plantement : il n'est pas compte.

        Chaque mutant est donc vu par un controle qui ASSERTE un compte, pas par une exception.
        """
        temoin = charger()
        for _, _, _, controle in MUTANTS:
            controle(temoin)   # temoin vert : sinon rien n'est juge
        survives, plantements, non_portees = [], [], []
        for nom, ancien, nouveau, controle in MUTANTS:
            paires = [(ancien, nouveau)] if isinstance(ancien, str) else list(zip(ancien, nouveau))
            try:
                mod = charger(tuple(paires))
            except MutationNonPortee as e:
                # jamais joue : ni tue, ni vivant -- le banc est rouge, le mutant n'existe pas
                non_portees.append("%s : %s" % (nom, e))
                continue
            try:
                controle(mod)
            except AssertionError:
                print("MUTANT|%s|vu par %s" % (nom, controle.__name__))
                continue
            except Exception as e:  # noqa: BLE001 - un plantement n'est pas une mise a mort
                plantements.append("%s (%s dans %s)" % (nom, type(e).__name__, controle.__name__))
                continue
            survives.append(nom)
        print("MUTANTS|%d joues|%d tues par leur controle|%d vivants|%d par plantement|%d jamais joues" % (
            len(MUTANTS), len(MUTANTS) - len(survives) - len(plantements) - len(non_portees),
            len(survives), len(plantements), len(non_portees)))
        self.assertEqual(non_portees, [], "mutant(s) sans cible dans l'outil : %s" % "; ".join(non_portees))
        self.assertEqual(survives, [], "mutant(s) vivant(s) : %s" % ", ".join(survives))
        self.assertEqual(plantements, [], "mutant(s) tue(s) par un plantement : %s" % ", ".join(plantements))

    def test_une_mutation_sans_cible_est_rouge(self):
        """Le banc se regarde : une mutation qui ne porte sur rien doit mettre le banc en rouge.

        Sans ce controle, `test_tue_par_son_controle` pourrait compter « tue » un mutant que
        l'outil n'a jamais porte -- c'est arrive (le texte vise par `cache_chaud_ignore` avait
        change avec la cle du mois).
        """
        cible_fantome = ('ce texte ne figure dans aucun outil, par construction', 'x')
        with self.assertRaises(MutationNonPortee):
            charger((cible_fantome,))
        # et cette exception n'est pas une AssertionError : le couloir des mutants ne la prend pas
        self.assertNotIsInstance(MutationNonPortee("x"), AssertionError)


if __name__ == "__main__":
    unittest.main(verbosity=1)
