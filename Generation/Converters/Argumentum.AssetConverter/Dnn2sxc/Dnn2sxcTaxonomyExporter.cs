using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Xml.Serialization;

namespace Argumentum.AssetConverter.Dnn2sxc
{
    /// <summary>
    /// Réglages d'export d'une taxonomie vers le format 2sxc (#136 partie 1). Le CSV n'est pas lu
    /// ici : la taxonomie fournit ses rangées typées à <see cref="Dnn2sxcTaxonomyExporter.Export"/>,
    /// les expressions par culture interpolant l'entité sous <see cref="ContextKey"/>
    /// (ex. <c>{fallacy.TextFr}</c>, <c>{virtue.TitleFr}</c>).
    /// </summary>
    public class Dnn2sxcTaxonomyExportConfig
    {
        /// <summary>Chemin du CSV source (lu par la taxonomie, pas par le moteur).</summary>
        public string CsvPath { get; set; }

        /// <summary>Valeur de l'attribut <c>Type</c> des entités exportées (ex. <c>Fallacy</c>).</summary>
        public string EntityTypeName { get; set; }

        /// <summary>Nom de l'entité racine (la rangée CSV <c>path</c> = "0" la met à jour).</summary>
        public string RootName { get; set; }

        /// <summary>Clé d'interpolation des expressions (ex. <c>fallacy</c>, <c>virtue</c>).</summary>
        public string ContextKey { get; set; }

        /// <summary>
        /// XML d'import d'époque (2021), optionnel : préserve les Guid existants, la hiérarchie et
        /// le contenu des champs <b>dont le CSV est muet</b> (repli). Le CSV fait foi partout où
        /// il porte une valeur — traductions comprises, comme pour la culture maîtresse.
        /// Vide ou absent ⇒ bootstrap de racine depuis la rangée CSV "0".
        /// </summary>
        public string ImportPath { get; set; }

        public string ExportPath { get; set; }

        /// <summary>
        /// Cultures exportées — la <b>première</b> est la culture <i>maîtresse</i> (porte la
        /// hiérarchie ; les autres attachent leurs traductions par Guid partagé).
        /// </summary>
        public List<Dnn2sxcCultureConfig> Cultures { get; set; } = new List<Dnn2sxcCultureConfig>();

        /// <summary>
        /// Nom de l'élément XML qui porte la clé de jointure vers la rangée CSV (#2581, P24-121) :
        /// <c>Pk</c> pour Fallacy et Virtue, <c>ScenarioGuid</c> pour Scenario. Vide ⇒ aucune clé
        /// n'est écrite (Rules garde son export inchangé).
        /// </summary>
        public string KeyFieldName { get; set; }

        /// <summary>
        /// Expression interpolée qui rend la clé (ex. <c>{fallacy.PK}</c>, <c>{virtue.Pk}</c>).
        /// Vide avec <see cref="KeyFieldName"/> ⇒ pas de clé. Une clé vide ou le marqueur de vide
        /// 2sxc n'écrit aucun élément — toute clé héritée du fichier d'import est effacée en tête :
        /// le compte des clés la verra comme une clé manquante.
        /// </summary>
        public string KeyExpression { get; set; }

        /// <summary>
        /// Les éléments que la taxonomie exporte, nommés comme les ATTRIBUTS que son type déclare
        /// (#2581, P24-191). L'importeur parcourt les attributs <b>du type</b> et cherche chacun
        /// dans le bloc : un élément d'un autre nom n'est jamais lu, ni erreur ni ligne de journal
        /// (<c>docs/dnn/136-p23-60-import-plan.md</c>). Vide ⇒ le dialecte historique
        /// (<c>Name</c>/<c>Description</c>/<c>Example</c>), inchangé.
        /// </summary>
        public List<string> FieldNames { get; set; } = new List<string>();

        /// <summary>
        /// L'élément qui porte le nom de la racine — la racine n'a pas de rangée au CSV, son nom
        /// vient de la configuration. Doit figurer parmi <see cref="FieldNames"/> (sinon le nom
        ///ROOT part dans un élément que le type ne déclare pas : perdu sans un mot).
        /// </summary>
        public string RootFieldName { get; set; }

        /// <summary>
        /// Champs relationnels (type <c>Entity</c> du site) : la valeur écrite est le GUID de
        /// l'entité visée, pas un texte. La cible est l'entité du chemin dont le nombre de
        /// segments vaut <see cref="Dnn2sxcRelationConfig.PathDepth"/> ; la relation n'est écrite
        /// que si ce chemin est un préfixe <b>strictement plus court</b> que celui de la rangée
        /// (une catégorie ne se désigne pas elle-même, un groupe n'a pas de sous-catégorie).
        /// </summary>
        public List<Dnn2sxcRelationConfig> Relations { get; set; } = new List<Dnn2sxcRelationConfig>();

        /// <summary>
        /// La culture qui porte la hiérarchie et les valeurs <b>non textuelles</b> — la langue
        /// maîtresse du site (P24-204). L'importeur 2sxc refuse un fichier qui porte une relation
        /// dans plusieurs langues (« An item with the same key has already been added », mesuré par
        /// ai-01 sur l'application d'essai, #136 c.8221825075) ; il n'en accepte qu'une seule.
        /// Vide ⇒ la culture maîtresse du moteur (<see cref="Cultures"/>[0]).
        /// </summary>
        public string RelationCulture { get; set; }

        /// <summary>
        /// Expression de la colonne « carte » (P24-204) : la fiche est-elle au jeu ? Vide ⇒ aucun
        /// élément <c>Card</c> n'est écrit (taxonomies sans carte : vertus, scénarios, règles).
        /// </summary>
        public string CardExpression { get; set; }

