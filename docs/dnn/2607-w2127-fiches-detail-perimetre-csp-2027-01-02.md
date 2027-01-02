# #2607 (W2-127) — les deux fiches de détail entrent dans le périmètre du relevé CSP : 104 → 120 URL

**Date :** 2027-01-02 · **Lane :** web2 · **Issue :** #2607

**Demande :** ai-01, 02/01 00:53Z — « deux fiches de détail, `/Sophismes/pk/813` (elle a son propre dessin) et `/Vertus/pk/1`, dans les 8 langues. 104 → 120 adresses, un relevé complet. »

**Suite de :** [les deux pages ouvertes aux visiteurs entrent dans le périmètre du relevé CSP](2607-w2124-perimetre-releve-csp-2027-01-01.md) (W2-124), qui mesurait les pages de fiche par une **sonde à part** et laissait à la coordination le choix de la clé.

## Ce que ce changement fait

Le relevé CSP a **une seule source** pour son périmètre : la liste `ROUTES` du module `tools/131-p23-66-origines-csp.py`, que `tools/2607-p23-84-releve-csp.py` charge par chemin. Les deux fiches de détail choisies par la coordination y entrent, et le périmètre passe de **104 à 120 URL**. Elles sont dès lors mesurées par **le relevé complet** — plus par une sonde lancée à côté (celle de W2-124 portait sur `/Sophismes/pk/175` et `/Vertus/pk/34`, hors périmètre).

Cette source unique vaut pour la **chaîne CSP** : `tools/2173-fr-prefix-links.py` (ligne 107) porte sa propre copie des cinq routes et ne bouge pas avec celle-ci.

| Famille | Avant | Après |
|---|---:|---:|
| route (5 routes du bilan P23-54, `/Sophismes` et `/Vertus`, puis les deux fiches de détail) | 56 | **72** |
| article (un par langue, lu dans la liste servie) | 8 | 8 |
| statique (4 gabarits de carte mentale par langue) | 32 | 32 |
| connexion (`/Login` par langue) | 8 | 8 |
| **total** | **104** | **120** |

Une fiche de détail est rangée dans la famille **route** : `famille_de` ne reconnaît comme « article » que les pages d'Actus. Les seize fiches se lisent donc dans la ligne « route » des rapporteurs, pas dans une famille à elles.

Trois fichiers de code changent :

1. `tools/131-p23-66-origines-csp.py` — la liste `ROUTES` (la source unique) : deux routes de plus, et son docstring ;
2. `tools/2607-p23-84-releve-csp.py` — les nombres écrits dans son auto-test et dans son docstring (104 → 120, route 56 → 72). **Aucune ligne de mesure ne bouge** ;
3. `tools/test_2607-p23-84-releve-csp.py` — la suite de contrat du périmètre (104 → 120) et **un cas de plus** : les deux fiches nommées sont dans la source unique, dans les 8 langues.

## Pourquoi ces deux fiches

Ce ne sont pas deux pages prises au hasard : **ce sont les deux cas d'une fiche de détail**, lus dans le HTML servi (05:21:25Z, lecture HTTP sans navigateur).

- `/Sophismes/pk/813` porte `data-picture="813"` dans les 8 langues : elle a **son propre dessin** (`images/fallacy/813.png`), comme l'a dit la coordination. Titre en français : « Sophisme du vrai Écossais ».
- `/Vertus/pk/1` porte `data-picture="0"` dans les 8 langues : elle n'a **pas** de dessin propre et montre l'image par défaut (`images/virtue/0.png`). Titre en français : « Argument pertinent ».

