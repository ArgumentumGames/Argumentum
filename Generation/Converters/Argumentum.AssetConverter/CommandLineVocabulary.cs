using System;
using System.Collections.Generic;
using System.Linq;

namespace Argumentum.AssetConverter
{
    /// <summary>
    /// What the command line may say (#134, grain P23-102): an argument the run would ignore is
    /// refused instead.
    ///
    /// <c>Program.Main</c> compares <c>args[0]</c> to its sub-commands and, when none matches, runs
    /// the full generation — a browser harvest of more than an hour. Until this grain nothing said
    /// that an argument had been dropped: a misspelt option (<c>--harvest-paralelism 1 1</c>)
    /// harvested at the default 3 x 2, a misspelt sub-command (<c>--pdf-cymk</c>) or one that did not
    /// come first harvested instead of converting, and <c>--pdf-cmyk --harvest-parallelism 0</c>
    /// dropped a value the normal run refuses. <see cref="TryAccept"/> is asked first, before any
    /// configuration file is written.
    ///
    /// Two vocabularies, one per kind of run:
    /// <list type="bullet">
    /// <item>the normal run accepts <see cref="NonInteractiveOption"/> and
    /// <see cref="HarvestParallelismArgument.OptionName"/> with its operands, nothing else;</item>
    /// <item>a sub-command never accepts the harvest option (none of them harvests) nor a second
    /// sub-command (only the first runs); those that read no option of their own accept nothing but
    /// <see cref="NonInteractiveOption"/>. The options of the others are not checked here: a
    /// misspelling there runs that sub-command with its defaults, never a harvest.</item>
    /// </list>
    /// The lists below mirror the dispatch of <c>Program.Main</c>; a source contract fails when the
    /// two differ (<c>CommandLineVocabularyContractTests</c>).
    /// </summary>
    public static class CommandLineVocabulary
    {
        /// <summary>Accepted by every run, at any position.</summary>
        public const string NonInteractiveOption = "--non-interactive";

        private const string HarvestOptionStem = "--harvest";

        /// <summary>The sub-commands that read options of their own.</summary>
        public static readonly IReadOnlyList<string> SubCommandsWithOptions = new[]
        {
            "--validate-taxonomy",
            "--validate-owl",
            "--validate-cards",
            "--continuous-validation",
            "--translation-coverage",
            "--optimize-parallelism",
            "--generate-documentation",
        };

        /// <summary>The sub-commands that read nothing after their own name.</summary>
        public static readonly IReadOnlyList<string> SubCommandsWithoutOption = new[]
        {
            "--pdf-cmyk",
            "--generate-owl",
            "--regen-fallacy-mindmap-nodes",
            "--regen-virtue-mindmap-nodes",
            "--regen-virtue-mindmap-html",
        };

        /// <summary>
        /// True when every argument will be read by the run it launches; false, with an error naming
        /// the argument, when one would be ignored. The caller must stop, not fall back. The operands
        /// of <see cref="HarvestParallelismArgument.OptionName"/> are left to
        /// <see cref="HarvestParallelismArgument.TryParse"/>, which reads them just after.
        /// </summary>
        public static bool TryAccept(IReadOnlyList<string> args, out string error)
        {
            error = null;
            if (args == null || args.Count == 0)
            {
                return true;
            }

            var first = args[0] ?? string.Empty;
            error = IsSubCommand(first)
                ? RefusedAfterSubCommand(first, args.Skip(1))
                : RefusedOnNormalRun(args);
            return error == null;
        }

        private static string RefusedAfterSubCommand(string subCommand, IEnumerable<string> rest)
        {
            var readsNoOption = Contains(SubCommandsWithoutOption, subCommand);
            foreach (var token in rest.Select(t => t ?? string.Empty))
            {
                if (Same(token, NonInteractiveOption))
                {
                    continue;
                }
                if (token.StartsWith(HarvestOptionStem, StringComparison.OrdinalIgnoreCase))
                {
                    return $"'{token}' has no effect after '{subCommand}', which does not harvest: remove it, or run the generation without '{subCommand}'.";
                }
                if (IsSubCommand(token))
                {
                    return $"'{token}' would be ignored: only the first sub-command runs, here '{subCommand}'. Launch them one after the other.";
                }
                if (readsNoOption)
                {
                    return $"'{token}' would be ignored: '{subCommand}' reads no option but {NonInteractiveOption}.";
                }
            }
            return null;
        }

        private static string RefusedOnNormalRun(IReadOnlyList<string> args)
        {
            var inHarvestOperands = false;
            foreach (var token in args.Select(t => t ?? string.Empty))
            {
                if (token.StartsWith(HarvestParallelismArgument.OptionName, StringComparison.OrdinalIgnoreCase))
                {
                    // Glued or extended spellings included: HarvestParallelismArgument refuses them
                    // with a message that names the expected form.
                    inHarvestOperands = true;
                    continue;
                }
                if (Same(token, NonInteractiveOption))
                {
                    inHarvestOperands = false;
                    continue;
                }
                if (inHarvestOperands && !token.StartsWith("--", StringComparison.Ordinal))
                {
                    continue; // same boundary as HarvestParallelismArgument.TryParse
                }
                if (IsSubCommand(token))
                {
                    return $"'{token}' must come first: at any other position it would be ignored and the full generation would run instead.";
                }
                return $"'{token}' is not a recognised argument: ignoring it would run the full generation as if it had not been given. " +
                    $"The generation accepts {NonInteractiveOption} and {HarvestParallelismArgument.Usage}; " +
                    $"the sub-commands, given first, are {string.Join(", ", SubCommandsWithOptions.Concat(SubCommandsWithoutOption))}.";
            }
            return null;
        }

        private static bool IsSubCommand(string token)
        {
            return Contains(SubCommandsWithOptions, token) || Contains(SubCommandsWithoutOption, token);
        }

        private static bool Contains(IReadOnlyList<string> names, string token)
        {
            return names.Any(name => Same(name, token));
        }

        private static bool Same(string left, string right)
        {
            return left.Equals(right, StringComparison.OrdinalIgnoreCase);
        }
    }
}
