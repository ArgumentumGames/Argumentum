#!/usr/bin/env python3
"""Espaces insecables devant les signes doubles, en francais (#134, P24-150).

Methode de #2702 (P24-149, `016abbbf`) : en francais, l'espace ordinaire qui
precede un signe double (`?`, `!`, `:`, `;`, le guillemet fermant) et l'espace
ordinaire qui suit un guillemet ouvrant deviennent U+00A0. L'espace change,
aucun mot ne bouge.

    python -I tools/134-p24-150-espaces-insecables.py scan  --file <csv> [--column c ...] [--pk c]
    python -I tools/134-p24-150-espaces-insecables.py apply --file <csv> --column c [--column c ...] [--pk c] [--dry-run]
    python -I tools/134-p24-150-espaces-insecables.py check --file <csv> --column c [--column c ...] [--pk c]
    python -I tools/134-p24-150-espaces-insecables.py prove --before <fichier|ref:chemin> --after <fichier> [--repo d] [--pk c] [--column c ...]

QUATRE COMMANDES.

* `scan` - releve, par colonne : les cellules porteuses, les espaces ordinaires
  a convertir (avant un signe double, apres un guillemet ouvrant), par signe,
  les U+00A0 deja presents et les U+00A0 mal places. C'est le releve de
  l'ordre P24-150, re-mesure.

* `apply` - convertit. L'ecriture est byte-safe : le fichier est decode en
  UTF-8, les caracteres vises sont remplaces dans le texte, et le texte est
  re-encode ; l'octet resultat est donc identique a l'octet lu partout ailleurs
  (BOM compris, fins de ligne comprises). Le journal nomme, par pk et par
  colonne, le nombre d'espaces convertis. Sans `--column`, `apply` refuse.

* `check` - controle permanent : il doit etre VERT sur un CSV deja corrige. Il
  nomme (1) une espace ordinaire devant un signe double, (2) une espace
  ordinaire apres un guillemet ouvrant, (3) un U+00A0 qui n'est ni devant un
  signe double ni apres un guillemet ouvrant. Le troisieme point est ce qui
  distingue une correction typographique d'une edition du texte.

* `prove` - preuve "l'espace change, aucun mot ne bouge" : aligne deux
  versions d'un meme fichier et exige que la SEULE difference soit
  U+0020 -> U+00A0, que chaque substitution tombe dans une cellule de donnees
  (d'une des colonnes visees si `--column` est donne), devant un signe double
  ou apres un guillemet ouvrant, et que le BOM, les fins de ligne, l'en-tete
  et le nombre de lignes soient inchanges.

LECTURE DE REFERENCE. L'outil tient la position de chaque cellule par son
propre automate ; avant toute mesure, il relit chaque cellule avec le lecteur
`csv` de la bibliotheque standard. Une seule cellule lue autrement : REFUS
(code 2), rien n'est mesure ni ecrit.

CONDITION D'EXECUTION : bibliotheque standard seule, hors ligne, aucun
artefact. Les mutants de l'outil sont joues par
`tools/test_134-p24-150-espaces-insecables.py`, qui mute une COPIE du fichier.

Codes de sortie : 0 (conforme), 1 (au moins un ecart nomme), 2 (usage refuse :
fichier illisible, colonne absente de l'en-tete, lecture differente de la
reference, entree invalide).

Fiche : docs/quality/134-p24-150-espaces-insecables-2026-12-24.md
"""
import argparse
import csv
import io
import os
import subprocess
import sys

SIGNES = "?!:;\u00bb"       # signes doubles : l'espace qui les precede est insecable
NBSP = "\u00a0"
ESPACE = " "
GUILL = "\u00ab"           # guillemet ouvrant : l'espace qui le suit est insecable
NOM_SIGNE = {"?": "?", "!": "!", ":": ":", ";": ";", "\u00bb": ">>"}

OK, ECART, REFUS = 0, 1, 2


class Refus(Exception):
    """Refus nomme : l'outil ne mesure rien et le dit."""


def fins_de_ligne(texte):
    """(CRLF, LF nus, CR nus)."""
    crlf = texte.count("\r\n")
    return crlf, texte.count("\n") - crlf, texte.count("\r") - crlf


