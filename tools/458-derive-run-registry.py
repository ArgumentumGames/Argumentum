#!/usr/bin/env python3
"""Derive the execution registry for the 22/11 staging apply (ai-01 arbitrage).

Arbitrage ai-01 du 22/11 21:40Z (option iii, ``ai01-arbitrage-missing-pp-20261122``) :
aucune URL de pré-release n'atteint le site ; le registre officiel du dépôt reste intact.
Drops : depuis P24-109 (#458 l.123, 10/12), les 3 rangées ``|Link`` des 3 entités de lien
Print and Play — et rien d'autre. Le 22/11 ces entités manquaient en production et la
dérivation retirait leurs 21 rangées ; servies depuis W2-59 (#135 c.7498323959 : 3/3 sur
chacune des 8 pages), leurs 18 rangées de texte (6 champs chacune) restent désormais dans la
copie. Leurs URL de pré-release n'y entrent pas (« sans y faire entrer les liens d'avant la
release ») : elles reviennent avec P24-101, à la publication de ``v2.0.0``.
P24-81 (#135 c.7345303588) conserves 6A24AE92|Link and permits only the exact
pre-release URLs of that card and C50AC298|Link, each in its language column.
Official registry is never modified. Usage: python -I derive_run_registry.py <official.csv> <out.csv>

Auto-checks (each one a STOP, exit non nul) :
  - l'empreinte d'entrée est celle du registre officiel (sha256[:16] ``aed105acc5a2c07c``,
    état du 23/12 : P24-137 (#2471) réécrit 84 cellules, toutes en rangées CONSERVÉES : la
    légende des 8 articles dans les 8 langues, l'article 8 révisé par #2663 (`Title`, `Teaser`,
    `Image`, `Content`), l'image de l'article 6 et deux ligatures (-2 947 octets sur le registre,
    679 rangées inchangées ; la sortie suit de -2 947) ; avant : ``eb0800b4a1db0a1f``,
    état du 18/12 : P24-112 (#2472) remplace les 105 cellules des 7 colonnes hors `fr`
    (15 clés × 7 langues) par la sortie de la chaîne de #2182, vérifiée cellule par cellule
    puis contre-relue (+16 480 octets sur le registre, 679 rangées inchangées ; les 105
    cellules sont en rangées CONSERVÉES, la sortie suit de +16 480) ; avant : ``ba68f79b60d7e41c``,
    état du 16/12 : la passe 2 de P24-120 (#2471) remplace les 21 traductions de l'article 8
    (20 par la sortie de la chaîne de #2182 avec le glossaire du site, 1 cellule de séance
    gardée : `Content` zh) et retire la note d'illustration des 8 `Content` (-30 octets sur
    le registre, 679 rangées inchangées ; les 22 cellules sont en rangées CONSERVÉES, la
    sortie suit de -30) ; avant : ``5b3f413d303ab5e6`` (état du 15/12 : la chaîne de P24-120
    (#2471) remplace 4 des 21 traductions de l'article 8
    par la sortie de la chaîne de #2182 (`Title` en et es, `Teaser` en et pt ; +15 octets sur
    le registre, 679 rangées inchangées ; les 4 cellules sont en rangées CONSERVÉES, la sortie
    suit de +15) ; avant : ``24dbc622b050415f`` (état du 15/12 : P24-120 (#2471) écrit les 27
    cellules de l'article 8 — 6 rangées
    nouvelles d'une entité News (`Title`, `Image`, `CropAnchor`, `Teaser`, `Content`, `UrlKey`
    ; +65 146 octets sur le registre, 673 -> 679 rangées ; les 6 sont CONSERVÉES, la sortie
    suit de +65 146) ; avant : ``60364f183bcd4dff`` (état du 09/12 : P24-100 (#2471) écrit
    les 16 cellules de l'article 6 — `Teaser` et `Content` de 8EC968E1, colonne `fr` et
    7 traductions (+19 222 octets sur le registre ; les deux rangées sont CONSERVÉES, la
    sortie suit de +19 222)) ; avant : ``e60489f028609693``
    (P24-107 (#2472) écrit dans 39622E28|Text, à l'octet près, la valeur `fr` de
    22735AB5|Text — les deux entités servent la même page d'accueil, la seconde était restée au
    texte d'avant la réécriture (-136 octets, une seule cellule, rangée conservée : la sortie
    suit de -136) ; avant : ``38ac3d526acc67f3`` (P24-104 (#2472) applique la typographie fr au
    RESTE de la colonne `fr`
    (55 cellules : 130 apostrophes typographiques + 31 insécables devant `?!:;` + 16 insécables
    dans les guillemets, +307 octets) et retire la phrase qui pendait de 2538A3F0|Text
    (-122 octets) : net +185 octets ; les 55 cellules sont toutes en rangée conservée, la sortie
    suit de +185 ; avant : ``4c1a35e4ad140a3e`` (état fusionné du 07/12, #2552),
    ``42598eed523daf4c``, ``3d6df1ac978c8769``
    (P24-102 (#2472) le 07/12 (typographie fr des 15 cellules de P24-95 et du canon :
    69 apostrophes typographiques + 29 insécables, +167 octets) ; avant : ``08070e087e762dc2``
    (P24-95 (#2472) le 07/12 ; avant : ``b6dec79f9038268a`` (P24-95, 06/12),
    ``2f46bf9e2123e884`` (W2-52, #2471, 06/12),
    ``f912c512717169e8`` (P24-83 suite, #2472, 04/12),
    ``0b7832e9fa653ccb`` (P24-83, #2472, 03/12),
    ``339ed8cb5cb3fd49`` (P24-82, #2173, 02/12),
    ``f6e002faf4897bc8`` (P24-81, 02/12),
    ``69299b1e3ea8359b`` (P24-73),
    ``2f1794e5ca586301`` (P24-65, 29/11),
    ``7f1fb16617e1ec53`` (#2399, 26/11),
    ``caab704810924fb0`` (P23-36, 25/11), ``fc23b9a748ce3758`` (P24-32), ``277aac83e0b71e64``) ;
  - pas de BOM ;
  - 679 lignes de corps -> 3 retirées (les ``|Link`` des 3 entités P&P) -> 676 conservées ;
  - les 3 ``|Description`` des 3 entités P&P sont dans la copie (l'auto-check épingle leur
    présence ; l'identité au registre est une conséquence du filtrage par rangée — l'outil ne
    transforme jamais une cellule — et c'est la suite qui l'épingle, tests 2 et 3) ;
  - seules les URL exactes des deux cartes peuvent contenir ``-review`` (16 cellules) : cette
    garde est ce qui refuse les liens de pré-release des 3 entités si leur ``|Link`` entrait ;
  - l'aller-retour du parse est identique.

Empreinte de sortie attendue (entrée de P24-137, 23/12 ; dérivation de P24-109, 10/12) :
  sha256 = 8b97c652e5e303cdfa6e29c6958571002074b0db2f38cce5bc6177b8706aee15 (1 189 875 octets),
  679 -> 3 -> 676, sur l'entrée ``aed105ac…`` (1 192 486 octets — l'entrée a bougé le 23/12
  par P24-137, #2471 : 84 cellules de texte, le tout en rangées conservées) ; sur l'entrée
  ``eb0800b4…`` de P24-112 (1 195 433 octets), même outil : ``02bef458…``, 1 192 822 octets
  (l'entrée avait bougé le 18/12 par P24-112, #2472 : les 105 traductions des six pages dans les 7 langues hors fr
  (15 clés × 7 langues), le tout en rangées conservées ; sur l'entrée ``ba68f79b…`` de la
  passe 2 de P24-120 (1 178 953 octets — l'entrée avait bougé le 16/12
  par la passe 2 de P24-120, #2471 : les 21 traductions de l'article 8 remplacées et la
  note d'illustration retirée des 8 `Content`, le tout en rangées conservées), même
  outil : ``9ae50b73…``, 1 176 342 octets ; sur
  l'entrée ``5b3f413d…`` de la chaîne de P24-120 (1 178 983 octets), même outil :
  ``9243ce0d…``, 1 176 372 octets ; sur l'entrée ``24dbc622…`` de P24-120 (1 178 968
  octets), même outil : ``14e390df…``, 1 176 357 octets ; sur l'entrée ``60364f18…`` de P24-100
  (1 113 822 octets), même outil : ``6fa7a1e8…``, 1 111 205 octets, 673 -> 3 -> 670 ;
  P24-109, lui, ne touche aucun octet du registre officiel, seule la dérivation change).
Historique, une empreinte de sortie par empreinte d'entrée — et, depuis P24-109, par version de
l'outil. Les entrées qui suivent la première ont été mesurées avec l'outil de leur époque, qui
retirait les 21 rangées des 3 entités P&P : rejoué aujourd'hui, le même registre d'entrée donne
une autre sortie.
  - eb0800b4… (1 195 433 octets) : P24-112 (#2472, 18/12), l'entrée en tête — les 105 cellules
    des 7 colonnes hors `fr` (15 clés × 7 langues : les 14 `WRITTEN` du grain P24-95 et la
    dérivée 8BF57CB5|Description) remplacées par la sortie de la chaîne de #2182, vérifiée
    cellule par cellule puis contre-relue ; toutes en rangées conservées : sortie 1 176 342 ->
    1 192 822 (+16 480) ; 679 -> 3 -> 676 inchangé ; contrôle cellule à cellule des deux
    dérivées (celle d'avant P24-112, sur le registre d'avant, contre celle d'ici) : 15 rangées
    modifiées (105 cellules), 0 ajoutée, 0 retirée, 676 communes identiques, dans le même
    ordre ;
  - ba68f79b… (1 178 953 octets) : la passe 2 de P24-120 (#2471, 16/12), l'entrée en tête avant
    P24-112 —
    les 21 traductions de l'article 8 remplacées (20 par la sortie de la chaîne de #2182
    avec le glossaire du site, 1 cellule de séance gardée : `Content` zh) et la note
    d'illustration retirée des 8 `Content` (-30 octets), le tout en rangées conservées :
    sortie 1 176 372 -> 1 176 342 (-30) ; 679 -> 3 -> 676 inchangé ; contrôle cellule à
    cellule des deux dérivées (celle d'avant la passe 2, sur le registre de la chaîne de
    P24-120, contre celle d'ici) : 3 rangées modifiées (22 cellules : les 21 traductions et
    le `fr` du `Content`), 0 ajoutée, 0 retirée, 673 communes identiques, dans le même
    ordre ;
  - 5b3f413d… (1 178 983 octets) : la chaîne de P24-120 (#2471, 15/12), celle en tête avant
    la passe 2 — 4
    cellules de traduction de l'article 8 remplacées par la sortie de la chaîne de #2182
    (`Title` en et es, `Teaser` en et pt ; +15 octets), toutes en rangées conservées : sortie
    1 176 357 -> 1 176 372 (+15) ; 679 -> 3 -> 676 inchangé ; contrôle cellule à cellule des
    deux dérivées (celle d'avant la chaîne, sur le registre de P24-120, contre celle d'ici) :
    2 rangées modifiées (4 cellules, les 4 du grain), 0 ajoutée, 0 retirée, 674 communes
    identiques, dans le même ordre ;
  - 24dbc622… (1 178 968 octets) : P24-120 (#2471, 15/12), celle en tête avant la chaîne —
    6 rangées
    nouvelles pour l'article 8 (une entité News : Title, Image, CropAnchor, Teaser, Content,
    UrlKey ; 27 cellules, +65 146 octets), toutes conservées : sortie 1 111 205 -> 1 176 357
    (+65 152 = +65 146 et 6 fins de rangée de plus) ; 673 -> 3 -> 670 devient 679 -> 3 -> 676 ;
    contrôle cellule à cellule des deux dérivées (celle de ``master`` sur l'entrée d'avant,
    contre celle d'ici) : 6 rangées ajoutées, 0 retirée, 0 modifiée, 670 communes identiques,
    dans le même ordre ;
  - 60364f18… (1 113 822 octets) : P24-100 (#2471, 09/12), celle en tête avant P24-120. Mesurée
    avec l'outil d'alors (21 rangées retirées) : sortie 1 085 322 -> 1 104 544 (+19 222),
    673 -> 21 -> 652, contrôle cellule à cellule des deux dérivées : 16 cellules, les 16 du
    grain. Rejouée avec l'outil P24-109 sur CETTE entrée : 1 104 544 -> 1 111 205 (+6 661),
    673 -> 21 -> 652 devient 673 -> 3 -> 670 ; diff des deux dérivées (celle de ``master``
    à ``c18dd522``, règle d'alors, contre celle d'ici, sur la même entrée) : 18 rangées
    ajoutées, 0 retirée, 0 modifiée, 652 communes identiques, les 16 cellules ``-review``
    autorisées inchangées (2 clés) ;
  - e60489f0… (1 094 600 octets) : P24-109 (#458 l.123, 10/12) sur l'entrée de P24-107 — les
    18 rangées de texte des 3 entités de lien Print and Play restent dans la dérivation
    (servies depuis W2-59, #135 c.7498323959), leurs 3 rangées ``|Link`` restent retirées :
    sortie 1 085 322 -> 1 091 983 (+6 661) ; 673 -> 21 -> 652 devient 673 -> 3 -> 670 ; diff
    des deux dérivées : 18 rangées ajoutées, 0 retirée, 0 modifiée, 652 communes identiques ;
    les 16 cellules ``-review`` autorisées sont inchangées (2 clés) ;
  - e60489f0… (1 094 600 octets) : celle en tête, P24-107 (#2472, 08/12) — 39622E28|Text reçoit
    le texte `fr` de 22735AB5|Text (-136 octets) ; la cellule est dans une rangée CONSERVÉE :
    sortie 1 085 458 -> 1 085 322 (-136) ; 673 -> 21 -> 652 inchangé ; contrôle cellule à
    cellule de la dérivée : 1 cellule, aucune autre ; tools/2495-six-pages-fr-check.py apparie
    désormais les deux cellules (PAIRS) ;
  - 38ac3d52… (1 094 736 octets) : celle en tête, P24-104 (#2472, 08/12) — typographie fr du
    reste de la colonne (55 cellules, +307 octets) et retrait de la phrase de 2538A3F0|Text
    (-122 octets) ; les 55 cellules sont toutes en rangée CONSERVÉE : sortie 1 085 273 ->
    1 085 458 (+185) ; 673 -> 21 -> 652 inchangé ; contrôle : tools/2495-six-pages-fr-check.py ;
  - 4c1a35e4… (1 094 551 octets) : celle en tête, état fusionné du 07/12 (#2552) — P24-103
    par-dessus la correction de contre-revue : une seule des cellules modifiées est dans une
    rangée conservée (6A24AE92|Description, +58 octets) : sortie 1 085 215 -> 1 085 273 (+58) ;
    673 -> 21 -> 652 inchangé ; contrôle : tools/2495-six-pages-fr-check.py ;
  - 42598eed… (1 094 325 octets) : celle en tête, P24-102 corrigé (#2472, 07/12), contre-revue de
    po-2023 — 2 insécables ajoutées dans 8A8636A4|Text, rangée CONSERVÉE : sortie
    1 085 213 -> 1 085 215 (+2) ; 673 -> 21 -> 652 inchangé ;
  - 3d6df1ac… (1 094 323 octets) : P24-102 (#2472, 07/12), typographie fr des
    15 cellules de P24-95 et du canon — sur les 14 cellules corrigées, 13 sont dans des
    rangées conservées et 1 dans une rangée retirée (8BF57CB5|Description, +10) : sortie
    1 085 058 -> 1 085 213 (+155, dont +10 pour la rangée retirée) ; 673 -> 21 -> 652
    inchangé ; contrôle : tools/2495-six-pages-fr-check.py ;
  - 08070e08… (1 094 158 octets) : celle en tête, P24-95 suite (#2472, 07/12) après l'entrée dans
    la colonne fr de la description du Poker léger (décision owner du 07/12 : deux jeux × deux PDF ;
    le texte du Tarot léger avec exactement deux substitutions — paquet, nombre de pages ;
    +274 octets) — 673 -> 21 -> 652 inchangé, et la sortie ne bouge pas : la ligne modifiée est
    l'une des 21 retirées (8BF57CB5|Description) ; contrôle : tools/2495-six-pages-fr-check.py ;
  - b6dec79f… (1 093 884 octets) : celle en tête, P24-95 (#2472, 06/12) après l'entrée dans la
    colonne fr des textes proposés des six pages (accueil, téléchargements, règles, amis,
    argumentation) — 14 cellules, colonne fr seule, +1 458 octets ; 673 -> 21 -> 652 inchangé ;
    contrôle cellule à cellule de la dérivée contre celle de l'entrée 2f46bf9e… : 14 cellules,
    les 14 du grain, colonne fr seule (+1 435 octets) ; contrat du grain :
    tools/2495-six-pages-fr-check.py ;
  - 2f46bf9e… (1 092 426 octets) : la précédente, W2-52 (#2471, 06/12) après le ré-épinglage
    des 63 liens d'images servis de ``981e5233`` (commit qu'aucune branche distante ne porte)
    vers ``1c426377`` (ancêtre de master ; blobs identiques 7/7) — 14 lignes, 63 cellules
    (fr 14 ; en/ru/pt/es/ar/fa/zh 7 chacune), 0 octet de différence de longueur ;
    673 -> 21 -> 652 inchangé ;
  - f912c512… (1 092 426 octets) : la précédente, P24-83 suite (#2472, 04/12) après la correction
    typographique du texte resté HORS de sa balise dans les 7 profils de l'accueil (app 33 ;
    0 octet — même longueur d'octets) : 35 cellules, une par profil et par langue
    (en 7, ru 7, pt 7, es 7, zh 7 ; ar et fa sans occurrence) — le geste corrige le défaut
    dans les 5 autres langues, pas seulement en français — 673 -> 21 -> 652 inchangé ;
    contrôle cellule à cellule de la dérivée : 35 cellules, les 35 du grain, champ Text seul ;
  - 0b7832e9… (1 092 426 octets) : 6e30b8c4129140676ed112ed9d7fa0a871af0ff49b6fca10dd3fcbd7a2acaddb
    (1 083 600 octets), P24-83 (#2472, 03/12) après la correction
    typographique du « V » hors balise dans les 7 profils de l'accueil (app 33 ; 0 octet —
    même longueur d'octets, une cellule par profil, colonne fr seule) — 673 -> 21 -> 652 inchangé ;
  - 339ed8cb… (1 092 426 octets) : 9f13c45b9b1f0df085bcda182b9d4d9e3afe796e2efd892029c1d437d4550108
    (1 083 600 octets), P24-82 (#2173, 02/12) après le passage en https
    de 17 adresses réparties sur 9 cellules (le vestige argumentum.myia.org vers le domaine
    canonique, 1 cellule ; les deux liens des remerciements, 8 cellules × 2 ; +18 octets) —
    673 -> 21 -> 652 inchangé, contrôle cellule à cellule de la dérivée : 9 cellules, les 9 du grain ;
  - f6e002fa… (1 092 408 octets) : 0890b5f5… (1 083 582 octets), P24-81 (#135, 02/12) ;
  - 69299b1e… (1 091 631 octets) : d920e65d… (1 081 676 octets), P24-73 ;
  - 92bf1e06… (1 166 864 octets) : calculée par ai-01 sur le blob master ;
  - fc23b9a7… (1 166 868 octets) : re-mesurée par po-2024 (P24-32, 24/11) ;
  - caab7048… (1 197 651 octets) : ef3eaa6a… (1 187 696 octets), re-mesurée par po-2023
    (P23-36, 25/11) après l'append des 8 versions du bloc « Argumentation » (+20 828 octets) —
    673 -> 22 -> 651 inchangé, contrôle cellule à cellule de la dérivée : 8 cellules, les 8 du grain ;
  - 7f1fb166… (1 197 107 octets) : 03bb92ae… (1 187 152 octets), re-mesurée par po-2024 (#2399, 26/11)
    après la bascule des 72 liens de lecture des neuf carnets CoursIA de l'épingle 7eea21ebefe vers main
    (arbitrage ai-01 c.7202556397 : les six autres liens de lecture restent épinglés) —
    673 -> 22 -> 651 inchangé, contrôle cellule à cellule de la dérivée : 16 cellules, les 16 du
    grain (2 articles × 8 langues) ;
  - 2f1794e5… (1 091 631 octets) : celle en tête, re-mesurée par po-2024 (P24-65, #2421, 29/11) après
    le remplacement des 8 cellules FB8362B1-…|Html par l'iframe du formulaire hébergé (option A,
    arbitrage ai-01 c.7245429996 ; -105 476 octets) — 673 -> 22 -> 651 inchangé, contrôle cellule à
    cellule de la dérivée : 8 cellules, les 8 du grain ;
  - 2f1794e5… (1 091 631 octets) : 2d8eb368… (1 081 676 octets), re-mesurée par po-2024 (P24-73, #2421, 01/12)
    après le passage de la hauteur de l'iframe Brevo de 305 à 800 px dans les 16 cellules des deux rangées
    qui la portent (FB8362B1-…|Html et 1D949D90-…|Text ; 0 octet) — 673 -> 22 -> 651 inchangé, contrôle
    cellule à cellule de la dérivée : 16 cellules, les 16 du grain.
  - 60364f18… (1 113 822 octets) : re-mesurée par po-2024 (P24-100, #2471, 09/12) après
    l'écriture des 16 cellules de l'article 6 (`Teaser` et `Content` de 8EC968E1-…, colonne
    `fr` et 7 traductions ; +19 222 octets) — les deux rangées sont CONSERVÉES ; 673 -> 21 ->
    652 inchangé, contrôle cellule à cellule des deux dérivées (entrée d'avant vs d'après) :
    16 cellules, les 16 du grain, aucune autre. Sortie : bf261cc0… (1 104 544 octets).
  - e60489f0… (1 094 600 octets) : re-mesurée par po-2024 (P24-107, 08/12) après l'écriture, à
    l'octet près, du texte `fr` de `22735AB5-…|Text` dans `39622E28-…|Text` (-136 octets) — les
    deux entités servent la même page d'accueil ; 673 -> 21 -> 652 inchangé, contrôle cellule à
    cellule de la dérivée entre l'avant et l'après : 1 cellule, `39622E28-…|Text` colonne `fr`,
    aucune autre. Sortie : 1ab5d009… (1 085 322 octets).
Toute autre valeur : STOP, et poster les deux sorties.
"""
import csv, hashlib, io, sys
src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
print('input sha256[:16]', hashlib.sha256(raw).hexdigest()[:16], 'bytes', len(raw))
assert hashlib.sha256(raw).hexdigest()[:16] == 'aed105acc5a2c07c', 'STOP: input is not the official registry'
assert not raw.startswith(b'\xef\xbb\xbf')
rows = list(csv.reader(io.StringIO(raw.decode('utf-8'), newline='')))
hdr, body = rows[0], rows[1:]
ki, gi, fi = hdr.index('key'), hdr.index('entity_guid'), hdr.index('field')
# P24-109 (#458 l.123) : les 3 entités de lien Print and Play, servies en production depuis
# W2-59 (#135 c.7498323959). Le motif du 22/11 — absentes de prod — est périmé pour leurs
# textes : leurs 18 rangées de texte (6 champs chacune) restent dans la copie.
ENTITES_PP = {'494AB453-EC8B-4372-A6F7-A4A13A142153', '8BF57CB5-4AC3-4E21-902C-32700B3C66BC', 'AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F'}
CHAMP_LIEN = 'Link'
# Seule la rangée du lien reste retirée : elle porte l'URL de pré-release, qui n'entre pas
# dans la copie (« sans y faire entrer les liens d'avant la release »). C'est la forme que
# l'outil avait jusqu'à P24-73 pour la seule ligne 6A24AE92|Link.
drop = lambda r: r[gi].upper() in ENTITES_PP and r[fi] == CHAMP_LIEN
kept = [r for r in body if not drop(r)]
gone = [r[ki] for r in body if drop(r)]
assert len(body) == 679 and len(gone) == 3 and len(kept) == 676, (len(body), len(gone), len(kept))
assert sum(1 for r in kept if r[gi].upper() in ENTITES_PP and r[fi] == 'Description') == 3
# P24-81 (#135 c.7345303588) : les seules cellules -review admises sont les URL
# exactes de ces deux cartes, chacune dans la colonne de sa langue.
# C'est aussi elle qui refuse les URL de pré-release des 3 entités P&P si leur rangée |Link entrait.
langs = ('fr', 'en', 'ru', 'pt', 'es', 'ar', 'fa', 'zh')
base = 'https://github.com/ArgumentumGames/Argumentum/releases/download/v2.1.0-review/'
allowed = {
    '6A24AE92-8177-44EF-841B-6A7C41937597|Link': 'Argumentum_TarotCards_Print.Play_Light_A4_',
    'C50AC298-0283-46F8-A86D-72E5115F7BF5|Link': 'Argumentum_Fallacies_Web_A0_',
}
for r in kept:
    for index, cell in enumerate(r):
        if '-review' in cell:
            lang = hdr[index]
            assert (r[ki] in allowed and lang in langs and
                    cell == base + allowed[r[ki]] + lang + '.pdf'), 'STOP: unauthorized -review cell'
buf = io.StringIO(newline='')
csv.writer(buf, lineterminator='\r\n').writerows([hdr] + kept)
out = buf.getvalue().encode('utf-8')
back = list(csv.reader(io.StringIO(out.decode('utf-8'), newline='')))
assert back == [hdr] + kept, 'STOP: round-trip mismatch'
open(dst, 'wb').write(out)
print('removed', len(gone)); [print('  -', k) for k in gone]
print('kept rows', len(kept), '| output sha256', hashlib.sha256(out).hexdigest(), 'bytes', len(out))
