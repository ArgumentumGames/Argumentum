#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""#458 / #131 etape 10 (P23-24) - re-injection EAV du registre vers une base cible.

REJOUABLE DEPUIS LE DEPOT. Source = docs/dnn-localization/eav-content.csv (le registre
est le PRODUCTEUR, jamais un miroir). Cible = la base designee par le --config fourni
(web.config lu au moment du geste, jamais imprime). Aucune IP, compte ou chaine de
connexion n'est code en dur.

RESOLUTION DES ENTITES (M1/M3, revue ai-01 c.7046760140). Un GUID d'entite N'IDENTIFIE
PAS une entite : 64/65 GUIDs partages du perimetre existent dans PLUSIEURS apps de la
cible, tous publies, 0 brouillons (pattern re-import template-app : chaque instance de
l'app porte sa copie des entites du gabarit, memes GUIDs — copie demo 'Name'/'Chrysler'
a cote de la copie configuree 'Nom'/'Drenche'). Et un AppId est LOCAL a chaque base :
ceux du registre sont ceux de la preprod ; le staging (copie prod) a sa numerotation.
L'outil mesure donc a CHAQUE execution une carte app_registre -> app_cible
(build_app_map) : candidates = apps de la cible portant les GUIDs (meme content type) ;
departage par le CONTENU (la copie reellement exportee dit fr = colonne fr du registre,
la demo jamais). Identite sur la preprod ; numerotation prod sur le staging. Egalite de
score entre candidats -> REFUS, jamais de hasard. Toute cle de resolution — lecture,
classification, ecriture, relecture, preservation — epingle (app_cible, GUID, champ, dim).
La page servie (M3, 20/11) confirme que la copie configuree est celle que sert le site :
l'app de la carte est l'app servie.

PERIMETRE. Une rangée de valeur PAR dimension, appariement par (app_cible, EntityGuid,
field) : le registre ne porte pas d'EntityId (les ids changent d'une base a l'autre —
la copie de prod, le staging et la preprod ne partagent pas les memes), les GUID, eux,
sont stables.

  - registre non-vide, dimension ABSENTE       -> INSERT (TsDynDataValue + lien dim)
  - registre non-vide, dimension VIDE en base  -> UPDATE de cette rangée
  - registre non-vide == base                  -> deja present, on saute
  - registre non-vide != base (les deux pleins) -> CONFLIT : aucune ecriture, liste
  - registre vide                              -> on saute (pas d'effacement)
  - fiche au francais deplace (W2-123)         -> DEPLACEE / FR_DEPLACEE : aucune ecriture,
                                                  la fiche est nommee, dry-run et apply refusent

ECRASEMENT NOMME (--force ; ne de P24-32, 24/11). Un conflit reste un refus, SAUF si
l'operateur nomme la cellule entiere : --force GUID:CHAMP:LANGUE (cumulable, GUID
complet, langue parmi les 7). Elle passe alors en FORCE et rien d'autre ne bouge : sa
valeur d'avant (celle de la base) est sauvegardee dans --backup-dir AVANT la
transaction ; l'UPDATE in-tx epingle la rangee que le dry-run a lue (ValueId MAX de la
dimension) sous verrou et exige qu'elle porte ENCORE exactement la valeur mesuree,
comparaison ordinale — une rangee, sinon ROLLBACK ; la relecture in-tx la relit comme
toute ecriture. Un nom qui
ne designe aucune cellule du plan est un REFUS (faute de frappe) ; un nom dont la
cellule n'est PAS en conflit est rapporte, sans ecriture forcee. Cas fondateur : trois
cellules corrigees en typographie au registre (P24-32) que la base servie porte encore
dans leur ancienne valeur — les deux cotes sont pleins, et c'est la frappe qui dit
« celle-ci, et son contenu d'avant ».

