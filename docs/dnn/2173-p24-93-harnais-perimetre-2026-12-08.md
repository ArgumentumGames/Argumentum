# P24-93 — le périmètre de la campagne de mutants se lisait sur un tiret cadratin

**Date :** 2026-12-08 · **Lane :** po-2024 · **Issue :** #2173 · **Grain :** P24-93
**Objet :** `tools/2173-w242-mutant-campaign.py` (harnais de la campagne de mutants W2-44)
**Contre-épreuve :** `tools/test_2173-w242-mutant-campaign.py` (nouveau, 15 cas)

---

## 1. Symptôme mesuré

La campagne classe chaque mutant en JOUABLE ou HORS PÉRIMÈTRE d'après la ligne de bilan que
le banc PowerShell écrit :

```
AUTOTEST: PASS (324 controles, 52 fixtures) — PowerShell 7, Windows
```

Le constat porté au tableau de bord : **6 mutants Windows-only écartés et un `PASS`**. Les six
sont exactement les entrées qui déclarent `"plateforme": "windows"` dans `CAMPAGNE` (mesuré :
6 entrées sur 43 ; une seule entrée déclare `pwsh_min`, à 6).

## 2. Cause — deux étages, et c'est le second qui rend le défaut silencieux

1. **La lecture exigeait le tiret cadratin.** `plateforme_de()` cherchait
   `"— PowerShell (\d+)\.\d+[^,]*, (Windows|autre OS)"`. Une console en page de code 437/850
   — celle de Windows PowerShell 5.1 en France — ne représente pas U+2014 et le transcode
   (`?` ou `-`) : plus de correspondance, donc `(None, None)`. Les deux valeurs cherchées
   (`Windows`, `autre OS`) sont ASCII et survivent, elles ; c'est l'ancre qui tombait.
2. **Un `None` valait « pas Windows ».** `hors_perimetre()` comparait
   `plateforme != "Windows"` : `None` est différent de `"Windows"`, donc **chaque** entrée
   Windows-only était écartée — sans avoir été jouée, et sans que rien ne le dise, puisque la
   sortie de la campagne ne distingue pas « écarté pour une raison mesurée » de « écarté
   parce qu'on n'a rien lu ».

Le premier étage seul ne fait perdre qu'une lecture. C'est le second qui la transforme en
verdict : un `PASS` dont six cas tueurs n'ont pas été joués — un compte nul présenté comme une
campagne verte. La fenêtre d'apparition est étroite (Windows PowerShell 5.1, ou toute console
dont la page de code ignore U+2014), ce qui explique qu'un replays sous `pwsh` 7 ne la voie pas.

## 3. Correctif

- **Lecture décomposée, insensible au transcodage** : la version se cherche par
  `PowerShell\s+(\d+)\.\d+`, la plateforme par `\b(Windows|autre OS)\b`, chacune de son côté.
  Le tiret n'est plus une ancre.
- **Lecture partielle rendue partielle** : `(None, 7)` si seul le mot de plateforme manque,
  `("Windows", None)` si seule la version manque — l'appelant peut nommer ce qui manque.
- **Refus avant tout classement** : `main()` lève `Echec` (exit `2`) si la plateforme ou
  la version manque, **avant** de classer le moindre mutant. Aucun mutant n'est joué ni écarté
  sur une lecture absente.
- **Deuxième étage fermé aussi** : `hors_perimetre()` lève sur une plateforme inconnue, et sur
  une version inconnue **quand l'entrée déclare un `pwsh_min`** (avant, cette branche se taisait :
  le mutant était joué sous une version qui ne pouvait pas le tuer, donc rapporté « survivant »).
- En-tête du harnais : les codes de sortie documentent désormais le `2` (REFUS).

## 4. Contre-épreuve — la suite neuve contre l'ancien harnais

La suite est jouée deux fois : contre le harnais corrigé (**15/15 vert**), puis contre la
version d'`origin/master` (`git show HEAD:…`), sans autre changement (**6 cas rouges**) :

| Cas | Ancien harnais |
|---|---|
| 2 — tiret transcodé en `?` | `(None, None) != ('Windows', 7)` |
| 3 — tiret ASCII `-` | `(None, None) != ('Windows', 7)` |
| 5 — lecture partielle | `(None, None) != (None, 7)` |
| 9 — plateforme inconnue | `Echec not raised` |
| 10 — version inconnue avec `pwsh_min` | `Echec not raised` |
| 12 — refus avant classement | `1 is not an instance of Echec` |

Le cas 12 porte le journal de la campagne fautive, et c'est là que le défaut se lit en clair :

```
CAMPAGNE: temoin = VERT (3 controles, 1 fixtures) — PowerShell None, None
MUTANT x1-relecture-descripteur-desactivee : HORS PERIMETRE (cas tueur Windows seulement …)
…
CAMPAGNE: FAIL (37 mutants joues, 0 tues, 6 hors perimetre)
```

Les deux autres sens sont éprouvés dans la même suite, pour qu'un correctif qui refuserait ou
exclurait **toujours** rougisse : sur une ligne `Windows` + PowerShell 7, les six mutants
Windows-only sont JOUÉS (`0 hors perimetre`) ; sur `autre OS`, ils sont bien écartés, et une
entrée ni Windows-only ni soumise à `pwsh_min` ne l'est jamais.

## 5. Bout en bout sur cette machine

Un mutant réel joué (`--ids c3-seam-refus-desactive --profil ci`), banc réel :

```
CAMPAGNE: temoin = VERT (324 controles, 52 fixtures) — PowerShell 7, Windows
MUTANT c3-seam-refus-desactive : TUE ([ROUGE] P5 : refus : sortie 0, attendue 2, …)
CAMPAGNE: PASS (1 mutants joues, 1 tues, 0 hors perimetre)
```

Cela vérifie la lecture sur la ligne réelle (le tiret y est présent, la version et la plateforme
sont lues) et que le harnais joue toujours. **Cela ne vérifie pas** les 42 autres mutants sur ce
siège, ni le cas PowerShell 5.1 (non disponible ici) : c'est le cas 2 de la suite qui tient le
transcodage, sur une ligne synthétique.

## 6. Ce qui n'est pas fait

- La campagne complète (`--profil siege`) n'a pas été rejouée dans ce grain : elle prend le banc
  réel 43 fois et son verdict appartient à une passe dédiée.
- Le libellé `HORS PERIMETRE` reste le même ; ce qui change est qu'il ne peut plus naître d'une
  lecture absente.

## 7. Suites

| Suite | Verdict |
|---|---|
| `tools/test_2173-w242-mutant-campaign.py` (neuve, câblée en CI) | 15/15 |
| la même contre l'ancien harnais (contrôle inverse) | 6 rouges, comme attendu |
| `tools/458-p24-97-insert.py check` (workflow) | VERT |
| `tools/test_docs-index-contract.py` | 10/10 |
| `tools/test_agent-docs-contract.py` | 13/13 |
| `tools/test_doc-move-preservation.py` | 22/22 |

*po-2024*
