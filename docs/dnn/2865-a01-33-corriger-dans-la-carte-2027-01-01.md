# Corriger une carte sur la page de sa fiche (#2865, A01-33)

**01/01/2027, ai-01.** Demande de l'owner, le 30/12/2026 puis le 01/01/2027 : « transformer notre gabarit readonly de carte en version éditable sur place », « proposer des corrections directement dans la carte ».

## Ce que fait la page

Sur la fiche d'un sophisme ou d'une vertu, un compte autorisé voit le bouton « Proposer une correction ». Il l'ouvre, et les trois textes de la carte (nom, description, exemple) se modifient là où ils sont. Il dit pourquoi, il envoie. La correction se lit sous la carte, dans « Versions proposées ».

La fiche, elle, ne change pas. Ce qui s'enregistre est une entité **neuve** : une version, rattachée à la fiche (ou à sa version élue, s'il y en a une), qui ne porte que les champs modifiés, la raison, la langue de la page et l'état « proposée ». C'est le modèle de [#2457](https://github.com/ArgumentumGames/Argumentum/issues/2457#issuecomment-8222411536).

| Fichier de l'application | Rôle |
|---|---|
| `AppCode/Encyclopedia/Proposal.cs` | la décision : quoi écrire, ou pourquoi refuser. Fonction pure, exécutée par le contrat |
| `api/ProposalController.cs` | les droits, la lecture des fiches, la création. Aucune modification, aucune suppression |
| `src/js/entry-propose.js` | la saisie dans la carte ; aucun texte affiché n'y est écrit, aucun HTML n'y est produit |
| `_FallacyDetail_Root.cshtml` | le bouton et le script, pour les seuls comptes autorisés |

**Un écart au plan de #2865.** Le premier pas prévu était le formulaire natif de 2sxc, ouvert sur une copie. Il donne à un contributeur **tous** les champs : la clé, l'état, le parent. Ici, le serveur fixe l'original, la langue et l'état ; l'envoi n'a même pas de champ pour eux. Le second pas, la saisie dans la carte, est donc fait d'emblée. Les briques restent celles de 2sxc : son contrôleur d'API, sa création d'entité, son appel depuis la page.

## Qui peut écrire

Deux sortes de comptes, pour deux raisons différentes :

- **les éditeurs du site**, c'est-à-dire tout compte à qui DNN donne déjà le droit de modifier le contenu (`MyUser.IsContentAdmin`). Ils peuvent déjà changer la fiche elle-même : leur ouvrir la correction ne leur donne rien de plus. Ce n'est pas une liste de comptes, c'est une permission ;
- **les comptes du rôle DNN « Contributeurs »** : c'est la décision de l'owner du 31/12, au départ les seuls comptes que nous créons nous-mêmes.

Le rôle **n'existe pas encore sur le site** ; le créer fait partie de #2582. D'ici là, seuls les éditeurs voient le bouton. Son nom est comparé lettre à lettre : écrit `contributeurs`, ou avec une espace de trop, il ne donnerait aucun droit et la page n'en dirait rien.

Les versions proposées sont montrées aux mêmes comptes. Elles deviendront publiques avec les votes (#2582) : avant eux, le visiteur verrait deux textes sans pouvoir rien en faire.

## Ce qui a été mesuré

Sur le vrai moteur du site, application d'essai, page réservée aux administrateurs, fiche 1045, le 01/01/2027 :

| Geste | Résultat |
|---|---|
| Correction envoyée depuis la page, dans chacune des 8 langues | 8 versions créées, chacune lue sous la carte **dans sa langue seule** |
| Les 2 690 entités présentes avant le premier envoi, relues après (empreinte de chaque enregistrement) | identiques, aucune disparue |
| La même comparaison après les sept autres langues | 2 691 identiques, aucune disparue |
| En anglais, où une version est élue | la nouvelle est rattachée à la version élue, comme prévu |
| Envoi sans changement, sans raison, ou deux fois le même | refusé, avec le motif dans la langue de la page |
| « Annuler » | le texte d'origine revient |
| Envoi par un visiteur sans compte, avec ou sans jeton | 401 |

Hors ligne, à chaque PR : `python -I tools/test_2457-p23-70-fallacy-detail.py`. Le contrat compile `Proposal.cs` et lui envoie des corrections fictives, bonnes et mauvaises ; chaque garde retirée le fait rougir.

## Ce qui attend

- **Les trois champs `Reason`, `State` et `Langue`** n'existent pas encore dans l'application du site : ils viennent avec A01-28, après #2837. Écrire dans un champ absent ne lève rien, la version se perdrait : tant qu'ils manquent, la page n'a **pas** de bouton et l'API refuse. Ce fichier peut donc être posé avant eux sans effet visible.
- **Le type `Virtue`** de l'application d'essai n'a pas ces champs non plus : la correction d'une vertu est éprouvée par le contrat, pas sur le site.
- **`_FallacyExplorer_Root.cshtml`** liste toutes les entités du type, versions comprises : à filtrer dans le même geste qu'A01-28, avant la première correction sur le vrai site.

## Ce qui n'a pas été vérifié

- Un compte connecté **sans** le rôle : le refus (403) est lu dans le code et sa règle est exécutée par le contrat, mais aucun compte de ce genre n'a été essayé.
- Un visiteur devant une page dont le type a les champs : la page d'essai lui est fermée. À regarder le jour de la pose d'A01-28.
- Un navigateur autre que Chromium, et un téléphone.
- Les dix nouveaux libellés par un lecteur natif, hors du français.
- L'enregistrement de l'auteur : 2sxc note le compte qui crée ; la page ne l'affiche pas encore.