Le choix est celui d'ai-01 ; ce que la mesure ajoute, c'est que la paire couvre bien les deux cas. [MESURÉ pour le HTML servi ; RAPPORTÉ pour l'intention du choix]

## Le périmètre, mesuré

- **Les seize adresses répondent** (05:21:25Z, lecture HTTP) : **200** dans les 8 langues, sans redirection, **16 sur 16** ; de 32 270 à 37 248 octets. [MESURÉ]
- **L'en-tête `Content-Security-Policy-Report-Only` est servi sur les seize**, de 865 caractères sur chacune. Une première lecture (05:09:42Z → 05:09:49Z) avait rendu la même image, avec l'empreinte `9fdb73141d92:865`, relue par le relevé en navigateur sur les 576 page-passes, racine comprise [MESURÉ] — et c'est celle que la fiche de W2-124 donne aux relevés de W2-119 et de W2-124. [RAPPORTÉ — fiche W2-124]
  - *Réserve :* la lecture HTTP ne voit que ce que le HTML déclare. Ce qui est **réellement** chargé est mesuré par le relevé, en navigateur.
- **Ce que les deux pages déclarent charger** : 7 images, dont le dessin de la fiche (de même origine que le site) ; 2 cadres, `d426a943.sibforms.com` (le formulaire) et `www.googletagmanager.com` ; aucun `<object>`. Aucune origine tierce que le périmètre ne mesurait déjà. [MESURÉ — lecture HTML]
- **Deux locales émettent un `?v=` différent** sur le dessin (`ar` et `fa`) : pré-existant, déjà noté le 01/01, sans effet sur le périmètre.
- **L'instrument construit bien 120 URL distinctes** : `PERIMETRE|120 URL distinctes (120 demandees)|72 hors perimetre de P23-66`, en tête du journal du relevé (05:15:46Z). [MESURÉ]
- **L'autre instrument dit la même chose** : l'inventaire P23-66, rejoué en lecture seule après le relevé (fin 06:26:33Z), imprime `PERIMETRE|120 URL|8 langues|9 routes` puis `MESURES|120|0 en echec` — 120 lignes `OK`, toutes en **200**. Les seize fiches y ont le **même profil** sur les seize lignes : `origines=17|script=7|cadre=2|objet=0|style=3|image=2|police=1|connexion=0`. [MESURÉ — la sortie est hors dépôt]

## La mesure

Deux passes, toutes deux en observation (`Content-Security-Policy-Report-Only`), enchaînées comme pour W2-124, avec le témoin de lecture avant et après (le témoin doit voir un refus sur une page tierce : sans lui, un « 0 violation » ne dit rien).

| Passe | Largeur | Passes | Page-passes | Verdict | Témoin |
|---|---:|---:|---:|---|---|
| Périmètre élargi + complément articles | 375 px | 1 | **192** (120 + 72) | 0 violation sur 192 page(s) mesurées | VERT / VERT |
| Périmètre élargi + complément articles | 1280 px | 2 | **384** (240 + 144) | 0 violation sur 384 page(s) mesurées | VERT / VERT |

- **Périmètre élargi, 375 px** : 05:15:46Z → 05:34:03Z, code de sortie 0. Par famille : route 72, article 80, statique 32, connexion 8 — toutes mesurées, **0 en échec, 0 sans en-tête**.
- **Périmètre élargi, 1280 px** : 05:34:04Z → 06:10:06Z, code de sortie 0. Par famille : route 144, article 160, statique 64, connexion 16 (deux passes) — toutes mesurées, **0 en échec, 0 sans en-tête**.

[MESURÉ — les deux rapporteurs de ce relevé sont au dépôt, dans [`2607-w2-127-releves/`](2607-w2-127-releves/) (`d-375.md`, `d-1280.md`) ; les commandes sont en fin de fiche]

**Les seize adresses des deux fiches, dans le relevé lui-même** : 16 page-passes à 375 px et 32 à 1280 px (deux passes) ; les seize répondent **200**, l'URL finale est **identique** à l'URL demandée sur les 48 page-passes (aucune redirection), l'en-tête est servi sur chacune, et **0 violation** attribuée comme **0 violation brute**. Les deux sous-documents que le navigateur y voit sont le formulaire `d426a943.sibforms.com` et le cadre reCAPTCHA de Google (`google.com/recaptcha/api2/anchor`) : **ce que le navigateur charge n'est pas exactement ce que le HTML déclare** — le conteneur Tag Manager déclaré n'apparaît pas dans les sous-documents vus, et un cadre reCAPTCHA de Google apparaît à sa place. Aucun des deux ne porte l'en-tête du site. [MESURÉ]

**Violations rapportées par des documents tiers, comptées à part :** `frame-ancestors` `https://www.google.com` — 1 ligne brute sur la passe 375 px, 3 sur la passe 1280 px (puis `script-src` `https://www.google.com` et `script-src` `https://www.gstatic.com`, rapportées par les documents reCAPTCHA de Google). Ce sont des documents tiers que le site héberge qui se plaignent de leurs **propres** politiques, comptés à part, jamais comme un zéro du site ; **aucune des seize fiches de détail n'en porte**.

**Aucune page non mesurée** : dans les deux passes, chaque page a répondu **200** et a servi l'en-tête `content-security-policy-report-only` (empreinte `9fdb73141d92:865` sur les 576 page-passes) — donc aucune conclusion d'absence ne repose sur une page muette.

## La contre-épreuve : ce que le banc voit sans le changement

Un banc vert ne dit rien tant qu'on ne l'a pas vu rouge. Les trois fichiers concernés n'importent que la bibliothèque standard et se chargent l'un l'autre par chemin : chaque arbre ci-dessous se réduit donc à un dossier `tools/` de ces trois fichiers, et les commandes sont celles de la CI.

| Arbre | Ce qu'il contient | Suite de contrat (57 cas) | Auto-test de l'outil | Suite de P23-66 (26 cas) et son auto-test |
|---|---|---|---|---|
| maître (`a30ea2b2`) | les trois fichiers d'origine | 56 cas, OK | VERT | OK |
| **modifié** (cette branche) | les trois fichiers modifiés | 57 cas, OK | VERT | OK |
| sans la source, suite seule | les deux outils du maître, la suite de contrat modifiée | **2 échecs** | VERT (celui du maître) | OK |
| sans la source | `ROUTES` revenue à 7 routes, l'outil et la suite modifiés | **6 échecs** | **ROUGE (1)** | OK |
| mutant « autres fiches » | les deux fiches remplacées par `/Sophismes/pk/175` et `/Vertus/pk/2` : 120 pages quand même | **1 échec** — le cas nommé seul | **VERT** | OK |

Le dernier arbre est la raison du cas ajouté. Sous ce mutant, le compte est juste (120 URL, 72 routes) et l'auto-test ne voit rien : sans le cas qui **nomme** les deux fiches, un périmètre qui compte juste sans contenir les bonnes pages passait tous les contrôles. Les 26 cas de P23-66, eux, ne voient pas la différence non plus : c'est le cas nommé de la suite de contrat qui la voit.

Dans l'arbre « sans la source », les quatre échecs qui s'ajoutent sont ceux du **contrat d'auto-test** : un auto-test rouge ne juge pas ses mutants (`MUTANTS|NON JUGES`), donc les cas qui comptent les mutants tués tombent avec lui.

```text
# a) maitre a30ea2b2 -- les trois fichiers d'origine
$ python -I tools/test_2607-p23-84-releve-csp.py
Ran 56 tests in 1.272s
OK
$ python -I tools/2607-p23-84-releve-csp.py --self-test
CONTROLES|27 joues|0 rouges
MUTANTS|32 joues|32 tues par leur controle|0 vivants|0 par accident
SELF-TEST|VERT
$ python -I tools/test_131-p23-66-origines-csp.py
Ran 26 tests in 0.006s
OK
$ python -I tools/131-p23-66-origines-csp.py --self-test
AUTOTEST|OK|16 controles|6 mutants tous tues

# m) l'etat final (cette branche)
$ python -I tools/test_2607-p23-84-releve-csp.py
Ran 57 tests in 1.457s
OK
$ python -I tools/2607-p23-84-releve-csp.py --self-test
CONTROLES|27 joues|0 rouges
MUTANTS|32 joues|32 tues par leur controle|0 vivants|0 par accident
SELF-TEST|VERT
$ python -I tools/test_131-p23-66-origines-csp.py
Ran 26 tests in 0.006s
OK
$ python -I tools/131-p23-66-origines-csp.py --self-test
AUTOTEST|OK|16 controles|6 mutants tous tues

# b) les deux outils du maitre, la suite de contrat finale
$ python -I tools/test_2607-p23-84-releve-csp.py
FAIL: test_perimeter_is_the_one_of_p23_66 (__main__.PerimeterContract.test_perimeter_is_the_one_of_p23_66)
    AssertionError: 104 != 120
FAIL: test_the_two_detail_sheets_are_in_the_single_source (__main__.PerimeterContract.test_the_two_detail_sheets_are_in_the_single_source)
    AssertionError: '/Sophismes/pk/813' not found in ['/', '/Argumentation', '/Règles', '/Téléchargements', '/Amis', '/Sophismes', '/Vertus']
Ran 57 tests in 1.290s
FAILED (failures=2)
$ python -I tools/2607-p23-84-releve-csp.py --self-test
CONTROLES|27 joues|0 rouges
MUTANTS|32 joues|32 tues par leur controle|0 vivants|0 par accident
SELF-TEST|VERT

# c) la source unique (131) revenue au maitre, l'outil et la suite modifies
$ python -I tools/2607-p23-84-releve-csp.py --self-test
ECHEC|controle << le perimetre est celui de P23-66 : 120 pages, une seule source >> : perimetre de 104 URL (104 distinctes)
CONTROLES|27 joues|1 rouges
MUTANTS|NON JUGES|baseline rouge (1) : un mutant ne se juge que sur un temoin vert
SELF-TEST|ROUGE (1)
$ python -I tools/test_2607-p23-84-releve-csp.py
FAIL: test_perimeter_is_the_one_of_p23_66 (__main__.PerimeterContract.test_perimeter_is_the_one_of_p23_66)
    AssertionError: 104 != 120
FAIL: test_the_two_detail_sheets_are_in_the_single_source (__main__.PerimeterContract.test_the_two_detail_sheets_are_in_the_single_source)
    AssertionError: '/Sophismes/pk/813' not found in [...]
FAIL: test_a_surviving_mutant_is_signalled (__main__.SelfTestContract.test_a_surviving_mutant_is_signalled)
    AssertionError: 'ECHEC|MUTANT SURVIVANT|mutant sans effet' not found in [...]
FAIL: test_every_mutant_is_killed_by_its_own_control (__main__.SelfTestContract.test_every_mutant_is_killed_by_its_own_control)
    AssertionError: 2 != 0
FAIL: test_mutant_kills_are_named (__main__.SelfTestContract.test_mutant_kills_are_named)
    AssertionError: 0 != 32
FAIL: test_self_test_is_green (__main__.SelfTestContract.test_self_test_is_green)
    AssertionError: 2 != 0 : auto-test de l'instrument : [...]
Ran 57 tests in 0.962s
FAILED (failures=6)

# d) mutant -- /Sophismes/pk/175 et /Vertus/pk/2 a la place des deux fiches
$ python -I tools/test_2607-p23-84-releve-csp.py
FAIL: test_the_two_detail_sheets_are_in_the_single_source (__main__.PerimeterContract.test_the_two_detail_sheets_are_in_the_single_source)
    AssertionError: '/Sophismes/pk/813' not found in ['/', '/Argumentation', '/Règles', '/Téléchargements', '/Amis', '/Sophismes', '/Vertus', '/Sophismes/pk/175', '/Vertus/pk/2']
Ran 57 tests in 1.344s
FAILED (failures=1)
$ python -I tools/2607-p23-84-releve-csp.py --self-test
CONTROLES|27 joues|0 rouges
MUTANTS|32 joues|32 tues par leur controle|0 vivants|0 par accident
SELF-TEST|VERT
$ python -I tools/test_131-p23-66-origines-csp.py
Ran 26 tests in 0.006s
OK
```

Les lignes d'assertion trop longues sont coupées par `…` ; les sorties complètes (avec les traces d'appel) sont hors dépôt, comme celles des relevés.

