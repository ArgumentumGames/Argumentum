# P24-211 — le job `consent-banner-contract` lit son verdict, et plafonne ses sauts

**Grain :** P24-211 de #458 · **Branche :** `feat/458-p24-211-plancher-accord-audience` ·
**Date :** 2027-01-01 · **Lane :** po-2024

## 1. Ce que le grain demande

ai-01 a écrit ce grain dans le corps de #458 (point 10 de la liste des grains, lu le
01/01/2027) :

> **P24-210** (#2829), livré, [#2836](https://github.com/ArgumentumGames/Argumentum/pull/2836).
> Une ligne à retirer : l'exemption des commentaires laisse passer cinq modèles que
> `master` refusait ([c.8269273023](https://github.com/ArgumentumGames/Argumentum/pull/2836#issuecomment-8269273023)).
> Puis **P24-211**, petite : le plancher de verdict du job `consent-banner-contract`,
> recette P24-178. Contre-revue ai-01.

Le grain est donc **le même** que P24-178 (la recette du verdict des bancs), appliqué à un
**quatrième** bloc du fichier `.github/workflows/python-tools-tests.yml`.

## 2. L'état du job avant ce grain (mesuré)

Le job se lisait ainsi (`.github/workflows/python-tools-tests.yml`, lignes 2071-2080 de
`b9331a5a`) :

```yaml
  consent-banner-contract:
    ...
      - name: "Consent banner contract (#2829, A01-24)"
        run: "python -I tools/test_2829-accord-audience.py"
```

**Mesuré** : le banc joue **9 cas** — 7 dans la classe `Fichier` (hors ligne, std-lib) et 2
dans la classe `Comportement` (navigateur, `@unittest.skipUnless(PLAYWRIGHT, …)`) :

```
python -I -S -X utf8 tools/test_2829-accord-audience.py
→ Ran 9 tests in 0.005s
  OK (skipped=2)          (code de sortie 0)
```

`-S` simule le runner de la CI, où Playwright n'est pas installé (le job ne l'installe
pas ; le bandeau du job le dit déjà : « Les essais dans un vrai navigateur sont sautes ici
(Playwright absent) »). Le `-S` n'est **pas** dans la commande du job : il sert ici à
reproduire l'absence de Playwright sur cette machine, où il est présent.

**Conséquence, mesurée par la recette elle-même** : le job ne lisait **rien** du verdict.
C'est le code de sortie du banc qui faisait foi. Un banc qui écrit `FAILED` et sort en 0
laissait donc le job **vert** — c'est exactement la porte que la recette P24-178 ferme
(le huitième essai du bloc rejoue ce cas).

## 3. Pourquoi ce bloc entre dans l'ensemble des blocs à recette

La fiche P24-178 (`458-p24-178-verdits-bancs-2026-12-28.md`, § 2) ne nommait pas ses
blocs : elle en donnait une **règle mesurable** — « les trois blocs sont les trois blocs du
fichier qui jouent un banc `unittest` dont le verdict n'est pas lu par `grep -E` » —,
retenue après un relevé du fichier sur `ffdae7a8` (2026-12-28).

Le bloc `consent-banner-contract` est **du même genre** : il joue un banc `unittest`
dont le verdict n'est pas lu. Il n'existait pas au moment de ce relevé : il est arrivé
**après**, avec le job de l'accord d'audience — **mesuré** :

```
git log -S "consent-banner-contract" -- .github/workflows/python-tools-tests.yml
→ c9d36422  fix(2829): A01-24 -- la mesure d'audience attend l'accord du visiteur (#2830)
```

La règle ne change donc pas : **elle gagne un membre**. Le bloc est ajouté à
`BLOCS_ATTENDUS` dans la garde, et la garde le rejoue comme les trois autres.

## 4. La recette appliquée

Le bloc porte le marqueur `# P24-178-BLOCK accord-audience` et reçoit les six éléments
de la recette (identiques à ceux des trois blocs existants) :

| Élément | Ligne du bloc |
|---|---|
| première ligne utile | `set -euo pipefail` |
| lancement | `python -I -X utf8 "$BANC" > banc.log 2>&1 && rc=0 \|\| rc=$?` |
| code de sortie | `test $rc -eq 0` |
| bilan | `grep -E '^Ran [0-9]+ tests?'` |
| verdict | `grep -E '^OK( \(skipped=[0-9]+\))?$'` — **jamais** `tail -n 1` |
| planchers | `test $((cas - sautes)) -ge 21` et `test "$sautes" -le 2` (plancher porté de 7 à 21, § 5) |

## 5. D'où viennent les deux nombres (mesurés)

- **plancher 21** = 23 cas − 2 sautes : le nombre de cas **joués** par ce banc dans la CI
  depuis la fusion de #2836 (mesure ci-dessous). À l'ouverture de la PR, le banc jouait 9 cas
  et le plancher était 7 (9 − 2). C'est la valeur la plus stricte : un cas perdu rougit le job.
- **plafond 2** = les deux cas navigateur, qui ne sont joués que si Playwright est
  présent. Un troisième saut rougit le job. Le plafond est borné à 2 par la garde
  (`PLAFOND_MAX`, P24-198) : un bloc qui tolère plus de sauts ne contrôle plus ses cas.

**Le plancher a été porté à 21 — la fusion de #2836 a eu lieu** (`b29aa7d6`, dans
`origin/master`). Le banc que rejoue #2836 (P24-210, le même fichier
`tools/test_2829-accord-audience.py`) joue **21 cas** hors ligne. **Mesuré sur la tête de
cette branche fusionnée avec `origin/master` (`dedaf623`)** : `Ran 23 tests` + `OK
(skipped=2)` sans Playwright — 21 joués, 2 sauts navigateur ; le fichier du banc est le
même blob (`529a8a29`) sur la tête de #2836 (`d107aa42`), sur `dedaf623` et sur cette
branche. Le plancher du bloc est passé de 7 à 21 (ligne et bandeau), la CI jouera donc
son compte exact. **Contrôle qui échoue sans le correctif** — les quatre coins du
plancher, chaque bloc joué sur deux journaux fabriqués de deux lignes chacun, recopiées
des sorties des deux bancs : `Ran 9 tests` + `OK (skipped=2)` (banc d'avant #2836, sans
Playwright) et `Ran 23 tests` + `OK` (banc fusionné, joué ici avec Playwright) :

