#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""#2181 / P24-51, P24-55, P24-54, P24-63 et P24-71 - batterie de mutations du controle nomme, INDEPENDANTE des gardes.

    python tools/2181-reinject-mutations.py [--work-dir <dossier>]

Chaque mutation est une reecriture textuelle de `tools/458-eav-reinject.py` appliquee a
une COPIE (outil + module d'export + suite de gardes) ; la suite ENTIERE est jouee sur
la copie et doit rougir sur le cas nomme d'avance. La copie NON mutee (temoin) doit
rester toute verte : sans ce temoin, un rouge ne prouverait rien.

LES SERIES. N1-N13 : l'ecrasement nomme `--force` (P24-51). N14-N29 : le mode borne
`--only-cell` (P24-55) — d'abord jouees en batterie de session non commise, elles sont
ici pour etre rejouables par qui relit ; N30-N34 : les cinq mutations de la contre-revue
po-2023 de ce mode. N35-N59 : le levier nomme de la base fr du bloc, `--fr-force`
(P24-54) — parseur, classification, perimetre, transmission, writer, garde « #2181
identique », post-contrat, rapport et fichier de resultat. N60-N64 : les deux gardes de
CIBLE MANQUANTE et la ligne §5 (P24-63, contre-revue po-2023 c.6093174887 §3.4).
N65-N66 : ce que la PR #2431 REVENDIQUAIT sans l'EPINGLER (contre-revue po-2024
c.7254313361, reserves A et B) — une ligne PAR traduction nommee, et le refus d'apply
AVANT tout appel du writer. N67-N81 : la carte d'apps NOMMEE `--app-map` (P24-67,
#2421) — les deux motifs de G4 (N67, N77, N70) et la comparaison de G5 (N68, N81), G3
sur une carte nommee (N69), les trois refus de la ligne de commande — forme (N78-N80),
deux cibles (N76), app absente du registre (N75) — et le chemin du nom (N71-N74).
L'aiguille de N70 suit l'expression de `common` ecrite par W2-123 (adaptee le 02/01,
suite de #2847) : l'ancienne ne se retrouvait plus dans l'outil, et la batterie
refusait a N70 — aucune mutation suivante ne se jouait.
N82-N87 : les quatre gardes de P24-68 — G5 dit « autant » ou « plus » (N82), G6 (N83), G2
fermee pour toute app sous un nom, M-SCOPE (N84), et les trois refus d'apply restants
place apres un appel du writer (N85-N87).
N88, N90 : le rapport FR hors du repertoire courant (P24-70) — le defaut qui rend
de nouveau le chemin relatif (N88), et le rapport ecrit AVANT les refus d'apply (N90).
N91-N96 : le chemin FR_UPDATE du writer (P24-71, reserve de web2 c.7264864139) — la
base reecrite sous egalite SQL sur sa valeur d'avant ; web2 rapporte une collation
insensible a la casse, non mesuree ici. Chaque aiguille est unique a ce bloc. Mesure du
01/12 : les gardes d'avant (suite de master 22c67578, ancre de lecture deplacee — son
temoin 155/155) restent VERTES sous les six. N97-N98 : le rapport FR dit qu'il decrit le
plan (P24-71) — la cle `nature` absente, et le rapport ecrit apres le writer en apply.
N99 : le refus d'une base fr NULL mesuree vide par le dry-run (P24-71). N100 : un refus
mis en commentaire — le texte reste, la decision part.
N109-N111 (P24-76) : la classification d'une base fr NULL au dry-run (le classement
d'avant la classe FR_NULL rougit le cas nomme), et la question « la garde #2181 lit-elle
des lignes commentees ? » — mesuree NON sous ses deux formes (N110 : bornes du bloc
deplacees, vue sans shell ; N111 : bornes intactes, vue par le harnais JOUE seulement).
N101-N106 : la LISTE FERMEE du levier `--fr-force` (P24-81, #135 c.7345303588) — une
entree retiree de la liste, pour chacune des trois (N101-N103 : le nom retire doit etre
refuse, et son cas de liste rougir) ; l'exclusion du bloc levee des qu'une carte est
nommee (N104) ; le bloc nomme avec une autre base accepte (N105) ; la sauvegarde d'avant
qui porte la rangee du bloc pour toute base nommee (N106).
N107-N108 : les entrees de W2-40 dans cette liste (P24-87, #2173 c.7378251852) —
une entree retiree, une fois chacune ; le cas de liste rougit comme pour les trois autres.
Depuis le 02/01 (suite de #2847, c.8290446788), le nom `Content` de W2-40 a quitte la
liste : N108 le REINTRODUIT, et le cas qui epingle son refus rougit ; N117 fait lire le
refus d'une fiche deplacee APRES sa nomination (elle tombe alors en FR_MISSING).
Le refus d'arbre du depot n'a PAS de mutant ici : la batterie travaille sur une copie
hors de tout depot, ou cette garde est silencieuse par construction ; ses sept cas
SAUTENT, nommes, dans la copie. Il est tenu par son jumeau DANS la suite
(RapportFrHorsRepertoire.test_p24_70_mutation_refus_d_arbre…), qui ne tourne avec le
vrai emplacement de l'outil que depuis le depot : `python tools/test_458-eav-reinject-guards.py`.
Meme raison, meme remede, pour `path.resolve()` remplace par `path.absolute()` dans
`resolve_fr_report` (condition du merger de #2449, c.7311286113) : jumeau dans la suite
(RapportFrHorsRepertoire.test_p24_71_mutation_absolute…), saute dans la copie.

LA NATURE DU ROUGE. Un cas nomme peut rougir de deux facons : FAIL (une assertion a
parle) ou ERROR (une exception a traverse le cas). La batterie imprime laquelle, et
compte a part les rouges par EXCEPTION : ils disent que quelque chose a casse sous la
mutation, pas QUELLE garde a manque — un banc incomplet suffit (N75 rougissait par
`KeyError: 33` tant que le banc ne servait pas l'app du registre).

POURQUOI une batterie a part. Les mutations vivantes de la suite (ForceNomme.mutation,
WriterForce.check/block) eprouvent les HELPERS de la suite : elles etablissent que
`check()` sait voir une forme absente. Elles ne disent pas que les gardes couvrent
l'OUTIL — un cas peut passer sans rien garder, et personne ne le voit en relisant la
suite. Ici c'est l'outil qui est mute, et le cas qui doit le voir est nomme d'avance :
l'auteur des gardes ne peut pas etre le seul juge de leur pouvoir de detection.

CE QUE CELA N'ETABLIT PAS. Le script writer n'est jamais execute contre une base
(aucune base, aucune transaction) : une mutation du script est vue par les gardes de
FORME, et — depuis P24-54 — par les lignes de DECISION de la garde « #2181 identique »,
jouees sous PowerShell sur un payload factice (il faut un shell sur la machine : sans
lui, ce cas est saute et N47, N48, N51 et N111 ne sont plus vus que de forme) — et, depuis
P24-71, par les neuf lignes du bloc FR_UPDATE qui lisent la rangee et decident, jouees
de meme sur un lecteur factice. Et les
aiguilles sont textuelles : si l'outil change, une aiguille absente ARRETE la
batterie en la nommant — jamais un vert par disparition.

Sortie : code 0 si le temoin est vert et chaque mutation vue par son cas, 1 sinon.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
TOOL = "458-eav-reinject.py"
TRIO = (TOOL, "458-eav-content-export.py", "test_458-eav-reinject-guards.py")

# L'appel du writer PLACE AVANT un refus d'apply (N66, N85-N87) : un dossier de
# sauvegarde factice, jamais cree — le writer est un capteur dans la suite.
RW = ('        run_writer(conn, writes, fr_writes, pres_before, '
      'pathlib.Path(args.backup_dir or "."), "20260101T000000Z", app_map_info["map"])\n')

# La lecture de la rangee de base du chemin FR_UPDATE (P24-71), et sa fin : de la fermeture
# de la chaine SQL au refus de rangee absente. La FIN nomme `FR_UPDATE` — c'est elle qui rend
# l'aiguille unique, le jumeau FR_FORCE portant la meme lecture.
LECTURE_FRU = ("SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v "
               "WITH (UPDLOCK,HOLDLOCK)")
MILIEU_FRU = ("\nLEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId\n"
              "WHERE v.EntityId=@e AND v.AttributeId=@a AND vd.ValueId IS NULL\n"
              "ORDER BY v.ValueId DESC\n")
FIN_SELECT_FRU = ('"@\n'
                  '        [void]$cmd.Parameters.Add("@e",[System.Data.SqlDbType]::Int); '
                  '$cmd.Parameters["@e"].Value=$eid\n'
                  '        [void]$cmd.Parameters.Add("@a",[System.Data.SqlDbType]::Int); '
                  '$cmd.Parameters["@a"].Value=$aid\n'
                  '        $r = $cmd.ExecuteReader()\n'
                  '        if (-not $r.Read()) { $r.Close(); throw "FR_UPDATE')
LECTURE_FRU_COMPLET = LECTURE_FRU + MILIEU_FRU + FIN_SELECT_FRU

# (nom, [(aiguille, remplacement)], cas qui DOIT rougir)
MUTATIONS = [
    ("N1  tout conflit force (elif True)",
     [("elif (g.upper(), field, lang) in force:", "elif True:")],
     "test_sans_nom_le_conflit_refuse"),
    ("N2  jamais force (elif False)",
     [("elif (g.upper(), field, lang) in force:", "elif False:")],
     "test_nommee_la_cellule_passe_en_force"),
    ("N3  prefixe de GUID accepte",
     [("    if not FORCE_GUID_RE.match(parts[0].upper()):", "    if False:")],
     "test_parse_force"),
    ("N4  langue inconnue acceptee",
     [("parts[2] not in LANGS", "False")], "test_parse_force"),
    ("N5  FORCE hors du plan d'ecriture",
     [('WRITE_OPS = ("INSERT", "UPDATE", "FORCE")', 'WRITE_OPS = ("INSERT", "UPDATE")')],
     "test_nommee_la_cellule_passe_en_force"),
    ("N6  comparaison non ordinale (writer)",
     [(", [System.StringComparison]::Ordinal)", ")")],
     "test_une_seule_branche_et_conforme"),
    ("N7  UPDATE FORCE non epinglee (writer)",
     [('UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid',
       'UPDATE TsDynDataValue SET [Value]=@v WHERE 1=1')],
     "test_une_seule_branche_et_conforme"),
    ("N8  lecture FORCE sans verrou (writer)",
     [("v.[Value]) FROM TsDynDataValue v WITH (UPDLOCK,HOLDLOCK)",
       "v.[Value]) FROM TsDynDataValue v")],
     "test_une_seule_branche_et_conforme"),
    ("N9  plusieurs rangees acceptees (writer)",
     [('if ($n -ne 1) { throw "FORCE', 'if ($false) { throw "FORCE')],
     "test_une_seule_branche_et_conforme"),
    ("N10 fichier des valeurs d'avant absent",
     [("reinject-force-prior-{stamp}.json", "reinject-plan-{stamp}.json")],
     "test_prior_force_sauvegarde_avant_le_writer"),
    ("N11 nom inconnu non signale",
     [("    return sorted(k for k in force_keys if k not in seen)", "    return []")],
     "test_un_autre_nom_ne_force_rien"),
    ("N12 --force mal forme accepte",
     [("""f"(langue parmi {', '.join(LANGS)})")
            return 1""", """f"(langue parmi {', '.join(LANGS)})")
            return 0""")],
     "test_cli_refuse_un_force_mal_forme_avant_toute_lecture"),
    # M1 de la verification du merger de #2373 (ai-01, c.7218159963) : ce refus retire
    # laissait 38/38 VERTS. Le comportement restait sur (catch + ROLLBACK), mais rien
    # ne fixait le refus : la suite le fixe depuis, et cette batterie le re-eprouve
    # sur une copie, independamment de l'auteur du cas.
    ("N13 refus de rangee FORCE retire (M1)",
     [('if (-not $r.Read()) { $r.Close(); throw "FORCE $guid.$field dim$dim : '
       'aucune rangee a cette dimension (base modifiee depuis le dry-run?)" }',
       "# M1 : refus de rangee absente retire")],
     "test_une_seule_branche_et_conforme"),
    # P24-55 : les deux validateurs de nom sont le MEME (FORCE_GUID_RE). Un second
    # analyseur pour la meme forme de cle derive : ce mutant le montre.
    ("N14 --only-cell sans le validateur de --force",
     [("""    if parts[2] not in LANGS and parts[2] != "fr":
        return None
    if not FORCE_GUID_RE.match(parts[0].upper()):""",
       """    if parts[2] not in LANGS and parts[2] != "fr":
        return None
    if not parts[0]:""")],
     "test_parse_only_cell_formes"),
    # P24-55 (suite) : les 15 mutations du mode borne `--only-cell`, d'abord jouees en
    # batterie de session (non commise, #2405) puis rabattues ici pour etre rejouables.
    # Chacune retire UNE garde ; le cas nomme est celui qui la fixe.
    ("N15 --only-cell ne borne plus les traductions",
     [("    plan, fr_plan = CURRENT_PLAN, CURRENT_FR_PLAN\n    if only:",
       "    plan, fr_plan = CURRENT_PLAN, CURRENT_FR_PLAN\n    if False:")],
     "test_le_perimetre_borne_leve_le_blocage_et_ne_garde_que_ses_cellules"),
    ("N16 scope_plan garde toutes les traductions",
     [('    kept = [p for p in plan if (p["entity_guid"].upper(), p["field"], p["lang"]) in only]',
       "    kept = list(plan)")],
     "test_scope_plan_borne_et_garde_les_bases_fr_nommees"),
    ("N17 --only-cell ne borne plus les bases fr",
     [('    kept_fr = [p for p in fr_plan if (p["entity_guid"].upper(), p["field"], "fr") in only]',
       "    kept_fr = list(fr_plan)")],
     "test_une_base_fr_hors_perimetre_n_est_pas_comparee"),
    ("N18 un nom inconnu n'est plus refuse",
     [("        if inconnues:", "        if False:")],
     "test_un_nom_absent_du_plan_est_refuse_avant_toute_lecture"),
    ("N19 un nom --only-cell mal forme n'est plus refuse",
     [("        key = parse_only_cell(item)\n        if key is None:",
       "        key = parse_only_cell(item)\n        if False:")],
     "test_un_nom_mal_forme_est_refuse"),
    ("N20 le dry-run ne rend plus 1 sur une cellule nommee ecartee",
     [("        return 1 if (hard or noop) else 0", "        return 1 if hard else 0")],
     "test_une_cellule_nommee_ecartee_par_defaut_refuse_l_apply"),
    ("N21 l'apply ne refuse plus sur une cellule nommee ecartee",
     [('    if noop:\n        # Meme distinction qu\'au dry-run', '    if False:\n        # Meme distinction qu\'au dry-run')],
     "test_une_cellule_nommee_ecartee_par_defaut_refuse_l_apply"),
    ("N22 FR_EXCLUDED redevient un refus du dry-run",
     [('SCOPED_NO_WRITE_OPS = ("SKIP_PRESERVED_2181", "FR_DB_LOCAL")',
       'SCOPED_NO_WRITE_OPS = ("SKIP_PRESERVED_2181", "FR_DB_LOCAL", "FR_EXCLUDED")')],
     "test_une_base_fr_nommee_exclue_est_montree_a_blanc_et_refusee_a_l_apply"),
    ("N23 FR_DB_LOCAL n'est plus une op sans ecriture",
     [('SCOPED_NO_WRITE_OPS = ("SKIP_PRESERVED_2181", "FR_DB_LOCAL")',
       'SCOPED_NO_WRITE_OPS = ("SKIP_PRESERVED_2181",)')],
     "test_une_reference_file_nommee_est_refusee"),
    ("N24 SKIP_PRESERVED_2181 n'est plus une op sans ecriture",
     [('SCOPED_NO_WRITE_OPS = ("SKIP_PRESERVED_2181", "FR_DB_LOCAL")',
       'SCOPED_NO_WRITE_OPS = ("FR_DB_LOCAL",)')],
     "test_une_cellule_nommee_ecartee_par_defaut_refuse_l_apply"),
    ("N25 la politique de base fr n'est plus montree",
     [('SCOPED_POLICY_OPS = ("FR_EXCLUDED",)', "SCOPED_POLICY_OPS = ()")],
     "test_une_base_fr_nommee_exclue_est_montree_a_blanc_et_refusee_a_l_apply"),
    ("N26 la politique de base fr ne refuse plus l'apply",
     [('    if policy:\n        print("REFUS d\'appliquer: cellule(s) nommee(s)',
       '    if False:\n        print("REFUS d\'appliquer: cellule(s) nommee(s)')],
     "test_la_passe_de_onze_cellules_de_w2_09_se_joue_a_blanc"),
    ("N27 le verdict annonce pret a appliquer malgre une exclusion",
     [("        elif policy:", "        elif False:")],
     "test_la_passe_de_onze_cellules_de_w2_09_se_joue_a_blanc"),
    ("N28 --only-cell accepte une langue inconnue",
     [('    if parts[2] not in LANGS and parts[2] != "fr":', "    if False:")],
     "test_parse_only_cell_formes"),
    ("N29 --only-cell ne normalise pas le GUID en majuscules",
     [("""    if parts[2] not in LANGS and parts[2] != "fr":
        return None
    if not FORCE_GUID_RE.match(parts[0].upper()):
        return None
    return (parts[0].upper(), parts[1], parts[2])""",
       """    if parts[2] not in LANGS and parts[2] != "fr":
        return None
    if not FORCE_GUID_RE.match(parts[0].upper()):
        return None
    return (parts[0], parts[1], parts[2])""")],
     "test_parse_only_cell_formes"),
    # P24-55 (contre-revue po-2023 c.6093174887, §3.1 à §3.3) : les cinq mutations
    # que cette revue nommait « non vues » sur la tête d2c59224. Chacune retire UNE
    # garde du mode borne ; le cas qui la fixe est nomme d'avance.
    ("N30 le plan d'ecriture n'est plus borne (plan complet)",
     [("    writes = planned_writes(actions)",
       "    writes = planned_writes(compute_actions(CURRENT_PLAN, target, "
       "app_map_info[\"map\"], allow_preserved=args.include_preserved_2181, "
       "force=force_keys))")],
     "test_l_apply_borne_ne_transmet_au_writer_que_les_cellules_nommees"),
    ("N31 les bases fr ecrites ne sont plus bornees (plan complet)",
     [('    fr_writes = [{**a, "op": "FR_UPDATE"} for a in fr_actions if a["op"] == "FR_DRIFT"]',
       '    fr_writes = [{**a, "op": "FR_UPDATE"} for a in compute_fr_actions(CURRENT_FR_PLAN, '
       'target, app_map_info["map"], excludes) if a["op"] == "FR_DRIFT"]')],
     "test_l_apply_borne_ne_transmet_au_writer_que_les_cellules_nommees"),
    ("N32 le reglage ecarte bloque meme hors perimetre (noop)",
     [("    noop = named_cells_not_written(actions, fr_actions) if only else []",
       "    noop = named_cells_not_written(actions, fr_actions)")],
     "test_sans_only_cell_les_reglages_hors_perimetre_ne_bloquent_pas"),
    ("N33 la politique de base fr bloque meme hors perimetre (policy)",
     [("    policy = named_cells_policy(actions, fr_actions) if only else []",
       "    policy = named_cells_policy(actions, fr_actions)")],
     "test_sans_only_cell_les_reglages_hors_perimetre_ne_bloquent_pas"),
    ("N34 --force hors perimetre n'est plus refuse",
     [("    if unknown:", "    if False:")],
     "test_force_hors_perimetre_est_refuse"),
    # P24-54 : le levier nomme de la base fr du bloc, `--fr-force GUID:CHAMP`. Chaque
    # mutation retire UNE decision ; le cas qui la fixe est nomme d'avance.
    ("N35 --fr-force accepte n'importe quel nom",
     [("        if key not in FR_FORCE_NAMES:", "        if False:")],
     "test_le_nom_faux_est_refuse_avant_toute_lecture"),
    ("N36 --fr-force mal forme accepte (GUID incomplet)",
     [("""    if len(parts) != 2 or not parts[1]:
        return None
    if not FORCE_GUID_RE.match(parts[0].upper()):
        return None""", """    if len(parts) != 2 or not parts[1]:
        return None""")],
     "test_le_nom_faux_est_refuse_avant_toute_lecture"),
    ("N37 le levier ne leve pas l'exclusion",
     [("        excludes.discard(levier)", "        pass")],
     "test_le_nom_complet_reecrit_la_base"),
    ("N38 une base nommee reste classee FR_DRIFT",
     [('            op = "FR_FORCE" if (g.upper(), field) in named else "FR_DRIFT"',
       '            op = "FR_DRIFT"')],
     "test_le_nom_complet_reecrit_la_base"),
    ("N39 toute base qui derive devient FR_FORCE",
     [('(g.upper(), field) in named else "FR_DRIFT"', 'True else "FR_DRIFT"')],
     "test_une_base_fr_nommee_hors_bloc_se_reecrit"),
    ("N40 exclue et nommee sur la meme base : plus de refus",
     [("        if key in excluded_by_name:", "        if False:")],
     "test_exclue_et_nommee_sur_la_meme_base_refuse"),
    ("N41 --fr-force hors perimetre accepte",
     [('        if hors_plan:', '        if False:')],
     "test_le_levier_hors_perimetre_est_refuse"),
    ("N42 la base nommee n'est pas transmise au writer",
     [('    fr_writes += [{**a, "op": "FR_FORCE"} for a in fr_actions if a["op"] == "FR_FORCE"]',
       "    pass")],
     "test_l_apply_transmet_un_fr_force_et_sauvegarde_l_avant_avant_le_writer"),
    ("N43 fichier des valeurs d'avant d'une base nommee absent",
     [("reinject-fr-force-prior-{stamp}.json", "reinject-fr-force-aucun-{stamp}.json")],
     "test_l_apply_transmet_un_fr_force_et_sauvegarde_l_avant_avant_le_writer"),
    ("N44 la branche FR_FORCE tombe dans FR_UPDATE (sans continue)",
     [("            $frforced++\n            continue\n", "            $frforced++\n")],
     "test_une_seule_branche_fr_force_et_conforme"),
    ("N45 FR_FORCE : la valeur d'avant n'est plus verifiee (writer)",
     [('throw "FR_FORCE $guid.$field : la valeur en base n\'est plus celle du dry-run - ROLLBACK"',
       'Write-Host "FR_FORCE : valeur d\'avant differente, on ecrit quand meme"')],
     "test_une_seule_branche_fr_force_et_conforme"),
    ("N46 FR_FORCE : plusieurs rangees acceptees (writer)",
     [('if ($n -ne 1) { throw "FR_FORCE', 'if ($false) { throw "FR_FORCE')],
     "test_une_seule_branche_fr_force_et_conforme"),
    ("N47 la garde accepte n'importe quel nom de FR_FORCE",
     [('([string]$ff[0].entity_guid) -ieq "8A8636A4-069A-4692-A139-4773B161931B"',
       '([string]$ff[0].entity_guid) -ieq ([string]$ff[0].entity_guid)')],
     "test_la_garde_est_jouee_sous_powershell"),
    ("N48 la garde accepte le nom plusieurs fois",
     [("$ff.Count -eq 1 -and ", "$ff.Count -ge 1 -and ")],
     "test_la_garde_est_jouee_sous_powershell"),
    ("N49 la garde ne verifie plus la rangee reecrite",
     [("if ($vidfr -ne [int]$payload.expected_2181_vid) { throw", "if ($false) { throw")],
     "test_la_garde_est_jouee_sous_powershell"),
    ("N50 la garde ne verifie plus que la base vaut le registre",
     [('if ($null -eq $v2181 -or -not ([string]$v2181 -ceq [string]$ff[0].value)) { throw',
       "if ($false) { throw")],
     "test_la_garde_est_jouee_sous_powershell"),
    ("N51 le refus d'avant ne depend plus du nom (garde sans condition)",
     [("if (-not $named2181 -and (", "if ((")],
     "test_la_garde_est_jouee_sous_powershell"),
    ("N52 le post-contrat accepte toute base changee",
     [("    conforme = nommee if nomme else same", "    conforme = True")],
     "test_sans_fr_force_une_base_changee_est_un_echec"),
    ("N53 le post-contrat suit un FR_FORCE d'un autre nom",
     [("""    nomme = (len(ff) == 1 and str(ff[0].get("entity_guid", "")).upper() == PRESERVED_2181_GUID
             and ff[0].get("field") == PRESERVED_2181_FIELD)""",
       "    nomme = (len(ff) == 1)")],
     "test_un_fr_force_d_un_autre_nom_ne_relache_rien"),
    ("N54 le post-contrat ne compare plus la base au registre",
     [('                  and apres[0]["value"] == ff[0]["value"]\n', "\n")],
     "test_base_apres_differente_du_registre_est_un_echec"),
    ("N55 le post-contrat ne verifie plus la rangee mesuree",
     [('                  and apres[0]["value_id"] == avant[0]["value_id"]\n', "\n")],
     "test_autre_rangee_est_un_echec"),
    ("N56 le post-contrat ne verifie plus les News #2182",
     [("nommee = bool(nomme and same_2182 and len(avant) == 1", "nommee = bool(nomme and len(avant) == 1")],
     "test_une_news_2182_disparue_est_un_echec"),
    ("N57 le post-contrat accepte un plan nomme dont la base n'a pas bouge",
     [('                  and apres[0]["value"] != avant[0]["value"])', "                  and True)")],
     "test_le_nom_une_base_deja_egale_au_registre_n_est_pas_une_reecriture"),
    ("N58 le rapport porte la section du levier meme sans levier",
     [('                   | ({"fr_named": named_report} if named_report else {}),',
       '                   | ({"fr_named": named_report}),')],
     "test_sans_le_levier_le_bloc_reste_exclu"),
    ("N59 le fichier de resultat porte la cle du levier meme sans levier",
     [("    if nomme:\n", "    if True:\n")],
     "test_sans_fr_force_une_base_intacte_est_conforme"),
    # P24-63 (§3.4 de la contre-revue po-2023 c.6093174887) : les deux gardes de
    # CIBLE MANQUANTE, et la ligne §5. Ces gardes sont ANTERIEURES a #2405 et
    # n'etaient eprouvees par AUCUN cas : une garde non eprouvee est une garde qui
    # peut disparaitre sans que rien ne rougisse. Chaque mutation retire UNE garde ;
    # le cas qui la fixe est nomme d'avance.
    ("N60 la cible manquante ne bloque plus le dry-run",
     [("        hard = conflicts or missing or fr_missing",
       "        hard = conflicts or fr_missing")],
     "test_le_dry_run_refuse_la_cellule_sans_entite_resolue"),
    ("N61 la cible manquante ne bloque plus l'apply",
     [("    if conflicts or missing or fr_missing:",
       "    if conflicts or fr_missing:")],
     "test_l_apply_refuse_la_cellule_sans_entite_resolue"),
    ("N62 la base fr sans valeur ne bloque plus le dry-run",
     [("        hard = conflicts or missing or fr_missing",
       "        hard = conflicts or missing")],
     "test_le_dry_run_refuse_la_base_fr_sans_valeur_sur_la_cible"),
    ("N63 la base fr sans valeur ne bloque plus l'apply",
     [("    if conflicts or missing or fr_missing:",
       "    if conflicts or missing:")],
     "test_l_apply_refuse_la_base_fr_sans_valeur_sur_la_cible"),
    ("N64 la base fr hors perimetre n'est plus signalee par traduction",
     [('            if (p["entity_guid"].upper(), p["field"], "fr") not in only:',
       "            if False:")],
     "test_la_base_fr_non_nommee_est_signalee_par_traduction"),
    # N65-N66 : les deux reserves de la contre-revue po-2024 (c.7254313361) sur la
    # PR #2431. Elles ne sont visibles qu'APRES que les cas les eprouvent — chacune
    # a laisse la suite 99/99 VERTE sur la tete 7c28dc7f :
    #   - N65 = sa V1 : un cas a UNE traduction nommee ne distingue pas « une ligne
    #     par traduction » de « une ligne, la premiere » ;
    #   - N66 = sa V6 : le capteur du writer etait muet (lambda: 0) — « le refus
    #     precede toute ecriture » n'etait tenu par aucun cas.
    # N66 nomme des arguments qui EXISTENT a cette ligne (backup_dir et stamp ne sont
    # definis qu'APRES le refus) : le rouge doit venir de l'assertion du cas, pas
    # d'un NameError.
    ("N65 la ligne §5 n'est imprimee que pour la premiere traduction",
     [('        for p in plan:\n'
       '            if (p["entity_guid"].upper(), p["field"], "fr") not in only:',
       '        for p in plan[:1]:\n'
       '            if (p["entity_guid"].upper(), p["field"], "fr") not in only:')],
     "test_la_base_fr_non_nommee_est_signalee_par_traduction"),
    ("N66 le refus d'apply passe APRES un appel du writer",
     [('    if conflicts or missing or fr_missing:\n'
       '        print("REFUS d\'appliquer: conflits ou cibles manquantes non arbitres.")\n'
       '        return 1',
       '    if conflicts or missing or fr_missing:\n'
       '        run_writer(conn, writes, fr_writes, pres_before,\n'
       '                   pathlib.Path(args.backup_dir or "."), "20260101T000000Z", app_map_info["map"])\n'
       '        print("REFUS d\'appliquer: conflits ou cibles manquantes non arbitres.")\n'
       '        return 1')],
     "test_l_apply_refuse_la_cellule_sans_entite_resolue"),
    # N67-N81 : la carte d'apps NOMMEE, `--app-map` (P24-67, arbitrage ai-01
    # c.7256010935, voie (a)). Les gardes G4 et G5 sont NEUVES : une garde qui n'a
    # jamais rougi peut disparaitre sans que rien ne le dise. G4 a DEUX motifs, et ses
    # deux `raise` partagent leur prefixe : une seule aiguille les aurait neutralises
    # ensemble, et un seul cas aurait repondu pour deux gardes (N67, N77). G3 (N69) ne
    # change pas — le cas nomme est celui ou SEUL le nom mene a la non-injectivite. Les
    # trois refus de la ligne de commande ont chacun le leur (N75-N78, et N79-N80 pour
    # la forme). Les mutations N71-N74 portent sur le chemin du nom (branche,
    # transmission, preuve) : un levier qui s'affiche sans agir, ou qui agit sans
    # s'afficher, est le defaut de ce grain.
    ("N67 --app-map : G4 neutralisee (app nommee non candidate)",
     [('raise SystemExit(f"REFUS (G4): app {a} — app cible nommee {tgt} n\'est',
       'print(f"REFUS (G4): app {a} — app cible nommee {tgt} n\'est')],
     "test_g4_l_app_nommee_doit_etre_candidate"),
    ("N68 --app-map : G5 neutralisee (egalite de GUID communs)",
     [('raise SystemExit(f"REFUS (G5)', 'print(f"REFUS (G5)')],
     "test_g5_une_egalite_de_guids_communs_refuse_le_nom"),
    ("N69 --app-map : G3 neutralisee sur une carte NOMMEE",
     [('raise SystemExit(f"REFUS (G3)', 'print(f"REFUS (G3)')],
     "test_g3_une_carte_nommee_non_injective_refuse"),
    # N70 : l'aiguille suit l'expression de `common` telle que W2-123 l'a ecrite (la rangee
    # fr-FR s'ajoute a la rangee de base dans l'union) — sans changer le sens de la mutation.
    # L'aiguille d'avant (`len({g for g, _ in kv} & d["guids"])`) ne se retrouve plus dans
    # l'outil depuis W2-123 : la batterie refusait sur N70 (« aiguille absente ») et aucune
    # mutation suivante ne se jouait.
    ("N70 --app-map : les GUID communs sont l'overlap, pas l'intersection",
     [('len(({g for g, _ in by_cand.get(cand, {})}\n'
       '                             | {g for g, _ in fr_cand.get(cand, {})}) & d["guids"])',
       'len({g for g, _ in by_cand.get(cand, {})}\n'
       '                             | {g for g, _ in fr_cand.get(cand, {})})')],
     "test_g4_aucun_guid_commun_refuse"),
    ("N71 --app-map : la carte nommee n'entre jamais dans build_app_map",
     [("        if a in named_map:", "        if False:")],
     "test_l_app_48_une_seule_cellule_passe_avec_le_nom"),
    ("N72 --app-map : le nom ne parvient pas a la carte (globale vide)",
     [("    CURRENT_NAMED_APP_MAP = named_app_map", "    CURRENT_NAMED_APP_MAP = {}")],
     "test_l_app_48_une_seule_cellule_passe_avec_le_nom"),
    ("N73 --app-map : la carte nommee survit au run suivant",
     [("    CURRENT_NAMED_APP_MAP = named_app_map",
       "    if named_app_map:\n        CURRENT_NAMED_APP_MAP = named_app_map")],
     "test_le_nom_ne_survit_pas_a_un_run_sans_levier"),
    ("N74 --app-map : la carte nommee s'imprime comme une mesure",
     [('        if e.get("nommee"):', "        if False:")],
     "test_l_app_48_une_seule_cellule_passe_avec_le_nom"),
    ("N75 --app-map : une app absente du registre n'est plus refusee",
     [("    if absentes:", "    if False:")],
     "test_une_app_absente_du_registre_est_refusee"),
    ("N76 --app-map : deux cibles pour une meme app ne refusent plus",
     [("        if src_app in named_app_map and named_app_map[src_app] != tgt_app:",
       "        if False:")],
     "test_deux_cibles_pour_une_meme_app_refuse"),
    ("N77 --app-map : G4 neutralisee (aucun GUID commun)",
     [('raise SystemExit(f"REFUS (G4): app {a} — app cible nommee {tgt} sans',
       'print(f"REFUS (G4): app {a} — app cible nommee {tgt} sans')],
     "test_g4_aucun_guid_commun_refuse"),
    ("N78 --app-map : un nom mal forme n'est plus refuse",
     [("    if pair is None:", "    if False:")],
     "test_le_nom_mal_forme_est_refuse_avant_toute_lecture"),
    ("N79 --app-map : la forme accepte un zero de tete",
     [('APP_MAP_ID_RE = re.compile(r"^(?:0|[1-9][0-9]*)$")',
       'APP_MAP_ID_RE = re.compile(r"[0-9]+")')],
     "test_parse_app_map_formes"),
    ("N80 --app-map : la forme laisse passer un troisieme membre",
     [("    if len(parts) != 2 or not all(APP_MAP_ID_RE.match(p) for p in parts):",
       "    if not all(APP_MAP_ID_RE.match(p) for p in parts):")],
     "test_parse_app_map_formes"),
    ("N81 --app-map : G5 ne voit que le depassement (>= devient >)",
     [('if s["app"] != tgt and common[s["app"]] >= common[tgt])',
       'if s["app"] != tgt and common[s["app"]] > common[tgt])')],
     "test_g5_une_egalite_de_guids_communs_refuse_le_nom"),
    # N82-N87 : P24-68, les quatre gardes en un grain (lecture du merger c.7262099552
    # sur #2433, et mutant A1 d'ai-01 sur #2431, c.7255917658). N82 : le message de G5
    # dit « PLUS » pour un rival strictement plus fort — un mot unique pour les deux
    # cas envoyait chercher une egalite qui n'existe pas. N83 : G6, le nom qui contredit
    # un vainqueur que G2 aurait accepte. N84 : M-SCOPE, G2 fermee pour toutes les apps
    # des qu'un nom est donne (les DEUX motifs de G2, une seule aiguille par motif).
    # N85-N87 : le refus d'apply APRES un appel du writer, pour les trois refus que N66
    # ne couvrait pas (reglage, politique, --backup-dir absent) — jumeaux de N66.
    ("N82 --app-map : G5 dit « autant » pour un rival plus fort",
     [("PLUS qu'un autre candidat", "autant qu'un autre candidat")],
     "test_p24_68_g5_un_rival_strictement_plus_fort_est_nomme"),
    ("N83 --app-map : G6 neutralisee (nom contredisant un vainqueur accepte)",
     [('raise SystemExit(f"REFUS (G6)', 'print(f"REFUS (G6)')],
     "test_p24_68_g6_un_nom_qui_contredit_un_vainqueur_accepte_est_refuse"),
    ("N84 --app-map : G2 neutralisee pour toute app des qu'un nom est donne (M-SCOPE)",
     [('if win["matched"] == 0:', 'if win["matched"] == 0 and not named_map:'),
      ('if len(scored) > 1 and scored[1]["matched"] >= win["matched"]:',
       'if len(scored) > 1 and scored[1]["matched"] >= win["matched"] and not named_map:')],
     "test_p24_68_m_scope_avec_un_nom_une_autre_app_sans_marge_reste_refusee"),
    ("N85 le refus de reglage (noop) passe APRES un appel du writer",
     [('        print("REFUS d\'appliquer: cellule(s) nommee(s) qu\'un reglage ecarte de l\'ecriture "',
       RW + '        print("REFUS d\'appliquer: cellule(s) nommee(s) qu\'un reglage ecarte de l\'ecriture "')],
     "test_p24_68_le_refus_de_reglage_precede_tout_appel_du_writer"),
    ("N86 le refus de politique passe APRES un appel du writer",
     [('        print("REFUS d\'appliquer: cellule(s) nommee(s) exclue(s) par la politique de base fr "',
       RW + '        print("REFUS d\'appliquer: cellule(s) nommee(s) exclue(s) par la politique de base fr "')],
     "test_p24_68_le_refus_de_politique_precede_tout_appel_du_writer"),
    ("N87 le refus --backup-dir absent passe APRES un appel du writer",
     [('        print("REFUS: --apply exige --backup-dir (hors depot).")',
       RW + '        print("REFUS: --apply exige --backup-dir (hors depot).")')],
     "test_p24_68_le_refus_dossier_de_sauvegarde_absent_precede_tout_appel_du_writer"),
    ("N88 rapport FR : sans dossier, le defaut redevient le repertoire courant",
     [("        if not base:\n            return None\n",
       "        if not base:\n            return pathlib.Path(FR_REPORT_NAME)\n")],
     "test_p24_70_sans_dossier_le_rapport_ne_secrit_pas_dans_le_repertoire_courant"),
    ("N90 rapport FR : ecrit AVANT les refus d'apply (un apply refuse le laisse)",
     [("    if conflicts or missing or fr_missing:\n        print(\"REFUS d'appliquer: conflits",
       "    if report_path is not None:\n        write_fr_report(report_path, report_payload)\n"
       "    if conflicts or missing or fr_missing:\n        print(\"REFUS d'appliquer: conflits")],
     "test_p24_70_apply_refuse_ne_cree_meme_pas_le_dossier_du_rapport"),
    # N91-N96 : P24-71 (#2421) — le chemin FR_UPDATE porte la discipline de FR_FORCE
    # (reserve de web2 c.7264864139 : une base qui n'avait change que par la casse etait
    # ecrasee). Chaque aiguille est UNIQUE au bloc FR_UPDATE — elle nomme `FR_UPDATE` ou
    # `@vid0` — : le jumeau FR_FORCE porte les memes lignes, et un mutant qui le toucherait
    # aussi serait vu par SES gardes, pas par celles du chemin FR_UPDATE. Le cas nomme est
    # la lecture du bloc ; chaque decision a de plus son propre cas dans la suite.
    ("N91 FR_UPDATE : retour a l'egalite SQL (decision retiree, v.[Value]=@old dans le UPDATE)",
     [('if (-not [string]::Equals([string]$cur, [string]$old, '
       '[System.StringComparison]::Ordinal)) {\n'
       '            throw "FR_UPDATE $guid.$field : la valeur en base n\'est plus celle du '
       'dry-run - ROLLBACK"\n        }\n', ""),
      ('UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid0',
       'UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid0 AND v.[Value]=@old')],
     "test_p24_71_une_seule_branche_fr_update_et_conforme"),
    ("N92 FR_UPDATE : comparaison non ordinale",
     [('[string]::Equals([string]$cur, [string]$old, [System.StringComparison]::Ordinal)) {\n'
       '            throw "FR_UPDATE', '($cur -eq $old)) {\n            throw "FR_UPDATE')],
     "test_p24_71_une_seule_branche_fr_update_et_conforme"),
    ("N93 FR_UPDATE : lecture de la rangee sans verrou",
     [(LECTURE_FRU_COMPLET,
       LECTURE_FRU.replace(" WITH (UPDLOCK,HOLDLOCK)", "") + MILIEU_FRU + FIN_SELECT_FRU)],
     "test_p24_71_une_seule_branche_fr_update_et_conforme"),
    ("N94 FR_UPDATE : ecriture non epinglee par son ValueId",
     [('UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid0',
       'UPDATE TsDynDataValue SET [Value]=@v WHERE EntityId=@e')],
     "test_p24_71_une_seule_branche_fr_update_et_conforme"),
    ("N95 FR_UPDATE : la rangee epinglee peut etre une traduction (filtre dim-0 retire)",
     [(LECTURE_FRU_COMPLET,
       LECTURE_FRU + MILIEU_FRU.replace(" AND vd.ValueId IS NULL", "") + FIN_SELECT_FRU)],
     "test_p24_71_une_seule_branche_fr_update_et_conforme"),
    ("N96 FR_UPDATE : la valeur d'avant comparee n'est plus celle du dry-run",
     [("        $val = $w.value; $old = $w.db_value; $app = [int]$w.target_app",
       "        $val = $w.value; $old = $w.value; $app = [int]$w.target_app")],
     "test_p24_71_une_seule_branche_fr_update_et_conforme"),
    # N97-N98 : le rapport FR dit ce qu'il decrit (P24-71, lecture du merger de #2449,
    # c.7311286113) — le plan mesure au dry-run, ecrit en apply AVANT l'appel du writer.
    # N98 est vu par son cas nomme et aussi par un cas de sauvegarde existant ; les deux
    # lisent le dossier a l'instant de l'appel du writer.
    ("N97 rapport FR : la cle nature absente",
     [('json.dumps({"nature": NATURE_RAPPORT_FR,\n                    "fr_drift": report,',
       'json.dumps({"fr_drift": report,')],
     "test_p24_71_le_rapport_dit_qu_il_decrit_le_plan_et_non_le_resultat"),
    ("N98 rapport FR : ecrit APRES le writer en apply",
     [("    if report_path is not None:  # jamais None ici : --apply exige --backup-dir\n"
       "        write_fr_report(report_path, report_payload)\n", ""),
      ('    return run_writer(conn, writes, fr_writes, pres_before, backup_dir, stamp, app_map_info["map"])\n',
       '    rc_w = run_writer(conn, writes, fr_writes, pres_before, backup_dir, stamp, app_map_info["map"])\n'
       "    if report_path is not None:\n        write_fr_report(report_path, report_payload)\n"
       "    return rc_w\n")],
     "test_p24_71_le_rapport_dit_qu_il_decrit_le_plan_et_non_le_resultat"),
    # N99 : le refus d'une base fr NULL (P24-71). Le dry-run lit NULL comme vide ; sans
    # ce refus, la comparaison ordinale laisse passer la base NULL mesuree vide, et
    # l'ancien chemin ne l'ecrivait pas. Les lignes jouees le voient aussi (variante
    # `base_null_acceptee`), quand un PowerShell est disponible.
    ("N99 FR_UPDATE : une base NULL mesuree vide est acceptee (refus retire)",
     [("if ($null -eq $cur -or $cur -is [System.DBNull]) {\n"
       '            throw "FR_UPDATE $guid.$field : la base fr est NULL (le dry-run l\'a lue comme '
       'vide) - ROLLBACK"\n        }\n', "")],
     "test_p24_71_une_seule_branche_fr_update_et_conforme"),
    # N100 : un refus en COMMENTAIRE. Le texte du `throw` reste dans le bloc ; lu avec
    # ses commentaires, il passait pour une decision — et le bloc vide est valide en
    # PowerShell : le chemin FR_UPDATE n'ecarte plus rien.
    ("N101 entree bloc retiree", [('    (PRESERVED_2181_GUID, PRESERVED_2181_FIELD): "#2181 c.7218258887 ; #2181 c.7256008446 (decision 2)",\n', '')], "test_la_liste_est_fermee_et_chaque_entree_cite_sa_decision"),
    ("N102 entree Light retiree", [('    (DOWNLOAD_LIGHT_GUID, "Link"): "#135 c.7345303588 (decision de coordination du 02/12)",\n', '')], "test_la_liste_est_fermee_et_chaque_entree_cite_sa_decision"),
    ("N103 entree A0 retiree", [('    (DOWNLOAD_A0_GUID, "Link"): "#135 c.7345303588 (decision de coordination du 02/12)",\n', '')], "test_la_liste_est_fermee_et_chaque_entree_cite_sa_decision"),
    ("N104 exclusion du bloc levee par toute carte", [('    if levier in named:', '    if named:')], "test_nommer_une_carte_ne_leve_pas_l_exclusion_du_bloc"),
    ("N105 bloc et carte acceptes", [('    if len(named) > 1 and levier in named:', '    if False:')], "test_le_bloc_nomme_avec_une_autre_base_est_refuse"),
    ("N106 mauvais identifiant sauvegarde", [('(target.get("existing_vid") or {}).get(', '(lambda *_: b2181.get("value_id"))(')], "test_la_sauvegarde_d_avant_porte_la_rangee_de_chaque_base"),
    # N107-N108 : les entrees de W2-40 dans la liste fermee. Meme principe que N101-N103
    # — une entree retiree, une fois ; le cas de liste rougit.
    # N108, depuis le 02/01 (suite de #2847, c.8290446788) : le nom `Content` de W2-40
    # (857B89C4…) a QUITTE la liste — son actu est une fiche deplacee. Retiree, elle ne
    # peut plus l'etre deux fois : la mutation la REINTRODUIT apres celle du lien, et le
    # cas qui epingle le refus de ce nom rougit.
    ("N107 entree W2-40 lien retiree", [('    (W2_40_LINK_GUID, "Link"): "#2173 c.7378251852 (decision d\'ai-01 du 03/12)",\n', '')], "test_la_liste_est_fermee_et_chaque_entree_cite_sa_decision"),
    ("N108 entree W2-40 actu reintroduite",
     [('    (W2_40_LINK_GUID, "Link"): "#2173 c.7378251852 (decision d\'ai-01 du 03/12)",\n',
       '    (W2_40_LINK_GUID, "Link"): "#2173 c.7378251852 (decision d\'ai-01 du 03/12)",\n'
       '    ("857B89C4-AE62-4376-AC23-C728213800D9", "Content"): "avant le 02/01",\n')],
     "test_le_nom_sorti_de_la_liste_est_refuse_et_son_retour_est_vu"),
    ("N100 FR_UPDATE : le refus ordinal est commente (bloc vide)",
     [('            throw "FR_UPDATE $guid.$field : la valeur en base n\'est plus celle du '
       'dry-run - ROLLBACK"\n',
       '            # throw "FR_UPDATE $guid.$field : la valeur en base n\'est plus celle du '
       'dry-run - ROLLBACK"\n')],
     "test_p24_71_une_seule_branche_fr_update_et_conforme"),
    # N109-N111 (P24-76, #2181 c.7324720212).
    # N109 : la base NULL relue comme une chaine vide et classee FR_DRIFT — le defaut
    # que le dry-run promettait a l'apply, qui le refuse.
    ("N109 FR : la base NULL classee FR_DRIFT (classement d'avant)",
     [("        elif (ta, g, field, 0) in null_base:\n", "        elif False:\n")],
     "test_le_dry_run_refuse_la_base_fr_nulle_avec_le_motif_de_l_apply"),
    # N110-N111 : la garde « #2181 identique » lit-elle des lignes commentees ? Mesure
    # du 06/12 : NON, de deux facons. Le refus mis en commentaire tel quel (N110) fait
    # tomber les bornes du bloc — la lecture le voit sans shell. Le refus commente sous
    # des bornes INTACTES (N111) n'est vu que par le harnais JOUE : le cas
    # `sans_FR_FORCE_base_modifiee` n'obtient plus son throw (il faut un PowerShell).
    ("N110 garde #2181 : le refus d'avant mis en commentaire (bornes du bloc deplacees)",
     [('    if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
       '[string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de '
       'base MODIFIEE (attendu identique au dry-run) - ROLLBACK" }\n',
       '    # if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
       '[string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de '
       'base MODIFIEE (attendu identique au dry-run) - ROLLBACK" }\n')],
     "test_la_garde_est_lue_dans_le_script"),
    ("N111 garde #2181 : le refus d'avant commente, bornes du bloc intactes",
     [('    if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
       '[string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de '
       'base MODIFIEE (attendu identique au dry-run) - ROLLBACK" }\n',
       '    if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
       '[string]$payload.expected_2181_value))) { }\n'
       '    # if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
       '[string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de '
       'base MODIFIEE (attendu identique au dry-run) - ROLLBACK" }\n')],
     "test_la_garde_est_jouee_sous_powershell"),
    # N112-N116 : increment po-2023 sur P24-76 (#2538). V2 et V6 sont les deux mutants
    # de la revue ai-01 (c.7457725818) qui traversaient #2537.
    # N112 : la garde « #2181 identique » LUE. Decision morte, refus d'avant present EN
    # COMMENTAIRE (ligne `#`). La lecture brute (`count(self.REFUS)`) le comptait pour
    # present : VERT avant le filtre `code()` de la classe, ROUGE apres. Le harnais JOUE
    # voyait deja cette forme (N111, sous PowerShell) ; ce mutant donne a la LECTURE son
    # propre temoin, qui ne depend pas d'un shell.
    ("N112 garde #2181 lue : decision morte, refus d'avant en commentaire de ligne",
     [('    if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
       '[string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de '
       'base MODIFIEE (attendu identique au dry-run) - ROLLBACK" }\n',
       '    if (-not $named2181 -and ($false)) { }\n'
       '    # if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
       '[string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de '
       'base MODIFIEE (attendu identique au dry-run) - ROLLBACK" }\n')],
     "test_la_garde_est_lue_dans_le_script"),
    # N113 (V2) : le dernier gagnant n'efface plus un NULL anterieur. L'ecrivain epingle
    # sa rangee par `ORDER BY v.ValueId DESC` : un NULL d'une rangee ANTERIEURE,
    # recouvert par un gagnant non NULL, n'est pas la base. Sans le `discard`, le dry-run
    # refuse (FR_NULL) une reecriture que l'apply accomplit — le defaut de P24-76 en
    # miroir. #2537 portait le bon code sans cas qui le tienne.
    ("N113 FR : un NULL anterieur n'est plus efface par le dernier gagnant",
     [('            null_base.discard((a, g, row["field"], dim))\n', "            pass\n")],
     "test_un_null_anterieur_recouvert_par_un_gagnant_non_nul_est_une_reecriture"),
    # N114 (V6) : le motif du dry-run (FR_NULL_REASON) paraphrase, l'ecrivain inchange.
    # Les tests de #2537 comparent la sortie du dry-run a la CONSTANTE ; le texte que
    # leve l'ecrivain (source PowerShell) est un litteral distinct — le dry-run annoncait
    # un motif que l'apply ne dirait pas.
    ("N114 FR : le motif du dry-run (FR_NULL_REASON) paraphrase, l'ecrivain inchange",
     [('FR_NULL_REASON = "la base fr est NULL (le dry-run l\'a lue comme vide) - ROLLBACK"',
       'FR_NULL_REASON = "la base fr est NULL (le dry-run l\'a lue comme une chaine '
       'vide) - ROLLBACK"')],
     "test_le_motif_que_leve_l_ecrivain_est_celui_du_dry_run"),
    # N115 : rapport FR — une base NULL refusee rendue avec une LONGUEUR. `len_base: 0`
    # est la longueur d'une chaine VIDE : le rapport ferait revivre la confusion que le
    # grain separe (`row["val"] or ""`).
    ("N115 rapport FR : base NULL refusee rendue avec len_base 0",
     [('{"key": f"{a[\'entity_guid\']}/{a[\'field\']}", "len_base": None,\n',
       '{"key": f"{a[\'entity_guid\']}/{a[\'field\']}", "len_base": len(a["db_value"]),\n')],
     "test_le_rapport_nomme_les_bases_null_refusees_sans_longueur"),
    # N116 : meme forme que N112, en BLOC `<# ... #>` — la seconde clause du filtre.
    ("N116 garde #2181 lue : decision morte, refus d'avant en bloc de commentaire",
     [('    if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
       '[string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de '
       'base MODIFIEE (attendu identique au dry-run) - ROLLBACK" }\n',
       '    if (-not $named2181 -and ($false)) { }\n'
       '    <# if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
       '[string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de '
       'base MODIFIEE (attendu identique au dry-run) - ROLLBACK" } #>\n')],
     "test_la_garde_est_lue_dans_le_script"),
    # N117 (suite de #2847) : une fiche deplacee NOMMEE passe pour une base absente. Le
    # refus d'une fiche au francais deplace precede la nomination ; lu apres elle, un nom
    # de la liste ferait tomber la fiche dans FR_MISSING — le refus ne la nommerait plus.
    ("N117 FR : une fiche deplacee nommee n'est plus refusee comme deplacee",
     [("        if deplacee:\n            # Refuse AVANT l'exclusion et avant la nomination",
       "        if deplacee and not ((g.upper(), field) in named):\n"
       "            # Refuse AVANT l'exclusion et avant la nomination")],
     "test_aucun_levier_ne_fait_passer_une_fiche_deplacee"),
]


def build(work: pathlib.Path, tag: str, replacements) -> pathlib.Path:
    d = work / tag
    if d.exists():
        raise SystemExit(f"REFUS: {d} existe deja — donner un --work-dir neuf")
    d.mkdir(parents=True)
    for f in TRIO:
        (d / f).write_bytes((HERE / f).read_bytes())
    src = (d / TOOL).read_text(encoding="utf-8")
    for needle, repl in replacements:
        if src.count(needle) < 1:
            # Aiguille disparue = l'outil a change depuis l'ecriture de la mutation :
            # on s'arrete en la nommant plutot que de rendre une batterie muette.
            raise SystemExit(f"REFUS: aiguille absente dans {tag}: {needle[:60]!r}")
        src = src.replace(needle, repl)
    (d / TOOL).write_text(src, encoding="utf-8")
    return d


def run(d: pathlib.Path):
    p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(d / TRIO[2])],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = p.stdout + p.stderr
    m = re.search(r"Ran (\d+) tests", out)
    failed = re.findall(r"^(?:FAIL|ERROR): (\S+)", out, re.M)
    # FAIL = une assertion a parle ; ERROR = une exception a traverse le cas. Un cas
    # dont le nettoyage plante apres une assertion peut figurer sous les deux : le
    # FAIL l'emporte, l'assertion a parle.
    fails = set(re.findall(r"^FAIL: (\S+)", out, re.M))
    return p.returncode, (m.group(1) if m else "?"), failed, fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--work-dir", default=None,
                    help="ou ecrire les copies (defaut: un dossier temporaire, hors depot)")
    args = ap.parse_args(argv)
    work = pathlib.Path(args.work_dir or tempfile.mkdtemp(prefix="reinject-mutations-"))
    work.mkdir(parents=True, exist_ok=True)

    rc, n, failed, fails = run(build(work, "temoin", []))
    print(f"TEMOIN (copie non mutee) : rc={rc}, {n} cas, rouges={failed or 'aucun'}")
    if rc != 0 or failed:
        print("VERDICT: temoin rouge — la batterie ne prouve rien, on s'arrete")
        return 1
    unseen, par_exception = [], []
    for name, repl, expected in MUTATIONS:
        rc, n, failed, fails = run(build(work, name.split()[0], repl))
        seen = expected in failed
        if not seen:
            unseen.append(name)
        if seen and expected not in fails:
            par_exception.append(name.split()[0])
        print("%-58s rc=%d rouges=%d %s%s%s" % (
            name, rc, len(failed),
            "VU par " + expected if seen else "NON VU (attendu %s)" % expected,
            "" if seen else " | rouges: %s" % failed,
            " [par EXCEPTION]" if name.split()[0] in par_exception else ""))
    print(f"\n{len(MUTATIONS) - len(unseen)}/{len(MUTATIONS)} mutations vues par leur cas")
    print(f"cas nomme rouge par ASSERTION : "
          f"{len(MUTATIONS) - len(unseen) - len(par_exception)} ; par EXCEPTION seule : "
          f"{len(par_exception)}" + (f" ({', '.join(par_exception)})" if par_exception else ""))
    print("sorties : " + str(work))
    print("VERDICT: " + ("chaque mutation est vue par son cas" if not unseen else
                         f"{len(unseen)} mutation(s) non vue(s) : " + " ; ".join(unseen)))
    return 1 if unseen else 0


if __name__ == "__main__":
    sys.exit(main())