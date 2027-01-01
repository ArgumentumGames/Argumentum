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
| planchers | `test $((cas - sautes)) -ge 7` et `test "$sautes" -le 2` |

## 5. D'où viennent les deux nombres (mesurés)

- **plancher 7** = 9 cas − 2 sautes : le nombre de cas **joués** par ce banc dans la CI
  (mesure du § 2). C'est la valeur la plus stricte : un cas perdu rougit le job.
- **plafond 2** = les deux cas navigateur, qui ne sont joués que si Playwright est
  présent. Un troisième saut rougit le job. Le plafond est borné à 2 par la garde
  (`PLAFOND_MAX`, P24-198) : un bloc qui tolère plus de sauts ne contrôle plus ses cas.

**Le plancher est daté, et il est à porter après #2836.** Le banc que rejoue #2836
(P24-210, le même fichier `tools/test_2829-accord-audience.py`) joue **21 cas** hors
ligne au lieu de 7 : mesuré sur la tête de #2836 (`d107aa42`). La CI jouera donc 23 cas
(21 + 2 sautes) quand les deux PR seront fusionnées. **Le plancher de ce bloc devra
alors passer de 7 à 21** — c'est une ligne, et elle est notée dans le bandeau du job.

## 6. Ce que la garde gagne

`tools/test_458-p24-178-verdicts.py` connaît maintenant un quatrième bloc. **Mesuré** :

```
python -I -X utf8 tools/test_458-p24-178-verdicts.py
→ [VERT] bloc accord-audience : set -euo pipefail, python -I -X utf8, verdict par grep -E,
         plancher 7, plafond de sauts 2, banc tools/test_2829-accord-audience.py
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

Les 54 se décomposent ainsi : 1 témoin (miroir intact, garde verte) + 36 mutations de
bloc (9 par bloc, 4 blocs) + 6 mutations d'inventaire + 7 mutations de la garde + 4
combinaisons (une par bloc : le plafond relâché **et** la borne neutralisée). Les neuf
mutations du bloc `accord-audience` — `set -euo pipefail` retiré, `python -I -X utf8`
sans options, verdict lu par `tail -n 1`, plancher retiré, plafond retiré, plafond
relâché, code de sortie retiré, plancher neutralisé, compte de cas figé — sont **toutes
vues**, chacune avec son tueur nommé.

## 8. Ce qui n'a pas été vérifié

- **Le job lui-même n'a pas été observé** : la CI joue le bloc sur le runner, pas ici.
  Ce qui est vérifié ici, c'est que le bloc **sur cette machine** se comporte comme le
  veut la recette (mesures § 2, § 6) — le script du bloc, extrait du YAML par
  `yaml.safe_load`, écrit en LF, joué par `bash` : `joues 9 (plancher 7) | sautes 0
  (plafond 2)`, code 0 (ici Playwright est présent : les 9 cas sont joués).
- **Les deux cas navigateur ne sont pas joués en CI** : ils exigent Playwright et un
  navigateur ; ils sont joués avant et après la pose, sur une machine de mainteneur.
- **Le plancher 7 n'est plus le bon après la fusion de #2836** (§ 5) : tant que les deux
  PR sont ouvertes, il est exact pour chacune d'elles et faux pour leur réunion.

## 9. Les commandes qui re-mesurent

```bash
python -I -X utf8 tools/test_458-p24-178-verdicts.py     # la garde, 47 contrôles
python -I -X utf8 tools/p24-178-campagne-verdits.py       # la campagne de mutations
python -I -S -X utf8 tools/test_2829-accord-audience.py   # le banc, sans Playwright
python -I -X utf8 tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml
```
