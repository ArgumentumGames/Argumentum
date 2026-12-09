using System;
using System.Linq;
using FluentAssertions;
using Xunit;
using Xunit.Abstractions;

namespace Argumentum.AssetConverter.Tests.PdfAssembly
{
    /// <summary>
    /// Organe de comptage #1187, niveau 2 : <b>pages des PDF produits dérivées de la chaîne
    /// config → CSV → template</b> — le maillon manquant entre l'organe CSV-source
    /// (<c>CardSetExpectedCardCountContractTests</c>, #1212 : Rules 15, Scenarii 167…), la parité
    /// (<c>PdfBundleIntegrity</c> : profil 8×10, écart médian) et le fail-loud zéro
    /// (<c>EmptyImagesFailLoudTests</c> : le couple document×langue à 0 image). Aucun des trois
    /// n'épingle les comptes AU NIVEAU PDF : un PDF qui perd 3 cartes sur 191 traverse les trois.
    /// C'est précisément la dérive de #1204 (Scenarii annoncé 97, réel 167 — devis derrière).
    ///
    /// Ce fichier prouve la dérivation et le vérificateur SANS bundle : les cinq nombres épinglés
    /// sont des pages MESURÉES sur le bundle v0.9.0-review (20-24/08, baselines #1176/#1175 :
    /// TarotCards 381 · TarotCards_Virtues 262 · PokerCards 334 · PokerCards_P&amp;P_A4 38 ·
    /// TarotCards_P&amp;P_A4 105), et l'organe doit les reproduire par dérivation pure. Toute dérive
    /// du CSV ou de la config fait donc passer CETTE suite rouge AVANT toute régénération — le
    /// coût exact du défaut #1204 était un devis émis sur un chiffre faux.
    ///
    /// ⚠ <b>#1536 (25/09/2026) — la baseline TarotCards_P&amp;P_A4 est passée de 105 à 106 pages.</b>
    /// Le défaut : la planche 0 (6 Rules <i>sans dos à l'époque</i>) n'émettait PAS de page de dos ⇒ séquence
    /// F₀·B₁F₁·B₂F₂… = 105 pages, IMPAIRE, avec le verso des règles portant les dos du lot 1. La
    /// correction émet une page de dos BLANCHE pour une planche sans dos (document à dos) ⇒
    /// B₀F₀·B₁F₁… = 106 pages, paire, recto-verso rétabli. C'est le second cas où un nombre de ce
    /// fichier bouge sans être une dérive du CSV : l'organe a mesuré le défaut, pas contourné.
    /// ⚠ <b>Depuis #2045, le CardSet <c>RulesPrintAndPlay</c> déclare le dos du deck</b> : plus aucun
    /// document Print&amp;Play livré ne produit de planche sans dos, donc la planche blanche n'existe
    /// plus à l'impression. Le compte reste 106 (la page existait, elle est simplement encrée) et le cas
    /// « lot sans dos » n'est plus éprouvé que par la forme synthétique de
    /// <c>PrintAndPlayRectoVersoParityContractTests</c>.
    ///
    /// ⚠ <b>#2548 (07/12/2026) — la baseline TarotCards_P&amp;P_A4 est passée de 106 à 110 pages</b> (et de
    /// 317 à 328 instances). Décision owner : le jeu Print&amp;Play <b>complet</b> doit porter toutes les
    /// cartes du deck imprimeur ⇒ les règles passent de 6 (`RulesPrintAndPlay`) à 15
    /// (`RulesPrintAndPlayFull`, le CSV du deck) et le mémo de ×5 à ×7. 328 instances sur la grille 3×2
    /// = 55 planches ⇒ 55 dos + 55 faces = 110, pair. Le document <b>Light</b> ne bouge pas (règles 6,
    /// mémo ×1) : son compte reste dérivé et épinglé à 14.
    ///
    /// ⚠ <b>#1288 (05/09/2026) — la baseline TarotCards est passée de 381 à 379 pages.</b> Décision
    /// owner : PK 96 sort du deck (vrai doublon de PK 108) ⇒ Fallacies 176 → <b>175</b> cartes,
    /// instances 198 → 197, pages 381 → 379. C'est le seul cas où un nombre de ce fichier bouge
    /// sans être un défaut : l'organe a fait exactement son travail (rouge AVANT régénération),
    /// et la baseline a été re-dérivée, pas contournée. Conséquence à ne pas perdre de vue :
    /// <b>la dérivation est désormais EN AVANCE sur le bundle du 20-24/08</b>, qui porte encore
    /// 381 pages et 176 cartes — ce bundle est périmé pour l'impression tant qu'il n'est pas
    /// régénéré. Les quatre autres baselines sont inchangées ; TarotCards_P&amp;P_A4 reste à 105
    /// pages bien que ses instances passent de 318 à 317 (la planche 53 n'était pas pleine).
    ///
    /// Le comparateur contre les PDF réels (PdfPig) vit dans VisualTests
    /// (<c>PdfCardCountIntegrityTests</c>) : il tourne sur les machines de régénération, pas en CI.
    ///
    /// ⚠ Mémo — le maillon que l'organe CSV couvrait d'un Skip honnête est ICI couvert :
    /// Memo = ceil(175 lignes taxonomy / rscount 200 du template) = 1 carte, × NbCopies=7 dans le
    /// document TarotCards (config Documents) = 14 pages. La divergence « Memo 1 » (organe CSV,
    /// niveau récolte) vs « ×7 copies » (matrice façonniers) est ainsi TRACÉE dans la dérivation :
    /// les deux chiffres décrivent deux niveaux différents, et l'organe nomme les deux.
    /// </summary>
    public class PdfDeckCountContractTests
    {
        private readonly ITestOutputHelper _output;
        public PdfDeckCountContractTests(ITestOutputHelper output) => _output = output;