        /// <summary>
        /// Vrai ⇒ le bloc porte l'élément <c>Order</c> : le rang de la fiche parmi ses frères
        /// (P24-204). Faux par défaut — l'élément n'est écrit que si le TYPE du site déclare
        /// l'attribut : un élément que le type ne déclare pas n'est jamais lu à l'import (silence),
        /// et le contrat « l'export parle le vocabulaire du type » s'y oppose (#2581, P24-191).
        /// </summary>
        public bool WriteOrder { get; set; }
    }

    /// <summary>
    /// Une relation d'export (#2581, P24-191) : l'élément qui la porte et la profondeur de chemin
    /// de la cible. <c>Category</c> de profondeur 1 vise la catégorie (chemin « 3 »),
    /// <c>Subcategory</c> de profondeur 2 vise le groupe (chemin « 3.2 »).
    /// </summary>
    public class Dnn2sxcRelationConfig
    {
        /// <summary>Nom de l'élément (le nom de l'attribut du type).</summary>
        public string ElementName { get; set; }

        /// <summary>Nombre de segments du chemin visé (1 = la catégorie, 2 = le groupe).</summary>
        public int PathDepth { get; set; }

        /// <summary>
        /// Vrai ⇒ une rangée située AU MÊME niveau que la relation pointe la racine de l'arbre
        /// (chemin « 0 ») au lieu de ne pointer rien : la catégorie de niveau 1 se rattache
        /// ainsi à la racine, comme le faisait <c>Parent</c> dans le dialecte historique.
        /// </summary>
        public bool FallbackToRoot { get; set; }
    }

