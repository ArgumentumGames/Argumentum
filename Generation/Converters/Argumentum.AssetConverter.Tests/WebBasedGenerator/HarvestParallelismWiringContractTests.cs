using System;
using System.IO;
using System.Text.RegularExpressions;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.WebBasedGenerator
{
    /// <summary>
    /// Source contracts for the <c>--harvest-parallelism</c> lever (#134, grain P23-89) — the two
    /// hooks that no unit test can EXECUTE.
    ///
    /// <see cref="HarvestParallelismArgumentTests"/> executes parser → configuration → the two
    /// <c>ParallelOptions</c>. But the path from the command line to that parser runs through
    /// <c>Program.Main</c>, and a run of <c>Main</c> starts a browser harvest that no unit test may
    /// start. So these facts are read in the SOURCE, and this class says so:
    /// <list type="bullet">
    /// <item><c>Program.Main</c> reads the option BEFORE the configuration file and stops on a
    /// rejected value (exit code 1, no fall-through to the generation);</item>
    /// <item><c>Program.Main</c> applies the accepted value before <c>config.Apply()</c> runs;</item>
    /// <item>the two harvest loops of <see cref="HarvestManager"/> take their degree from the
    /// factories the executed tests pin — no inline degree is left beside them;</item>
    /// <item>the lever stops at the two harvest loops: the loading stage keeps its own constant.</item>
    /// </list>
    /// A fact read in a source file is not a behaviour observed at run time: the reject path of
    /// <c>Main</c> is additionally proven on the built executable (see the pull request).
    /// </summary>
    public class HarvestParallelismWiringContractTests
    {
        private const string ProgramPath = "Generation/Converters/Argumentum.AssetConverter/Program.cs";
        private const string HarvestManagerPath = "Generation/Converters/Argumentum.AssetConverter/WebBasedGenerator/Cardpen/HarvestManager.cs";

        private const string ParseCall = "HarvestParallelismArgument.TryParse(args, out var harvestParallelism, out var harvestParallelismError)";
        private const string ApplyCall = "harvestParallelism?.ApplyTo(config.WebBasedGeneratorConfig)";
        private const string DescribeCall = "HarvestParallelismArgument.Describe(config.WebBasedGeneratorConfig, harvestParallelism != null)";
        private const string RunCall = "await config.Apply()";
        private const string ConfigRead = "var config = AssetConverterConfig.GetConfig(configFileName";

        private const string CardSetFactoryCall = "var parallelOptionsCardset = BuildCardSetParallelOptions();";
        private const string LanguageFactoryCall = "var parallelOptionsCardsetLanguage = BuildCardSetLanguageParallelOptions();";

        [Fact]
        public void Program_ReadsTheArgumentBeforeTheConfigurationFile_AndStopsWhenItIsRejected()
        {
            var program = Source(ProgramPath);

            var parseAt = program.IndexOf(ParseCall, StringComparison.Ordinal);
            var configAt = program.IndexOf(ConfigRead, StringComparison.Ordinal);

            parseAt.Should().BeGreaterOrEqualTo(0, "Program.Main must read {0} exactly once", ParseCall);
            program.IndexOf(ParseCall, parseAt + 1, StringComparison.Ordinal).Should().Be(-1,
                "a second read would mean a second code path that forgets to stop");
            configAt.Should().BeGreaterThan(parseAt,
                "a malformed value must stop the run before the configuration file is written");

            var rejectedBranch = program.Substring(parseAt, configAt - parseAt);
            rejectedBranch.Should().Contain("Environment.ExitCode = 1",
                "#1609: a run that failed must exit non-zero");
            rejectedBranch.Should().Contain("return;",
                "a rejected value must not fall through to the generation with the defaults");
        }

        [Fact]
        public void Program_AppliesTheAcceptedArgumentBeforeThePipelineRuns()
        {
            var program = Source(ProgramPath);

            var applyAt = program.IndexOf(ApplyCall, StringComparison.Ordinal);
            var runAt = program.IndexOf(RunCall, StringComparison.Ordinal);

            applyAt.Should().BeGreaterOrEqualTo(0, "Program.Main must apply the accepted value: {0}", ApplyCall);
            runAt.Should().BeGreaterThan(applyAt,
                "the value must sit in the configuration before the pipeline reads it");
            program.Should().Contain(DescribeCall,
                "the run must announce the degrees it will use, and where they come from");
        }

        [Fact]
        public void HarvestLoops_TakeTheirDegreeFromTheFactoriesTheExecutedTestsPin()
        {
            var source = Source(HarvestManagerPath);

            source.Should().Contain(CardSetFactoryCall,
                "the card-set loop must go through HarvestManager.BuildCardSetParallelOptions");
            source.Should().Contain(LanguageFactoryCall,
                "the language loop must go through HarvestManager.BuildCardSetLanguageParallelOptions");
            source.Should().Contain("HarvestParallelismArgument.EffectiveDegrees(Config).cardSets");
            source.Should().Contain("HarvestParallelismArgument.EffectiveDegrees(Config).languages");

            InlineDegreeCount(source).Should().Be(0,
                "an inline `MaxDegreeOfParallelism = Config.…` beside the factories is a degree the executed tests cannot see");
        }

        [Fact]
        public void InlineDegreeDetector_SeesTheFormItForbids_InverseControl()
        {
            // A 0 is only an absence if the instrument could have seen a 1: put the pre-grain inline
            // form back and the detector must count it.
            var source = Source(HarvestManagerPath);
            var preGrainForm = "var parallelOptionsCardset = new ParallelOptions { MaxDegreeOfParallelism = Config.EnableParallelism? Config.MaxDegreeOfParallelismCardpen : 1 };";

            source.Contains(CardSetFactoryCall).Should().BeTrue("the replacement anchor must exist");

            InlineDegreeCount(source.Replace(CardSetFactoryCall, preGrainForm)).Should().Be(1);
        }

        [Fact]
        public void TheLeverStopsAtTheTwoHarvestLoops_TheLoadingStageKeepsItsOwnConstant()
        {
            var source = Source(HarvestManagerPath);

            source.Should().Contain("var parallelOptionsLoading = new ParallelOptions { MaxDegreeOfParallelism = 4 };",
                "the grain covers the two harvest loops only; the loading stage is not part of the lever");
        }

        private static int InlineDegreeCount(string source)
        {
            return Regex.Matches(source, @"MaxDegreeOfParallelism\s*=\s*Config\.").Count;
        }

        private static string Source(string relativePath)
        {
            var path = Path.Combine(TestRepoRoot.Find(), relativePath);
            File.Exists(path).Should().BeTrue("{0} is read by this contract — move the contract with the file", relativePath);
            return File.ReadAllText(path);
        }
    }
}