class FichierCsv:
    """Un CSV lu en conservant la position de chaque cellule dans le texte.

    Le texte decode est la verite : re-encode, il redonne les octets lus (BOM
    retire puis remis, fins de ligne comprises). Une substitution faite dans le
    texte ne touche donc que les caracteres vises.
    """

    def __init__(self, chemin, data=None):
        self.chemin = chemin
        if data is None:
            with open(chemin, "rb") as f:
                data = f.read()
        self.octets = data
        self.bom = data[:3] == b"\xef\xbb\xbf"
        self.texte = data.decode("utf-8-sig")
        self.rangees = self._analyser(self.texte)
        self._verifier_lecture()

    @staticmethod
    def _analyser(texte):
        """Automate RFC 4180. Rend une liste de rangees ; chaque rangee est une
        liste de couples (debut, fin) : le span de la valeur dans le texte."""
        n = len(texte)
        rangees = []
        champs = []
        debut_ligne = 0
        i = 0
        while i < n:
            if texte[i] == '"':
                debut = i + 1
                i += 1
                while i < n:
                    if texte[i] == '"':
                        if i + 1 < n and texte[i + 1] == '"':
                            i += 2
                            continue
                        break
                    i += 1
                champs.append((debut, i))      # i = guillemet fermant (ou fin d'un texte tronque)
                i += 1
                while i < n and texte[i] not in ",\r\n":
                    i += 1                      # residu hors guillemets : jamais dans la valeur
            else:
                debut = i
                while i < n and texte[i] not in ",\r\n":
                    i += 1
                champs.append((debut, i))
            if i < n and texte[i] == ",":
                i += 1
                if i == n:
                    champs.append((n, n))      # le texte s'arrete sur la virgule : un champ vide ferme la rangee
                continue
            if i > debut_ligne:
                rangees.append(champs)         # une ligne sans aucun caractere n'est pas une rangee
            champs = []
            if i < n and texte[i] == "\r":
                i += 2 if i + 1 < n and texte[i + 1] == "\n" else 1
            elif i < n:
                i += 1
            debut_ligne = i
        if champs:
            rangees.append(champs)             # le texte s'arrete apres une virgule : la rangee est la
        return rangees

    def _verifier_lecture(self):
        """Chaque cellule doit etre lue comme par `csv`, le lecteur de reference.

        Un ecart, quel qu'il soit, est un REFUS : l'outil ne mesure pas un
        fichier qu'il ne relit pas exactement."""
        reference = csv.reader(io.StringIO(self.texte, newline=""))

        def rangee_suivante():
            while True:
                rang = next(reference, None)
                if rang is None or rang:
                    return rang               # une ligne vide n'est pas une rangee (le lecteur la rend [])

        for k, champs in enumerate(self.rangees):
            rang = rangee_suivante()
            if rang is None or len(rang) != len(champs):
                raise Refus("lecture differente de la reference (%s) : rangee %d, %d champ(s) lu(s), %d chez la reference"
                            % (self.chemin, k + 1, len(champs), len(rang or [])))
            for j, (d, fin) in enumerate(champs):
                brut = self.texte[d:fin]
                if d and self.texte[d - 1] == '"' and self.texte[fin:fin + 1] == '"':
                    brut = brut.replace('""', '"')
                if brut != rang[j]:
                    raise Refus("lecture differente de la reference (%s) : rangee %d, colonne %d"
                                % (self.chemin, k + 1, j + 1))
        if rangee_suivante() is not None:
            raise Refus("lecture differente de la reference (%s) : une rangee de plus chez la reference" % self.chemin)

    @property
    def en_tete(self):
        if not self.rangees:
            raise Refus("fichier vide ou sans ligne d'en-tete : %s" % self.chemin)
        return [self.valeur(self.rangees[0], j) for j in range(len(self.rangees[0]))]

    def valeur(self, champs, j):
        d, f = champs[j]
        return self.texte[d:f]

    def donnees(self, cle_pk):
        """Rend [(pk, index_rangee, champs)] pour les rangees de donnees."""
        entete = self.en_tete
        if cle_pk not in entete:
            raise Refus("colonne '%s' absente de l'en-tete de %s" % (cle_pk, self.chemin))
        jpk = entete.index(cle_pk)
        out = []
        for i, champs in enumerate(self.rangees[1:], start=1):
            if jpk < len(champs):
                out.append((self.valeur(champs, jpk), i, champs))
        return out


def occurrences_avant(cellule):
    """(index, signe) des espaces ordinaires precedant un signe double."""
    return [(k, cellule[k + 1]) for k in range(len(cellule) - 1)
            if cellule[k] == ESPACE and cellule[k + 1] in SIGNES]


