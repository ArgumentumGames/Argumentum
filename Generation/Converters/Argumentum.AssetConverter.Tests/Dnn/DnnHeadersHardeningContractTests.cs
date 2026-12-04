using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.Dnn
{
	/// <summary>
	/// #131 (P23-65, P23-67): the header hardening script of the served web.config and its self-test.
	/// The self-test works on SYNTHETIC web.config files only (never the real one, never a copy of
	/// it): it is replayed here on the Windows PowerShell 5.1 the executor will use.
	/// </summary>
	public class DnnHeadersHardeningContractTests
	{
		private static string RepoRoot => TestRepoRoot.Find();

		private static string DocsDnn => Path.Combine(RepoRoot, "docs", "dnn");

		private static string Script => Path.Combine(DocsDnn, "131-entetes-durcissement.ps1");

		private static string SelfTest => Path.Combine(DocsDnn, "131-entetes-durcissement-autotest.ps1");

		[Fact]
		public void TheSelfTestPassesOnSyntheticFilesOnWindowsPowerShell51()
		{
			File.Exists(Script).Should().BeTrue("the hardening script is part of the remedy");
			File.Exists(SelfTest).Should().BeTrue("the self-test is part of the remedy");
			var scratch = Path.Combine(Path.GetTempPath(), "p2365-selftest-" + Guid.NewGuid().ToString("N"));
			try
			{
				var (exit, output) = Run(SelfTest, scratch);
				output.Should().NotContain("SYNTHETIC-SECRET-MARKER",
					"no run of the script under test may print the fake secret of the synthetic files");
				exit.Should().Be(0, "the self-test must be green: {0}", Tail(output));
				output.Contains("RESULT|OK", StringComparison.Ordinal).Should().BeTrue("the self-test output lacks: RESULT|OK");
				output.Contains(", 0 echec(s)", StringComparison.Ordinal).Should().BeTrue("the self-test output lacks: echec(s) 0");
				// the two mutants are what gives the self-test its teeth: both must have been SEEN
				output.Contains("OK|C8 mutant 1", StringComparison.Ordinal).Should().BeTrue("the self-test output lacks: OK|C8 mutant 1");
				output.Contains("OK|C9 mutant 2", StringComparison.Ordinal).Should().BeTrue("the self-test output lacks: OK|C9 mutant 2");
				// the refusal of <remove> once blocked the production executor: both guards must stay SEEN
				output.Contains("OK|C11 mutant 3", StringComparison.Ordinal).Should().BeTrue("the self-test output lacks: OK|C11 mutant 3");
				output.Contains("OK|C11 mutant 4", StringComparison.Ordinal).Should().BeTrue("the self-test output lacks: OK|C11 mutant 4");
				// These controls demonstrate that the synthetic cases observe each injected change;
				// a mutant rejected by another guard is not evidence of an unsafe write.
				// The refusal of a duplicate once ended in a PSInvalidCastException: mutants 5 and 7
				// must be stopped by the NAMED refusal, and 9 / 10 keep the textual-gap and value
				// guards visible (their neutralisation used to leave the whole self-test green).
				foreach (var mutant in new[] { 5, 6, 7, 8, 9, 10 })
					output.Contains($"OK|C12 mutant {mutant}", StringComparison.Ordinal).Should().BeTrue($"the self-test must exercise mutant {mutant}");
				// P23-67: the order of the document. A <remove> standing after the <add> of a wanted name is
				// refused; the mutant that reads the <add> only again reproduces the defect, and the mutant that
				// ignores the case of the tags again lets <REMOVE> and <CLEAR> pass. Both must stay SEEN.
				output.Contains("OK|C13 <add X/> puis <remove X/> : REFUSE exit 2 avec -Apply", StringComparison.Ordinal).Should().BeTrue("the self-test must refuse a <remove> standing after the <add> of a wanted name");
				output.Contains("OK|C13 mutant 11 (retour a la lecture des seuls <add>) : le cas <add X/> puis <remove X/> n est plus refuse", StringComparison.Ordinal).Should().BeTrue("the self-test must exercise the mutant that reads the <add> only again");
				output.Contains("OK|C13 mutant 12 (la casse ignoree a nouveau)", StringComparison.Ordinal).Should().BeTrue("the self-test must exercise the mutant that ignores the case of the tags again");
				output.Contains("OK|C13 replica of the served shape, palier 3 : the second apply says DEJA PRESENT", StringComparison.Ordinal).Should().BeTrue("the self-test must check that the new refusal does not fire on the shape of the served file");
			}
			finally
			{
				TryDeleteDirectory(scratch);
			}
		}

		/// <summary>
		/// A long max-age is remembered by the browsers and cannot be taken back: the cap must sit
		/// BEFORE any write, on a condition that names the confirmation switch.
		/// </summary>
		[Fact]
		public void HstsIsCappedAt300SecondsWithoutTheCertificateConfirmation()
		{
			var text = File.ReadAllText(Script);
			const string cap = "if ($HstsMaxAge -gt 300 -and -not $HstsConfirmeCertificat) {";
			text.Contains(cap, StringComparison.Ordinal).Should().BeTrue("the cap line is present");
			var capAt = text.IndexOf(cap, StringComparison.Ordinal);
			var writeAt = text.IndexOf("Invoke-FileReplacePreservingDescriptor -TempFile $tmp", StringComparison.Ordinal);
			capAt.Should().BeGreaterThan(0);
			writeAt.Should().BeGreaterThan(capAt, "the cap is checked before the write");
			text.Contains("max-age=' + $HstsMaxAge", StringComparison.Ordinal).Should().BeTrue("the max-age written is the parameter");
			var refuseAt = text.IndexOf("le script ne reecrit aucune entree existante", StringComparison.Ordinal);
			refuseAt.Should().BeGreaterThan(0, "an existing entry with another value is refused, never rewritten");
			// never written by the script: the only occurrences of the two words are in prose
			foreach (var line in text.Split('\n'))
			{
				if (line.Contains("<add name=") && (line.Contains("includeSubDomains") || line.Contains("preload")))
				{
					throw new Xunit.Sdk.XunitException("the script writes a HSTS entry carrying includeSubDomains or preload: " + line.Trim());
				}
			}
		}

		[Fact]
		public void TheScriptNeverRewritesAnExistingEntry()
		{
			var text = File.ReadAllText(Script);
			text.Contains("le script ne reecrit aucune entree existante", StringComparison.Ordinal).Should().BeTrue("an existing entry with another value is refused, never rewritten");
			text.Contains("DEJA PRESENT", StringComparison.Ordinal).Should().BeTrue("the script has an already-in-place exit");
			// Palier 1 changes httpCookies requireSSL; the isolated anonymousIdentification palier
			// changes cookieRequireSSL. The synthetic self-test checks the resulting bytes.
			text.Contains("'requireSSL=' + $m.Groups[1].Value + 'true'", StringComparison.Ordinal).Should().BeTrue("palier 1 sets requireSSL");
			text.Contains("kind = 'cookieRequireSSL'", StringComparison.Ordinal).Should().BeTrue("the anonymousIdentification palier records its isolated edit");
		}

		/// <summary>
		/// P23-67: the plan reads the order of the document. A wanted name whose &lt;remove&gt; stands
		/// after its &lt;add&gt; is not served: it is refused before any write, never read "deja en place".
		/// The rule of case of the tags is explicit: only the lower-case names are known.
		/// </summary>
		[Fact]
		public void ARemoveStandingAfterTheAddOfAWantedNameIsRefusedBeforeAnyWrite()
		{
			var text = File.ReadAllText(Script);
			const string guard = "if ($same.Count -gt 0 -and ($removedAfter -contains $w.name)) {";
			text.Contains(guard, StringComparison.Ordinal).Should().BeTrue("the guard on the order of the document is present");
			var guardAt = text.IndexOf(guard, StringComparison.Ordinal);
			var writeAt = text.IndexOf("Invoke-FileReplacePreservingDescriptor -TempFile $tmp", StringComparison.Ordinal);
			writeAt.Should().BeGreaterThan(guardAt, "the guard is checked before the write");
			// the <remove> are read in the order of the document: a name is "removed after" only once its <add> was met
			text.Contains("if ($addNames -contains $rmName) { $removedAfter += $rmName }", StringComparison.Ordinal).Should().BeTrue("the <remove> are read in the order of the document");
			// the rule of case is explicit: no case-insensitive comparison is left on the three tag names,
			// it let <REMOVE> and <CLEAR> pass where <ADD> was refused
			text.Contains("$_.LocalName -cne 'add' -and $_.LocalName -cne 'remove' -and $_.LocalName -cne 'clear'", StringComparison.Ordinal).Should().BeTrue("only the lower-case tag names are known");
			text.Contains("$_.LocalName -ne 'add'", StringComparison.Ordinal).Should().BeFalse("a case-insensitive comparison on a tag name is the implicit rule that P23-67 retires");
		}

		private static (int Exit, string Output) Run(string script, string scratch)
		{
			var psi = new ProcessStartInfo
			{
				FileName = "powershell.exe",
				RedirectStandardOutput = true,
				RedirectStandardError = true,
				UseShellExecute = false,
				CreateNoWindow = true,
				WorkingDirectory = RepoRoot,
			};
			psi.StandardOutputEncoding = Encoding.ASCII;
			// Windows PowerShell 5.1 must rebuild its own module paths: the one inherited from a
			// PowerShell 7 test host hides its cmdlets (Get-FileHash, Get-Acl... "not recognized").
			psi.Environment.Remove("PSModulePath");
			psi.StandardErrorEncoding = Encoding.ASCII;
			psi.ArgumentList.Add("-NoProfile");
			psi.ArgumentList.Add("-ExecutionPolicy");
			psi.ArgumentList.Add("Bypass");
			psi.ArgumentList.Add("-File");
			psi.ArgumentList.Add(script);
			psi.ArgumentList.Add("-Out");
			psi.ArgumentList.Add(scratch);
			using var process = Process.Start(psi)!;
			var stdout = process.StandardOutput.ReadToEndAsync();
			var stderr = process.StandardError.ReadToEndAsync();
			process.WaitForExit(180000).Should().BeTrue("the self-test did not finish in 3 minutes");
			return (process.ExitCode, stdout.Result + "\n" + stderr.Result);
		}

		private static string Tail(string output)
		{
			var lines = output.Split('\n');
			return lines.Length <= 12 ? output : string.Join("\n", lines[^12..]);
		}

		private static void TryDeleteDirectory(string path)
		{
			try
			{
				if (Directory.Exists(path)) Directory.Delete(path, recursive: true);
			}
			catch (IOException)
			{
			}
			catch (UnauthorizedAccessException)
			{
			}
		}
	}
}