| Bloc joué | Journal à 9 cas (avant #2836) | Journal à 23 cas (tête fusionnée) |
|---|---|---|
| plancher 7 (avant ce grain) | `joues 7`, **exit 0** — aveugle à la perte des 14 cas | `joues 23`, exit 0 |
| plancher 21 (ce grain) | `joues 7`, **exit 1** — rouge | `joues 23`, exit 0 |

Le vieux plancher laissait le banc d'avant **vert** : c'est l'aveuglement que le grain
ferme ; le nouveau le fait rougir et laisse passer le banc fusionné.

## 6. Ce que la garde gagne

`tools/test_458-p24-178-verdicts.py` connaît maintenant un quatrième bloc. **Mesuré** :

```
python -I -X utf8 tools/test_458-p24-178-verdicts.py
→ [VERT] bloc accord-audience : set -euo pipefail, python -I -X utf8, verdict par grep -E,
         plancher 21, plafond de sauts 2, banc tools/test_2829-accord-audience.py
  … les huit lectures du bloc : temoin VERT, sept ROUGE …
  BANC : 47 controles joues, 47 OK, 0 rouges
```

47 contrôles, contre 38 avant : les 9 contrôles d'un bloc (1 recette + 8 lectures).

## 7. La campagne de mutations (mesurée)

`tools/p24-178-campagne-verdits.py` rejoue la garde sur un **miroir** du dépôt dans
lequel une seule chose est cassée, et exige que la garde rougisse en nommant sa cible.
**Mesuré** (code 0) :

```
CAMPAGNE : 54 mutations jouees, 54 vues, 0 non vues
```

Rejouée **après** le port du plancher à 21, sur la tête fusionnée avec `origin/master` :
même bilan, code 0 — 54 lignes `[VERT]`, 53 lignes `tueur` (le témoin intact n'en a pas),
chacune nommant sa cible.

Les 54 se décomposent ainsi : 1 témoin (miroir intact, garde verte) + 36 mutations de
bloc (9 par bloc, 4 blocs) + 6 mutations d'inventaire + 7 mutations de la garde + 4
combinaisons (une par bloc : le plafond relâché **et** la borne neutralisée). Les neuf
mutations du bloc `accord-audience` — `set -euo pipefail` retiré, `python -I -X utf8`
sans options, verdict lu par `tail -n 1`, plancher retiré, plafond retiré, plafond
relâché, code de sortie retiré, plancher neutralisé, compte de cas figé — sont **toutes
vues**, chacune avec son tueur nommé.

## 8. Ce qui n'a pas été vérifié

- **Le plancher 21 n'a pas été observé sur le runner au moment d'écrire ces lignes.**
  Le job l'a été à la tête d'ouverture (`698a4d05`, run `53069486223`, étape
  `Consent banner contract (#2829, A01-24)`, 2027-01-01T01:34:01Z), journal lu : `Ran 9
  tests in 0.003s`, `OK (skipped=2)`, `joues 7 (plancher 7) | sautes 2 (plafond 2)`,
  job vert — l'ancien plancher, sur l'ancien banc. Ce qui est vérifié ici du **nouveau**
  plancher, c'est le bloc **sur cette machine** : le script extrait du YAML par
  `yaml.safe_load`, écrit en LF, joué par `bash` — `joues 23 (plancher 21) | sautes 0
  (plafond 2)`, code 0 (mesure du 01/01 sur la tête fusionnée avec `origin/master`) — et
  ses quatre coins (§ 5).
- **Les deux cas navigateur ne sont pas joués en CI** : ils exigent Playwright et un
  navigateur, et le job n'installe pas Playwright (2 sauts sur le runner, lus dans le
  journal ci-dessus). Ils sont joués ici, où Playwright est présent (23 joués, 0 sauté au
  rejeu du bloc).

## 9. Les commandes qui re-mesurent

```bash
python -I -X utf8 tools/test_458-p24-178-verdicts.py; echo "exit=$?"     # la garde, 47 contrôles
python -I -X utf8 tools/p24-178-campagne-verdits.py; echo "exit=$?"       # la campagne de mutations
python -I -S -X utf8 tools/test_2829-accord-audience.py; echo "exit=$?"   # le banc, sans Playwright
python -I -X utf8 tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml; echo "exit=$?"
# attendu (tete fusionnee avec origin/master) : garde "BANC : 47 controles joues, 47 OK, 0 rouges" ;
#          campagne "CAMPAGNE : 54 mutations jouees, 54 vues, 0 non vues" ; banc "Ran 23 tests" puis
#          "OK (skipped=2)" ; contrat d'insertion "check : VERT" — les quatre, code 0

# le bloc du job, extrait du YAML (PyYAML), ecrit en LF et joue par bash sur le vrai banc
# (il ecrit banc.log dans le dossier courant ; ici Playwright est present : 23 joues, 0 saute)
python -I -X utf8 -c "import yaml;d=yaml.safe_load(open('.github/workflows/python-tools-tests.yml',encoding='utf-8'));s=[x['run'] for j in d['jobs'].values() for x in j.get('steps',[]) if '# P24-178-BLOCK accord-audience' in (x.get('run') or '')];open('.tmp-bloc.sh','w',newline='\n',encoding='utf-8').write(s[0])"
bash .tmp-bloc.sh > .tmp-bloc.out 2>&1; echo "exit=$?"; grep -o 'joues.*' .tmp-bloc.out
# attendu : exit=0, joues 23 (plancher 21) | sautes 0 (plafond 2)

# les quatre coins du plancher : le bloc d'avant (698a4d05, plancher 7) et celui d'apres,
# joues sur deux journaux de banc. La ligne qui lance le banc est remplacee par rc=0 :
# seules les lignes qui lisent le journal sont jouees. banc-9.log est un TEMOIN FABRIQUE.
mkdir -p .tmp/plancher
python -I -X utf8 - <<'PY'
import subprocess, yaml
MARQUEUR = "# P24-178-BLOCK accord-audience"
def bloc(ref):
    txt = (open(".github/workflows/python-tools-tests.yml", encoding="utf-8").read() if ref is None
           else subprocess.run(["git", "show", f"{ref}:.github/workflows/python-tools-tests.yml"],
                               capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    for job in yaml.safe_load(txt)["jobs"].values():
        for step in job.get("steps", []) or []:
            if MARQUEUR in (step.get("run") or ""):
                return step["run"]
open(".tmp/plancher/banc-23.log", "w", newline="\n").write("Ran 23 tests\nOK\n")
open(".tmp/plancher/banc-9.log", "w", newline="\n").write("Ran 9 tests\nOK (skipped=2)\n")
for tag, ref in (("avant", "698a4d05"), ("apres", None)):
    corps = ["rc=0" if l.strip().startswith("python ") else l.replace("banc.log", '"$JOURNAL"')
             for l in bloc(ref).splitlines()]
    open(f".tmp/plancher/bloc-{tag}.sh", "w", newline="\n").write("\n".join(corps) + "\n")
PY
for bloc in avant apres; do for journal in banc-9 banc-23; do
  JOURNAL=".tmp/plancher/$journal.log" bash ".tmp/plancher/bloc-$bloc.sh" > ".tmp/plancher/$bloc-$journal.out" 2>&1
  echo "$bloc / $journal : exit=$? $(grep -o 'joues.*' ".tmp/plancher/$bloc-$journal.out")"
done; done
# attendu : avant / banc-9 -> exit=0 (le vieux plancher est aveugle) ;
#          apres / banc-9 -> exit=1 (rouge) ; apres / banc-23 -> exit=0
```
