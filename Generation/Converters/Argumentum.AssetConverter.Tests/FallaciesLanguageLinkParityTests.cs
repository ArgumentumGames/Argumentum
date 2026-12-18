using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
    /// <summary>
    /// Organe de couverture des liens Fallacies (#458 grain langlinks, 2026-10-16, GO ai-01
    /// c.6213886301) — pendant de <see cref="VirtuesLanguageLinkParityTests"/> pour le corpus
    /// sophismes. Le grain a rempli <b>23 cellules</b> du deck (colonne <c>carte</c>) en
    /// ru/pt/es/ar/fa/zh depuis les langlinks des articles <c>link_en</c> déjà curatés.
    /// </summary>
    /// <remarks>
    /// <para><b>Leçon d'instrument (fondatrice du grain)</b> : la mesure du 16/10 matin lisait
    /// « 1-4 dérivables par langue » parce que l'API <c>langlinks</c> coupe à <b>500 liens par
    /// requête</b> et que la sonde ne suivait pas <c>llcontinue</c> — les langlinks au-delà du
    /// seuil disparaissaissent en silence (témoin : pk 973 « Moving the goalposts », zh présent
    /// en direct, absent du batch tronqué). Corrigée, la mesure rend le vrai lot. Toute sonde
    /// langlinks qui n'affiche pas avoir épuisé <c>continue</c> est réputée muette.</para>
    /// <para><b>Conventions mesurées</b> : le corpus fallacies encode ses URLs en
    /// percent-encoding (<c>Fal%C3%A1cia</c>, apostrophe <c>%27</c>, parenthèses <c>%28/%29</c>,
    /// espaces en underscores) — les fills suivent la convention dominante de LEUR colonne,
    /// mesurée avant écriture (202/202 pct en ar, 169/169 en fa, 193/194 en zh à la mesure).
    /// Les planchers ci-dessous portent la colonne ENTIÈRE (1408 rangées) ; les fills du grain
    /// ne touchaient que le deck (175), le hors-deck reste à couvrir.</para>
    /// <para><b>Déclaré au PR</b> : pk 758 <c>es:Non sequitur</c> est une page FINE (325 o) —
    /// langlink mécanique de la source, vivant (200), même référent ; conservé et signalé.</para>
    /// </remarks>
    public class FallaciesLanguageLinkParityTests
    {
        private const string FallaciesCsvName = "Argumentum Fallacies - Taxonomy.csv";

        /// <summary>Rangées du corpus au grain (mesuré 2026-10-16) — un plancher sur un CSV amputé serait vacue.</summary>
        private const int NodeCount = 1408;

        /// <summary>Grain langlinks du 2026-10-16 : mesuré avant le grain 202/169/194 (ar/fa/zh),
        /// 162/181/190 (ru/pt/es) ; après les 23 fills du deck : valeurs ci-dessous.</summary>
        private const int RuLinkFloor = 164;
        private const int PtLinkFloor = 184;
        private const int EsLinkFloor = 197;
        private const int ArLinkFloor = 204;
        private const int FaLinkFloor = 172;
        private const int ZhLinkFloor = 200;

        /// <summary>Total des cellules <c>link_*</c> non vides sur les 8 colonnes (mesuré 2026-12-16 : 3 180).
        /// Épingle de #2616 : un ajout ou un retrait légitime d'une cellule de lien re-pince cette valeur ; un écart
        /// qu'aucun grain n'annonce est une vidange ou un rollback partiel.</summary>
        private const int NonEmptyLinkCellTotal = 3180;

        private static string FallaciesCsv => Path.Combine(
            TestRepoRoot.Find(), "Cards", "Fallacies", FallaciesCsvName);

        [Fact]
        public void NonEmptyLinkCoveragePerLanguage_MeetsMeasuredFloors()
        {
            var csv = new HarvestCardIdsCsv(FallaciesCsv);
            var pks = csv.LoadColumn("PK");
            pks.Count.Should().Be(NodeCount,
                because: "le corpus Fallacies porte 1408 rangées au grain langlinks (mesuré 2026-10-16) ; " +
                         "un compte moindre ampute silencieusement les planchers ci-dessous");

            foreach (var (column, floor, pre) in new[]
            {
                ("link_ru", RuLinkFloor, 162), ("link_pt", PtLinkFloor, 181), ("link_es", EsLinkFloor, 190),
                ("link_ar", ArLinkFloor, 202), ("link_fa", FaLinkFloor, 169), ("link_zh", ZhLinkFloor, 194),
            })
            {
                var filled = csv.LoadColumn(column).Count(v => v.Length > 0);
                filled.Should().BeGreaterThanOrEqualTo(floor,
                    because: $"états mesurés : {pre} avant le grain langlinks du 2026-10-16, {floor} après — " +
                             $"lu : {filled}. Une perte ne peut venir que d'une vidange ou d'un rollback partiel");
            }
        }

        [Fact]
        public void PinnedCells_CarryTheirSourcedUrl()
        {
            var csv = new HarvestCardIdsCsv(FallaciesCsv);
            var pks = csv.LoadColumn("PK").ToList();

            string Cell(string pk, string column) => csv.LoadColumn(column)[pks.IndexOf(pk)];

            // Échantillon exact du grain (URL percent-encodées, convention du corpus fallacies).
            // pk 358 porte les SIX langues du GO — le cas multi-langue le plus large ;
            // pk 973 zh est le TÉMOIN de la troncature llcontinue (absent du batch du 16/10 matin).
            var pinnedUrls = new[]
            {
                ("358", "link_ru", "https://ru.wikipedia.org/wiki/%D0%A4%D1%80%D0%B5%D0%B9%D0%BC_%28%D1%81%D0%BE%D1%86%D0%B8%D0%B0%D0%BB%D1%8C%D0%BD%D1%8B%D0%B5_%D0%BD%D0%B0%D1%83%D0%BA%D0%B8%29"),
                ("358", "link_pt", "https://pt.wikipedia.org/wiki/Enquadramento_noticioso"),
                ("358", "link_es", "https://es.wikipedia.org/wiki/Encuadre_%28ciencias_sociales%29"),
                ("358", "link_ar", "https://ar.wikipedia.org/wiki/%D8%AA%D8%A3%D8%B7%D9%8A%D8%B1"),
                ("358", "link_zh", "https://zh.wikipedia.org/wiki/%E6%A1%86%E6%9E%B6_%28%E7%A4%BE%E6%9C%83%E7%A7%91%E5%AD%B8%29"),
                ("973", "link_zh", "https://zh.wikipedia.org/wiki/%E6%8C%AA%E5%8B%95%E9%96%80%E6%9F%B1"),
                ("1024", "link_es", "https://es.wikipedia.org/wiki/%C3%8Ddolos_de_la_tribu"),
                ("1174", "link_es", "https://es.wikipedia.org/wiki/%C3%8Ddolos_de_la_caverna"),
                ("614", "link_pt", "https://pt.wikipedia.org/wiki/Dicto_simpliciter"),
                ("614", "link_zh", "https://zh.wikipedia.org/wiki/%E7%B1%A0%E7%B5%B1%E6%8E%A8%E8%AB%96"),
                ("839", "link_zh", "https://zh.wikipedia.org/wiki/%E7%B1%BB%E6%8E%A8%E8%AE%BA%E8%AF%81"),
                ("1357", "link_ru", "https://ru.wikipedia.org/wiki/%D0%98%D1%81%D0%BA%D1%83%D1%81%D1%81%D1%82%D0%B2%D0%BE_%D0%BF%D0%BE%D0%B1%D0%B5%D0%B6%D0%B4%D0%B0%D1%82%D1%8C_%D0%B2_%D1%81%D0%BF%D0%BE%D1%80%D0%B0%D1%85"),
                ("1357", "link_es", "https://es.wikipedia.org/wiki/Dial%C3%A9ctica_er%C3%ADstica_o_el_arte_de_tener_raz%C3%B3n%2C_expuesta_en_38_estratagemas"),
                ("1297", "link_es", "https://es.wikipedia.org/wiki/Prueba_por_aseveraci%C3%B3n"),
                ("758", "link_es", "https://es.wikipedia.org/wiki/Non_sequitur"), // page FINE 325 o, déclarée
                ("989", "link_zh", "https://zh.wikipedia.org/wiki/%E8%88%89%E8%AD%89%E8%B2%AC%E4%BB%BB_%28%E5%93%B2%E5%AD%B8%29"),
            };
            foreach (var (pk, column, url) in pinnedUrls)
            {
                Cell(pk, column).Should().Be(url,
                    because: $"pin exact du grain langlinks du 2026-10-16 (pk {pk}, URL sondée vivante)");
            }
        }

        /// <summary>Colonnes de lien du corpus (mesuré 2026-12-14 : 8, lues dans l'en-tête).</summary>
        private const int LinkColumnFloor = 8;

        /// <summary>
        /// Critère de clôture de #2455 (P24-98) : une cellule <c>link_*</c> non vide est une adresse,
        /// elle commence par un schéma http. Le corpus a porté un fragment sans schéma (queue d'une
        /// URL française coupée à sa virgule à l'import) que la cascade de production
        /// <c>link_&lt;lang&gt; ?? link_en ?? link_fr</c> servait aux langues dont la cellule est vide.
        /// </summary>
        [Fact]
        public void NonEmptyLinkCells_CarryAnHttpScheme()
        {
            var csv = new HarvestCardIdsCsv(FallaciesCsv);
            var pks = csv.LoadColumn("PK");
            pks.Count.Should().Be(NodeCount,
                because: "les cellules de lien se repèrent par le PK de leur rangée ; un CSV amputé " +
                         "lirait la colonne entière sous de mauvais PK");

            var linkColumns = csv.ReadHeader()
                .Where(h => h.StartsWith("link", StringComparison.OrdinalIgnoreCase))
                .ToList();
            linkColumns.Count.Should().BeGreaterThanOrEqualTo(LinkColumnFloor,
                because: $"l'instrument doit voir les {LinkColumnFloor} colonnes de lien du corpus ; " +
                         $"lues : {string.Join(", ", linkColumns)}");

            var vues = 0;
            var parColonne = new List<string>();
            var sansSchéma = new List<string>();
            foreach (var column in linkColumns)
            {
                var valeurs = csv.LoadColumn(column);
                valeurs.Count.Should().Be(NodeCount,
                    because: $"la colonne {column} doit couvrir les {NodeCount} rangées ; lues : {valeurs.Count}");

                var remplies = 0;
                for (var i = 0; i < valeurs.Count; i++)
                {
                    if (valeurs[i].Length == 0) continue;
                    vues++;
                    remplies++;
                    var estUneAdresse = valeurs[i].StartsWith("http://", StringComparison.OrdinalIgnoreCase)
                                        || valeurs[i].StartsWith("https://", StringComparison.OrdinalIgnoreCase);
                    if (!estUneAdresse)
                        sansSchéma.Add($"pk {pks[i]} {column}={valeurs[i]}");
                }
                parColonne.Add($"{column} {remplies}");
            }

            vues.Should().Be(NonEmptyLinkCellTotal,
                because: $"total des cellules link_* non vides sur {linkColumns.Count} colonnes, épinglé (#2616) — " +
                         $"lu : {vues}, par colonne : {string.Join(", ", parColonne)}. Un ajout ou un retrait légitime " +
                         "d'une cellule de lien re-pince la constante");
            sansSchéma.Should().BeEmpty(
                because: $"{vues} cellules de lien non vides lues sur {linkColumns.Count} colonnes ; " +
                         "celles-ci ne portent pas un schéma http (#2455) :");
        }

        /// <summary>
        /// Critère d'hygiène de #2616 (P24-128) : une cellule <c>link_*</c> non vide est UNE adresse, elle ne porte
        /// aucun caractère blanc — ni en bord (saut de ligne final, espace), ni à l'intérieur (deux adresses dans une
        /// même cellule : les pk 108 et 341 avant P24-127). Le corpus a porté trois cellules <c>link_en</c> terminées
        /// par un saut de ligne (pk 755, 781, 1261). Aucun des deux lecteurs ne le rogne — <see cref="HarvestCardIdsCsv"/>
        /// comme <c>CsvBase&lt;T,TMap&gt;.LoadFromContent</c> laissent à CsvHelper son <c>TrimOptions.None</c> — et le
        /// saut atteignait l'attribut <c>link</c> des cartes mentales suivies (<c>&amp;#xA;</c>) et le littéral OWL.
        /// La garde de schéma http ne le voyait pas : l'adresse commence bien par <c>http</c>.
        /// </summary>
        [Fact]
        public void NonEmptyLinkCells_CarryNoWhitespace()
        {
            var (pks, linkColumns, loadColumn) = OpenLinkColumns();
            var cells = ReadNonEmptyLinkCells(pks, linkColumns, loadColumn);
            var fautives = WhitespaceFaults(cells);

            // La liste est jointe en une chaîne : un vide attendu se montre entier, là où une collection
            // n'en montre que le premier élément — les trois cellules de 2026-12-16 doivent se lire d'un coup.
            string.Join(" ; ", fautives).Should().BeEmpty(
                because: $"{cells.Count} cellules de lien non vides lues sur {linkColumns.Count} colonnes, " +
                         $"{fautives.Count} portent un caractère blanc (#2616) — une cellule de lien est une adresse :");
        }

        /// <summary>
        /// Témoin du critère d'hygiène sur un contenu littéral, lu par le même lecteur que le corpus : il prouve que
        /// le lecteur rend la valeur brute, saut de ligne final compris, et que le critère voit chaque forme. Une fois
        /// le corpus nettoyé, la garde sur fichier ne peut plus le prouver : retirer la ligne du critère laisserait la
        /// suite verte.
        /// </summary>
        [Fact]
        public void WhitespaceFaults_SeeEveryShape_ThroughTheUntrimmedReader()
        {
            var contenu = "PK,link_fr,link_en\r\n"
                          + "1,,\"https://en.wikipedia.org/wiki/Propre\"\r\n"
                          + "2,,\"https://en.wikipedia.org/wiki/Saut_final\n\"\r\n"
                          + "3,,\"https://en.wikipedia.org/wiki/Deux_sauts\n\n\"\r\n"
                          + "4,,\"https://en.wikipedia.org/wiki/Premiere\nhttps://exemple.org/seconde\"\r\n"
                          + "5,,\"https://en.wikipedia.org/wiki/Espace_final \"\r\n"
                          + "6,,\" https://en.wikipedia.org/wiki/Espace_initial\"\r\n"
                          + "7,,\"\t\"\r\n"
                          + "8,,\r\n";
            IReadOnlyList<string> Load(string column) => HarvestCardIdsCsv.LoadCsvColumn(contenu, column);
            var cells = ReadNonEmptyLinkCells(Load("PK"), new[] { "link_fr", "link_en" }, Load);

            Load("link_en")[1].Should().Be("https://en.wikipedia.org/wiki/Saut_final\n",
                because: "le lecteur ne rogne pas : la valeur rendue porte le saut de ligne de la cellule — " +
                         "c'est au critère de le voir, pas au lecteur de le cacher");
            Load("link_en")[2].Should().Be("https://en.wikipedia.org/wiki/Deux_sauts\n\n");
            Load("link_en")[3].Should().Be("https://en.wikipedia.org/wiki/Premiere\nhttps://exemple.org/seconde");

            cells.Should().HaveCount(7,
                because: "sept cellules de lien non vides (rangées 1 à 7) ; la rangée 8 et link_fr sont vides ; " +
                         "la cellule blanche de la rangée 7 est non vide — c'est au critère de la nommer");
            WhitespaceFaults(cells).Should().Equal(
                "pk 2 link_en=«https://en.wikipedia.org/wiki/Saut_final\\n»",
                "pk 3 link_en=«https://en.wikipedia.org/wiki/Deux_sauts\\n\\n»",
                "pk 4 link_en=«https://en.wikipedia.org/wiki/Premiere\\nhttps://exemple.org/seconde»",
                "pk 5 link_en=«https://en.wikipedia.org/wiki/Espace_final »",
                "pk 6 link_en=« https://en.wikipedia.org/wiki/Espace_initial»",
                "pk 7 link_en=«\\t»");
        }

        /// <summary>Ouvre le corpus : PK, colonnes de lien (lues dans l'en-tête) et liseur de colonne.</summary>
        private (IReadOnlyList<string> Pks, List<string> LinkColumns, Func<string, IReadOnlyList<string>> Load) OpenLinkColumns()
        {
            var csv = new HarvestCardIdsCsv(FallaciesCsv);
            var pks = csv.LoadColumn("PK");
            pks.Count.Should().Be(NodeCount,
                because: "les cellules de lien se repèrent par le PK de leur rangée ; un CSV amputé " +
                         "lirait la colonne entière sous de mauvais PK");
            var linkColumns = csv.ReadHeader()
                .Where(h => h.StartsWith("link", StringComparison.OrdinalIgnoreCase))
                .ToList();
            linkColumns.Count.Should().BeGreaterThanOrEqualTo(LinkColumnFloor,
                because: $"l'instrument doit voir les {LinkColumnFloor} colonnes de lien du corpus ; " +
                         $"lues : {string.Join(", ", linkColumns)}");
            return (pks, linkColumns, c => csv.LoadColumn(c));
        }

        /// <summary>Cellules de lien non vides : une par (PK, colonne), les colonnes dans l'ordre reçu.</summary>
        private static List<(string Pk, string Column, string Value)> ReadNonEmptyLinkCells(
            IReadOnlyList<string> pks, IEnumerable<string> linkColumns, Func<string, IReadOnlyList<string>> loadColumn)
        {
            var cells = new List<(string Pk, string Column, string Value)>();
            foreach (var column in linkColumns)
            {
                var valeurs = loadColumn(column);
                valeurs.Count.Should().Be(pks.Count,
                    because: $"la colonne {column} doit couvrir les {pks.Count} rangées ; lues : {valeurs.Count}");
                for (var i = 0; i < valeurs.Count; i++)
                {
                    if (valeurs[i].Length == 0) continue;
                    cells.Add((pks[i], column, valeurs[i]));
                }
            }
            return cells;
        }

        /// <summary>Critère d'hygiène : une cellule non vide qui porte un caractère blanc est fautive.</summary>
        private static List<string> WhitespaceFaults(IEnumerable<(string Pk, string Column, string Value)> cells)
            => cells.Where(cell => cell.Value.Any(char.IsWhiteSpace))
                .Select(cell => $"pk {cell.Pk} {cell.Column}={Shown(cell.Value)}")
                .ToList();

        /// <summary>Une valeur se montre avec ses sauts de ligne rendus visibles — un vrai saut dans un message
        /// d'assertion se lit comme une fin de ligne, pas comme un caractère de la cellule.</summary>
        private static string Shown(string value)
            => "«" + value.Replace("\r", "\\r").Replace("\n", "\\n").Replace("\t", "\\t") + "»";

        /// <summary>
        /// pk 816 (« Polarisation », hors deck). <c>link_fr</c> porte l'adresse ENTIÈRE de l'article
        /// « Ou vous êtes avec nous, ou vous êtes contre nous », sa virgule encodée en <c>%2C</c>
        /// comme celle du pk 1357. <c>link_en</c> reste vide : la cellule n'a jamais tenu une adresse
        /// anglaise, seulement la queue de l'adresse française, coupée à la virgule.
        /// </summary>
        [Fact]
        public void Pk816_Polarisation_CarriesTheWholeFrenchAddress_AndNothingInLinkEn()
        {
            var csv = new HarvestCardIdsCsv(FallaciesCsv);
            var pks = csv.LoadColumn("PK").ToList();

            pks.IndexOf("816").Should().BeGreaterThanOrEqualTo(0,
                because: "le pk 816 doit exister dans le corpus Sophismes");

            string Cell(string column) => csv.LoadColumn(column)[pks.IndexOf("816")];

            Cell("link_fr").Should().Be(
                "https://fr.wikipedia.org/wiki/Ou_vous_%C3%AAtes_avec_nous%2C_ou_vous_%C3%AAtes_contre_nous",
                because: "adresse complète de l'article français, sondée vivante le 2026-12-14 (200) ; " +
                         "la forme sans sa seconde moitié répond 404");
            Cell("link_en").Should().BeEmpty(
                because: "le fragment « _ou_vous_%C3%AAtes_contre_nous » n'est pas une adresse ; vide, " +
                         "la cascade sert l'article français aux sept autres langues, dont la cellule est vide");
        }
    }
}