    /// <summary>
    /// Moteur d'export 2sxc partagé par les taxonomies (#136 partie 1). Corps historique de
    /// <c>Dnn2sxcConfig.Apply</c> (Fallacies, PR #2047), généralisé : chaque taxonomie fournit ses
    /// rangées (chemin hiérarchique + entité interpolable), ses expressions par culture et ses
    /// chemins — le comportement est inchangé pour Fallacies (la régénération doit rester
    /// byte-identique à l'export committé, gardé par test).
    /// </summary>
    /// <remarks>
    /// <para><b>Guid</b> : les Guid du fixture d'import sont préservés (continuité base live) ; les
    /// chemins nouveaux reçoivent un Guid déterministe dérivé du chemin — deux régénérations
    /// produisent le même export, et un ré-import 2sxc met à jour au lieu de dupliquer.</para>
    /// <para><b>Troncature</b> : export via <see cref="File.Create(string)"/> (tronquant). L'ancien
    /// <c>File.OpenWrite</c> a laissé l'export 2023 committé corrompu (octets résiduels du fichier
    /// précédent après <c>&lt;/SexyContentData&gt;</c>).</para>
    /// <para><b>Racine</b> : sans fixture, la racine est créée (puis mise à jour par la rangée CSV
    /// "0" comme toute rangée) — l'ancien code faisait NRE sur <c>root.Guid</c>.</para>
    /// </remarks>
    public static class Dnn2sxcTaxonomyExporter
    {
        public static void Export(Dnn2sxcTaxonomyExportConfig config, IEnumerable<(string Path, object Entity)> rows)
        {
            // La propriété qui porte la clé de jointure est résolue une seule fois, en tête : un
            // KeyFieldName fautif échoue ici, avant tout travail, et non au premier bloc écrit.
            var keyProperty = KeyProperty(config);

            // Le vocabulaire déclaré par la taxonomie (nom d'élément → propriété de Entity) est
            // résolu de même, en tête : un nom d'élément fautif échoue avant tout travail.
            // Une table vide = le dialecte historique (Name/Description/Example).
            var fieldProperties = FieldProperties(config);
            var relationProperties = RelationProperties(config);
            var nonTextProperties = NonTextValueProperties(config);
            var rootFieldName = RootField(config);

            var sexyContentSeralizer = new XmlSerializer(typeof(SexyContentData), new[] { typeof(Entity) });
            SexyContentData sexyContentData;
            if (!string.IsNullOrEmpty(config.ImportPath) && File.Exists(config.ImportPath))
            {
                using (var tr = File.OpenText(config.ImportPath))
                {
                    sexyContentData = (SexyContentData)sexyContentSeralizer.Deserialize(tr);
                }
            }
            else
            {
                // Bootstrap sans fixture (#136 partie 1) : une taxonomie sans XML d'import 2021 part
                // d'un export vide — la racine est créée depuis la rangée CSV "0".
                sexyContentData = new SexyContentData { Entity = new List<Entity>() };
            }

            // Clés héritées du fichier d'import (un export antérieur repris comme ImportPath en
            // porte) : effacées avant toute écriture. L'export ne porte que les clés que le CSV de
            // CETTE exécution porte. Sans cet effacement, un bloc dont la rangée CSV n'a plus de clé
            // gardait la sienne — WriteKey n'écrit rien sur une clé vide — et un bloc d'import sans
            // rangée CSV gardait de même la sienne : deux clés que plus aucune rangée ne portait,
            // lues comme présentes par le compte des clés (signal po-2023 du 17/12, reproduit).
            ClearKeys(sexyContentData, keyProperty);

            var masterCulture = config.Cultures[0].Culture;
            var translationCultures = config.Cultures.Skip(1).ToList();
            // La culture qui porte la hiérarchie et les valeurs NON textuelles (P24-204) : la langue
            // maîtresse du SITE, qui n'est pas celle du moteur. L'importeur 2sxc refuse un fichier
            // qui porte une relation dans plusieurs langues (« An item with the same key has already
            // been added ») ; il n'en accepte qu'une seule (ai-01, #136 c.8221825075).
            var relationCulture = ResolveRelationCulture(config, masterCulture);

            var rowsList = rows.ToList();
            var entitiesByGuid = new Dictionary<string, (Entity entity, string path)>(rowsList.Count);
            var entitiesByPath = new Dictionary<string, (Entity main, IList<Entity> children)>(rowsList.Count);
            var translationsByCulture = new Dictionary<string, Dictionary<Entity, Entity>>(
                config.Cultures.Select(c => new KeyValuePair<string, Dictionary<Entity, Entity>>(c.Culture, new Dictionary<Entity, Entity>())));

            string entityTypeName = config.EntityTypeName;

            //Load existing 2sxc data

            // Traductions créées par le bootstrap (pas par le fixture) : la boucle CSV les met à
            // jour complètement, champ vide compris. Les traductions héritées du fixture suivent la
            // même règle (« le CSV fait foi ») mais gardent leur valeur sur un champ dont le CSV est
            // muet — c'est la seule différence entre les deux familles.
            var syntheticTranslations = new HashSet<Entity>();

            // Racine créée par le bootstrap (pas de fixture) : son identifiant, lui, suit la clé du
            // CSV dès qu'une rangée la porte (P24-204) — les Guid hérités de 2021 sont conservés.
            var bootstrapEntities = new HashSet<Entity>();

            Entity root = null;
            int familyCounter = 0;
            foreach (var existingEntity in sexyContentData.Entity.Where(e => e.Type == entityTypeName))
            {
                string localPath;
                if (existingEntity.Language == masterCulture)
                {
                    if (string.IsNullOrEmpty(existingEntity.Parent))
                    {
                        root = existingEntity;
                        localPath = "0";
                    }
                    else
                    {
                        var parent = entitiesByGuid[existingEntity.Parent];
                        var children = entitiesByPath[parent.path].children;
                        if (existingEntity.Parent == root.Guid)
                        {
                            familyCounter++;
                            localPath = familyCounter.ToString(CultureInfo.InvariantCulture);
                        }
                        else
                        {
                            localPath = $"{parent.path}.{children.Count + 1}";
                        }
                        children.Add(existingEntity);
                    }

                    entitiesByPath[localPath] = (existingEntity, new List<Entity>());
                    entitiesByGuid[existingEntity.Guid] = (existingEntity, localPath);

                }
                else if (translationsByCulture.TryGetValue(existingEntity.Language, out var translationsOfCulture)
                    && entitiesByGuid.TryGetValue(existingEntity.Guid, out var translated))
                {
                    translationsOfCulture[translated.entity] = existingEntity;
                }
            }

            if (root == null)
            {
                // Bootstrap de racine : nécessaire dès qu'une taxonomie n'a pas de fixture 2021
                // (Virtues/Scenarii/Rules) — l'ancien code faisait NRE sur root.Guid à cette absence.
                root = new Entity
                {
                    Guid = DeterministicGuid(entityTypeName, "0").ToString(),
                    Language = masterCulture,
                    Type = entityTypeName,
                };
                // Le nom de la racine part dans l'élément que le TYPE déclare : `Name` pour le
                // dialecte historique, `Title` pour le type `Scenario` de 2021 (#2581, P24-191).
                // Un nom dans un élément que le type ne déclare pas serait perdu sans un mot.
                FieldProperty(rootFieldName).SetValue(root, config.RootName);
                bootstrapEntities.Add(root);
                entitiesByPath["0"] = (root, new List<Entity>());
                entitiesByGuid[root.Guid] = (root, "0");
                sexyContentData.Entity.Add(root);

                // La racine existe dans TOUTES les cultures, comme toute entité — sinon une
                // taxonomie sans rangée CSV "0" (Scenarii) exporte sa racine uniquement en
                // culture maîtresse et chaque culture traduite manque une entité (mesuré : 196
                // vs 195). Si le CSV porte une rangée "0", la boucle ci-dessous la met à jour
                // (traductions synthétiques : mise à jour complète, contrairement au fixture).
                foreach (var culture in translationCultures)
                {
                    var translatedRoot = new Entity
                    {
                        Guid = root.Guid,
                        Language = culture.Culture,
                        Type = entityTypeName,
                    };
                    FieldProperty(rootFieldName).SetValue(translatedRoot, config.RootName);
                    translationsByCulture[culture.Culture][root] = translatedRoot;
                    syntheticTranslations.Add(translatedRoot);
                    sexyContentData.Entity.Add(translatedRoot);
                }
            }

            //Add/update with csv taxonomy

            foreach (var row in rowsList)
            {

                var localPath = row.Path;

                // La clé de jointure, lue une fois par rangée, est la même dans les huit cultures :
                // une proposition qui lit le bloc d'une langue trouve la rangée CSV sans repli (#2581).
                // Elle est aussi l'IDENTITÉ de la fiche (P24-204) : un nœud déplacé garde son Guid.
                var rowKey = keyProperty == null ? string.Empty : KeyOf(config, row.Entity);

                (Entity main, IList<Entity> children) node;
                if (!entitiesByPath.TryGetValue(localPath, out node))
                {
                    node = (new Entity(), new List<Entity>());
                    // Guid déterministe : l'export committé doit être reproductible d'une regen à l'autre.
                    node.main.Guid = EntityGuid(entityTypeName, rowKey, localPath);
                    entitiesByPath[localPath] = node;
                    entitiesByGuid[node.main.Guid] = (node.main, localPath);
                    sexyContentData.Entity.Add(node.main);
                }
                else if (bootstrapEntities.Contains(node.main) && !string.IsNullOrEmpty(rowKey))
                {
                    // Nœud né du bootstrap (pas de fixture) : la clé du CSV fait désormais foi de son
                    // identifiant. Les Guid hérités de 2021 sont, eux, conservés (P24-204).
                    var previousGuid = node.main.Guid;
                    node.main.Guid = EntityGuid(entityTypeName, rowKey, localPath);
                    if (!string.Equals(previousGuid, node.main.Guid, StringComparison.Ordinal))
                    {
                        entitiesByGuid.Remove(previousGuid);
                        entitiesByGuid[node.main.Guid] = (node.main, localPath);
                        // Les traductions du nœud portent l'ANCIEN identifiant : sans ce report,
                        // l'entité se dédouble en deux (mesuré : 224 entités pour 223 fiches de
                        // Vertus, la racine dans un GUID et ses sept traductions dans un autre).
                        foreach (var translationsOfCulture in translationsByCulture.Values)
                        {
                            if (translationsOfCulture.TryGetValue(node.main, out var translated))
                            {
                                translated.Guid = node.main.Guid;
                            }
                        }
                    }
                }

                // Le vocabulaire de l'export : les trois éléments historiques (Name/Description/
                // Example) ou les champs que le TYPE déclare (#2581, P24-191). Dans les deux cas,
                // la culture maîtresse réécrit le bloc entièrement.
                if (fieldProperties.Count > 0)
                {
                    WriteDeclared(node.main, config, config.Cultures[0], row.Entity, fieldProperties, complete: true);
                }
                else
                {
                    node.main.Name = Evaluate(config.ContextKey, config.Cultures[0].TitleExpression, row.Entity);
                    node.main.Description = Evaluate(config.ContextKey, config.Cultures[0].DescriptionExpression, row.Entity);
                    node.main.Example = Evaluate(config.ContextKey, config.Cultures[0].ExampleExpression, row.Entity);
                }

                node.main.Type = entityTypeName;

                node.main.Language = masterCulture;

                WriteKey(node.main, keyProperty, rowKey);

                if (fieldProperties.Count == 0)
                {
                    // La hiérarchie par `Parent` : le dialecte historique, où le type déclare
                    // `Parent`. Une taxonomie au vocabulaire déclaré s'en passe — son type
                    // déclare `Category` et `Subcategory`, et `Parent` y serait perdu sans un mot.
                    var lastDotIndex = localPath.LastIndexOf('.');
                    int familyNb;
                    if (lastDotIndex > -1)
                    {
                        var parentPath = localPath.Substring(0, lastDotIndex);
                        var parentNode = entitiesByPath[parentPath];
                        node.main.Parent = parentNode.main.Guid;
                    }
                    else
                    {
                        familyNb = int.Parse(localPath);
                        if (familyNb > 0)
                        {
                            node.main.Parent = root.Guid;
                        }
                    }
                }

                // Relations (type Entity du site) : le GUID de l'entité visée — la catégorie pour
                // la profondeur 1, le groupe pour la profondeur 2 (#2581, P24-191). La cible doit
                // exister dans l'export : une relation vers un Guid absent casse l'arbre à
                // l'import, sans un mot.
                WriteRelations(node.main, localPath, entitiesByPath, config.Relations, relationProperties);

                // Valeurs non textuelles (P24-204) : le rang parmi les frères et l'appartenance au
                // jeu, calculés une fois par rangée. Comme la hiérarchie, elles sont posées sur le
                // bloc maître et recopiées sur chaque traduction ; la passe finale ne les garde
                // que dans la culture des relations — un seul mécanisme, à un seul endroit.
                WriteNonTextValues(node.main, config, row.Entity, localPath);

                foreach (var culture in translationCultures)
                {
                    var translationsOfCulture = translationsByCulture[culture.Culture];
                    if (!translationsOfCulture.TryGetValue(node.main, out var translated))
                    {
                        translated = new Entity();

                        translationsOfCulture[node.main] = translated;
                        sexyContentData.Entity.Add(translated);

                        translated.Language = culture.Culture;
                        translated.Guid = node.main.Guid;
                        translated.Parent = node.main.Parent;
                        translated.Type = entityTypeName;
                        if (fieldProperties.Count > 0)
                        {
                            WriteDeclared(translated, config, culture, row.Entity, fieldProperties, complete: true);
                        }
                        else
                        {
                            translated.Name = Evaluate(config.ContextKey, culture.TitleExpression, row.Entity);
                            translated.Description = Evaluate(config.ContextKey, culture.DescriptionExpression, row.Entity);
                            translated.Example = Evaluate(config.ContextKey, culture.ExampleExpression, row.Entity);
                        }
                    }
                    else if (syntheticTranslations.Contains(translated))
                    {
                        // Traduction synthétique du bootstrap : le CSV fait foi — mise à jour
                        // complète (la racine de Virtues reçoit ainsi « Argument valable »).
                        if (fieldProperties.Count > 0)
                        {
                            WriteDeclared(translated, config, culture, row.Entity, fieldProperties, complete: true);
                        }
                        else
                        {
                            translated.Name = Evaluate(config.ContextKey, culture.TitleExpression, row.Entity);
                            translated.Description = Evaluate(config.ContextKey, culture.DescriptionExpression, row.Entity);
                            translated.Example = Evaluate(config.ContextKey, culture.ExampleExpression, row.Entity);
                        }
                    }
                    else
                    {
                        // Le CSV fait foi partout où il porte une valeur — traductions comprises : la
                        // culture maîtresse est déjà réécrite rangée par rangée, et une traduction
                        // figée sur le fixture 2021 servait un texte que le corpus ne portait plus
                        // (mesuré : PK 2 « Argument bâclé », description 2021 ≠ desc_fr du CSV).
                        // Le fixture ne subsiste qu'en REPLI pour les champs dont le CSV est muet —
                        // sans ce repli, une traduction qu'il porte seul serait effacée. Un repli
                        // n'est jamais le marqueur de vide 2sxc (« [] ») : il s'afficherait tel quel.
                        if (fieldProperties.Count > 0)
                        {
                            WriteDeclared(translated, config, culture, row.Entity, fieldProperties, complete: false);
                        }
                        else
                        {
                            translated.Name = PreferCsv(Evaluate(config.ContextKey, culture.TitleExpression, row.Entity), translated.Name);
                            translated.Description = PreferCsv(Evaluate(config.ContextKey, culture.DescriptionExpression, row.Entity), translated.Description);
                            translated.Example = PreferCsv(Evaluate(config.ContextKey, culture.ExampleExpression, row.Entity), translated.Example);
                        }
                    }

                    WriteKey(translated, keyProperty, rowKey);

                    // La hiérarchie du CSV fait foi sur toute traduction : un `Parent` hérité du
                    // fixture 2021 peut désigner un chemin qui n'est plus le sien. La passe finale
                    // ne garde ces valeurs que dans la culture des relations (P24-204).
                    translated.Parent = node.main.Parent;
                    WriteRelations(translated, localPath, entitiesByPath, config.Relations, relationProperties);
                    translated.Order = node.main.Order;
                    translated.Card = node.main.Card;
                }

            }


            //Le marqueur de vide vaut absence sur TOUS les champs texte, pas seulement les trois que la
            //boucle CSV réécrit. Card/Difficulty/Date viennent du fixture 2021 verbatim — aucune rangée
            //CSV ne les alimente, donc PreferCsv ne les voyait jamais (mesuré 29/10 : 17 « [] » sur
            //6 entités Fallacies, 3 champs ; un littéral s'affiche tel quel sur le site).
            StripEmptyMarkers(sexyContentData);

            // P24-204 : une relation ou une valeur non textuelle ne vit que dans le bloc de la culture
            // des relations. La purge vient APRÈS le marqueur de vide : un « [] » devenu chaîne vide
            // sur une relation doit sortir ABSENT, pas vide — la chaîne vide, l'importeur la refuse.
            KeepNonTextValuesInTheRelationCultureOnly(sexyContentData, relationCulture, nonTextProperties);

            //Serialize to xml — File.Create TRUNCATE : l'ancien File.OpenWrite ne tronquait pas,
            //et l'export 2023 committé en porte la corruption (octets résiduels après </SexyContentData>).
            using (var stream = File.Create(config.ExportPath))
            {
                sexyContentSeralizer.Serialize(stream, sexyContentData);
            }

        }