        private static string RepoRoot => TestRepoRoot.Find();

        private static DocumentPlan DeriveByName(string documentName)
        {
            var config = new AssetConverterConfig();
            var doc = config.WebBasedGeneratorConfig.CardSetDocuments
                .FirstOrDefault(d => d.DocumentName == documentName && d.Enabled);
            doc.Should().NotBeNull($"document '{documentName}' must exist and be enabled in the factory config");
            return PdfDeckCountDerivation.Derive(config, doc!, RepoRoot);
        }

        // ─────────────────────────────────────────────────────────────────────────
        // (0) TÉMOINS ROUGES D'ABORD (#1046 : une garde jamais vue rouge est un no-op).
        //     Le vérificateur est exercé sur les états défectueux AVANT d'être cru vert :
        //     le témoin amputé du DoD (une planche en moins), la borne haute (une planche en
        //     trop), et le défaut #1204 lui-même (Scenarii cru à 97 cartes).
        // ─────────────────────────────────────────────────────────────────────────

        [Fact]
        public void Witness_Amputated_Sheet_Fails_Lower_Bound()
        {
            // Témoin du DoD : le TarotCards P&P A4 (106 pages attendues, #1536) amputé d'une planche
            // recto-verso → 104 pages produites. La garde DOIT échouer en nommant la borne basse.
            var failures = PdfCardCountIntegrity.CheckPageCounts(new[]
            {
                ("Argumentum_TarotCards_Print&Play_A4", "fr", 106, 104,
                 "format PrintAndPlay, 317 instance(s) (témoin)"),
            });
            failures.Should().ContainSingle()
                .Which.Should().Contain("LOWER BOUND violated").And.Contain("104").And.Contain("106");
        }

        [Fact]
        public void Witness_Extra_Sheet_Fails_Upper_Bound()
        {
            var failures = PdfCardCountIntegrity.CheckPageCounts(new[]
            {
                ("Argumentum_PokerCards_Print&Play_A4", "fr", 38, 40,
                 "format PrintAndPlay, 167 instance(s) (témoin)"),
            });
            failures.Should().ContainSingle()
                .Which.Should().Contain("UPPER BOUND violated").And.Contain("40").And.Contain("38");
        }

        [Fact]
        public void Witness_Defect_1204_Scenarii_At_97_Cards_Fails()
        {
            // Le défaut réel : Scenarii cru à 97 cartes (194 pages en format alterné) alors que la
            // chaîne CSV×config en contient 167 (334 pages). Une « produced count » sans valeur
            // attendue devant ne détecte rien — ici la valeur attendue est DÉRIVÉE, pas crue.
            var failures = PdfCardCountIntegrity.CheckPageCounts(new[]
            {
                ("Argumentum_PokerCards", "fr", 334, 194,
                 "Scenarii: 167 row(s) / rscount 1 → 167 card(s) × 1 copie(s) = 167 instance(s), avec dos."),
            });
            failures.Should().ContainSingle()
                .Which.Should().Contain("194").And.Contain("334").And.Contain("#1204");
        }

        [Fact]
        public void Witness_Matching_Produced_Count_Produces_No_Failure()
        {
            // Contrôle inverse : deux documents sains ne produisent AUCUN échec — sans ce sens,
            // un vérificateur toujours-rouge passerait les trois témoins ci-dessus.
            var failures = PdfCardCountIntegrity.CheckPageCounts(new[]
            {
                ("Argumentum_TarotCards", "fr", 379, 379, "ok"),
                ("Argumentum_PokerCards", "zh", 334, 334, "ok"),
            });
            failures.Should().BeEmpty();
        }

