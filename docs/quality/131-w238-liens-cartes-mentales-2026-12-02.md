# Liens externes des 16 cartes mentales — recensement et statut au 2026-12-02

**Grain** : W2-38 (#131), lane web2. **Objet** : les adresses portées par les nœuds des 16 cartes
mentales intégrées (`fallacies_<lang>.html`, `Virtues_<lang>.html`, 8 langues), et l'instrument qui les
relit. Ce document remplace les comptes provisoires publiés le 02/12 à 22:54 locale : une erreur
d'instrument y avait masqué neuf nœuds mal formés (§ « Correction »).

## Ce qui a été mesuré

Les pages sont lues sur **l'arbre servi**, pas dans le dépôt : la question est ce que reçoit le
visiteur. Une carte mentale ne contient presque pas de `<a href>` : chaque nœud est un
`<g … link="https://…">`, et un script place cette adresse sur l'unique ancre de la page au clic. Un
vérificateur qui ne lit que les ancres ne voit rien. L'outil lit donc les attributs de nœuds.

Commandes, depuis la racine d'un checkout, Python ≥ 3.9, std-lib seulement :

```bash
python tools/131-w238-mindmap-links.py --selftest
python tools/131-w238-mindmap-links.py extract --root <arbre servi> --out mm-links.json --census <recensement.json>
python tools/131-w238-mindmap-links.py read    mm-links.json readings.json
python tools/131-w238-mindmap-links.py synth   readings.json mm-links.json synth.json --expected-targets 3483 --lists
```

La lecture en ligne est anonyme, `GET` seul, `Range: bytes=0-0`, un octet lu au plus, vérification
TLS jamais désactivée, une requête par seconde et par hôte. L'extraction et la synthèse sont hors
ligne. `--census` est facultatif : il compare les octets lus sur disque aux octets reçus en HTTPS.

Mesuré le 02/12/2026, lectures de 20:39:55 à 21:44:43 locale, plus une lecture à 23:48:19 (§
« Correction ») ; synthèse finale à 23:54 locale, **code de sortie 0**.

| Grandeur | Valeur | Nature |
| --- | ---: | --- |
| Pages lues | 16 | mesuré |
| Octets disque = octets HTTPS | 16 / 16 | mesuré, au recensement initial |
| Occurrences de lien (une par nœud et par langue) | 12 459 | mesuré |
| Adresses distinctes | 3 483 | mesuré |
| Hôtes `http/https` | 101 | mesuré |
| Occurrences à deux adresses | 9 | mesuré |
| Occurrences sans adresse (`attribut non vide, pas de schéma`) | 7 | mesuré |
| Adresses encore en `http://` | 192 | mesuré |

**Verdicts par adresse** (somme 3 483, mesuré) :

| Verdict | Adresses | Lecture |
| --- | ---: | --- |
| `OK` | 3 333 | au moins une réponse 2xx |
| `MORT` | 15 | deux lectures concordantes 404 ou 410 |
| `REFUSE_OU_LIMITE` | 19 | deux lectures concordantes 401, 403, 429 ou ≥ 600 |
| `ERREUR_SERVEUR` | 105 | 5xx ; jamais compté mort |
| `NON_CONCLUANT` | 10 | DNS sans réponse ou certificat refusé |
| `NON_HTTP` | 1 | attribut qui n'est pas une adresse |

Lectures par adresse : 1 × 3 334, 2 × 34, 4 × 115 (mesuré). Aucune cible discordante. Une 5xx n'est
jamais un lien mort : c'est une erreur du serveur à relire. Aucune adresse morte ne repose sur une
seule lecture (garde `no_dead_link_on_a_single_reading`).

### Les 15 adresses mortes

Toutes lues `404, 404` (mesuré). Répartition par nombre de langues : 7 × 8, 1 × 7, 1 × 3, 6 × 1.
Hôtes : `fr.wikipedia.org` 4, `en.wikipedia.org` 2, `www.cairn.info` 2, `www.un.org` 2, et cinq hôtes
à une adresse chacun.

| pk | Langues | Adresse |
| --- | ---: | --- |
| 303, 317, 352, 353 | 8 | `http://www.cogsci.rpi.edu/~heuveb/teaching/CriticalThinking/Web/Presentations/EmotionalAppeals.pdf` |
| 195 | 8 | `https://blogs.lse.ac.uk/businessreview/2018/05/22/knowing-your-cognitive-limits-can-improve-your-decision-making/` |
| 217 | 8 | `https://en.wikipedia.org/wiki/Judgmental_language` |
| 39 | 8 | `https://en.wikipedia.org/wiki/The_squeaky_wheel_gets_the_grease*` |
| 569, 570, 576, 577 | 8 | `https://fr.wikipedia.org/wiki/Gestuelle_des_doigts_et_des_mains` |
| 183 | 8 | `https://halshs.archives-ouvertes.fr/halshs-02193571v2/document` |
| 220 | 8 | `https://www.cairn.info/revue-de-psychotherapie-psychanalytique-de-groupe-2006-1-page-111.htm` |
| 181 | 7 | `https://www.cairn.info/revue-savoirs-2008-2-page-115.htm` |
| 55 | 3 | `https://www.solen.ca/communication/conseils-et-astuces/7-attitudes-constructives-en-communication/` |
| 946 | 1 | `http://www.cs.oswego.edu/~blue/xhx/books/semiotics/glossaryL/section31/main.html` |
| 917 | 1 | `https://fr.wikipedia.org/wiki/Campagne_de_d%C3%A9nigrement` |
| 119 | 1 | `https://fr.wikipedia.org/wiki/Elitisme` |
| 816 | 1 | `https://fr.wikipedia.org/wiki/Ou_vous_%C3%AAtes_avec_nous` |
| 197 | 1 | `https://www.un.org/fr/sections/issues-depth/peace-and-security/` |
| 197 | 1 | `https://www.un.org/ru/sections/issues-depth/peace-and-security/` |

La liste se reproduit avec `synth … --lists` sur les mêmes lectures. Les adresses sont publiques ; les
lectures ne sont pas commitées (elles datent, et leur vérité expire).

### Refusées, erreurs serveur, non concluantes (mesuré)

- **19 refusées** : toutes `403, 403`, sur 13 hôtes.
- **105 en erreur serveur** : 104 sur `rationalwiki.org`, 1 sur `criticalthinkingacademy.net`. Sur
  420 lectures : 416 × 503 et 4 × 500.
- **10 non concluantes** : 9 noms sans réponse DNS (`getaddrinfo failed` ; confirmés sur trois
  résolveurs lors de la première passe) et 1 certificat non valide pour le nom du site
  (`CERTIFICATE_VERIFY_FAILED`, *Hostname mismatch* ; curl/Schannel refuse aussi, code 60). La
  vérification n'a pas été désactivée.
- **2 adresses `OK` redirigent vers un autre site** : à relire là-bas avant de les appeler vivantes.
  340 adresses `OK` le sont après redirection.

### Les 192 adresses en `http://` (mesuré)

97 vivantes telles quelles ; 92 vers l'hôte en 503 (son jumeau `https` répond 503 aussi) ; 1 PDF et
1 page morts (`404, 404`, jumeau `https` mort aussi) ; 1 refusée en 403. La correction de ces adresses
à la source relève d'un autre grain (P24-82, PR #2459) et n'est pas dans le périmètre de celui-ci.

## Trois défauts de données à corriger à la source

Lus dans `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv` (lecture seule, mesuré) et sur l'arbre
servi. **Ce grain ne modifie aucun CSV** : une correction de données est une décision mainteneur, une
PR par fichier.

1. **Ligne 41, pk 39, `link_en`** : `https://en.wikipedia.org/wiki/The_squeaky_wheel_gets_the_grease*`
   — un astérisque de balisage wiki a suivi l'adresse ; elle répond 404 dans les 8 langues.
2. **Ligne 819, pk 816** : `link_en` vaut `_ou_vous_%C3%AAtes_contre_nous`, qui n'est pas une adresse
   (0 adresse dans la cellule) ; `link_fr` pointe vers une page Wikipédia morte. Sept langues
   héritent de la valeur non nulle, mais vide d'adresse.
3. **Ligne 110, pk 108, `link_en`** : deux adresses dans une cellule, séparées par un saut de ligne.
   Le même défaut existe pour **pk 341** dans les 8 langues, avec une première adresse Wayback finissant
   par `#force`.

Mesure sur l'ensemble des deux fichiers : sur les cellules contenant deux `://`, **57 sont des adresses
Wayback légitimes** (`web.archive.org/web/<horodatage>/http://…`, le second schéma est *dans* l'adresse)
et **1 est une vraie concaténation** (pk 108, sans séparateur après le premier `https://`). Le fichier
Vertues n'a aucune cellule à deux adresses. Les 57 adresses Wayback ne sont pas des défauts : l'outil
les laisse entières.

## Correction du 02/12 — un attribut à deux adresses masquait neuf nœuds

La page sert une cellule à deux adresses comme **un seul attribut**, joint par `&#xA;`. La première
extraction appliquait la forme canonique à l'attribut entier :

- **pk 341 (8 langues)** : le `#force` de la première adresse ouvrait le fragment ; la seconde adresse
  disparaissait avec lui, et le nœud était réduit à l'adresse Wayback seule, qui répond 200. Huit
  nœuds étaient donc comptés `OK` alors que le nœud porte encore l'attribut entier.
- **pk 108 (anglais)** : sans `#`, les deux adresses restaient collées dans le chemin ; la cible était
  comptée morte, mais ce n'était pas une adresse réelle : deux adresses concaténées.

L'outil éclate maintenant l'attribut **avant** canonisation, et chaque adresse garde le marqueur
`multi_address_node`. Après correction (mesuré) : 12 459 occurrences identiques, 3 483 cibles (une
retirée, une ajoutée), **OK 3 333** (au lieu de 3 332) et **mortes 15** (au lieu de 16). L'adresse
anglaise réelle de pk 108 répond 200 ; la seconde adresse est commune aux pk 1021, 108 et 341 et
répond 206 ; la première adresse de pk 341 répond 200.

**Les neuf nœuds restent des défauts de données** bien que leurs adresses, lues séparément, répondent.
Ce défaut est distinct des 15 liens morts et n'apparaît dans aucun des deux comptes : c'est la forme
de l'attribut servi qui est fautive, pas le serveur distant.

## Lecture

- **Les 15 mortes sont à corriger à la source**, dans le CSV de taxonomie, par une décision
  mainteneur ; deux d'entre elles (pk 39, pk 816) sont des défauts d'adresse, non des liens qui ont
  vieilli.
- **Le nœud pk 341 et la cellule anglaise pk 108 sont mal formés à la source** : deux adresses dans
  une cellule prévue pour une seule. SUPPOSÉ d'après le script lu, non mesuré dans un navigateur : au
  clic, l'ancre reçoit l'attribut entier, qui n'est pas une adresse valide.
- **Ne pas confondre les objets** : 15 adresses mortes (par cible) et 9 nœuds mal formés (par nœud et
  par langue) ne s'additionnent pas. Le premier compte agrège par adresse ; le second énumère des
  occurrences.

## Bornes de l'instrument

- **Un verdict `OK` dit qu'un serveur a répondu 2xx à un `GET` anonyme d'un octet.** Il ne dit pas que
  le contenu est le bon, ni qu'un navigateur afficherait la page. Les 2 `OK` redirigées vers un autre
  site sont à relire.
- **`ERREUR_SERVEUR` n'est pas `MORT`** : 104 adresses dépendent d'un seul hôte en 503 ; une nouvelle
  lecture peut les rétrograder ou les confirmer.
- **Un nom sans réponse DNS n'est pas une mort certaine** : neuf cibles restent non concluantes.
- **Une adresse `http://` vivante n'est pas une adresse à conserver** : le passage en `https` se décide
  à la source.
- **Le certificat refusé par les deux piles TLS** (Python et curl/Schannel) est un résultat sur le site,
  pas un contournement : la cible reste `NON_CONCLUANT`, sans classe « certificat refusé » dédiée. Une
  telle classe a été envisagée puis **retirée** pour ne pas changer les chiffres publiés sans arbitrage.
- **Non mesuré** : le rendu réel dans un navigateur au clic sur un nœud à deux adresses ; la
  disponibilité des adresses à une autre date.
- **Non vérifié** : l'effet d'une correction du CSV sur les pages servies (elle appelle une
  régénération, hors périmètre web2).

## Preuves hors ligne exécutées sur l'outil

- `--selftest` : 16 cas de la table de décision, sans requête ; la séparation d'attributs à deux
  adresses y est épinglée. Correctif désactivé sur une copie : exit 2.
- Extraction : 7 gardes vertes ; dossier vide : exit 2. La garde `every_address_of_a_node_is_a_target`
  exige que chaque adresse d'un attribut à plusieurs soit une cible.
- Synthèse : 8 gardes vertes. Contre-épreuve : marqueur d'adresse multiple retiré d'une cible : exit 2.
- Bibliothèque livrée (`131-w238-link-status.py`) : parité avec l'instrument du 02/12 sur les 3 483
  cibles (canonique, classe, synthèse, table de décision : 0 écart) ; `dump` atomique sans résidu
  `.tmp` en cas d'échec ; `selftest` rouge sur une mutation de la table de décision.

Raccorder ce `--selftest` à la suite Python de la CI est une proposition hors périmètre de cette PR.

## Mise à jour 2026-12-03 (W2-41, #458) — gardes rendues visibles, `--selftest` câblé en CI

Suivi du grain W2-41, ouvert par la lecture du merger de #2460 (c.7367638407), qui mesurait deux mutants
**verts** (S5 : `canonical()` garde le fragment ; M1 : couper sur n'importe quel espace) et la garde
`targets_and_hosts_as_extracted` **court-circuitée** quand `--expected-targets` est omise.

- **Garde** : les **hôtes** et les **cibles non-HTTP** sont comparés **toujours** ; seule l'égalité du
  **nombre** de cibles à `--expected-targets` reste conditionnelle. Omettre l'option ne tait plus les
  deux comparaisons que le nom de la garde promet.
- **`--selftest` : neuf contrôles de plus** (14 au total, sans requête) — cinq découpes d'adresses (dont
  un espace qui n'est pas un séparateur), deux identités `canonical()` (fragment retiré, port par défaut,
  casse), et six cas de la garde sur une fixture temporaire : « option omise + hôte faux ⇒ exit 2 »,
  « option omise + cible non-HTTP absente ⇒ exit 2 », « option donnée, bon compte, hôte absent ⇒ exit 2 »,
  « option donnée, mauvais compte ⇒ exit 2 », et le contrôle « tout cohérent, option omise ⇒ exit 0 »
  avec la vérification que les six autres gardes y restent vertes.
- **CI** : `tools/131-w238-mindmap-links.py --selftest` est joué par le job `mindmap-links-selftest` de
  `python-tools-tests.yml` — la dernière ligne de la section précédente est donc close.

Preuve par mutants, sur des copies (la branche n'est jamais mutée) : sain → exit 0 ; M1 → 1 cas rouge ;
S5 → 2 ; garde court-circuitée → 2 ; garde toujours vraie → 4 ; chaque mutant sort en 2.

Refs #131 — mise à jour jouée par la lane web2.
