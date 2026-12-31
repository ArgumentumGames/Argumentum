using System;
using System.IO;
using System.Threading;
using Argumentum.AssetConverter;
using FluentAssertions;
using Spectre.Console;
using Xunit;

namespace Argumentum.AssetConverter.Tests.Utility
{
    /// <summary>
    /// Regression tests for issue #630: a message containing square brackets (e.g. the
    /// <c>[HARVEST-FAILURE]</c> marker emitted by the #614 per-set resilience path) was fed
    /// unescaped to Spectre.Console markup rendering. The StyleParser then threw
    /// <c>InvalidOperationException("Could not find color or style 'HARVEST-FAILURE'")</c>
    /// from inside the resilience catch block, killing the whole run instead of degrading
    /// gracefully.
    ///
    /// Two guarantees are pinned here:
    ///  (1) bracketed messages render literally (Markup.Escape on every console path), and
    ///  (2) Logger.Log never throws on any rendering failure (plain-text fallback), because
    ///      #614 calls it from catch paths where a throw is fatal to the run.
    /// </summary>
    // The capture swaps process-wide state. A normal named collection only serializes its own
    // members; this collection must run alone relative to every other xUnit collection.
    [CollectionDefinition(Name, DisableParallelization = true)]
    public class LoggerConsoleCaptureCollection
    {
        public const string Name = "LoggerConsoleCapture";
    }

    internal static class ConsoleCaptureWitness
    {
        internal static readonly ManualResetEventSlim CaptureStarted = new(false);
        internal static readonly ManualResetEventSlim Written = new(false);
        internal const string Marker = "P23-116-PARALLEL-CONSOLE-WRITE";
    }

    [Collection(LoggerConsoleCaptureCollection.Name)]
    public class LoggerMarkupSafetyTests
    {
        /// <summary>
        /// Routes AnsiConsole to a plain StringWriter for the duration of a test so output can
        /// be asserted, then restores the previous console.
        /// </summary>
        private static string CaptureConsole(Action action)
        {
            var writer = new StringWriter();
            var console = AnsiConsole.Create(new AnsiConsoleSettings
            {
                Ansi = AnsiSupport.No,
                ColorSystem = ColorSystemSupport.NoColors,
                Interactive = InteractionSupport.No,
                Out = new AnsiConsoleOutput(writer),
            });
            var previous = AnsiConsole.Console;
            AnsiConsole.Console = console;
            try
            {
                action();
            }
            finally
            {
                AnsiConsole.Console = previous;
            }
            return writer.ToString();
        }

        [Fact]
        public void Capture_DoesNotIncludeOutputFromAnotherCollection()
        {
            var output = CaptureConsole(() =>
            {
                ConsoleCaptureWitness.CaptureStarted.Set();
                // The other collection may run before or after this one, but never concurrently.
                ConsoleCaptureWitness.Written.Wait(TimeSpan.FromSeconds(1));
                AnsiConsole.WriteLine("capture-own-output");
            });
            output.Should().Contain("capture-own-output");
            output.Should().NotContain(ConsoleCaptureWitness.Marker);
        }

        [Fact]
        public void Log_Problem_WithHarvestFailureMarker_DoesNotThrow_AndRendersLiterally()
        {
            // Exact shape emitted by HarvestManager's #614 resilience path.
            var message = "[HARVEST-FAILURE] Card set 'FallaciesTarot' / 'fr' failed and was skipped: boom";

            string output = null!;
            var act = () => { output = CaptureConsole(() => Logger.Log(message, MessageType.Problem)); };

            act.Should().NotThrow("a bracketed failure marker must not be parsed as Spectre style markup (#630)");
            output.Should().Contain("[HARVEST-FAILURE]", "the marker must survive rendering literally for log greppability");
        }

        [Theory]
        [InlineData(MessageType.Title)]
        [InlineData(MessageType.Problem)]
        [InlineData(MessageType.Instructions)]
        [InlineData(MessageType.Explanations)]
        [InlineData(MessageType.Warning)]
        [InlineData(MessageType.Success)]
        [InlineData(MessageType.Info)]
        public void Log_AnyMessageType_WithBracketedContent_DoesNotThrow(MessageType messageType)
        {
            // Brackets show up in real messages: failure markers, file paths, exception text,
            // Mustache/template fragments quoted in diagnostics.
            var message = "path [C:\\x] marker [HARVEST-FAILURE] template {{field}} style [bold red]";

            var act = () => CaptureConsole(() => Logger.Log(message, messageType));

            act.Should().NotThrow($"no console rendering path may propagate for {messageType} (#630)");
        }

        [Fact]
        public void Log_InvalidMessageType_StillThrowsArgumentOutOfRange()
        {
            // The render-failure fallback must not swallow the guard clause for invalid enums.
            var act = () => CaptureConsole(() => Logger.Log("x", (MessageType)999));

            act.Should().Throw<ArgumentOutOfRangeException>();
        }

        [Fact]
        public void LogException_WithBracketsInExceptionMessage_DoesNotThrow()
        {
            var ex = new InvalidOperationException("outer [HARVEST-FAILURE]",
                new IOException("inner [bold red] not-a-style"));

            var act = () => CaptureConsole(() => Logger.LogException(ex));

            act.Should().NotThrow("exception messages routinely contain brackets and are rendered on failure paths");
        }
    }

    // Deliberately outside the exclusive collection. Before isolation this
    // writer can enter the captured console; the fixed collection prevents that overlap.
    public class ParallelConsoleWriterWitnessTests
    {
        [Fact]
        public void CaptureCollection_IsExclusive_AndUsedByCaptureTests()
        {
            var definition = Assert.IsType<CollectionDefinitionAttribute>(Assert.Single(
                typeof(LoggerConsoleCaptureCollection).GetCustomAttributes(typeof(CollectionDefinitionAttribute), false)));
            definition.DisableParallelization.Should().BeTrue("the process-wide console must not be swapped alongside other collections");
            var membership = Assert.Single(typeof(LoggerMarkupSafetyTests).GetCustomAttributesData(),
                attribute => attribute.AttributeType == typeof(CollectionAttribute));
            Assert.Single(membership.ConstructorArguments).Value.Should().Be(LoggerConsoleCaptureCollection.Name);
        }

        [Fact]
        public void Write_WhenCaptureIsActive()
        {
            if (ConsoleCaptureWitness.CaptureStarted.Wait(TimeSpan.FromSeconds(1)))
            {
                AnsiConsole.WriteLine(ConsoleCaptureWitness.Marker);
                ConsoleCaptureWitness.Written.Set();
            }
        }
    }
}
