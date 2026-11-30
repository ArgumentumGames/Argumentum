using System;
using System.IO;
using System.Linq;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.Dnn
{
	/// <summary>
	/// Contrat #2398 / P23-49 : le contrôle de compilation (A1) est inscrit au déroulé de la
	/// bascule, et son verdict est écrit dans le runbook — pas seulement dans le dépôt.
	///
	/// CE QUE LE CONTRAT VERROUILLE
	/// 1. Le script de contrôle existe dans l'arbre (docs/dnn/2398-controle-compilation.ps1).
	/// 2. L'index de registre (docs/dnn/README.md) porte une rangée pour ce script, de statut
	///    `current` — le "contrat de l'index vert" : un fichier de docs/dnn/ sans rangée, ou
	///    une rangée périmée, est un trou de l'index (tools/test_docs-index-contract.py).
	/// 3. Le runbook de bascule nomme la COMMANDE et le VERDICT ATTENDU, à deux endroits
	///    distincts : l'étape de montée DNN du jour J (après la montée) et la porte G4
	///    (avant la mise en ligne).
	/// 4. Le runbook dit que le code de sortie du script n'est pas le verdict : le script sort
	///    TOUJOURS en 0, seul le texte de la ligne A1 porte le verdict. Un runbook qui ne le
	///    dirait pas donnerait un "vert machine-lisible" sans la mesure.
	/// 5. Le runbook porte ce que la bascule du 24/11 a appris (§10.3), avec l'origine **datée**
	///    par W2-23 (web2, 29/11 05:32Z, c.7251311919) : il n'y a **PAS DE PERTE À DATER** — le
	///    nœud n'a jamais fait partie de la lignée du fichier servi, R1 l'a ajouté. La ligne
	///    « NON ÉTABLIE » est interdite : elle a été vraie jusqu'à cette mesure, elle est périmée
	///    depuis — et un jour J la lirait comme « cause à chercher » alors qu'elle est datée.
	/// 6. La CORRESPONDANCE des deux verdicts, à chaque porte : lequel est ATTENDU et lequel
	///    ARRÊTE, dans leur forme écrite — pas seulement leur présence. Un runbook qui les
	///    inverse (« A1 = `ROSLYN` ⇒ STOP ») sinon reste vert : la séquence s'arrêterait sur le
	///    compilateur sain et se poursuivrait sur celui du cadre. À la porte G4, cette forme
	///    inclut le VERBE d'arrêt (« ⇒ **STOP** ») : n'épingler que le jeton « A1 = `ABSENT` »
	///    laissait le mutant M-G4 de #2430 — STOP remplacé par « continuez » — à 12/12 (P23-52).
	/// 7. La PHRASE du code de sortie, entière : « Le script sort toujours en 0 ». Le fragment
	///    « toujours en 0 » est contenu aussi par la phrase niée.
	/// 8. Une ancre de fin DÉCLARÉE et disparue rend la section introuvable : la section ne
	///    s'élargit pas en silence jusqu'à la fin du fichier.
	///
	/// (6, 7, 8 : réserves A, B et C de la contre-revue de #2430, c.7254426586 — chacune avec
	/// le mutant qui la rendait verte et le contrôle inverse qui la garde.)
	///
	/// POURQUOI UN CONTRAT ET PAS UNE NOTE
	/// Le défaut qu'il surveille est un défaut SILENCIEUX : le `web.config` servi ne portait pas
	/// le nœud &lt;system.codedom&gt;, le compilateur C# 5 du cadre est resté en vigueur, et
	/// /Amis a rendu 200 dans les 8 langues avec un corps d'erreur. Aucun statut HTTP ne
	/// rougissait. Un contrôle qui n'est écrit que dans une issue se perd au prochain jour J ;
	/// un contrôle écrit dans le déroulé se rejoue.
	///
	/// ⛔ Ce test est ROUGE tant que #2427 n'est pas fusionné sur master : il exige le script et
	/// la rangée d'index qu'il porte. Il ne se rend jamais vert par vacuité — pas de skip, pas de
	/// "si le fichier existe alors".
	///
	/// CONTRÔLES INVERSES (six tests, à la fin) : le détecteur est exercé sur un runbook dont
	/// la ligne de contrôle a été retirée — il doit échouer ; sur la phrase du code de sortie
	/// niée — elle ne doit pas être lue comme la phrase ; sur les deux verdicts inversés — ils
	/// ne doivent pas satisfaire l'épinglage ; sur l'arrêt de la porte G4 réécrit en
	/// « continuez » — il ne doit pas satisfaire l'épinglage ; sur l'origine de la perte
	/// déplacée hors de sa section — elle ne doit pas être lue dans le §10.3. Un détecteur
	/// calibré sur un texte sain est aveugle à son propre trou.
	/// </summary>
	public class DnnCompilationControlContractTests
	{
		private const string ControlScript = "2398-controle-compilation.ps1";

		/// <summary>Le verdict attendu du contrôle A1 : le web.config déclare Roslyn.</summary>
		private const string ExpectedVerdict = "ROSLYN";

		/// <summary>Le verdict qui arrête la séquence : le compilateur C# 5 du cadre reste en vigueur.</summary>
		private const string StopVerdict = "ABSENT";

		/// <summary>
		/// La forme écrite de l'arrêt à la porte G4 : les deux verdicts qui arrêtent ET le verbe
		/// qui les suit. Épingler « A1 = `ABSENT` » seul laissait passer le mutant M-G4 de
		/// #2430, qui remplace « STOP » par « continuez » sans faire rougir le contrat.
		/// </summary>
		private const string GateStopPin = "A1 = `ABSENT` ou `INBOX_CSHARP` ⇒ **STOP**";

		private static string RepoRoot => TestRepoRoot.Find();

		private static string RunbookPath => Path.Combine(RepoRoot, "docs", "quality", "1066-cutover-runbook-2026-11-04.md");

		private static string IndexPath => Path.Combine(RepoRoot, "docs", "dnn", "README.md");

		[Fact]
		public void ControlScript_IsPresentInTheTree()
		{
			var script = Path.Combine(RepoRoot, "docs", "dnn", ControlScript);

			File.Exists(script).Should().BeTrue(
				$"le contrôle de compilation de #2398 doit exister dans l'arbre ({script}). " +
				"Sans lui, la porte G4 du runbook nomme une commande qui n'existe pas.");
		}

		[Fact]
		public void Index_RowForTheControl_IsCurrent()
		{
			var index = File.ReadAllText(IndexPath);

			var rows = index.Split('\n')
				.Where(l => l.TrimStart().StartsWith("|", StringComparison.Ordinal)
						&& l.Contains(ControlScript, StringComparison.Ordinal))
				.ToArray();

			rows.Should().NotBeEmpty(
				$"docs/dnn/README.md est l'index de registre de docs/dnn/ : le contrôle {ControlScript} " +
				"doit y porter une rangée (tools/test_docs-index-contract.py).");

			if (rows.Length == 0) return; // l'assertion ci-dessus a deja echoue

			var row = rows[0];
			var cells = row.Split('|').Select(c => c.Trim()).ToArray();

			cells.Should().Contain("`current`",
				$"la rangée du contrôle dans l'index de registre porte un statut : {row.Trim()}");

			cells[3].Should().Be("`current`",
				$"le contrôle {ControlScript} est la référence vivante du jour J : son statut dans " +
				"l'index doit être `current`, pas `superseded`.");
		}

		[Fact]
		public void Runbook_AfterTheDnnUpgrade_NamesTheCommandAndTheExpectedVerdict()
		{
			var section = Section(RunbookText(), "6. **Montée DNN", "6 bis.");

			section.Should().NotBeNullOrEmpty(
				"le runbook doit porter l'étape de montée DNN du jour J (ancre : « 6. **Montée DNN »).");

			NamesTheControl(section!).Should().BeTrue(
				"l'étape de montée DNN du jour J doit nommer la commande " + ControlScript +
				" : un contrôle qui ne se rejoue pas après la montée laisse le compilateur C# 5 " +
				"du cadre en vigueur, exactement comme le 24/11.");

			section.Should().Contain(ExpectedVerdict,
				"l'étape doit dire QUEL verdict est attendu (ligne A1 = ROSLYN) : un contrôle sans " +
				"verdict attendu n'arrête rien.");

			section.Should().Contain(StopVerdict,
				"l'étape doit dire quel verdict ARRÊTE la séquence (A1 = ABSENT).");

			// RÉSERVE C : ce n'est pas le JETON qui compte, c'est la CORRESPONDANCE — quel verdict
			// est attendu, et quel verdict arrête. « A1 = `ROSLYN` ⇒ STOP » avec « A1 = `ABSENT`
			// ⇒ continuez » passe sur un contrat qui n'épingle que la présence des deux mots.
			section.Should().Contain("ligne A1 = **`ROSLYN`**",
				"l'étape de montée doit épingler le verdict ATTENDU dans cette forme : " +
				"« ligne A1 = **`ROSLYN`** » — un jeton seul ne dit pas ce qu'il faut qu'il arrive.");

			section.Should().Contain("A1 = `ABSENT` ⇒ **STOP**",
				"l'étape de montée doit épingler le verdict qui ARRÊTE dans cette forme : " +
				"« A1 = `ABSENT` ⇒ **STOP** » — la séquence s'arrête sur le compilateur du cadre.");
		}

		[Fact]
		public void Runbook_GateBeforeGoLive_NamesTheCommandAndTheExpectedVerdict()
		{
			var section = Section(RunbookText(), "### G4 —", "### Sondes après la bascule");

			section.Should().NotBeNullOrEmpty(
				"le runbook doit porter une porte G4 (avant la mise en ligne) — ancre : « ### G4 — ».");

			NamesTheControl(section!).Should().BeTrue(
				"la porte avant mise en ligne doit nommer la commande " + ControlScript + ".");

			section.Should().Contain(ExpectedVerdict,
				"la porte doit dire quel verdict est attendu (ligne A1 = ROSLYN).");

			section.Should().Contain(StopVerdict,
				"la porte doit dire quel verdict arrête la mise en ligne (A1 = ABSENT).");

			// RÉSERVE C, côté porte G4 : la correspondance ET le verbe d'arrêt, pas les jetons.
			section.Should().Contain("doit porter **`ROSLYN`**",
				"la porte G4 doit épingler le verdict ATTENDU dans cette forme : " +
				"« doit porter **`ROSLYN`** ».");

			// P23-52 : le mutant M-G4 de #2430 (remplacer « STOP » par « continuez » à cette
			// porte) laissait le contrat à 12/12, parce que la porte n'épinglait que le jeton
			// « A1 = `ABSENT` », jamais l'arrêt qu'il déclenche. C'est la forme écrite de
			// l'arrêt qui est épinglée ici — même réserve que la réserve C, un cran plus loin.
			section.Should().Contain(GateStopPin,
				"la porte G4 doit épingler la correspondance ET l'arrêt dans leur forme écrite : " +
				"« " + GateStopPin + " » — sinon un runbook qui remplacerait STOP par " +
				"« continuez » resterait vert, et la mise en ligne partirait sur le compilateur du cadre.");

			// Le même détecteur que celui qu'éprouve le contrôle inverse, sur la porte réelle.
			GatePinsTheStop(section!).Should().BeTrue("témoin : la porte G4 réelle porte l'arrêt épinglé.");
		}

		[Fact]
		public void Runbook_DoesNotMistakeTheExitCodeForTheVerdict()
		{
			var section = Section(RunbookText(), "### G4 —", "### Sondes après la bascule");

			section.Should().NotBeNullOrEmpty("la porte G4 doit exister.");

			// RÉSERVE B : la PHRASE, pas un fragment qu'une négation contient aussi.
			// « le script NE sort PAS toujours en 0 » contient « toujours en 0 » : le contrat
			// pouvait alors certifier l'inverse de ce qu'il veut dire.
			SaysExitCodeIsNotTheVerdict(section!).Should().BeTrue(
				"la porte G4 doit écrire que le script sort TOUJOURS en 0 et que le verdict se lit " +
				"dans le TEXTE de la ligne A1.");
		}

		[Fact]
		public void ExitCodePhrase_AndItsNegation_AreNotConfused()
		{
			// Contrôle inverse de la réserve B : le détecteur doit voir la négation.
			var runbook = RunbookText();

			SaysExitCodeIsNotTheVerdict(runbook).Should().BeTrue(
				"le runbook porte la phrase attendue.");

			var negated = runbook.Replace("Le script sort toujours en 0", "Le script NE sort PAS toujours en 0");

			negated.Should().NotBe(runbook, "le mutant de la phrase a bien été appliqué.");

			SaysExitCodeIsNotTheVerdict(negated).Should().BeFalse(
				"une phrase niée ne doit pas être lue comme la phrase : le contrat certifierait " +
				"l'inverse de ce qu'il épingle.");
		}

		[Fact]
		public void Section_WithAMissingDeclaredEndAnchor_ReturnsNull()
		{
			// RÉSERVE A : une ancre de fin DÉCLARÉE et disparue rend la section introuvable.
			// L'élargissement silencieux jusqu'à la fin du fichier faisait passer un § déplacé
			// (et même une porte G4 renommée) pour une section valide.
			var text = "DÉBUT\ncontenu de la section\nFIN\nreste du fichier\n";

			Section(text, "DÉBUT", "FIN").Should().NotBeNullOrEmpty(
				"les deux ancres présentes doivent produire la section.");

			Section(text, "DÉBUT", "ABSENTE").Should().BeNull(
				"une ancre de fin déclarée et absente rend la section introuvable — elle ne court " +
				"pas jusqu'à la fin du fichier en silence.");

			Section(text, "DÉBUT", null).Should().NotBeNullOrEmpty(
				"sans ancre de fin, la section va jusqu'à la fin du fichier — c'est le cas voulu.");
		}

		[Fact]
		public void VerdictCorrespondence_IsPinned_AndNotSatisfiedByItsInversion()
		{
			// Contrôle inverse de la réserve C : la correspondance épinglée doit rougir quand
			// les deux verdicts sont inversés — c'est l'erreur de lecture que la porte existe
			// pour empêcher.
			var step = Section(RunbookText(), "6. **Montée DNN", "6 bis.");
			step.Should().NotBeNullOrEmpty("l'étape de montée doit exister.");

			var inverted = step!
				.Replace("ligne A1 = **`ROSLYN`**", "ligne A1 = **`ABSENT`**")
				.Replace("A1 = `ABSENT` ⇒ **STOP**", "A1 = `ROSLYN` ⇒ continuez");

			inverted.Should().NotBe(step, "le mutant d'inversion a bien été appliqué.");

			inverted.Should().NotContain("ligne A1 = **`ROSLYN`**",
				"un runbook inversé ne doit pas satisfaire l'épinglage du verdict attendu.");

			inverted.Should().NotContain("A1 = `ABSENT` ⇒ **STOP**",
				"un runbook inversé ne doit pas satisfaire l'épinglage du verdict qui arrête.");
		}

		[Fact]
		public void GateStopPin_IsNotSatisfiedByTheMutantThatRewritesTheStop()
		{
			// Contrôle inverse du mutant M-G4 de #2430 : à la porte G4, remplacer « STOP » par
			// « continuez » laissait le contrat à 12/12 — mesuré sur master 3e1fa57d avant ce
			// grain. Un épinglage qui ne rougit pas sur ce mutant ne garde rien.
			var gate = Section(RunbookText(), "### G4 —", "### Sondes après la bascule");
			gate.Should().NotBeNullOrEmpty("la porte G4 doit exister.");

			GatePinsTheStop(gate!).Should().BeTrue(
				"témoin : la porte G4 réelle porte l'arrêt épinglé — sans lui, le contrôle inverse ne prouve rien.");

			// Le mutant dans la forme où il a été joué : le jeton « **STOP** » remplacé par
			// « **continuez** » sur le texte de la porte, rien d'autre.
			var mutant = gate!.Replace("**STOP**", "**continuez**", StringComparison.Ordinal);

			mutant.Should().NotBe(gate, "le mutant M-G4 a bien été appliqué.");

			GatePinsTheStop(mutant).Should().BeFalse(
				"un runbook qui remplace STOP par « continuez » ne doit pas satisfaire l'épinglage " +
				"de l'arrêt : la mise en ligne partirait sur le compilateur C# 5 du cadre.");
		}

		[Fact]
		public void Runbook_RecordsWhatTheCutoverTaught_AndCarriesTheDatedOrigin()
		{
			// Le §10.3 est BORNÉ : dans ce runbook il est suivi d'autres sections (10.2, puis la
			// suite). Sans borne de fin, la section court jusqu'à la fin du fichier et l'épinglage se
			// satisfait sur n'importe quelle phrase déposée plus loin.
			var section = Section(RunbookText(), "### 10.3 —", "### 10.2 —");

			section.Should().NotBeNullOrEmpty(
				"le runbook doit porter le §10.3 « ce que la bascule a appris » — ancres : « ### 10.3 — » " +
				"et « ### 10.2 — ».");

			section.Should().Contain("system.codedom",
				"le §10.3 doit nommer le nœud dont l'absence a été mesurée.");

			section.Should().Contain("W2-23",
				"le §10.3 doit nommer la mesure qui date l'origine (W2-23, web2, c.7251311919) : une " +
				"origine annoncée sans sa source n'est qu'une affirmation.");

			section.Should().Contain("PAS DE PERTE À DATER",
				"W2-23 a daté l'absence : le nœud n'a jamais fait partie de la lignée du fichier servi, " +
				"R1 l'a ajouté. Le §10.3 doit porter cette mesure.");
		}

		[Fact]
		public void Runbook_NoLongerDeclaresTheOriginUnknown_Anywhere()
		{
			// La formulation « origine non établie » a été vraie jusqu'à la mesure de W2-23 (29/11
			// 05:32Z). Elle était écrite à DEUX endroits (l'étape de montée et le §10.3) : le contrat
			// la cherche dans le runbook ENTIER, pas dans une section — sinon une des deux copies
			// pouvait rester et se faire lire au jour J comme « cause à chercher ».
			RunbookText().Should().NotContain("origine non établie",
				"une ligne périmée ne dort pas, elle se fait exécuter : l'origine est datée (W2-23).");

			RunbookText().Should().NotContain("NON ÉTABLIE",
				"la formulation en capitales du §10.3 est périmée depuis la mesure de W2-23.");
		}

		[Fact]
		public void DatedOrigin_IsReadInsideItsSection_NotAnywhereAfterwards()
		{
			// Contrôle inverse : l'origine datée doit être lue DANS le §10.3, pas « plus loin dans
			// le fichier ». Avec une section non bornée, une phrase déposée hors du §10.3 passait
			// pour le fait du §10.3 — et le contrat certifiait un §10.3 vide de son contenu.
			var runbook = RunbookText();

			Section(runbook, "### 10.3 —", "### 10.2 —").Should().Contain("PAS DE PERTE À DATER",
				"témoin : le §10.3 porte l'origine datée.");

			var emptied = runbook.Replace("PAS DE PERTE À DATER", "ORIGINE SANS DATE");
			emptied.Should().NotBe(runbook, "le mutant a bien été appliqué : le §10.3 est vidé de son fait.");

			// Une section NON bornée (fin = null) lit jusqu'à la fin du fichier : elle verrait la
			// phrase déposée à la fin — c'est le trou.
			Section(emptied + "\nPAS DE PERTE À DATER\n", "### 10.3 —", null).Should().Contain(
				"PAS DE PERTE À DATER",
				"le témoin du trou : sans borne de fin, une phrase déposée hors du §10.3 se lit dans la section.");

			// La section BORNÉE ne la voit pas.
			Section(emptied + "\nPAS DE PERTE À DATER\n", "### 10.3 —", "### 10.2 —").Should().NotContain(
				"PAS DE PERTE À DATER",
				"une origine déposée hors de sa section ne satisfait pas l'épinglage du §10.3.");
		}

		[Fact]
		public void Detector_SeesARunbookThatLostTheControl()
		{
			// Controle inverse : le détecteur doit échouer sur un runbook dont la commande a été
			// retirée. Un détecteur qui ne sait pas voir le défaut qu'il surveille est un vert
			// par vacuité.
			var mutant = RunbookText().Replace(ControlScript, "2398-controle-autotest.ps1");

			NamesTheControl(mutant).Should().BeFalse(
				"le détecteur doit voir la disparition de la commande : sur un runbook amputé il doit " +
				"échouer, sinon le contrat passe au vert sur un runbook qui ne contrôle plus rien.");
		}

		// ---------------------------------------------------------------- helpers

		private static string RunbookText() => File.ReadAllText(RunbookPath);

		/// <summary>Le runbook nomme-t-il la commande de contrôle ?</summary>
		private static bool NamesTheControl(string text) =>
			text.Contains(ControlScript, StringComparison.OrdinalIgnoreCase);

		/// <summary>
		/// Le texte dit-il que le script sort TOUJOURS en 0 ? C'est la PHRASE entière qui est
		/// cherchée, pas un fragment : « le script NE sort PAS toujours en 0 » contient
		/// « toujours en 0 », et un fragment aurait laissé passer la négation.
		/// </summary>
		private static bool SaysExitCodeIsNotTheVerdict(string text) =>
			text.Contains("Le script sort toujours en 0", StringComparison.OrdinalIgnoreCase);

		/// <summary>
		/// La porte épinglée-t-elle l'arrêt, dans sa forme écrite ? Interne pour être éprouvé sur
		/// le texte réel de la porte ET sur son mutant (STOP remplacé par « continuez »).
		/// </summary>
		private static bool GatePinsTheStop(string section) =>
			section.Contains(GateStopPin, StringComparison.Ordinal);

		/// <summary>
		/// Extrait la section du runbook comprise entre deux ancres. <paramref name="end"/> null
		/// = jusqu'à la fin du fichier. Retourne null si l'ancre de DÉBUT est absente, et aussi si
		/// l'ancre de FIN — déclarée — est absente : une section ne s'élargit pas en silence
		/// jusqu'à la fin du fichier. Sinon l'étape de montée, amputée de son contrôle et de son
		/// ancre de fin, contenait la porte G4 — qui nomme la commande — et passait.
		/// Interne pour être éprouvé sur un texte synthétique.
		/// </summary>
		internal static string? Section(string text, string start, string? end)
		{
			var i = text.IndexOf(start, StringComparison.Ordinal);
			if (i < 0) return null;

			if (end is null) return text.Substring(i);

			var j = text.IndexOf(end, i + start.Length, StringComparison.Ordinal);
			if (j < 0) return null; // ancre de fin déclarée et disparue : la section est introuvable

			return text.Substring(i, j - i);
		}
	}
}
