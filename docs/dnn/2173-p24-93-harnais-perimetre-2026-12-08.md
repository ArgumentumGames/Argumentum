# P24-93 — le périmètre de la campagne de mutants se lisait sur un tiret cadratin

**Date :** 2026-12-08 · **Lane :** po-2024 · **Issue :** #2173 · **Grain :** P24-93
**Objet :** `tools/2173-w242-mutant-campaign.py` (harnais de la campagne de mutants W2-44)
**Contre-épreuve :** `tools/test_2173-w242-mutant-campaign.py` (nouveau, 15 cas)
**Passe dédiée :** section 8 — la campagne complète sur ce siège, 08/12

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

*Le 08/12, la passe dédiée (section 8) joue et tue les 42 autres mutants, mesure le cas
PowerShell 5.1 et rejoue le transcodage sur une ligne réelle. Elle corrige aussi « non disponible
ici » : l'interpréteur est sur ce siège, ce qui y manque est la page de codes (section 8.2).*

## 6. Ce qui n'est pas fait

- La campagne complète (`--profil siege`) n'a pas été rejouée **dans le grain P24-93** : elle prend
  le banc réel 43 fois et son verdict appartenait à une passe dédiée — faite le 08/12 (section 8),
  avec sa propre liste de ce qu'elle ne vérifie pas (section 8.5).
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

## 8. Passe dédiée — la campagne complète sur ce siège (08/12)

La section 6 laissait à une passe dédiée le verdict des 43 mutants ; cette section le porte. Tout
y est **mesuré** sur ce siège (`myia-po-2024`), le 08/12, avec le harnais tel que `master` le porte :
blob `ca3adac9b713` de `tools/2173-w242-mutant-campaign.py`, lu identique sur l'arbre mesuré et sur
`origin/master` à `f9a1269b` (`git ls-tree origin/master tools/2173-w242-mutant-campaign.py`).

### 8.1. Les deux jambes complètes

| Jambe (`python -I tools/2173-w242-mutant-campaign.py …`) | Interpréteur | Témoin | Verdict | Durée |
|---|---|---|---|---|
| `--profil siege` | PowerShell 7.6.10 | `VERT (324 controles, 52 fixtures) — PowerShell 7, Windows` | PASS : 43 joués, 43 tués, 0 hors périmètre | 7 min 11 s |
| `--profil siege --shell powershell` | Windows PowerShell 5.1.26100.9818 | `VERT (317 controles, 51 fixtures) — PowerShell 5, Windows` | PASS : 42 joués, 42 tués, 1 hors périmètre | 6 min 06 s |

- Les 43 mutants sont joués **et tués** sur le banc réel : la mesure que la section 5 ne faisait pas.
- Sous PowerShell 5.1, un seul est écarté, pour une raison **nommée** :
  `p3-branche-hors-windows-retiree : HORS PERIMETRE (cas tueur declare non applicable sous
  PowerShell 5)` — l'entrée déclare `pwsh_min: 6`, la version lue est 5. Les six entrées
  Windows-only ne sont pas écartées : elles sont jouées et tuées (dérivé : 43 entrées, 1 écartée,
  42 jouées, 42 tuées).
- Le témoin compte 7 contrôles et 1 fixture de moins sous PowerShell 5 (317 et 51, contre 324 et
  52). Mesuré ; la cause n'a pas été cherchée dans cette passe.
- Durée : horloge entre le lancement et la fin de la commande, miroir compris. Sortie 0 pour les
  deux.

### 8.2. Erratum — PowerShell 5.1 est sur ce siège

La section 5 disait le cas PowerShell 5.1 « non disponible ici ». Faux : l'interpréteur y est
(`%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.EXE`, lu dans le journal de la jambe).
Ce qui manque ici est d'une autre nature : la page de codes.

### 8.3. La jambe 5.1, seule, n'exerce pas la fenêtre du défaut

Mesuré : un enfant Windows PowerShell 5.1 dont la sortie est capturée rend
`[Console]::OutputEncoding` = `utf-8`, page de codes **65001**, et écrit le tiret cadratin
correctement (`e2 80 94`). La jambe 5.1 de 8.1 tourne donc le tiret intact : elle vérifie le
harnais sous la version 5, pas le transcodage. La fenêtre du défaut — une page 437 ou 850 — reste
à exercer ; c'est l'objet de 8.4.

### 8.4. Page de codes 850 forcée — le défaut rejoué sur une ligne réelle

