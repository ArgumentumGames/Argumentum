#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Garde P24-192 (#2471) — le contrat entre les articles du dépôt et la colonne `fr` du
registre, et l'épingle par cellule des cellules traduites que rien ne nommait.

Deux règles, deux sorties, un fichier de sortie lisible :

  Règle 1 — le CONTRAT. Pour chacun des neuf articles de `docs/publication/articles/`, le
  texte du dépôt (`<n>-<slug>.fr.md`) doit être celui que le registre sert dans la colonne
  `fr` : le titre `# …` = la cellule `Title`, le premier paragraphe = la cellule `Teaser`,
  le reste (légende comprise) = la cellule `Content`. La comparaison se fait en jetons de
  texte visible, les deux markup (markdown d'un côté, HTML de l'autre) étant réduit à ce
  qu'un lecteur voit : le balisage disparaît, et la ponctuation de bord d'un jeton aussi.
  Les adresses des liens sont comparées à part, champ par champ et dans l'ordre : le
  texte d'un lien peut rester le même quand son adresse change. Une dérive ici veut dire :
  l'article du dépôt a été retouché et la colonne `fr` du registre ne l'a pas été — le
  site sert alors un texte que le dépôt ne porte plus. Le dépôt porte le nombre d'articles
  attendu : un article retiré du dépôt est un écart, pas un silence.

  Règle 2 — l'ÉPINGLE par cellule. Les cellules traduites (les sept langues autres que
  `fr`) des ENTITÉS `News` de l'application 52 — quatorze entités, dont les neuf
  articles — ne sont nommées nulle part : le contrat du registre les couvre d'un seul
  digest (`DIGEST_OTHER` de `tools/2495-six-pages-fr-check.py`), où une dérive serait
  absorbée à la première ré-épingle. Ici, chaque cellule porte son empreinte, et l'écart
  nomme la cellule fautive. Les cellules du registre et les épingles se répondent dans
  les deux sens : une cellule du registre sans épingle est nommée (une entité `News`
  neuve n'entrerait pas sans bruit), une épingle sans cellule est nommée aussi.

Sorties :
  0  VERT  — `garde des articles et du registre : VERT (… …)`
  1  ROUGE — `garde des articles et du registre : ROUGE (N écart(s))`, un écart par ligne
  2  instrument sans verdict (saisie absente, fichier illisible)

Options :
  --self-test          auto-test sur données synthétiques (25 contrôles)
  --registry <fichier> registre à lire (défaut : `docs/dnn-localization/eav-content.csv`)
  --articles <dossier> dossier des articles (défaut : `docs/publication/articles`)
  --repertoire <dossier>  racine du dépôt (défaut : la racine de ce fichier)

Aucune écriture, aucun appel réseau, bibliothèque standard seule.
"""

import csv
import hashlib
import html
import io
import os
import pathlib
import re
import sys
import tempfile
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent

REGISTRY = ROOT / "docs" / "dnn-localization" / "eav-content.csv"
ARTICLES = ROOT / "docs" / "publication" / "articles"

HEADER = ["key", "app_id", "content_type", "entity_guid", "field", "field_type",
          "value_kind", "fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
LANGS = ("en", "ru", "pt", "es", "ar", "fa", "zh")
NEWS_APP = "52"
NEWS_TYPE = "News"
FIELDS = ("Title", "Teaser", "Content")
# Le nombre d'articles que le dépôt porte : un article retiré du dépôt est un écart, pas un
# silence (mesuré sur `master` `cfc40143` le 31/12 : neuf articles, `docs/publication/articles/`).
ARTICLES_ATTENDUS = 9

# L'épingle par cellule : les cellules traduites des neuf articles, une empreinte chacune.
# Ces cellules vivaient toutes dans le digest global `DIGEST_OTHER` du contrat du registre,
# où une dérive aurait été absorbée à la première ré-épingle : une ré-épingle globale ne
# dit pas QUELLE cellule a bougé. Ici, l'écart nomme la cellule.
#
# Grain P24-192 (#2471, 2026-12-31) : première épingle, prise sur `master` `cfc40143`.
# La cellule `8EC968E1…|Content` en `zh` est épinglée à sa nouvelle valeur : le titre de
# l'article 8 y passe entre 《 》 (titres d'œuvres) et non entre “ ” (noms de cartes et
# de rubriques) — décision d'ai-01 du 29/12 (c. de #2471).
PINNED = {
    "15939744-22B3-4D23-8995-E61F9405269F|Content": {
        "en": "f24c7b7a58dcabaf",
        "ru": "5e8d99dd911da016",
        "pt": "70ec02c3e7b76d6a",
        "es": "ea53a7ee6699f1d2",
        "ar": "8f786ed796b3fd2d",
        "fa": "40b18169dc975318",
        "zh": "549afaece3d1bd41",
    },
    "15939744-22B3-4D23-8995-E61F9405269F|Teaser": {
        "en": "16c262c55f20bcee",
        "ru": "82efadd93a9d1867",
        "pt": "526fa4515df563fc",
        "es": "cacd4ef59c0353c2",
        "ar": "6ca141fa4c3ff7ef",
        "fa": "066425e8668384ee",
        "zh": "9aeaa7fffb5a3a4c",
    },
    "15939744-22B3-4D23-8995-E61F9405269F|Title": {
        "en": "d929e307dba8c398",
        "ru": "409673551d2bfe6a",
        "pt": "648a1d632dd2b605",
        "es": "ab533f4c85a21a88",
        "ar": "353842be5b48578c",
        "fa": "851429fe01c46cfd",
        "zh": "dfdba0bbcb11c04b",
    },
    "28DEB2E1-DD95-4115-9D3E-D62EE2508F9C|Content": {
        "en": "37d5957be8b02cff",
        "ru": "1953ba97b5e561f4",
        "pt": "f2cad2234cd9426f",
        "es": "ca1260f25df466ba",
        "ar": "5cddf94cfc6a1380",
        "fa": "7538891a9486b8f4",
        "zh": "7f665893d90ad6ec",
    },
    "28DEB2E1-DD95-4115-9D3E-D62EE2508F9C|Teaser": {
        "en": "b35867d1c9f97c4a",
        "ru": "ac228047e671922a",
        "pt": "c25e25bed917b754",
        "es": "d81bd5249aeb99cb",
        "ar": "c94d96eb2a08ef15",
        "fa": "639f993fb805ac09",
        "zh": "4303fc53944512d2",
    },
    "28DEB2E1-DD95-4115-9D3E-D62EE2508F9C|Title": {
        "en": "56ea22fd7422341f",
        "ru": "b931464b24682f46",
        "pt": "d5eaec7a3d6db0ad",
        "es": "cc6a83cb57d35ef0",
        "ar": "3bbf418a40175837",
        "fa": "2207e6315ee94242",
        "zh": "0d71fa60269d406b",
    },
    "2E10F534-92EC-41FD-A9BE-767FD992DB78|Content": {
        "en": "e0fe507f2be8b2ad",
        "ru": "16f3691a584d863f",
        "pt": "4ad407ff09db48e3",
        "es": "a762161cafa6434e",
        "ar": "2991f82a73d32ebd",
        "fa": "c167aad68d0e704c",
        "zh": "9e4780ff90ac9d6d",
    },
    "2E10F534-92EC-41FD-A9BE-767FD992DB78|Teaser": {
        "en": "7fdeb37826dc0f00",
        "ru": "6b72635b1a2b02f9",
        "pt": "04761df6363f49e4",
        "es": "06c989a864c65de9",
        "ar": "62aa1ca43b097dd6",
        "fa": "4e4bccd2d8ab0b93",
        "zh": "2314b3118d75757c",
    },
    "2E10F534-92EC-41FD-A9BE-767FD992DB78|Title": {
        "en": "ca6813e8ccaf303c",
        "ru": "41dd7823f0254c0e",
        "pt": "bf7a485e265609e5",
        "es": "4fb4963f1962d1fd",
        "ar": "f18b75093c5adc99",
        "fa": "223426649e09c534",
        "zh": "cf04519f4e09e77e",
    },
    "39355C1D-4E9E-47F3-822E-92B1B9880770|Content": {
        "en": "a52b948af65743a2",
        "ru": "369c620c9d9468ca",
        "pt": "ee363bda969da17a",
        "es": "4b616f0cf9c22a4a",
        "ar": "1b1b192e91006b58",
        "fa": "3e527f40ccb36759",
        "zh": "b074c38c72bd569f",
    },
    "39355C1D-4E9E-47F3-822E-92B1B9880770|Teaser": {
        "en": "b98ee81fdb20811a",
        "ru": "b38c0cac0a28b17f",
        "pt": "6b5527b33418b40d",
        "es": "d65fe3665b52c26e",
        "ar": "83cbc179e6916f1e",
        "fa": "c7e1bd4eb275977c",
        "zh": "0447c55eadfd9f1f",
    },
    "39355C1D-4E9E-47F3-822E-92B1B9880770|Title": {
        "en": "d466f8c24e41e6bb",
        "ru": "c5b9d43841e5ba7d",
        "pt": "b021d9a8c2262737",
        "es": "dafd0ccef4a2e43d",
        "ar": "6fcca6201bf9d035",
        "fa": "ca002cd4ec5039bf",
        "zh": "8d096ed749eaadda",
    },
    "3F913BF3-F0F7-47F7-AB49-6256F76AA55E|Content": {
        "en": "998f58fc0c840cf6",
        "ru": "de6f216e84f4885c",
        "pt": "8820fe3c8318a652",
        "es": "cc447397bddd8043",
        "ar": "abd1ca1dd6313e2a",
        "fa": "213873288336b64f",
        "zh": "af84f2bf9555e9cf",
    },
    "3F913BF3-F0F7-47F7-AB49-6256F76AA55E|Teaser": {
        "en": "cd725bfa23960905",
        "ru": "d4c070b52bc252e7",
        "pt": "02172a8a1755abc1",
        "es": "cc13df29db7850ed",
        "ar": "00e08756bd79de20",
        "fa": "c533c0138b34f6a2",
        "zh": "a5d6174f500037e4",
    },
    "3F913BF3-F0F7-47F7-AB49-6256F76AA55E|Title": {
        "en": "eebbabba7ad6e74e",
        "ru": "be0a24ecaabbc23b",
        "pt": "76fc52a086b63195",
        "es": "abd36a35fd165ab2",
        "ar": "7c6a57ffafe58f37",
        "fa": "e1ae4df00c0df06c",
        "zh": "82b0ee78b4122b81",
    },
    "8241F383-3DEC-46E1-AA03-D5D1921F649E|Content": {
        "en": "6ea7aee16a70660e",
        "ru": "d3e98977c095e916",
        "pt": "26c3d53af2e15c15",
        "es": "c1a08013fbadfe1e",
        "ar": "ac43db26635c0600",
        "fa": "7d8bc6d5251f979a",
        "zh": "522979107c4373e8",
    },
    "8241F383-3DEC-46E1-AA03-D5D1921F649E|Teaser": {
        "en": "d3a521c6dc4a9aa3",
        "ru": "673ca310fdf8d1e8",
        "pt": "b2f96c4254650a63",
        "es": "e080c4c382d60e3d",
        "ar": "9bcedaa018c56af5",
        "fa": "6f23bd122f189a43",
        "zh": "ddfb38da175e6af1",
    },
    "8241F383-3DEC-46E1-AA03-D5D1921F649E|Title": {
        "en": "258608b7eead755d",
        "ru": "f31614e8b630756c",
        "pt": "cf2507b20e1b6502",
        "es": "9bdc9924d5383644",
        "ar": "67d962294015f35e",
        "fa": "481b3ec3d30ed080",
        "zh": "3d85b4572562fd2b",
    },
    "84094BAE-CA49-4881-A99E-9F11E83671B1|Content": {
        "en": "339442bb35b772d7",
        "ru": "002ffb36ed662448",
        "pt": "a87d339487083e50",
        "es": "3ba8feae320efba3",
        "ar": "d5f11442eba4c0e9",
        "fa": "b0f957ed696a21d0",
        "zh": "a1661ae5b3591b39",
    },
    "84094BAE-CA49-4881-A99E-9F11E83671B1|Teaser": {
        "en": "ce68e77a3dd014bc",
        "ru": "7bfe21a42d5e7687",
        "pt": "74079e7ca18c8163",
        "es": "c0e91664bfcef9c7",
        "ar": "0724ccdfda43e4c3",
        "fa": "17ed2e0efb64fb6b",
        "zh": "fa8b120aa5667cbb",
    },
    "84094BAE-CA49-4881-A99E-9F11E83671B1|Title": {
        "en": "e835e59a5e115cb7",
        "ru": "d3404f37f953a811",
        "pt": "c5a52aac26e7b937",
        "es": "6b41e78996dbe3e3",
        "ar": "fd05bc47c56357f0",
        "fa": "9a8faf46ee4453ff",
        "zh": "f6f3d7a7cba050b7",
    },
    "857B89C4-AE62-4376-AC23-C728213800D9|Content": {
        "en": "f06298ba74348605",
        "ru": "87111c727a5f2bfc",
        "pt": "bb4064fe21cff17c",
        "es": "401edafff19c968e",
        "ar": "8128852f6c742d9a",
        "fa": "747723a1719abdbc",
        "zh": "e4471393d045d9ff",
    },
    "857B89C4-AE62-4376-AC23-C728213800D9|Teaser": {
        "en": "95b58cb0ce360ca3",
        "ru": "0589fa3a92ed6c2b",
        "pt": "381d72e5f2f85747",
        "es": "88445fa51d1db7da",
        "ar": "4a1167a5ee4b4684",
        "fa": "5fa9c9e7a6013233",
        "zh": "276633340040dde0",
    },
    "857B89C4-AE62-4376-AC23-C728213800D9|Title": {
        "en": "974da10b106a5ecc",
        "ru": "18ea8a0ca14967f3",
        "pt": "e0b586542246e55f",
        "es": "accd5fd209aca43b",
        "ar": "bd7c8ff9d04229b8",
        "fa": "38591f8ad5fce585",
        "zh": "5f630a0ea7163180",
    },
    "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF|Content": {
        "en": "3785e2863c74e381",
        "ru": "b7f500cf521e3ccf",
        "pt": "0584d1f88b8c956a",
        "es": "09c567d7dfc8bb0f",
        "ar": "203b27dae5a13801",
        "fa": "ac9b4d7b16499435",
        "zh": "7f6efc3fb72b6470",
    },
    "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF|Teaser": {
        "en": "dd5b7720ba616965",
        "ru": "7b63efb5b0475043",
        "pt": "bf70dec568477191",
        "es": "dca3b4555849c4cc",
        "ar": "4c8ab39b012453c2",
        "fa": "cae903b249325331",
        "zh": "ae31a6006563b1bb",
    },
    "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF|Title": {
        "en": "161a7b8695720f99",
        "ru": "b839368a5660f821",
        "pt": "73389b1fa51f4742",
        "es": "00bd1dca7bf69141",
        "ar": "0f9b564223934ef9",
        "fa": "1b2ffce36d7ef268",
        "zh": "88caab4bd8e07531",
    },
    "B9492027-7B72-44CE-82C0-937C491B44EC|Content": {
        "en": "d60a4fe29d8d07f4",
        "ru": "3779b94f996360fd",
        "pt": "6c513a6fc7bac815",
        "es": "dcc05e357cacba9f",
        "ar": "c34bfe53151b8e80",
        "fa": "72d233449386aea0",
        "zh": "04246662cd62c783",
    },
    "B9492027-7B72-44CE-82C0-937C491B44EC|Teaser": {
        "en": "cf7a7d277071a5ab",
        "ru": "ffb9550abdf7fa53",
        "pt": "aff1c4304c818c27",
        "es": "429ce95c8266e3e9",
        "ar": "1ed54acc6280f9cc",
        "fa": "625664ea172b8145",
        "zh": "076b642e4bd2a88d",
    },
    "B9492027-7B72-44CE-82C0-937C491B44EC|Title": {
        "en": "ea25d7a3a2590d70",
        "ru": "efdb36931fc3d933",
        "pt": "3b9b98a0cf2c52d3",
        "es": "0a84a9b2cde3f832",
        "ar": "14e5b32afa44d8b8",
        "fa": "84e1484aaf6ecb12",
        "zh": "8c8c84237110f86f",
    },
    "C43A15A6-63C3-47F5-A392-D86ABEEFD57D|Content": {
        "en": "52a40c6dcbb9ca27",
        "ru": "199aebb36066bc52",
        "pt": "bb6c636d1076b44d",
        "es": "2416bc7bb3e8eaba",
        "ar": "bedd56ee085dc775",
        "fa": "1b91e43535c0a4d0",
        "zh": "6e2e49e8c3c7123b",
    },
    "C43A15A6-63C3-47F5-A392-D86ABEEFD57D|Teaser": {
        "en": "8c64561a152a00d0",
        "ru": "d4512113c1960e0a",
        "pt": "59e884b793550833",
        "es": "256f60f2a4f9aae3",
        "ar": "86be6e8670f978b5",
        "fa": "67175916fad5148b",
        "zh": "f1e4c4185e32683a",
    },
    "C43A15A6-63C3-47F5-A392-D86ABEEFD57D|Title": {
        "en": "569816ee8fc4d42a",
        "ru": "40bf5e6915dce9cd",
        "pt": "3952ad6e0fcdd8c3",
        "es": "a79848d8384e3a4e",
        "ar": "87a9ed8f9a811971",
        "fa": "5ce28c4ab55cb7cf",
        "zh": "5e4bfc298a71a7d3",
    },
    "CFE7E2D1-7DD3-4D26-8BCB-906B61F9250E|Content": {
        "en": "b944ca62a250cdbe",
        "ru": "0fe784f39ed3678d",
        "pt": "55df8d95d1c5918a",
        "es": "754c71ae60331070",
        "ar": "01235dd81f1911ec",
        "fa": "6b40123010be9e65",
        "zh": "ac400aec316a94b6",
    },
    "CFE7E2D1-7DD3-4D26-8BCB-906B61F9250E|Teaser": {
        "en": "f89148bcdb5e19ca",
        "ru": "704a21bb262e6b6d",
        "pt": "4236286c3ee390e2",
        "es": "caf2142add74ebd9",
        "ar": "acd4e91dda8b0d1d",
        "fa": "87064c373bc158ec",
        "zh": "3b7b8305d1478b61",
    },
    "CFE7E2D1-7DD3-4D26-8BCB-906B61F9250E|Title": {
        "en": "3c9cdf368db74193",
        "ru": "092ba3e8373761a3",
        "pt": "7fda18dbf7fa063b",
        "es": "683206f79143d573",
        "ar": "7f7278f1ce3e70ee",
        "fa": "79b560c03a6abff4",
        "zh": "82a3ab96454e934a",
    },
    "D6A2A0CF-B256-4545-AAFC-DF8D222E282B|Content": {
        "en": "d9695c79ecb7eb3c",
        "ru": "56fdedc85c33b2db",
        "pt": "f4c7a19998b3b455",
        "es": "812027d5837bf69a",
        "ar": "8f1c3393ae1ea712",
        "fa": "bcf3f5f13f3325fe",
        "zh": "c5719e65af7945ef",
    },
    "D6A2A0CF-B256-4545-AAFC-DF8D222E282B|Teaser": {
        "en": "21db0f6837742501",
        "ru": "1bfc42a447f915f6",
        "pt": "b3a712cb3f2c497b",
        "es": "94a760867a123070",
        "ar": "4f5a43f110fa2da2",
        "fa": "10939ab8a997b324",
        "zh": "dad0f0b03b7f728a",
    },
    "D6A2A0CF-B256-4545-AAFC-DF8D222E282B|Title": {
        "en": "15dbef41f2238f82",
        "ru": "a03958ad1c86b172",
        "pt": "7a84a3689b785b73",
        "es": "68ae289a7187945e",
        "ar": "58635c35a9e6aafc",
        "fa": "1164a655940093df",
        "zh": "26ac390523d608dd",
    },
    "F2D87598-EEC5-44DA-A10B-E4CFEC2B8491|Content": {
        "en": "6a4e583573cf9133",
        "ru": "035eb9749aa8f2ea",
        "pt": "88b17064216a0488",
        "es": "420569bc9edbd945",
        "ar": "6bda901a54e37278",
        "fa": "38fa0f9617615e53",
        "zh": "8f004fdb04018d00",
    },
    "F2D87598-EEC5-44DA-A10B-E4CFEC2B8491|Teaser": {
        "en": "ce24fe84c0e8616a",
        "ru": "f10653aeefd92edd",
        "pt": "fa6a724af3989315",
        "es": "4bebb46cab8da9c2",
        "ar": "c9de7b2d502ecc7d",
        "fa": "ca2c18f45b43a135",
        "zh": "5348b84642e33f1a",
    },
    "F2D87598-EEC5-44DA-A10B-E4CFEC2B8491|Title": {
        "en": "29731aa682a94d22",
        "ru": "906cd0d898a6fee4",
        "pt": "1f987b08912f81cf",
        "es": "089e8837c7ea8023",
        "ar": "3203a6d6473d7e2c",
        "fa": "e38c9a350914897e",
        "zh": "ab1871d33a8ea878",
    },
}


# ---------------------------------------------------------------- lecture du registre

def read_registry(path):
    """Renvoie (en-têtes, lignes du registre) ; lève OSError si le fichier manque,
    ValueError si une colonne du contrat manque."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    if not rows:
        raise ValueError("registre vide")
    for name in HEADER:
        if name not in rows[0]:
            raise ValueError("colonne absente : %s" % name)
    return rows[0], rows[1:]


def cells_of(rows):
    """Index (entity_guid, field) -> {langue: valeur} pour les entités News de l'app 52."""
    out = {}
    for row in rows:
        if len(row) < len(HEADER):
            continue
        if row[1] != NEWS_APP or row[2] != NEWS_TYPE:
            continue
        guid, field = row[3], row[4]
        if field not in FIELDS:
            continue
        values = out.setdefault((guid, field), {})
        for i, lang in enumerate(HEADER):
            if lang in ("fr",) + LANGS:
                values[lang] = row[i]
    return out


# ---------------------------------------------------------------- le texte des deux côtés

def article_blocks(path):
    """Découpe un article du dépôt : (titre, image, légende, chapô, corps).

    Le dépôt est la source : le titre est la ligne `# …`, l'image la ligne `![…](…)`,
    la légende la première ligne entirely in italique, le chapô le premier paragraphe
    du reste, le corps les paragraphes suivants.
    """
    lines = open(path, encoding="utf-8").read().splitlines()
    title = image = caption = None
    body = []
    for line in lines:
        s = line.strip()
        if title is None and s.startswith("# "):
            title = s[2:].strip()
            continue
        if image is None and s.startswith("!["):
            image = s
            continue
        if caption is None and s.startswith("*") and s.endswith("*") and len(s) > 2:
            caption = s
            continue
        body.append(line)
    paras, cur = [], []
    for line in body:
        if not line.strip():
            if cur:
                paras.append("\n".join(cur))
                cur = []
        else:
            cur.append(line)
    if cur:
        paras.append("\n".join(cur))
    teaser = paras[0] if paras else ""
    return title, image, caption, teaser, paras[1:]


def md_text(lines):
    """Le texte visible d'un fragment markdown.

    Le balisage markdown disparaît : titre, emphase, lien, image, citation, tableau et
    clôture de code. Le texte du lien est conservé, son adresse jetée (c'est l'adresse
    que le registre sert, elle se compare dans l'autre règle).
    """
    out = []
    fence = False
    if isinstance(lines, str):
        lines = lines.split("\n")
    for line in lines:
        s = line.strip()
        if s.startswith("```"):
            fence = not fence
            continue
        if fence:
            out.append(s)
            continue
        if s.startswith(">"):
            s = s.lstrip(">").strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            s = " ".join(cells)
        else:
            s = re.sub(r"^#+\s*", "", s)
            s = re.sub(r"^\s*[-*+]\s+", "", s)
        out.append(s)
    text = "\n".join(out)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = text.replace("`", "")
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"\1", text)
    return text


