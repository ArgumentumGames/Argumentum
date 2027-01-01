# #2607 (W2-124) — les deux pages ouvertes aux visiteurs entrent dans le périmètre du relevé CSP

**Date :** 2027-01-01 · **Lane :** web2 · **Issue :** #2607

**Demande :** ai-01, 01/01 01:58Z — « Les deux pages neuves entrent dans ton prochain relevé » (`/Sophismes` et `/Vertus`, ouvertes à tous les visiteurs depuis 01:42Z).

**Suite de :** [la politique complétée est posée en observation, et le premier relevé est à zéro](2607-w2119-pose-csp-releve-2027-01-01.md) (W2-119) et [la valeur complétée et son essai](2607-a01-22-releve-csp-2026-12-31.md) (A01-22).

## Ce que ce changement fait

Le relevé CSP a **une seule source** pour son périmètre : la liste `ROUTES` du module `tools/131-p23-66-origines-csp.py`, que `tools/2607-p23-84-releve-csp.py` charge par chemin. Les deux pages ouvertes aux visiteurs le 01/01 y entrent, et le périmètre passe de **88 à 104 URL**.

Cette source unique vaut pour la **chaîne CSP** : `tools/2173-fr-prefix-links.py` (ligne 107) porte sa propre copie des cinq routes et ne bouge pas avec celle-ci.

| Famille | Avant | Après |
|---|---:|---:|
| route (5 routes du bilan P23-54, puis `/Sophismes` et `/Vertus`) | 40 | **56** |
| article (un par langue, lu dans la liste servie) | 8 | 8 |
| statique (4 gabarits de carte mentale par langue) | 32 | 32 |
| connexion (`/Login` par langue) | 8 | 8 |
| **total** | **88** | **104** |

Trois fichiers changent :

1. `tools/131-p23-66-origines-csp.py` — la liste `ROUTES` (la source unique) ;
2. `tools/2607-p23-84-releve-csp.py` — les nombres écrits dans son auto-test et dans son docstring, le nom d'une variable locale devenue fausse (`pages_88` → `pages_perimetre`), et **une garde** (§ 4) ;
3. `tools/test_2607-p23-84-releve-csp.py` — la suite de contrat du périmètre (88 → 104) et le cas de la garde.

## Le périmètre, mesuré

- **Les seize adresses répondent** (05:31Z, `curl -s -o /dev/null -m 60 -A 'Mozilla/5.0 sondes-131' -w '%{http_code} %{size_download} %{url_effective}'`) : `/Sophismes` et `/Vertus`, dans les 8 langues, **200**, sans redirection. [MESURÉ]
- **Les pages listent les mêmes fiches dans les 8 langues** : sept clés par page — `/Sophismes` → `1`, `175`, `594`, `696`, `798`, `887`, `1280` ; `/Vertus` → `1`, `34`, `59`, `79`, `134`, `152`, `179` (liens des deux pages servies, relus en français à 09:51Z). La lecture de 05:33Z n'en avait retenu que quatre : c'était un échantillon, pas la liste. [MESURÉ]
- **La politique servie sur les deux pages est celle du reste du site** : en-tête `Content-Security-Policy-Report-Only` d'empreinte `9fdb73141d92:865`, identique à celui de `/` et à celui que portent les 320 visites du premier relevé (W2-119). Ses `script-src` couvrent les origines tierces que ces pages chargent (`cdnjs.cloudflare.com`, `d426a943.sibforms.com`, `www.googletagmanager.com`, `www.google.com/recaptcha/`, `cdn.jsdelivr.net`). [MESURÉ — lecture HTTP, sans navigateur]
  - *Réserve :* la lecture HTTP ne voit que ce que le HTML déclare. Ce qui est **réellement** chargé est mesuré par le relevé, en navigateur.

## La mesure

Quatre passes, toutes en observation (`Content-Security-Policy-Report-Only`), avec le témoin de lecture avant et après (le témoin doit voir un refus sur une page tierce : sans lui, un « 0 violation » ne dit rien).

| Passe | Largeur | Passes | Page-passes | Verdict | Témoin |
|---|---:|---:|---:|---|---|
| Périmètre élargi + complément articles | 375 px | 1 | **176** (104 + 72) | 0 violation | VERT / VERT |
| Périmètre élargi + complément articles | 1280 px | 2 | **352** (104 + 72, ×2) | 0 violation | VERT / VERT |
| Sonde des pages de fiche | 375 px | 1 | **64** | 0 violation | VERT / VERT |
| Sonde des pages de fiche | 1280 px | 1 | **64** | 0 violation | VERT / VERT |

- **Périmètre élargi, 375 px** : 05:37:08Z → 05:53:42Z, code de sortie 0. Par famille : route 56, article 80, statique 32, connexion 8 — toutes mesurées, **0 en échec, 0 sans en-tête**.
- **Périmètre élargi, 1280 px** : 05:53:43Z → 06:26:24Z, code de sortie 0. Par famille : route 112, article 160, statique 64, connexion 16 (deux passes) — **0 en échec, 0 sans en-tête**.
- **Sonde des pages de fiche, 375 px** : 06:37:38Z → 06:43:33Z, code de sortie 0. Les seize adresses de fiche (`/Sophismes/pk/175` et `/Vertus/pk/34`, dans les 8 langues) répondent **200**, plus un article, 4 statiques et la connexion par langue.
- **Sonde des pages de fiche, 1280 px** : 06:43:33Z → 06:49:24Z, code de sortie 0. Mêmes pages, **200**, **0 violation**.

[MESURÉ — les quatre rapporteurs de ce relevé sont au dépôt, dans [`2607-w2-124-releves/`](2607-w2-124-releves/) (`c-375.md`, `c-1280.md`, `f-375.md`, `f-1280.md`) ; les commandes sont § 6]

