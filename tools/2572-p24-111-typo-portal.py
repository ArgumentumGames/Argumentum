#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Typographie et orthographe des pages Conditions d'utilisation et Confidentialité (#2572, P24-111).

    python -I tools/2572-p24-111-typo-portal.py            # check : l'état du dépôt (0 si corrigé)
    python -I tools/2572-p24-111-typo-portal.py --plan     # ce que --apply écrirait, sans écrire
    python -I tools/2572-p24-111-typo-portal.py --apply    # corrige les 8 fichiers, tout ou rien
    python -I tools/2572-p24-111-typo-portal.py --self-test

PORTÉE (décision ai-01 #2572 c.7564710768, 09/12 20:30Z — « ce qui change, et rien d'autre ») :
les valeurs MESSAGE_PORTAL_TERMS.Text et MESSAGE_PORTAL_PRIVACY.Text des 8
GlobalResources*.resx, et rien d'autre. Quatre corrections, chacune épinglée par un compte
mesuré sur master 159410de (10/12/2026, .tmp/p24-111/) :

  1. Apostrophes droites du fr (2 dans /terms, 57 dans /privacy) -> apostrophe typographique
     U+2019, forme littérale dominante du fichier (129 déjà présentes dans /terms).
  2. « quand à l'utilisation » -> « quant à l'utilisation » (1 cas) ;
     « d'ouvre dérivée » -> « d'œuvre dérivée » (1 cas).
  3. 7 fermetures </li> manquantes : les 7 transitions « </a><li> » de la table des matières
     de /privacy, dans CHAQUE langue (le défaut est symétrique, mesuré 7 sur les 8 fichiers),
     posées sous la forme exacte de la 8e transition, déjà correcte : « </a></li><li> ».
  4. Marqueur Word <st1:personname> retiré en gardant son texte intérieur, dans chaque langue
     (le fr stocke les attributs sous forme &quot;, les autres sous forme " : les deux
     formes sont lues).

NE BOUGE PAS : la ligne « Date de dernière mise : le 30/01/2005 » (question ouverte de
l'owner, Q-2026-12-09-2), tout blanc, tout octet hors des deux <value>, les fins de ligne
telles que trouvées (le dépôt est mélangé : CRLF dans le neutre, LF ailleurs), la liste de
/terms (8 <li>, 8 </li>, déjà fermée). Les cas douteux se listent, ne se corrigent pas :
l'accent de « l'Economie », la 8e fermeture </li> de /privacy (le dernier <li> avant
</ul>), les 12 entités &amp;#8217; déjà typographiques de /privacy.

MÉCANIQUE. Écriture sur les OCTETS bruts des deux <value> (jamais une ré-sérialisation XML),
remplacements à compte épinglé : un état mesuré différent de l'état attendu est un REFUS
nommé, et rien n'est écrit (tout ou rien sur les 8 fichiers). La vérification suit une
SECONDE ROUTE : elle décode les valeurs et exige que le texte affiché (balises retirées) ne
diffère du texte d'avant QUE par les corrections de caractères, et que la séquence de
balises ne diffère QUE par les 2 balises st1 retirées et les 7 </li> ajoutées.
"""

import argparse
import html
import os
import re
import sys
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = "DNNPlatform/App_GlobalResources"
FILES = ["GlobalResources.resx", "GlobalResources.fr-FR.resx", "GlobalResources.es-ES.resx",
         "GlobalResources.pt-BR.resx", "GlobalResources.ru-RU.resx", "GlobalResources.zh-CN.resx",
         "GlobalResources.ar-SA.resx", "GlobalResources.fa-IR.resx"]
FR = "GlobalResources.fr-FR.resx"
KEYS = ("MESSAGE_PORTAL_TERMS.Text", "MESSAGE_PORTAL_PRIVACY.Text")
TERMS, PRIVACY = KEYS

BOM = b"\xef\xbb\xbf"
TAG = re.compile(r"<[^>]+>")
CURLY = "’"          # U+2019
ST1_OPEN = b"&lt;st1:personname"
ST1_CLOSE = b"&lt;/st1:personname&gt;"
LI_OPEN = b"&lt;li&gt;"
LI_CLOSE = b"&lt;/li&gt;"
DEFECT_LI = b"&lt;/a&gt;&lt;li&gt;"
FIXED_LI = b"&lt;/a&gt;&lt;/li&gt;&lt;li&gt;"
DATE = b"30/01/2005"

# --- états attendus, mesurés sur master 159410de (10/12/2026, .tmp/p24-111/) -----------
# /terms porte SA liste (8 <li>, 8 </li>, fermée) : elle ne bouge pas, elle est épinglée.
PRE = {
    TERMS: {"st1_paires": 1, "st1_fermantes": 1, "autres_prefixes": 0,
            "li_adjacents": 0, "li_ouvrants": 8, "li_fermants": 8, "li_corriges": 0},
    PRIVACY: {"st1_paires": 0, "li_adjacents": 7, "li_ouvrants": 10, "li_fermants": 2,
              "li_corriges": 1, "date": 1},
}
PRE_FR = {
    TERMS: {"apos_entite": 2, "apos_lit": 0, "quand_a": 1, "quant_a": 1, "ouvre_d": 1,
            "oeuvre_derivee": 0},
    PRIVACY: {"apos_lit": 57, "apos_entite": 0, "quand_a": 0},
}
POST = {
    TERMS: {"st1_paires": 0, "st1_fermantes": 0, "autres_prefixes": 0,
            "li_adjacents": 0, "li_ouvrants": 8, "li_fermants": 8, "li_corriges": 0},
    PRIVACY: {"st1_paires": 0, "li_adjacents": 0, "li_ouvrants": 10, "li_fermants": 9,
              "li_corriges": 8, "date": 1},
}
POST_FR = {
    TERMS: {"apos_entite": 0, "apos_lit": 0, "quand_a": 0, "quant_a": 2,
            "oeuvre_derivee": 1, "ouvre_d": 0, "curly": 131},
    PRIVACY: {"apos_lit": 0, "apos_entite": 0, "curly": 65},
}


class EtatInattendu(Exception):
    """État mesuré différent de l'état épinglé : refus nommé, rien n'est écrit."""


def read(path):
    with open(path, "rb") as fh:
        return fh.read()


def value_span(raw, key):
    """(début, fin) du CONTENU de la <value> de `key`, en octets bruts. Refuse l'ambiguïté."""
    needle = ('<data name="%s"' % key).encode()
    n = raw.count(needle)
    if n != 1:
        raise EtatInattendu("clé %s : %d élément <data> (attendu 1)" % (key, n))
    m = re.search(re.escape(needle) + rb'[^>]*>\s*<value[^>]*>', raw)
    if m is None:
        raise EtatInattendu("clé %s : pas de <value> ouvrante à la forme attendue" % key)
    e = raw.find(b"</value>", m.end())
    if e < 0:
        raise EtatInattendu("clé %s : pas de </value> fermante" % key)
    return m.end(), e


def tag_prefixes(span):
    """Préfixes d'espace de noms présents dans les balises échappées du span brut."""
    return set(m.decode() for m in re.findall(rb"&lt;/?([A-Za-z0-9]+):", span))


def compteurs_bruts(span, key, est_fr):
    c = {"st1_paires": span.count(ST1_OPEN), "st1_fermantes": span.count(ST1_CLOSE),
         "autres_prefixes": len(tag_prefixes(span) - {"st1"}),
         "li_adjacents": span.count(DEFECT_LI), "li_ouvrants": span.count(LI_OPEN),
         "li_fermants": span.count(LI_CLOSE), "li_corriges": span.count(FIXED_LI),
         "date": span.count(DATE)}
    if est_fr:
        c["apos_entite"] = span.count(b"&apos;")
        c["apos_lit"] = span.count(b"'")
        c["quand_a"] = span.count("quand à".encode())
        c["quant_a"] = span.count("quant à".encode())
        c["ouvre_d"] = span.count("ouvre d".encode())
        c["oeuvre_derivee"] = span.count("d’œuvre dérivée".encode())
        c["curly"] = span.count(CURLY.encode())
    return c


def etiquettes(c, attendus):
    return sorted("%s=%s (attendu %s)" % (k, c.get(k, "absent"), v)
                  for k, v in attendus.items() if c.get(k) != v)


def etat_fichier(raw, key, est_fr):
    """'pre', 'post' ou la liste des écarts aux deux états (le fichier est alors inconnu)."""
    try:
        s, e = value_span(raw, key)
    except EtatInattendu as err:
        return [str(err)]
    c = compteurs_bruts(raw[s:e], key, est_fr)
    ecarts_pre = etiquettes(c, PRE[key]) + (etiquettes(c, PRE_FR[key]) if est_fr else [])
    ecarts_post = etiquettes(c, POST[key]) + (etiquettes(c, POST_FR[key]) if est_fr else [])
    if not ecarts_pre:
        return "pre"
    if not ecarts_post:
        return "post"
    return ecarts_pre + ecarts_post


# --- la transformation, sur les octets bruts du span -----------------------------------
def segments_balises(span):
    """Découpe le span BRUT échappé en (dans_balise, fragment) — les balises sont &lt;...&gt;."""
    out = []
    i = 0
    while True:
        a = span.find(b"&lt;", i)
        if a < 0:
            out.append((False, span[i:]))
            return out
        if a > i:
            out.append((False, span[i:a]))
        g = span.find(b"&gt;", a)
        if g < 0:
            raise EtatInattendu("balise échappée sans &gt; fermant")
        out.append((True, span[a:g + 4]))
        i = g + 4


def remplace_hors_balises(span, avant, apres):
    """Remplace les octets `avant` par `apres` dans les fragments HORS balise du span brut.

    Renvoie (span, nb_hors, nb_dans) : le compte DANS balise est rendu, jamais corrigé au
    passage — l'appelant refuse quand il n'est pas nul.
    """
    out = bytearray()
    hors = dans = 0
    for is_tag, frag in segments_balises(span):
        if is_tag:
            dans += frag.count(avant)
            out += frag
        else:
            hors += frag.count(avant)
            out += frag.replace(avant, apres)
    return bytes(out), hors, dans


def retire_st1(span):
    """Retire la paire <st1:personname>...</st1:personname> en gardant le texte intérieur."""
    if span.count(ST1_OPEN) != 1 or span.count(ST1_CLOSE) != 1:
        raise EtatInattendu("paire st1 attendue exactement une fois")
    a = span.find(ST1_OPEN)
    g = span.find(b"&gt;", a)
    fin_ouv = g + 4
    f = span.find(ST1_CLOSE)
    if f < fin_ouv:
        raise EtatInattendu("st1 : fermante avant l'ouvrante")
    interne = span[fin_ouv:f]
    return span[:a] + interne + span[f + len(ST1_CLOSE):], interne


def transforme(span, key, est_fr):
    """(span_apres, rapport) — la correction du grain, octet par octet, compte épinglé."""
    rapport = []
    apres = span
    if key == TERMS:
        apres, interne = retire_st1(apres)
        rapport.append("balise st1 retirée, texte intérieur conservé (%d octets)" % len(interne))
    else:
        n = apres.count(DEFECT_LI)
        if n != PRE[PRIVACY]["li_adjacents"]:
            raise EtatInattendu("transitions </a><li> : %d (attendu %d)"
                                % (n, PRE[PRIVACY]["li_adjacents"]))
        apres = apres.replace(DEFECT_LI, FIXED_LI)
        rapport.append("7 </li> insérés aux transitions </a><li>")
    if est_fr:
        if key == TERMS:
            apres, hors, dans = remplace_hors_balises(apres, b"&apos;", CURLY.encode())
            if dans:
                raise EtatInattendu("%d « &apos; » dans une balise : hors périmètre" % dans)
            if hors != PRE_FR[TERMS]["apos_entite"]:
                raise EtatInattendu("&apos; hors balise : %d (attendu %d)"
                                    % (hors, PRE_FR[TERMS]["apos_entite"]))
            rapport.append("2 « &apos; » -> ’ (apostrophe typographique)")
            apres, hors, dans = remplace_hors_balises(apres, "quand à".encode(), "quant à".encode())
            if dans:
                raise EtatInattendu("« quand à » dans une balise : hors périmètre")
            if hors != 1:
                raise EtatInattendu("« quand à » : %d (attendu 1)" % hors)
            rapport.append("quand à -> quant à")
            apres, hors, dans = remplace_hors_balises(apres, "ouvre dérivée".encode(),
                                                      "œuvre dérivée".encode())
            if dans:
                raise EtatInattendu("« ouvre dérivée » dans une balise : hors périmètre")
            if hors != 1:
                raise EtatInattendu("« ouvre dérivée » : %d (attendu 1)" % hors)
            rapport.append("d’ouvre dérivée -> d’œuvre dérivée")
        else:
            apres, hors, dans = remplace_hors_balises(apres, b"'", CURLY.encode())
            if dans:
                raise EtatInattendu("%d apostrophe(s) droite(s) DANS une balise : hors périmètre"
                                    % dans)
            if hors != PRE_FR[PRIVACY]["apos_lit"]:
                raise EtatInattendu("apostrophes droites hors balise : %d (attendu %d)"
                                    % (hors, PRE_FR[PRIVACY]["apos_lit"]))
            rapport.append("57 « ' » -> ’ (apostrophe typographique)")
    return apres, rapport


# --- la vérification, par la seconde route (valeurs décodées) -------------------------
def decode(span):
    return html.unescape(span.decode("utf-8"))


def fixe_texte(texte, key, est_fr):
    """Les corrections de CARACTÈRES, appliquées au texte affiché (route indépendante)."""
    if not est_fr:
        return texte
    if key == TERMS:
        texte = texte.replace("quand à", "quant à").replace("d’ouvre dérivée", "d’œuvre dérivée")
    morceaux = TAG.split(texte)
    return "".join(seg.replace("'", CURLY) if i % 2 == 0 else seg
                   for i, seg in enumerate(morceaux))


def hors_spans(raw):
    """Les octets du fichier qui sont HORS du contenu des deux <value> (dans l'ordre).

    Concaténer les morceaux hors span rend la comparaison indépendante de l'ordre des
    clés et du fait qu'une seule des deux valeurs soit corrigée : les octets situés
    entre les deux spans ne bougent pas quand la taille d'un span change.
    """
    spans = sorted(value_span(raw, key) for key in KEYS)
    morceaux, curseur = [], 0
    for s, e in spans:
        morceaux.append(raw[curseur:s])
        curseur = e
    morceaux.append(raw[curseur:])
    return b"".join(morceaux)


def balises_attendues(tags_avant, key):
    """La suite de balises APRÈS la correction : les 2 balises st1 retirées, et un </li>
    inséré devant chaque <li> qui suit immédiatement un </a> (les transitions défectueuses)."""
    attends = []
    for t in tags_avant:
        if "st1:personname" in t:
            continue
        if t == "<li>" and attends and attends[-1] == "</a>":
            attends.append("</li>")
        attends.append(t)
    return attends


def verifie(before_raw, after_raw, key, est_fr):
    """Échecs (liste vide = conforme) : le texte affiché et la séquence de balises ne
    diffèrent de l'avant QUE par les corrections du grain."""
    s1, e1 = value_span(before_raw, key)
    s2, e2 = value_span(after_raw, key)
    avant, apres = decode(before_raw[s1:e1]), decode(after_raw[s2:e2])
    manques = []
    # 1. hors des deux spans : octets identiques (comparaison indépendante de l'ordre
    #    des clés et de la taille des spans corrigés)
    if hors_spans(before_raw) != hors_spans(after_raw):
        manques.append("des octets hors <value> %s ont bougé" % key)
    # 2. le texte affiché : balises retirées, décodage HTML compris
    texte_avant = "".join(TAG.split(avant))
    texte_apres = "".join(TAG.split(apres))
    if texte_apres != fixe_texte(texte_avant, key, est_fr):
        manques.append("texte affiché de %s : différence hors typographie/orthographe" % key)
    # 3. la séquence de balises : - 2 st1, + 7 </li>, rien d'autre
    tags_avant = TAG.findall(avant)
    tags_apres = TAG.findall(apres)
    if tags_apres != balises_attendues(tags_avant, key):
        manques.append("séquence de balises de %s : écart non prévu" % key)
    # 4. BOM et fins de ligne du fichier entier, inchangés
    if before_raw[:3] != after_raw[:3]:
        manques.append("BOM modifié")
    if (before_raw.count(b"\r\n") != after_raw.count(b"\r\n")
            or before_raw.count(b"\n") != after_raw.count(b"\n")):
        manques.append("fins de ligne réécrites")
    # 5. le XML du fichier corrigé reste bien formé
    try:
        ET.fromstring(after_raw)
    except ET.ParseError as err:
        manques.append("XML mal formé après écriture : %s" % err)
    return manques


# --- plan / apply ---------------------------------------------------------------------
def parcourir(repo):
    etats = {}
    for f in FILES:
        path = os.path.join(repo, DIR, f)
        if not os.path.isfile(path):
            raise EtatInattendu("fichier absent : %s" % path)
        raw = read(path)
        if raw[:3] != BOM:
            raise EtatInattendu("%s : BOM absent (attendu)" % f)
        etats[f] = (raw, {key: etat_fichier(raw, key, f == FR) for key in KEYS})
    return etats


def lignes_touchees(before, after):
    """Lignes physiques différentes — le compte que `git diff --numstat` doit rendre."""
    a, b = before.split(b"\n"), after.split(b"\n")
    if len(a) != len(b):
        return None
    return sum(1 for x, y in zip(a, b) if x != y)


def run(repo, mode):
    etats = parcourir(repo)
    problemes, a_ecrire, tout_post = [], [], True
    for f, (raw, st) in sorted(etats.items()):
        a_corriger = [key for key in KEYS if st[key] == "pre"]
        for key in KEYS:
            if st[key] != "post":
                tout_post = False
            if isinstance(st[key], list):
                problemes.append("%s %s : %s" % (f, key, " ; ".join(st[key])))
        if not a_corriger or problemes or mode not in ("plan", "apply"):
            continue
        # UNE écriture par fichier : les corrections des deux clés sont posées
        # séquentiellement, le span de la seconde étant relocalisé sur les octets
        # déjà corrigés (la taille du premier span a pu bouger).
        courant, echecs = raw, []
        for key in KEYS:
            if key not in a_corriger:
                continue
            s, e = value_span(courant, key)
            try:
                apres, _ = transforme(courant[s:e], key, f == FR)
            except EtatInattendu as err:
                echecs.append("%s %s : %s" % (f, key, err))
                continue
            courant = courant[:s] + apres + courant[e:]
        problemes += echecs
        if not echecs:
            a_ecrire.append((f, courant, raw, tuple(a_corriger)))
    if problemes:
        print("REFUS : état mesuré différent de l'état épinglé — rien n'a été écrit.")
        for p in problemes:
            print("  " + p)
        return 2
    if tout_post:
        print("état : DÉJÀ CORRIGÉ (les 8 fichiers sont dans l'état attendu) — rien à faire.")
        return 0
    if mode != "apply":
        for f, (raw, st) in sorted(etats.items()):
            print("%-34s %s / %s" % (f, st[TERMS], st[PRIVACY]))
        for f, apres, raw, cles in a_ecrire:
            dl = len(apres) - len(raw)
            n = lignes_touchees(raw, apres)
            print("  %-34s %+d octets, %s lignes physiques touchées (numstat attendu %s/%s)"
                  % (f, dl, n, n, n))
        print("état : À CORRIGER (sortie 1). --apply écrit, tout ou rien.")
        return 1
    # apply : tout ou rien, et la vérification indépendante passe AVANT la première écriture
    verifs = []
    for f, apres, raw, cles in a_ecrire:
        for key in cles:
            verifs += ["%s %s : %s" % (f, key, m) for m in verifie(raw, apres, key, f == FR)]
    if verifs:
        print("REFUS : la vérification indépendante a échoué — rien n'a été écrit.")
        for v in verifs:
            print("  " + v)
        return 2
    for f, apres, raw, cles in a_ecrire:
        path = os.path.join(repo, DIR, f)
        with open(path, "wb") as fh:
            fh.write(apres)
        if read(path) != apres:
            print("REFUS : %s mal relu après écriture — arrêter et vérifier." % f)
            return 2
        dl = len(apres) - len(raw)
        n = lignes_touchees(raw, apres)
        print("%-34s écrit : %+d octets, numstat attendu %s/%s" % (f, dl, n, n))
    print("APPLIQUÉ : %d fichiers écrits, vérification indépendante VERTE (le texte affiché et "
          "la séquence de balises ne changent que par les corrections du grain)." % len(a_ecrire))
    return 0


# --- auto-test ------------------------------------------------------------------------
def fixture(est_fr):
    """Une fixture dont les COMPTES valent les épingles du dépôt.

    /privacy : 10 <li> et 2 </li> — l'item 1 est fermé (avec un blanc après, comme le dépôt),
    les items 2 à 8 sont ouverts (la transition « </a><li> » défectueuse), l'item 9 est fermé
    ET adjacent (la forme cible « </a></li><li> »), l'item 10 reste ouvert devant </ul>
    (le cas douteux). /terms : SA liste fermée, 8 <li> et 8 </li>, elle ne bouge pas.
    fr : 57 apostrophes droites hors balise et 0 dedans, 2 « &apos; », 1 « quant à »
    légitime, 1 « quand à », 1 « ouvre dérivée », 1 paire st1 aux attributs &quot; (le
    non-fr les porte en guillemets droits, comme le dépôt). CRLF hors valeur."""
    corps = ['&lt;p align=&quot;left"&gt;&lt;a href="#A%d"&gt;&lt;font size="2"&gt;'
             'titre %d&lt;/font&gt;&lt;/a&gt;' % (i, i) for i in range(1, 11)]
    seps = {1: "&lt;/li&gt; &lt;li&gt;",   # fermée, un blanc après : non adjacente
            9: "&lt;/li&gt;&lt;li&gt;",    # fermée ET adjacente : la forme cible
            10: "&lt;/ul&gt;"}
    priv = "&lt;ul&gt;&lt;li&gt;"
    for i, corps_i in enumerate(corps, start=1):
        priv += corps_i + seps.get(i, "&lt;li&gt;")
    priv += " le 30/01/2005 " + ("l'info " * 57 if est_fr
                                  else "information of a third party ") + "&lt;/ul&gt;"
    terms = "&lt;ul&gt;" + "".join("&lt;li&gt;t%d&lt;/li&gt;" % i for i in range(8)) + "&lt;/ul&gt;"
    if est_fr:
        terms += "&lt;p align=&quot;justify&quot;&gt;Confiance dans l&apos;Economie Numérique. "
        terms += "L&apos;Éditeur du Site, garantie quant à leur contenu. "
        terms += "quand à l’utilisation, ni créer d’ouvre dérivée. DE &lt;st1:personname "
        terms += "productid=&quot;LA PERTE DE&quot; w:st=&quot;on&quot;&gt;LA PERTE DE"
        terms += "&lt;/st1:personname&gt; BÉNÉFICE&lt;/p&gt;"
    else:
        terms += ('&lt;p align="justify"&gt;the Economy, guarantee as to their content, '
                  'for the use, nor a derived work. DE &lt;st1:personname '
                  'productid="LA PERTE DE" w:st="on"&gt;LOSS OF&lt;/st1:personname&gt; '
                  'BENEFIT&lt;/p&gt;')
    return ("<root>\r\n"
            '  <data name="MESSAGE_PORTAL_TERMS.Text" xml:space="preserve">\r\n'
            '    <value xml:space="preserve">' + terms + "</value>\r\n"
            "  </data>\r\n"
            '  <data name="MESSAGE_PORTAL_PRIVACY.Text" xml:space="preserve">\r\n'
            '    <value xml:space="preserve">' + priv + "</value>\r\n"
            "  </data>\r\n</root>\r\n").encode("utf-8")


def self_test():
    """Auto-test sur une fixture construite ici : la double route (écriture brute vs
    vérification décodée), le remplacement hors balise, le refus sur compte inattendu,
    la détection d'une apostrophe DANS une balise. Les épingles « curly » valent le DÉPÔT
    (131/65) : elles sont ajustées à la fixture le temps du test, puis remises."""
    import shutil
    from tempfile import mkdtemp
    d = mkdtemp(prefix="p24111-self")
    garde = {k: POST_FR[k]["curly"] for k in KEYS}
    try:
        POST_FR[TERMS]["curly"] = 4      # 2 de la fixture + 2 converties
        POST_FR[PRIVACY]["curly"] = 57   # 0 + 57 converties
        os.makedirs(os.path.join(d, DIR))
        originaux = {}
        for f in FILES:
            originaux[f] = BOM + fixture(f == FR)
            with open(os.path.join(d, DIR, f), "wb") as fh:
                fh.write(originaux[f])
        # 1. la fixture vaut l'état « avant » : --apply écrit et sort 0
        rc = run(d, "apply")
        assert rc == 0, "apply sur fixture conforme -> 0 attendu, reçu %s" % rc
        for f in FILES:
            apres = read(os.path.join(d, DIR, f))
            assert apres != originaux[f], "%s : rien écrit" % f
            assert apres[:3] == BOM, "%s : BOM perdu" % f
            assert apres.count(b"\r\n") == originaux[f].count(b"\r\n"), "%s : CRLF réécrit" % f
            assert apres.count(b"\n") == originaux[f].count(b"\n"), "%s : LF réécrit" % f
            assert apres.count(DEFECT_LI) == 0 and apres.count(FIXED_LI) == 8, f
            assert apres.count(b"st1:") == 0, f
            if f == FR:
                assert apres.count(b"&apos;") == 0 and apres.count("d’œuvre dérivée".encode()) == 1
                assert apres.count("quand à".encode()) == 0
                assert apres.count("quant à".encode()) == 2
                assert apres.count(b"'") == 0, "apostrophe droite restante"
        # 2. rejouer apply : déjà corrigé, rien à faire, sortie 0
        rc2 = run(d, "apply")
        assert rc2 == 0, "apply sur état corrigé -> 0 attendu, reçu %s" % rc2
        # 3. un compte inattendu (un <li> de plus) : refus nommé, rien d'écrit
        casse = BOM + fixture(True).replace(
            b"titre 2&lt;/font&gt;&lt;/a&gt;&lt;li&gt;",
            b"titre 2&lt;/font&gt;&lt;/a&gt;&lt;li&gt;&lt;p&gt;z&lt;/p&gt;&lt;li&gt;")
        with open(os.path.join(d, DIR, FR), "wb") as fh:
            fh.write(casse)
        rc3 = run(d, "apply")
        assert rc3 == 2, "compte inattendu -> refus attendu, reçu %s" % rc3
        assert read(os.path.join(d, DIR, FR)) == casse, "fichier modifié malgré le refus"
        # 4. une apostrophe DANS une balise : comptée « dans », refusée par l'appelant
        span = casse[value_span(casse, PRIVACY)[0]:value_span(casse, PRIVACY)[1]]
        poison = span.replace(b'href="#A1"', b"href='#A1'")
        _, hors, dans = remplace_hors_balises(poison, b"'", CURLY.encode())
        # l'attribut empoisonné porte DEUX apostrophes (ouvrante + fermante) : le compte
        # « dans balise » les voit toutes les deux, les 57 autres restent « hors »
        assert dans == 2 and hors == 57, (dans, hors)
        # 5. la double route sur chaque fichier : verifie(before, after) est vide
        for f in FILES:
            brut = originaux[f]
            for key in KEYS:
                s, e = value_span(brut, key)
                apres, _ = transforme(brut[s:e], key, f == FR)
                m = verifie(brut, brut[:s] + apres + brut[e:], key, f == FR)
                assert m == [], (f, key, m)
        # 6. un mutant d'écriture (texte intérieur st1 jeté) est vu par la seconde route
        s, e = value_span(originaux[FR], TERMS)
        span_mut = originaux[FR][s:e].replace(b"&gt;LA PERTE DE&lt;/st1:personname&gt;",
                                              b"&gt;&lt;/st1:personname&gt;")
        m = verifie(originaux[FR], originaux[FR][:s] + span_mut + originaux[FR][e:], TERMS, True)
        assert m and any("texte affiché" in x for x in m), m
        print("auto-test : VERT (double route, hors-balise, refus sur compte, mutant vu)")
        return 0
    finally:
        for k, v in garde.items():
            POST_FR[k]["curly"] = v
        shutil.rmtree(d, ignore_errors=True)


def main():
    p = argparse.ArgumentParser(description="Typo/orthographe /terms /privacy (P24-111, #2572)")
    p.add_argument("--repo", default=REPO)
    p.add_argument("--plan", action="store_true", help="état + ce que --apply écrirait, sans écrire")
    p.add_argument("--apply", action="store_true", help="corrige les 8 fichiers, tout ou rien")
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        return self_test()
    try:
        return run(a.repo, "apply" if a.apply else ("plan" if a.plan else "check"))
    except EtatInattendu as err:
        print("REFUS : %s — rien n'a été écrit." % err)
        return 2


if __name__ == "__main__":
    sys.exit(main())
