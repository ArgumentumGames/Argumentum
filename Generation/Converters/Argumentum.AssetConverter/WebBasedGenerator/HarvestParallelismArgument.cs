using System;
using System.Collections.Generic;
using System.Globalization;

namespace Argumentum.AssetConverter
{
    /// <summary>
    /// Command-line lever for the parallelism of the CardPen harvest (#134, grain P23-89).
    ///
    /// The harvest runs two nested <c>Parallel.ForEachAsync</c> loops in
    /// <see cref="HarvestManager.HarvestImages"/> — over card sets, then over the languages of each
    /// set — whose degrees come from <see cref="WebBasedGeneratorConfig.MaxDegreeOfParallelismCardpen"/>
    /// (default 3) and <see cref="WebBasedGeneratorConfig.MaxDegreeOfParallelismCardpenTranslations"/>
    /// (default 2). Until this grain the only way to lower them for one pass was to edit C#: the
    /// P23-96 run used a local edit ("récolte en série (parallélisme 1 / 1)").
    /// <see cref="OptionName"/> makes that a command-line decision, with the defaults unchanged.
    ///
    /// Grammar: <c>--harvest-parallelism &lt;card sets&gt; &lt;languages&gt;</c>, both whole numbers
    /// &gt;= 1, on the normal pipeline run only (no sub-command of <c>Program.Main</c> harvests:
    /// <see cref="CommandLineVocabulary"/> refuses the option after them, and any misspelling of its
    /// name on the normal run). Anything the grammar does not accept —
    /// missing or extra operand, non-digit, zero, glued spelling <c>--harvest-parallelism=1</c>,
    /// repeated option — fails closed: <see cref="TryParse"/> reports the defect and <c>Program</c>
    /// stops the run with exit code 1 before any configuration file is written. A silent fall-back
    /// to 3 x 2 would start a browser harvest the operator believed they had serialised.
    /// </summary>
    public static class HarvestParallelismArgument
    {
        /// <summary>The option name, matched case-insensitively like the other command-line switches.</summary>
        public const string OptionName = "--harvest-parallelism";

        /// <summary>The accepted form, quoted in every error message and in the run's log line.</summary>
        public const string Usage = "--harvest-parallelism <card sets> <languages>";

        private const string Tag = "[harvest-parallelism]";

        /// <summary>
        /// Reads the option from the command line. Never throws and never guesses.
        /// <list type="bullet">
        /// <item>absent → <c>true</c>, <paramref name="setting"/> null, <paramref name="error"/> null:
        /// the configuration defaults stay in force;</item>
        /// <item>present and well formed → <c>true</c> and the setting;</item>
        /// <item>anything else → <c>false</c> and an error naming the defect and <see cref="Usage"/>.
        /// The caller must stop, not fall back.</item>
        /// </list>
        /// </summary>
        public static bool TryParse(IReadOnlyList<string> args, out HarvestParallelismSetting setting, out string error)
        {
            setting = null;
            error = null;
            if (args == null || args.Count == 0)
            {
                return true;
            }

            var optionAt = -1;
            for (var i = 0; i < args.Count; i++)
            {
                var token = args[i];
                if (token == null)
                {
                    continue;
                }
                if (token.Equals(OptionName, StringComparison.OrdinalIgnoreCase))
                {
                    if (optionAt >= 0)
                    {
                        error = Malformed($"'{OptionName}' is given more than once.");
                        return false;
                    }
                    optionAt = i;
                }
                else if (token.StartsWith(OptionName, StringComparison.OrdinalIgnoreCase))
                {
                    // A glued or extended spelling (--harvest-parallelism=1, --harvest-parallelism-x)
                    // is a near miss, not another option: ignoring it would run with the defaults.
                    error = Malformed($"'{token}' is not a recognised spelling of '{OptionName}' — the two values follow as separate arguments.");
                    return false;
                }
            }

            if (optionAt < 0)
            {
                return true; // absent: defaults stay in force
            }

            var operands = new List<string>();
            for (var i = optionAt + 1; i < args.Count; i++)
            {
                var token = args[i] ?? string.Empty;
                if (token.StartsWith("--", StringComparison.Ordinal))
                {
                    break; // next option: the operands of this one are complete
                }
                operands.Add(token);
            }

            if (operands.Count != 2)
            {
                error = Malformed($"'{OptionName}' expects exactly two operands, found {operands.Count}.");
                return false;
            }

            if (!TryReadDegree(operands[0], "card sets", out var cardSets, out var cardSetsError))
            {
                error = Malformed(cardSetsError);
                return false;
            }
            if (!TryReadDegree(operands[1], "languages", out var languages, out var languagesError))
            {
                error = Malformed(languagesError);
                return false;
            }

            setting = new HarvestParallelismSetting(cardSets, languages);
            return true;
        }