        // ─────────────────────────────────────────────────────────────────────────
        // (0bis) TÉMOINS ROUGES DE LA PARITÉ RECTO-VERSO P&P (#1536 p.2).
        //        Le défaut d'origine : le Tarot P&P A4 était produit à 105 pages (IMPAIR) —
        //        une planche avant sans sa planche arrière appariée. La dérivation #1187 ne
        //        pouvait pas le voir (elle appelle EmittedPageSequence, la fonction fautive) :
        //        la parité est le prédicat INDÉPENDANT.
        // ─────────────────────────────────────────────────────────────────────────

        [Fact]
        public void Witness_Pnp_Parity_Fails_On_Odd_Page_Count()
        {
            // 105 = le Tarot P&P A4 tel que PRODUIT avant #1544 (attendu corrigé : 106).
            var failures = PdfCardCountIntegrity.CheckPnpRectoVersoParity(new[]
            {
                ("Argumentum_TarotCards_Print&Play_A4", "fr", 105),
            });
            failures.Should().ContainSingle()
                .Which.Should().Contain("ODD").And.Contain("105").And.Contain("#1536");
        }

        [Fact]
        public void Witness_Pnp_Parity_Names_Only_The_Odd_Documents()
        {
            // Contrôle de sélectivité : le MÊME document à deux états — pair post-#1544, impair
            // avant — ne doit produire qu'UN échec, sur l'impair. Un vérificateur qui crie sur
            // tout n'est pas un vérificateur.
            var failures = PdfCardCountIntegrity.CheckPnpRectoVersoParity(new[]
            {
                ("Argumentum_TarotCards_Print&Play_A4", "fr", 106), // mesuré : attendu post-#1544
                ("Argumentum_TarotCards_Print&Play_A4", "ru", 105), // mesuré : produit pré-#1544
            });
            failures.Should().ContainSingle()
                .Which.Should().Contain("ru").And.Contain("105");
        }

        [Fact]
        public void Witness_Pnp_Parity_Passes_On_Even_Page_Counts()
        {
            // Contrôle inverse : les 4 documents P&P aux attentes dérivées mesurées
            // (Tarot A4 110 · Poker A4 38 · Tarot Light 14 · Poker Light 6 — dérivées de la config
            // × CSV × template, cf. PdfCardCountIntegrityTests côté VisualTests) sont tous PAIRS :
            // aucun échec de parité. (#2548 : le Tarot A4 est passé de 106 à 110 — même prédicat,
            // la valeur suit le document qu'elle nomme ; un témoin qui garderait 106 décrirait un
            // document qui n'existe plus.)
            var failures = PdfCardCountIntegrity.CheckPnpRectoVersoParity(new[]
            {
                ("Argumentum_TarotCards_Print&Play_A4", "fr", 110),
                ("Argumentum_PokerCards_Print&Play_A4", "fr", 38),
                ("Argumentum_TarotCards_Print&Play_Light_A4", "fr", 14),
                ("Argumentum_PokerCards_Print&Play_Light_A4", "en", 6),
            });
            failures.Should().BeEmpty();
        }

        // ─────────────────────────────────────────────────────────────────────────
        // (1) LA DÉRIVATION REPRODUIT LES CINQ BASELINES MESURÉES (bundle v0.9.0-review).
        //     Chaque Fact épingle une page MESURÉE indépendamment ; l'organe doit la retrouver
        //     par config×CSV×template. Une dérive de source → rouge AVANT régénération.
        // ─────────────────────────────────────────────────────────────────────────

        [Fact]
        public void TarotCards_Derives_379_Pages()
        {
            var plan = DeriveByName("Argumentum_TarotCards_fr.pdf");
            _output.WriteLine(plan.Breakdown);
            plan.CardInstances.Should().Be(197,
                "15 Rules sans dos + Memo 1 carte × 7 copies + 175 Fallacies = 197 instances — le ×7 vient de la config Documents, pas d'une croyance ; "
                + "le 175 (et non 176) vient du retrait de PK 96 du deck, décision owner #1288");
            plan.ExpectedPages.Should().Be(379,
                "baseline #1176/#1175 RE-DÉRIVÉE après #1288 : 15 pages Rules sans dos + 2 pages × 182 instances avec dos (7 Memo + 175 Fallacies). "
                + "Le bundle mesuré du 20-24/08 porte encore 381 — il est périmé, pas contredit");
        }

        [Fact]
        public void TarotCards_Virtues_Derives_262_Pages()
        {
            var plan = DeriveByName("Argumentum_TarotCards_Virtues_fr.pdf");
            _output.WriteLine(plan.Breakdown);
            plan.ExpectedPages.Should().Be(262,
                "baseline MESURÉE (#1176) : 131 cartes Vertus (filtre card=1) × 2 pages, toutes avec dos (dos Fallacies partagé)");
        }

