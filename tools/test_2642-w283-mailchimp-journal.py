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

CE QUI EST EPINGLE — par listes fermees : ce qui n'est pas nomme est refuse. Une liste de mots
interdits ne garde que l'orthographe des defauts deja vus ; une donnee reintroduite sous un
autre nom passe (contre-revue po-2024 du 24/12 : huit mutants survivaient au banc d'avant).
  1. Le service de journal est demande par `ISystemLogService`, une seule fois, par une
     declaration `var x = GetService<ISystemLogService>();`. `ILogService` est banni du code,
     sous tout nom (qualifie compris). Les commentaires ne comptent pas.
  2. Le journal de la requete (« will send ») ne porte que `logTimeStamp`, `method` et
     `logUrl` (l'adresse de la liste) ; `method` et `logUrl` doivent y etre.
  3. Le journal de la reponse (« got response ») ne porte que `logTimeStamp` et
     `r.StatusCode`, qui doit y etre.
  4. Toute autre ecriture de journal ne porte que des constantes. Est une ecriture de journal
     tout appel d'une methode sur un enregistreur : `Log` ; tout nom declare du type d'une
     interface de journal (`ISystemLogService journal;`, `ISystemLogService? journal = ...`,
     `global::...ISystemLogService journal = ...`, parametre `ISystemLogService journal`,
     motif `is ISystemLogService journal`) ; le resultat de `GetService<ISystemLogService>()` ;
     et leurs alias (`var journal = x;`, `dynamic journal = Log;`, cast `(T)x` ou `(T?)(x)`,
     `x as T`, `Log.Call()`). L'appel peut s'ecrire `x.M()`, `x?.M()`, `(x).M()`,
     `((T)x).M()`, `(x as T).M()`, `(x)?.M()` ou `x()` (enregistreur rendu par un delegue,
     `Log.Call()`).
  5. Chaque appel a `MailchimpRequest` donne l'adresse de la liste comme adresse journalisee.
  6. L'appel a Mailchimp reste intact : la requete part toujours a l'adresse du membre
     (empreinte MD5 comprise), jamais a l'adresse journalisee ; les appels PUT et POST
     rendent le code de statut seul — c'est `msg`, qui part dans le message de l'exception.
  7. Les deux copies sont un miroir : une fois la qualification `System.Net.Http.` retiree,
     elles sont identiques octet pour octet.
  8. Perimetre des donnees : l'adresse, les noms, le corps, l'adresse du membre, le contenu
     de la reponse, la requete et la reponse HTTP, le statut de l'abonne, la cle (`apiKey`,
     `encodedApiKey`, et le reglage `MailchimpAPIKey` qui la porte) et `msg` ne figurent que
     dans les lignes de `LIGNES_AUTORISEES`, et chacune de ces lignes est dans le code. Une
     ligne nouvelle qui touche une de ces donnees est un defaut, ou qu'elle aille ensuite.

Une chaine interpolee (`$"...{x}..."`) dans une ecriture de journal est un defaut : elle porte
des donnees sans les ecrire comme des arguments.

LIMITES MESUREES (27/12, W2-102 ; contre les 21 sondes d'ai-01 sur #2726, c.8070099509, et
onze formes de web2) : les alias par type nullable, cast, `as`, `(T?)(x)`, parametre type
d'interface, motif `is`, declaration puis affectation, `Log.Call()` et les receveurs `?.`,
entre parentheses, castes ou `as` sont suivis et tuent les sondes. Restent hors de portee du
contrat textuel trois formes, chacune epinglee par un test de survie (`test_limite_...`) :
  - un enregistreur dont le RECEVEUR est une expression calculee (`(x ?? x).Add(...)`) : le
    receveur n'est pas un nom ; une donnee de `SENSIBLES` reste vue par la regle 8, une
    ecriture non sensible (un horodatage) SURVIT ;
  - un enregistreur rendu par une FABRIQUE (`var journal = Fabrique();`) : la regle 4 ne voit
    pas `journal` ; meme limite ;
  - un enregistreur passe a une methode auxiliaire par un parametre d'un TYPE PLUS LARGE
    (`object journal`, `dynamic journal`) puis caste dans le corps : la regle 4 ne voit pas
    l'ecriture ; une donnee sensible reste vue par la regle 8, sur la ligne de l'appel.
La cle lue sous un autre nom (`var k = App.Settings.MailchimpAPIKey;`) est vue par la regle 8
sur la ligne qui la lit ; son ecriture dans un journal est vue par la regle 4 (argument non
constant). Le journal de la plateforme n'a pas ces limites : la regle 1 epingle la forme
entiere de son ecriture.

CE QUE CE TEST NE PROUVE PAS : que `GetService<ILogService>()` leve sur le site. Mesure du
24/12 sur les assemblages servis (2sxc 22.1.0.0) : les deux fichiers compilent, l'interface
`ILogService` existe encore et n'est referencee par aucun assemblage servi. La levee est le
constat du 19/12 sur `SendMail.cs`, meme application, meme appel. La regle 8 epingle des
NOMS de ce fichier : une donnee lue par un autre chemin (un parametre nouveau, la requete
HTTP) n'est vue que si elle arrive dans une ecriture de journal (regles 2 a 4).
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

# Les donnees du visiteur, la cle, et ce qui part dans le message de l'exception (regle 8).
SENSIBLES = (
    "email", "fname", "lname",                       # adresse et noms du visiteur
    "body", "url", "subscriberUrl",                  # corps de la requete ; adresse du membre (empreinte MD5)
    "response", "Response",                          # contenu de la reponse : l'enregistrement de l'abonne
    "SenderName", "SenderLastName", "SenderMail", "contactFormRequest",
    "apiKey", "encodedApiKey", "MailchimpAPIKey",    # la cle : la variable et le reglage qui la porte
    "msg",                                           # rendu a `Subscribe`, donc au message de l'exception
    "responseMessage", "requestMessage",             # contenu de la reponse, corps de la requete
    "currentStatus",                                 # statut de l'abonne, extrait de la reponse
)

# Les seules lignes du fichier qui ont le droit de toucher une de ces donnees (regle 8).
LIGNES_AUTORISEES = frozenset((
    'public void SubscribeIfEnabled(Dictionary<string, object> contactFormRequest)',
    'if (contactFormRequest.ContainsKey("MailChimp"))',
    'if (contactFormRequest["MailChimp"].ToString() == "True")',
    'Subscribe(contactFormRequest);',
    'public string Subscribe(Dictionary<string, object> contactFormRequest)',
    'var SenderName = (contactFormRequest.ContainsKey("SenderName") ? contactFormRequest["SenderName"].ToString() : "");',
    'var SenderLastName = (contactFormRequest.ContainsKey("SenderLastName") ? contactFormRequest["SenderLastName"].ToString() : "");',
    'var msg = SubscribeToMailChimp(App.Settings.MailchimpServer, App.Settings.MailchimpListId, App.Settings.MailchimpAPIKey, contactFormRequest["SenderMail"].ToString(), SenderName, SenderLastName);',
    'if (msg != "OK")',
    'throw new Exception("Mailchimp registration failed - check EventLog - msg was " + msg);',
    'private string SubscribeToMailChimp(string srv, string listId, string apiKey, string email, string fname, string lname)',
    'var subscriberUrl = baseUrl + "/" + CreateMD5(email.ToLower());',
    'var body = new',
    'email_address = email,',
    'merge_fields = new { FNAME = fname, LNAME = lname }',
    'var response = MailchimpRequest(subscriberUrl, "GET", "", apiKey, baseUrl);',
    'if (response.StatusCode == HttpStatusCode.OK)',
    'var currentStatus = Convert.Json.To<dynamic>(response.Response).status;',
    'if (currentStatus == "subscribed") return "OK";',
    'requestMessage.Content.Headers.Remove("Content-Type");',
    'requestMessage.Content.Headers.Add("Content-Type", "application/json; charset=utf-8");',
    'var responseMessage = client.SendAsync(requestMessage).Result;',
    'StatusCode = responseMessage.StatusCode,',
    'return MailchimpRequest(subscriberUrl, "PUT", Convert.Json.ToJson(body), apiKey, baseUrl).StatusCode.ToString();',
    'return MailchimpRequest(baseUrl, "POST", Convert.Json.ToJson(body), apiKey, baseUrl).StatusCode.ToString();',
    'public string Response;',
    'private MailchimpResponse MailchimpRequest(string url, string method, string body, string apiKey, string logUrl)',
    'String encodedApiKey = System.Convert.ToBase64String(System.Text.Encoding.GetEncoding("ISO-8859-1").GetBytes("anystring" + ":" + apiKey));',
    'var requestMessage = new HttpRequestMessage(httpMethod, url);',
    'requestMessage.Headers.Add("Authorization", "Basic " + encodedApiKey);',
    'requestMessage.Content = new StringContent(body);',
    'var response = responseMessage.Content.ReadAsStringAsync().Result;',
    'Response = response',
))


# ---------------------------------------------------------------- outils de lecture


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


def regle_service(code):
    defauts = []
    if re.search(r"\bILogService\b", code):
        defauts.append("regle 1 : ILogService figure dans le code, sous un nom quelconque")
    demandes = re.findall(r"\bGetService\s*<\s*([^<>]*?)\s*>\s*\(", code)
    if demandes != ["ISystemLogService"]:
        defauts.append(f"regle 1 : appels a GetService<...> lus : {demandes} (attendu, une seule fois : ISystemLogService)")
    if len(re.findall(r"\bvar\s+\w+\s*=\s*GetService\s*<\s*ISystemLogService\s*>\s*\(\s*\)\s*;", code)) != 1:
        defauts.append("regle 1 : il faut une declaration `var x = GetService<ISystemLogService>();` (une seule)")
    return defauts


# Les interfaces du journal 2sxc : leur nom ecrit comme TYPE designe un enregistreur.
JOURNAUX = r"(?:ISystemLogService|ILogService|ILog)\b"
TYPE_JOURNAL = r"\b(?:global::)?(?:[A-Za-z_]\w*\s*\.\s*)*" + JOURNAUX
MOTS_CLES = frozenset(("is", "as", "and", "or", "not", "null", "new", "var", "dynamic", "return", "else",
                       "in", "out", "ref", "if", "for", "foreach", "while", "true", "false", "this", "base",
                       "typeof", "nameof", "default", "switch", "case", "when"))


def affectations(code):
    """Chaque affectation simple `nom = expression` de la vue `code` : (nom, expression).

    L'expression court jusqu'au `;` ou a la `,` de niveau superieur. `==`, `=>`, `<=`, `>=`,
    `!=` et les affectations composees (`+=`, `??=`, ...) ne sont pas des affectations simples.
    """
    for m in re.finditer(r"(?<![=!<>+\-*/%&|^])=(?![=>])", code):
        gauche = re.search(r"([A-Za-z_]\w*)\s*$", code[max(0, m.start() - 80):m.start()])
        if not gauche:
            continue
        profondeur, j, n = 0, m.end(), len(code)
        while j < n:
            c = code[j]
            if c in "([{":
                profondeur += 1
            elif c in ")]}":
                if profondeur == 0:
                    break
                profondeur -= 1
            elif c in ";," and profondeur == 0:
                break
            j += 1
        yield gauche.group(1), code[m.end():j]


def sans_parentheses(texte):
    """`texte` sans les parentheses qui l'englobent entierement : `((x))` -> `x`, `(a)+(b)` inchange."""
    while texte.startswith("("):
        profondeur = 0
        for k, c in enumerate(texte):
            if c == "(":
                profondeur += 1
            elif c == ")":
                profondeur -= 1
                if profondeur == 0:
                    break
        if profondeur != 0 or k != len(texte) - 1:
            break
        texte = texte[1:-1]
    return texte


def designe(expression, noms):
    """Vrai si l'expression (vue `code`) designe un enregistreur de `noms` : son nom, un cast
    `(T)x` / `(T?)x`, un `x as T`, un appel ou un membre sur l'un d'eux (`Log.Call()`), ou le
    resultat de `GetService<...>()` pour une interface de journal."""
    e = re.sub(r"\(\s*" + TYPE_JOURNAL + r"\s*\??\s*\)", " ", expression)
    e = re.sub(r"\s+as\s+" + TYPE_JOURNAL + r"\s*\??", " ", e)
    e = sans_parentheses(re.sub(r"\s+", "", e))
    alt = "|".join(re.escape(nom) for nom in sorted(noms, key=len, reverse=True))
    if re.match(r"(?:" + alt + r")\b", e):
        return True
    return bool(re.match(r"GetService<" + TYPE_JOURNAL + r">\(", e))


def enregistreurs(code):
    """Les noms par lesquels le fichier ecrit dans un journal.

    `Log` ; tout nom declare du type d'une interface de journal (`ISystemLogService journal;`,
    `ISystemLogService? journal = ...`, `global::...ISystemLogService journal = ...`, parametre
    `ISystemLogService journal`, motif `is ISystemLogService journal`) ; et tout nom affecte
    d'une expression qui en designe un (`var journal = x;`, `dynamic journal = Log;`, cast,
    `as`, `(T?)(x)`, appel `Log.Call()`). La fermeture est transitive.
    """
    noms = {"Log"}
    # le nom suit le type : pas une methode qui REND le type (`ISystemLogService Fabrique()`)
    noms.update(n for n in re.findall(TYPE_JOURNAL + r"\s*\??\s+(\w+)\b(?!\s*\()", code) if n not in MOTS_CLES)
    nouveau = True
    while nouveau:
        nouveau = False
        for nom, expression in affectations(code):
            if nom not in noms and nom not in MOTS_CLES and designe(expression, noms):
                noms.add(nom)
                nouveau = True
    return noms


def receveurs(code, noms):
    """La vue `code` ou le receveur d'un appel est ramene a son nom : parentheses autour d'un
    enregistreur, cast devant lui, `as T` apres lui — remplaces par des blancs, longueur gardee.
    Repete jusqu'a stabilite (`((T)x).M()`, `((x)).M()`)."""
    alt = "|".join(re.escape(nom) for nom in sorted(noms, key=len, reverse=True))
    nom = r"(" + alt + r")"
    blanc = lambda m: " " * len(m.group(0))
    avant = None
    while avant != code:
        avant = code
        code = re.sub(r"\(\s*" + TYPE_JOURNAL + r"\s*\??\s*\)\s*(?=" + nom + r"\b)", blanc, code)
        code = re.sub(nom + r"\s+as\s+" + TYPE_JOURNAL + r"\s*\??\s*",
                      lambda m: m.group(1) + " " * (len(m.group(0)) - len(m.group(1))), code)
        code = re.sub(r"\(\s*" + nom + r"\s*\)",
                      lambda m: " " + m.group(1) + " " * (len(m.group(0)) - len(m.group(1)) - 1), code)
    return code


def ecritures_journal(code):
    """Chaque appel d'une methode sur un enregistreur : (receveur, methode, debut des arguments, fin).

    L'appel peut s'ecrire `x.M(...)`, `x?.M(...)`, `(x).M(...)`, `((T)x).M(...)`,
    `(x as T).M(...)`, `(x)?.M(...)`, `x.M<T>(...)` ou `x(...)` (delegue).
    """
    noms = enregistreurs(code)
    normalise = receveurs(code, noms)
    alt = "|".join(re.escape(nom) for nom in sorted(noms, key=len, reverse=True))
    motif = re.compile(r"\b(" + alt + r")\b\s*\??\s*(?:\.\s*(\w+)\s*(?:<[^<>()]*>)?\s*)?\(")
    for m in motif.finditer(normalise):
        fin = fermante(normalise, m.end() - 1)
        if fin >= 0:
            yield m.group(1), m.group(2) or "", m.end(), fin


# Marqueur du journal -> (regle, noms permis, noms requis).
MARQUEURS = {
    "will send": (2, {"logTimeStamp", "method", "logUrl"}, {"method", "logUrl"}),
    "got response": (3, {"logTimeStamp", "r", "StatusCode"}, {"r", "StatusCode"}),
}


def regles_journal(code, litteraux):
    """Regles 2, 3 et 4 : ce que chaque ecriture de journal a le droit de porter."""
    defauts, vus = [], dict.fromkeys(MARQUEURS, 0)
    for receveur, methode, debut, fin in ecritures_journal(code):
        arguments, noms = litteraux[debut:fin], set(re.findall(r"[A-Za-z_]\w*", code[debut:fin]))
        marqueur = next((m for m in MARQUEURS if m in arguments), None)
        if marqueur is None:
            if noms:
                defauts.append(
                    f"regle 4 : l'ecriture de journal {receveur + '.' + methode if methode else receveur}"
                    f" porte autre chose que des constantes : {', '.join(sorted(noms))}")
            continue
        numero, permis, requis = MARQUEURS[marqueur]
        vus[marqueur] += 1
        if "§" in code[debut:fin]:
            defauts.append(f"regle {numero} : chaine interpolee dans le journal {marqueur!r}")
        for nom in sorted(requis - noms):
            defauts.append(f"regle {numero} : {nom} manque dans le journal {marqueur!r}")
        importuns = sorted(noms - permis)
        if importuns:
            defauts.append(
                f"regle {numero} : {', '.join(importuns)} figure dans le journal {marqueur!r} (permis : {', '.join(sorted(permis))})")
    for marqueur, (numero, _, _) in MARQUEURS.items():
        if vus[marqueur] != 1:
            defauts.append(f"regle {numero} : {vus[marqueur]} ecritures de journal portant {marqueur!r} (attendu 1)")
    return defauts


def regle_adresse_journalisee(litteraux):
    defauts = []
    for arguments in appels(litteraux, "MailchimpRequest"):
        morceaux = decouper(arguments)
        if morceaux and morceaux[0].startswith("string "):
            if len(morceaux) != 5 or morceaux[4] != "string logUrl":
                defauts.append("regle 5 : la declaration de MailchimpRequest doit porter un 5e parametre `string logUrl`")
            continue
        if len(morceaux) != 5:
            defauts.append(f"regle 5 : appel a MailchimpRequest a {len(morceaux)} arguments (attendu 5)")
        elif morceaux[4] != "baseUrl":
            defauts.append(f"regle 5 : l'adresse journalisee est {morceaux[4]!r}, attendu `baseUrl`")
    if not defauts and len(appels(litteraux, "MailchimpRequest")) != 4:
        defauts.append("regle 5 : il doit y avoir la declaration et trois appels a MailchimpRequest")
    return defauts


def regle_appel_intact(litteraux):
    defauts = []
    for attendu in (
        'var subscriberUrl = baseUrl + "/" + CreateMD5(email.ToLower());',
        'MailchimpRequest(subscriberUrl, "GET"',
        "var requestMessage = new HttpRequestMessage(httpMethod, url);",
        "client.SendAsync(requestMessage)",
        'return MailchimpRequest(subscriberUrl, "PUT", Convert.Json.ToJson(body), apiKey, baseUrl).StatusCode.ToString();',
        'return MailchimpRequest(baseUrl, "POST", Convert.Json.ToJson(body), apiKey, baseUrl).StatusCode.ToString();',
    ):
        if attendu not in litteraux:
            defauts.append(f"regle 6 : manque {attendu!r}")
    return defauts


def regle_miroir(brut_live, brut_staging):
    """Les deux copies ne doivent differer que par la qualification `System.Net.Http.`."""
    normalise = brut_live.replace("System.Net.Http.", "")
    if normalise != brut_staging:
        a, b = normalise.split("\n"), brut_staging.split("\n")
        for n, (x, y) in enumerate(zip(a, b), 1):
            if x != y:
                return [f"regle 7 : live et staging different ligne {n}"]
        return [f"regle 7 : live et staging ont {len(a)} et {len(b)} lignes"]
    return []


def regle_perimetre(litteraux, a_tele):
    """Regle 8 : les donnees epinglees ne figurent que dans `LIGNES_AUTORISEES`."""
    defauts = []
    ecrites = [ligne.strip() for ligne in litteraux.split("\n")]
    lues = [ligne.strip() for ligne in a_tele.split("\n")]
    for numero, (texte, portee) in enumerate(zip(ecrites, lues), 1):
        touches = [s for s in SENSIBLES if re.search(r"\b" + s + r"\b", portee)]
        if touches and texte not in LIGNES_AUTORISEES:
            defauts.append(
                f"regle 8 : la ligne {numero} porte une donnee du visiteur ou la cle ({', '.join(sorted(touches))})"
                f" hors des lignes autorisees : {texte[:60]}")
    presentes = set(ecrites)
    for texte in sorted(LIGNES_AUTORISEES):
        if texte not in presentes:
            defauts.append(f"regle 8 : ligne autorisee absente du code (le fichier a change, la liste est a relire) : {texte[:60]}")
    return defauts


def verifier(brut_live, brut_staging):
    defauts = []
    for variante, brut in (("live", brut_live), ("staging", brut_staging)):
        litteraux, code, a_tele = decoder(brut)
        defauts += [f"{variante} : {d}" for d in regle_service(code)]
        defauts += [f"{variante} : {d}" for d in regles_journal(code, litteraux)]
        defauts += [f"{variante} : {d}" for d in regle_adresse_journalisee(litteraux)]
        defauts += [f"{variante} : {d}" for d in regle_appel_intact(litteraux)]
        defauts += [f"{variante} : {d}" for d in regle_perimetre(litteraux, a_tele)]
    return defauts + regle_miroir(brut_live, brut_staging)


def etiquette(defaut):
    """La regle d'un defaut : `live : regle 2 : ...` ou `regle 7 : ...`."""
    m = re.match(r"(?:[^:]* : )?regle (\d+)", defaut)
    return f"regle {m.group(1)}" if m else defaut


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
    """Chaque regle voit son defaut : les mutations sont appliquees aux deux copies, et les
    defauts NOUVEAUX sont exactement ceux des regles attendues — ni une de moins (le mutant
    aurait survecu), ni une de plus (une regle tirerait a cote)."""

    def defauts_nouveaux(self, *mutations):
        """Les defauts nouveaux apres les mutations, appliquees aux deux copies (ancre absente
        -> test saute : l'arbre examine est anterieur)."""
        textes = [lire(chemin) for chemin in CHEMINS]
        for avant, _ in mutations:
            if any(avant not in texte for texte in textes):
                self.skipTest("une ancre de mutation n'est pas presente dans l'arbre examine (arbre anterieur)")
        deja = set(verifier(*textes))
        for avant, apres in mutations:
            textes = [muter(texte, avant, apres) for texte in textes]
        return set(verifier(*textes)) - deja

    def verifier_mutation(self, regles_attendues, *mutations):
        nouveaux = self.defauts_nouveaux(*mutations)
        self.assertTrue(nouveaux, "la mutation n'a produit aucun defaut nouveau : le mutant SURVIT")
        regles = {etiquette(d) for d in nouveaux}
        self.assertEqual(regles, set(regles_attendues), f"defauts nouveaux : {sorted(nouveaux)}")


# ---- les mutations de l'auteur (24/12) : les defauts de l'arbre anterieur

    def test_1_ancienne_interface(self):
        self.verifier_mutation(("regle 1",), ("GetService<ISystemLogService>()", "GetService<ILogService>()"))

    def test_2_corps_dans_le_journal(self):
        self.verifier_mutation(
            ("regle 2", "regle 8"),
            ('+ " request to " + logUrl);', '+ " request to " + logUrl + " with body " + body);'))

    def test_2_adresse_du_membre_dans_le_journal(self):
        self.verifier_mutation(("regle 2", "regle 8"), ('+ " request to " + logUrl);', '+ " request to " + url);'))

    def test_3_contenu_dans_le_journal(self):
        self.verifier_mutation(
            ("regle 3", "regle 8"),
            ('+ " - got response: " + r.StatusCode);', '+ " - got response: " + r.StatusCode + " with content " + r.Response);'))

    def test_4_nom_dans_le_journal(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            ("    // 2026-12-24: the visitor's name is no longer written to the log (W2-83)\n",
             '    Log.Add("Name:" + SenderName + ", LastName:" + SenderLastName);\n'))

    def test_5_adresse_du_membre_comme_adresse_journalisee(self):
        self.verifier_mutation(
            ("regle 5", "regle 8"),
            ('MailchimpRequest(subscriberUrl, "GET", "", apiKey, baseUrl)',
             'MailchimpRequest(subscriberUrl, "GET", "", apiKey, subscriberUrl)'))

    def test_6_empreinte_absente(self):
        self.verifier_mutation(("regle 6", "regle 8"), ('CreateMD5(email.ToLower())', 'email.ToLower()'))

    def test_6_requete_envoyee_a_l_adresse_journalisee(self):
        self.verifier_mutation(
            ("regle 6", "regle 8"), ("new HttpRequestMessage(httpMethod, url)", "new HttpRequestMessage(httpMethod, logUrl)"))

    def test_7_copies_qui_divergent(self):
        if "logs the status code only" not in lire(CHEMINS[1]):
            self.skipTest("l'ancre de mutation n'est pas presente dans l'arbre examine (arbre anterieur)")
        deja = set(verifier(lire(CHEMINS[0]), lire(CHEMINS[1])))
        apres = set(verifier(
            lire(CHEMINS[0]), muter(lire(CHEMINS[1]), "logs the status code only", "logs the status")))
        nouveaux = apres - deja
        self.assertTrue(nouveaux, "la mutation n'a produit aucun defaut nouveau : le mutant SURVIT")
        self.assertEqual({etiquette(d) for d in nouveaux}, {"regle 7"}, f"defauts nouveaux : {sorted(nouveaux)}")


# ---- les mutations de la contre-revue po-2024 (24/12, c.8037912183) : la donnee
#      revient sous une orthographe que les listes de mots interdits ne connaissaient pas

    ANCRE_TEMPS = "    var logTimeStamp = DateTime.Now;\n"
    ANCRE_COMPTE_RENDU = "    // 2026-12-24: logs the status code only, the content carried the subscriber (W2-83)\n"

    def test_4_formulaire_entier_dans_le_log_2sxc(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            ("var wrapLog = Log.Call();\n",
             'var wrapLog = Log.Call();\n    Log.Add("requete: " + Convert.Json.ToJson(contactFormRequest));\n'))

    def test_4_adresse_et_corps_dans_le_log_2sxc(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            ("    // First check if user is already in list\n",
             '    Log.Add("mail " + email + " corps " + Convert.Json.ToJson(body));\n    // First check if user is already in list\n'))

    def test_4_enregistrement_de_l_abonne_dans_le_journal(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            (self.ANCRE_COMPTE_RENDU, '    platformLogService.Add("Mailchimp controller", "contenu: " + response);\n' + self.ANCRE_COMPTE_RENDU))

    def test_3_contenu_par_autre_nom(self):
        self.verifier_mutation(
            ("regle 3", "regle 8"),
            ('+ " - got response: " + r.StatusCode);', '+ " - got response: " + r.StatusCode + " with content " + response);'))

    def test_4_adresse_du_membre_dans_le_log_2sxc(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"), (self.ANCRE_TEMPS, '    Log.Add("membre " + subscriberUrl);\n' + self.ANCRE_TEMPS))

    def test_2_corps_sous_un_alias(self):
        self.verifier_mutation(
            ("regle 2", "regle 8"),
            (self.ANCRE_TEMPS, "    var copie = body;\n" + self.ANCRE_TEMPS),
            ('+ " request to " + logUrl);', '+ " request to " + copie);'))

    def test_1_interface_ancienne_sous_son_nom_qualifie(self):
        self.verifier_mutation(
            ("regle 1",),
            ("    // 2026-12-24: ISystemLogService replaces ILogService, absent from the 2sxc 22 graph (W2-83)\n"
             "    var platformLogService = GetService<ISystemLogService>();\n",
             "    // 2026-12-24: the expected call is kept here for reference\n"
             "    // var platformLogService = GetService<ISystemLogService>();\n"
             "    var platformLogService = GetService<ToSic.Sxc.Services.ILogService>();\n"))

    def test_6_le_put_rend_le_contenu_dans_msg(self):
        self.verifier_mutation(
            ("regle 6", "regle 8"),
            ('return MailchimpRequest(subscriberUrl, "PUT", Convert.Json.ToJson(body), apiKey, baseUrl).StatusCode.ToString();',
             'return MailchimpRequest(subscriberUrl, "PUT", Convert.Json.ToJson(body), apiKey, baseUrl).Response;'))

    def test_6_le_post_rend_le_contenu_dans_msg(self):
        self.verifier_mutation(
            ("regle 6", "regle 8"),
            ('return MailchimpRequest(baseUrl, "POST", Convert.Json.ToJson(body), apiKey, baseUrl).StatusCode.ToString();',
             'return MailchimpRequest(baseUrl, "POST", Convert.Json.ToJson(body), apiKey, baseUrl).Response;'))


# ---- trois mutations de plus (web2) : les issues que les listes fermees laissaient encore

    def test_4_enregistreur_sous_un_alias(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            (self.ANCRE_TEMPS, "    var journal = platformLogService;\n" + self.ANCRE_TEMPS),
            (self.ANCRE_COMPTE_RENDU, '    journal.Add("mail " + email);\n' + self.ANCRE_COMPTE_RENDU))

    def test_2_chaine_interpolee(self):
        self.verifier_mutation(
            ("regle 2",),
            ('platformLogService.Add("Mailchimp controller", logTimeStamp + " - will send " + method + " request to " + logUrl);',
             'platformLogService.Add("Mailchimp controller", $"{logTimeStamp} - will send {method} request to {logUrl}");'))

    def test_8_donnee_dans_une_chaine_interpolee(self):
        self.verifier_mutation(
            ("regle 8",),
            ("    // First check if user is already in list\n",
             '    var copie = $"{email}";\n    // First check if user is already in list\n'))


# ---- quatre mutations de la contre-revue po-2024 du 24/12 sur #2712 (P3, c.8047730223) : un nom
#      d'enregistreur hors de `var` n'etait pas un enregistreur. Elles survivent au banc d'avant ;
#      ici la regle 4 suit l'alias quelle que soit la forme de sa declaration, et la regle 8
#      epingle aussi la requete, la reponse HTTP et le statut de l'abonne.

    ANCRE_REPONSE = "    var responseMessage = client.SendAsync(requestMessage).Result;\n"
    ANCRE_STATUT = "      var currentStatus = Convert.Json.To<dynamic>(response.Response).status;\n"
    ECRITURE_CONTENU = '    journal.Add("Mailchimp controller", "contenu: " + responseMessage.Content.ReadAsStringAsync().Result);\n'

    def test_4_alias_de_type_ecrit(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            (self.ANCRE_REPONSE, self.ANCRE_REPONSE + "    ISystemLogService journal = platformLogService;\n" + self.ECRITURE_CONTENU))

    def test_4_alias_dynamique(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            (self.ANCRE_REPONSE, self.ANCRE_REPONSE + "    dynamic journal = platformLogService;\n" + self.ECRITURE_CONTENU))

    def test_4_enregistreur_passe_en_argument_d_une_interface_de_journal(self):
        # L'enregistreur arrive comme parametre d'une methode auxiliaire, type
        # `ISystemLogService` : la regle 4 le reconnait (W2-102 ; c'etait une limite nommee
        # avant) ; la regle 8 voit aussi la donnee sur la ligne de l'appel.
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            (self.ANCRE_REPONSE,
             self.ANCRE_REPONSE + '    Journaliser(platformLogService, "contenu: " + responseMessage.Content.ReadAsStringAsync().Result);\n'),
            ("    return r;\n  }\n",
             "    return r;\n  }\n\n"
             '  private static void Journaliser(ISystemLogService journal, string texte) { journal.Add("Mailchimp controller", texte); }\n'))

    def test_4_alias_dynamique_de_log(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            (self.ANCRE_STATUT, self.ANCRE_STATUT + '      dynamic journal = Log;\n      journal.Add("statut: " + currentStatus);\n'))


# ---- W2-102 (27/12) : les 21 sondes d'ai-01 (PR #2726, c.8070099509), rejouees. Sept facons
#      d'ecrire dans le journal sans passer par la declaration `var x = GetService<...>()`, x
#      trois charges : le contenu de la reponse, la cle lue par `App.Settings.MailchimpAPIKey`,
#      un horodatage. Mesure du 27/12 : contre le banc d'`origin/master` (63b12a2c), 10 des 21
#      survivent (le tableau d'ai-01 sur sa tete) et 30 des 33 formes X ; ici, 0 et 0.
#      ai-01 n'a pas colle le texte des sondes sur la PR (relu le 27/12 : corps, quatre
#      commentaires, aucune ligne inline) : les formes sont RECONSTRUITES de son tableau et de
#      sa phrase ; rejouee contre le banc d'`origin/master`, la reconstruction rend exactement
#      ses dix survivantes. Les onze formes X sont de web2 (receveur entre parentheses, caste,
#      `as`, modele `is`, parametre type, delegue `Log.Call()`, cle par `Log.Add`).

    CHARGES_SONDE = (
        ("contenu", '"contenu: " + response', ("regle 4", "regle 8")),
        ("cle", '"k: " + App.Settings.MailchimpAPIKey', ("regle 4", "regle 8")),
        ("horodatage", '"h: " + logTimeStamp', ("regle 4",)),
    )

    AUXILIAIRE_TYPEE = (
        "    return r;\n  }\n",
        "    return r;\n  }\n\n"
        '  private static void Journaliser(ISystemLogService journal, string texte) { journal.Add("Mailchimp controller", texte); }\n')

    def rejouer_sondes(self, formes, auxiliaire=None):
        """Chaque forme, chacune des trois charges : la sonde est tuee et par les seules regles
        attendues. `formes` : (nom, texte a inserer avant l'ancre du compte rendu, auxiliaire ?)."""
        for nom, avant, apres, avec_auxiliaire in formes:
            for charge, expression, attendues in self.CHARGES_SONDE:
                with self.subTest(forme=nom, charge=charge):
                    mutations = [(avant, apres % expression)]
                    if avec_auxiliaire:
                        mutations.append(auxiliaire or self.AUXILIAIRE_TYPEE)
                    nouveaux = self.defauts_nouveaux(*mutations)
                    self.assertTrue(nouveaux, f"la sonde SURVIT : {nom} / {charge}")
                    regles = {etiquette(d) for d in nouveaux}
                    self.assertEqual(regles, set(attendues), f"defauts nouveaux : {sorted(nouveaux)}")

    def test_21_sondes_d_ai_01(self):
        ancre = self.ANCRE_COMPTE_RENDU
        lignes_journal = '    journal.Add("Mailchimp controller", %s);\n'
        formes = [
            ("F1 x?.M()", ancre, '    platformLogService?.Add("Mailchimp controller", %s);\n' + ancre, False),
            ("F2 (x).M()", ancre, '    (platformLogService).Add("Mailchimp controller", %s);\n' + ancre, False),
            ("F3 ISystemLogService? journal", ancre,
             '    ISystemLogService? journal = platformLogService;\n' + lignes_journal + ancre, False),
            ("F4 var journal = (T)x", ancre,
             '    var journal = (ISystemLogService)platformLogService;\n' + lignes_journal + ancre, False),
            ("F5 var journal = x as T", ancre,
             '    var journal = platformLogService as ISystemLogService;\n' + lignes_journal + ancre, False),
            ("F6 ISystemLogService journal", ancre,
             '    ISystemLogService journal = platformLogService;\n' + lignes_journal + ancre, False),
            ("F7 global::...ISystemLogService journal", ancre,
             '    global::ToSic.Sxc.Services.ISystemLogService journal = platformLogService;\n' + lignes_journal + ancre, False),
        ]
        self.rejouer_sondes(formes)

    def test_11_formes_X_de_web2(self):
        ancre = self.ANCRE_COMPTE_RENDU
        lignes_journal = '    journal.Add("Mailchimp controller", %s);\n'
        formes = [
            ("X1 ((x)).Add", ancre, '    ((platformLogService)).Add("Mailchimp controller", %s);\n' + ancre, False),
            ("X2 ((T)x).Add", ancre, '    ((ISystemLogService)platformLogService).Add("Mailchimp controller", %s);\n' + ancre, False),
            ("X3 (x as T).Add", ancre, '    (platformLogService as ISystemLogService).Add("Mailchimp controller", %s);\n' + ancre, False),
            ("X4 (x)?.Add", ancre, '    (platformLogService)?.Add("Mailchimp controller", %s);\n' + ancre, False),
            ("X5 var journal = (T?)(x)", ancre,
             '    var journal = (ISystemLogService?)(platformLogService);\n' + lignes_journal + ancre, False),
            ("X6 declare puis affecte", ancre,
             '    ISystemLogService journal;\n    journal = platformLogService;\n' + lignes_journal + ancre, False),
            ("X7 parametre de methode type", ancre, '    Journaliser(platformLogService, %s);\n' + ancre, True),
            ("X8 delegue Log.Call<string>()", ancre,
             '    System.Action<string> fin = Log.Call<string>();\n    fin(%s);\n' + ancre, False),
            ("X9 motif is", ancre,
             '    if (platformLogService is ISystemLogService journal2) { journal2.Add("Mailchimp controller", %s); }\n' + ancre, False),
            ("X10 type qualifie nullable", ancre,
             '    ToSic.Sxc.Services.ISystemLogService? journal = platformLogService;\n' + lignes_journal + ancre, False),
            ("X11 Log.Add", ancre, '    Log.Add(%s);\n' + ancre, False),
        ]
        self.rejouer_sondes(formes)

    def test_8_cle_du_reglage_hors_des_lignes_autorisees(self):
        """La cle lue par son reglage, `App.Settings.MailchimpAPIKey`, est une donnee epinglee :
        une ligne nouvelle qui la lit est un defaut (W2-102)."""
        self.verifier_mutation(
            ("regle 8",),
            (self.ANCRE_TEMPS, "    var cle = App.Settings.MailchimpAPIKey;\n" + self.ANCRE_TEMPS))

    def test_4_cle_journalisee(self):
        self.verifier_mutation(
            ("regle 4", "regle 8"),
            (self.ANCRE_COMPTE_RENDU,
             '    platformLogService.Add("Mailchimp controller", "k: " + App.Settings.MailchimpAPIKey);\n' + self.ANCRE_COMPTE_RENDU))


# ---- les limites qui restent, nommees (W2-102) : chacune est epinglee par un test de survie,
#      pour qu'une limite qui tombe se voie (le test rougit) et qu'aucune ne se croie couverte.

    def test_limite_receveur_calcule(self):
        """LIMITE NOMMEE : un receveur calcule, `(x ?? x)`, n'est pas ramene a son nom. Une
        ecriture non sensible (un horodatage) SURVIT ; une donnee sensible reste vue (regle 8)."""
        self.assertEqual(self.defauts_nouveaux(
            (self.ANCRE_TEMPS,
             '    (platformLogService ?? platformLogService).Add("Mailchimp controller", "h: " + logTimeStamp);\n'
             + self.ANCRE_TEMPS)),
            set(), "le mutant devait survivre : limite nommee, a reecrire si elle tombe")
        regles = {etiquette(d) for d in self.defauts_nouveaux(
            (self.ANCRE_TEMPS,
             '    (platformLogService ?? platformLogService).Add("Mailchimp controller", "contenu: " + response);\n'
             + self.ANCRE_TEMPS))}
        self.assertEqual(regles, {"regle 8"})

    def test_limite_enregistreur_rendu_par_une_fabrique(self):
        """LIMITE NOMMEE : un enregistreur rendu par une fabrique (`var journal = Fabrique();`)
        n'est pas suivi par la regle 4. Horodatage : SURVIT ; donnee sensible : regle 8."""
        fabrique = "    ISystemLogService Fabrique() => platformLogService;\n    var journal = Fabrique();\n"
        self.assertEqual(self.defauts_nouveaux(
            (self.ANCRE_TEMPS, fabrique + '    journal.Add("Mailchimp controller", "h: " + logTimeStamp);\n'
             + self.ANCRE_TEMPS)),
            set(), "le mutant devait survivre : limite nommee, a reecrire si elle tombe")
        regles = {etiquette(d) for d in self.defauts_nouveaux(
            (self.ANCRE_TEMPS, fabrique + '    journal.Add("Mailchimp controller", "contenu: " + response);\n'
             + self.ANCRE_TEMPS))}
        self.assertEqual(regles, {"regle 8"})

    def test_limite_parametre_d_un_type_plus_large(self):
        """LIMITE NOMMEE : un enregistreur passe par un parametre `object` puis caste dans le
        corps n'est pas suivi par la regle 4. Horodatage : SURVIT ; donnee sensible : regle 8,
        sur la ligne de l'appel."""
        auxiliaire = (
            "    return r;\n  }\n",
            "    return r;\n  }\n\n"
            '  private static void JournaliserObject(object journal, string texte) { ((ISystemLogService)journal).Add("Mailchimp controller", texte); }\n')
        self.assertEqual(self.defauts_nouveaux(
            auxiliaire,
            (self.ANCRE_TEMPS, '    JournaliserObject(platformLogService, "h: " + logTimeStamp);\n' + self.ANCRE_TEMPS)),
            set(), "le mutant devait survivre : limite nommee, a reecrire si elle tombe")
        regles = {etiquette(d) for d in self.defauts_nouveaux(
            auxiliaire,
            (self.ANCRE_TEMPS, '    JournaliserObject(platformLogService, "contenu: " + response);\n' + self.ANCRE_TEMPS))}
        self.assertEqual(regles, {"regle 8"})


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