def occurrences_apres(cellule):
    """(index de l'ESPACE, guillemet) des espaces ordinaires suivant un guillemet ouvrant."""
    return [(k + 1, GUILL) for k in range(len(cellule) - 1)
            if cellule[k] == GUILL and cellule[k + 1] == ESPACE]


def nbsp_mal_places(cellule):
    """(index, avant, apres) des U+00A0 qui ne sont ni devant un signe double ni apres un guillemet ouvrant."""
    out = []
    for k, c in enumerate(cellule):
        if c != NBSP:
            continue
        avant = cellule[k - 1] if k else ""
        apres = cellule[k + 1] if k + 1 < len(cellule) else ""
        if apres in SIGNES or avant == GUILL:
            continue
        out.append((k, avant, apres))
    return out


def marques_a_convertir(cellule):
    """[(position, marque)] - les positions des espaces ordinaires a convertir.

    Liste vide si rien a faire. Le texte converti n'est PAS calcule ici : les
    substitutions se font dans le texte du fichier, une par une, a la position
    mesuree (une substitution remplace un caractere par un caractere, aucune
    position ne bouge).
    """
    marques = {}
    for k, s in occurrences_avant(cellule):
        marques[k] = s
    for k, s in occurrences_apres(cellule):
        marques[k] = s
    return sorted(marques.items())


def lire_source(source, repo=None):
    """Un chemin de fichier, ou 'ref:chemin' pour une revision git."""
    if os.path.exists(source):
        with open(source, "rb") as f:
            return f.read()
    if ":" in source:
        ref, _, chemin = source.partition(":")
        cmd = ["git", "show", "%s:%s" % (ref, chemin)]
        if repo:
            cmd = ["git", "-C", repo] + cmd[1:]
        proc = subprocess.run(cmd, capture_output=True)
        if proc.returncode != 0:
            raise Refus("git show %s a echoue : %s" % (source, proc.stderr.decode("utf-8", "replace")[:200]))
        return proc.stdout
    raise Refus("fichier introuvable : %s" % source)


def verifier_colonnes(fichier, colonnes):
    entete = fichier.en_tete
    if len(set(entete)) != len(entete):
        raise Refus("en-tete a colonnes homonymes, colonne non designable : %s" % fichier.chemin)
    if len(set(colonnes)) != len(colonnes):
        raise Refus("colonne nommee deux fois : %s" % ", ".join(c for c in colonnes if colonnes.count(c) > 1))
    inconnues = [c for c in colonnes if c not in entete]
    if inconnues:
        raise Refus("colonne(s) absente(s) de l'en-tete de %s : %s" % (fichier.chemin, ", ".join(inconnues)))
    return entete


def cle_pk(fichier, entete, demandee):
    if demandee:
        if demandee not in entete:
            raise Refus("colonne de cle '%s' absente de l'en-tete de %s" % (demandee, fichier.chemin))
        return demandee
    return entete[0]


# --------------------------------------------------------------------------- scan

def cmd_scan(args, out):
    f = FichierCsv(args.file)
    entete = f.en_tete
    colonnes = args.column or [c for c in entete if c.endswith("_fr") or c == "Text"]
    verifier_colonnes(f, colonnes)
    pk = cle_pk(f, entete, args.pk)
    out.append("SCAN %s" % args.file)
    out.append("  lignes=%d colonnes=%d BOM=%s" % (len(f.rangees) - 1, len(entete), f.bom))
    total = 0
    for c in colonnes:
        j = entete.index(c)
        cellules = avant = apres = deja = mal = 0
        signes = {}
        for _pk, _i, champs in f.donnees(pk):
            if j >= len(champs):
                continue
            v = f.valeur(champs, j)
            a = occurrences_avant(v)
            b = occurrences_apres(v)
            if a or b:
                cellules += 1
            avant += len(a)
            apres += len(b)
            for _k, s in a:
                signes[s] = signes.get(s, 0) + 1
            deja += v.count(NBSP)
            mal += len(nbsp_mal_places(v))
        total += avant + apres
        out.append("  %-22s cellules=%4d avant=%4d apres=%3d U+00A0_deja=%4d U+00A0_mal_place=%d%s"
                   % (c, cellules, avant, apres, deja, mal,
                      "".join(" %s=%d" % (NOM_SIGNE[s], signes[s]) for s in SIGNES if signes.get(s))))
    out.append("  TOTAL a convertir : %d" % total)
    return OK


