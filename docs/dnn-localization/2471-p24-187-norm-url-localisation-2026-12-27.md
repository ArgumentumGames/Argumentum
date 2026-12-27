# P24-187 (#2471) — `_norm_url` accepte la localisation correcte d'un lien du site

**Lane** : po-2024 (`myia-po-2024:Argumentum`) · **Date** : 2026-12-27 · **Issue** : #2471 (pool #458) · **Portée** : `tools/458-eav-translate.py` (`_norm_url` et son auto-test `--self-test`) ; **aucun appel payant, aucune sonde HTTP**.
**Instruments** : `python -I tools/458-eav-translate.py --apps 59 --dry-run --self-test` (le job CI `eav-translate-selftest` le joue déjà) ; mesure des refus sur le registre `docs/dnn-localization/eav-content.csv`.

## En bref

- **Le défaut, mesuré** : `validate(src_fr, tgt, lang)` refusait des cellules dont les liens étaient **correctement localisés**. Sur le registre de `origin/master` (`69100d14`, 679 rangées, 1 855 cellules non-`fr` non vides) : **14 refus « URLs differ »** sur 2 clés ; sur celui de #2761 (`57d634ba`, 685 rangées, 1 876 cellules) : **21 refus** sur 3 clés (§ 1).
- **La cause** : `_norm_url(u, lang)` n'effaçait le segment de langue de la cellule que sur un lien relatif à la racine (`^/<lang>/`), jamais sur une URL absolue du site ; et il ne connaissait pas les pages par langue `<page>_<lang>.html`, limite déjà consignée par P24-112 (§ 4) pour les 7 cellules de `8A8636A4…|Text`.
- **Le correctif** : trois tolérances, toutes bornées au **site du jeu** (`https://www.argumentum.games`) et à la **langue de la cellule** — segment de langue sur une URL absolue du site, noms de pages `<page>_<lang>.html` (relatifs ou absolus, toutes familles : `fallacies_`, `Virtues_`) ; plus la règle existante sur le lien relatif et le décodage percent-encodé. Après : **0 refus « URLs differ »** sur les deux registres, les autres classes inchangées (§ 2, § 3).
- **Le contrôle** : 14 contrôles ajoutés à l'auto-test (8 → 22) ; joués contre l'ancien `_norm_url`, **3 sont rouges** (les trois positifs) ; contre le nouveau, 0 rouge ; une copie du fichier neuf avec l'ancien `_norm_url` rend le `--self-test` rouge (§ 4).
- **Ce que le grain ne fait pas** : il ne rend pas le validateur plus sévère (une cellule non-`fr` qui garde les liens `fr` passe encore, comme avant) ; il n'ajoute aucune vérification d'existence des pages ; les 33 / 32 refus « HTML tags differ » ne bougent pas (§ 5).

Tous les chiffres sont **mesurés** le 27/12 sur ce siège, sauf mention RAPPORTÉ.

## 1. Le défaut, mesuré

Avant le correctif, `validate(fr, cellule, lang)` sur le registre du dépôt, classe des problèmes par compteur de problèmes (une même cellule peut en porter deux) :

| Registre | Rangées | Cellules non-`fr` non vides | « URLs differ » avant | « HTML tags differ » avant |
|---|---:|---:|---:|---:|
| `origin/master` `69100d14` | 679 | 1 855 | **14** (`8A8636A4` 7, `B9492027` 7) | 33 |
| tête `57d634ba` de #2761 | 685 | 1 876 | **21** (`8A8636A4` 7, `B9492027` 7, `8241F383` 7) | 32 |

Les trois clés en cause :

- `B9492027…|Content` (article 8) : la source `fr` porte `https://www.argumentum.games/fallacies_fr.html` ; les cellules en, ru, pt, es, ar, fa, zh portent `https://www.argumentum.games/fallacies_<lang>.html` — différence légitime.
- `8241F383…|Content` (article 9, les 14 cellules corrigées par P24-185) : la source porte `https://www.argumentum.games/R%C3%A8gles`, `…/T%C3%A9l%C3%A9chargements`, `…/fallacies_fr.html` ; les cellules localisées portent `…/<lang>/Règles`, `…/<lang>/Téléchargements`, `…/fallacies_<lang>.html`.
- `8A8636A4…|Text` : la source porte `/fallacies_fr.html` et `/Virtues_fr.html` (relatifs) ; les 7 langues portent `/fallacies_<lang>.html` et `/Virtues_<lang>.html`, ainsi que `/<lang>/Actus/details/…` (déjà toléré par la règle du lien relatif). La limite était écrite : [`2472-p24-112-registre-7-langues-2026-12-18.md`](2472-p24-112-registre-7-langues-2026-12-18.md) § 4, « 7 avec exactement un problème — `URLs differ`… `_norm_url` de la chaîne ne retire pas `_<lang>.html` ».

Effet en production de la chaîne : la contre-lecture appelle la même fonction (`458-eav-counterreview.py` avant P24-186, et le `judge` de P24-186) ; un FIX qui localise les liens était donc **refusé par la règle structurelle** — c'est le constat de P24-185 sur les 14 cellules des articles 8 et 9.

## 2. Le correctif

`tools/458-eav-translate.py`, fonction `_norm_url(u, lang)` : quand `lang` est une langue cible (ni `None`, ni `fr`), après décodage percent-encodé :