def html_text(value):
    """Le texte visible d'une valeur HTML du registre."""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", value, flags=re.S)
    text = re.sub(r"</(p|h[1-6]|li|tr|td|th|div|blockquote|figcaption)>", " \n", text)
    text = re.sub(r"<br[^>]*>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return html.unescape(text)


def tokens(text):
    """Les jetons de texte visible : insécables rendues à l'espace, ponctuation de bord
    retirée, ordre conservé."""
    text = text.replace("\u00a0", " ").replace("\u202f", " ").replace("\u2009", " ")
    out = []
    for raw in text.split():
        tok = raw.strip(".,;:!?()[]{}\"«»“”‘’…—–-*_`")
        if tok:
            out.append(tok)
    return out


def sha16(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def md_links(text):
    """Les adresses des liens d'un fragment markdown, dans l'ordre.

    Les images ne sont pas des liens : leur adresse vit dans le champ `Image` du registre,
    pas dans le texte. Un titre de lien (`[texte](adresse "titre")`) est réduit à l'adresse.
    """
    adresses = []
    for adresse in re.findall(r"(?<!!)\[[^\]]*\]\(([^)]*)\)", text):
        adresses.append(adresse.split(" ", 1)[0].strip())
    return adresses


def html_links(value):
    """Les adresses des liens d'une valeur HTML, dans l'ordre."""
    return re.findall(r"<a\b[^>]*\bhref=\"([^\"]*)\"", value, re.I)


# ---------------------------------------------------------------- les deux règles

def rule1_problems(articles_dir, cells, attendus=None):
    """Le contrat : le texte du dépôt = la colonne `fr` du registre.

    `attendus` : le nombre d'articles que le dépôt doit porter. Un article retiré du
    dépôt n'est pas un silence : c'est un écart."""
    problems = []
    files = sorted(p for p in os.listdir(articles_dir) if p.endswith(".fr.md"))
    if not files:
        return ["aucun article dans %s" % articles_dir]
    if attendus is not None and len(files) != attendus:
        problems.append("le dépôt porte %d article(s) ; %d attendu(s)"
                        % (len(files), attendus))
    for name in files:
        title, image, caption, teaser, body = article_blocks(
            os.path.join(articles_dir, name))
        if not title:
            problems.append("%s : pas de titre" % name)
            continue
        matches = [k for k, v in cells.items()
                   if k[1] == "Title" and v.get("fr", "").strip() == title]
        if not matches:
            problems.append("%s : aucune entité du registre ne porte le titre %r"
                            % (name, title[:60]))
            continue
        guid = matches[0][0]
        for field, want in (("Teaser", teaser), ("Content", caption + "\n" + "\n".join(body))):
            have = cells.get((guid, field), {}).get("fr", "")
            got, exp = tokens(html_text(have)), tokens(md_text(want.split("\n")))
            if got != exp:
                problems.append(
                    "%s : %s — la colonne `fr` ne porte pas le texte du dépôt "
                    "(%d jetons dans le registre, %d dans le dépôt ; premier écart : %s)"
                    % (name, field, len(got), len(exp), _first_gap(exp, got)))
            adresses_exp, adresses_got = md_links(want), html_links(have)
            if adresses_exp != adresses_got:
                problems.append(
                    "%s : %s — les adresses des liens ne sont pas celles du dépôt "
                    "(%d dans le registre, %d dans le dépôt ; premier écart : %s)"
                    % (name, field, len(adresses_got), len(adresses_exp),
                       _first_gap(adresses_exp, adresses_got)))
    return problems


def _first_gap(exp, got):
    for i, (a, b) in enumerate(zip(exp, got)):
        if a != b:
            return "« %s » contre « %s » (jeton %d)" % (a, b, i)
    if len(exp) != len(got):
        i = min(len(exp), len(got))
        return "jetons manquants : « %s »" % (" ".join(exp[i:i + 6]) or "(fin)")
    return "aucun"


def rule2_problems(cells):
    """L'épingle par cellule : chaque cellule traduite porte son empreinte.

    Les cellules du registre et les épingles se répondent dans les deux sens : une
    cellule du registre sans épingle est un écart (une entité `News` neuve n'entrerait
    pas sans bruit), une épingle sans cellule au registre en est un aussi."""
    problems = []
    for key, digests in sorted(PINNED.items()):
        guid, field = key.split("|")
        have = cells.get((guid, field))
        if have is None:
            problems.append("%s : la cellule n'est pas au registre" % key)
            continue
        for lang in LANGS:
            want = digests[lang]
            got = sha16(have.get(lang, ""))
            if got != want:
                problems.append("%s|%s : empreinte %s (attendue %s)" % (key, lang, got, want))
    epingles = set(PINNED)
    for guid, field in sorted(cells):
        key = "%s|%s" % (guid, field)
        if key not in epingles:
            problems.append("%s : cellule du registre sans épingle" % key)
    return problems


def run(registry, articles_dir):
    """Renvoie (écarts, résumé) ; un écart par ligne."""
    header, rows = read_registry(registry)
    cells = cells_of(rows)
    problems = (rule1_problems(articles_dir, cells, ARTICLES_ATTENDUS)
                + rule2_problems(cells))
    summary = "articles : %d ; cellules épinglées : %d" % (
        len([p for p in os.listdir(articles_dir) if p.endswith(".fr.md")]),
        len(PINNED) * len(LANGS))
    return problems, summary


# ---------------------------------------------------------------- auto-test

def _fixture(root, md_body, title, teaser, content_fr):
    """Écrit un article et un registre synthétiques ; renvoie (articles, registre)."""
    articles = root / "articles"
    articles.mkdir(parents=True, exist_ok=True)
    (articles / "1-test.fr.md").write_text(
        "# %s\n\n![une image](https://exemple.org/i.png)\n\n*La légende.*\n\n%s\n\n%s\n"
        % (title, teaser, md_body), encoding="utf-8", newline="\n")
    registry = root / "registre.csv"
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(HEADER)
    for field, value, kind in (("Content", content_fr, "html"),
                               ("Title", title, "text"),
                               ("Teaser", teaser, "html")):
        writer.writerow(["GUID1|%s" % field, NEWS_APP, NEWS_TYPE, "GUID1", field,
                         "String", kind, value, "en", "ru", "pt", "es", "ar", "fa", "zh"])
    registry.write_text(buf.getvalue(), encoding="utf-8", newline="\n")
    return articles, registry


def self_test():
    """25 contrôles sur données synthétiques ; chaque règle doit rougir sur son mutant."""
    checks, failures = 0, []

    def ok(cond, label):
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(label)

    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        title = "Un article de test"
        teaser = "Le chapô de l'article de test, en une phrase."
        body = "Un paragraphe de corps, avec un lien [vers ailleurs](https://exemple.org/x)."
        content_fr = ("<p><em>La légende.</em></p>\n<p>Un paragraphe de corps, avec un lien "
                      "<a href=\"https://exemple.org/x\">vers ailleurs</a>.</p>")
        articles, registry = _fixture(root, body, title, teaser, content_fr)

        # 1. l'état de départ est vert
        header, rows = read_registry(registry)
        cells = cells_of(rows)
        ok(not rule1_problems(articles, cells), "règle 1 : l'état de départ doit être vert")

        # 1b. les épingles synthétiques, cohérentes avec la fixture
        saved = PINNED
        synth = {}
        for (guid, field), values in cells.items():
            synth["%s|%s" % (guid, field)] = {lang: sha16(values.get(lang, ""))
                                              for lang in LANGS}
        globals()["PINNED"] = synth
        ok(not rule2_problems(cells), "règle 2 : l'état de départ doit être vert")

        # 2. règle 1 : un chapô du registre qui diffère du dépôt rouge
        bad = dict(cells)
        bad[("GUID1", "Teaser")] = dict(cells[("GUID1", "Teaser")], fr="Un autre chapô.")
        p = rule1_problems(articles, bad)
        ok(len(p) == 1 and "Teaser" in p[0], "règle 1 : un chapô différent doit rougir")
        ok("1-test.fr.md" in p[0], "règle 1 : l'écart nomme l'article")

        # 3. règle 1 : un corps qui diverge
        bad = dict(cells)
        bad[("GUID1", "Content")] = dict(
            cells[("GUID1", "Content")], fr=content_fr.replace("Un paragraphe de corps", "Un autre corps"))
        p = rule1_problems(articles, bad)
        ok(len(p) == 1 and "Content" in p[0], "règle 1 : un corps différent doit rougir")

        # 4. règle 1 : un article du dépôt sans entité au registre
        orphan = root / "orphelin"
        orphan.mkdir()
        (orphan / "2-orphelin.fr.md").write_text(
            "# Un article orphelin\n\n*La légende.*\n\nUn chapô.\n\nUn corps.\n",
            encoding="utf-8", newline="\n")
        p = rule1_problems(orphan, cells)
        ok(len(p) == 1 and "orphelin" in p[0], "règle 1 : un article sans entité doit rougir")

        # 5. règle 1 : un article sans titre
        notitle = root / "notitre"
        notitle.mkdir()
        (notitle / "3-notitre.fr.md").write_text("Du texte sans titre.\n", encoding="utf-8", newline="\n")
        p = rule1_problems(notitle, cells)
        ok(len(p) == 1 and "titre" in p[0], "règle 1 : un article sans titre doit rougir")

        # 5b. règle 1 : le dépôt ne porte plus le nombre d'articles attendu
        p = rule1_problems(articles, cells, 2)
        ok(len(p) == 1 and "article(s)" in p[0],
           "règle 1 : un article retiré du dépôt doit rougir")

        # 5c. règle 1 : l'adresse d'un lien change, le texte reste le même
        bad = dict(cells)
        bad[("GUID1", "Content")] = dict(
            cells[("GUID1", "Content")], fr=content_fr.replace("exemple.org/x", "exemple.org/y"))
        p = rule1_problems(articles, bad)
        ok(len(p) == 1 and "adresses des liens" in p[0],
           "règle 1 : une adresse de lien différente doit rougir")

        # 5d. règle 1 : deux liens dont les adresses sont échangées — même texte, mêmes
        # adresses, seul l'ordre les distingue (une comparaison triée ne les verrait plus)
        deux_body = ("Un paragraphe de corps, avec un lien [un lien](https://exemple.org/x) "
                     "et un autre [un autre](https://exemple.org/y).")
        deux_content = ('<p><em>La légende.</em></p>\n<p>Un paragraphe de corps, avec un lien '
                        '<a href="https://exemple.org/y">un lien</a> et un autre '
                        '<a href="https://exemple.org/x">un autre</a>.</p>')
        deux_articles, deux_registry = _fixture(root / "deux", deux_body, title, teaser, deux_content)
        p = rule1_problems(deux_articles, cells_of(read_registry(deux_registry)[1]))
        ok(len(p) == 1 and "adresses des liens" in p[0],
           "règle 1 : deux adresses de liens échangées doivent rougir")

        # 5e. règle 1 : le branchement de `run()` — c'est lui qui passe le nombre d'articles
        # attendu à la règle ; éprouver `rule1_problems` seule ne prouve pas le câblage
        p, _ = run(registry, articles)
        ok(any("le dépôt porte 1 article(s) ; %d attendu(s)" % ARTICLES_ATTENDUS in x for x in p),
           "règle 1 : `run()` sur un dépôt d'un seul article doit rougir du compte attendu")

        # 6. règle 2 : une cellule traduite qui bouge
        key = "GUID1|Content"
        moved = dict(cells)
        moved[("GUID1", "Content")] = dict(cells[("GUID1", "Content")], en="Un autre texte.")
        p = rule2_problems(moved)
        ok(len(p) == 1 and key in p[0] and "|en" in p[0],
           "règle 2 : une cellule traduite modifiée doit rougir en nommant la cellule")

        # 6b. règle 2 : une épingle qui ne correspond plus
        broken = {k: dict(v) for k, v in synth.items()}
        broken["GUID1|Teaser"] = dict(synth["GUID1|Teaser"], ru="0000000000000000")
        globals()["PINNED"] = broken
        p = rule2_problems(cells)
        ok(len(p) == 1 and "GUID1|Teaser" in p[0] and "|ru" in p[0],
           "règle 2 : une épingle périmée doit rougir en nommant la cellule")
        globals()["PINNED"] = synth

        # 7. règle 2 : une cellule absente du registre
        gone = dict(cells)
        gone.pop(("GUID1", "Content"))
        p = rule2_problems(gone)
        ok(any("n'est pas au registre" in x for x in p),
           "règle 2 : une cellule absente du registre doit rougir")

        # 7b. règle 2 : une cellule du registre sans épingle (une entité `News` neuve)
        neuve = dict(cells)
        neuve[("GUID2", "Title")] = {lang: "Un titre" for lang in ("fr",) + LANGS}
        p = rule2_problems(neuve)
        ok(len(p) == 1 and "sans épingle" in p[0] and "GUID2" in p[0],
           "règle 2 : une cellule du registre sans épingle doit rougir")
        globals()["PINNED"] = saved

        # 8. l'instrument sans verdict : un registre sans la colonne `fr`
        broken_registry = root / "sans-fr.csv"
        with open(registry, encoding="utf-8") as fh:
            body_text = fh.read()
        broken_registry.write_text(
            body_text.replace(",fr,", ",autre,"), encoding="utf-8", newline="\n")
        try:
            read_registry(broken_registry)
            ok(False, "instrument : un registre sans la colonne `fr` doit être refusé")
        except ValueError:
            ok(True, "instrument : un registre sans la colonne `fr` doit être refusé")

        # 9. l'instrument sans verdict : un registre illisible
        try:
            read_registry(root / "absent.csv")
            ok(False, "instrument : un registre absent doit être refusé")
        except OSError:
            ok(True, "instrument : un registre absent doit être refusé")

        # 10. la normalisation : deux markups, un texte
        ok(tokens(md_text("# Titre\n\n*Capitale* et **gras**")) ==
           tokens(html_text("<h1>Titre</h1><p><em>Capitale</em> et <b>gras</b></p>")),
           "normalisation : le même texte en deux markups donne les mêmes jetons")
        ok(tokens(md_text("> une citation")) == tokens("une citation"),
           "normalisation : la citation perd sa marque")
        ok(tokens(md_text("| a | b |\n| --- | --- |\n| c | d |")) == tokens("a b c d"),
           "normalisation : le tableau perd sa ligne de séparation")
        ok(tokens(md_text("```bash\nls\n```")) == tokens("ls"),
           "normalisation : la clôture de code perd son langage")
        ok(tokens("l\u00a0espace\u00a0insécable") == tokens("l espace insécable"),
           "normalisation : l'insécable est une espace")

    # 11. les pins sont eux-mêmes bien formed
    ok(all(len(v) == len(LANGS) for v in PINNED.values()),
       "épingles : sept langues par cellule")
    ok(all(re.fullmatch(r"[0-9a-f]{16}", d) for v in PINNED.values() for d in v.values()),
       "épingles : seize caractères hexadécimaux par empreinte")
    ok(all("|" in k and k.split("|")[1] in FIELDS for k in PINNED),
       "épingles : la clé porte un champ de l'article")

    if failures:
        print("auto-test : ROUGE (%d contrôle(s) en échec)" % len(failures))
        for f in failures:
            print("  ECHEC : %s" % f)
        return 1
    print("auto-test : VERT (%d contrôles)" % checks)
    return 0


# ---------------------------------------------------------------- main

def main(argv):
    if "--self-test" in argv:
        return self_test()
    registry, articles_dir = REGISTRY, ARTICLES
    if "--registry" in argv:
        registry = pathlib.Path(argv[argv.index("--registry") + 1])
    if "--articles" in argv:
        articles_dir = pathlib.Path(argv[argv.index("--articles") + 1])
    try:
        problems, summary = run(registry, articles_dir)
    except (OSError, ValueError) as exc:
        print("garde des articles et du registre : INSTRUMENT (%s)" % exc)
        return 2
    if problems:
        print("garde des articles et du registre : ROUGE (%d écart(s))" % len(problems))
        for p in problems:
            print("  ECART : %s" % p)
        return 1
    print("garde des articles et du registre : VERT (%s)" % summary)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