# --------------------------------------------------------------------------- apply

def cmd_apply(args, out):
    if not args.column:
        raise Refus("apply exige --column : rien n'est converti sans colonne nommee")
    f = FichierCsv(args.file)
    entete = verifier_colonnes(f, args.column)
    pk = cle_pk(f, entete, args.pk)
    insertions = []
    rapport = []
    for c in args.column:
        j = entete.index(c)
        for pk_v, _i, champs in f.donnees(pk):
            if j >= len(champs):
                continue
            d, fin = champs[j]
            marques = marques_a_convertir(f.texte[d:fin])
            if not marques:
                continue
            for k, _s in marques:
                insertions.append((d + k, c, pk_v))
            rapport.append((pk_v, c, len(marques)))
    # Une substitution remplace un caractere par un caractere : les positions ne
    # bougent pas, l'ordre d'application est indifferent.
    nouveau = f.texte
    for pos, _c, _pk in insertions:
        if nouveau[pos] != ESPACE:
            raise Refus("position %d : l'espace attendu a disparu (calcul incoherent)" % pos)
        nouveau = nouveau[:pos] + NBSP + nouveau[pos + 1:]
    octets = nouveau.encode("utf-8")
    if f.bom:
        octets = b"\xef\xbb\xbf" + octets
    out.append("APPLY %s%s" % (args.file, " (DRY-RUN)" if args.dry_run else ""))
    for pk_v, c, n in rapport:
        out.append("  %-14s %-12s %d espace(s) converti(s)" % (pk_v, c, n))
    out.append("  TOTAL : %d espace(s) converti(s) ; %d octet(s) -> %d octet(s)"
               % (len(insertions), len(f.octets), len(octets)))
    if args.dry_run:
        out.append("  DRY-RUN : rien n'est ecrit")
        return OK
    if not insertions:
        out.append("  RIEN A ECRIRE")
        return OK
    with open(args.file, "wb") as fh:
        fh.write(octets)
    if FichierCsv(args.file).octets != octets:
        raise Refus("le fichier relu n'est pas ce qui a ete ecrit : %s" % args.file)
    out.append("  ECRIT ET RELU : %s" % args.file)
    return OK


# --------------------------------------------------------------------------- check

def cmd_check(args, out):
    if not args.column:
        raise Refus("check exige --column : sans colonne nommee, un fichier vide de la colonne serait vert")
    f = FichierCsv(args.file)
    entete = verifier_colonnes(f, args.column)
    pk = cle_pk(f, entete, args.pk)
    ecarts = []
    for c in args.column:
        j = entete.index(c)
        for pk_v, _i, champs in f.donnees(pk):
            if j >= len(champs):
                continue
            v = f.valeur(champs, j)
            for k, s in occurrences_avant(v):
                ecarts.append((pk_v, c, k, "espace ordinaire devant le signe %s" % NOM_SIGNE[s]))
            for k, _s in occurrences_apres(v):
                ecarts.append((pk_v, c, k, "espace ordinaire apres le guillemet ouvrant"))
            for k, avant, apres in nbsp_mal_places(v):
                ecarts.append((pk_v, c, k, "U+00A0 mal place (entre '%s' et '%s')" % (avant, apres)))
    out.append("CHECK %s" % args.file)
    if not ecarts:
        out.append("  CONFORME : aucune espace ordinaire devant un signe double ni apres un guillemet ouvrant, aucun U+00A0 mal place")
        return OK
    for pk_v, c, k, pourquoi in ecarts[:200]:
        out.append("  ECART %s / %s / position %d : %s" % (pk_v, c, k, pourquoi))
    out.append("  %d ecart(s)" % len(ecarts))
    return ECART


# --------------------------------------------------------------------------- prove

