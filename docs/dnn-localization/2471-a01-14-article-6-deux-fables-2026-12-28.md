# #2471 — A01-14 : la nouvelle image de l'article 6 et sa légende, dans les 8 langues

**Date** : 2026-12-28 · **Grain** : A01-14 (ai-01) · **Issue** : [#2471](https://github.com/ArgumentumGames/Argumentum/issues/2471) · **Contre-revue** : demandée à po-2024, traductions comprises
**Objet** : porter au registre `docs/dnn-localization/eav-content.csv` l'image que l'owner a choisie le 28/12 pour l'article 6, « La dette d'irréversibilité du discours », et la légende qui va avec.
**Ce que ce grain ne fait pas** : aucune écriture en base, aucune pose. La pose se fait sur un feu vert nommé, à part.

## 1. Pourquoi

L'article s'ouvrait sur trois carrés d'une simulation (`6d-une-blessure-deux-suites.png`). L'owner a jugé le 27/12 que cette image n'était pas la bonne, puis a choisi le 28/12 « l'image des 2 Fables » : `6e-deux-fables-un-loup.png`, déposée par #2772. Elle montre les deux fables que l'article prend comme spécimens : « Le Loup et l'Agneau », où le piège se referme, et « Le Loup et le Chien », où il est déjoué.

## 2. Ce qui change — 9 cellules, une seule entité (`8EC968E1…`)

| Champ | Langues | Cellules | Changement |
|---|---|---:|---|
| `Image` | fr (valeur commune aux 8 langues) | 1 | l'adresse de l'image, au commit de fusion de #2772 (`6cbbc57d`) |
| `Content` | les 8 | 8 | le premier paragraphe, celui de la légende ; rien d'autre |

Le fichier `docs/publication/articles/6-ict-strate-discours.fr.md` reçoit la même image et la même légende.

**La légende ne renvoie plus au carnet ICT-05b de CoursIA** : elle le citait comme source de l'ancienne image, et l'article ne s'appuie pas sur lui.

## 3. Les huit légendes

Les noms des deux fables sont, dans chaque langue, ceux que le corps de l'article emploie déjà (contrôlé cellule par cellule avant l'écriture).

| | Légende |
|---|---|
| `fr` | Deux fables, un même loup. À gauche, « Le Loup et l’Agneau » : quoi que l’agneau réponde, le piège se referme. À droite, « Le Loup et le Chien » : le loup voit la marque du collier, et le piège est déjoué. Gravures d’après Grandville pour les Fables de La Fontaine ; les cadres, les couleurs et les cadenas sont ajoutés. |
| `en` | Two fables, one wolf. On the left, “The Wolf and the Lamb”: whatever the lamb answers, the trap closes. On the right, “The Wolf and the Dog”: the wolf sees the mark left by the collar, and the trap is foiled. Engravings after Grandville for La Fontaine’s Fables; the frames, colors, and padlocks were added. |
| `ru` | Две басни, один и тот же волк. Слева — «Волк и Ягнёнок»: что бы ни ответил ягнёнок, ловушка захлопывается. Справа — «Волк и Собака»: волк замечает след от ошейника, и ловушка не срабатывает. Гравюры по рисункам Гранвиля к «Басням» Лафонтена; рамки, цвета и замки добавлены. |
| `pt` | Duas fábulas, um mesmo lobo. À esquerda, “O Lobo e o Cordeiro”: responda o cordeiro o que responder, a armadilha se fecha. À direita, “O Lobo e o Cão”: o lobo vê a marca da coleira, e a armadilha falha. Gravuras a partir de desenhos de Grandville para as Fábulas de La Fontaine; as molduras, as cores e os cadeados foram acrescentados. |
| `es` | Dos fábulas, un mismo lobo. A la izquierda, «El lobo y el cordero»: responda lo que responda el cordero, la trampa se cierra. A la derecha, «El lobo y el perro»: el lobo ve la marca del collar y la trampa fracasa. Grabados a partir de dibujos de Grandville para las Fábulas de La Fontaine; los marcos, los colores y los candados son añadidos. |
| `ar` | خرافتان وذئب واحد. على اليسار، «الذئب والحمل»: أيًّا كان جواب الحمل، يُطبق عليه الفخ. وعلى اليمين، «الذئب والكلب»: يرى الذئب أثر الطوق، فيفشل الفخ. رسوم محفورة نقلًا عن غرانفيل لخرافات لافونتين؛ أما الإطارات والألوان والأقفال فمضافة. |
| `fa` | دو حکایت، یک گرگ. در سمت چپ، «گرگ و بره»: بره هر پاسخی بدهد، تله بسته می‌شود. در سمت راست، «گرگ و سگ»: گرگ جای قلاده را می‌بیند و تله خنثی می‌شود. گراورها بر پایهٔ طرح‌های گرانویل برای حکایت‌های لافونتن ساخته شده‌اند؛ قاب‌ها، رنگ‌ها و قفل‌ها افزوده شده‌اند. |
| `zh` | 两则寓言，同一只狼。左图为《狼与小羊》：无论小羊怎么回答，陷阱都会合上。右图为《狼与狗》：狼看见了项圈留下的痕迹，陷阱落空。版画依据格朗维尔（Grandville）为拉封丹《寓言》所作的插图；边框、颜色和挂锁为后加。 |

**Écart déclaré** : ces sept traductions ont été écrites en séance, pas par la chaîne payante de #2182. Aucun locuteur natif ne les a relues.

## 4. Le registre, avant et après (mesuré)

| | Avant | Après |
|---|---|---|
| Octets | 1 241 215 | 1 240 003 |
| sha256 | `f3d02185b37b2480e9d1826d133b1d908a78a623458377cbbda8c54e040865b3` | `a85cf65a9e9aa2e0030bd48eb04390ae2a01aa61d0274d28b7346b969ef29cce` |
| Rangées | 685 et l'en-tête | inchangé |

La relecture suivie d'une réécriture redonne le fichier d'avant octet pour octet ; la comparaison cellule à cellule rend 9 écarts, tous dans l'entité `8EC968E1…`.

## 5. Les épingles

`tools/2495-six-pages-fr-check.py` était **rouge avant le ré-épinglage, avec trois défauts** : les empreintes `fr` de `Content` et de `Image`, et le digest des autres langues. Les trois sont ré-épinglées ; `DIGEST_FR_KEPT` ne bouge pas. Aucun autre outil du dépôt ne porte ces empreintes (`git grep`).

## 6. Vérifier

```
python -I tools/2495-six-pages-fr-check.py
python -I tools/2495-six-pages-fr-check.py --self-test
python -I tools/test_458-derive-run-registry.py
python -I tools/test_2471-p24-188-noms-jeux.py
python -I tools/2173-article-numbers.py --self-test
python -I tools/test_docs-index-contract.py
git diff --stat origin/master...HEAD
```

## 7. Pour la pose

9 cellules, toutes dans une entité déjà en production. À regarder sur la page servie :

1. la nouvelle image, dans l'article et dans la liste des actualités (adresse neuve : pas de copie ancienne en cache) ;
2. la légende arabe et la légende persane, de droite à gauche ; en chinois, le nom « Grandville » entre parenthèses.