        [Fact]
        public void PokerCards_Derives_334_Pages()
        {
            var plan = DeriveByName("Argumentum_PokerCards_fr.pdf");
            _output.WriteLine(plan.Breakdown);
            plan.ExpectedPages.Should().Be(334,
                "baseline MESURÉE (#1176) : 167 Scenarii × 2 pages (7 dos distincts par catégorie, mais chaque carte porte le sien — la page compte, pas l'art du dos). "
                + "C'est la garde directe contre #1204 (Scenarii cru à 97 → 194 pages) : le CSV retombe à 97 lignes ⇒ ce Fact échoue avant toute régénération");
        }

        [Fact]
        public void PokerCards_PrintAndPlay_A4_Derives_38_Pages()
        {
            var plan = DeriveByName("Argumentum_PokerCards_Print&Play_A4_fr.pdf");
            _output.WriteLine(plan.Breakdown);
            plan.ExpectedPages.Should().Be(38,
                "baseline MESURÉE (#1176) : grille 3×3 (capacité via ComputePageGeometry : carte poker 63,5×88,9 mm sur A4) → ceil(167/9) = 19 planches × 2 pages (dos + face)");
        }

        [Fact]
        public void TarotCards_PrintAndPlay_A4_Derives_110_Pages()
        {
            var plan = DeriveByName("Argumentum_TarotCards_Print&Play_A4_fr.pdf");
            _output.WriteLine(plan.Breakdown);
            plan.ExpectedPages.Should().Be(110,
                "#2548 : 328 instances (RulesPrintAndPlayFull 15 + Fallacies 175 + Virtues 131 + MemoPP 1×7) sur grille 3×2 = 55 planches ; "
                + "le document A des dos → CHAQUE planche émet sa page de dos ⇒ 55 dos + 55 faces = 110, pair. "
                + "Avant #2548 : 317 instances (règles 6 + mémo ×5) = 53 planches = 106 — le ×6 de règles et les 2 mémos manquants sont "
                + "exactement la décision owner du 07/12 (« jeu complet = toutes les cartes du deck imprimeur »). "
                + "#1536 : la planche 0 était blanche et le compte 105 ; depuis #2045 elle est encrée du dos du deck, ce qui n'ajoute aucune page.");
        }

        // ─────────────────────────────────────────────────────────────────────────
        // (2) LES MÉCANISMES — chacun épinglé séparément pour qu'une régression parle.
        // ─────────────────────────────────────────────────────────────────────────

        [Fact]
        public void Memo_Card_Count_Is_Derived_From_Template_Rscount_Not_Hardcoded()
        {
            var plan = DeriveByName("Argumentum_TarotCards_fr.pdf");
            var memo = plan.CardSets.Single(c => c.CardSetName == KnownCardSets.Memo);
            _output.WriteLine(memo.ToString());

            memo.SourceRows.Should().Be(175, "le Memo lit la taxonomie FILTRÉE carte∈{1,2} — même source que Fallacies (175 depuis le retrait de PK 96, #1288)");
            memo.Rscount.Should().Be(200, "rscount du template Argumentum_Memo_Face_fr.json — lu du template, pas codé en dur");
            memo.Cards.Should().Be(1, "ceil(175/200) = 1 : la formule de groupement du harvest elle-même (CLAUDE.md « Leçons apprises »)");
            memo.NbCopies.Should().Be(7, "NbCopies=7 dans la config du document TarotCards — la source réelle du « ×7 copies » de la matrice façonniers");
            memo.Instances.Should().Be(7);
        }

        [Fact]
        public void Memo_Divergence_Harvest_Vs_Copies_Is_Visible_In_The_Breakdown()
        {
            // La matrice #1187 portait « Memo 1 (×7 copies) » et des totaux à Memo=1 — deux
            // chiffres pour un objet. L'organe ne tranche pas : il NOMME les deux niveaux
            // (1 carte récoltée, ×7 copies imposées) pour que l'arbitrage owner voie le delta
            // 197 instances vs 191 cartes uniques (#1288 : deck Fallacies 176 → 175, Tarot 192 → 191) :
            // 197+167 = 364 instances physiques imprimées, vs 358 cartes uniques.
            var plan = DeriveByName("Argumentum_TarotCards_fr.pdf");
            plan.Breakdown.Should().Contain("Memo: 175 row(s)")
                .And.Contain("rscount 200 → 1 card(s) × 7 copie(s) = 7 instance(s)");
        }