        private static string Evaluate(string contextKey, string expression, object entity)
        {
            return expression.Interpolate(new Dictionary<string, object>() { { contextKey, entity } });
        }

        /// <summary>
        /// La propriété texte de <see cref="Entity"/> qui porte la clé de jointure configurée
        /// (#2581, P24-121), ou null quand la taxonomie n'en déclare pas (champ ou expression
        /// absent). Résolue en tête d'export : un <c>KeyFieldName</c> fautif échoue avant tout travail.
        /// </summary>
        private static PropertyInfo KeyProperty(Dnn2sxcTaxonomyExportConfig config)
        {
            if (string.IsNullOrEmpty(config.KeyFieldName) || string.IsNullOrEmpty(config.KeyExpression))
            {
                return null;
            }

            var property = typeof(Entity).GetProperty(config.KeyFieldName, BindingFlags.Public | BindingFlags.Instance);
            if (property == null || property.PropertyType != typeof(string)
                || !property.CanWrite || property.GetIndexParameters().Length != 0)
            {
                throw new InvalidOperationException(
                    $"Dnn2sxc : KeyFieldName « {config.KeyFieldName} » ne nomme aucune propriété texte de Entity");
            }

            return property;
        }

        /// <summary>
        /// La propriété texte de <see cref="Entity"/> qui porte un élément du vocabulaire déclaré
        /// (#2581, P24-191). Un nom qui ne nomme aucune propriété inscriptible est refusé : le
        /// sérialiseur n'écrirait rien, ou porterait un élément que le type ne déclare pas.
        /// </summary>
        private static PropertyInfo FieldProperty(string elementName)
        {
            var property = typeof(Entity).GetProperty(elementName, BindingFlags.Public | BindingFlags.Instance);
            if (property == null || property.PropertyType != typeof(string)
                || !property.CanWrite || property.GetIndexParameters().Length != 0)
            {
                throw new InvalidOperationException(
                    $"Dnn2sxc : l'élément « {elementName} » ne nomme aucune propriété texte de Entity");
            }

            return property;
        }