        /// <summary>
        /// Throwing form of <see cref="TryParse"/>: null when the option is absent, the setting when
        /// it is well formed, an <see cref="ArgumentException"/> carrying the usage otherwise.
        /// </summary>
        public static HarvestParallelismSetting Parse(IReadOnlyList<string> args)
        {
            if (!TryParse(args, out var setting, out var error))
            {
                throw new ArgumentException(error, nameof(args));
            }
            return setting;
        }

        /// <summary>
        /// The degrees the harvest's two loops will actually use for this configuration — the single
        /// place where <see cref="WebBasedGeneratorConfig.EnableParallelism"/> combines with the two
        /// degrees (1 x 1 when it is false). Both loops and the run's log line read this method, so
        /// what the run announces is what it does.
        /// </summary>
        public static (int cardSets, int languages) EffectiveDegrees(WebBasedGeneratorConfig config)
        {
            if (config == null)
            {
                throw new ArgumentNullException(nameof(config));
            }
            return config.EnableParallelism
                ? (config.MaxDegreeOfParallelismCardpen, config.MaxDegreeOfParallelismCardpenTranslations)
                : (1, 1);
        }

        /// <summary>
        /// One greppable log line stating the effective degrees and where they come from.
        /// </summary>
        public static string Describe(WebBasedGeneratorConfig config, bool fromCommandLine)
        {
            var (cardSets, languages) = EffectiveDegrees(config);
            var origin = fromCommandLine
                ? $"from {OptionName}"
                : $"defaults, no {OptionName} argument";
            var line = $"{Tag} {cardSets} x {languages} (card sets x languages) — {origin}";
            if (!config.EnableParallelism)
            {
                line += " — EnableParallelism is false: the harvest runs serially whatever the degrees";
            }
            return line;
        }

        private static bool TryReadDegree(string text, string name, out int value, out string error)
        {
            error = null;
            // Digits only: NumberStyles.None refuses a sign, a decimal point, whitespace and
            // thousands separators, so "+1", " 1", "1.0" and "1,0" are all rejected.
            if (!int.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out value))
            {
                error = $"'{text}' is not a whole number for {name}.";
                return false;
            }
            if (value < 1)
            {
                error = $"{name} must be at least 1, found {value}.";
                return false;
            }
            return true;
        }

        private static string Malformed(string detail)
        {
            return $"{detail} Expected: {Usage}, with two whole numbers >= 1.";
        }
    }

    /// <summary>
    /// The two degrees carried by a well-formed <c>--harvest-parallelism</c> argument
    /// (#134, grain P23-89).
    /// </summary>
    public sealed class HarvestParallelismSetting
    {
        public HarvestParallelismSetting(int cardSets, int languages)
        {
            if (cardSets < 1)
            {
                throw new ArgumentOutOfRangeException(nameof(cardSets), cardSets, "must be at least 1");
            }
            if (languages < 1)
            {
                throw new ArgumentOutOfRangeException(nameof(languages), languages, "must be at least 1");
            }
            CardSets = cardSets;
            Languages = languages;
        }

        /// <summary>Degree of the card-set loop (<see cref="WebBasedGeneratorConfig.MaxDegreeOfParallelismCardpen"/>).</summary>
        public int CardSets { get; }

        /// <summary>Degree of the per-card-set language loop (<see cref="WebBasedGeneratorConfig.MaxDegreeOfParallelismCardpenTranslations"/>).</summary>
        public int Languages { get; }

        /// <summary>
        /// Writes the two degrees into the configuration a harvest reads. The
        /// <see cref="WebBasedGeneratorConfig.EnableParallelism"/> switch is left untouched: it still
        /// wins at loop time (see <see cref="HarvestParallelismArgument.EffectiveDegrees"/>).
        /// </summary>
        public void ApplyTo(WebBasedGeneratorConfig config)
        {
            if (config == null)
            {
                throw new ArgumentNullException(nameof(config));
            }
            config.MaxDegreeOfParallelismCardpen = CardSets;
            config.MaxDegreeOfParallelismCardpenTranslations = Languages;
        }
    }
}