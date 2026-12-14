using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Argumentum.AssetConverter;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.WebBasedGenerator
{
    /// <summary>
    /// Contract pin for the <c>--harvest-parallelism</c> command-line lever (#134, grain P23-89).
    ///
    /// Grain definition (pool #458): « l'argument passe la valeur aux deux <c>ParallelOptions</c> de
    /// <c>HarvestManager</c> ; un test xUnit l'épingle et rougit si l'argument est ignoré ; défaut
    /// inchangé 3 × 2 ».
    ///
    /// What is EXECUTED here: parser → configuration → the two <c>ParallelOptions</c>, through the
    /// <c>internal</c> factories <see cref="HarvestManager.BuildCardSetParallelOptions"/> and
    /// <see cref="HarvestManager.BuildCardSetLanguageParallelOptions"/>, on a real
    /// <see cref="HarvestManager"/> — no browser, no Playwright, no harvest (seam precedent:
    /// <c>RetryAsync</c> and <c>ComputeExpectedImageCount</c>, extracted for the same reason).
    ///
    /// What is NOT executed here: the two hooks in <c>Program.Main</c> (a run of <c>Main</c> starts a
    /// browser harvest that no unit test may start). They are pinned as SOURCE contracts by
    /// <see cref="HarvestParallelismWiringContractTests"/>, and the reject path is additionally
    /// proven on the built executable (exit code 1, see the pull request).
    /// </summary>
    public class HarvestParallelismArgumentTests
    {
        private const string Option = HarvestParallelismArgument.OptionName;

        // ─────────────────────────────────────────────────────────────────────────────
        // (1) DEFAULTS — absent, the option changes nothing: 3 card sets x 2 languages.
        // ─────────────────────────────────────────────────────────────────────────────

        [Fact]
        public void Absent_LeavesTheDefaultsAndReachesTheLoops()
        {
            var read = HarvestParallelismArgument.TryParse(new[] { "--non-interactive" }, out var setting, out var error);

            read.Should().BeTrue("an absent option is not an error");
            setting.Should().BeNull("nothing to apply");
            error.Should().BeNull("nothing to report");

            var config = new WebBasedGeneratorConfig();
            var manager = new HarvestManager { Config = config };

            manager.BuildCardSetParallelOptions().MaxDegreeOfParallelism.Should().Be(3,
                "the default degree of the card-set loop is part of the grain definition (défaut inchangé)");
            manager.BuildCardSetLanguageParallelOptions().MaxDegreeOfParallelism.Should().Be(2,
                "the default degree of the language loop is part of the grain definition (défaut inchangé)");
        }

        [Fact]
        public void NullOrEmptyArguments_AreReadAsAbsent()
        {
            HarvestParallelismArgument.TryParse(null!, out var setting, out var error).Should().BeTrue();
            setting.Should().BeNull();
            error.Should().BeNull();

            HarvestParallelismArgument.TryParse(Array.Empty<string>(), out setting, out error).Should().BeTrue();
            setting.Should().BeNull();
            error.Should().BeNull();

            HarvestParallelismArgument.Parse(Array.Empty<string>()).Should().BeNull("the throwing form returns null when absent");
        }

        // ─────────────────────────────────────────────────────────────────────────────
        // (2) THE GRAIN ITSELF — the value on the command line is the degree of both
        //     ParallelOptions the harvest runs with. This is the control that goes red
        //     if the argument is ignored between the parser and the loops.
        // ─────────────────────────────────────────────────────────────────────────────

        [Theory]
        [InlineData(1, 1)]   // the serial harvest a pass runs when contention is the suspect
        [InlineData(2, 1)]
        [InlineData(5, 4)]
        [InlineData(64, 64)] // no artificial cap: the grain adds a lever, not a policy
        public void Argument_ReachesBothParallelOptions(int cardSets, int languages)
        {
            var args = new[] { "--non-interactive", Option, cardSets.ToString(), languages.ToString() };

            HarvestParallelismArgument.TryParse(args, out var setting, out var error).Should().BeTrue(
                "a well-formed option is accepted: {0}", error);
            error.Should().BeNull();

            var config = new WebBasedGeneratorConfig();
            setting.ApplyTo(config);
            var manager = new HarvestManager { Config = config };

            manager.BuildCardSetParallelOptions().MaxDegreeOfParallelism.Should().Be(cardSets,
                "the first operand must be the degree of the card-set loop");
            manager.BuildCardSetLanguageParallelOptions().MaxDegreeOfParallelism.Should().Be(languages,
                "the second operand must be the degree of the per-card-set language loop");
        }

        [Theory]
        [InlineData("--harvest-parallelism", 1, 1)] // before the non-interactive switch, not after it
        [InlineData("--HARVEST-PARALLELISM", 2, 3)] // matched case-insensitively, like the other switches
        [InlineData("--Harvest-Parallelism", 3, 2)]
        public void Argument_IsFoundWhereverItStands_AndWhateverItsCase(string spelling, int cardSets, int languages)
        {
            var setting = HarvestParallelismArgument.Parse(new[] { spelling, cardSets.ToString(), languages.ToString(), "--non-interactive" });

            setting.Should().NotBeNull();
            setting.CardSets.Should().Be(cardSets);
            setting.Languages.Should().Be(languages);
        }

        [Fact]
        public void Apply_RewritesExactlyTheTwoHarvestDegrees_AndReplacesNothingElse()
        {
            var config = new WebBasedGeneratorConfig();
            var before = FieldValues(config);

            HarvestParallelismArgument.Parse(new[] { Option, "7", "5" }).ApplyTo(config);

            var changed = FieldValues(config)
                .Where(field => !SameValue(field.Value, before[field.Key]))
                .Select(field => field.Key)
                .ToList();

            changed.Should().BeEquivalentTo(new[]
            {
                "<MaxDegreeOfParallelismCardpen>k__BackingField",
                "<MaxDegreeOfParallelismCardpenTranslations>k__BackingField",
            }, "the argument owns two degrees and nothing else: the EnableParallelism switch, the image and " +
               "document degrees, the retry settings and every list must stay as they were (reference-typed " +
               "fields are compared by identity — not replaced; their content is not compared)");
        }

        // ─────────────────────────────────────────────────────────────────────────────
        // (3) PRECEDENCE — EnableParallelism=false still means a serial harvest: the
        //     argument lowers degrees, it does not force parallelism back on.
        // ─────────────────────────────────────────────────────────────────────────────

        [Fact]
        public void EnableParallelismFalse_KeepsTheHarvestSerial_WhateverTheArgumentSays()
        {
            var config = new WebBasedGeneratorConfig { EnableParallelism = false };
            HarvestParallelismArgument.Parse(new[] { Option, "4", "4" }).ApplyTo(config);
            var manager = new HarvestManager { Config = config };

            manager.BuildCardSetParallelOptions().MaxDegreeOfParallelism.Should().Be(1,
                "the switch, not the argument, decides whether the harvest is parallel");
            manager.BuildCardSetLanguageParallelOptions().MaxDegreeOfParallelism.Should().Be(1);

            HarvestParallelismArgument.Describe(config, fromCommandLine: true).Should()
                .Contain("1 x 1").And.Contain("serially");
        }

        // ─────────────────────────────────────────────────────────────────────────────
        // (4) FAIL CLOSED — anything the grammar does not accept is refused with the
        //     usage, never silently replaced by the defaults. A silent fall-back to
        //     3 x 2 would start a browser harvest the operator believed serialised.
        // ─────────────────────────────────────────────────────────────────────────────

        public static TheoryData<string[], string> MalformedCases => new()
        {
            // missing operands
            { new[] { Option }, "expects exactly two operands, found 0" },
            { new[] { Option, "1" }, "expects exactly two operands, found 1" },
            { new[] { Option, "--non-interactive" }, "expects exactly two operands, found 0" },
            { new[] { "--non-interactive", Option, "1" }, "expects exactly two operands, found 1" },
            // an extra operand
            { new[] { Option, "1", "1", "1" }, "expects exactly two operands, found 3" },
            // not a number written in digits
            { new[] { Option, "x", "1" }, "'x' is not a whole number for card sets" },
            { new[] { Option, "1", "x" }, "'x' is not a whole number for languages" },
            { new[] { Option, "1.5", "1" }, "'1.5' is not a whole number for card sets" },
            { new[] { Option, "+1", "1" }, "'+1' is not a whole number for card sets" },
            { new[] { Option, " 1", "1" }, "' 1' is not a whole number for card sets" },
            { new[] { Option, "", "1" }, "'' is not a whole number for card sets" },
            { new[] { Option, "2147483648", "1" }, "'2147483648' is not a whole number for card sets" },
            // below one
            { new[] { Option, "0", "1" }, "card sets must be at least 1, found 0" },
            { new[] { Option, "1", "0" }, "languages must be at least 1, found 0" },
            { new[] { Option, "-1", "1" }, "'-1' is not a whole number for card sets" },
            // a glued spelling is a near miss, not another option to ignore
            { new[] { Option + "=1", "1" }, "is not a recognised spelling" },
            { new[] { Option + "=1x1" }, "is not a recognised spelling" },
            // repeated
            { new[] { Option, "1", "1", Option, "2", "2" }, "is given more than once" },
        };

        [Theory]
        [MemberData(nameof(MalformedCases))]
        public void Malformed_IsRefusedWithTheUsage_NeverReplacedByTheDefaults(string[] args, string expectedFragment)
        {
            var read = HarvestParallelismArgument.TryParse(args, out var setting, out var error);

            read.Should().BeFalse("a malformed option must be refused, not read as absent");
            setting.Should().BeNull("a refused option carries no value to apply");
            error.Should().Contain(expectedFragment).And.Contain(HarvestParallelismArgument.Usage);

            var act = () => HarvestParallelismArgument.Parse(args);

            act.Should().Throw<ArgumentException>().WithMessage($"*{expectedFragment}*")
                .And.ParamName.Should().Be("args");
        }

        [Fact]
        public void EveryMalformedCase_IsIndeedRefused_NoRowRepeatsAValidForm()
        {
            // Inverse control of the theory above: a row that the parser ACCEPTS would make the
            // theory red — this test names that condition instead of leaving it implicit.
            foreach (var row in MalformedCases)
            {
                var args = (string[])row[0];
                HarvestParallelismArgument.TryParse(args, out _, out _).Should().BeFalse(
                    "the row '{0}' is listed as malformed", string.Join(" ", args));
            }
        }

        // ─────────────────────────────────────────────────────────────────────────────
        // (5) THE LOG LINE — states the effective degrees and their origin.
        // ─────────────────────────────────────────────────────────────────────────────

        [Fact]
        public void Describe_StatesTheEffectiveDegreesAndTheirOrigin()
        {
            var defaults = new WebBasedGeneratorConfig();
            HarvestParallelismArgument.Describe(defaults, fromCommandLine: false).Should().Be(
                "[harvest-parallelism] 3 x 2 (card sets x languages) — defaults, no --harvest-parallelism argument");

            var overridden = new WebBasedGeneratorConfig();
            HarvestParallelismArgument.Parse(new[] { Option, "1", "1" }).ApplyTo(overridden);
            HarvestParallelismArgument.Describe(overridden, fromCommandLine: true).Should().Be(
                "[harvest-parallelism] 1 x 1 (card sets x languages) — from --harvest-parallelism");
        }

        // ─────────────────────────────────────────────────────────────────────────────
        // Helpers
        // ─────────────────────────────────────────────────────────────────────────────

        /// <summary>Every instance field of the object, backing fields included — the whole state a
        /// configuration object holds, read without running any getter.</summary>
        private static Dictionary<string, object?> FieldValues(object target)
        {
            return target.GetType()
                .GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)
                .ToDictionary(field => field.Name, field => field.GetValue(target));
        }

        private static bool SameValue(object? left, object? right)
        {
            if (left == null || right == null)
            {
                return left == null && right == null;
            }
            return left.GetType().IsValueType || left is string ? left.Equals(right) : ReferenceEquals(left, right);
        }
    }
}