        [Fact]
        public void RulesPrintAndPlay_Is_Derived_From_Its_Own_Six_Row_Csv()
        {
            // #2548 — ce CardSet n'est plus dans le document COMPLET (qui porte RulesPrintAndPlayFull,
            // 15 règles) : son seul consommateur restant est le document LIGHT. Le contrôle n'est pas
            // déplacé par commodité, c'est le seul PDF dont la source est encore
            // « Argumentum Rules - Cards Print and Play.csv » ; l'éprouver sur le complet lèverait
            // désormais (Single sans correspondance).
            var plan = DeriveByName("Argumentum_TarotCards_Print&Play_Light_A4_fr.pdf");
            var rules = plan.CardSets.Single(c => c.CardSetName == KnownCardSets.RulesPrintAndPlay);
            rules.SourceRows.Should().Be(6,
                "« Argumentum Rules - Cards Print and Play.csv » = 6 règles — PAS les 15 du Rules standard : deux DataSets distincts, deux comptes distincts");
            rules.HasBack.Should().BeTrue(
                "décision (i) du pool #458 (28/10/2026) : le CardSet Rules-Print&Play porte désormais un dos. " +
                "Mesure préalable, pas supposition — les Rules n'ont de dos nulle part : le Tarot imprimé les émet " +
                "faces seules (15 pages sur 379) et le seul dos du deck est celui des sophismes, identifié au pixel " +
                "(MAE 0,8 contre les pages 30 et 32, même sha256). Leur donner « le dos qu'elles ont dans le Tarot » " +
                "n'a donc qu'une lecture : leur donner LE dos du deck, déclaré explicitement dans la config. " +
                "Prédicat inchangé : chemin de template vide ⇒ payload dos null (CardSetInfo.cs:57-60) — " +
                "c'est la présence d'un GABARIT qui fait le dos, jamais l'objet BackCardSetInfo, qui n'est jamais null");

            // Le dos ne déplace AUCUNE page : EmittedPageSequence émet une page de dos par planche, blanche
            // quand la planche n'en porte aucun (#1536). Le nombre de pages ne dépend donc que du nombre
            // d'instances et de la grille — la planche 0 passe de « blanche » à « encrée », elle n'apparaît
            // pas. C'est ce qui autorise la décision (i) sans toucher au contrôle de pagination du voisin
            // (TarotCards_PrintAndPlay_A4_Derives_106_Pages) ni au nombre de pages du Tarot Light.
        }

        [Fact]
        public void BackFirstOneDocPerBack_Refuses_To_Guess_Loudly()
        {
            var config = new AssetConverterConfig();
            var doc = config.WebBasedGeneratorConfig.CardSetDocuments
                .First(d => d.DocumentName == "Argumentum_TarotCards_fr.pdf" && d.Enabled);
            doc.DocumentFormat = CardDocumentFormat.BackFirstOneDocPerBack;
            var act = () => PdfDeckCountDerivation.Derive(config, doc, RepoRoot);
            act.Should().Throw<NotSupportedException>()
                .WithMessage("*one PDF per distinct back art*refuses to guess*",
                    "le comptage BackFirstOneDocPerBack dépend du groupement des dos À LA RÉCOLTE ; deviner serait le cinquième chiffre interdit (#1187)");
        }

        // ─────────────────────────────────────────────────────────────────────────
        // (3) Les documents Light : dérivés et AFFICHÉS (pas épinglés — leurs pages ne sont
        //     pas dans les baselines mesurées ci-dessus ; le comparateur VisualTests les
        //     couvrira contre le bundle régénéré). Présents ici pour que toute dérive du
        //     filtre print_and_play soit VISIBLE dans la sortie CI, pas silencieuse.
        // ─────────────────────────────────────────────────────────────────────────

