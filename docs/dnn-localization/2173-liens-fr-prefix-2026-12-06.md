# #2173 (P24-75) — liens servis vers `/fr/…` : inventaire sur les 8 langues × 5 routes (06/12/2026)

Grain po-2024, ligne P24-75 du pool #458. Lecture seule : des GET anonymes depuis une seule
station, le 06/12/2026, en deux salves consécutives — production 10:55:31Z–10:56:21Z, puis la
préprod 10:56:21Z–10:57:13Z. Ce sont des instantanés : une page peut servir autre chose demain.
Chaque chiffre est **mesuré** ; la commande qui le remesure est en §6.

**Périmètre** (56 pages par environnement) : les 5 routes du bilan P23-54 (`/`,
`/Argumentation`, `/Règles`, `/Téléchargements`, `/Amis`) dans les 8 langues, la liste `/Actus`
de chaque langue, et un article de détail par langue (#2180). **Hors périmètre, mesuré en plus** :
8 adresses sondées sans suivre les redirections (une inexistante, `/p24-75-page-inexistante`, et
les 7 jumelles `/fr/…` des adresses à préfixe), et le plan du site.

## 1. Le résultat

| | Production | La préprod |
|---|---|---|
| Pages lues en 200 | 56 / 56 | 56 / 56 |
| `href` lus | 4 232 — du site 3 656, extérieurs 384, sans cible 192 | 4 216 — du site 3 472, extérieurs 496, sans cible 248 |
| **Liens servis vers `/fr/…`** | **0** — article 0, erreur 0, liste 0, route 0 | **0** — même ventilation |
| Occurrences de `/fr` dans les octets servis | 0 | 56, toutes dans l'adresse lue d'**un seul** lien extérieur : `https://fr.sendinblue.com/legal/termsofuse/` (pied de page, chaque page du périmètre) |
| Pages d'erreur lues (hors périmètre) | 8, toutes 404, **0 lien `/fr/`** | 8, toutes 404, **0 lien `/fr/`** |
| Plan du site `/sitemap.aspx` | 200, `urlset`, 18 adresses, **0 en `/fr/`** (toutes sans préfixe) | NON LU (200, 0 adresse) |

Les liens du site se classent par premier segment : `racine` 84, `sans prefixe` 1 374,
`prefixe <lang>` 314 pour chacune des 7 langues (production) — aucune classe `fr`. La préprod
donne la même structure (84, 1 337, 293 chacun).

Les deux lecteurs de l'instrument concordent sur les 56 pages : le parseur HTML et le comptage
par expression régulière sur les octets servis, rapprochés à chaque page (écart 0/0). Le
**contrôle inverse** est vu aux deux passages : un lien `/fr/Actus` fabriqué dans la liste FR
est relu par le même parseur et compté (1 attendu, 1 vu).

## 2. Témoins : ce que le site sert à côté

Mesurés pour que le zéro ci-dessus ne puisse pas venir d'une page muette ou d'une lecture ratée.

| Témoin | Production | La préprod |
|---|---|---|
| Culture `<html lang>` attendue | 56 / 56 | 56 / 56 |
| Sélecteur de langue : entrées par page | 8 sur 56 / 56 pages (conteneur + `li nav-xx-yy`) | 8 sur 56 / 56 |
| Cible de l'entrée FR du sélecteur | `racine` 8, `sans prefixe` 48 | identique |
| `hreflang` alternates : pages qui en portent | 48 / 56 (`{0: 8, 9: 48}`) | 32 / 56 (`{0: 24, 9: 32}`) |
| `fr-FR` et `x-default` | `racine` 8 + `sans prefixe` 40 chacun | `racine` 8 + `sans prefixe` 24 chacun |

Le sélecteur n'annonce donc **aucune** cible `/fr/…` : l'entrée française vise la racine ou
l'adresse sans préfixe. Les 8 pages sans alternates sont les 8 articles de détail, sur les deux
environnements ; sur la préprod s'y ajoutent les 16 pages de `/Règles` et `/Téléchargements`
(8 langues chacune).

## 3. La page d'erreur du site

| | Production | La préprod |
|---|---|---|
| Statut des 8 adresses sondées | 404 (redirections non suivies) | 404 |
| `href` lus sur la page d'erreur | 39 | 37 |
| Liens `/fr/…` servis | 0 | 0 |
| `<html lang>` | `en-US` | `en-US` |
| Entrées du sélecteur | 7 — `/404-Error-Page` et `/xx/404-Error-Page` pour 6 langues ; pas d'entrée `en` | 2 — `/es/404-Error-Page`, `/pt/404-Error-Page` |
| `hreflang` alternates / `canonical` | 0 / aucun | 0 / aucun |

La page d'erreur **demande** l'adresse qui a échoué : `<form method="post" action="<adresse
demandée>">`. C'est la seule occurrence de `/fr` hors `href` sur le périmètre (1 par adresse en
`/fr/…` sondée, plus une image de drapeau `/images/Flags/fr-FR.gif` en `src`). Ce n'est pas un
lien : rien à corriger au titre de ce grain.

