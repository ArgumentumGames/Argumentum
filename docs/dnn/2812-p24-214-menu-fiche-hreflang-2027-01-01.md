# #2812 — Le nom des deux pages dans le fil d'Ariane, et les liens entre langues de chaque fiche (grain P24-214)

**Date :** 2027-01-01 · **Lane :** po-2024 · **Contre-revue :** web2, le 1er janvier 2027 — favorable ; réserves R1 à R4 ([c.8275222591](https://github.com/ArgumentumGames/Argumentum/pull/2848#issuecomment-8275222591)), traitées par la révision qui suit (§ 2, § 2.2, § 5, § 6) · **Ordre :** ai-01, 1er janvier 2027, 01:58Z (tableau de bord du workspace).

**En bref.** Deux défauts, mesurés sur le site servi le 1er janvier 2027 et corrigés dans le dépôt. **Rien n'est servi** : la pose est à web2, après la fusion (§ 6).

1. **Le fil d'Ariane** d'une page de sophisme ou de vertu dit « Sophismes » ou « Vertus » — en français — dans les sept autres langues. Les deux clés de langue manquaient. Elles sont posées dans les sept fichiers de langue du thème, avec le mot que les articles du site emploient déjà (§ 2).
2. **Les liens entre langues.** Une fiche (`/Sophismes/pk/1045`, `/Vertus/pk/1`) annonce 0 langue équivalente ; la même page sans clé en annonce 9. Le thème n'écrivait ces balises que sur la page nue. Il les écrit aussi sur les fiches : une fiche a une adresse par langue, ce qu'un article n'a pas (§ 3). La règle ne vaut que sur les deux onglets de l'encyclopédie : sur un autre onglet, le même segment ne veut rien dire, et l'adresse garde ce qu'elle a aujourd'hui (§ 1.2).

**Ce que le grain ne fait pas.** Il ne met pas les deux pages dans le menu principal. Elles en restent écartées, et `NOINDEX, NOFOLLOW`, jusqu'à ce que le propriétaire les ait vues (#2812). Les gabarits du menu lisent les mêmes clés : le jour où les pages y entrent, leur nom sera déjà traduit.

Sauf mention contraire, les chiffres sont **mesurés**. Trois choses sont **supposées**, parce qu'aucune page n'a été lue après une pose : les deux dernières colonnes du tableau de § 1.3, le nom après la flèche de chaque paire du tableau de § 2.2 et tout le § 6. Ce sont les verdicts du banc, rejoué sur le texte même du thème. Les lectures du site sont anonymes (aucun compte, aucun en-tête d'authentification), faites le 1er janvier 2027 entre 02:58Z et 04:13Z, puis entre 07:49Z et 07:52Z (§ 2.2 et § 5), par des scripts hors dépôt ; les tableaux de cette fiche sont remplis par programme depuis leurs sorties brutes.

**La préproduction n'a pas été lue** : depuis ce poste, son nom se résout en une adresse de bouclage et la connexion y est refusée (mesuré le 2027-01-01T05:30:49Z) ; le contrôle, le site de production, répond 200. Les deux identifiants d'onglet posés dans le thème (173 et 174) sont ceux mesurés sur le site servi.

## 1. Les deux défauts, mesurés sur le site servi

### 1.1 Le fil d'Ariane

| Page | Langue de la page | Fil d'Ariane servi | Dernier lien du chemin, dans le corps de la page |
|---|---|---|---|
| `/en/Sophismes/pk/1045` | en-US | « Sophismes » | « Fallacy » |
| `/en/Vertus/pk/1` | en-US | « Vertus » | « Valid argument » |
| `/ru/Sophismes/pk/1045` | ru-RU | « Sophismes » | « Софизмы (ложные аргументы) » |
| `/ar/Sophismes/pk/1045` | ar-SA | « Sophismes » | « السفسطة » |
| `/fa/Vertus/pk/1` | fa-IR | « Vertus » | « استدلال معتبر » |
| `/zh/Sophismes/pk/1045` | zh-CN | « Sophismes » | « 谬论 » |
| `/es/Vertus/pk/1` | es-ES | « Vertus » | « Argumento válido » |
| `/pt/Sophismes/pk/1045` | pt-BR | « Sophismes » | « Falácia » |

- Sur les huit pages, le fil d'Ariane porte le nom interne français de la page. Le chemin qui mène à la racine de l'encyclopédie, lui, est dans la langue de la page : c'est le nom de l'entrée racine du corpus.
- Témoin : `/en/Actus` porte « News » dans son fil d'Ariane. Le mécanisme marche là où la clé existe.
- Sur `/en/Sophismes/pk/1045`, le menu principal compte 11 liens. Aucun ne mène aux deux pages, sauf les huit liens du changement de langue : ils pointent déjà vers l'adresse traduite de la fiche.

**La cause, dans le dépôt.** `controls/theme-body.ascx`, `LocalizeBreadcrumb` : le thème remplace le texte de chaque crumb par la clé `Menu.Tab<id>.Text`, lue dans le fichier de langue de la culture en cours. Clé absente : il laisse le nom construit par DNN (`Tabs.TabName`), une seule valeur, en français. Les onglets sont 173 (sophismes) et 174 (vertus), lus sur `?tabid=` (`tabid=173` répond `/Sophismes`, `tabid=174` répond `/Vertus` ; `tabid=148` répond `/actus`). Sur `origin/master` (`d9647bfc`) aucune des deux clés n'existe dans le thème : `git grep -c -E "Menu\.Tab(173|174)\.Text" d9647bfc -- DNNPlatform/Portals/_default/Skins/2shineBS5/` ne rend aucune ligne.

### 1.2 Les liens entre langues

| Adresse demandée, dans les huit langues | Réponses | Balises `hreflang` par page |
|---|---|---|
| `/Sophismes` (page nue) | 200 × 8 | 9, dont `x-default` × 1 |
| `/Sophismes/pk/1045` | 200 × 8 | 0 |
| `/Vertus/pk/1` | 200 × 8 | 0 |

Mesuré : 24 pages lues (trois adresses, huit langues), aucune description multiple, aucune redirection suivie, aucune réponse hors 2xx.

**La cause, dans le dépôt.** Le thème n'écrivait les liens entre langues que si le chemin demandé est l'adresse de l'onglet dans la culture en cours (la « page nue »). Le chemin d'une fiche est cette adresse suivie de `/pk/<clé>`. Il n'était pas reconnu : la page ne recevait qu'une adresse canonique, la sienne, et aucune langue équivalente.

**Le même segment, sur un autre onglet.** `/en/Actus/pk/1045` est une adresse publique du site : réponse 200, aucune fiche, 0 langue équivalente, canonique : son propre chemin. Elle n'a pas à être annoncée comme la jumelle de `/Actus` dans les huit langues : c'est une liste d'actualités, pas une fiche. C'est pour cela que la règle du § 3.1 est fermée sur les deux onglets de l'encyclopédie, et que le banc rejoue deux cas sur ce segment (§ 4.1).

### 1.3 Les formes d'adresse que le site sert

Le site répond à plusieurs écritures de la même fiche. Elles décident de ce que le thème doit reconnaître.

| Adresse demandée | Réponse | Ce que la page montre | Canonique aujourd'hui | `hreflang` aujourd'hui | Canonique après la pose (supposé) | `hreflang` après la pose (supposé) |
|---|---|---|---|---|---|---|
| `/en/Sophismes/pk/1045` | 200 | la fiche 1045 | la sienne | 0 | composée, clé comprise | 9 |
| `/en/Sophismes/PK/1045` | 200 | la fiche 1045 | la sienne | 0 | composée, clé comprise | 9 |
| `/en/Sophismes/Pk/1045` | 200 | la fiche 1045 | la sienne | 0 | composée, clé comprise | 9 |
| `/en/sophismes/pk/1045` | 200 | la fiche 1045 | la sienne | 0 | composée, clé comprise | 9 |
| `/en/SOPHISMES/pk/1045` | 200 | la fiche 1045 | la sienne | 0 | composée, clé comprise | 9 |
| `/en/Sophismes/pk/%31%30%34%35` | 200 | la fiche 1045 | la sienne | 0 | composée, clé comprise | 9 |
| `/en/Sophismes/pk/1045/` | 200, redirigée | la fiche 1045 | /en/Sophismes/pk/1045 | 0 | composée, clé comprise | 9 |
| `/en/Sophismes/pk/0` | 200 | la racine (clé `0`) | la sienne | 0 | celle de la page nue, sans la clé | 9 |
| `/en/Sophismes/pk/%201045` | 200 | la fiche 1045 | /en/Sophismes/pk/ 1045 | 0 | la sienne, inchangée | 0 |
| `/en/Sophismes/pk/1045/extra` | 200 | la fiche 1045 | la sienne | 0 | la sienne, inchangée | 0 |
| `/en/Sophismes?pk=1045` | 200 | la fiche 1045 | /en/Sophismes | 9 | celle de la page nue, inchangée | 9 |
| `/en/Sophismes/pk/1?pk=1045` | 200 | la fiche 1 | /en/Sophismes/pk/1 | 0 | composée, clé du chemin | 9 |
| `/en/Sophismes/pk/0104` | 404 | page introuvable | la sienne | 0 | la sienne, inchangée | 0 |
| `/en/Sophismes/pk/%30%31%30%34` | 404 | page introuvable | /en/Sophismes/pk/0104 | 0 | la sienne, inchangée | 0 |
| `/en/Sophismes/pk/999999999` | 404 | page introuvable | la sienne | 0 | composée, clé comprise | 9 |
| `/en/Sophismes/pk/1234567890` | 404 | page introuvable | la sienne | 0 | la sienne, inchangée | 0 |
| `/en/Sophismes/pk/1045/pk/1` | 404 | page introuvable | la sienne | 0 | la sienne, inchangée | 0 |
| `/en/Vertus/pk/1` | 200 | la vertu 1 | la sienne | 0 | composée, clé comprise | 9 |
| `/en/vertus/pk/1` | 200 | la vertu 1 | la sienne | 0 | composée, clé comprise | 9 |
| `/Vertus/pk/1` | 200 | la vertu 1 | la sienne | 0 | composée, clé comprise | 9 |
| `/en/Sophismes/pk/1` | 200 | la fiche 1 | la sienne | 0 | composée, clé comprise | 9 |
| `/en/Vertus/pk/1045` | 404 | page introuvable | la sienne | 0 | composée, clé comprise | 9 |
| `/en/Actus/pk/1045` | 200 | aucune fiche | la sienne | 0 | la sienne, inchangée | 0 |
| `/en/Sophismes` | 200 | la racine (clé `0`) | la sienne | 9 | celle de la page nue, inchangée | 9 |

Une première sonde en a lu 16 au total ; en voici quatre : `/en/Sophismes/pk/0100` et `/en/Sophismes/pk/+1045` répondent 404 ; `/en/Sophismes/pk` et `/en/Sophismes/details/1045` répondent 200 (une autre vue).

Ce qu'il faut en retenir :

- le nom de l'onglet s'écrit dans n'importe quelle casse, et `pk` aussi ; les chiffres peuvent arriver codés (`%31%30%34%35`) ;
- la page lit la clé en supprimant les espaces (`%201045` montre la fiche 1045) ; une clé inconnue mais bien formée répond 404, ainsi qu'un zéro de tête (`/pk/01`, témoin de la dernière sonde) ;
- la forme `?pk=1045` montre la fiche 1045, mais son chemin est celui de la page nue.

### 1.4 La clé `0` est la racine, c'est-à-dire la page nue

`/pk/0` n'est pas une fiche comme les autres : la page sert là la racine de l'encyclopédie, sans clé. Mesuré sur 5 couples (`/en/Sophismes`, `/Sophismes`, `/en/Vertus`, `/zh/Sophismes`, `/ar/Sophismes`, chacun avec et sans `/pk/0`) :

- même titre, même description, même fil d'Ariane, même titre Open Graph, d'une adresse à l'autre ;
- 37 lignes différentes à chaque couple, toutes classées : 11 paires portent l'adresse (la canonique, l'action du formulaire, 8 liens de changement de langue, l'adresse de retour du lien de connexion) et 9 balises de langue n'ont pas d'homologue : 31 lignes ; 6 lignes sont des jetons d'état ;
- aujourd'hui `/pk/0` déclare sa propre adresse comme canonique, sans langue équivalente.

Une règle qui traiterait `0` comme une clé de fiche donnerait à ce seul contenu une deuxième adresse canonique, sous `/pk/0`, et un deuxième lot de langues équivalentes. Le thème lui donne donc la part vide : il prend l'adresse canonique et les liens de langue de la page nue (§ 3.1).

## 2. Le mot choisi, et d'où il vient

L'ordre d'ai-01 : « avec le mot que le site emploie déjà ». La source est la colonne de chaque langue dans `docs/dnn-localization/eav-content.csv` (685 lignes de données : l'export du registre des articles du site). Le compte porte sur la forme exacte du mot, sans tenir compte de la casse, et sur les lignes de l'export qui le contiennent.

7 fichiers, +49 / −0 dans `DNNPlatform/Portals/_default/Skins/2shineBS5/App_LocalResources/` : `Menu.Tab173.Text` et `Menu.Tab174.Text`, insérées après `Menu.Tab171.Text`. Rien dans `fr-FR`, ni dans le fichier de base, ni dans `de-DE`. **Le français n'a pas de clé : c'est la règle que tient un fait du dépôt** (`SkinTitleLocalizationContractTests.FrAndInvariantResxCarryNoMenuTabKeys`). Le nom de l'onglet est en français (« Sophismes », « Vertus ») ; sans clé, le fil d'Ariane et le menu lisent le nom de l'onglet. **Après la pose, le fil d'Ariane dit donc « Sophismes » et « Vertus » en français, comme aujourd'hui, et le mot posé dans les sept autres langues ; le menu en fera autant le jour où les deux pages y entreront** — **supposé**, d'après le code : aucune page n'a été lue après une pose.

| Culture | `Menu.Tab173.Text` (les sophismes) | Usage dans les articles | `Menu.Tab174.Text` (les vertus) | Usage dans les articles |
|---|---|---|---|---|
| en-US | Fallacies | 92 occurrences, dans 21 lignes | Virtues | 27 occurrences, dans 9 lignes |
| es-ES | Falacias | 57 occurrences, dans 21 lignes | Virtudes | 26 occurrences, dans 9 lignes |
| pt-BR | Falácias | 46 occurrences, dans 17 lignes | Virtudes | 26 occurrences, dans 9 lignes |
| ru-RU | Софизмы | 14 occurrences, dans 11 lignes | Добродетели | 10 occurrences, dans 5 lignes |
| ar-SA | المغالطات | 38 occurrences, dans 15 lignes | الفضائل | 21 occurrences, dans 8 lignes |
| fa-IR | مغالطه‌ها | 38 occurrences, dans 15 lignes | فضیلت‌ها | 25 occurrences, dans 9 lignes |
| zh-CN | 谬误 | 159 occurrences, dans 48 lignes | 美德 | 27 occurrences, dans 9 lignes |

Rejouer un compte (ici « Fallacies » dans la colonne anglaise : occurrences, puis lignes qui le contiennent) :

```
python -X utf8 -I -c "import csv,io,re;R=list(csv.reader(io.StringIO(open('docs/dnn-localization/eav-content.csv','rb').read().decode('utf-8-sig'),newline='')));i=R[0].index('en');C=[r[i] if i<len(r) else '' for r in R[1:]];print(sum(len(re.findall('(?i)fallacies',c)) for c in C),sum(1 for c in C if re.search('(?i)fallacies',c)))"
```

Rendu attendu : `92 21`.

**Ce que ce compte dit, et ce qu'il ne dit pas.** Une sous-chaîne compte aussi les mots qui la prolongent. Le radical à la place du mot, même commande, sur le fichier de la source (rejoué le 1er janvier 2027) : « Falacia », 83 occurrences, dont les 57 de « Falacias » ; « Софизм », 119 occurrences, dont les 14 de « Софизмы » ; « مغالطه », 116 occurrences, dont les 38 de « مغالطه‌ها » ; « فضیلت », 27 occurrences, dont les 25 de « فضیلت‌ها ». La table dit l'usage du mot posé dans les articles ; elle ne départage pas une forme d'une forme rivale. Cette comparaison se lit au § 2.1, avec un seul instrument pour les deux côtés.

### 2.1 Les formes rivales

Autre sonde, autre règle de compte : les mots écrits en minuscules, découpés sur les espaces et la ponctuation, qui portent le radical.

| Langue | Radical retenu : formes les plus fréquentes | Occurrences | Radical rival | Occurrences (lignes) |
|---|---|---|---|---|
| anglais | fallacy ×49, fallacies ×41, fallacious ×40 | 143 | chaque-sophisme-a-sa-pla… ×1, sophismes-x-scenarios-le… ×1 | 2 (1 lignes) |
| espagnol | falacias ×56, falacia ×25 | 81 | sofisma ×1, sofismas ×1 | 2 (1 lignes) |
| portugais | falácias ×42, falaciosos ×31, falacioso ×24 | 118 | sofismas ×10, sofisma ×6 | 16 (4 lignes) |
| russe | софизмов ×39, софизмами ×28, софизм ×16 | 112 | aucune | 0 (0 lignes) |
| arabe | المغالطات ×30, مغالطة ×19, المغالطة ×8 | 88 | السفسطات ×3, سفسطة ×1 | 4 (3 lignes) |
| persan | مغالطه‌آمیز ×36, مغالطه‌ها ×27, مغالطه ×26 | 127 | سفسطه‌بافی ×1 | 1 (1 lignes) |
| chinois | 论证谬误 ×4, 让参与者置身情境：每个人都要为一个主张辩护，也都要学习识别他人的谬误。游戏是开展… ×2, 每个谬误各归其位：Argumentum ×2 | 131 | 谬论×情景：游戏即数据集 ×2, 抽一张情景卡，打出一张谬论卡：Argumentu… ×1 | 3 (3 lignes) |

Pour les vertus, le radical rival n'a été compté dans aucune des six langues ; le radical retenu compte : anglais 30 ; espagnol 26 ; portugais 26 ; russe 24 ; persan 27 ; chinois 26.

Les mêmes formes se lisent dans l'export 2sxc du dépôt (`DNNPlatform/Portals/1/2sxc/Glossary3/App_Data/app.xml`) : ar : المغالطات ×38 ; ar : الفضائل ×21 ; ar : الفضيلات ×0 ; ar : الفضيلة ×1 ; fa : مغالطه‌ها ×38 ; fa : فضیلت‌ها ×25 ; fa : فضایل ×0 ; fa : مغالطات ×0.

### 2.2 Deux réserves pour la contre-revue

**Le fil d'Ariane nomme le genre ; la page racine porte un autre nom — dans les huit langues.** Le fil d'Ariane dira « Fallacies » après la pose ; la page racine, elle, s'appelle « Fallacy » — et « Valid argument » sur l'onglet des vertus. Les seize pages racine des deux onglets ont été lues (lecture anonyme du 1er janvier 2027, 07:49Z puis 07:51Z, deux lectures concordantes ; le nom servi est le `og:title` de la page, décodé et mis en NFC). Mesuré, par programme : **aucun des seize noms servis n'est égal au nom que le fil d'Ariane porte ou portera** — le mot posé dans les sept langues à clé, le nom de l'onglet en français ; les seize noms servis sont ceux de la ligne racine des deux CSV du corpus.

| Langue | Onglet 173 (les sophismes) : entrée racine → fil d'Ariane | Onglet 174 (les vertus) : entrée racine → fil d'Ariane |
|---|---|---|
| français | « Argument fallacieux » → « Sophismes » (pas de clé : inchangé) | « Argument valable » → « Vertus » (pas de clé : inchangé) |
| anglais | « Fallacy » → « Fallacies » | « Valid argument » → « Virtues » |
| russe | « Софизмы (ложные аргументы) » → « Софизмы » | « Обоснованный аргумент » → « Добродетели » |
| portugais | « Falácia » → « Falácias » | « Argumento válido » → « Virtudes » |
| espagnol | « Falacia » → « Falacias » | « Argumento válido » → « Virtudes » |
| arabe | « السفسطة » → « المغالطات » | « حجة معتبرة » → « الفضائل » |
| persan | « بحث و جدل سفسطه‌آمیز » → « مغالطه‌ها » | « استدلال معتبر » → « فضیلت‌ها » |
| chinois | « 谬论 » → « 谬误 » | « 有效论证 » → « 美德 » |

Après la flèche : le mot posé, donc le fil d'Ariane **après la pose** — **supposé**, aucune page n'a été lue après une pose ; en français, le fil d'Ariane d'aujourd'hui, qui ne change pas, puisqu'il n'y a pas de clé. Dans trois paires — russe, portugais, espagnol, sur l'onglet des sophismes — l'un des deux noms contient l'autre : mesuré. Partout ailleurs, c'est un autre nom, ou le même radical sous une autre fin (« Fallacy », « Fallacies ») : **lu** sur la table, non mesuré. L'usage des deux radicaux dans les articles du site se lit au § 2.1, avec un seul instrument pour les deux côtés : arabe, 88 formes du radical retenu contre 4 du rival ; chinois, 131 contre 3 ; persan, 127 contre 1.

- **Aucun des sept mots n'a été relu par un locuteur natif.** Le choix suit la règle donnée (§ 2) ; un locuteur pourrait préférer l'autre forme là où la racine du corpus en porte une.
- **Le nom de l'entrée racine n'a pas été touché.** Le changer serait une autre décision : c'est une cellule du corpus, pas une clé de thème.

À rejouer hors du site, depuis la racine du dépôt (les quatorze paires des sept langues à clé : le nom de la racine vient des deux CSV, le mot posé des sept `.resx`) :

```
python -X utf8 -I -c "import csv,io,re;R=lambda p:list(csv.reader(io.StringIO(open(p,'rb').read().decode('utf-8-sig'),newline='')));A=R('Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv');B=R('Cards/Fallacies/Argumentum Virtues - Taxonomy.csv');d='DNNPlatform/Portals/_default/Skins/2shineBS5/App_LocalResources/2shine.';rac=lambda X,k,l:[x for x in X[1:] if x[0].strip()=='0'][0][X[0].index(k+'_'+l)];mot=lambda c,o:re.search('name=.Menu.Tab%d..[^>]*>[^<]*<value>([^<]*)'%o,open(d+c+'.resx',encoding='utf-8-sig').read()).group(1).strip();P=[(l,o,rac(X,k,l),mot(c,o)) for l,c in zip('en ru pt es ar fa zh'.split(),'en-US ru-RU pt-BR es-ES ar-SA fa-IR zh-CN'.split()) for X,k,o in ((A,'text',173),(B,'title',174))];[print(l,o,repr(r),repr(m),'EGAUX' if r==m else 'differents') for l,o,r,m in P];print('RACINES-SANS-SITE|%d paires|egales=%d'%(len(P),sum(r==m for _,_,r,m in P)))"
```

Rendu attendu : quatorze lignes `differents`, puis `RACINES-SANS-SITE|14 paires|egales=0`. Les deux paires françaises se lisent dans le tableau : leur second nom est celui de l'onglet, servi aujourd'hui dans les huit langues (§ 1.1).

## 3. Ce qui change dans le dépôt

### 3.1 Le thème reconnaît une fiche

`controls/theme-body.ascx` (+87 / −3). Les décisions :

- **La reconnaissance.** Le chemin demandé doit être l'adresse composée de l'onglet dans la culture en cours, suivie de `/pk/<clé>`. La comparaison ignore la casse et se fait après décodage, comme pour la page nue. La partie reconnue est toujours écrite en minuscules (`/pk/1045`).
- **La règle de la clé.** Des chiffres seulement, neuf au plus, `0` seule ou sans zéro de tête. C'est la règle de la page elle-même (`AppCode/Encyclopedia/EntryPage.cs`, `IsKey`). Le test lit la borne dans le code de la page et la compare à celle de l'émetteur : il ne la recopie pas.
- **La clé `0`.** Sa part est vide (§ 1.4) : l'adresse demande la canonique et les langues de la page nue.
- **L'adresse canonique.** Sur une fiche, c'est l'adresse composée, clé comprise. Les autres écritures de la même fiche (`/PK/1045`, chiffres codés, onglet en minuscules) déclarent donc la même canonique.
- **Les langues équivalentes.** Une par langue, plus `x-default`, chacune avec la clé.
- **La porte.** La reconnaissance ne se fait que sur les deux onglets qui lisent `/pk/<clé>` : 173 (`/Sophismes`) et 174 (`/Vertus`), les `tabid=` mesurés sur le site servi. Sur tout autre onglet, le segment ne veut rien dire (`/en/Actus/pk/1045` sert la liste des actualités, mesuré) : l'adresse garde sa canonique et ses zéro langue équivalente, comme avant. La porte est fermée par défaut : sur un portail dont les identifiants d'onglet seraient différents, la règle ne s'applique pas.
- **Rien ne change ailleurs.** Un article, un autre onglet, une clé que la page refuse : le chemin demandé seul, sans langue équivalente, comme avant.

Le code reste du C# 5 : le banc compile le bloc avec le compilateur du framework et vérifie qu'il refuse du C# 6 (`CS5_ORACLE|OK|cs6_rejected_with_1525,1003`).

### 3.2 Les sept fichiers de langue

7 fichiers, +49 / −0 (§ 2), avec un commentaire d'une ligne qui dit d'où viennent les mots et qu'ils n'ont pas été relus par un natif.

### 3.3 Le banc et les tests

- `docs/dnn/2435-alias-choice-harness.ps1` : une clé `FICHE` (26 cas) et une clé `FICHE-OLD` (la règle d'avant, rejouée).
- `SkinHreflangContractTests` : 22 faits nouveaux (26 → 48).
- `SkinResxMetaContractTests` : 3 faits nouveaux (5 → 8).
- `SkinTitleLocalizationContractTests` : les onglets 173 et 174 rejoignent `InteriorTabIds` ; aucun fait nouveau. Le fait tient la présence de la clé ; il ne tient pas le titre servi de ces deux onglets, qui, lui, ne la lit pas (§ 5).

## 4. Ce qui le prouve

### 4.1 Le banc

Le banc découpe le bloc de décision du thème et son aide, tels quels, les compile avec le compilateur du framework et les rejoue sur la table d'alias de production. 26 cas : 10 adresses de fiche, 6 vues de la page nue, 10 adresses qui ne sont pas une fiche. Chaque cas nomme son onglet actif (173, 174 ou 148) ; les deux derniers sont le même segment demandé sur un autre onglet (`/en/Actus/pk/1045` et `/en/Actus/pk/0`), qui doivent garder une canonique de leur propre et aucune langue équivalente. Chaque en-tête émis est comparé en entier à un modèle de trois lignes ; les adresses composées de l'onglet doivent être celles que le site sert (8 sur 8).

```
FICHE|cases=26|failures=0|served_urls=true|
FICHE-OLD|old_alternates=0|new_alternates=9|old_canonical_self=true
ACCENT|cases=9|failures=0
RESULT|OK
```

`FICHE-OLD` est le témoin : la règle d'avant, sur une fiche, rend 0 langue équivalente et sa propre adresse comme canonique — le défaut mesuré en § 1.2.

### 4.2 Quinze mutants du banc

Chaque mutant est une copie du thème avec une seule modification ; le banc doit la voir. Un mutant qui ne compile pas ne compte pas comme tué.

| Mutant | Ce qu'il casse | Prédicats du texte que le mutant brise | Fait xUnit qui rejoue ce mutant | Premier cas en échec | Cas en échec |
|---|---|---|---|---|---|
| `M01_cle_10_chiffres` | la clé de dix chiffres est prise pour une fiche | `TheKeyRuleIsThePagesOwnRule` | — | `refused_ten_digits` | 1 |
| `M02_alternates_sans_cle` | les alternates de la fiche visent l'onglet, sans la clé | `ADetailPageWithATranslatedAddressGetsItsAlternates` | — | `fiche_en` | 9 |
| `M03_xdefault_sans_cle` | le x-default de la fiche vise l'onglet, sans la clé | `ADetailPageWithATranslatedAddressGetsItsAlternates` | — | `fiche_en` | 9 |
| `M04_canonique_non_composee` | la fiche garde le chemin demandé comme canonique (minuscules, PK) | `ADetailPageWithATranslatedAddressGetsItsAlternates` | — | `fiche_trailing_slash` | 6 |
| `M05_porte_ouverte` | tout chemin derrière l'onglet est lu comme une fiche | `ADetailPageWithATranslatedAddressGetsItsAlternates` | — | `refused_leading_zero` | 5 |
| `M06_pk_sensible_casse` | /PK/1045 n'est plus reconnu (le site la sert pourtant) | `TheKeyRuleIsThePagesOwnRule` | — | `fiche_upper_pk` | 1 |
| `M07_prefixe_sensible_casse` | l'onglet en minuscules n'est plus reconnu | `ADetailPageWithATranslatedAddressGetsItsAlternates` | — | `fiche_lower_tab` | 1 |
| `M08_page_nue_sans_alternate` | la page nue perd ses alternates (le banc doit couvrir aussi ce chemin) | aucun (le banc seul le voit) | `WithTheBareViewSilencedTheBehaviouralBenchSeesIt` | `bare_en` | 3 |
| `M09_fiche_ne_repond_jamais` | la reconnaissance de la fiche est débranchée à l'appel | `ADetailPageWithATranslatedAddressGetsItsAlternates`, `TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly` | `WithTheRecognitionDisconnectedTheBehaviouralBenchSeesIt` | `fiche_en` | 11 |
| `M10_canonique_jamais_ecrite` | la canonique composée est calculée mais jamais écrite à la place de l'ordinaire (banc seul) | aucun (le banc seul le voit) | `WithTheComposedCanonicalNeverWrittenTheBehaviouralBenchSeesIt` | `fiche_trailing_slash` | 6 |
| `M11_racine_prise_pour_une_fiche` | la clé 0 (la racine, qui est la page nue) est prise pour une fiche : une seconde canonique sous /pk/0 | `ADetailPageWithATranslatedAddressGetsItsAlternates`, `TheRootKeyTakesTheBareViewsUrls` | — | `root_key_is_the_bare_page` | 2 |
| `M12_cle_telle_que_demandee` | la clé est écrite telle que demandée (/PK/1045), pas dans la forme composée | `ADetailPageWithATranslatedAddressGetsItsAlternates`, `TheRootKeyTakesTheBareViewsUrls` | — | `fiche_upper_pk` | 1 |
| `M13_porte_ouverte_a_tout_onglet` | la vue fiche est lue sur tout onglet : /en/Actus/pk/1045 recevrait une canonique composée et neuf balises de langue | `ADetailPageWithATranslatedAddressGetsItsAlternates`, `TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly` | `WithTheGateTakenOffTheTabsTheBehaviouralBenchSeesIt` | `other_tab_with_a_key` | 2 |
| `M14_vertus_hors_de_la_porte` | la porte oublie l'onglet des vertus : /Vertus/pk/1 n'a plus de balises de langue | `TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly` | — | `fiche_virtue` | 2 |
| `M15_mauvais_onglet` | la porte vise un autre onglet que celui des sophismes (tabid=173) | `TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly` | — | `fiche_en` | 9 |

Mesuré : `BILAN|15 mutants|tues=15|survivants=0|plantages=0`. L'instrument qui rejoue les seize prédicats du fichier de test sur la peau et sur chaque mutant donne : 13 mutants vus par les prédicats du texte, 2 vus par le banc seul (`M08_page_nue_sans_alternate`, `M10_canonique_jamais_ecrite`). Six faits xUnit jouent le banc sur un mutant et exigent le verdict exact ; les deux mutants que le texte ne voit pas sont parmi eux.

**Ce que la campagne prouve, un fait du dépôt ne le prouve pas.** 4 sur 15 mutants sont rejoués par un fait du dépôt (colonne « Fait xUnit qui rejoue ce mutant »). Les onze autres ne le sont : ils sont vus par les prédicats du texte — que douze faits contrôlent, chacun en mutant la peau et en exigeant que le prédicat visé rougisse — et ils sont tus par la campagne. Aucun fait du dépôt ne rejoue la mutation exacte de ces onze-là : c'est une limite à connaître, pas une preuve.

<details>
<summary>Les quinze mutations jouées (avant → après)</summary>

**`M01_cle_10_chiffres`**

```
[1-9][0-9]{0,8})
```

devient

```
[1-9][0-9]{0,9})
```

**`M02_alternates_sans_cle`**

```
.Append(urlByCulture[culture]).Append(fichePart)
```

devient

```
.Append(urlByCulture[culture])
```

**`M03_xdefault_sans_cle`**

```
.Append(defaultUrl).Append(fichePart)
```

devient

```
.Append(defaultUrl)
```

**`M04_canonique_non_composee`**

```
if (ficheView) { canonicalUrl = currentUrl + fichePart; }
```

devient

```
if (false) { canonicalUrl = currentUrl + fichePart; }
```

**`M05_porte_ouverte`**

```
return match.Success ? (match.Groups[1].Value == "0" ? "" : "/pk/" + match.Groups[1].Value) : null;
```

devient

```
return match.Success ? (match.Groups[1].Value == "0" ? "" : "/pk/" + match.Groups[1].Value) : "/pk/0";
```

**`M06_pk_sensible_casse`**

```
RegexOptions.IgnoreCase | System.Text.RegularExpressions.RegexOptions.Compiled
```

devient

```
RegexOptions.Compiled
```

**`M07_prefixe_sensible_casse`**

```
normalizedCurrentUrl, StringComparison.OrdinalIgnoreCase))\n    {\n      return null;
```

devient

```
normalizedCurrentUrl, StringComparison.Ordinal))\n    {\n      return null;
```

**`M08_page_nue_sans_alternate`**

```
if (bareView && emitted >= 2)
```

devient

```
if (false && emitted >= 2)
```

**`M09_fiche_ne_repond_jamais`**

```
var fichePart = IsEncyclopediaTab ? FichePart(normalizedRequestPath, normalizedCurrentUrl) : null;
```

devient

```
var fichePart = (string)null;
```

**`M10_canonique_jamais_ecrite`**

```
if (bareView || ficheView)
```

devient

```
if (bareView)
```

**`M11_racine_prise_pour_une_fiche`**

```
(match.Groups[1].Value == "0" ? "" : "/pk/" + match.Groups[1].Value)
```

devient

```
"/pk/" + match.Groups[1].Value
```

**`M12_cle_telle_que_demandee`**

```
(match.Groups[1].Value == "0" ? "" : "/pk/" + match.Groups[1].Value)
```

devient

```
(match.Groups[1].Value == "0" ? "" : match.Value)
```

**`M13_porte_ouverte_a_tout_onglet`**

```
var fichePart = IsEncyclopediaTab ? FichePart(normalizedRequestPath, normalizedCurrentUrl) : null;
```

devient

```
var fichePart = FichePart(normalizedRequestPath, normalizedCurrentUrl);
```

**`M14_vertus_hors_de_la_porte`**

```
return tab != null && (tab.TabID == FallaciesTabId || tab.TabID == VirtuesTabId);
```

devient

```
return tab != null && (tab.TabID == FallaciesTabId);
```

**`M15_mauvais_onglet`**

```
private const int FallaciesTabId = 173;
```

devient

```
private const int FallaciesTabId = 172;
```

</details>

### 4.3 Les tests xUnit

22 faits nouveaux dans `SkinHreflangContractTests` : 3 établissent la règle (la branche existe et porte la clé partout — canonique, langues, `x-default` —, la clé `0` a la part vide, la clé acceptée par l'émetteur est celle qu'accepte la page, `pk` s'appelle pareil des deux côtés, et la porte porte sur les deux onglets que le thème nomme) ; 12 sont des contrôles (chacun modifie le thème d'une façon et exige que le prédicat qui le vise devienne rouge) ; 1 joue le banc sur le thème réel ; 6 jouent le banc sur un mutant et exigent le verdict exact ; quatre d'entre eux affirment d'abord ce que le texte en dit (que le prédicat qui doit rester vert le reste, ou qu'il rougisse).

<details>
<summary>Les faits nouveaux, par rôle</summary>

**etablissent (3)** — `AFallacyOrVirtuePageGetsItsAlternatesInEveryLanguage`, `TheGatedTabsAreTheTabsTheThemeNamesInEveryLanguage`, `TheLongestKeyTheEmitterAcceptsIsTheLongestKeyThePageAccepts`.

**controles (12)** — `WithTheGateTakenOffOneTabTheGateCheckFails`, `WithAWiderKeyGateTheKeyRuleChecksFail`, `WithThePageBoundingTheKeyDifferentlyTheDerivationFails`, `WithACaseSensitiveKeyNameTheKeyRuleCheckFails`, `WithoutTheKeyOnTheAlternatesTheFicheCheckFails`, `WithoutTheKeyOnXDefaultTheFicheCheckFails`, `WithoutTheComposedCanonicalTheFicheCheckFails`, `WithoutTheFicheBranchTheFicheCheckFails`, `WithTheRecognitionDisconnectedTheFicheCheckFails`, `WithTheKeyRenamedOnEitherSideTheKeyNameCheckFails`, `WithEitherHalfOfTheAddressKeptInItsRequestCaseTheFicheCheckFails`, `WithTheRootKeyTakenForAnEntryTheRootKeyCheckFails`.

**banc sur la peau (1)** — `ThePagesGetTheirAlternatesOnTheFrameworkCompiler`.

**banc sur un mutant (6)** — `WithTheComposedCanonicalNeverWrittenTheBehaviouralBenchSeesIt`, `WithTheBareViewSilencedTheBehaviouralBenchSeesIt`, `WithTheGateOpenedBehindTheTabTheBehaviouralBenchSeesIt`, `WithTheRecognitionDisconnectedTheBehaviouralBenchSeesIt`, `WithTheGateTakenOffTheTabsTheBehaviouralBenchSeesIt`, `WithTheVirtuesTabOutOfTheGateTheBehaviouralBenchSeesIt`.

</details>

3 faits nouveaux dans `SkinResxMetaContractTests` : les sept cultures portent les deux clés avec le mot attendu (table copiée par programme, point de code par point de code) ; un autre mot, une clé absente ou une valeur vide rougissent ; une lettre perdue dans un mot arabe ou persan rougit.

Filtre `Skin` de la suite xUnit, sur le même poste : 71 faits sur la base d'avant le grain (`dedaf623`, mesuré ; aucun fichier `.cs` ne change entre cette base et `d9647bfc`, mesuré), 96 avec le grain (+25 = 22 + 3). Suite entière : 5 284 réussis, 0 en échec, 6 ignorés (5 290).

### 4.4 Les autres bancs

- `tools/test_2438-w289-pose-liste.py` : `153` tests, `OK (skipped=2)`.
- `tools/2585-theme-example-text-guard.py` : `OK: no 'change this in the theme-body.ascx' in the 12 served .ascx`.
- `tools/test_2585-theme-example-text-guard.py` : `Ran 14 tests`, OK.
- `tools/test_2586-w282-pose.py` : `BANC: 18/18 verifications OK | mutants tues 42/42`.
- `tools/test_2457-p23-70-fallacy-detail.py` : `OK : 9 regles textuelles, 23 mutants de texte, 15 mutants d'execution`.
- Les 14 cellules de la table C# contre les sept fichiers `.resx`, point de code par point de code : `CELLULES|14|toutes_egales=true`.

## 5. Ce qui n'est pas prouvé, et ce qui reste

**Pas servi.** Aucune page lue après une pose : ce que le site servira est **supposé**, d'après le banc et les tests.

**Le titre de l'onglet du navigateur ne devrait pas changer — dérivé du code et de onze pages servies, à confirmer après la pose.** La vue d'une fiche ou de la racine écrit le titre elle-même : `<nom de l'entrée> – Argumentum` (`DNNPlatform/Portals/1/2sxc/Argumentum/_FallacyDetail_Root.cshtml`, `Kit.Page.SetTitle(detail.Name + " – Argumentum", …)`), où `detail.Name` est le nom de l'entrée dans la langue de la page. Ni le nom de l'onglet, ni la clé `Menu.Tab<id>.Text` n'y entrent. Dans le thème, la clé est lue à quatre endroits : le fil d'Ariane (`controls/theme-body.ascx`), les deux gabarits du menu (`nav/main`, `nav/main-mobile`) et `controls/optimize-page-title.ascx` — ce dernier est le seul qui écrive un titre avec elle : « <fils d'Ariane> | <portail> », comme sur `/en/Actus` (« News | Argumentum »), et seulement si l'onglet n'a pas de titre propre.

Mesuré (lecture anonyme, 07:49Z, onze pages) :

| Adresse | Réponse | Titre servi | D'où vient le titre |
|---|---|---|---|
| `/en/Sophismes` | 200 | « Fallacy – Argumentum » | la vue : le nom de l'entrée racine |
| `/en/Sophismes/pk` | 200 | « Fallacy – Argumentum » | la vue : sans clé, la racine |
| `/en/Sophismes/pk/1045` | 200 | « Humor effect – Argumentum » | la vue : le nom de la fiche |
| `/en/Sophismes/pk/999999999`, `/en/Sophismes/pk/01`, `/zh/Sophismes/pk/999999999`, `/Sophismes/pk/999999999` | 404 | « Sophismes » | le nom de l'onglet, seul |
| `/en/Vertus/pk/999999999` | 404 | « Vertus » | le nom de l'onglet, seul |
| `/en/Sophismes/details/1045` | 200 | « Sophismes » | le nom de l'onglet, seul |
| `/en/Actus`, `/en/Actus/pk/1045` | 200 | « News \| Argumentum » | le contrôle du thème |

Sur les neuf pages lues des deux onglets de l'encyclopédie, la composition du contrôle du thème n'est donc jamais celle qui est servie. La page racine sert le nom de l'entrée racine, pas le nom de l'onglet — « Fallacy – Argumentum » sur `/en/Sophismes`, et de même seize fois sur seize sur les seize pages racine des deux onglets (§ 2.2) ; le nom de l'onglet, seul, vient des pages que la vue ne titre pas. Pourquoi celles-ci le servent : **supposé** — l'onglet porte un titre propre, et le contrôle s'efface alors. La pose ne touche ni la vue, ni ce qui écrit le nom de l'onglet en titre : le titre servi ne devrait pas bouger. La contre-revue proposait de passer ce « supposé » à « mesuré » : il reste **supposé**, aucune page n'ayant été lue après une pose. Ce qui est mesuré, c'est d'où vient le titre servi aujourd'hui.

**Les mots.** Aucun des sept n'a été relu par un locuteur natif (§ 2.2).

**Onze mutants sur quinze ne sont rejoués par aucun fait du dépôt** (§ 4.2) : la campagne les tue, la suite xUnit ne les rejoue pas. Un fait qui rejoue chacune des quinze mutations serait la suite ; il n'est pas écrit.

**La préproduction.** Les identifiants d'onglet y sont supposés les mêmes que sur le site servi : le nom de la préproduction ne se résout pas depuis ce poste (§ en tête).

**Ce que ce grain ne corrige pas** — mesuré (§ 1.3), signalé :

1. `/en/Sophismes?pk=1045` montre la fiche 1045, mais son chemin est celui de la page nue : le thème lui écrit les langues de la page nue et la canonique `/en/Sophismes`. Inchangé.
2. `/en/Sophismes/pk/1045/extra` montre la fiche 1045 et garde sa propre canonique, sans langue équivalente. Inchangé.
3. `/en/Sophismes/pk/%201045` (un espace devant la clé) montre la fiche 1045 ; le thème ne le reconnaît pas : sa propre canonique, 0 langue équivalente. Inchangé. La fiche que la page montre est **dérivée** du dossier qu'elle sert, pas lue dans son corps.
4. Une clé bien formée mais inconnue (`/pk/123456789`) répond 404 et reçoit quand même neuf langues équivalentes : l'émetteur ne sait pas si l'entrée existe.
5. `x-default` d'une fiche vise la fiche française de la même clé : cela suppose que chaque clé existe dans les huit langues. Vrai pour le corpus importé d'après sa fiche (A01-26) ; non vérifié clé par clé ici.
6. Les pages portent `NOINDEX, NOFOLLOW` : tant que c'est le cas, ces balises n'ont aucun effet sur les moteurs de recherche.
7. Sur les deux onglets, le titre des pages que la vue ne titre pas est le nom français de l'onglet — mesuré ci-dessus en anglais et en chinois ; les cinq autres langues n'ont pas été lues : « Sophismes » sur `/en/Sophismes/pk/999999999` (404), `/zh/Sophismes/pk/999999999` (404) et `/en/Sophismes/details/1045` (200) ; « Vertus » sur `/en/Vertus/pk/999999999` (404). Les clés posées ne changent rien à ces titres-là.

## 6. Pour la pose (web2)

**Fichiers à poser**, dans `DNNPlatform/Portals/_default/Skins/2shineBS5/` : les sept fichiers de langue de `App_LocalResources/` (`2shine.en-US`, `es-ES`, `pt-BR`, `ru-RU`, `ar-SA`, `fa-IR`, `zh-CN`, extension `.resx`) et `controls/theme-body.ascx`.

**Lectures anonymes à faire après la pose.** Attendu, **supposé** : les trois premières colonnes d'après le banc, la dernière d'après le code du thème et les clés posées :

| Adresse | Canonique attendue | `hreflang` attendus | Autre attendu |
|---|---|---|---|
| `/en/Sophismes/pk/1045` | `https://www.argumentum.games/en/Sophismes/pk/1045` | 9, tous finissant par `/pk/1045` | fil d'Ariane « Fallacies » ; titre « Humor effect – Argumentum », inchangé |
| `/en/Sophismes/PK/1045` | la même que ci-dessus | 9, tous finissant par `/pk/1045` | — |
| `/en/Sophismes/pk/0` | `https://www.argumentum.games/en/Sophismes` | 9, sans la clé | fil d'Ariane « Fallacies » |
| `/en/Sophismes/pk/0104` | la sienne | 0 | inchangé |
| `/en/Sophismes` | `https://www.argumentum.games/en/Sophismes` | 9 | canonique et langues inchangées ; fil d'Ariane « Fallacies » ; titre « Fallacy – Argumentum », inchangé |
| `/en/Actus/pk/1045` | la sienne | 0 | inchangé — la porte ne s'ouvre que sur les onglets 173 et 174 |
| `/en/Vertus/pk/1` | `https://www.argumentum.games/en/Vertus/pk/1` | 9, tous finissant par `/pk/1` | fil d'Ariane « Virtues » |
| `/Sophismes/pk/1045` | `https://www.argumentum.games/Sophismes/pk/1045` | 9, tous finissant par `/pk/1045` | fil d'Ariane « Sophismes », inchangé : pas de clé en français |

**Retour arrière :** remettre en place le `theme-body.ascx` et les sept fichiers de langue d'avant.

**Rappel pour la pose du thème :** le skin est compilé par le compilateur du framework quand le `web.config` servi ne porte pas de nœud `system.codedom` (#2398). Le banc prouve que le bloc reste du C# 5.

## 7. Leçons

- **Une « fiche » qui est la page nue.** J'avais écrit la règle en traitant `0` comme une clé de fiche. La mesure des deux adresses (`/en/Sophismes`, `/en/Sophismes/pk/0`) l'a montré avant la PR : la clé la plus petite d'un corpus est souvent sa racine.
- **Une règle sur un segment d'adresse se limite aux onglets qui le lisent.** Ma première version reconnaissait `/pk/<clé>` derrière n'importe quel onglet. `/en/Actus/pk/1045` — une adresse publique du site, indexée — aurait reçu une canonique composée et neuf langues équivalentes qui en feraient la jumelle de `/Actus` dans les huit langues. Le banc de l'époque était vert : aucun cas ne demandait la clé sur un autre onglet. Deux cas et trois mutants plus tard, la porte est fermée ailleurs, et le banc rejoue `/en/Actus/pk/1045` et `/en/Actus/pk/0`.
- **Un instrument qui contredit un fait vert est cassé, pas le fait.** Le lecteur des prédicats annonçait onze mutants « invisibles au texte » alors que des faits xUnit les voyaient. Cause : un quantificateur paresseux (`+?`) dans l'expression régulière du corps des prédicats, qui n'en retenait que le premier opérande. Corrigé, il en voit treize ; le tableau § 4.2 est écrit par lui.
- **Un mutant que la campagne tue et qu'aucun fait du dépôt ne rejoue.** `M08` (la page nue perd ses alternates) : la campagne le tuait, aucun fait xUnit ne le jouait. Un fait a été ajouté depuis — un mutant que rien ne rejoue est un mutant que rien ne tient. Il en reste onze sur quinze (§ 4.2) : la limite est la même, elle n'est pas comblée.
- **Un instrument lancé sans son objet rend 0.** `tableau-csharp.py --compare`, appelé sans le chemin du fichier `.cs`, a imprimé la table et rendu 0. Le verdict se lit dans ce que l'instrument imprime, jamais dans son seul code de sortie.
- **Le nom de l'unité avant le compte.** Un premier compte d'« articles » comptait des occurrences, sans tenir compte de la casse ; un autre, des mots entiers en minuscules. Deux nombres pour un même mot, tous deux justes, tous deux inutilisables sans leur règle.
- **Pas de « mot entier » en chinois.** Un seuil de mots entiers classe le chinois en usage faible (2), alors que le mot paraît 159 fois. Le critère retenu : au moins 5 lignes.
- **Un point de code recopié à la main n'est pas une mesure.** Un yeh persan (U+064A pour U+06CC) tapé dans une table de test ; vu par la comparaison point de code par point de code. Depuis, chaque cellule non latine vient d'un fichier lu par programme.
- **Deux instruments dans une même phrase.** Une phrase de la réserve sur le nom de la racine alignait quatre nombres : les deux premiers (38 et 159) venaient du compte par sous-chaîne (§ 2), les deux autres (4 et 3) du découpage en mots (§ 2.1). Les quatre étaient justes ; la phrase ne disait pas qu'elle changeait d'instrument en cours de route. Corrigé : la comparaison entre une forme et sa rivale se lit au § 2.1, un seul instrument pour les deux côtés.
- **Une réserve comptée sur deux langues au lieu de huit.** La réserve sur le nom de la racine ne comptait que l'arabe et le chinois, l'anglais à part — alors que la page racine française et celle des vertus en anglais, lues elles aussi, portaient déjà un nom différent de celui de leur fil d'Ariane. J'avais compté les deux cas où aucun des deux mots ne contient l'autre, et appelé cela « le nom diffère ». Les seize pages racine lues, la phrase est : aucun des seize noms servis n'est égal au nom du fil d'Ariane après la pose. Une réserve se compte sur tout le périmètre, avec sa règle d'égalité écrite, avant d'être rédigée.
- **Un « supposé » qui avait une ligne à citer.** Le titre de l'onglet du navigateur était donné pour « écrit par la vue », sans citer la ligne. Elle est citée (§ 5), et la lecture de onze pages a montré le cas que la phrase oubliait : les pages que la vue ne titre pas servent le nom français de l'onglet.
- **Un tableau dont les lignes ont plus de cellules que l'en-tête perd sa dernière colonne.** Le tableau de § 1.2 annonçait deux colonnes et en donnait trois : sur GitHub, la troisième — les balises `hreflang` mesurées, 9 puis 0 puis 0 — n'était pas rendue. Trouvé par un contrôle de forme qui compare, pour chaque tableau, le nombre de cellules de chaque ligne à celui de l'en-tête.