        [Fact]
        public void Light_Documents_Are_Derived_And_Reported()
        {
            var tarot = DeriveByName("Argumentum_TarotCards_Print&Play_Light_A4_fr.pdf");
            var poker = DeriveByName("Argumentum_PokerCards_Print&Play_Light_A4_fr.pdf");
            _output.WriteLine($"Tarot Light: {tarot.ExpectedPages} pages — {tarot.Breakdown}");
            _output.WriteLine($"Poker Light: {poker.ExpectedPages} pages — {poker.Breakdown}");

            // #2548 — épinglés ici, et pas seulement affichés : le Light est ce qui NE bouge pas quand
            // le complet passe à toutes les cartes. Sans ces deux nombres, une dérive du filtre
            // print_and_play ou du NbCopies Light resterait visible seulement dans un log de CI.
            tarot.ExpectedPages.Should().Be(14,
                "42 instances (RulesPrintAndPlay 6 + FallaciesPrintAndPlayLight 35 + MemoPrintAndPlay 1×1) sur grille 3×2 = 7 planches × 2 pages");
            poker.ExpectedPages.Should().Be(6,
                "27 scénarios du filtre print_and_play sur grille 3×3 = 3 planches × 2 pages");

            // #1501 (décision owner 22/09, verdict RX11 : « les vertues sont un autre sujet à
            // garder séparé ») : le document Tarot Light n'agrège PLUS VirtuesPrintAndPlayLight.
            // L'attendu n'est PAS la valeur observée recopiée : c'est l'ABSENCE elle-même qu'on
            // épingle — un retour accidentel de l'agrégation ferait rouge ici, et le retrait de
            // la CAPACITÉ ferait rouge au témoin du bas.
            tarot.CardSets.Should().NotContain(c => c.CardSetName == KnownCardSets.VirtuesPrintAndPlayLight,
                "#1501 : agrégation retirée du document Tarot Light — le deck Light ne porte plus que Fallacies (+ Rules + Memo)");

            // Témoin de capacité : le CardSet VirtuesPrintAndPlayLight reste DÉFINI dans la
            // config (on retire une agrégation, pas une capacité — le retour arrière est une
            // ligne, #1501 §2). Son filtre CSV reste mesuré : print_and_play=1 = 24 vertus
            // (racine + 7 têtes + 16 sous-têtes), pas les « 8 » du commentaire historique.
            var config = new AssetConverterConfig();
            var cardSetStillDefined = config.WebBasedGeneratorConfig.CardSets
                .Any(cs => cs.Name == KnownCardSets.VirtuesPrintAndPlayLight);
            cardSetStillDefined.Should().BeTrue(
                "#1501 : le CardSet VirtuesPrintAndPlayLight reste défini (capacité conservée, agrégation seule retirée)");
        }

        // ─────────────────────────────────────────────────────────────────────────
        // (3bis) #2548 — LE JEU COMPLET PORTE TOUTES LES CARTES DU DECK IMPRIMEUR.
        //        Décision owner du 07/12 : « un jeu light […] et un jeu complet, avec toutes les
        //        cartes dans chacun des pdfs » / « sans sélection, comme les decks imprimeurs ».
        //        L'organe ci-dessus n'épingle qu'un TOTAL de pages : ces trois Facts nomment les
        //        FAMILLES, pour qu'un retour en arrière dise laquelle a reculé.
        // ─────────────────────────────────────────────────────────────────────────

        [Fact]
        public void Complete_PrintAndPlay_Rules_Carry_The_Printer_Deck_Fifteen_And_The_Deck_Back()
        {
            var plan = DeriveByName("Argumentum_TarotCards_Print&Play_A4_fr.pdf");
            _output.WriteLine(plan.Breakdown);

            plan.CardSets.Should().NotContain(c => c.CardSetName == KnownCardSets.RulesPrintAndPlay,
                "#2548 : le COMPLET ne doit plus consommer les 6 règles du jeu de base — c'est le Light qui les garde");

            var rules = plan.CardSets.Single(c => c.CardSetName == KnownCardSets.RulesPrintAndPlayFull);
            rules.SourceRows.Should().Be(15,
                "« Argumentum Rules - Cards.csv » = 15 règles (jeu de base + 4 variantes) — mesuré au csv.DictReader, "
                + "pas recopié de l'issue");
            rules.Cards.Should().Be(15, "rscount du gabarit Rules = 1 : une ligne = une carte");
            rules.HasBack.Should().BeTrue(
                "décision (i) #2045 : le Print&Play reçoit LE dos du deck (le Tarot imprimé, lui, reste sans dos)");
        }

        [Fact]
        public void Complete_PrintAndPlay_Memo_Carries_Seven_Copies_And_Light_Keeps_One()
        {
            var complete = DeriveByName("Argumentum_TarotCards_Print&Play_A4_fr.pdf");
            var memo = complete.CardSets.Single(c => c.CardSetName == KnownCardSets.MemoPrintAndPlay);
            memo.NbCopies.Should().Be(7,
                "#2548 : le deck imprimeur porte le mémo ×7 (décision #1187) — le jeu complet doit en faire autant");
            memo.Instances.Should().Be(7, "1 carte de mémo (175 lignes taxonomy / rscount 200) × 7 copies");

            var light = DeriveByName("Argumentum_TarotCards_Print&Play_Light_A4_fr.pdf");
            light.CardSets.Single(c => c.CardSetName == KnownCardSets.MemoPrintAndPlay).NbCopies.Should().Be(1,
                "#2548 : le Light ne bouge pas — il reste à ×1");
        }