| Règle | Motif | Exemple mesuré |
|---|---|---|
| segment de langue, lien relatif (existante) | `^/<lang>/` → `/` | `/en/Actus/details/…` |
| **segment de langue, URL absolue du site** | `^(https?://www\.argumentum\.games)/<lang>/` → `\1/` | `…/ar/Règles` → `…/Règles` |
| **pages par langue** | `^(https?://www\.argumentum\.games/\|/)([A-Za-z0-9_.-]+)_<lang>\.html(?=$|[?#])` → `\1\2_fr.html` | `fallacies_ru.html` → `fallacies_fr.html`, `Virtues_ru.html` → `Virtues_fr.html` |

Trois bornes, chacune tenue par un contrôle inverse (§ 4) : le segment n'est effacé que s'il est **celui de la cellule** (un `/de/` reste un défaut) et seulement sur **l'hôte du site** (un chemin GitHub qui finit par `/fr`, `…/Mindmaps/fr`, est un dossier, pas un préfixe ; un hôte qui ressemble, `www.argumentum.games.evil.example`, ne correspond pas) ; le suffixe de page n'est effacé que sur **l'hôte du site ou à la racine**, et seulement pour la langue de la cellule. Avec `lang=None`, `_norm_url` ne fait que décoder (règle stricte inchangée, celle dont dépendent les importateurs de la contre-lecture).

La constante `SITE` porte l'hôte ; les docstrings de `_norm_url` et de `validate` disent les trois tolérances.

## 3. Avant / après

Même mesure, sur les deux registres, avec l'ancien outil (`69100d14`) puis l'outil corrigé :

| Registre | « URLs differ » ancien | « URLs differ » élargi | « HTML tags differ » ancien → élargi |
|---|---:|---:|---:|
| `69100d14` | 14 | **0** | 33 → 33 |
| `57d634ba` | 21 | **0** | 32 → 32 |

Re-mesurer sur un registre (l'outil est celui de l'arbre courant) :

```bash
python -I -c "import csv,io,importlib.util,collections
s=importlib.util.spec_from_file_location('eav','tools/458-eav-translate.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
r=list(csv.DictReader(io.open('docs/dnn-localization/eav-content.csv',encoding='utf-8',newline='')))
c=collections.Counter(p.split(':')[0] for x in r for l in ('en','ru','pt','es','ar','fa','zh') if (x.get(l) or '').strip() for p in m.validate(x['fr'],x[l],l))
print(dict(c))"
```

Rendu le 27/12 sur le registre de `origin/master` : `{'HTML tags differ': 33}` — plus aucun refus d'URL.

## 4. Le contrôle

- **Auto-test** (`--self-test`, déjà joué par le job CI `eav-translate-selftest` de `python-tools-tests.yml`) : le bloc « URL rule » passe de 8 à **22 contrôles**. Les 14 ajoutés : préfixe absolu du site (positif, absolu non préfixé, préfixe étranger, hôte sosie, autre hôte, `lang=None`), dossier GitHub nommé comme une langue (inverse), pages par langue (positif relatif + absolu, suffixe étranger, page sur un autre hôte, pages `fr` inchangées, `lang=None`), et la forme mesurée de l'article 9 (positif) avec son inverse (segment `fr` dans une cellule `ar`). Vert sur l'outil corrigé : `rc=0`.
- **Contrôle inverse, contre l'ancien `_norm_url`** : le même bloc de 22 contrôles joué avec le `validate` de `69100d14` rend **3 rouges** — « own absolute prefix must pass », « own language pages must pass », « the measured art. 9 shape must pass » ; avec le `validate` corrigé, 0 rouge.
- **Témoin fichier** : une copie de l'outil neuf où seule `_norm_url` est remise à la version `69100d14`, jouée en `--self-test`, sort en `1` : `AssertionError: own absolute prefix must pass: ["URLs differ: ['https://www.argumentum.games/R%C3%A8gles/details/x'] -> ['https://www.argumentum.games/ru/Règles/details/x']"]`.
- **Suites CI hors ligne inchangées** : aucune autre suite n'appelle `validate` ni `_norm_url` (`git grep`) ; la signature de `validate` n'a pas changé.

## 5. Ce que le grain ne fait pas, et ce qui n'est pas vérifié

- **Pas de règle plus sévère.** Une cellule non-`fr` qui garde `fallacies_fr.html` (identique à la source) passe toujours : c'était le comportement d'avant, et c'est le défaut constaté par P24-185. Ce grain ne fait que cesser de refuser la localisation correcte ; détecter la localisation manquante est un autre choix, non pris ici.
- **Aucune vérification d'existence des pages.** Les 8 `fallacies_<lang>.html` ont été sondées HTTP 200 par P24-185 le même jour ; les `Virtues_<lang>.html` sont **RAPPORTÉS** du registre d'avant et de P24-112 § 4 — pas re-sondés ici. Une page `_<lang>.html` inexistante ne serait pas vue par le validateur, comme il ne voit pas un `/en/Règles` inexistant.
- **Aucun appel payant** : l'effet sur une contre-lecture réelle (un FIX localisant des liens désormais accepté) est attendu de la même fonction, non exercé ici.
- Les refus « HTML tags differ » (33 sur `69100d14`, 32 sur `57d634ba`) sont hors du grain et inchangés.