        /// <summary>
        /// Les propriétés qui portent le vocabulaire déclaré par la taxonomie (nom d'élément →
        /// propriété). Résolu en tête d'export : un nom d'élément fautif échoue avant tout travail.
        /// </summary>
        private static Dictionary<string, PropertyInfo> FieldProperties(Dnn2sxcTaxonomyExportConfig config)
        {
            var properties = new Dictionary<string, PropertyInfo>(StringComparer.Ordinal);
            foreach (var name in config.FieldNames ?? new List<string>())
            {
                properties[name] = FieldProperty(name);
            }

            return properties;
        }

        /// <summary>
        /// Les propriétés qui portent les relations déclarées par la taxonomie (nom d'élément →
        /// propriété), résolues comme les champs.
        /// </summary>
        private static Dictionary<string, PropertyInfo> RelationProperties(Dnn2sxcTaxonomyExportConfig config)
        {
            var properties = new Dictionary<string, PropertyInfo>(StringComparer.Ordinal);
            foreach (var relation in config.Relations ?? new List<Dnn2sxcRelationConfig>())
            {
                properties[relation.ElementName] = FieldProperty(relation.ElementName);
            }

            return properties;
        }

        /// <summary>
        /// L'élément qui porte le nom de la racine : <c>Name</c> pour le dialecte historique, le
        /// champ titre du vocabulaire déclaré (<c>Title</c>) pour le type <c>Scenario</c> de 2021.
        /// Un nom hors du vocabulaire déclaré est refusé — la racine porterait son nom dans un
        /// élément que le type ne déclare pas : perdu sans un mot à l'import.
        /// </summary>
        private static string RootField(Dnn2sxcTaxonomyExportConfig config)
        {
            if (config.FieldNames == null || config.FieldNames.Count == 0)
            {
                return nameof(Entity.Name);
            }

            var name = string.IsNullOrEmpty(config.RootFieldName) ? "Title" : config.RootFieldName;
            if (!config.FieldNames.Contains(name))
            {
                throw new InvalidOperationException(
                    $"Dnn2sxc : l'élément racine « {name} » n'est pas parmi les champs déclarés "
                    + $"({string.Join(", ", config.FieldNames)})");
            }

            return name;
        }

