#!/usr/bin/env python3
"""Copie d'exécution du registre du site : celle que les outils de pose lisent.

    python -I tools/458-derive-run-registry.py <registre.csv> <copie.csv>

Le registre officiel (``docs/dnn-localization/eav-content.csv``) n'est jamais modifié. La copie
porte les mêmes rangées, dans le même ordre ; seules les fins de rangée changent (CRLF).

L'outil s'arrête, sans rien écrire, si le registre ne peut pas être posé tel quel :

  - marque d'ordre des octets en tête, ou relecture différente de ce qui vient d'être écrit ;
  - une cellule vise une pré-version (``-review``), dans n'importe quelle colonne ;
  - une des huit cartes de la page Téléchargements manque, n'a pas ses huit liens, ou l'un d'eux
    n'est pas EXACTEMENT le fichier de sa langue sur la dernière release publiée.

Pourquoi « la dernière release publiée ». GitHub sert ``releases/latest/download/<nom>`` depuis
la release marquée « latest ». Une version corrective arrive donc aux visiteurs sans nouvelle
pose sur le site, à deux conditions que porte #135 : elle garde les mêmes noms de fichiers, et
une release partielle est publiée sans cette marque.

Jusqu'à P24-101 (#135), le registre portait les liens de la pré-version : l'outil retirait 3
rangées de la copie et épinglait l'empreinte du registre. Il n'a plus rien à retirer, et c'est
l'outil de pose qui épingle le registre qu'il pose. L'historique des empreintes est dans git :
``git log --follow -p -- tools/458-derive-run-registry.py``.
"""
import csv
import hashlib
import io
import sys

LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
BASE = "https://github.com/ArgumentumGames/Argumentum/releases/latest/download/"
# Les huit cartes de la page Téléchargements. Les noms sont ceux que GitHub publie : il écrit
# un point à la place de l'esperluette de « Print&Play ».
CARTES = {
    "CA1C2089-710E-4F85-8C6B-EDE5BDE53253": "Argumentum_Cards_PNG_{}.zip",
    "D19EAD6C-D6AB-46F3-ADB4-EC6FA0AFA360": "Argumentum_Cards_PNG_light_{}.zip",
    "C0CAF546-D178-4E1C-BA6E-33E8AA692516": "Argumentum_MindMaps_{}.zip",
    "C50AC298-0283-46F8-A86D-72E5115F7BF5": "Argumentum_Fallacies_Web_A0_{}.pdf",
    "AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F": "Argumentum_TarotCards_Print.Play_A4_{}.pdf",
    "6A24AE92-8177-44EF-841B-6A7C41937597": "Argumentum_TarotCards_Print.Play_Light_A4_{}.pdf",
    "494AB453-EC8B-4372-A6F7-A4A13A142153": "Argumentum_PokerCards_Print.Play_A4_{}.pdf",
    "8BF57CB5-4AC3-4E21-902C-32700B3C66BC": "Argumentum_PokerCards_Print.Play_Light_A4_{}.pdf",
}


def lire(brut: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(brut.decode("utf-8"), newline="")))


def ecrire(rangees: list[list[str]]) -> bytes:
    tampon = io.StringIO(newline="")
    csv.writer(tampon, lineterminator="\r\n").writerows(rangees)
    return tampon.getvalue().encode("utf-8")


def ecarts(rangees: list[list[str]]) -> list[str]:
    """Ce qui empêche de poser ce registre. Vide : il peut l'être."""
    tete, corps = rangees[0], rangees[1:]
    cle = tete.index("key")
    out = [f"pré-version : {r[cle]} [{tete[i]}]"
           for r in corps for i, cellule in enumerate(r) if "-review" in cellule]
    par_cle = {r[cle]: r for r in corps}
    if len(par_cle) != len(corps):
        out.append("deux rangées portent la même clé")
    for guid, nom in CARTES.items():
        r = par_cle.get(guid + "|Link")
        if r is None:
            out.append(f"lien absent : {guid}|Link")
            continue
        for langue in LANGS:
            voulu = BASE + nom.format(langue)
            if r[tete.index(langue)] != voulu:
                out.append(f"lien inattendu : {guid}|Link [{langue}] : "
                           f"{r[tete.index(langue)]!r}, attendu {voulu!r}")
    return out


def main(source: str, copie: str) -> int:
    with open(source, "rb") as f:
        brut = f.read()
    print("input sha256[:16]", hashlib.sha256(brut).hexdigest()[:16], "bytes", len(brut))
    if brut.startswith(b"\xef\xbb\xbf"):
        print("STOP: marque d'ordre des octets en tête du registre", file=sys.stderr)
        return 1
    rangees = lire(brut)
    refus = ecarts(rangees)
    sortie = ecrire(rangees)
    if lire(sortie) != rangees:
        refus.append("la copie relue diffère du registre")
    if refus:
        for e in refus:
            print("STOP:", e, file=sys.stderr)
        return 1
    with open(copie, "wb") as f:
        f.write(sortie)
    print("kept rows", len(rangees) - 1, "| output sha256", hashlib.sha256(sortie).hexdigest(),
          "bytes", len(sortie))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
