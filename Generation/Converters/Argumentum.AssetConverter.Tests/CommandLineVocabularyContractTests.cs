using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
    /// <summary>
    /// Source contracts for the refusal of an ignored argument (#134, grain P23-102): what
    /// <see cref="CommandLineVocabularyTests"/> cannot execute, because a run of <c>Program.Main</c>
    /// that got past the refusal would start a browser harvest.
    /// <list type="bullet">
    /// <item><c>Program.Main</c> asks <see cref="CommandLineVocabulary.TryAccept"/> before it
    /// dispatches a sub-command or touches a configuration file, and stops on a refusal;</item>
    /// <item>the sub-commands declared in <see cref="CommandLineVocabulary"/> are exactly those
    /// <c>Program.Main</c> dispatches: one missing from the list would be refused although it exists,
    /// one too many would be accepted and fall through to the harvest;</item>
    /// <item>a sub-command is declared "without option" if and only if its block reads no argument.</item>
    /// </list>
    /// A fact read in a source file is not a behaviour observed at run time: the refusal is
    /// additionally proven on the built executable (see the pull request).
    /// </summary>
    public class CommandLineVocabularyContractTests
    {
        private const string ProgramPath = "Generation/Converters/Argumentum.AssetConverter/Program.cs";
        private const string AcceptCall = "if (!CommandLineVocabulary.TryAccept(args, out var commandLineError))";
        private const string AfterDispatch = "HarvestParallelismArgument.TryParse(args,";
        private const string ConfigRead = "AssetConverterConfig.GetConfig(";

        private static readonly Regex Dispatch = new(@"args\[0\]\.Equals\(""(--[^""]+)""");

        [Fact]
        public void Program_AsksTheVocabularyFirst_AndStopsOnARefusal()
        {
            var program = Source();

            var acceptAt = program.IndexOf(AcceptCall, StringComparison.Ordinal);
            var firstDispatchAt = Dispatch.Match(program).Index;
            var firstConfigAt = program.IndexOf(ConfigRead, StringComparison.Ordinal);

            acceptAt.Should().BeGreaterOrEqualTo(0, "Program.Main must ask {0}", AcceptCall);
            firstDispatchAt.Should().BeGreaterThan(acceptAt, "a sub-command runs and returns: asked later, the refusal never happens");
            firstConfigAt.Should().BeGreaterThan(acceptAt, "a refused command line must leave no configuration file behind");

            var refusal = program.Substring(acceptAt, program.IndexOf('}', acceptAt) - acceptAt);
            refusal.Should().Contain("Logger.Log(commandLineError, MessageType.Problem)", "the refusal must name the argument");
            refusal.Should().Contain("Environment.ExitCode = 1", "#1609: a run that failed must exit non-zero");
            refusal.Should().Contain("return;", "a refused command line must not fall through to the generation");
        }

        [Fact]
        public void TheDeclaredSubCommands_AreExactlyThoseProgramDispatches()
        {
            var dispatched = Blocks(Source()).Select(block => block.name).ToList();
            var declared = CommandLineVocabulary.SubCommandsWithOptions
                .Concat(CommandLineVocabulary.SubCommandsWithoutOption).ToList();

            dispatched.Should().HaveCountGreaterOrEqualTo(12, "the reading must see the dispatch it compares");
            dispatched.Should().OnlyHaveUniqueItems();
            declared.Should().BeEquivalentTo(dispatched);
        }

        [Fact]
        public void ASubCommandIsDeclaredWithoutOption_IfAndOnlyIfItsBlockReadsNoArgument()
        {
            var readsNothing = Blocks(Source())
                .Where(block => !Regex.IsMatch(block.body, @"\bargs\b"))
                .Select(block => block.name)
                .ToList();

            readsNothing.Should().NotBeEmpty();
            CommandLineVocabulary.SubCommandsWithoutOption.Should().BeEquivalentTo(readsNothing,
                "an option added to one of these blocks would be refused until the command changes list");
        }

        /// <summary>The dispatch of <c>Program.Main</c>: each sub-command with the code up to the next one.</summary>
        private static IReadOnlyList<(string name, string body)> Blocks(string program)
        {
            var end = program.IndexOf(AfterDispatch, StringComparison.Ordinal);
            end.Should().BeGreaterThan(0, "the anchor that closes the dispatch must exist");
            var matches = Dispatch.Matches(program.Substring(0, end)).ToList();
            return matches.Select((match, i) =>
            {
                var from = match.Index + match.Length;
                var to = i + 1 < matches.Count ? matches[i + 1].Index : end;
                return (match.Groups[1].Value, program.Substring(from, to - from));
            }).ToList();
        }

        private static string Source()
        {
            var path = Path.Combine(TestRepoRoot.Find(), ProgramPath);
            File.Exists(path).Should().BeTrue("{0} is read by this contract — move the contract with the file", ProgramPath);
            return File.ReadAllText(path);
        }
    }
}