        /// <summary>
        /// La culture qui porte la hiérarchie et les valeurs non textuelles (P24-204). Vide ⇒ la
        /// culture maîtresse du moteur. Une culture absente de l'export est refusée en tête : la
        /// hiérarchie disparaîtrait du fichier, et l'import 2sxc construirait un arbre sans elle —
        /// le refus vaut mieux qu'un arbre muet.
        /// </summary>
        private static string ResolveRelationCulture(Dnn2sxcTaxonomyExportConfig config, string masterCulture)
        {
            var culture = string.IsNullOrWhiteSpace(config.RelationCulture) ? masterCulture : config.RelationCulture;
            if (!config.Cultures.Any(c => string.Equals(c.Culture, culture, StringComparison.OrdinalIgnoreCase)))
            {
                throw new InvalidOperationException(
                    $"Dnn2sxc : la culture des relations « {culture} » n'est pas parmi les cultures exportées "
                    + $"({string.Join(", ", config.Cultures.Select(c => c.Culture))})");
            }

            return culture;
        }

        /// <summary>
        /// L'identifiant d'une fiche (P24-204) : il vient de la CLÉ de la rangée CSV, pas de son
        /// chemin — un nœud déplacé dans l'arbre garde ainsi son identifiant, et un ré-import 2sxc
        /// le met à jour au lieu de le dupliquer. La clé est déjà un GUID (scénarios) ⇒ il est pris
        /// tel quel ; sinon il est dérivé de façon déterministe de la clé elle-même. Un nœud sans
        /// rangée au CSV (racine et groupes synthétisés) garde la règle d'avant : le chemin.
        /// </summary>
        private static string EntityGuid(string entityTypeName, string rowKey, string localPath)
        {
            if (!string.IsNullOrEmpty(rowKey))
            {
                if (rowKey.Contains("-") && Guid.TryParse(rowKey, out var parsed))
                {
                    return parsed.ToString();
                }

                return DeterministicGuid(entityTypeName, "key|" + rowKey).ToString();
            }

            return DeterministicGuid(entityTypeName, localPath).ToString();
        }

        /// <summary>
        /// Les valeurs NON textuelles d'un bloc (P24-204) : le rang parmi les frères et l'appartenance
        /// au jeu. Posées sur le bloc maître de la rangée, recopiées sur ses traductions ; la passe
        /// finale (<see cref="KeepNonTextValuesInTheRelationCultureOnly"/>) ne les garde que dans la
        /// culture des relations — ailleurs, l'élément est absent.
        /// </summary>
        private static void WriteNonTextValues(Entity target, Dnn2sxcTaxonomyExportConfig config,
            object rowEntity, string localPath)
        {
            target.Order = config.WriteOrder ? RankAmongSiblings(localPath) : null;
            target.Card = CardValue(config, rowEntity);
        }

        /// <summary>
        /// Le rang d'un nœud parmi ses frères : le dernier segment de son chemin CSV (la numérotation
        /// du corpus). La racine n'a pas de frère ⇒ aucun rang.
        /// </summary>
        private static string RankAmongSiblings(string localPath)
        {
            if (string.IsNullOrEmpty(localPath))
            {
                return null;
            }

            var lastDot = localPath.LastIndexOf('.');
            var segment = lastDot > -1 ? localPath.Substring(lastDot + 1) : localPath;
            if (segment == RootPath)
            {
                return null;
            }

            return int.TryParse(segment, NumberStyles.Integer, CultureInfo.InvariantCulture, out var rank)
                ? rank.ToString(CultureInfo.InvariantCulture)
                : segment;
        }

        /// <summary>
        /// La fiche est-elle au jeu ? La colonne « carte » du CSV le dit : non vide ⇒ la fiche est au
        /// jeu (P24-204). Le type du site attend un booléen — « True » / « False », comme le dialecte
        /// 2sxc l'écrivait en 2021.
        /// </summary>
        private static string CardValue(Dnn2sxcTaxonomyExportConfig config, object rowEntity)
        {
            if (string.IsNullOrWhiteSpace(config.CardExpression))
            {
                return null;
            }

            var value = Evaluate(config.ContextKey, config.CardExpression, rowEntity);
            return string.IsNullOrWhiteSpace(value) ? "False" : "True";
        }