Sur l'arbre modifié, sous le siège cp1252 émulé (`tools/1460-p24-202-emule-siege-cp1252.py`, la forme que la CI donne à ces commandes sur un poste qui n'est pas en UTF-8), les quatre commandes restent vertes avec les mêmes comptes (`Ran 57 tests` OK ; `CONTROLES|27 joues|0 rouges` ; `MUTANTS|32 joues|32 tues` ; `Ran 26 tests` OK ; `AUTOTEST|OK|16 controles|6 mutants tous tues`). Le pré-vol navigateur (`--self-test-navigateur`, Chromium, sans réseau) rend `SELF-TEST-NAVIGATEUR` VERT : « 11 refus vus, 0 manquant, 0 non attendu ». [MESURÉ]

## Ce que ce changement ne prouve pas

- **Deux fiches, pas toutes.** Le périmètre tient les deux cas d'une fiche (dessin propre, image par défaut), pas l'ensemble des fiches que le site sert : une fiche dont le contenu chargerait quelque chose que ces deux-là ne chargent pas resterait hors de la mesure. Élargir encore est une décision d'ai-01. [MESURÉ pour la limite]
- **Le bandeau d'accord** (#2829) n'est pas posé : rien de ce que le relevé mesure ne dit quoi que ce soit des adresses de Google une fois le bandeau accepté (même réserve que W2-119 et W2-124).
- **Firefox et Safari**, l'administration connectée, un visiteur hors d'Europe : hors du champ de l'instrument.
- **La valeur bloquante** : un relevé en observation dit ce que la politique **refuserait**, jamais ce qu'elle casse.
- **La valeur que l'inventaire propose n'a pas été comparée à celle de l'inventaire à 104 URL.** Rejoué au périmètre de 120, l'outil P23-66 propose une valeur plus large que la valeur servie sur six directives (`script-src`, `style-src`, `img-src`, `font-src`, `connect-src`, `frame-src`). Ce grain ne dit pas si les deux fiches y sont pour quelque chose. [MESURÉ pour l'écart ; NON MESURÉ pour sa cause]
- **L'heure** : ce relevé commence à 05:15:46Z, la veille de celui de W2-124 (05:37:08Z) moins un jour — un **autre jour**, à peu près **la même heure**. Le relevé à une autre heure reste le second (01:17:04Z → 02:02:41Z).
- **Le décompte des relevés complets à zéro** : le décompte passe de deux à **trois** relevés complets à zéro sous la valeur servie (empreinte `9fdb73141d92:865`), aux deux largeurs : le second (01/01, 01:17:04Z → 02:02:41Z, 160 puis 320 page-passes), le troisième (01/01, 05:37:08Z → 06:26:24Z, 176 puis 352) et celui-ci (02/01, 05:15:46Z → 06:10:06Z, 192 puis 384). Les trois sont à des heures différentes, et le périmètre de celui-ci **contient** ceux des deux autres : les seize adresses nouvelles y sont ajoutées, aucune n'est retirée. Ce qui manque au mode bloquant n'est donc pas ce décompte, mais **A01-23** (le relevé dans une session connectée) et le **feu vert nommé** d'ai-01. [RAPPORTÉ — #2607 ; la décision reste à ai-01]

## La suite

1. La PR de ce grain, avec les deux passes ci-dessus.
2. Si ai-01 veut d'autres fiches, ou toutes : chaque fiche ajoutée coûte 8 adresses, soit 24 page-passes de plus sur un relevé complet aux deux largeurs (8 à 375 px, 16 à 1280 px sur deux passes) — **≈ 2 min 15 s**, à 5,6 s par page-pass [DÉRIVÉ : 1 076,6 s pour 192 page-passes à 375 px, 2 142,0 s pour 384 à 1280 px, lues dans les journaux].
3. Le mode bloquant ne se discute qu'après le relevé dans une session connectée (A01-23) et un feu vert nommé d'ai-01.

## Commandes

```bash
# 1) le périmètre élargi, 375 px, une passe
python -I -X utf8 tools/2607-p23-84-releve-csp.py \
  --base https://www.argumentum.games --articles tous --passes 1 --largeur 375 \
  --json <sortie>.json --markdown <sortie>.md

# 2) le même périmètre, 1280 px, deux passes
python -I -X utf8 tools/2607-p23-84-releve-csp.py \
  --base https://www.argumentum.games --articles tous --passes 2 \
  --json <sortie>.json --markdown <sortie>.md

# 3) le banc hors ligne (les trois commandes de la CI)
python -I tools/test_2607-p23-84-releve-csp.py
python tools/test_131-p23-66-origines-csp.py
python tools/131-p23-66-origines-csp.py --self-test
python -I tools/2607-p23-84-releve-csp.py --self-test
```

Le journal de chaque passe est sur sa sortie standard : `DEBUT|<horodatage>|base=…|largeur=…`, puis `PERIMETRE|…`. Les fenêtres ci-dessus sont lues dans ces journaux ; l'horodatage en tête d'un rapporteur est celui de la **fin** de la passe.

*web2*