def cmd_prove(args, out):
    avant_octets = lire_source(args.before, args.repo)
    apres_octets = lire_source(args.after, args.repo)
    avant = FichierCsv(args.before, data=avant_octets)
    apres = FichierCsv(args.after, data=apres_octets)
    out.append("PROVE %s -> %s" % (args.before, args.after))

    def divergence(message):
        out.append("  DIVERGENCE : %s" % message)
        return ECART

    # 1. le texte : la seule difference admise est U+0020 -> U+00A0
    a, b = avant.texte, apres.texte
    i = j = n_subst = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            i += 1
            j += 1
            continue
        if a[i] == ESPACE and b[j] == NBSP:
            n_subst += 1
            i += 1
            j += 1
            continue
        return divergence("position %d de l'ancien : %r contre %r"
                          % (i, a[max(0, i - 12):i + 12], b[max(0, j - 12):j + 12]))
    if i < len(a) or j < len(b):
        return divergence("l'ancien a %d caractere(s) de plus, le nouveau %d" % (len(a) - i, len(b) - j))

    # 2. le BOM : le texte decode ne le porte pas, l'alignement ne le voit donc pas
    if avant.bom != apres.bom:
        return divergence("le BOM a change (%s -> %s)" % (avant.bom, apres.bom))

    # 3. chaque substitution : dans une cellule de donnees (d'une colonne visee
    #    si --column est donne), devant un signe double ou apres un guillemet ouvrant.
    #    L'alignement du texte a deja impose des cellules a la meme place : les
    #    fins de ligne, le nombre de lignes et les spans n'ont pas bouge.
    entete = verifier_colonnes(avant, args.column)
    pk = cle_pk(avant, entete, args.pk)
    detail = {}
    # Les memes spans delimitent les memes cellules dans les deux versions : le
    # texte a ete aligne caractere par caractere, seule l'espace a change.
    for pk_v, _ia, ch_a in avant.donnees(pk):
        for j2 in range(len(ch_a)):
            d, fin = ch_a[j2]
            va, vb = a[d:fin], b[d:fin]
            if va == vb:
                continue
            nom = entete[j2] if j2 < len(entete) else "colonne %d" % (j2 + 1)
            if args.column and nom not in args.column:
                return divergence("%s / %s : une espace change hors des colonnes visees" % (pk_v, nom))
            for k, (x, y) in enumerate(zip(va, vb)):
                if x == y:
                    continue
                if x != ESPACE or y != NBSP:
                    return divergence("%s / %s position %d : %r contre %r" % (pk_v, nom, k, x, y))
                suivant = va[k + 1] if k + 1 < len(va) else ""
                precedent = va[k - 1] if k else ""
                if suivant not in SIGNES and precedent != GUILL:
                    return divergence("%s / %s position %d : l'espace ne precede aucun signe double et ne suit aucun guillemet ouvrant"
                                      % (pk_v, nom, k))
                detail[(pk_v, nom)] = detail.get((pk_v, nom), 0) + 1
    if sum(detail.values()) != n_subst:
        return divergence("%d substitution(s) dans le texte, %d dans les cellules de donnees : l'en-tete ou une ligne sans cle a change"
                          % (n_subst, sum(detail.values())))

    out.append("  %d substitution(s) U+0020 -> U+00A0 dans %d cellule(s) ; aucun autre caractere ne differe"
               % (n_subst, len(detail)))
    out.append("  BOM inchange (%s) ; fins de ligne CRLF, LF nus, CR nus : %s ; lignes %d"
               % (apres.bom, fins_de_ligne(b), len(avant.rangees)))
    for (pk_v, nom), n in sorted(detail.items()):
        out.append("  %-14s %-22s %d espace(s)" % (pk_v, nom, n))
    return OK


# --------------------------------------------------------------------------- main

def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="P24-150 : espaces insecables devant les signes doubles")
    sous = p.add_subparsers(dest="commande", required=True)
    for nom in ("scan", "apply", "check"):
        s = sous.add_parser(nom)
        s.add_argument("--file", required=True)
        s.add_argument("--column", action="append", default=[])
        s.add_argument("--pk", default="")
        if nom == "apply":
            s.add_argument("--dry-run", action="store_true")
    s = sous.add_parser("prove")
    s.add_argument("--before", required=True)
    s.add_argument("--after", required=True)
    s.add_argument("--repo", default="")
    s.add_argument("--pk", default="")
    s.add_argument("--column", action="append", default=[])

    args = p.parse_args(argv)
    out = []
    try:
        if args.commande == "scan":
            rc = cmd_scan(args, out)
        elif args.commande == "apply":
            rc = cmd_apply(args, out)
        elif args.commande == "check":
            rc = cmd_check(args, out)
        else:
            rc = cmd_prove(args, out)
    except Refus as r:
        out.append("REFUS : %s" % r)
        rc = REFUS
    except Exception as e:                  # noqa: BLE001 - tout plantage est nomme, jamais un silence
        out.append("ERREUR : %s: %s" % (type(e).__name__, e))
        rc = REFUS
    for ligne in out:
        print(ligne)
    return rc


if __name__ == "__main__":
    sys.exit(main())