LEVIER NOMME de la base fr du bloc #2181 (--fr-force GUID:CHAMP ; depuis P24-54, le 28/11).
La base fr du bloc « L'argumentation » est exclue de la reecriture par defaut (arbitrage
du 20/11 : la prod est en avance). Le registre, depuis, a ete corrige : 6687 caracteres
(empreinte ae3f216e…, sha256 des octets UTF-8 — re-mesure par po-2024 le 28/11) contre
6709 en production (9bd05ea5… — RAPPORTE par web2, #2181 c.7218258887) : la correction
n'est pas en production. Aucune option ne levait
l'exclusion. --fr-force la leve pour UN seul nom, le sien (GUID complet, champ Text).
Depuis P24-81 (02/12), le levier accepte une LISTE FERMEE (FR_FORCE_NAMES) : le bloc, et
la base fr `Link` des deux cartes de telechargement (6A24AE92…, C50AC298… — decision de
coordination du 02/12, #135 c.7345303588). Depuis P24-87 (03/12), s'y ajoute la base fr
`Link` de W2-40 (830C93A5… — decision d'ai-01 du 03/12, #2173 c.7378251852, volet (a)).
Sa seconde base fr (857B89C4… `Content`) en est SORTIE le 02/01 (decision d'ai-01 du
01/01, #2847 c.8290446788) : cette actu a ete enregistree depuis l'ecran d'edition du
site, l'outil refuse sa fiche (FR_DEPLACEE) qu'on la nomme ou non, et une fiche deplacee
se corrige par cet ecran, pas par l'outil. Chaque entree cite sa decision ;
tout autre nom est un REFUS. Le bloc s'ecrit seul ; nommer une carte ne leve pas
l'exclusion du bloc.
Nomme, le bloc est reecrit depuis le registre sous la
discipline de --force : valeur d'avant sauvegardee dans --backup-dir AVANT la transaction
(`reinject-fr-force-prior-*.json`), rangee de base epinglee sous verrou, comparaison
ORDINALE in-tx contre la valeur du dry-run, une rangee, sinon ROLLBACK. La garde de
preservation « #2181 identique » n'accepte cette reecriture que pour CE nom, et exige
alors que la base vaut exactement le registre, sur la rangee mesuree au dry-run. Sans
le nom, rien ne change : le bloc reste FR_EXCLUDED, et la sortie, le rapport et le
fichier de resultat sont ceux d'avant, octet pour octet (deux phrases pres, qui
disaient qu'aucune option ne levait l'exclusion ; et la cle `nature` du rapport,
ajoutee par P24-71).

CARTE D'APPS NOMMEE (--app-map APP_REGISTRE:APP_CIBLE ; P24-67, arbitrage ai-01
c.7256010935). G2 reconnait une app cible par son CONTENU fr. Une app du registre qui
n'a qu'UNE cellule de base fr est donc irresolvable des que cette cellule change :
mesure web2 (W2-19, c.7251421746) — app 48, `cells_fr: 1, matched: 0`, REFUS (G2)
alors qu'un SEUL candidat porte son GUID. --app-map nomme la cible pour CETTE SEULE
app (cumulable), comme --force nomme une cellule. Nommer ne cree pas une identite :
l'app nommee doit etre candidate, partager au moins un GUID avec l'app du registre, et
aucun autre candidat ne doit en partager autant (meme exigence de marge que G2) ; G3
(carte injective) reste inchangee. La preuve imprime « carte NOMMEE » avec le compte
de GUID communs, pour qu'on ne la prenne pas pour une carte mesuree. Sans le levier,
rien ne change : sortie, rapports et ecritures sont ceux d'avant.

FRANCAIS DE BASE (revue ai-01 c.7038852934). La colonne `fr` du registre est comparee
a la valeur de base (dim-0) de la cible — sur l'entite epingle par la carte (app, guid).
Au sein d'une (entite, attribut) plusieurs rangees dim-0 peuvent coexister (2sxc
append-only, orphelines) : lecture et ecriture epinglent le ValueId MAX de l'entite
epinglee. Ce MAX est un choix de DETERMINISME — il ne departage que les rangees d'une
MEME entite, pour que la relecture relise celle qui a ete ecrite. Il n'etablit pas
laquelle de ces rangees le site rend : ce point n'est pas tranche (M1/M3,
c.7050026044 — ce qui a ete mesure est la resolution d'app, pas un id).
FR_SAME si identique, FR_DRIFT sinon. En --apply, les FR_DRIFT sont REECRITS depuis
le registre — sauf exclusions
explicites (--fr-exclude guid:field ; par defaut le bloc #2181, ou la prod est en
avance) et sauf references 'file:NNN' (FR_DB_LOCAL : id ADAM locaux a la base, jamais
ecrits cross-base). La valeur anterieure de chaque base reecrite est sauvegardee dans
--backup-dir AVANT la transaction. Une base absente (FR_MISSING) refuse l'apply, et le
dry-run la refuse deja. Une base NULL (FR_NULL) aussi, DES LE DRY-RUN et avec le motif
de l'apply (P24-76) : le lecteur rend une valeur NULL comme "" (`row["val"] or ""`), et
sans cette classe le dry-run promettait une reecriture que l'apply refuse — `FR_UPDATE`
nomme le ROLLBACK « la base fr est NULL ». Une base VIDE (chaine de longueur 0, non
NULL) n'est PAS ce cas : l'apply l'ecrit.
Dans la transaction, chaque base reecrite est relue sous verrou et doit valoir ENCORE
ce que le dry-run a mesure — comparaison ORDINALE, comme --force (P24-71) : une base
qui n'en differe que par la casse est un ROLLBACK, pas une ecriture. Une base fr NULL
est un ROLLBACK aussi, nomme comme tel.

FICHE AU FRANCAIS DEPLACE (W2-123, #2457 c.8270650833). Quand 2sxc enregistre une fiche
depuis l'ecran d'edition du site, le francais quitte la rangee sans langue pour celle de
la dimension fr-FR de la zone de l'app. Les deux outils lisent desormais le francais sur
la rangee sans langue, sinon sur celle de fr-FR (export : `resolve_fr`). L'ECRITURE, elle,
ne sait pas ecrire une telle fiche : le writer n'ecrit le francais que sur la rangee sans
langue, et une traduction ecrite sans sa base comparee ne garantit plus qu'elle traduit
le texte servi. L'outil refuse donc ces fiches en les NOMMANT : FR_DEPLACEE pour la base
fr (au lieu de FR_MISSING), DEPLACEE pour chacune de ses traductions (au lieu de
MISSING_ENTITY_OR_FIELD). Le dry-run a un verdict a lui ; --apply refuse avant tout
dossier de sauvegarde, et le writer n'est pas appele. Deux francais DIFFERENTS, l'un sur
la rangee sans langue et l'autre sur la rangee fr-FR, sont refuses de meme, et dits. Les
autres fiches s'ecrivent par --only-cell, qui borne l'EVALUATION aux cellules nommees :
une fiche deplacee hors du perimetre ne bloque ni le dry-run ni l'apply des autres.
Rien n'est jamais ecrit sur la rangee fr-FR.

PRESERVATION (controle avant ET apres, dans la meme transaction). Le contenu propre a
la cible ne doit pas bouger : bloc #2181 et les 7 entites #2182 (recherchees par
(app, GUID) via la carte, jamais par ValueId ni EntityId — ids dependants de la base).
Un ecart => ROLLBACK, rien n'ecrit.

MODES. dry-run (defaut) = ne fait QUE des SELECT + compteurs attendus, exit 0/1.
apply = une transaction, relecture in-tx octet par octet, COMMIT seulement si tout est
conforme. En apply, --backup-dir est exige : un JSON par valeur touchee y est ecrit
AVANT le premier INSERT/UPDATE (hors depot, jamais committe).

RAPPORT FR (P24-70). La liste FR_DRIFT s'ecrit dans `<--report-dir ou --backup-dir>/
fr-drift-report.json`, ou dans `--fr-report` ; plus jamais dans le repertoire courant.
En apply, apres les refus ; en dry-run, en fin de passe. Un chemin dans l'arbre du
depot est refuse avant toute ecriture ; en dry-run sans dossier, il n'est pas ecrit
(une ligne NOTE le dit, le verdict ne change pas). Il decrit le PLAN mesure au
dry-run (cle `nature`) : en apply il est ecrit AVANT la transaction et ne dit pas
si elle a ete commise.

USAGE
  python tools/458-eav-reinject.py --config DNNPlatform/web.config            # dry-run
  python tools/458-eav-reinject.py --config DNNPlatform/web.config --report-dir <hors-depot>
  python tools/458-eav-reinject.py --config <web.config cible> --apply --backup-dir <hors-depot>
  # levier NOMME de la base fr du bloc #2181 (P24-54) : dry-run, puis apply — le bloc seul
  python tools/458-eav-reinject.py --config <web.config cible> --fr-force 8A8636A4-069A-4692-A139-4773B161931B:Text
  python tools/458-eav-reinject.py --config <web.config cible> --fr-force 8A8636A4-069A-4692-A139-4773B161931B:Text --apply --backup-dir <hors-depot>
  # levier NOMME des deux cartes de telechargement (P24-81) : dry-run, puis apply. Ici le
  # plan est COMPLET (les deux bases fr seules sont nommees, le reste suit la discipline
  # commune) ; pour ne traiter QUE les deux cartes, borner par --only-cell <GUID>:Link:<langue>
  # sur les 8 langues de chacune.
  python tools/458-eav-reinject.py --config <web.config cible> --fr-force 6A24AE92-8177-44EF-841B-6A7C41937597:Link --fr-force C50AC298-0283-46F8-A86D-72E5115F7BF5:Link
  # levier NOMME de la base fr `Link` de W2-40 (P24-87). L'autre base fr de W2-40
  # (857B89C4… `Content`) a quitte la liste fermee le 02/01 : la nommer est un REFUS ;
  # cette actu, enregistree depuis l'ecran d'edition du site, se corrige par cet ecran.
  python tools/458-eav-reinject.py --config <web.config cible> --fr-force 830C93A5-68F0-423B-B385-20E72251A3CC:Link --only-cell 830C93A5-68F0-423B-B385-20E72251A3CC:Link:fr
  # carte d'apps NOMMEE (P24-67) : l'app 48 du registre joue vers l'app 48 de la cible
  python tools/458-eav-reinject.py --config <web.config cible> --app-map 48:48
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import re
import sys

# Import du module d'export : on reutilise la connexion, la lecture SQL par lignes et la
# resolution des dimensions par ExternalKey (les DimensionId different d'une base a l'autre).
import importlib.util
_EXP_PATH = pathlib.Path(__file__).with_name("458-eav-content-export.py")
_spec = importlib.util.spec_from_file_location("eavexp", _EXP_PATH)
EXP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(EXP)

REGISTRY = EXP.REPO_ROOT / "docs" / "dnn-localization" / "eav-content.csv"
LANGS = EXP.LANGS  # ["en","ru","pt","es","ar","fa","zh"]
# La cle externe de la dimension fr-FR (W2-123) : celle que lit l'outil d'export, sans
# tenir compte de la casse ni des espaces. Le francais d'une fiche enregistree depuis
# l'ecran d'edition du site vit sur cette rangee, pas sur la rangee sans langue.
FR_EXTERNAL_KEY = str(EXP.FR_EXTERNAL_KEY).strip().casefold()
CURRENT_PLAN: list[dict] = []      # cellules traductibles (7 langues)
CURRENT_FR_PLAN: list[dict] = []   # cellules de base fr (comparaison FR_* )
# Carte NOMMEE par --app-map (P24-67) : {app du registre: app de la cible}. Lu par
# build_app_map comme fetch_target lit CURRENT_PLAN — pose par main(), vide sans levier.
CURRENT_NAMED_APP_MAP: dict = {}

# 7 articles News de #2182, par GUID (ids dependent de la base ; sur le staging ils sont
# 12020-12026, sur la preprod 12011-12017). Mesures: docs/dnn-localization/2182-*.
NEWS_2182_GUIDS = [
    "D6A2A0CF-B256-4545-AAFC-DF8D222E282B",
    "39355C1D-4E9E-47F3-822E-92B1B9880770",
    "F2D87598-EEC5-44DA-A10B-E4CFEC2B8491",
    "84094BAE-CA49-4881-A99E-9F11E83671B1",
    "3F913BF3-F0F7-47F7-AB49-6256F76AA55E",
    "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF",
    "2E10F534-92EC-41FD-A9BE-767FD992DB78",
]

# Bloc #2181 -- entite 11915, champ Text, dimension de base. Le texte de base fait 4421
# caracteres sur la PREPROD (mesure 20/11) et 6709 sur le STAGING (copie prod, mesure web2
# 20/11) : la base prod est en AVANCE sur la preprod pour ce bloc. Les 7 traductions du
# registre derivent donc d'un texte plus court que celui qui sera servi -> ecrites
# uniquement sur arbitrage explicite (--include-preserved-2181).
PRESERVED_2181_GUID = "8A8636A4-069A-4692-A139-4773B161931B"
PRESERVED_2181_FIELD = "Text"

# Les deux cartes de telechargement de la page Cartes (app 33), champ Link. Leur base fr
# vise encore le fichier servi d'avant ; le registre porte l'URL de la pre-version
# v2.1.0-review (P24-81, #135 c.7345303588).
DOWNLOAD_LIGHT_GUID = "6A24AE92-8177-44EF-841B-6A7C41937597"  # Print and Play allegee
DOWNLOAD_A0_GUID = "C50AC298-0283-46F8-A86D-72E5115F7BF5"     # affiche A0

# La cellule francaise de BASE `Link` de W2-40 (P24-87) : le lien « En savoir plus » de
# la page des sophismes (app 33, champ Link). L'outil n'ecrit une base francaise que par
# --fr-force : ce nom doit etre dans la liste fermee. La seconde base fr de W2-40, le
# corps de l'actu « Lancement d'Argumentum » (857B89C4…, app 52, champ Content), en est
# sortie depuis le 02/01 (voir la liste).
W2_40_LINK_GUID = "830C93A5-68F0-423B-B385-20E72251A3CC"

# LISTE FERMEE des noms que --fr-force accepte (P24-81) : (GUID majuscule, champ) -> la
# decision qui l'y met. Tout autre nom est un REFUS, avant toute lecture du registre et
# de la base. Une entree par ligne : la batterie de mutants en retire une entiere.
# - bloc « L'argumentation » : levier nomme ouvert par ai-01 le 27/11 (c.7218258887),
#   borne a cette seule cellule par l'arbitrage du 29/11 (c.7256008446, decision 2) ;
# - les deux cartes : decision de coordination du 02/12, revocable par l'owner — la page
#   passe tout de suite sur v2.1.0-review, le motif de la protection du 29/11 tombe ;
# - la base fr `Link` de W2-40 : decision d'ai-01 du 03/12 (c.7378251852, volet (a)),
#   revocable par l'owner — la pose attend l'essai a blanc de cet outil.
# En est SORTIE, le 02/01 : la base fr `Content` de W2-40 (857B89C4-AE62-4376-AC23-
# C728213800D9), entree par la meme decision du 03/12. Cette actu a ete enregistree
# depuis l'ecran d'edition du site : l'outil refuse sa fiche (FR_DEPLACEE) qu'on la nomme
# ou non, et une fiche deplacee se corrige par cet ecran, pas par l'outil (ai-01, #2847
# c.8290446788).
FR_FORCE_NAMES = {
    (PRESERVED_2181_GUID, PRESERVED_2181_FIELD): "#2181 c.7218258887 ; #2181 c.7256008446 (decision 2)",
    (DOWNLOAD_LIGHT_GUID, "Link"): "#135 c.7345303588 (decision de coordination du 02/12)",
    (DOWNLOAD_A0_GUID, "Link"): "#135 c.7345303588 (decision de coordination du 02/12)",
    (W2_40_LINK_GUID, "Link"): "#2173 c.7378251852 (decision d'ai-01 du 03/12)",
}


def read_registry(path=None) -> list[dict]:
    src = pathlib.Path(path) if path else REGISTRY
    with src.open("r", encoding="utf-8-sig", newline="") as h:
        return list(csv.DictReader(h))


import csv  # noqa: E402  (utilise par read_registry)


def build_plan(reg_rows: list[dict]) -> list[dict]:
    """Une entree de plan par cellule traductible non-vide du registre."""
    plan = []
    for r in reg_rows:
        guid = r["entity_guid"].upper()
        for lang in LANGS:
            val = r.get(lang, "")
            if val == "":
                continue
            plan.append({
                "app_id": int(r["app_id"]),
                "content_type": r["content_type"],
                "entity_guid": guid,
                "field": r["field"],
                "lang": lang,
                "value": val,
            })
    return plan


def build_fr_plan(reg_rows: list[dict]) -> list[dict]:
    """Une entree par cellule de BASE (colonne fr du registre) non vide.

    La base dim-0 est ce que sert la culture fr : la comparer, c'est verifier que la
    cible sert bien le francais du registre — condition pour que les 7 traductions
    ecrites traduisent le texte reellement servi (revue ai-01 c.7038852934).
    """
    plan = []
    for r in reg_rows:
        val = r.get("fr") or ""
        if val == "":
            continue
        plan.append({
            "app_id": int(r["app_id"]),
            "content_type": r["content_type"],
            "entity_guid": r["entity_guid"].upper(),
            "field": r["field"],
            "lang": "fr",
            "value": val,
        })
    return plan


def named_candidate(a: int, tgt: int, scored, common, n_guids: int) -> dict:
    """Candidat NOMME par --app-map (P24-67, arbitrage ai-01 c.7256010935).

    Nommer ne cree pas une identite. --app-map remplace le departage par le CONTENU
    pour une seule app du registre ; l'outil exige alors, sur les candidats MESURES
    (meme content type, GUIDs du registre portes par la cible) :

      G4  l'app nommee est candidate ET partage au moins un GUID avec l'app du
          registre — sinon le nom designe une app qui ne porte rien de ce qu'on
          veut ecrire ;
      G5  aucun autre candidat ne partage AUTANT de GUIDs — nommer ne departage
          pas une egalite : c'est la meme absence de marge que G2, seulement ecrite
          a la main par l'operateur. Le message dit si le rival en partage AUTANT
          ou PLUS (P24-68) : les deux ne se corrigent pas pareil — une egalite est
          une ambiguite, un depassement est un nom qui designe la mauvaise copie ;
      G6  (P24-68) un nom qui contredit un vainqueur que G2 aurait ACCEPTE — fr
          reconnu (> 0), avec marge — est refuse, et les deux apps sont nommees ;
          un nom identique au vainqueur passe. Sans G6, `--app-map` pouvait donner
          a une copie demo une app que le contenu designait deja sans ambiguite ;
      G3  (dans build_app_map, inchangee) la carte entiere reste injective.

    Rend l'entree de score du candidat nomme. `common` = {app candidate: nombre de
    GUIDs communs avec l'app du registre}.

    Portee du second motif de G4 (aucun GUID commun) : la requete de build_app_map
    filtre deja sur les GUIDs du registre, donc tout candidat SERVI par elle en
    partage au moins un — ce motif ne mord que si le filtre de cette requete change
    (ou sur des rangees qui ne viennent pas d'elle, comme le banc hors ligne).
    """
    by_app = {s["app"]: s for s in scored}
    if tgt not in by_app:
        raise SystemExit(f"REFUS (G4): app {a} — app cible nommee {tgt} n'est pas candidate "
                         f"(candidats {sorted(by_app)}) — nommer ne cree pas une identite")
    if common[tgt] == 0:
        raise SystemExit(f"REFUS (G4): app {a} — app cible nommee {tgt} sans aucun GUID commun "
                         f"avec l'app du registre ({n_guids} GUID(s) cote registre) — nommer "
                         f"ne cree pas une identite")
    rivaux = sorted(s["app"] for s in scored
                    if s["app"] != tgt and common[s["app"]] >= common[tgt])
    if rivaux:
        # « autant » (egalite) ou « plus » (depassement) : le spec dit les deux, et un
        # seul mot pour les deux envoyait l'operateur chercher une egalite la ou le nom
        # designait une copie plus pauvre que son rival (P24-68).
        plus_forts = [r for r in rivaux if common[r] > common[tgt]]
        comptes = ", ".join(f"{r} : {common[r]}" for r in rivaux)
        if plus_forts:
            detail = (f"{common[tgt]} GUID(s) avec le registre, PLUS qu'un autre candidat "
                      f"(GUID communs par rival : {comptes})")
            fin = "nommer ne rattrape pas un rival plus fort"
        else:
            detail = (f"{common[tgt]} GUID(s) avec le registre, autant qu'un autre candidat "
                      f"{rivaux}")
            fin = "nommer ne departage pas une egalite"
        raise SystemExit(f"REFUS (G5): app {a} — carte nommee sans marge : l'app {tgt} partage "
                         f"{detail} — {fin}: {scored}")
    # G6 (P24-68) : le nom contredit un departage par le contenu QUI AURAIT MARCHE.
    # scored est trie comme G2 le lit : [0] est son vainqueur. Si G2 l'aurait accepte
    # (fr reconnu, avec marge) et que le nom designe une AUTRE app, le nom n'est pas
    # un levier sur une ambiguite — c'est un choix contraire a la mesure. Un nom
    # identique au vainqueur n'est pas une contradiction : il passe.
    gagnant = scored[0]
    if (gagnant["app"] != tgt and gagnant["matched"] > 0
            and (len(scored) == 1 or scored[1]["matched"] < gagnant["matched"])):
        raise SystemExit(f"REFUS (G6): app {a} — le nom contredit le departage par le "
                         f"contenu : l'app cible nommee {tgt} n'est pas celle que G2 "
                         f"reconnait, l'app cible {gagnant['app']} (fr reconnu "
                         f"{gagnant['matched']}/{gagnant['cells_fr']}, avec marge) — "
                         f"nommer {gagnant['app']}, ou ne rien nommer: {scored}")
    return by_app[tgt]


def build_app_map(conn, reg_rows) -> dict:
    """Carte app_registre -> app de LA base cible, mesuree a chaque execution.

    Pourquoi : les AppId sont locaux a chaque base (M1 20/11 : le registre porte ceux
    de la preprod ; le staging, copie de prod, a sa propre numerotation — un app 2sxc
    n'a pas de GUID). Et un GUID d'entite N'IDENTIFIE PAS une entite : 64/65 GUIDs
    partages du perimetre existent dans PLUSIEURS apps, tous publies (copie demo
    d'une re-importation + copie configuree). Resoudre par GUID seul lit une copie
    au hasard ; resoudre par AppId du registre ne dit rien sur une autre base.

    Comment : pour chaque app du registre, les apps candidates de la cible sont
    celles qui portent ses GUIDs (meme nom de content type). Le departage se fait
    par le CONTENU : la copie reellement exportee dit 'fr' = colonne fr du registre
    pour la quasi-totalite de ses cellules ; la copie demo ne le dit jamais. Sur la
    preprod la carte est l'identite ; sur le staging elle mappe vers les apps de la
    copie de prod. Vainqueur sans marge => REFUS (arbitrage, pas de hasard).

    Carte NOMMEE (--app-map, P24-67) : une app du registre presente dans
    CURRENT_NAMED_APP_MAP n'est pas departagee par le contenu — la cible est celle que
    l'operateur a nommee, et l'outil exige qu'elle soit candidate, qu'elle partage au
    moins un GUID, et qu'aucun rival n'en partage autant (G4, G5 : named_candidate).
    G3 s'applique a la carte entiere, nommee ou non. Sans levier, ce qui suit ne
    change pas : la carte, la preuve imprimee et l'evidence sont celles d'avant.

    DEUX RANGEES DE FRANCAIS (W2-123). Le contenu fr d'une fiche enregistree depuis
    l'ecran d'edition du site a quitte la rangee sans langue pour celle de fr-FR : la
    lecture « sans langue seulement » ne reconnaissait plus ces cellules (mesure le 01/01
    sur la base servie, app 52 : 101 cellules reconnues sur 116 par l'outil d'avant, les
    15 autres deplacees ; 116 par celui-ci). Le francais se lit donc comme dans l'outil
    d'export : sur la rangee sans langue quand elle en porte un, sinon sur celle de
    fr-FR. La requete lit les deux rangees ; sans rangee fr-FR dans la cible, la preuve
    est octet pour octet celle d'avant. Avec elles, « fr reconnu » compte les cellules
    lues sur cette rangee, et la preuve en porte le nombre (`lus_sur_fr_fr`, cle absente
    sans elles).
    """
    per_app = {}  # app registre -> {"guids", "cts", "cells": [(guid, field, fr)]}
    for r in reg_rows:
        a = int(r["app_id"]); g = r["entity_guid"].upper()
        d = per_app.setdefault(a, {"guids": set(), "cts": set(), "cells": []})
        d["guids"].add(g); d["cts"].add(r["content_type"])
        if r.get("fr"):
            d["cells"].append((g, r["field"], r["fr"]))
    amap, evidence = {}, []
    named_map = CURRENT_NAMED_APP_MAP or {}
    for a, d in sorted(per_app.items()):
        in_g = ", ".join("'" + g + "'" for g in sorted(d["guids"]))
        cts = ", ".join("'" + c.replace("'", "''") + "'" for c in sorted(d["cts"]))
        # La rangee de BASE (sans langue, `vd.ValueId IS NULL`) et, depuis W2-123, la rangee
        # fr-FR. La cle de la dimension est comparee en minuscules dans la requete : la
        # casse ne doit pas dependre du classement de la base.
        vals = EXP.run_query(conn, f"""
SET NOCOUNT ON;
SELECT e.AppId AS app, CONVERT(nvarchar(64), e.EntityGuid) AS g, a.StaticName AS f,
       CONVERT(nvarchar(max), v.[Value]) AS val, dd.ExternalKey AS dext
FROM TsDynDataEntity e
JOIN TsDynDataContentType ct ON ct.ContentTypeId = e.ContentTypeId
JOIN TsDynDataValue v ON v.EntityId = e.EntityId
JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId AND a.TransDeletedId IS NULL
LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId
LEFT JOIN TsDynDataDimension dd ON dd.DimensionId = vd.DimensionId
WHERE e.TransDeletedId IS NULL AND (vd.ValueId IS NULL OR LOWER(dd.ExternalKey) = N'{FR_EXTERNAL_KEY}')
  AND ct.Name IN ({cts})
  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_g});
""")
        by_cand = {}  # app -> {(g, f): set(values)}  (rangee sans langue)
        fr_cand = {}  # app -> {(g, f): set(values)}  (rangee fr-FR : fiches deplacees)
        for r in vals:
            key = (r["g"].upper(), r["f"])
            cle = str(r.get("dext") or "").strip().casefold()
            if cle == FR_EXTERNAL_KEY:
                fr_cand.setdefault(int(r["app"]), {}).setdefault(key, set()).add(r["val"] or "")
            else:
                by_cand.setdefault(int(r["app"]), {}).setdefault(key, set()).add(r["val"] or "")
        # GUIDs communs de chaque candidat avec l'app du registre — intersection,
        # pas `overlap_guids` (qui compte les GUIDs portes par le candidat, sans
        # intersection avec ceux du registre). Mesure a part : `scored` reste la
        # structure imprimee par G2 et ecrite au rapport, octet pour octet.
        candidats = set(by_cand) | set(fr_cand)
        common = {cand: len(({g for g, _ in by_cand.get(cand, {})}
                             | {g for g, _ in fr_cand.get(cand, {})}) & d["guids"])
                  for cand in candidats}
        cells = d["cells"] or []
        scored = []
        lus_fr = {}  # app -> cellules reconnues par la seule rangee fr-FR
        for cand in sorted(candidats):
            kv = by_cand.get(cand, {})
            sur_fr = fr_cand.get(cand, {})
            matched = 0
            for (g, f, fr) in cells:
                valeurs = kv.get((g, f), set())
                if fr in valeurs:
                    matched += 1
                elif not any(valeurs) and fr in sur_fr.get((g, f), ()):
                    # La rangee sans langue ne porte rien (absente ou vide) : le francais
                    # de cette cellule se lit sur la rangee fr-FR.
                    matched += 1
                    lus_fr[cand] = lus_fr.get(cand, 0) + 1
            scored.append({"app": cand, "cells_fr": len(cells), "matched": matched,
                           "overlap_guids": len({g for g, _ in kv} | {g for g, _ in sur_fr})})
        scored.sort(key=lambda s: (-s["matched"], -s["overlap_guids"]))
        if not scored:
            raise SystemExit(f"REFUS: app {a} du registre introuvable sur la cible (aucun GUID reconnu)")
        if a in named_map:
            # Carte NOMMEE : les trois refus sont dans named_candidate (G4, G5) puis
            # G3, plus bas, sur la carte entiere. Les cles de preuve supplementaires
            # ne sont ajoutees QUE sur cette ligne, pour que la sortie d'un run sans
            # levier reste octet pour octet celle d'avant.
            win = named_candidate(a, named_map[a], scored, common, len(d["guids"]))
            amap[a] = win["app"]
            evidence.append({"registry_app": a, "target_app": win["app"],
                             "matched": f"{win['matched']}/{win['cells_fr']}",
                             "candidats": scored,
                             "nommee": f"--app-map {a}:{win['app']}",
                             "guids_communs": f"{common[win['app']]}/{len(d['guids'])}"}
                            | preuve_fr_fr(lus_fr, win["app"]))
            continue
        win = scored[0]
        # G2 (revue ai-01 c.7053569313) : un vainqueur sans marge = un choix au hasard.
        # - matched == 0 : le contenu n'a rien departage (candidat sans fr reconnu, ou
        #   app du registre sans cellule fr) — la carte ne dit rien, on refuse.
        # - 2e candidat a matched == vainqueur : plus de marge. L'overlap de GUIDs ne
        #   departage plus rien (deux copies du meme gabarit sevent les memes GUIDs) :
        #   on refuse au lieu de trancher par un tie-break silencieux.
        if win["matched"] == 0:
            raise SystemExit(f"REFUS (G2): app {a} — aucun contenu fr reconnu chez le "
                             f"candidat vainqueur: {scored}")
        if len(scored) > 1 and scored[1]["matched"] >= win["matched"]:
            raise SystemExit(f"REFUS (G2): app {a} — vainqueur sans marge "
                             f"({win['matched']} contre {scored[1]['matched']}): {scored}")
        amap[a] = win["app"]
        evidence.append({"registry_app": a, "target_app": win["app"],
                         "matched": f"{win['matched']}/{win['cells_fr']}",
                         "candidats": scored}
                        | preuve_fr_fr(lus_fr, win["app"]))
    # G3 (revue ai-01 c.7053569313) : carte non injective — deux apps du registre
    # vers la meme app cible. Les cles (app, guid) du plan se confondraient et les
    # memes entites seraient ecrites sous deux identites : carte cassee, pas un mapping.
    seen_target = {}
    for a_src, a_tgt in sorted(amap.items()):
        if a_tgt in seen_target:
            raise SystemExit(f"REFUS (G3): carte non injective — apps {seen_target[a_tgt]} "
                             f"et {a_src} du registre toutes deux mappees vers l'app cible {a_tgt}")
        seen_target[a_tgt] = a_src
    return {"map": amap, "evidence": evidence}


def print_app_map(evidence) -> None:
    """Imprime la carte : une ligne par app du registre, avec ses marges.

    Une app resolue par --app-map est imprimee « carte NOMMEE », avec le compte de
    GUID communs : c'est un nom VERIFIE, pas une mesure de contenu — sa ligne ne
    doit pas se lire comme les autres (arbitrage ai-01 c.7256010935).
    """
    print("carte d'apps (registre -> cible, mesuree a l'execution) :")
    for e in evidence:
        cands = ", ".join(f"{c['app']}:{c['matched']}/{c['cells_fr']}" for c in e["candidats"])
        if e.get("nommee"):
            print(f"  app {e['registry_app']} -> {e['target_app']} "
                  f"(carte NOMMEE {e['nommee']} ; GUID communs {e['guids_communs']} ; "
                  f"fr reconnu {e['matched']} ; candidats {cands})")
            ligne_lus_sur_fr_fr(e)
            continue
        print(f"  app {e['registry_app']} -> {e['target_app']} "
              f"(fr reconnu {e['matched']} ; candidats {cands})")
        ligne_lus_sur_fr_fr(e)


def ligne_lus_sur_fr_fr(e) -> None:
    """W2-123 : autant de cellules fr reconnues par la seule rangee fr-FR — des fiches
    enregistrees depuis l'ecran d'edition du site, que l'outil refuse d'ecrire
    (FR_DEPLACEE). Rien n'est imprime sans elles : la carte est celle d'avant."""
    if e.get("lus_sur_fr_fr"):
        print(f"    dont {e['lus_sur_fr_fr']} lue(s) sur la rangee fr-FR (fiches "
              f"enregistrees depuis l ecran d edition du site)")


def preuve_fr_fr(lus_fr, app) -> dict:
    """Cle de preuve `lus_sur_fr_fr` (W2-123) : absente quand l'app n'a reconnu aucune
    cellule par la rangee fr-FR — la preuve d'un run sans fiche deplacee est celle d'avant."""
    return ({"lus_sur_fr_fr": lus_fr[app]}
            if app in lus_fr else {})


def resolve_target(conn, reg_rows):
    """Mesure la carte d'apps, l'IMPRIME, puis lit la cible (P23-27, c.7057778259).

    L'ordre est volontaire : fetch_target peut refuser (G1, dimension absente) et le
    dry-run s'arrete la. La carte est la seule piece qui dit quelle app de la cible
    joue le role de chaque app du registre ; imprimee apres la lecture, un refus se
    lit sur des numeros d'app dont rien n'etablit qu'ils sont les bons.
    """
    info = build_app_map(conn, reg_rows)
    print_app_map(info["evidence"])
    return info, fetch_target(conn, info["map"])


def g1_entity_ids(conn, in_apps, in_guids) -> dict:
    """EntityId vivants par paire (app, GUID), pour NOMMER le refus G1 (nit po-2024).

    Meme fragment FROM..WHERE que la requete de comptage, sans jointure : les ids
    listes sont exactement ceux qu'elle a comptes. Un JOIN ajoute ici change les
    lignes lues sans toucher au WHERE — la garde R4 compare donc a partir de FROM
    (`tools/test_458-eav-reinject-guards.py`). Aide au debogage seulement — si cette
    lecture echoue, le refus tombe quand meme, sans les ids : la garde est le refus,
    pas la liste.
    """
    try:
        rows = EXP.run_query(conn, f"""
SET NOCOUNT ON;
SELECT e.AppId AS app, CONVERT(nvarchar(64), e.EntityGuid) AS g, e.EntityId AS eid
FROM TsDynDataEntity e
WHERE e.TransDeletedId IS NULL AND e.AppId IN ({in_apps})
  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids});
""")
    except Exception as exc:  # noqa: BLE001 — le REFUS (G1) ne depend d'aucune lecture
        print(f"G1: EntityId non listes ({type(exc).__name__}: {exc}) — le refus tient.")
        return {}
    out = {}
    for r in rows:
        out.setdefault((int(r["app"]), str(r["g"]).upper()), set()).add(int(r["eid"]))
    return out


def g1_pair_detail(dup_row, ids_by_pair) -> str:
    """Une paire refusee par G1, avec ses EntityId quand ils ont pu etre relus."""
    key = (int(dup_row["app"]), str(dup_row["g"]).upper())
    ids = sorted(ids_by_pair.get(key, ()))
    base = f"app {dup_row['app']} {key[1]} ({dup_row['n']} entites"
    if not ids:
        return base + ", EntityId non listes)"
    listed = "/".join(str(i) for i in ids)
    moved = "" if len(ids) == int(dup_row["n"]) else ", la base a bouge entre les deux lectures"
    return base + f", EntityId {listed}{moved})"


def fetch_target(conn, app_map) -> dict:
    """Lit la base cible : dimensions, valeurs existantes du perimetre, contenu preserve."""
    # La meme culture existe dans plusieurs zones 2sxc (zone 2 = defaut DNN, zone 3 =
    # apps Argumentum). Les docs d'injection (app 59/35, inject42) utilisent les dims
    # 7-13 = zone 3. On resout la dimension PAR ZONE : la zone de l'app DE LA CIBLE
    # (carte d'apps), mesuree sur TsDynDataApp.ZoneId. Ne jamais prendre le premier
    # en-US venu. Les cles de resolution portent l'app CIBLE : (app, guid, champ, dim)
    # — un GUID seul ne suffit pas (M1 20/11 : copies demo/configuree par app).
    app_ids = sorted(set(app_map.values()))
    in_apps = ", ".join(str(a) for a in app_ids)
    zones = EXP.run_query(conn,
        f"SET NOCOUNT ON; SELECT AppId AS app, ZoneId AS zone FROM TsDynDataApp WHERE AppId IN ({in_apps});")
    app_zone = {int(r["app"]): int(r["zone"]) for r in zones}
    zone_ids = sorted(set(app_zone.values()))
    in_zones = ", ".join(str(z) for z in zone_ids)
    dimrows = EXP.run_query(conn,
        "SET NOCOUNT ON; SELECT DimensionId AS id, ExternalKey AS ext, ZoneId AS zone "
        f"FROM TsDynDataDimension WHERE ZoneId IN ({in_zones}) AND Active = 1;")
    ext_by_lang = {v: k for k, v in EXP.DIM_EXTERNAL_KEY.items()}  # 'en-US'->'en'
    zone_lang_dim = {}  # (zone, lang) -> DimensionId
    for r in dimrows:
        ext = r["ext"]
        if ext in ext_by_lang:
            zone_lang_dim[(int(r["zone"]), ext_by_lang[ext])] = int(r["id"])
    lang_dim_by_app = {}  # app -> {lang: DimensionId}
    for app, zone in app_zone.items():
        m = {}
        for lang in LANGS:
            d = zone_lang_dim.get((zone, lang))
            if d is None:
                raise SystemExit(f"dimension {lang} absente de la zone {zone} (app {app})")
            m[lang] = d
        lang_dim_by_app[app] = m
    # Le francais d'une fiche enregistree depuis l'ecran d'edition du site vit sur la
    # rangee de la dimension fr-FR de la zone de l'app (W2-123). Dimension resolue par
    # ZONE, comme les 7 autres ; sa cle est comparee sans tenir compte de la casse. Absente
    # de la zone : None, et aucune fiche ne peut etre lue comme deplacee.
    fr_dim_by_app = {}  # app -> DimensionId de fr-FR dans la zone de l'app (None si absente)
    for app, zone in app_zone.items():
        fr_dim_by_app[app] = next((int(r["id"]) for r in dimrows
                                   if int(r["zone"]) == zone
                                   and str(r["ext"]).strip().casefold() == FR_EXTERNAL_KEY), None)

    guids = sorted({p["entity_guid"] for p in CURRENT_PLAN}
                   | {p["entity_guid"] for p in CURRENT_FR_PLAN})
    in_guids = ", ".join("'" + g + "'" for g in guids)
    # G1 (revue ai-01 c.7053569313) : une paire (app cible, GUID) qui designe plus
    # d'une entite vivante. M1 a mesure le cas (1 GUID sur 65 porte deux entites dans
    # la MEME app) : les valeurs des deux entites se melangeraient sous une meme cle
    # et le writer prendrait la premiere ligne. Requete dediee sur TsDynDataEntity —
    # sans jointure sur les valeurs, une entite sans valeur compte aussi.
    dup = EXP.run_query(conn, f"""
SET NOCOUNT ON;
SELECT e.AppId AS app, CONVERT(nvarchar(64), e.EntityGuid) AS g,
       COUNT(DISTINCT e.EntityId) AS n
FROM TsDynDataEntity e
WHERE e.TransDeletedId IS NULL AND e.AppId IN ({in_apps})
  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids})
GROUP BY e.AppId, CONVERT(nvarchar(64), e.EntityGuid)
HAVING COUNT(DISTINCT e.EntityId) > 1;
""")
    if dup:
        # Nit po-2024 (c.7057778259) : nommer les EntityId, pas seulement leur nombre
        # (demande ai-01 c.7053569313, « liste les paires et leurs ids »). Le refus est
        # deja decide ci-dessus : cette seconde lecture ne fait que le rendre lisible.
        ids = g1_entity_ids(conn, in_apps, in_guids)
        detail = "; ".join(g1_pair_detail(d, ids) for d in dup)
        raise SystemExit(f"REFUS (G1): paire(s) (app, guid) multi-entites sur la cible: {detail}")
    sql = f"""
SET NOCOUNT ON;
SELECT e.AppId AS app,
       CONVERT(nvarchar(64), e.EntityGuid) AS entity_guid,
       e.EntityId AS entity_id,
       a.StaticName AS field,
       vd.DimensionId AS dimension_id,
       v.ValueId AS vid,
       CONVERT(nvarchar(max), v.Value) AS val
FROM TsDynDataEntity e
JOIN TsDynDataContentType ct ON ct.ContentTypeId = e.ContentTypeId
JOIN TsDynDataValue v ON v.EntityId = e.EntityId
JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId AND a.TransDeletedId IS NULL
LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId
WHERE e.TransDeletedId IS NULL
  AND e.AppId IN ({in_apps})
  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids})
  AND ct.Name NOT IN ('RawData')
ORDER BY app, entity_guid, field, dimension_id, vid;
"""
    rows = EXP.run_query(conn, sql)
    # index: (app CIBLE, GUID, field, dimId-or-0) -> value
    # La resolution par (app, guid) elimine les copies demo/configuree qui partagent
    # un GUID (M1 20/11 : 64/65 GUIDs partages, tous publies — l'app vient de la
    # carte build_app_map, departagee par le contenu). Au sein d'UNE entite, le tri
    # vid croissant + dernier-gagnant garde le ValueId MAX si une (entite, attr, dim)
    # portait plusieurs rangees — determinisme, pas une regle de resolution.
    existing = {}
    existing_vid = {}  # meme cle -> ValueId (le MAX d'une (entite, attr, dim) : dernier-gagnant)
    # Cles dont la valeur lue est SQL NULL. `existing` rend NULL comme "" (`row["val"] or
    # ""`) et ne permet donc pas de les distinguer d'une chaine vide — or l'apply refuse
    # l'un et ecrit l'autre (P24-76). Meme dernier-gagnant que `existing` : une rangee
    # non NULL sous la meme cle efface le NULL d'une rangee anterieure.
    null_base = set()
    entities = {}
    for row in rows:
        a = int(row["app"]); g = row["entity_guid"].upper()
        entities[(a, g)] = int(row["entity_id"])
        dim = int(row["dimension_id"]) if str(row["dimension_id"]).strip() not in ("", "None") else 0
        existing[(a, g, row["field"], dim)] = row["val"] or ""
        if row["val"] is None:
            null_base.add((a, g, row["field"], dim))
        else:
            null_base.discard((a, g, row["field"], dim))
        vid = str(row.get("vid", "")).strip()
        if vid not in ("", "None"):
            existing_vid[(a, g, row["field"], dim)] = int(vid)
        else:
            # Meme dernier-gagnant que `existing` : une ligne SANS vid ne laisse pas
            # sous la cle l'id d'une ligne anterieure — ce serait l'id d'une AUTRE valeur.
            existing_vid[(a, g, row["field"], dim)] = None
    # `existing_vid` (P24-81) renseigne la sauvegarde d'avant d'une base fr nommee
    # (la valeur d'avant d'une CARTE l'a rendue necessaire : la sauvegarde enregistrait la
    # rangee du bloc pour toute base nommee). Ce n'est pas une epingle : le writer choisit
    # et verifie SA rangee in-tx, sous verrou.
    return {"lang_dim_by_app": lang_dim_by_app, "existing": existing, "entities": entities,
            "existing_vid": existing_vid, "null_base": null_base,
            "fr_dim_by_app": fr_dim_by_app}


def preservation_probe(conn, app_map=None) -> dict:
    """Capture l'etat du contenu preserve (AVANT et APRES doivent etre identiques).

    Resolution par (app, GUID) + champ + dimension de base, JAMAIS par ValueId : les
    ValueId ne survivent pas a une copie de base, et 27942 sur la preprod peut designer
    autre chose sur le staging. L'app vient de la carte mesuree — un GUID seul peut
    vivre dans plusieurs apps (M1 20/11). Le ValueId REELLEMENT trouve est rapporte,
    mais n'est pas l'identite.
    """
    app_2181 = None
    apps_2182: list[int] = []
    if app_map:
        for p in CURRENT_PLAN + CURRENT_FR_PLAN:
            if p["entity_guid"] == PRESERVED_2181_GUID and p["field"] == PRESERVED_2181_FIELD:
                app_2181 = app_map[p["app_id"]]
            if p["entity_guid"] in set(NEWS_2182_GUIDS):
                apps_2182.append(app_map[p["app_id"]])
        apps_2182 = sorted(set(apps_2182))
    out = {}
    r1 = EXP.run_query(conn,
        "SET NOCOUNT ON; SELECT TOP 1 v.ValueId AS vid, "
        "CONVERT(nvarchar(max), v.Value) AS val "
        "FROM TsDynDataValue v "
        "JOIN TsDynDataEntity e ON e.EntityId = v.EntityId "
        "JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId "
        "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId "
        f"WHERE CONVERT(nvarchar(64), e.EntityGuid) = '{PRESERVED_2181_GUID}' "
        f"  AND a.StaticName = '{PRESERVED_2181_FIELD}' "
        + (f"  AND e.AppId = {app_2181} " if app_2181 else "")
        + "  AND vd.ValueId IS NULL "
        "ORDER BY v.ValueId DESC;")  # ValueId MAX = determinisme au sein de l'entite epinglee
    out["block_2181"] = [{
        "value_id": int(x["vid"]),
        "len": len(x["val"] or ""),
        # Empreinte du CONTENU (pas de la longueur seule) : deux textes de meme
        # longueur ne passent plus. UTF-16-LE = encodage natif nvarchar, ce que
        # HASHBYTES aurait hashe cote SQL — sans sa limite de 8000 octets.
        "sha256": hashlib.sha256((x["val"] or "").encode("utf-16-le")).hexdigest(),
        "value": x["val"] or "",
    } for x in r1]
    in_guids = ", ".join("'" + g + "'" for g in NEWS_2182_GUIDS)
    in_apps_2182 = (", ".join(str(a) for a in apps_2182)) if apps_2182 else None
    r2 = EXP.run_query(conn,
        "SET NOCOUNT ON; SELECT CONVERT(nvarchar(64), e.EntityGuid) AS g, e.EntityId AS id "
        f"FROM TsDynDataEntity e WHERE CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids})"
        + (f" AND e.AppId IN ({in_apps_2182})" if in_apps_2182 else "") + ";")
    out["news_2182"] = sorted(
        ({"guid": x["g"].upper(), "entity_id": int(x["id"])} for x in r2),
        key=lambda d: d["guid"])
    return out


def fr_deplacee(target, ta, g, field) -> tuple:
    """Le francais d'une fiche « au francais deplace » (W2-123) : (sur_fr, deplacee, dim0).

    - sur_fr   = ce que porte la rangee fr-FR de la zone de l'app ("" si rien, ou si la
                 zone n'a pas de dimension fr-FR) ;
    - deplacee = True quand l'outil refuse d'ecrire cette cellule : la rangee fr-FR porte
                 un francais et la rangee sans langue n'en porte pas (absente ou vide) —
                 ou bien elle en porte un AUTRE (deux francais differents : lequel le site
                 rend n'a pas ete mesure, l'outil ne choisit pas) ;
    - dim0     = ce que porte la rangee sans langue : "absente", "vide", "NULL" ou
                 "pleine". NULL reste dit NULL (P24-76) : la mesure du 01/01 n'en a
                 trouve aucun dans le perimetre, la regle ne le confond pas avec vide.

    Hors fiche deplacee, la lecture est celle d'avant W2-123, a la ligne pres : la base fr
    est la valeur de la rangee sans langue (FR_SAME, FR_DRIFT…). Le rang du francais sur
    la rangee fr-FR n'est pas une epingle : c'est la mesure de la cible a l'instant du
    dry-run. Une cible sans dimension fr-FR dans la zone de l'app ne declare aucune fiche
    deplacee — y compris une cible lue qui ne porte pas la cle `fr_dim_by_app`.
    """
    existing = target["existing"]
    base = existing.get((ta, g, field, 0))
    dim_fr = (target.get("fr_dim_by_app") or {}).get(ta)
    sur_fr = (existing.get((ta, g, field, dim_fr)) or "") if dim_fr is not None else ""
    if base is None:
        return (sur_fr, bool(sur_fr), "absente")
    if (ta, g, field, 0) in (target.get("null_base") or set()):
        return (sur_fr, bool(sur_fr), "NULL")
    if base == "":
        return (sur_fr, bool(sur_fr), "vide")
    return (sur_fr, bool(sur_fr) and sur_fr != base, "pleine")


def compute_fr_actions(fr_plan, target, app_map, excludes: set, named=frozenset()) -> list[dict]:
    """Classe chaque cellule de base fr du registre contre la cible.

    FR_SAME       base cible == fr du registre (rien a faire)
    FR_DRIFT      les deux differents -> REECRITURE en --apply. La base peut etre VIDE
                  (chaine de longueur 0, non NULL) : l'apply l'ecrit. NULL n'est pas
                  VIDE, c'est FR_NULL.
    FR_FORCE      comme FR_DRIFT, mais NOMMEE par --fr-force (P24-54) : reecrite sous
                  la discipline de --force (une rangee, comparaison ordinale in-tx)
    FR_EXCLUDED   exclue explicitement (defaut : bloc #2181, prod en avance)
    FR_DB_LOCAL   reference adam 'file:NNN' divergente -> JAMAIS ecrite (voir ci-dessous)
    FR_DEPLACEE   fiche au francais deplace sur la rangee fr-FR (W2-123) -> refuse
                  l'apply, en nommant la fiche ; `db_value` = le francais lu sur la
                  rangee fr-FR, `dim0` = ce que porte la rangee sans langue
    FR_MISSING    aucune valeur de base sur la cible -> refuse l'apply
    FR_NULL       base lue NULL -> refuse l'apply (« la base fr est NULL (le dry-run l'a
                  lue comme vide) ») ; le dry-run la refuse DES MAINTENANT, avec ce motif
                  (P24-76) : sans cette classe il promettait une reecriture que l'apply
                  refuse. NULL est distinct de "" (voir fetch_target).

    `named` = les cles (GUID majuscule, champ) que --fr-force designe. Sans elles, la
    classification est celle d'avant P24-54, a la ligne pres.
    """
    existing = target["existing"]
    null_base = target["null_base"]
    actions = []
    for p in fr_plan:
        g, field = p["entity_guid"], p["field"]
        ta = app_map[p["app_id"]]
        base = existing.get((ta, g, field, 0))
        sur_fr, deplacee, dim0 = fr_deplacee(target, ta, g, field)
        if deplacee:
            # Refuse AVANT l'exclusion et avant la nomination : un reglage qui dit « n'ecris
            # pas cette base » ne dit pas que l'outil sait lire cette fiche. `db_value` =
            # le francais de la rangee fr-FR : c'est lui que l'operateur compare au
            # registre (quand la rangee sans langue est pleine, elle en porte un AUTRE,
            # dit par `dim0`).
            actions.append({**p, "op": "FR_DEPLACEE", "db_value": sur_fr,
                            "dim0": dim0,
                            "fr_dim": (target.get("fr_dim_by_app") or {}).get(ta),
                            "target_app": ta})
        elif base is None:
            actions.append({**p, "op": "FR_MISSING"})
        elif (g, field) in excludes:
            actions.append({**p, "op": "FR_EXCLUDED", "db_value": base})
        elif base == p["value"]:
            actions.append({**p, "op": "FR_SAME"})
        elif p["value"].startswith("file:"):
            # Les references 'file:NNN' sont des ids ADAM LOCAUX A LA BASE : le
            # meme numero ne designe pas le meme fichier d'une base a l'autre.
            # Une reecriture cross-base (registre preprod -> staging) pointerait
            # le staging vers les fichiers d'une autre base. Garde structurelle,
            # pas une politique : jamais ecrit, toujours rapporte.
            actions.append({**p, "op": "FR_DB_LOCAL", "db_value": base})
        elif (ta, g, field, 0) in null_base:
            # Base NULL, pas vide : l'apply refuse de la reecrire (FR_UPDATE) comme de
            # l'ecraser nommement (FR_FORCE exige `$null -ne $cur`). Le dry-run refuse
            # ici, avec ce motif — sinon il annonce une reecriture qui n'aura pas lieu.
            actions.append({**p, "op": "FR_NULL", "db_value": base})
        else:
            op = "FR_FORCE" if (g.upper(), field) in named else "FR_DRIFT"
            actions.append({**p, "op": op, "db_value": base, "target_app": ta})
    return actions


def fr_report(fr_actions) -> list[dict]:
    """Liste des cellules FR_DRIFT : GUID court, ContentType.champ, longueurs."""
    return [{
        "guid8": a["entity_guid"][:8],
        "key": f"{a['entity_guid']}/{a['field']}",
        "content_type": a["content_type"],
        "field": a["field"],
        "len_base": len(a["db_value"]),
        "len_registre": len(a["value"]),
    } for a in fr_actions if a["op"] == "FR_DRIFT"]


def fr_named_report(fr_actions) -> list[dict]:
    """Liste des cellules FR_FORCE (--fr-force) : meme forme que le rapport FR_DRIFT.

    Le GUID est COMPLET : la ligne est ce que l'operateur relit avant de nommer la base.
    """
    return [{
        "guid": a["entity_guid"],
        "key": f"{a['entity_guid']}/{a['field']}",
        "content_type": a["content_type"],
        "field": a["field"],
        "len_base": len(a["db_value"]),
        "len_registre": len(a["value"]),
    } for a in fr_actions if a["op"] == "FR_FORCE"]


def compute_actions(plan, target, app_map, allow_preserved=False, force=None):
    """Classe chaque cellule du plan (voir PERIMETRE, en tete). `force` est l'ensemble
    des cles (GUID majuscule, champ, langue) nommees par --force : elles seules quittent
    CONFLICT pour FORCE ; un conflit non nomme reste CONFLICT, donc refuse."""
    existing = target["existing"]
    lang_dim_by_app = target["lang_dim_by_app"]
    force = force or frozenset()
    actions = []
    for p in plan:
        g, field, lang = p["entity_guid"], p["field"], p["lang"]
        if g == PRESERVED_2181_GUID and field == PRESERVED_2181_FIELD and not allow_preserved:
            # Les traductions derivent du texte preprod (4421c) ; la base servie en porte un
            # plus long (6709c). Ecrire ici accouplerait un FR long a des traductions courtes.
            actions.append({**p, "op": "SKIP_PRESERVED_2181"})
            continue
        ta = app_map[p["app_id"]]
        dim = lang_dim_by_app[ta][lang]
        base = existing.get((ta, g, field, 0))
        sur_fr, deplacee, dim0 = fr_deplacee(target, ta, g, field)
        if deplacee:
            # Fiche au francais deplace (W2-123) : sa base n'est pas la ou le writer cherche
            # une rangee sans langue, et la traduction n'a pas sa base comparee. Refusee,
            # nommee — pas rangee parmi les cibles manquantes. `db_value` = le francais de
            # la rangee fr-FR.
            actions.append({**p, "op": "DEPLACEE", "db_value": sur_fr, "dim0": dim0,
                            "fr_dim": (target.get("fr_dim_by_app") or {}).get(ta),
                            "target_app": ta})
            continue
        if base is None:
            actions.append({**p, "op": "MISSING_ENTITY_OR_FIELD"})
            continue
        cur = existing.get((ta, g, field, dim))
        if cur is None:
            actions.append({**p, "op": "INSERT", "dim": dim, "target_app": ta})
        elif cur == "":
            actions.append({**p, "op": "UPDATE", "dim": dim, "target_app": ta})
        elif cur == p["value"]:
            actions.append({**p, "op": "SKIP_SAME", "dim": dim})
        elif (g.upper(), field, lang) in force:
            # Ecrasement NOMME (P24-32) : les deux cotes pleins, la cellule designee une a une.
            # La valeur cible voyage avec l'action : sauvegarde AVANT, comparaison in-tx.
            actions.append({**p, "op": "FORCE", "dim": dim, "target_app": ta, "db_value": cur})
        else:
            actions.append({**p, "op": "CONFLICT", "dim": dim, "db_value": cur})
    return actions


# Une cle --force est (GUID complet, champ, langue). GUID COMPLET, pas le prefixe de 8
# dont l'outil se sert pour ECRIRE ses rapports : un prefixe n'est pas un identifiant
# (145 GUIDs distincts, 145 prefixes distincts au registre le 24/11 — un etat mesure,
# pas une promesse du registre).
FORCE_GUID_RE = re.compile(r"^[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}$")
# Un AppId de --app-map (P24-67) : chiffres ASCII, rien d'autre (pas de signe, pas de
# zero de tete — `48` s'ecrit `48`).
APP_MAP_ID_RE = re.compile(r"^(?:0|[1-9][0-9]*)$")
WRITE_OPS = ("INSERT", "UPDATE", "FORCE")


def parse_force(item: str):
    """`GUID:CHAMP:LANGUE` -> cle normalisee (GUID majuscule, champ, langue), sinon None."""
    parts = item.split(":")
    if len(parts) != 3 or not parts[1] or parts[2] not in LANGS:
        return None
    if not FORCE_GUID_RE.match(parts[0].upper()):
        return None
    return (parts[0].upper(), parts[1], parts[2])


def force_key(action) -> tuple:
    return (action["entity_guid"].upper(), action["field"], action["lang"])


def unmatched_force(actions, force_keys) -> list:
    """Les cles --force qui ne designent AUCUNE cellule classee du plan : faute de frappe."""
    seen = {force_key(a) for a in actions}
    return sorted(k for k in force_keys if k not in seen)


def planned_writes(actions) -> list:
    """Les actions que le writer executera : jamais un CONFLICT, jamais un MISSING."""
    return [a for a in actions if a["op"] in WRITE_OPS]


# ---------------------------------------------------------------------------
# Perimetre borne (#2181, W2-14) : `--only-cell GUID:CHAMP:LANGUE`, cumulable.
#
# Une seule passe d'ecriture refusait tant qu'UNE cellule du registre etait en
# conflit, meme hors du lot : la garde `conflits or cibles manquantes` lit le plan
# ENTIER. Le mode borne resserre l'ECRITURE sur les cellules nommees — et rien
# d'autre : la carte d'apps, la lecture de la cible (G1) et la preservation sont
# mesurees sur le registre COMPLET, comme sans `--only-cell` (une carte mesuree
# sur un registre tranche perd sa marge : G2 refuserait un vainqueur a egalite).
# ---------------------------------------------------------------------------
# Ops d'une cellule NOMMEE qu'un reglage par defaut ecarte de l'ecriture. En mode
# borne chaque action vient d'un nom explicite : l'operateur croit avoir demande
# l'ecriture de cette cellule, et le run n'ecrirait rien — d'ou le refus.
SCOPED_NO_WRITE_OPS = ("SKIP_PRESERVED_2181", "FR_DB_LOCAL")
# FR_EXCLUDED a part : ce n'est pas un oubli de reglage, c'est la POLITIQUE de base
# fr (bloc #2181 preserve par arbitrage du 20/11, ou --fr-exclude). Le mode a blanc
# doit pouvoir la MONTRER — W2-09 demande un mode a blanc borne aux 11 cellules
# « dont le francais » : refuser le dry-run rendrait cette passe impossible.
# `--apply`, lui, refuse. Un seul levier leve l'exclusion, et pour un seul nom — la
# base fr du bloc, par `--fr-force` (P24-54).
SCOPED_POLICY_OPS = ("FR_EXCLUDED",)
NO_WRITE_HINTS = {
    "SKIP_PRESERVED_2181": " (ajouter --include-preserved-2181)",
    "FR_DB_LOCAL": " (reference file:NNN locale a la base — jamais ecrite : retirer ce nom)",
}


def parse_only_cell(item: str):
    """`GUID:CHAMP:LANGUE` -> cle normalisee (GUID majuscule, champ, langue), sinon None.

    MEME validateur que `--force` (FORCE_GUID_RE) : GUID COMPLET, casse indifferente,
    normalise en majuscules. Deux validateurs voisins pour la meme forme de cle
    finiraient par diverger sur un cas limite. Langue : l'une des 7 traduites, ou `fr`
    pour la cellule de BASE (dim-0). Le champ est pris tel quel : c'est le StaticName
    du schema, compare a l'identique.
    """
    parts = item.split(":")
    if len(parts) != 3 or not parts[1]:
        return None
    if parts[2] not in LANGS and parts[2] != "fr":
        return None
    if not FORCE_GUID_RE.match(parts[0].upper()):
        return None
    return (parts[0].upper(), parts[1], parts[2])


def parse_fr_force(item: str):
    """`GUID:CHAMP` -> cle normalisee (GUID majuscule, champ), sinon None.

    MEME validateur de GUID que --force et --only-cell (FORCE_GUID_RE) : GUID COMPLET,
    casse indifferente. Le champ est pris tel quel : c'est le StaticName du schema,
    compare a l'identique. La forme d'un nom est une ; ce qu'il designe, c'est a
    main() de le dire — et --fr-force n'accepte que la liste fermee FR_FORCE_NAMES
    (P24-54, P24-81).
    """
    parts = item.split(":")
    if len(parts) != 2 or not parts[1]:
        return None
    if not FORCE_GUID_RE.match(parts[0].upper()):
        return None
    return (parts[0].upper(), parts[1])


def parse_app_map(item: str):
    """`APP_REGISTRE:APP_CIBLE` -> (int, int), sinon None.

    Les AppId sont des entiers, locaux a chaque base : ni GUID ni champ ici. Chiffres
    ASCII seulement — un AppId n'a pas deux ecritures, et `isdigit()` accepterait des
    chiffres non ASCII qu'aucune colonne de la base ne rend.
    """
    parts = item.split(":")
    if len(parts) != 2 or not all(APP_MAP_ID_RE.match(p) for p in parts):
        return None
    return int(parts[0]), int(parts[1])


def scope_plan(plan, fr_plan, only: set):
    """Borne les deux plans aux cellules nommees ; rend (plan, fr_plan, inconnues).

    `inconnues` = les noms qui ne designent aucune cellule des deux plans. Une faute
    de frappe y aboutit : un perimetre borne a rien s'ecrirait « plan coherent ».
    """
    known = {(p["entity_guid"].upper(), p["field"], p["lang"]) for p in plan}
    known |= {(p["entity_guid"].upper(), p["field"], "fr") for p in fr_plan}
    inconnues = sorted(k for k in only if k not in known)
    kept = [p for p in plan if (p["entity_guid"].upper(), p["field"], p["lang"]) in only]
    kept_fr = [p for p in fr_plan if (p["entity_guid"].upper(), p["field"], "fr") in only]
    return kept, kept_fr, inconnues


def named_cells_not_written(actions, fr_actions) -> list[dict]:
    """Les actions du perimetre borne qu'un reglage ecarterait de l'ecriture."""
    return [a for a in list(actions) + list(fr_actions) if a["op"] in SCOPED_NO_WRITE_OPS]


def named_cells_policy(actions, fr_actions) -> list[dict]:
    """Les cellules nommees que la politique de base fr tient hors ecriture."""
    return [a for a in list(actions) + list(fr_actions) if a["op"] in SCOPED_POLICY_OPS]


FR_REPORT_NAME = "fr-drift-report.json"

# Ce que le rapport FR decrit (P24-71, lecture du merger de #2449, c.7311286113) : le PLAN
# mesure au dry-run. En --apply il est ecrit apres les refus et AVANT la transaction — un
# ROLLBACK du writer laisse donc ce fichier intact, avec ses listes. Il ne dit pas si
# l'ecriture a eu lieu : le resultat se lit dans la sortie de l'outil.
NATURE_RAPPORT_FR = ("PLAN mesure au dry-run. En --apply, ce rapport est ecrit AVANT la "
                     "transaction : il ne dit pas si elle a ete commise — le resultat est dans "
                     "la sortie de l'outil (COMMIT OK, ou ROLLBACK et son motif)")

# Motif du refus d'une base NULL, ecrit UNE fois : c'est le texte que l'apply leve dans
# son ROLLBACK (branche FR_UPDATE du writer), et le dry-run doit le dire pareil (P24-76).
FR_NULL_REASON = "la base fr est NULL (le dry-run l'a lue comme vide) - ROLLBACK"


def repo_root_of(script_file):
    """Racine du depot portant le script : premier ancêtre (lui-même compris) qui contient
    un `.git`. None hors depot (copie du tool seule)."""
    here = pathlib.Path(script_file).resolve().parent
    for anc in [here, *here.parents]:
        if (anc / ".git").exists():
            return anc
    return None


def resolve_fr_report(fr_report, report_dir, backup_dir, repo_root="_script"):
    """Chemin du rapport FR, ou None quand aucun dossier ne le porte (P24-70).

    Par ordre : `--fr-report` s'il est donne ; sinon `<--report-dir ou --backup-dir> /
    fr-drift-report.json`. Plus jamais le repertoire courant, qui etait le defaut : un
    essai lance depuis la racine du depot y laissait un fichier non suivi, que git
    n'ignore pas (#2181, P24-70). Sans `--fr-report` ni dossier : None, et l'appelant
    annonce que le rapport n'est pas ecrit.

    REFUSE (SystemExit) un chemin dans l'arbre du depot, d'où qu'il vienne.
    `repo_root` vaut la racine mesuree sur `__file__` par defaut ; `None` = hors depot.
    """
    if fr_report:
        path = pathlib.Path(fr_report)
    else:
        base = report_dir or backup_dir
        if not base:
            return None
        path = pathlib.Path(base) / FR_REPORT_NAME
    root = repo_root_of(__file__) if repo_root == "_script" else repo_root
    if root is not None:
        target, root = path.resolve(), pathlib.Path(root).resolve()
        if target == root or root in target.parents:
            raise SystemExit(f"REFUS: le rapport FR ne s'ecrit pas dans l'arbre du depot ({path}) "
                             f"— donner --report-dir, --backup-dir ou --fr-report hors depot.")
    return path


def write_fr_report(path, payload) -> pathlib.Path:
    """Ecrit le rapport FR et son dossier ; rend le chemin ecrit."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding="utf-8")
    return path


def main(argv=None) -> int:
    global CURRENT_PLAN, CURRENT_FR_PLAN, CURRENT_NAMED_APP_MAP
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(EXP.DEFAULT_CONFIG))
    ap.add_argument("--apply", action="store_true", help="ecrit (defaut: dry-run)")
    ap.add_argument("--backup-dir", default=None, help="requis en --apply, hors depot")
    ap.add_argument("--registry", default=None,
                    help="chemin du registre CSV (defaut: docs/dnn-localization/eav-content.csv du depot)")
    ap.add_argument("--include-preserved-2181", action="store_true",
                    help="ecrit AUSSI les traductions du bloc #2181 (arbitrage ai-01 20/11 : "
                         "option c transitoire — la base FR du bloc reste celle de la prod)")
    ap.add_argument("--fr-exclude", action="append", default=[], metavar="GUID:FIELD",
                    help="exclut une cellule de base fr de la reecriture (cumulable) ; "
                         "le bloc #2181 est exclu par defaut")
    ap.add_argument("--fr-force", action="append", default=[], metavar="GUID:FIELD",
                    help="reecriture NOMMEE d'une base fr de la liste fermee (bloc #2181 "
                         "Text ; cartes 6A24AE92… et C50AC298… Link) — tout autre nom est "
                         "refuse ; nommer le bloc leve son exclusion par defaut, lui seul ; "
                         "discipline de --force : valeur d'avant sauvegardee avant la "
                         "transaction, rangee epinglee sous verrou, comparaison ordinale "
                         "in-tx, une rangee")
    ap.add_argument("--fr-report", default=None,
                    help="fichier ou ecrire le rapport FR (défaut : <--report-dir ou --backup-dir>/"
                         "fr-drift-report.json ; jamais le répertoire courant)")
    ap.add_argument("--report-dir", default=None,
                    help="dossier du rapport FR quand --fr-report n'est pas donné "
                         "(défaut : --backup-dir ; hors dépôt)")
    ap.add_argument("--force", action="append", default=[], metavar="GUID:FIELD:LANG",
                    help="ecrasement NOMME (cumulable) : la cellule en CONFLIT designee par son "
                         "GUID COMPLET, son champ et sa langue est reecrite depuis le registre — "
                         "valeur d'avant sauvegardee, concurrence optimiste in-tx. Toute autre "
                         "cellule en conflit continue de refuser l'apply")
    ap.add_argument("--only-cell", action="append", default=[], metavar="GUID:CHAMP:LANGUE",
                    help="borne l'ECRITURE aux cellules nommees (cumulable, 'fr' pour la base "
                         "dim-0) ; la carte d'apps, la cible et la preservation restent "
                         "mesurees sur le registre complet")
    ap.add_argument("--app-map", action="append", default=[], metavar="APP_REGISTRE:APP_CIBLE",
                    help="carte d'apps NOMMEE (cumulable) : l'app du registre joue vers l'app "
                         "de la cible NOMMEE au lieu du departage par le contenu fr — pour "
                         "cette seule app ; la cible doit etre candidate et partager des GUIDs "
                         "sans egalite (G4, G5), et la carte reste injective (G3)")
    args = ap.parse_args(argv)

    excludes = {(PRESERVED_2181_GUID, PRESERVED_2181_FIELD)}
    excluded_by_name = set()  # ce que --fr-exclude designe, a distinguer du defaut
    for item in args.fr_exclude:
        g, _, f = item.partition(":")
        if not g or not f:
            print(f"REFUS: --fr-exclude mal forme ({item!r}) — attendu GUID:FIELD")
            return 1
        excludes.add((g.upper(), f))
        excluded_by_name.add((g.upper(), f))
    force_keys = set()
    for item in args.force:
        key = parse_force(item)
        if key is None:
            print(f"REFUS: --force mal forme ({item!r}) — attendu GUID-complet:CHAMP:LANGUE "
                  f"(langue parmi {', '.join(LANGS)})")
            return 1
        force_keys.add(key)

    only = set()
    for item in args.only_cell:
        key = parse_only_cell(item)
        if key is None:
            print(f"REFUS: --only-cell mal forme ({item!r}) — attendu GUID-complet:CHAMP:LANGUE "
                  f"(langue parmi {', '.join(LANGS)} ou fr)")
            return 1
        only.add(key)

    # Carte NOMMEE (--app-map, P24-67). Deux refus avant toute lecture du registre et
    # de la base ; le troisieme — app absente du registre — attend le registre.
    named_app_map = {}
    for item in args.app_map:
        pair = parse_app_map(item)
        if pair is None:
            print(f"REFUS: --app-map mal forme ({item!r}) — attendu APP_REGISTRE:APP_CIBLE "
                  f"(deux AppId entiers)")
            return 1
        src_app, tgt_app = pair
        if src_app in named_app_map and named_app_map[src_app] != tgt_app:
            # Deux cibles pour une meme app du registre : les deux noms se contredisent,
            # rien ne dit lequel l'operateur voulait.
            print(f"REFUS: --app-map nomme l'app {src_app} du registre vers deux cibles "
                  f"({named_app_map[src_app]} et {tgt_app}) — choisir l'une")
            return 1
        named_app_map[src_app] = tgt_app

    # Leviers NOMMES des bases fr (P24-54, P24-81) : la LISTE FERMEE FR_FORCE_NAMES.
    # Quatre refus, tous avant toute lecture du registre et de la base.
    named = set()
    levier = (PRESERVED_2181_GUID, PRESERVED_2181_FIELD)
    for item in args.fr_force:
        key = parse_fr_force(item)
        if key is None:
            print(f"REFUS: --fr-force mal forme ({item!r}) — attendu GUID-complet:CHAMP")
            return 1
        if key not in FR_FORCE_NAMES:
            # Un nom hors liste est une faute de frappe ou une tentative — les deux
            # refusent. La liste est fermee : rien d'autre que ses noms ne quitte
            # FR_EXCLUDED par ce chemin, et la decision de chaque nom se relit ici.
            print(f"REFUS: --fr-force n'accepte que les noms de sa liste fermee — refuse : "
                  f"{key[0]} champ {key[1]}. Noms acceptes, chacun avec sa decision :")
            for g, f in FR_FORCE_NAMES:
                print(f"  - {g} champ {f} : {FR_FORCE_NAMES[(g, f)]}")
            return 1
        if key in excluded_by_name:
            # Exclue ET nommee sur la meme ligne de commande : les deux reglages se
            # contredisent, rien ne dit lequel l'operateur voulait.
            print(f"REFUS: --fr-force et --fr-exclude nomment la meme base fr "
                  f"({key[0][:8]}… {key[1]}) — choisir l'un des deux")
            return 1
        named.add(key)
    if len(named) > 1 and levier in named:
        # Le bloc s'ecrit SEUL. Sa garde de preservation (writer et post-contrat) ne cede
        # que pour UN FR_FORCE, le sien : nomme avec une carte, la base du bloc serait
        # reecrite puis la transaction ROULLEE par la garde. Refuse ici, avant toute
        # lecture — et avant toute ecriture.
        print(f"REFUS: --fr-force nomme la base fr du bloc #2181 avec {len(named) - 1} autre(s) "
              f"base(s) — le bloc s'ecrit seul : lancer le bloc a part")
        return 1
    if levier in named:
        # Le nom du BLOC leve l'exclusion PAR DEFAUT du bloc — et seulement lui. Nommer
        # une carte ne l'y autorise pas : le bloc reste FR_EXCLUDED, et son ecriture non
        # demandee resterait un FR_UPDATE du plan commun (P24-81).
        excludes.discard(levier)

    reg = read_registry(args.registry)
    # Un --app-map qui ne nomme aucune app du REGISTRE ne nomme rien : sans ce refus,
    # l'operateur croirait avoir fixe la carte de l'app 48 et G2 departagerait une
    # autre app a sa place (meme contresens que --force hors du plan).
    reg_apps = set()
    for r in reg:
        try:
            reg_apps.add(int(r["app_id"]))
        except (TypeError, ValueError):
            continue  # une ligne sans AppId lisible est le probleme de build_plan, pas du nom
    absentes = sorted(a for a in named_app_map if a not in reg_apps)
    if absentes:
        print("REFUS: --app-map nomme une app absente du registre : "
              + ", ".join(str(a) for a in absentes)
              + f" (apps du registre : {', '.join(str(a) for a in sorted(reg_apps))})")
        return 1
    CURRENT_NAMED_APP_MAP = named_app_map
    CURRENT_PLAN = build_plan(reg)
    CURRENT_FR_PLAN = build_fr_plan(reg)
    # `plan`/`fr_plan` = ce que l'ECRITURE considere ; les globals gardent le plan
    # complet (carte d'apps, cible, preservation, apps #2182).
    plan, fr_plan = CURRENT_PLAN, CURRENT_FR_PLAN
    if only:
        plan, fr_plan, inconnues = scope_plan(CURRENT_PLAN, CURRENT_FR_PLAN, only)
        if inconnues:
            # Une faute de frappe ne doit pas se lire « perimetre vide, donc rien a faire ».
            print("REFUS: --only-cell nomme une cellule absente du plan (vide au registre ou "
                  "inconnue) : " + "; ".join(f"{g[:8]}… {f} [{lang}]" for g, f, lang in inconnues))
            return 1
    if named:
        # CHAQUE nom doit designer une base fr du plan d'ecriture (P24-81 : plusieurs
        # noms peuvent l'etre) : hors perimetre borne, ou cellule vide au registre. Meme
        # contresens que --force hors perimetre — croire avoir demande la reecriture de
        # la base et n'ecrire rien.
        hors_plan = sorted(n for n in named
                           if not any((p["entity_guid"].upper(), p["field"]) == n
                                      for p in fr_plan))
        if hors_plan:
            print("REFUS: --fr-force nomme une base fr qui n'est pas au %s : "
                  % ("perimetre" if only else "plan")
                  + "; ".join(f"{g[:8]}… {f}" for g, f in hors_plan))
            return 1
    conn = EXP.read_connection_string(pathlib.Path(args.config))
    print(f"registre: {len(reg)} lignes, {len(CURRENT_PLAN)} cellules traductibles non vides, "
          f"{len(CURRENT_FR_PLAN)} cellules de base fr")
    # Carte d'apps imprimee AVANT la lecture de la cible (P23-27) : fetch_target peut
    # refuser (G1, dimension absente) et l'operateur doit deja lire la carte.
    app_map_info, target = resolve_target(conn, reg)
    actions = compute_actions(plan, target, app_map_info["map"],
                              allow_preserved=args.include_preserved_2181, force=force_keys)
    fr_actions = compute_fr_actions(fr_plan, target, app_map_info["map"], excludes, named=named)
    unknown = unmatched_force(actions, force_keys)
    if unknown:
        # Une faute de frappe dans --force ne doit pas se lire « rien a forcer » : le nom
        # ne designe aucune cellule du plan, donc l'operateur croit avoir nomme autre chose.
        # En mode borne, le plan EST le perimetre : un nom hors perimetre est un contresens
        # (demander l'ecriture d'une cellule qu'on vient d'exclure), refuse de meme.
        print("REFUS: --force nomme une cellule qui n'est pas au %s (GUID/champ/langue) : "
              % ("perimetre" if only else "plan")
              + "; ".join(f"{g[:8]}… {f} [{lang}]" for g, f, lang in unknown))
        return 1

    # Fiches au francais deplace (W2-123) : une base fr refusee (FR_DEPLACEE) et, pour
    # chacune de ses traductions au registre, une cellule refusee (DEPLACEE).
    deplacees_fr = [a for a in fr_actions if a["op"] == "FR_DEPLACEE"]
    deplacees_tr = [a for a in actions if a["op"] == "DEPLACEE"]
    deplacees = deplacees_fr + deplacees_tr
    fiches_deplacees = sorted({(a["target_app"], a["entity_guid"], a["content_type"])
                               for a in deplacees})

    counts = {}
    for a in actions:
        counts[a["op"]] = counts.get(a["op"], 0) + 1
    fr_counts = {}
    for a in fr_actions:
        fr_counts[a["op"]] = fr_counts.get(a["op"], 0) + 1
    print(f"entites resolues sur la cible: {len(target['entities'])}")
    for op in sorted(counts):
        print(f"  {op}: {counts[op]}")
    print("base fr (dim-0) :")
    for op in sorted(fr_counts):
        print(f"  {op}: {fr_counts[op]}")
    if only:
        print(f"perimetre (--only-cell): {len(only)} cellule(s) nommee(s) — "
              f"{len(CURRENT_PLAN) - len(plan)} cellule(s) traduisible(s) et "
              f"{len(CURRENT_FR_PLAN) - len(fr_plan)} base(s) fr HORS perimetre : "
              f"ni evaluees, ni ecrites, et aucune comparaison de base fr pour elles")
        # §5 de la contre-revue po-2023 c.6093174887 : une LIGNE PAR TRADUCTION
        # NAMMEE dont la base fr n'est pas nommee. Le compte global ci-dessus ne dit
        # pas QUELLE base n'a pas ete comparee : l'operateur qui nomme 7 traductions
        # sans leur francais ne peut pas deviner qu'aucune base n'a ete comparee.
        # La comparaison de base est ce qui garantit que la traduction ecrite traduit
        # le texte reellement servi (revue ai-01 c.7038852934) : sans cette ligne,
        # l'absence de comparaison ne se lit nulle part.
        for p in plan:
            if (p["entity_guid"].upper(), p["field"], "fr") not in only:
                print(f"  base fr hors perimetre, non comparee : {p['entity_guid'][:8]}… "
                      f"{p['field']} [{p['lang']}]")
    # En mode borne, tout le perimetre a ete NOMME : une cellule qu'un reglage ecarte
    # de l'ecriture est un refus, pas une note.
    noop = named_cells_not_written(actions, fr_actions) if only else []
    policy = named_cells_policy(actions, fr_actions) if only else []

    # Rapport FR : listes dans un fichier (GUID court, ContentType.champ, longueurs).
    report = fr_report(fr_actions)
    named_report = fr_named_report(fr_actions)
    # P24-70 : le chemin se resout AVANT toute ecriture (un refus d'arbre du depot stoppe ici),
    # le fichier s'ecrit en fin de dry-run, ou en apply une fois les refus passes.
    report_path = resolve_fr_report(args.fr_report, args.report_dir, args.backup_dir)
    report_payload = (
        # `fr_named` (bases fr reecrites NOMMEMENT, --fr-force) n'apparait que si le levier a
        # servi : sans lui, cette cle est absente.
        json.dumps({"nature": NATURE_RAPPORT_FR,
                    "fr_drift": report,
                    "app_map": app_map_info["evidence"],
                    "excluded": [
            {"key": f"{a['entity_guid']}/{a['field']}", "len_base": len(a["db_value"]),
             "len_registre": len(a["value"])}
            for a in fr_actions if a["op"] == "FR_EXCLUDED"],
            "db_local_refused": [
            # references file:NNN divergentes — jamais ecrites, id ADAM locaux a la base
            {"key": f"{a['entity_guid']}/{a['field']}", "len_base": len(a["db_value"]),
             "len_registre": len(a["value"])}
            for a in fr_actions if a["op"] == "FR_DB_LOCAL"],
            "null_base_refused": [
            # base fr NULL en base : refusee des le dry-run. `len_base` est None, JAMAIS 0 :
            # une base NULL n'a pas de longueur — ecrire 0 la ferait passer pour une chaine
            # VIDE, c'est-a-dire exactement la confusion que le grain P24-76 vient de
            # separer (`row["val"] or ""` repliait les deux).
            {"key": f"{a['entity_guid']}/{a['field']}", "len_base": None,
             "len_registre": len(a["value"])}
            for a in fr_actions if a["op"] == "FR_NULL"]}
            # `fr_moved_refused` (W2-123) n'apparait que si une base fr est refusee pour
            # fiche au francais deplace : sans elles, cette cle est absente.
            | ({"fr_moved_refused": [
                # `dim0` = ce que porte la rangee sans langue : "absente", "vide", ou
                # "pleine" (un AUTRE francais y reste). `len_fr_fr` = longueur du francais
                # lu sur la rangee fr-FR ; `fr_dim` = sa DimensionId dans la zone de l'app.
                # `same_as_registry` = ce francais lu est celui du registre (comparaison
                # ordinale) : dit s'il y a un ecart a arbitrer, en plus du refus d'ecrire.
                {"key": f"{a['entity_guid']}/{a['field']}", "content_type": a["content_type"],
                 "field": a["field"], "dim0": a["dim0"], "fr_dim": a["fr_dim"],
                 "len_fr_fr": len(a["db_value"]), "len_registre": len(a["value"]),
                 "same_as_registry": a["db_value"] == a["value"]}
                for a in deplacees_fr]} if deplacees_fr else {})
                   | ({"fr_named": named_report} if named_report else {}),
            ensure_ascii=False, indent=1))
    if report_path is None:
        print("NOTE: rapport FR NON ecrit -- ni --report-dir ni --backup-dir : il ne s'ecrit "
              "plus dans le repertoire courant. Donner --report-dir <hors depot> pour l'avoir.")
    if report:
        print(f"  FR_DRIFT detaille -> "
              f"{report_path if report_path else '(non ecrit)'} ({len(report)} cellule(s))")
        for r in report[:15]:
            print(f"    - {r['guid8']} {r['content_type']}.{r['field']} "
                  f"base={r['len_base']}c registre={r['len_registre']}c")
    if fr_counts.get("FR_DB_LOCAL"):
        print(f"  NOTE: {fr_counts['FR_DB_LOCAL']} reference(s) file:NNN divergente(s) — "
              f"JAMAIS ecrite(s) (id ADAM locaux a la base, voir db_local_refused du rapport)")

    pres_before = preservation_probe(conn, app_map_info["map"])
    b2181 = pres_before["block_2181"][0] if pres_before["block_2181"] else {}
    print(f"preservation AVANT: #2181 value_id={b2181.get('value_id')} len={b2181.get('len')} "
          f"sha256={str(b2181.get('sha256'))[:12]}…, #2182 entites={len(pres_before['news_2182'])}/7")
    if counts.get("SKIP_PRESERVED_2181"):
        print(f"  NOTE: {counts['SKIP_PRESERVED_2181']} traduction(s) du bloc #2181 ecartee(s) — "
              f"--include-preserved-2181 pour les ecrire (arbitrage ai-01 20/11 : option c)")

    conflicts = [a for a in actions if a["op"] == "CONFLICT"]
    missing = [a for a in actions if a["op"] == "MISSING_ENTITY_OR_FIELD"]
    fr_missing = [a for a in fr_actions if a["op"] == "FR_MISSING"]
    fr_null = [a for a in fr_actions if a["op"] == "FR_NULL"]
    if deplacees:
        # Pas de troncature : un refus NOMME ses fiches (ai-01, #2457 c.8270650833 — « au
        # lieu de MISSING »). Une ligne par fiche : ses bases fr, ses traductions.
        print(f"\n{len(fiches_deplacees)} fiche(s) au francais DEPLACE sur la rangee fr-FR "
              f"(enregistree(s) depuis l ecran d edition du site) — {len(deplacees_fr)} base(s) fr "
              f"et {len(deplacees_tr)} traduction(s) refusees : le writer n ecrit le francais que "
              f"sur la rangee sans langue")
        for _ta, _g, _ct in fiches_deplacees:
            bases = [a for a in deplacees_fr
                     if (a["target_app"], a["entity_guid"]) == (_ta, _g)]
            trads = [a for a in deplacees_tr
                     if (a["target_app"], a["entity_guid"]) == (_ta, _g)]
            autres = sorted({a["field"] for a in bases if a["dim0"] == "pleine"})
            # Par base : le francais LU sur la rangee fr-FR est-il celui du registre ?
            # Ordinal, comme la comparaison de base. Le refus de l'outil ne depend pas de
            # l'ecart : il dit seulement s'il y a quelque chose a arbitrer.
            lus = [a["field"] + (" (=registre)" if a["db_value"] == a["value"]
                                 else f" (registre {len(a['value'])}c, "
                                      f"lu fr-FR {len(a['db_value'])}c)") for a in bases]
            print(f"  - {_g} {_ct} : base fr = "
                  f"{', '.join(lus) or '(aucune au registre)'}"
                  f" ; traductions = {len(trads)} cellule(s)"
                  + (f" ; AUTRE francais plein sur la rangee sans langue : {', '.join(autres)}"
                     if autres else ""))
    if missing:
        print(f"\n{len(missing)} cellule(s) sans entite/champ resolu sur la cible (extrait):")
        for a in missing[:15]:
            print(f"  - {a['entity_guid'][:8]} {a['content_type']}.{a['field']} [{a['lang']}]")
    if conflicts:
        print(f"\n{len(conflicts)} CONFLIT(S) (les deux pleins, differents) — aucune ecriture pour celles-ci:")
        for a in conflicts[:15]:
            print(f"  - {a['entity_guid'][:8]} {a['field']} [{a['lang']}] "
                  f"db={len(a['db_value'])}c registre={len(a['value'])}c")
    forced = [a for a in actions if a["op"] == "FORCE"]
    if forced:
        # Pas de troncature ici : chaque ligne a ete NOMMEE par l'operateur (--force), il
        # doit pouvoir les relire toutes avant d'ecrire — c'est du contenu qui REMPLACE.
        print(f"\n{len(forced)} ECRASEMENT(S) NOMME(S) (--force) — la valeur d'avant est "
              f"sauvegardee dans --backup-dir, puis remplacee en --apply :")
        for a in forced:
            print(f"  - {a['entity_guid'][:8]} {a['field']} [{a['lang']}] "
                  f"db={len(a['db_value'])}c -> registre={len(a['value'])}c")
    idle = [a for a in actions if a["op"] != "FORCE" and force_key(a) in force_keys]
    if idle:
        print(f"\nNOTE: {len(idle)} cellule(s) nommee(s) par --force ne sont PAS en conflit "
              f"({', '.join(sorted({a['op'] for a in idle}))}) — rapportees, sans ecriture forcee.")
    fr_forced = [a for a in fr_actions if a["op"] == "FR_FORCE"]
    if fr_forced:
        # Pas de troncature : la ligne a ete NOMMEE par l'operateur (--fr-force), il doit
        # pouvoir la relire avant d'ecrire — c'est une base fr qui REMPLACE une autre.
        print(f"\n{len(fr_forced)} REECRITURE(S) NOMMEE(S) de base fr (--fr-force) — la valeur "
              f"d'avant est sauvegardee dans --backup-dir, puis remplacee en --apply "
              f"(une rangee, comparaison ordinale in-tx) :")
        for a in fr_forced:
            print(f"  - {a['entity_guid']} {a['content_type']}.{a['field']} [fr] "
                  f"db={len(a['db_value'])}c -> registre={len(a['value'])}c")
    if fr_missing:
        print(f"\n{len(fr_missing)} cellule(s) de base fr SANS valeur sur la cible (extrait):")
        for a in fr_missing[:15]:
            print(f"  - {a['entity_guid'][:8]} {a['content_type']}.{a['field']}")
    if fr_null:
        # Le motif est celui de l'apply, mot pour mot : l'operateur lit ici ce qu'il
        # lirait dans le ROLLBACK, pas une paraphrase (P24-76).
        print(f"\n{len(fr_null)} base(s) fr NULL en base (pas vide : NULL) — refusee(s) : "
              f"{FR_NULL_REASON}")
        for a in fr_null[:15]:
            print(f"  - {a['entity_guid']} {a['content_type']}.{a['field']}")
    if noop:
        print(f"\n{len(noop)} cellule(s) NOMMEE(S) qu'un reglage ecarte de l'ecriture — "
              f"elles ne s'ecriraient pas :")
        for a in noop:
            print(f"  - {a['entity_guid'][:8]} {a['field']} [{a.get('lang', 'fr')}] {a['op']}"
                  + NO_WRITE_HINTS.get(a["op"], ""))
    if policy:
        print(f"\n{len(policy)} cellule(s) NOMMEE(S) EXCLUE(S) par la politique de base fr "
              f"(bloc #2181 par defaut, ou --fr-exclude) — un seul levier la leve, pour "
              f"le seul nom du bloc (--fr-force) : le mode a blanc les montre, --apply "
              f"les refusera :")
        for a in policy:
            print(f"  - {a['entity_guid'][:8]} {a['field']} [{a.get('lang', 'fr')}] {a['op']}")

    fr_writes = [{**a, "op": "FR_UPDATE"} for a in fr_actions if a["op"] == "FR_DRIFT"]
    # Reecritures NOMMEES d'une base fr (--fr-force, P24-54) : la discipline de --force,
    # une branche a part du writer — jamais le chemin FR_UPDATE (depuis P24-71, la
    # meme comparaison ordinale).
    fr_writes += [{**a, "op": "FR_FORCE"} for a in fr_actions if a["op"] == "FR_FORCE"]
    writes = planned_writes(actions)
    n_forced = sum(1 for a in writes if a["op"] == "FORCE")
    n_fr_forced = sum(1 for a in fr_writes if a["op"] == "FR_FORCE")
    if not args.apply:
        print(f"\nDRY-RUN: {len(writes)} ecriture(s) dimensionnees prevues "
              f"({counts.get('INSERT',0)} INSERT + {counts.get('UPDATE',0)} UPDATE"
              + (f" + {n_forced} ECRASEMENT(S) NOMME(S)" if n_forced else "")
              + f") + {len(fr_writes)} REECRITURE(S) de base fr (FR_DRIFT non exclues"
              + (f", dont {n_fr_forced} NOMMEE(S) par --fr-force" if n_fr_forced else "")
              + "). Aucune ecriture effectuee.")
        # `noop` n'est PAS un conflit : ce sont des cellules NOMMEES qu'un reglage
        # ecarte (drapeau absent, reference file:NNN). Rien n'y est a arbitrer — le
        # levier est le drapeau, ou le nom a retirer. Les confondre envoyait
        # l'operateur chercher un conflit qui n'existe pas (contre-revue po-2023
        # 6093174887 §4.4). Le verdict imprime deja la liste juste au-dessus, il
        # doit la nommer ici aussi.
        hard = conflicts or missing or fr_missing or fr_null or deplacees
        if hard:
            if deplacees and not (conflicts or missing or fr_missing or fr_null):
                # La cause est NOMMEE quand elle est seule (W2-123) : une fiche au francais
                # deplace n'est pas une « cible manquante » — elle est la, lue, et l'outil
                # refuse de l'ecrire.
                verdict = (f"ECHEC ({len(fiches_deplacees)} fiche(s) au francais deplace sur la "
                           f"rangee fr-FR — l apply les refuse)")
            elif fr_null and not (conflicts or missing or fr_missing or deplacees):
                # La cause est NOMMEE quand elle est seule : une base NULL n'est pas une
                # « cible manquante » — elle est la, et l'apply refuse de l'ecrire.
                verdict = (f"ECHEC ({len(fr_null)} base(s) fr NULL en base — l'apply refuse "
                           f"de les reecrire)")
            elif deplacees:
                verdict = ("ECHEC (conflits, cibles manquantes, bases fr NULL ou fiches au "
                           "francais deplace a arbitrer)")
            else:
                verdict = "ECHEC (conflits ou cibles manquantes a arbitrer)"
        elif noop:
            verdict = (f"ECHEC ({len(noop)} cellule(s) NOMMEE(S) qu'un reglage ecarte de "
                       f"l'ecriture — rien a arbitrer)")
        elif policy:
            # Les cellules inscriptibles sont coherentes ; les exclues ne s'ecriront
            # pas et --apply refusera tant qu'elles restent nommees.
            verdict = (f"plan coherent pour les {len(only) - len(policy)} cellule(s) "
                       f"inscriptible(s) ; {len(policy)} nommee(s) EXCLUE(S) par la politique "
                       f"de base fr — retiree(s) du perimetre pour appliquer")
        else:
            verdict = "plan coherent, pret pour --apply"
        print("VERDICT: " + verdict)
        if report_path is not None:
            write_fr_report(report_path, report_payload)
        return 1 if (hard or noop) else 0

    if deplacees:
        # W2-123 : refuse AVANT tout dossier de sauvegarde et avant tout appel du writer.
        # Les fiches sont nommees ; le levier pour les autres est le perimetre borne.
        print(f"REFUS d'appliquer: {len(fiches_deplacees)} fiche(s) au francais deplace sur la "
              f"rangee fr-FR (enregistree(s) depuis l ecran d edition du site) — "
              f"{len(deplacees_fr)} base(s) fr et {len(deplacees_tr)} traduction(s) ne s ecrivent "
              f"pas par cet outil. Fiches : "
              + "; ".join(f"{_g} {_ct}" for _ta, _g, _ct in fiches_deplacees)
              + ". Les autres fiches s ecrivent par --only-cell.")
        return 1
    if fr_null:
        print("REFUS d'appliquer: base(s) fr NULL en base — l'apply n'en remplit aucune : "
              + FR_NULL_REASON + " (retirer ces cellules du plan, ou remplir la base par "
              "un autre chemin).")
        return 1
    if conflicts or missing or fr_missing:
        print("REFUS d'appliquer: conflits ou cibles manquantes non arbitres.")
        return 1
    if noop:
        # Meme distinction qu'au dry-run : une cellule nommee qu'un reglage ecarte
        # n'est ni un conflit ni une cible manquante.
        print("REFUS d'appliquer: cellule(s) nommee(s) qu'un reglage ecarte de l'ecriture "
              "— lever le reglage ou retirer ces noms.")
        return 1
    if policy:
        print("REFUS d'appliquer: cellule(s) nommee(s) exclue(s) par la politique de base fr "
              "— retirer ces noms, ou nommer la base fr du bloc #2181 par --fr-force "
              "(le seul levier, pour ce seul nom).")
        return 1
    if not args.backup_dir:
        print("REFUS: --apply exige --backup-dir (hors depot).")
        return 1
    backup_dir = pathlib.Path(args.backup_dir)
    backup_dir.mkdir(parents=True, exist_ok=True)
    if report_path is not None:  # jamais None ici : --apply exige --backup-dir
        write_fr_report(report_path, report_payload)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    # Valeurs anterieures des bases reecrites : sauvegardees AVANT la transaction.
    (backup_dir / f"reinject-fr-prior-{stamp}.json").write_text(
        json.dumps([{"entity_guid": a["entity_guid"], "content_type": a["content_type"],
                     "field": a["field"], "prior_value": a["db_value"], "new_value": a["value"]}
                    for a in fr_actions if a["op"] == "FR_DRIFT"],
                   ensure_ascii=False, indent=1), encoding="utf-8")
    # Valeur d'avant d'une base fr reecrite NOMMEMENT (--fr-force) : meme discipline, et un
    # fichier a part — son inverse se lit sans melanger les bases fr du plan.
    fr_forced = [a for a in fr_actions if a["op"] == "FR_FORCE"]
    if fr_forced:
        (backup_dir / f"reinject-fr-force-prior-{stamp}.json").write_text(
            json.dumps([{"entity_guid": a["entity_guid"], "content_type": a["content_type"],
                         "field": a["field"], "lang": a["lang"],
                         "target_app": a["target_app"],
                         # ValueId MAX lu au dry-run pour cette base dans l'app cible.
                         # Le writer choisit a nouveau sous verrou et compare la valeur,
                         # pas cet identifiant : en cas de changement concurrent, il ne
                         # garantit pas que la rangee ecrite porte cet identifiant.
                         # LU PAR BASE : auparavant la sauvegarde portait celui du bloc.
                         "base_value_id": (target.get("existing_vid") or {}).get(
                             (a["target_app"], a["entity_guid"], a["field"], 0)),
                         "prior_value": a["db_value"], "new_value": a["value"]}
                        for a in fr_forced],
                       ensure_ascii=False, indent=1), encoding="utf-8")
    # Valeurs cible des ECRASEMENTS NOMMES (--force) : meme discipline, AVANT la transaction.
    # Un fichier a part : son inverse se lit sans melanger les bases fr et les cellules.
    forced = [a for a in writes if a["op"] == "FORCE"]
    if forced:
        (backup_dir / f"reinject-force-prior-{stamp}.json").write_text(
            json.dumps([{"entity_guid": a["entity_guid"], "content_type": a["content_type"],
                         "field": a["field"], "lang": a["lang"], "dim": a["dim"],
                         "target_app": a["target_app"],
                         "prior_value": a["db_value"], "new_value": a["value"]}
                        for a in forced],
                       ensure_ascii=False, indent=1), encoding="utf-8")
    (backup_dir / f"reinject-plan-{stamp}.json").write_text(
        json.dumps({"writes": [{k: a[k] for k in ('entity_guid','field','lang','op','dim','value','target_app')
                                            + (('db_value',) if a["op"] == "FORCE" else ())}
                               for a in writes],
                    "fr_writes": [{k: a[k] for k in ('entity_guid','field','lang','op','value','target_app')} for a in fr_writes],
                    "preservation_before": {k: v for k, v in pres_before.items() if k != "block_2181"}
                                          | {"block_2181": [{kk: vv for kk, vv in b.items() if kk != "value"}
                                                            for b in pres_before["block_2181"]]}},
                    ensure_ascii=False, indent=1),
        encoding="utf-8")
    print(f"plan + valeurs anterieures FR + preservation AVANT sauvegardes dans {backup_dir} "
          f"({len(writes)} ecritures dimensionnees"
          + (f" dont {len(forced)} ecrasement(s) nomme(s), valeur d'avant sauvegardee" if forced else "")
          + (f" + {n_fr_forced} base(s) fr nommee(s) (--fr-force), valeur d'avant sauvegardee"
             if n_fr_forced else "")
          + f" + {len(fr_writes)} bases fr)")
    return run_writer(conn, writes, fr_writes, pres_before, backup_dir, stamp, app_map_info["map"])


# ---------------------------------------------------------------------------
# Moteur d'ecriture : un script PowerShell genere, UNE transaction, relecture in-tx.
# Modele app 59 / inject42 : INSERT d'une rangee de valeur par dimension + lien
# TsDynDataValueDimension ; UPDATE des rangees dimensionnees vides. Appariement par
# (EntityId resolu du GUID, AttributeId resolu du (ContentType, field), DimensionId).
# ---------------------------------------------------------------------------
# Le script du writer, CONSTANTE DE MODULE : les gardes hors ligne le LISENT (branche
# FORCE, comparaison ordinale, epingle au ValueId) sans base ni PowerShell. Le texte du
# script est deplace tel quel ; les seules lignes ajoutees sont celles de la branche FORCE.
WRITER_PS = r'''
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Data
$payload  = Get-Content -LiteralPath $env:REINJECT_PAYLOAD -Raw -Encoding UTF8 | ConvertFrom-Json
$writes   = $payload.writes;   if ($writes   -isnot [System.Array]) { $writes   = @($writes) }
$frwrites = $payload.fr_writes; if ($frwrites -isnot [System.Array]) { $frwrites = @($frwrites) }
$conn = New-Object System.Data.SqlClient.SqlConnection($env:REINJECT_CS)
$conn.Open()
$tx = $conn.BeginTransaction()
try {
    $cmd = $conn.CreateCommand(); $cmd.Transaction = $tx; $cmd.CommandTimeout = 600
    $inserted = 0; $updated = 0; $frupdated = 0; $forced = 0; $frforced = 0; $vidfr = 0
    foreach ($w in $writes) {
        $guid = $w.entity_guid; $field = $w.field; $ct = $w.content_type; $val = $w.value
        $app = [int]$w.target_app
        # Resoudre EntityId + AttributeId (UPDLOCK/HOLDLOCK) a l'interieur de la transaction.
        # Epingle par AppId : un meme GUID existe en plusieurs exemplaires (pattern re-import
        # template-app, M1 20/11 : 64/65 GUID partages du perimetre vivent dans 2 apps, tous
        # publies) -- sans l'app, la resolution prend un exemplaire arbitraire.
        $cmd.Parameters.Clear()
        $cmd.CommandText = @"
SELECT e.EntityId, a.AttributeId FROM TsDynDataEntity e WITH (UPDLOCK,HOLDLOCK)
JOIN TsDynDataContentType c ON c.ContentTypeId = e.ContentTypeId
JOIN TsDynDataAttribute a WITH (UPDLOCK,HOLDLOCK) ON a.ContentTypeId = c.ContentTypeId
WHERE e.EntityGuid = @g AND e.AppId = @app AND c.Name = @ct AND a.StaticName = @f AND a.TransDeletedId IS NULL AND e.TransDeletedId IS NULL
"@
        [void]$cmd.Parameters.Add("@g", [System.Data.SqlDbType]::NVarChar, 64); $cmd.Parameters["@g"].Value = $guid
        [void]$cmd.Parameters.Add("@app", [System.Data.SqlDbType]::Int); $cmd.Parameters["@app"].Value = $app
        [void]$cmd.Parameters.Add("@ct", [System.Data.SqlDbType]::NVarChar, 256); $cmd.Parameters["@ct"].Value = $ct
        [void]$cmd.Parameters.Add("@f", [System.Data.SqlDbType]::NVarChar, 256); $cmd.Parameters["@f"].Value = $field
        $r = $cmd.ExecuteReader()
        if (-not $r.Read()) { $r.Close(); throw "entite/attribut introuvable: $guid (app $app) $ct.$field" }
        $eid = $r.GetInt32(0); $aid = $r.GetInt32(1)
        if ($r.Read()) { $r.Close(); throw "G1 in-tx: plusieurs entites pour $guid (app $app) $ct.$field — base modifiee depuis le dry-run" }
        $r.Close()

        $dim = [int]$w.dim
        if ($w.op -eq "INSERT") {
            $cmd.Parameters.Clear()
            $cmd.CommandText = "INSERT INTO TsDynDataValue (EntityId, AttributeId, [Value]) OUTPUT INSERTED.ValueId VALUES (@e,@a,@v)"
            [void]$cmd.Parameters.Add("@e",[System.Data.SqlDbType]::Int); $cmd.Parameters["@e"].Value=$eid
            [void]$cmd.Parameters.Add("@a",[System.Data.SqlDbType]::Int); $cmd.Parameters["@a"].Value=$aid
            [void]$cmd.Parameters.Add("@v",[System.Data.SqlDbType]::NVarChar,-1); $cmd.Parameters["@v"].Value=$val
            $vid = [int]$cmd.ExecuteScalar()
            $cmd.Parameters.Clear()
            $cmd.CommandText = "INSERT INTO TsDynDataValueDimension (ValueId, DimensionId) VALUES (@vid,@d)"
            [void]$cmd.Parameters.Add("@vid",[System.Data.SqlDbType]::Int); $cmd.Parameters["@vid"].Value=$vid
            [void]$cmd.Parameters.Add("@d",[System.Data.SqlDbType]::Int); $cmd.Parameters["@d"].Value=$dim
            [void]$cmd.ExecuteNonQuery(); $inserted++
        } elseif ($w.op -eq "UPDATE") {
            # Ne toucher qu'une rangee dimensionnee VIDE (double garde anti-ecrasement).
            $cmd.Parameters.Clear()
            $cmd.CommandText = @"
UPDATE v SET v.[Value]=@v FROM TsDynDataValue v
JOIN TsDynDataValueDimension vd ON vd.ValueId=v.ValueId AND vd.DimensionId=@d
WHERE v.EntityId=@e AND v.AttributeId=@a AND (v.[Value] IS NULL OR v.[Value]=N'')
"@
            [void]$cmd.Parameters.Add("@v",[System.Data.SqlDbType]::NVarChar,-1); $cmd.Parameters["@v"].Value=$val
            [void]$cmd.Parameters.Add("@d",[System.Data.SqlDbType]::Int); $cmd.Parameters["@d"].Value=$dim
            [void]$cmd.Parameters.Add("@e",[System.Data.SqlDbType]::Int); $cmd.Parameters["@e"].Value=$eid
            [void]$cmd.Parameters.Add("@a",[System.Data.SqlDbType]::Int); $cmd.Parameters["@a"].Value=$aid
            $n = $cmd.ExecuteNonQuery()
            if ($n -ne 1) { throw "UPDATE $guid.$field dim$dim : $n rangee(s) touchee(s), attendu 1 (valeur non vide?)" }
            $updated++
        } elseif ($w.op -eq "FORCE") {
            # Ecrasement NOMME (--force, P24-32). Le dry-run a lu, pour (entite, attribut,
            # dimension), la rangee au ValueId MAX. On epingle CETTE rangee sous verrou, on
            # exige qu'elle porte ENCORE la valeur du dry-run — comparaison ORDINALE en
            # PowerShell, parce que l'egalite SQL suit le classement de la colonne (elle
            # ignore la casse) — puis on l'ecrit par son ValueId. Une valeur anterieure
            # differente, ou la rangee disparue, est un ROLLBACK : rien n'est ecrase.
            $old = $w.db_value
            $cmd.Parameters.Clear()
            $cmd.CommandText = @"
SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v WITH (UPDLOCK,HOLDLOCK)
JOIN TsDynDataValueDimension vd ON vd.ValueId=v.ValueId AND vd.DimensionId=@d
WHERE v.EntityId=@e AND v.AttributeId=@a
ORDER BY v.ValueId DESC
"@
            [void]$cmd.Parameters.Add("@d",[System.Data.SqlDbType]::Int); $cmd.Parameters["@d"].Value=$dim
            [void]$cmd.Parameters.Add("@e",[System.Data.SqlDbType]::Int); $cmd.Parameters["@e"].Value=$eid
            [void]$cmd.Parameters.Add("@a",[System.Data.SqlDbType]::Int); $cmd.Parameters["@a"].Value=$aid
            $r = $cmd.ExecuteReader()
            if (-not $r.Read()) { $r.Close(); throw "FORCE $guid.$field dim$dim : aucune rangee a cette dimension (base modifiee depuis le dry-run?)" }
            $vidf = [int]$r.GetInt32(0); $cur = $r.GetValue(1); $r.Close()
            if ($null -eq $cur -or -not [string]::Equals([string]$cur, [string]$old, [System.StringComparison]::Ordinal)) {
                throw "FORCE $guid.$field dim$dim : la valeur en base n'est plus celle du dry-run - ROLLBACK"
            }
            $cmd.Parameters.Clear()
            $cmd.CommandText = "UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid"
            [void]$cmd.Parameters.Add("@v",[System.Data.SqlDbType]::NVarChar,-1); $cmd.Parameters["@v"].Value=$val
            [void]$cmd.Parameters.Add("@vid",[System.Data.SqlDbType]::Int); $cmd.Parameters["@vid"].Value=$vidf
            $n = $cmd.ExecuteNonQuery()
            if ($n -ne 1) { throw "FORCE $guid.$field dim$dim : $n rangee(s) touchee(s), attendu 1" }
            $forced++
        }
    }
    # Reecritures de BASE fr (FR_DRIFT) : la rangee dim-0 seulement, et seulement si
    # elle vaut encore EXACTEMENT ce que le dry-run a mesure (concurrence optimiste —
    # si la base a bouge entre-temps, on refuse plutot qu'ecraser par-dessus).
    foreach ($w in $frwrites) {
        $guid = $w.entity_guid; $field = $w.field; $ct = $w.content_type
        $val = $w.value; $old = $w.db_value; $app = [int]$w.target_app
        $cmd.Parameters.Clear()
        $cmd.CommandText = @"
SELECT e.EntityId, a.AttributeId FROM TsDynDataEntity e WITH (UPDLOCK,HOLDLOCK)
JOIN TsDynDataContentType c ON c.ContentTypeId = e.ContentTypeId
JOIN TsDynDataAttribute a WITH (UPDLOCK,HOLDLOCK) ON a.ContentTypeId = c.ContentTypeId
WHERE e.EntityGuid = @g AND e.AppId = @app AND c.Name = @ct AND a.StaticName = @f AND a.TransDeletedId IS NULL AND e.TransDeletedId IS NULL
"@
        [void]$cmd.Parameters.Add("@g", [System.Data.SqlDbType]::NVarChar, 64); $cmd.Parameters["@g"].Value = $guid
        [void]$cmd.Parameters.Add("@app", [System.Data.SqlDbType]::Int); $cmd.Parameters["@app"].Value = $app
        [void]$cmd.Parameters.Add("@ct", [System.Data.SqlDbType]::NVarChar, 256); $cmd.Parameters["@ct"].Value = $ct
        [void]$cmd.Parameters.Add("@f", [System.Data.SqlDbType]::NVarChar, 256); $cmd.Parameters["@f"].Value = $field
        $r = $cmd.ExecuteReader()
        if (-not $r.Read()) { $r.Close(); throw "FR: entite/attribut introuvable: $guid (app $app) $ct.$field" }
        $eid = $r.GetInt32(0); $aid = $r.GetInt32(1)
        if ($r.Read()) { $r.Close(); throw "FR G1 in-tx: plusieurs entites pour $guid (app $app) $ct.$field — base modifiee depuis le dry-run" }
        $r.Close()
        if ($w.op -eq "FR_FORCE") {
            # Reecriture NOMMEE d'une base fr (--fr-force, P24-54) : la discipline de FORCE.
            # On epingle la rangee de base (dim-0) au ValueId MAX sous verrou, on exige
            # qu'elle porte ENCORE la valeur du dry-run — comparaison ORDINALE, parce que
            # l'egalite SQL suit le classement de la colonne — puis on l'ecrit par son
            # ValueId : une rangee. Une valeur anterieure differente, ou la rangee
            # disparue, est un ROLLBACK : rien n'est ecrase. Le chemin FR_UPDATE n'est
            # pas pris pour une base nommee (il porte depuis P24-71 la meme comparaison
            # ordinale, sans le nom).
            $cmd.Parameters.Clear()
            $cmd.CommandText = @"
SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v WITH (UPDLOCK,HOLDLOCK)
LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId
WHERE v.EntityId=@e AND v.AttributeId=@a AND vd.ValueId IS NULL
ORDER BY v.ValueId DESC
"@
            [void]$cmd.Parameters.Add("@e",[System.Data.SqlDbType]::Int); $cmd.Parameters["@e"].Value=$eid
            [void]$cmd.Parameters.Add("@a",[System.Data.SqlDbType]::Int); $cmd.Parameters["@a"].Value=$aid
            $r = $cmd.ExecuteReader()
            if (-not $r.Read()) { $r.Close(); throw "FR_FORCE $guid.$field : aucune rangee de base (dim-0) — base modifiee depuis le dry-run" }
            $vidfr = [int]$r.GetInt32(0); $cur = $r.GetValue(1); $r.Close()
            if ($null -eq $cur -or -not [string]::Equals([string]$cur, [string]$old, [System.StringComparison]::Ordinal)) {
                throw "FR_FORCE $guid.$field : la valeur en base n'est plus celle du dry-run - ROLLBACK"
            }
            $cmd.Parameters.Clear()
            $cmd.CommandText = "UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid"
            [void]$cmd.Parameters.Add("@v",[System.Data.SqlDbType]::NVarChar,-1); $cmd.Parameters["@v"].Value=$val
            [void]$cmd.Parameters.Add("@vid",[System.Data.SqlDbType]::Int); $cmd.Parameters["@vid"].Value=$vidfr
            $n = $cmd.ExecuteNonQuery()
            if ($n -ne 1) { throw "FR_FORCE $guid.$field : $n rangee(s) touchee(s), attendu 1" }
            $frforced++
            continue
        }

        # Epingle une seule rangee dim-0 : 2sxc est append-only, une (entite, attribut)
        # peut en porter plusieurs (mesure 20/11 : 961 paires). Le choix du ValueId MAX
        # est un choix de DETERMINISME — la relecture in-tx relira la meme rangee que
        # l'ecriture. Il n'etablit pas laquelle de ces rangees le site rend (M1/M3).
        # P24-71 : la discipline de FR_FORCE (reserve de web2, c.7264864139). La valeur
        # d'avant est comparee ORDINALEMENT, et plus par egalite SQL dans le UPDATE —
        # l'egalite SQL suit le classement de la colonne (casse, espaces de fin). Une
        # base qui n'en differe que par la casse est un ROLLBACK, pas une ecriture.
        # Une base fr NULL est un ROLLBACK nomme : le dry-run la lit comme vide
        # (`row["val"] or ""`), l'ancien `UPDATE ... AND v.[Value]=@old` ne la touchait
        # jamais — ce chemin resserre, il n'elargit pas ce qui s'ecrit.
        $cmd.Parameters.Clear()
        $cmd.CommandText = @"
SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v WITH (UPDLOCK,HOLDLOCK)
LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId
WHERE v.EntityId=@e AND v.AttributeId=@a AND vd.ValueId IS NULL
ORDER BY v.ValueId DESC
"@
        [void]$cmd.Parameters.Add("@e",[System.Data.SqlDbType]::Int); $cmd.Parameters["@e"].Value=$eid
        [void]$cmd.Parameters.Add("@a",[System.Data.SqlDbType]::Int); $cmd.Parameters["@a"].Value=$aid
        $r = $cmd.ExecuteReader()
        if (-not $r.Read()) { $r.Close(); throw "FR_UPDATE $guid.$field : aucune rangee dim-0 (base modifiee depuis le dry-run?)" }
        $vid0 = [int]$r.GetInt32(0); $cur = $r.GetValue(1); $r.Close()
        if ($null -eq $cur -or $cur -is [System.DBNull]) {
            throw "FR_UPDATE $guid.$field : la base fr est NULL (le dry-run l'a lue comme vide) - ROLLBACK"
        }
        if (-not [string]::Equals([string]$cur, [string]$old, [System.StringComparison]::Ordinal)) {
            throw "FR_UPDATE $guid.$field : la valeur en base n'est plus celle du dry-run - ROLLBACK"
        }
        $cmd.Parameters.Clear()
        $cmd.CommandText = "UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid0"
        [void]$cmd.Parameters.Add("@v",[System.Data.SqlDbType]::NVarChar,-1); $cmd.Parameters["@v"].Value=$val
        [void]$cmd.Parameters.Add("@vid0",[System.Data.SqlDbType]::Int); $cmd.Parameters["@vid0"].Value=$vid0
        $n = $cmd.ExecuteNonQuery()
        if ($n -ne 1) { throw "FR_UPDATE $guid.$field : $n rangee(s) touchee(s), attendu 1 (base modifiee depuis le dry-run?)" }
        $frupdated++
    }
    # Relecture in-tx, octet par octet : chaque ecriture doit relire SA valeur a SA dimension.
    $bad = 0
    foreach ($w in $writes) {
        $cmd.Parameters.Clear()
        $cmd.CommandText = @"
SELECT COUNT(*) FROM TsDynDataValue v
JOIN TsDynDataEntity e ON e.EntityId=v.EntityId
JOIN TsDynDataContentType c ON c.ContentTypeId=e.ContentTypeId
JOIN TsDynDataAttribute a ON a.AttributeId=v.AttributeId
JOIN TsDynDataValueDimension vd ON vd.ValueId=v.ValueId
WHERE e.EntityGuid=@g AND e.AppId=@app AND c.Name=@ct AND a.StaticName=@f AND vd.DimensionId=@d AND v.[Value]=@v
"@
        [void]$cmd.Parameters.Add("@g",[System.Data.SqlDbType]::NVarChar,64); $cmd.Parameters["@g"].Value=$w.entity_guid
        [void]$cmd.Parameters.Add("@app",[System.Data.SqlDbType]::Int); $cmd.Parameters["@app"].Value=[int]$w.target_app
        [void]$cmd.Parameters.Add("@ct",[System.Data.SqlDbType]::NVarChar,256); $cmd.Parameters["@ct"].Value=$w.content_type
        [void]$cmd.Parameters.Add("@f",[System.Data.SqlDbType]::NVarChar,256); $cmd.Parameters["@f"].Value=$w.field
        [void]$cmd.Parameters.Add("@d",[System.Data.SqlDbType]::Int); $cmd.Parameters["@d"].Value=[int]$w.dim
        [void]$cmd.Parameters.Add("@v",[System.Data.SqlDbType]::NVarChar,-1); $cmd.Parameters["@v"].Value=$w.value
        $c = [int]$cmd.ExecuteScalar()
        if ($c -lt 1) { $bad++; Write-Host "RELECTURE ECHEC: $($w.entity_guid) $($w.field) dim$($w.dim)" }
    }
    # Relecture in-tx des bases fr reecrites : la rangee au ValueId MAX doit valoir le
    # registre. Meme choix de DETERMINISME qu'a l'ecriture (M1/M3) : la relecture
    # epingle la meme rangee que l'UPDATE, pas une autre.
    foreach ($w in $frwrites) {
        $cmd.Parameters.Clear()
        $cmd.CommandText = @"
SELECT TOP 1 CONVERT(nvarchar(max), v.[Value])
FROM TsDynDataValue v
JOIN TsDynDataEntity e ON e.EntityId=v.EntityId
JOIN TsDynDataContentType c ON c.ContentTypeId=e.ContentTypeId
JOIN TsDynDataAttribute a ON a.AttributeId=v.AttributeId
LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId=v.ValueId
WHERE e.EntityGuid=@g AND e.AppId=@app AND c.Name=@ct AND a.StaticName=@f AND vd.ValueId IS NULL
ORDER BY v.ValueId DESC
"@
        [void]$cmd.Parameters.Add("@g",[System.Data.SqlDbType]::NVarChar,64); $cmd.Parameters["@g"].Value=$w.entity_guid
        [void]$cmd.Parameters.Add("@app",[System.Data.SqlDbType]::Int); $cmd.Parameters["@app"].Value=[int]$w.target_app
        [void]$cmd.Parameters.Add("@ct",[System.Data.SqlDbType]::NVarChar,256); $cmd.Parameters["@ct"].Value=$w.content_type
        [void]$cmd.Parameters.Add("@f",[System.Data.SqlDbType]::NVarChar,256); $cmd.Parameters["@f"].Value=$w.field
        $srv = $cmd.ExecuteScalar()
        if ($null -eq $srv -or -not ([string]$srv -ceq [string]$w.value)) { $bad++; Write-Host "RELECTURE FR ECHEC: $($w.entity_guid) $($w.field)" }
    }
    if ($bad -gt 0) { throw "relecture in-tx: $bad valeur(s) non conformes - ROLLBACK" }
    # Preservation #2181 : la valeur de base du bloc, identique OCTET PAR OCTET a ce que
    # le dry-run a mesure (l'egalite exacte est plus forte qu'une empreinte, et HASHBYTES
    # est limite a 8000 octets -- le bloc en fait 13418 en UTF-16).
    # LEVIER NOMME (--fr-force, P24-54) : la garde n'accepte la reecriture de cette base
    # que pour UN nom -- le sien, GUID complet et champ, UNE fois. Le nom est ecrit ICI,
    # pas recu du payload : un payload qui presenterait un autre nom, ou deux fois le
    # bon, laisse la garde telle quelle. Sans le nom : la derniere ligne, inchangee.
    $ff = @($frwrites | Where-Object { $_.op -eq "FR_FORCE" })
    $named2181 = ($ff.Count -eq 1 -and ([string]$ff[0].entity_guid) -ieq "8A8636A4-069A-4692-A139-4773B161931B" -and ([string]$ff[0].field) -ceq "Text")
    $cmd.Parameters.Clear()
    $cmd.CommandText = "SELECT CONVERT(nvarchar(max), [Value]) FROM TsDynDataValue WHERE ValueId=@vid"
    [void]$cmd.Parameters.Add("@vid",[System.Data.SqlDbType]::Int); $cmd.Parameters["@vid"].Value=[int]$payload.expected_2181_vid
    $v2181 = $cmd.ExecuteScalar()
    if ($named2181) {
        # La base du bloc vaut desormais le REGISTRE, sur la rangee mesuree au dry-run :
        # le ValueId epingle par la branche FR_FORCE est celui du dry-run, sinon ce n'est
        # pas la rangee qu'on avait mesuree.
        if ($vidfr -ne [int]$payload.expected_2181_vid) { throw "preservation #2181 (base fr nommee) : la rangee reecrite n'est pas celle du dry-run - ROLLBACK" }
        if ($null -eq $v2181 -or -not ([string]$v2181 -ceq [string]$ff[0].value)) { throw "preservation #2181 (base fr nommee) : la base ne vaut pas le registre - ROLLBACK" }
    }
    if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq [string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de base MODIFIEE (attendu identique au dry-run) - ROLLBACK" }
    # Preservation #2182 : les 7 entites News toujours presentes (comptees dans leur
    # app cible — la carte mesuree — sinon une copie demo des memes GUID fausserait le compte).
    $cmd.Parameters.Clear()
    $cmd.CommandText = "SELECT COUNT(*) FROM TsDynDataEntity WHERE EntityGuid IN ($env:REINJECT_2182_GUIDS) AND AppId IN ($env:REINJECT_2182_APPS)"
    $n2182 = [int]$cmd.ExecuteScalar()
    if ($n2182 -ne 7) { throw "preservation #2182: $n2182/7 entites News - ROLLBACK" }

    $tx.Commit()
    $ffcount = ""; if ($frforced -gt 0) { $ffcount = " FR_FORCE=$frforced" }
    $p2181 = "#2181 identique"; if ($named2181) { $p2181 = "#2181 base fr reecrite NOMMEMENT (rangee du dry-run, valeur = registre)" }
    Write-Host "COMMIT OK: INSERT=$inserted UPDATE=$updated FORCE=$forced FR_UPDATE=$frupdated$ffcount ; relecture in-tx conforme ; $p2181 ; #2182=$n2182/7"
    $conn.Close()
}
catch {
    try { $tx.Rollback() } catch {}
    Write-Host "ROLLBACK: $($_.Exception.Message)"
    $conn.Close()
    exit 1
}
'''


def run_writer(conn, writes, fr_writes, pres_before, backup_dir, stamp, app_map) -> int:
    import os
    import subprocess
    import tempfile

    payload_file = backup_dir / f"reinject-payload-{stamp}.json"
    b2181 = pres_before["block_2181"][0] if pres_before["block_2181"] else {}
    payload_file.write_text(json.dumps({
        "writes": writes,
        "fr_writes": fr_writes,
        # Preservation par le CONTENU lui-meme : l'egalite exacte in-tx est plus forte
        # qu'une empreinte et evite la limite 8000 octets de HASHBYTES (le bloc fait
        # 6709 caracteres = 13418 octets en UTF-16). L'empreinte sha256 est rapportee
        # a part pour le journal.
        "expected_2181_value": b2181.get("value", ""),
        "expected_2181_vid": b2181.get("value_id"),
    }, ensure_ascii=False), encoding="utf-8")

    ps = WRITER_PS
    env = os.environ.copy()
    env["REINJECT_CS"] = conn
    env["REINJECT_PAYLOAD"] = str(payload_file)
    env["REINJECT_2182_GUIDS"] = ", ".join("'" + g + "'" for g in NEWS_2182_GUIDS)
    apps_2182 = sorted({app_map[p["app_id"]] for p in CURRENT_PLAN + CURRENT_FR_PLAN
                        if p["entity_guid"] in set(NEWS_2182_GUIDS)})
    if not apps_2182:
        print("REFUS d'appliquer: apps #2182 non resolues par la carte (registre sans lignes News ?)")
        return 1
    env["REINJECT_2182_APPS"] = ", ".join(str(a) for a in apps_2182)
    if not pres_before["block_2181"]:
        print("REFUS d'appliquer: bloc #2181 introuvable sur la cible (entite/champ/dim-0).")
        return 1
    proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    sys.stdout.write(proc.stdout or "")
    if proc.returncode != 0:
        sys.stderr.write((proc.stderr or "")[:800] + "\n")
        print("VERDICT: ECHEC apply (ROLLBACK)")
        return 1

    pres_after = preservation_probe(conn, app_map)
    same_2182 = pres_after["news_2182"] == pres_before["news_2182"]
    same = (pres_after["block_2181"] == pres_before["block_2181"] and same_2182)
    # Post-contrat du LEVIER NOMME (--fr-force, P24-54). Le contrat general — « APRES
    # identique a AVANT » — ne cede que sur UN point, et seulement si le plan porte
    # EXACTEMENT une reecriture FR_FORCE au nom du bloc (GUID complet, champ, une
    # fois) : alors la base du bloc doit valoir le REGISTRE apres — octet pour octet —
    # sur la rangee mesuree avant, et les 7 News #2182 rester intactes. Un FR_FORCE
    # d'un autre nom, ou deux, ne relache rien. Un plan nomme dont la base n'aurait pas
    # bouge n'est pas « preserve » : l'ecriture demandee n'a pas eu lieu.
    ff = [a for a in fr_writes if a.get("op") == "FR_FORCE"]
    nomme = (len(ff) == 1 and str(ff[0].get("entity_guid", "")).upper() == PRESERVED_2181_GUID
             and ff[0].get("field") == PRESERVED_2181_FIELD)
    avant, apres = pres_before["block_2181"], pres_after["block_2181"]
    nommee = bool(nomme and same_2182 and len(avant) == 1 and len(apres) == 1
                  and apres[0]["value_id"] == avant[0]["value_id"]
                  and apres[0]["value"] == ff[0]["value"]
                  and apres[0]["value"] != avant[0]["value"])
    conforme = nommee if nomme else same
    resultat = {"preservation_after": pres_after, "preservation_intact": same}
    if nomme:
        # La cle du levier n'apparait que si le plan nomme la base : sans lui, le fichier
        # de resultat est celui de master, octet pour octet.
        resultat["base_fr_2181_reecrite_nommee"] = nommee
    (backup_dir / f"reinject-result-{stamp}.json").write_text(
        json.dumps(resultat, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"preservation APRES identique a AVANT: {same}")
    if nommee:
        print(f"LEVIER --fr-force : base fr du bloc #2181 reecrite NOMMEMENT, comme demande — "
              f"rangee du dry-run (ValueId {apres[0]['value_id']}), apres = registre "
              f"({len(apres[0]['value'])} c.), avant = {len(avant[0]['value'])} c. ; #2182 intact ; "
              f"valeur d'avant dans reinject-fr-force-prior-{stamp}.json")
    elif nomme:
        print("LEVIER --fr-force : le plan nomme la base fr du bloc, et le post-contrat la REFUSE "
              "(base inchangee, ou differente du registre, ou autre rangee, ou #2182 touche).")
    etat = ("preservation OK" if conforme else "⚠️ PRESERVATION A QUALIFIER")
    print("VERDICT: apply termine — " + etat)
    print("Rappel lane: recycler l'app-domain par mtime web.config (sha256 inchange), jamais iisreset.")
    return 0 if conforme else 1


if __name__ == "__main__":
    sys.exit(main())