        /// <summary>
        /// Les propriétés de <see cref="Entity"/> qui portent une RELATION (type <c>Entity</c> du
        /// site) ou une valeur NON textuelle (P24-204) : <c>Parent</c> (dialecte historique), les
        /// relations que la taxonomie déclare, <c>Card</c> et <c>Order</c>. Dérivé de la config,
        /// comme les champs : une relation ajoutée entre dans la règle sans qu'on y pense.
        /// </summary>
        private static List<PropertyInfo> NonTextValueProperties(Dnn2sxcTaxonomyExportConfig config)
        {
            var names = new List<string> { nameof(Entity.Parent), nameof(Entity.Card), nameof(Entity.Order) };
            foreach (var relation in config.Relations ?? new List<Dnn2sxcRelationConfig>())
            {
                names.Add(relation.ElementName);
            }

            return names
                .Distinct(StringComparer.Ordinal)
                .Select(FieldProperty)
                .ToList();
        }

        /// <summary>
        /// La passe finale (P24-204) : une relation ou une valeur non textuelle ne vit que dans le
        /// bloc de la culture des relations. La boucle CSV la pose sur tous les blocs, comme elle
        /// l'a toujours fait ; ici, elle est retirée de tout <b>autre</b> bloc — y compris un bloc
        /// hérité du fixture 2021 qu'aucune rangée CSV n'a revisité. Dans le bloc de la culture des
        /// relations, une valeur vide (chaîne vide, marqueur « [] ») vaut absence elle aussi :
        /// l'importeur 2sxc accepte l'élément absent (ou « [] »), il refuse la chaîne vide — mesuré
        /// sur <c>Parent</c> par dichotomie (ai-01, #136 c.8221825075). Les champs TEXTE ne sont pas
        /// touchés : leur élément vide n'est pas la cause mesurée, et un élément absent n'écrirait
        /// plus rien en base.
        /// </summary>
        private static void KeepNonTextValuesInTheRelationCultureOnly(SexyContentData data, string relationCulture,
            IEnumerable<PropertyInfo> nonTextProperties)
        {
            var properties = nonTextProperties.ToList();
            foreach (var entity in data.Entity)
            {
                var isRelationBlock = string.Equals(entity.Language, relationCulture, StringComparison.OrdinalIgnoreCase);
                foreach (var property in properties)
                {
                    var value = (string)property.GetValue(entity);
                    if (!isRelationBlock || string.IsNullOrEmpty(value) || value == EmptyMarker)
                    {
                        property.SetValue(entity, null);
                    }
                }
            }
        }

        /// <summary>
        /// Écrit le vocabulaire déclaré sur un bloc : chaque champ prend la valeur de son
        /// expression pour la culture. <paramref name="complete"/> = le CSV fait foi entièrement
        /// (bloc maîtresse, traduction synthétique) ; sinon le bloc garde la valeur en place pour
        /// un champ dont le CSV est muet (repli du fixture).
        /// </summary>
        private static void WriteDeclared(Entity target, Dnn2sxcTaxonomyExportConfig config,
            Dnn2sxcCultureConfig culture, object rowEntity,
            IDictionary<string, PropertyInfo> fieldProperties, bool complete)
        {
            var expressions = culture.FieldExpressions ?? new Dictionary<string, string>();
            foreach (var name in config.FieldNames)
            {
                var expression = expressions.TryGetValue(name, out var found) ? found : string.Empty;
                var value = string.IsNullOrEmpty(expression)
                    ? string.Empty
                    : Evaluate(config.ContextKey, expression, rowEntity);
                var property = fieldProperties[name];
                var current = (string)property.GetValue(target);
                property.SetValue(target, complete ? value : PreferCsv(value, current));
            }
        }

        /// <summary>
        /// Écrit les relations (type <c>Entity</c> du site) d'un bloc : la valeur est le GUID de
        /// l'entité visée. La cible est l'entité du chemin dont le nombre de segments vaut la
        /// profondeur de la relation ; elle n'est écrite que si ce chemin est un préfixe
        /// <b>strictement plus court</b> que celui de la rangée — une catégorie ne se désigne pas
        /// elle-même, un groupe n'a pas de sous-catégorie. Une rangée du même niveau que la
        /// relation pointe la <b>racine</b> quand la relation le demande
        /// (<see cref="Dnn2sxcRelationConfig.FallbackToRoot"/>) : la catégorie de niveau 1 se
        /// rattache alors à la racine, comme le faisait <c>Parent</c> dans le dialecte historique.
        /// Une cible absente de l'export est une erreur, pas un silence : la relation pointerait un
        /// Guid que le fichier ne porte pas.
        /// </summary>
        private static void WriteRelations(Entity target, string rowPath,
            IDictionary<string, (Entity main, IList<Entity> children)> entitiesByPath,
            IList<Dnn2sxcRelationConfig> relations,
            IDictionary<string, PropertyInfo> relationProperties)
        {
            if (relations == null || relations.Count == 0)
            {
                return;
            }

            var segments = (rowPath ?? string.Empty).Split('.');
            foreach (var relation in relations)
            {
                if (relation.PathDepth < 1)
                {
                    continue;
                }

                string targetPath;
                if (segments.Length > relation.PathDepth)
                {
                    targetPath = string.Join(".", segments.Take(relation.PathDepth));
                }
                else if (segments.Length == relation.PathDepth
                    && relation.FallbackToRoot
                    && !string.Equals(rowPath, RootPath, StringComparison.Ordinal))
                {
                    targetPath = RootPath;
                }
                else
                {
                    continue;
                }

                if (!entitiesByPath.TryGetValue(targetPath, out var node))
                {
                    throw new InvalidOperationException(
                        $"Dnn2sxc : la relation « {relation.ElementName} » de « {rowPath} » vise "
                        + $"« {targetPath} », absente de l'export");
                }

                relationProperties[relation.ElementName].SetValue(target, node.main.Guid);
            }
        }

