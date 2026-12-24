using System;
using System.Linq;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
    /// <summary>
    /// An argument no run would read is refused, not ignored (#134, grain P23-102). These tests
    /// EXECUTE <see cref="CommandLineVocabulary.TryAccept"/>; that <c>Program.Main</c> asks it before
    /// anything else is a source contract, in <see cref="CommandLineVocabularyContractTests"/>.
    /// </summary>
    public class CommandLineVocabularyTests
    {
        private const string Harvest = HarvestParallelismArgument.OptionName;

        public static TheoryData<string> CommandLinesInUse => new()
        {
            // Every form the documentation and the scripts of the repository launch.
            "",
            "--non-interactive",
            "--NON-INTERACTIVE",
            "--non-interactive --harvest-parallelism 1 1",
            "--harvest-parallelism 1 1 --non-interactive",
            "--Harvest-Parallelism 2 3",
            "--pdf-cmyk",
            "--PDF-CMYK",
            "--pdf-cmyk --non-interactive",
            "--generate-owl",
            "--regen-fallacy-mindmap-nodes",
            "--regen-virtue-mindmap-nodes",
            "--regen-virtue-mindmap-html",
            "--validate-taxonomy --translations",
            "--validate-owl --structure --mappings",
            "--validate-cards --quality",
            "--continuous-validation --interval 5 --no-watch --cards",
            "--translation-coverage --languages fr,en,ru,pt,es --threshold 80 --no-charts",
            "--optimize-parallelism --target-cpu-usage 70 --no-detailed-report",
            "--generate-documentation --input=./Documentation --output=./Output",
        };

        [Theory]
        [MemberData(nameof(CommandLinesInUse))]
        public void ACommandLineInUse_IsAccepted(string commandLine)
        {
            var accepted = CommandLineVocabulary.TryAccept(Split(commandLine), out var error);

            error.Should().BeNull();
            accepted.Should().BeTrue();
        }

        [Fact]
        public void NoArgumentAtAll_IsTheNormalRun()
        {
            CommandLineVocabulary.TryAccept(null, out var error).Should().BeTrue();
            error.Should().BeNull();
        }

        public static TheoryData<string, string, string> CommandLinesThatHarvestedSilently => new()
        {
            // command line, the argument the message must name, what the message must say of it
            { "--harvest-paralelism 1 1", "--harvest-paralelism", "not a recognised argument" },
            { "--non-interactive --harvest-paralelism 1 1", "--harvest-paralelism", "not a recognised argument" },
            { "--harvest-parallelism 1 1 --harvest-paralelism 2 2", "--harvest-paralelism", "not a recognised argument" },
            { "-harvest-parallelism 1 1", "-harvest-parallelism", "not a recognised argument" },
            { "--harvest-parallelism 1 1 --verbose", "--verbose", "not a recognised argument" },
            { "--harvest-parallelism 1 --non-interactive 1", "1", "not a recognised argument" },
            { "--non-interactiv", "--non-interactiv", "not a recognised argument" },
            { "--pdf-cymk", "--pdf-cymk", "not a recognised argument" },
            { "--help", "--help", "not a recognised argument" },
            { "--config x.json", "--config", "not a recognised argument" },
            { "1 1", "1", "not a recognised argument" },
            { "--non-interactive --pdf-cmyk", "--pdf-cmyk", "must come first" },
            { "--harvest-parallelism 1 1 --generate-owl", "--generate-owl", "must come first" },
            { "--non-interactive --VALIDATE-TAXONOMY", "--VALIDATE-TAXONOMY", "must come first" },
        };

        [Theory]
        [MemberData(nameof(CommandLinesThatHarvestedSilently))]
        public void OnTheNormalRun_AnArgumentThatWouldBeIgnored_IsRefusedByName(string commandLine, string named, string reason)
        {
            var accepted = CommandLineVocabulary.TryAccept(Split(commandLine), out var error);

            accepted.Should().BeFalse("'{0}' used to start the full harvest, the argument dropped", commandLine);
            error.Should().StartWith($"'{named}' ").And.Contain(reason);
        }

        public static TheoryData<string, string, string> CommandLinesASubCommandCutShort => new()
        {
            { "--pdf-cmyk --harvest-parallelism 0", Harvest, "has no effect after '--pdf-cmyk'" },
            { "--pdf-cmyk --non-interactive --harvest-parallelism 1 1", Harvest, "has no effect after '--pdf-cmyk'" },
            { "--validate-taxonomy --structure --harvest-parallelism 1 1", Harvest, "has no effect after '--validate-taxonomy'" },
            { "--optimize-parallelism --harvest-paralelism 1 1", "--harvest-paralelism", "has no effect after '--optimize-parallelism'" },
            { "--generate-owl --pdf-cmyk", "--pdf-cmyk", "only the first sub-command runs, here '--generate-owl'" },
            { "--validate-owl --validate-cards", "--validate-cards", "only the first sub-command runs, here '--validate-owl'" },
            { "--pdf-cmyk --structure", "--structure", "reads no option" },
            { "--regen-virtue-mindmap-html fr", "fr", "reads no option" },
        };

        [Theory]
        [MemberData(nameof(CommandLinesASubCommandCutShort))]
        public void AfterASubCommand_AnArgumentThatWouldBeIgnored_IsRefusedByName(string commandLine, string named, string reason)
        {
            var accepted = CommandLineVocabulary.TryAccept(Split(commandLine), out var error);

            accepted.Should().BeFalse("'{0}' used to run with the argument dropped", commandLine);
            error.Should().StartWith($"'{named}' ").And.Contain(reason);
        }

        [Fact]
        public void EverySubCommand_RefusesTheHarvestOption_AndMustComeFirst()
        {
            var subCommands = CommandLineVocabulary.SubCommandsWithOptions
                .Concat(CommandLineVocabulary.SubCommandsWithoutOption).ToList();
            subCommands.Should().HaveCountGreaterOrEqualTo(12, "the loop below must not pass on an empty list");

            foreach (var subCommand in subCommands)
            {
                CommandLineVocabulary.TryAccept(new[] { subCommand }, out _).Should().BeTrue(subCommand);
                CommandLineVocabulary.TryAccept(new[] { subCommand, Harvest, "1", "1" }, out _).Should().BeFalse(subCommand);
                CommandLineVocabulary.TryAccept(new[] { "--non-interactive", subCommand }, out _).Should().BeFalse(subCommand);
            }
        }

        [Theory]
        [InlineData("--harvest-parallelism=1 1")]
        [InlineData("--harvest-parallelism 0 1")]
        [InlineData("--harvest-parallelism 1")]
        [InlineData("--harvest-parallelism 1 1 1")]
        public void ADefectInsideTheHarvestOption_IsLeftToItsOwnParser_WhichRefusesIt(string commandLine)
        {
            // Two guards share the command line: whatever this one lets through, the next one must
            // stop — otherwise the hand-over is a hole.
            CommandLineVocabulary.TryAccept(Split(commandLine), out _).Should().BeTrue();
            HarvestParallelismArgument.TryParse(Split(commandLine), out _, out var error).Should().BeFalse();
            error.Should().Contain(HarvestParallelismArgument.Usage);
        }

        private static string[] Split(string commandLine)
        {
            return commandLine.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        }
    }
}