## 4. Le `/fr/Actus` qui répond 404 : proposition de requalification

Le fait est mesuré et inchangé : les 7 jumelles `/fr/…` répondent 404 (8 adresses sur 8), y
compris `/fr/Actus`.

Ce que ce relevé ajoute : **aucune page servie du site ne porte de lien vers `/fr/…`** — 0 sur
56 pages dans chaque environnement, 0 sur les 8 pages d'erreur, 0 parmi les 18 adresses du plan
du site de production. Il en est **déduit** qu'un visiteur ne peut pas atteindre ce 404 en
suivant un lien servi par le site. Il reste atteignable par un signet, un lien extérieur ou une
référence de moteur de recherche — cela n'est pas mesuré ici.

**Proposition** (à trancher, contre-lecture demandée à po-2023) : requalifier la ligne «
`/fr/Actus` répond 404, alors que le français est servi sur `/actus` » de **défaut** en
**information**. La phrase reste vraie et garde sa valeur de constat ; ce qui change est qu'elle
n'engage plus une correction. Elle vit à deux endroits : le corps de #2173 (l.34, la recette
P23-50 du 29/11) et le commentaire d'ai-01 du 30/11 (« Ce qui reste sur #2173 »). La
reformulation est à faire dans l'issue, pas ici.

Constat voisin, à ne pas confondre : le commentaire de po-2023 du 29/11 (c.4) écrit que
`/fr/Actus` est « le chemin que le sélecteur de langue annonce ». Le 06/12, le sélecteur
**n'annonce pas** `/fr/…` : l'entrée FR vise `racine` 8 + `sans prefixe` 48. C'est la phrase de
la recette (le français servi sans préfixe) que la mesure reproduit, pas la parenthèse du
commentaire.

## 5. Constats en chemin (hors grain, aucune action demandée ici)

1. **Les 8 articles de détail ne portent aucun `hreflang`** sur les deux environnements
   (0 alternates), quand les 8 listes en portent 9 (8 langues + `x-default`). Les articles sont
   donc invisibles à l'appariement multilingue, quel que soit le sélecteur.
2. **La préprod sert `/Règles` et `/Téléchargements` sans alternates** dans les 8 langues (16
   pages), et son plan du site répond 200 avec 0 adresse (« NON LU », jamais « 0 »).
3. **La page d'erreur est toujours `en-US`**, sans `canonical` ni alternates, avec un sélecteur
   qui pointe vers `/xx/404-Error-Page` (cibles non sondées). Constat cosmétique, hors grain.
4. **La liste `/fa/Actus` porte un lien vers `/fa/Actus/details/le-site-argumentum-en-huit-langues`
   le 06/12** — sa longueur d'`href` est celle des 7 autres listes (94 en production, 97 en
   préprod). Le relevé du 29/11 (P23-50, § « un ECHEC, production seule ») n'y trouvait aucun des
   7 nouveaux articles. La cause de l'écart n'est pas mesurée ici ; à reprendre par le grain qui
   porte ce constat.
5. **La préprod sert un lien extérieur `https://fr.sendinblue.com/legal/termsofuse/`** dans le
   pied de page (56/56 pages). Il fait apparaître 56 occurrences de `/fr` dans les octets servis
   ; le rapport les nomme au lieu de les compter comme liens du site. Ce n'est pas un défaut de
   ce grain.

## 6. Rejouer

```bash
python -I tools/2173-fr-prefix-links.py --env prod    --out constats-prod.json    --save-dir <dossier neuf>
python -I tools/2173-fr-prefix-links.py --env preprod --out constats-preprod.json --save-dir <dossier neuf>
python -I tools/2173-fr-prefix-links.py --self-test          # 59 contrôles joués, 0 échec (mesuré 06/12)
python    tools/test_2173-fr-prefix-links.py                 # contrat : 41 mutants joués, 41 tués, 0 survivant
```

Le code de sortie distingue trois cas : 0 = inventaire fait et aucun lien `/fr/` servi, 1 = au
moins un lien `/fr/` servi (le bloc des adresses dit alors laquelle répond 200 ou 404), 2 =
erreur d'instrument, dont contrôle inverse non vu. Les pages lues sont copiées dans `--save-dir`
pour qu'une lecture ultérieure ne dépende pas du site.

## 7. Ce qui n'a pas été vérifié

- Les cibles du sélecteur de la page d'erreur (`/xx/404-Error-Page`), non sondées ; les
  redirections ne sont pas suivies.
- Les pages derrière une connexion ; les ressources autres que des liens (`src`, `object data`)
  au-delà du relevé brut de la page d'erreur ; `robots.txt` et les éventuelles références `/fr/…`
  d'un moteur de recherche ou d'un plan de site externe.
- L'effet d'une pose : aucune écriture n'a été faite, sur aucun environnement.
- Le câblage du contrat de l'instrument dans `.github/workflows/python-tools-tests.yml` n'est pas
  fait dans cette branche (le workflow est en cours d'édition par plusieurs PR ouvertes).

*po-2024*