        [Fact]
        public void Complete_PrintAndPlay_Matches_The_Printer_Deck_Family_By_Family()
        {
            // L'égalité porte sur les SOURCES et sur les copies, pas sur les pages : le deck imprimeur
            // émet face+dos en alternance, le P&amp;P compose des planches 3×2. Les Vertus n'ont pas de
            // CardSet dans le Tarot imprimé (document à part, TarotCards_Virtues) — comparées à part.
            var complete = DeriveByName("Argumentum_TarotCards_Print&Play_A4_fr.pdf");
            var printed = DeriveByName("Argumentum_TarotCards_fr.pdf");

            foreach (var (pnpName, deckName) in new[]
            {
                (KnownCardSets.RulesPrintAndPlayFull, KnownCardSets.Rules),
                (KnownCardSets.FallaciesPrintAndPlay, KnownCardSets.Fallacies),
                (KnownCardSets.MemoPrintAndPlay, KnownCardSets.Memo),
            })
            {
                var pnp = complete.CardSets.Single(c => c.CardSetName == pnpName);
                var deck = printed.CardSets.Single(c => c.CardSetName == deckName);
                pnp.SourceRows.Should().Be(deck.SourceRows,
                    $"{pnpName} doit lire la même source que {deckName} — c'est la définition du « jeu complet » (#2548)");
                pnp.Cards.Should().Be(deck.Cards, $"{pnpName} doit produire autant de cartes que {deckName}");
                pnp.NbCopies.Should().Be(deck.NbCopies, $"{pnpName} doit imprimer autant d'exemplaires que {deckName}");
            }

            var virtues = DeriveByName("Argumentum_TarotCards_Virtues_fr.pdf")
                .CardSets.Single(c => c.CardSetName == KnownCardSets.Virtues);
            complete.CardSets.Single(c => c.CardSetName == KnownCardSets.Virtues).Cards
                .Should().Be(virtues.Cards, "les Vertus du P&P complet sont les 131 du document Virtues (card=1)");
        }

        // ─────────────────────────────────────────────────────────────────────────
        // (3ter) P23-92 — LA LIGNE « MÉMO » DE L'ORGANE SE LIT DANS LES PLANS.
        //        VisualTests imprime une ligne « MÉMO : couvert — … ». Écrite à la main, elle
        //        résumait des lignes déjà dérivées et a survécu à #2548 : « ×5 (P&P) » alors que le
        //        jeu complet était passé à ×7. Elle est maintenant calculée par DescribeMemoCoverage.
        // ─────────────────────────────────────────────────────────────────────────

        [Fact]
        public void Memo_Coverage_Line_Follows_The_Plans_Not_A_Constant()
        {
            // Témoin : deux plans de synthèse qui ne diffèrent que par les copies du mémo. Une ligne
            // écrite en dur — comme l'ancienne — donnerait la même phrase deux fois.
            static DocumentPlan Plan(int copies) => new(
                "synthetic.pdf", "PrintAndPlay",
                new[]
                {
                    new CardSetPlan(KnownCardSets.FallaciesPrintAndPlay, "Fallacies", 175, 1, 175, 1, 175, true),
                    new CardSetPlan(KnownCardSets.MemoPrintAndPlay, "Fallacies", 175, 200, 1, copies, copies, true),
                },
                175 + copies, 0, "synthetic");

            PdfDeckCountDerivation.DescribeMemoCoverage(new[] { Plan(5) })
                .Should().Be("1 carte × NbCopies 5 (synthetic.pdf)",
                    "the copies are read from the plan: a game at ×5 is said ×5");
            PdfDeckCountDerivation.DescribeMemoCoverage(new[] { Plan(7) })
                .Should().Be("1 carte × NbCopies 7 (synthetic.pdf)",
                    "…and a game at ×7 is said ×7 — a line still saying ×5 here is the stale figure of #2548");
            PdfDeckCountDerivation.DescribeMemoCoverage(Array.Empty<DocumentPlan>())
                .Should().StartWith("AUCUN",
                    "no Memo CardSet in any plan: said, never printed as an empty coverage");
        }