        /// <summary>
        /// La clé de jointure d'une rangée. Pour une clé vide (ou le marqueur de vide 2sxc), la
        /// valeur est vide et aucun élément n'est écrit — la clé héritée de l'import, s'il y en
        /// avait une, a été effacée en tête (<see cref="ClearKeys"/>) : le compte des clés le verra
        /// comme une clé manquante. Choix assumé — l'export n'a pas de canal de journal et ne signale pas
        /// la clé qu'il omet ; `tools/136-p23-60-counts.py pk` la compte sur le fichier produit.
        /// La valeur du CSV est écrite telle quelle, sans espace retiré : un lecteur qui en
        /// retirerait lirait une clé que le CSV ne porte pas.
        /// </summary>
        private static string KeyOf(Dnn2sxcTaxonomyExportConfig config, object rowEntity)
        {
            var key = Evaluate(config.ContextKey, config.KeyExpression, rowEntity);
            return string.IsNullOrEmpty(key) || key == EmptyMarker ? string.Empty : key;
        }

        /// <summary>Écrit la clé de la rangée sur un bloc, quand la taxonomie en déclare une.</summary>
        private static void WriteKey(Entity entity, PropertyInfo keyProperty, string key)
        {
            if (keyProperty != null && !string.IsNullOrEmpty(key))
            {
                keyProperty.SetValue(entity, key);
            }
        }

        /// <summary>
        /// Remet à nul la clé de jointure de tous les blocs chargés — le sérialiseur n'émet aucun
        /// élément nul. Seule la boucle CSV en réécrit, rangée par rangée : un bloc qu'elle ne
        /// visite pas, ou dont la rangée n'a pas de clé, sort sans clé. Rien n'est touché quand la
        /// taxonomie ne déclare pas de clé.
        /// </summary>
        private static void ClearKeys(SexyContentData data, PropertyInfo keyProperty)
        {
            if (keyProperty == null)
            {
                return;
            }

            foreach (var entity in data.Entity)
            {
                keyProperty.SetValue(entity, null);
            }
        }

        /// <summary>
        /// Marqueur de valeur vide du dialecte 2sxc : le fixture 2021 sérialise un champ texte sans
        /// valeur en <c>[]</c> (liste vide). Ce n'est pas du contenu — exporté tel quel il s'affiche
        /// littéralement sur le site (mesuré : deux <c>Example</c> fr-FR du fixture).
        /// </summary>
        private const string EmptyMarker = "[]";

        /// <summary>
        /// Le chemin de la racine de l'arbre (« 0 ») — la convention du moteur : le bootstrap
        /// l'enregistre sous ce chemin, et la fixture 2021 le relit ainsi (#136 partie 1).
        /// </summary>
        private const string RootPath = "0";

        /// <summary>
        /// Le CSV fait foi dès qu'il porte une valeur ; sinon la valeur en place (fixture) est
        /// conservée, sauf si c'est le marqueur de vide — qui vaut absence, donc chaîne vide.
        /// </summary>
        private static string PreferCsv(string fromCsv, string current)
        {
            if (!string.IsNullOrEmpty(fromCsv))
            {
                return fromCsv;
            }
            return current == EmptyMarker ? string.Empty : current;
        }

        /// <summary>
        /// Champs d'identité de l'entité : un « [] » y serait une incohérence de structure, pas un
        /// contenu vide — on n'y touche pas. Les autres membres <c>string</c> sont du texte et suivent
        /// la règle du marqueur, y compris ceux qu'aucune expression CSV n'alimente.
        /// </summary>
        private static readonly string[] IdentityMembers =
        {
            nameof(Entity.Guid), nameof(Entity.Language), nameof(Entity.Parent), nameof(Entity.Type),
            nameof(Entity.Pk), nameof(Entity.ScenarioGuid)
        };

        /// <summary>
        /// Applique <see cref="EmptyMarker"/> à <b>tous</b> les champs texte avant sérialisation.
        /// La liste des champs est <b>dérivée</b> de <see cref="Entity"/> par réflexion : un champ
        /// ajouté plus tard entre dans la règle sans qu'on y pense, seul un membre à déclarer comme
        /// identité échappe (cf. <see cref="IdentityMembers"/>).
        /// </summary>
        private static void StripEmptyMarkers(SexyContentData data)
        {
            var textProperties = typeof(Entity)
                .GetProperties(BindingFlags.Public | BindingFlags.Instance)
                .Where(p => p.PropertyType == typeof(string) && !IdentityMembers.Contains(p.Name, StringComparer.Ordinal))
                .ToList();

            foreach (var entity in data.Entity)
            {
                foreach (var property in textProperties)
                {
                    if ((string)property.GetValue(entity) == EmptyMarker)
                    {
                        property.SetValue(entity, string.Empty);
                    }
                }
            }
        }

        /// <summary>
        /// Guid stable dérivé du chemin (MD5 de <c>Dnn2sxc|&lt;type&gt;|&lt;chemin&gt;</c>) — pas de la
        /// cryptographie, une identité : deux régénérations assignent le même Guid au même chemin, et
        /// un ré-import 2sxc met à jour au lieu de dupliquer.
        /// </summary>
        private static Guid DeterministicGuid(string entityTypeName, string localPath)
        {
            using (var md5 = System.Security.Cryptography.MD5.Create())
            {
                var hash = md5.ComputeHash(System.Text.Encoding.UTF8.GetBytes($"Dnn2sxc|{entityTypeName}|{localPath}"));
                return new Guid(hash);
            }
        }
    }
}