**Violations rapportées par des documents tiers, comptées à part :** `frame-ancestors` `https://www.google.com` — 2 lignes brutes sur la passe 375 px, 3 sur la passe 1280 px, 1 sur la sonde 1280 px. Ce sont les documents tiers (le cadre de Google) que le site **héberge** qui se plaignent, pas une politique du site : comptés à part, jamais comme un zéro du site.

**Aucune page non mesurée** : dans les quatre passes, chaque page a répondu et a servi l'en-tête `content-security-policy-report-only` — donc aucune conclusion d'absence ne repose sur une page muette.

## Le quatrième changement : le refus d'une route qui n'est pas une route

La sonde des pages de fiche a d'abord échoué sur **16 pages sur 64** — en `400` ou en `ERR_NAME_NOT_RESOLVED` — sans qu'aucune ne soit mesurée. La cause n'est pas le site : **sous Git Bash, un argument de ligne de commande qui commence par `/` est transformé en chemin Windows avant d'arriver au programme** (`/Sophismes/pk/175` → `C:/Program Files/Git/Sophismes/pk/175`). L'instrument visitait donc des adresses qui n'existent pas.

Deux effets, l'un de mesure et l'autre d'instrument :

1. **La sonde a été relancée** avec `MSYS_NO_PATHCONV=1` et `MSYS2_ARG_CONV_EXCL='*'` — les seize adresses de fiche répondent alors **200**, et le relevé est à zéro dans les deux largeurs.
2. **L'instrument refuse désormais** une route qui ne commence pas par `/`, **avant toute visite** : `ECHEC|route invalide|<route>|une route commence par '/' : sous Git Bash, un argument qui commence par '/' devient un chemin Windows`, code de sortie 1.

Le refus a son **contre-preuve** : sans lui, le test de contrat `test_a_route_that_is_not_a_route_is_refused_before_any_visit` échoue (`2 != 1` — l'instrument passe au réseau) et l'auto-test signale que Playwright a été importé par le chemin hors réseau.

## Ce que ce changement ne prouve pas

- **Les pages de fiche n'entrent pas dans le périmètre de P23-66** : elles y sont mesurées par une **sonde** (les deux routes passes en `--routes`), pas par la liste du périmètre. Les y faire entrer est une décision d'ai-01, pas de cette fiche. [MESURÉ]
- **Le bandeau d'accord** (#2829) n'est pas posé : rien de ce que le relevé mesure ne dit quoi que ce soit des adresses de Google une fois le bandeau accepté (même réserve que le relevé de W2-119).
- **Firefox et Safari**, l'administration connectée, un visiteur hors d'Europe : hors du champ de l'instrument.
- **La valeur bloquante** : un relevé en observation dit ce que la politique **refuserait**, jamais ce qu'elle casse.
- **Le quatrième passage à zéro** n'est pas un relevé « à une autre heure » complet : la sonde des pages de fiche est une passe, à deux largeurs, dans la même heure.
- **Le décompte des deux relevés est désormais tenu** — correction de la première version de cette fiche, qui disait « ce n'est pas encore le cas ». La condition écrite dans #2607 est « deux relevés **complets** à zéro **sous la valeur servie**, aux deux largeurs ». Le second relevé (01:17:04Z → 02:02:41Z : 160 page-passes puis 320) et le troisième (05:37:08Z → 06:26:24Z : 176 page-passes puis 352) sont deux relevés complets, à des heures différentes, tous deux à zéro, tous deux sous la valeur servie d'empreinte `9fdb73141d92:865`. Le périmètre du troisième **contient** celui du second : les seize adresses nouvelles y sont ajoutées, aucune n'est retirée. Leurs rapporteurs sont au dépôt, dans [`2607-w2-124-releves/`](2607-w2-124-releves/) : `b-375.md` et `b-1280.md` pour le second, `c-375.md`, `c-1280.md`, `f-375.md` et `f-1280.md` pour le troisième. [MESURÉ] Ce qui manque au mode bloquant n'est donc plus ce décompte, mais **A01-23** (le relevé dans une session connectée) et le **feu vert nommé** d'ai-01. [RAPPORTÉ — #2607 ; la décision reste à ai-01]
- **Référence rectifiée** : la première version de cette fiche attribuait la condition du mode bloquant à « A01-22 ». A01-22 est la **valeur corrigée** livrée par #2826 ; la condition elle-même est celle écrite dans #2607 (« deux relevés complets à zéro, aux deux largeurs »), avec A01-23 pour le relevé en session connectée.

## La suite

1. La PR de ce grain, avec les quatre passes ci-dessus.
2. Si ai-01 veut les pages de fiche dans le périmètre de P23-66 : y entrer `/Sophismes/pk/<clé>` et `/Vertus/pk/<clé>` pose une question que la sonde ne pose pas — quelle clé (une seule par langue, ou toutes ?). Décision d'ai-01.
3. Le mode bloquant ne se discute qu'après deux relevés complets à zéro (décompte **tenu** depuis 06:26Z — § « Ce que ce changement ne prouve pas »), le relevé dans une session connectée (A01-23) et un feu vert nommé d'ai-01.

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

# 3) la sonde des pages de fiche (hors périmètre), les deux largeurs
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' python -I -X utf8 tools/2607-p23-84-releve-csp.py \
  --base https://www.argumentum.games --routes /Sophismes/pk/175 /Vertus/pk/34 \
  --articles un --passes 1 --largeur 375 --json <sortie>.json --markdown <sortie>.md
```

`--routes` et `--langs` prennent des valeurs **séparées par des espaces** (`nargs="*"`), pas séparées par des virgules.

*web2*