        [Fact]
        public void Memo_Coverage_Line_Lists_Every_Memo_CardSet_Of_The_Shipped_Games()
        {
            // Le témoin de synthèse ci-dessus ne porte que « Memo-Print&Play » : un filtre qui perdrait
            // « Memo » (le mémo du Tarot imprimé) lui échapperait. Oracle indépendant du filtre de
            // l'helper : l'appartenance à la famille se lit sur le PRÉFIXE du nom, dans les plans
            // dérivés des jeux livrés — aucun chiffre écrit ici.
            var plans = new[]
            {
                "Argumentum_TarotCards_fr.pdf",
                "Argumentum_TarotCards_Print&Play_A4_fr.pdf",
                "Argumentum_TarotCards_Print&Play_Light_A4_fr.pdf",
            }.Select(DeriveByName).ToList();
            var memoSets = plans
                .SelectMany(p => p.CardSets, (p, cardSet) => (p.DocumentName, CardSet: cardSet))
                .Where(x => x.CardSet.CardSetName.StartsWith("Memo", StringComparison.Ordinal))
                .ToList();

            memoSets.Select(x => x.CardSet.CardSetName).Distinct().Should().BeEquivalentTo(
                new[] { KnownCardSets.Memo, KnownCardSets.MemoPrintAndPlay },
                "les jeux livrés portent les DEUX noms de la famille : ce témoin voit chacun — sinon il ne prouve rien");

            var line = PdfDeckCountDerivation.DescribeMemoCoverage(plans);
            line.Split(" / ").Should().HaveCount(memoSets.Count,
                "un item par CardSet Memo des plans — ni oubli, ni doublon");

            foreach (var (documentName, cardSet) in memoSets)
                line.Should().Contain($"× NbCopies {cardSet.NbCopies} ({documentName})",
                    $"{documentName} / {cardSet.CardSetName} doit y être, avec ses copies à lui");

            // Pour la lecture : la ligne telle que VisualTests l'imprime sur les jeux livrés.
            _output.WriteLine("MÉMO (jeux livrés) : " + line);
        }

        // ─────────────────────────────────────────────────────────────────────────
        // (4) ⑪ #1502 : LE TEXTE P&P = LE TEXTE DU DECK, OCTET À OCTET, 8 LANGUES.
        //     Décision owner 23/09 (« Les règles devraient être les même en print&play ») : le
        //     P&P était une édition ANTÉRIEURE (jauge 4-8, 7 points de règle divergents) — et
        //     aucune garde ne voyait la divergence. Ici, une future modification des règles du
        //     deck qui oublie le P&P fait ROUGE EN CI avant toute régénération : c'est le défaut
        //     d'origine de #1502 rendu impossible à répéter en silence. Moteur : RulesTextParity.
        // ─────────────────────────────────────────────────────────────────────────

        [Fact]
        public void RulesPrintAndPlay_Text_Is_ByteForByte_The_Deck_Text_Across_8_Languages()
        {
            var failures = RulesTextParity.FindViolations(RepoRoot);

            failures.Should().BeEmpty(
                "décision owner 23/09 (#1502 c.5801212274, « Les règles devraient être les même en print&play ») : "
                + "RulesPP_0N doit porter exactement le texte de Rules_0N sur les 8 colonnes — les violations nommées sont "
                + "autant de cartes P&P à ré-aligner sur le deck :\n" + string.Join("\n", failures));
        }

        [Fact]
        public void Witness_RulesTextParity_Sees_An_Injected_Divergence()
        {
            // Témoin rouge (#1046 : une garde jamais vue rouge est un no-op) : une divergence
            // Text_fa injectée SUR TABLES EN MÉMOIRE doit produire exactement UNE violation nommant
            // la carte ET la langue — c'est le contrat d'affichage de l'organe, éprouvé séparément
            // de la mutation réelle du CSV (consignée dans la PR du grain ⑪).
            IReadOnlyDictionary<string, string> Row(string fr, string fa) => new Dictionary<string, string>
            {
                ["Text"] = fr,
                ["Text_fa"] = fa,
            };
            var deck = new Dictionary<string, IReadOnlyDictionary<string, string>>(StringComparer.Ordinal);
            var printAndPlay = new Dictionary<string, IReadOnlyDictionary<string, string>>(StringComparer.Ordinal);
            for (var n = 1; n <= 6; n++)
            {
                deck[$"Rules_0{n}"] = Row($"*texte du deck {n}*", $"*متن {n}*");
                // Text_fa de RulesPP_05 diverge : seule cellule fautive, injectée — les 5 autres
                // paires sont complètes et identiques, pour que l'unique violation vue soit bien
                // la DIVERGENCE (le contrôle de complétude doit rester silencieux ici).
                printAndPlay[$"RulesPP_0{n}"] = Row($"*texte du deck {n}*", n == 5 ? "*متن قدیمی*" : $"*متن {n}*");
            }

            var failures = RulesTextParity.CompareTables(deck, printAndPlay);

            failures.Should().ContainSingle(
                "une seule cellule diverge (Text_fa de RulesPP_05) — la parité Text doit rester verte et la seule faute visible");
            failures.Single().Should()
                .Contain("RulesPP_05").And.Contain("Text_fa").And.Contain("fa",
                    "la violation nomme la carte ET la langue, pour agir sans re-dérouler l'instrument");
        }
    }
}
