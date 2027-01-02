# Les definitions de types 2sxc du site collaboratif

Ce dossier porte les **definitions des types de contenu** que le site collaboratif
(`DNNPlatform/`) doit connaitre : `Fallacy`, `Virtue`, `Scenario`, `Comment`,
`FieldReport` et `Vote`. Une definition par fichier, au format JSON natif de 2sxc.

Il est voisin de `Entity.cs`, la classe que l'export ecrit : les deux decrivent la meme
chose, l'une du cote du site, l'autre du cote du depot.

## Le format

Chaque fichier est le **conteneur a un type** que 2sxc ecrit et relit :

```json
{ "_": { "V": 1 },
  "ContentType": { "Id": "…", "Name": "…", "Scope": "Default", "Description": "…",
                   "Attributes": [ … ], "Metadata": [], "Entities": [] } }
```

Ce conteneur n'est pas une invention de ce dossier : c'est celui des douze fichiers
suivis sous `DNNPlatform/DesktopModules/ToSIC_SexyContent/App_Data/system/contenttypes/`,
et c'est celui que l'install 2sxc 22 du poste relit encore dans
`DNNPlatform/DesktopModules/ToSIC.Sxc/App_Data/system/contenttypes/`. Le conteneur en
bundle (`{"_": {"V": 1}, "Bundles": [ … ]}`), que 2sxc 22 livre, est accepte aussi :
la garde le verifie.

Chaque champ (`Attribute`) porte :

| Clef | Ce qu'elle dit |
|---|---|
| `Name` | le nom du champ -- un nom de classe, **sans espace** |
| `Type` | `String`, `Number`, `Boolean`, `DateTime`, `Entity`, `Hyperlink`, `Empty`, `Custom` |
| `InputType` | le **mode de saisie** : `string-default`, `string-dropdown`, `number-dropdown`, `entity-default`, `entity-content-blocks`, `boolean-default`, `datetime-default`… |
| `IsTitle` | le champ titre du type -- **un seul** par type |
| `Metadata` | les metadonnees du champ : `@All` (qui porte le mode de saisie une seconde fois), `@Entity` (la cible et le nombre de valeurs), `@string-dropdown` (la liste des valeurs), `@string-default` (le nombre de lignes de saisie, `Number.RowCount`) |

L'`Id` du type est l'identifiant **du type deja pose sur le site** : l'import de 2sxc
**ajoute** et ne remplace jamais un type, donc un `Id` different creerait un second
type du meme nom, a cote de celui qui porte le corpus (mesure d'ai-01 du 01/01).
`Fallacy`, `Virtue` et `Scenario` portent le GUID du site ; `Vote`, `FieldReport` et
`Comment` portent le nom lisible.

Un champ **sans mode de saisie** s'affiche dans l'administration avec un mode
« inconnu » : c'est ce que l'administration montrait des 14 champs cres par SQL dans
l'app 60. La definition le porte donc toujours.

## Les deux controles

| Controle | Ce qu'il refuse |
|---|---|
| `tools/2813-p24-205-types-modele.py` | un champ sans mode de saisie ou avec un mode que 2sxc ne connait pas ; un nom de type ou de champ qui n'est pas un nom de classe ; un type sans un seul champ titre ; un type dont la liste de champs ne correspond plus a `Entity.cs` ; une clause du grain absente (les trois champs de version, `Original` a une seule valeur et vise son propre type, `Vote.Version`, les cles de `FieldReport`) ; un identifiant de type de fiche different de celui du site ; un champ de texte long (`Description`, `Example`, `Context`, `Issue`, `Suggestion`) reduit a une seule ligne de saisie ; **la cible d'une relation** (dix-huit relations sont epinglees) ; **une cible posee sur un champ qui n'en a pas** (`InnerContent`, `Vote.Version`) ; **un champ sans cible devenu du texte** (sans cible ne veut pas dire sans relation : `InnerContent` et `Vote.Version` restent de type `Entity`) ; **le champ titre de chaque type** ; **l'identifiant lisible** de `Comment`, `FieldReport` et `Vote` |
| `tools/test_2813-p24-205-types-modele.py` | la suite de l'outil precedent : elle prend l'outil par la ligne de commande, joue des documents qui DOIVENT etre refuses, et joue une batterie de mutants (chacun neutralise une garde ; le document temoin doit alors etre accepte) ; les comptes se lisent dans la fiche du grain |

Les modes de saisie connus ne sont pas recopies a la main : la garde les tire des bundles
systeme de l'install 2sxc, dans le depot
(`DNNPlatform/DesktopModules/ToSic.Sxc/App_Data/system/bundles/` et
`DNNPlatform/DesktopModules/ToSIC_SexyContent/App_Data/system/bundles/`).

En local :

```bash
python -I -X utf8 tools/2813-p24-205-types-modele.py            # le verdict
python -I -X utf8 tools/2813-p24-205-types-modele.py --selftest  # l'auto-test
python -I -X utf8 tools/test_2813-p24-205-types-modele.py       # la suite
```

Le job de CI est `p2813-p24-205-types-modele` (`.github/workflows/python-tools-tests.yml`).

## Ce que ce dossier n'etablit pas

- Que l'install 2sxc 22 **importe** ces fichiers tels quels : l'import a ete joue
  le 01/01 par ai-01, dans l'application d'essai (2sxc 22.1). Ce qu'il mesure :
  l'import **ajoute** et ne retire rien — un champ retire du fichier **reste**, une
  liste de valeurs ne change pas, un champ ajoute est cree ; un meme nom avec un
  autre `Id` cree un **second type du meme nom**, a cote du premier, sans un mot.
  L'import de *ces* six fichiers n'est pas rejoue ici : c'est A01-28.
- Que le site **ecrit** dans ces types : les ecritures passent par l'application, pas
  par ce dossier.
- Que les valeurs des listes (`State`, `Langue`, `Provenance`, `TargetKind`) sont celles
  que le site emploie : elles sont posees ici, a partir des decisions du 30/12 et des
  8 cultures du jeu.

La fiche du grain est `docs/dnn/2813-p24-205-types-modele-2027-01-01.md` : elle dit
champ par champ d'ou vient chaque champ. Sa suite, `docs/dnn/2813-p24-219-cibles-titres-identifiants-2027-01-02.md`,
dit d'ou viennent les cibles, les champs titre et les identifiants lisibles.
