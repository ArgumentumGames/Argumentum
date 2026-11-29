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
	/// 5. Le runbook porte ce que la bascule du 24/11 a appris (§10.3), en déclarant l'origine
	///    de la perte NON ÉTABLIE tant que W2-23 n'a pas rendu.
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
	/// CONTROLE INVERSE (dernier test) : le détecteur est exercé sur un runbook dont la ligne de
	/// contrôle a été retirée — il doit échouer. Un détecteur calibré sur un texte sain est
	/// aveugle à son propre trou.
	/// </summary>
	public class DnnCompilationControlContractTests
	{
		private const string ControlScript = "2398-controle-compilation.ps1";

		/// <summary>Le verdict attendu du contrôle A1 : le web.config déclare Roslyn.</summary>
		private const string ExpectedVerdict = "ROSLYN";

		/// <summary>Le verdict qui arrête la séquence : le compilateur C# 5 du cadre reste en vigueur.</summary>
		private const string StopVerdict = "ABSENT";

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
		}

		[Fact]
		public void Runbook_DoesNotMistakeTheExitCodeForTheVerdict()
		{
			var section = Section(RunbookText(), "### G4 —", "### Sondes après la bascule");

			section.Should().NotBeNullOrEmpty("la porte G4 doit exister.");

			// Le script sort TOUJOURS en 0 : un runbook qui ne le dit pas fait lire un code de
			// sortie comme un verdict -- un vert machine-lisible sans la mesure.
			var saysExitCodeIsNotTheVerdict =
				section!.Contains("toujours en 0", StringComparison.OrdinalIgnoreCase) ||
				section.Contains("sort toujours en 0", StringComparison.OrdinalIgnoreCase);

			saysExitCodeIsNotTheVerdict.Should().BeTrue(
				"la porte G4 doit écrire que le script sort TOUJOURS en 0 et que le verdict se lit " +
				"dans le TEXTE de la ligne A1.");
		}

		[Fact]
		public void Runbook_RecordsWhatTheCutoverTaught_AndDeclaresTheOriginNotEstablished()
		{
			var section = Section(RunbookText(), "### 10.3 —", null);

			section.Should().NotBeNullOrEmpty(
				"le runbook doit porter le §10.3 « ce que la bascule a appris » — ancre : « ### 10.3 — ».");

			section.Should().Contain("system.codedom",
				"le §10.3 doit nommer le nœud dont la perte a été mesurée.");

			section.Should().Contain("NON ÉTABLIE",
				"tant que W2-23 (web2, lecture seule) n'a pas daté la perte, le runbook doit écrire " +
				"que l'origine de la perte n'est pas établie — l'écrire serait inventer une cause.");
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
		/// Extrait la section du runbook comprise entre deux ancres. <paramref name="end"/> null
		/// = jusqu'à la fin du fichier. Retourne null si l'ancre de début est absente : un §2
		/// déplacé ne doit pas faire échouer le test sur unesection vide, mais le dire.
		/// </summary>
		private static string? Section(string text, string start, string? end)
		{
			var i = text.IndexOf(start, StringComparison.Ordinal);
			if (i < 0) return null;

			var j = end is null ? text.Length : text.IndexOf(end, i + start.Length, StringComparison.Ordinal);
			if (j < 0) j = text.Length;

			return text.Substring(i, j - i);
		}
	}
}