Le pilote ci-dessous force la page 850 de la console le temps de deux appels — le harnais corrigé,
puis celui d'avant — et **restaure** la page mesurée avant (`finally`). Il se colle tel quel dans
un fichier, à la racine du dépôt, après
`git show f9a1269b~1:tools/2173-w242-mutant-campaign.py > tools/2173-harnais-avant.py` (copie
jetable, à supprimer ensuite : l'ancien harnais déduit le dépôt de l'emplacement de son fichier).
La sélection réunit les six entrées Windows-only et l'unique entrée `pwsh_min`.

```python
# page de codes forcee : corps exact du pilote de la passe (racine du depot, python -I <fichier>)
import ctypes
import shutil
import subprocess
import sys

k = ctypes.windll.kernel32
IDS = ("x1-relecture-descripteur-desactivee,m22-module-de-droits-absent-accepte,p4-registre-ignore,"
       "r12-remise-du-descripteur-jamais-tentee,r13-octets-de-la-sauvegarde-jamais-rendus,"
       "r5-droits-annonces-sans-relecture,p3-branche-hors-windows-retiree")


def sonde():
    """Octets que l interpreteur de la campagne ecrit pour le tiret cadratin."""
    ligne = '"AUTOTEST: PASS (3 controles, 1 fixtures) ' + chr(0x2014) + ' PowerShell 5, Windows"'
    r = subprocess.run([shutil.which("powershell"), "-NoProfile", "-Command", ligne],
                       capture_output=True)
    return r.stdout.split(b"PowerShell")[0][-4:]


def jouer(harnais):
    subprocess.run([sys.executable, "-I", harnais, "--profil", "siege",
                    "--shell", "powershell", "--ids", IDS])


avant = k.GetConsoleOutputCP()
try:
    k.SetConsoleOutputCP(850)
    print("page 850, tiret ecrit :", repr(sonde()))
    jouer("tools/2173-w242-mutant-campaign.py")  # harnais corrige
    jouer("tools/2173-harnais-avant.py")  # copie de f9a1269b~1, voir le texte
finally:
    k.SetConsoleOutputCP(avant)
print("page restauree :", k.GetConsoleOutputCP(), "| mesuree avant :", avant,
      "| tiret ecrit :", repr(sonde()))
```

Résultat mesuré (16:47–16:49Z ; même sélection, même interpréteur 5.1) :

| Harnais | Tiret écrit par l'interpréteur | Lecture du témoin | Verdict |
|---|---|---|---|
| corrigé, blob `ca3adac9b713` | `-` (transcodé) | `PowerShell 5, Windows` | PASS : 6 joués, 6 tués, 1 hors périmètre (`p3`, raison nommée) |
| d'avant, blob `1bcfcf755f4f` | `-` (transcodé) | `PowerShell None, None` | FAIL : 1 joué, 0 tué, 6 hors périmètre |

Avec le harnais d'avant, les six entrées Windows-only sont écartées sans être jouées
(`cas tueur Windows seulement (descripteur de securite)`), et `p3` « survit » (code 0) parce qu'il
est joué sous une version qui ne peut pas le tuer — le second étage de la section 3. La page est
rendue ensuite : 65001, et le tiret s'écrit de nouveau `e2 80 94`.

C'est le cas 2 et le cas 12 de la suite (section 4), cette fois sur la **ligne réelle du banc**.
Une réserve, pour ne pas prêter au rejeu plus qu'il ne montre : ce verdict n'est pas le `PASS` du
constat d'origine (section 1). Ici l'ancien harnais dit `FAIL`, parce que `p3` figure dans la
sélection et y survit ; les conditions du siège du constat n'ont pas été reconstituées.

Les 43 motifs `attendus` de la campagne sont **ASCII** (mesuré : aucune entrée n'en porte de
caractère non ASCII) : le rapprochement des libellés rouges ne tient pas aux caractères que la page
de codes transcode, et sous la page forcée les six mutants sont tués.

### 8.5. Ce que cette passe ne vérifie pas

- Le transcodage en `?` (page 437) : la page forcée ici est 850, qui écrit un `-`.
- Les 36 autres mutants sous page 850 : la sélection forcée compte 7 entrées ; les deux jambes
  complètes (8.1) tournent en page 65001.
- Une console interactive : le pilote force la page d'un enfant dont la sortie est capturée.
- Le pilote n'est pas commité. Son corps est ci-dessus, et il a été rejoué **depuis cette section**
  (bloc extrait du fichier tel quel, 16:58:53Z → 17:00:09Z) : `b') - '` sous la page forcée, puis
  `b'\xe2\x80\x94 '` après restauration, `PowerShell 5, Windows` avec le harnais corrigé (PASS,
  6 joués, 6 tués), `PowerShell None, None` avec celui d'avant (FAIL, 6 hors périmètre) — mêmes
  verdicts que le premier passage. La page a été re-mesurée hors du pilote après coup : 65001.

*po-2024*
