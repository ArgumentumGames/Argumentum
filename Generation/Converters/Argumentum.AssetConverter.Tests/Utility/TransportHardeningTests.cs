using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using FluentAssertions;
using Xunit;
using Xunit.Abstractions;

namespace Argumentum.AssetConverter.Tests.Utility
{
	/// <summary>
	/// #1296 — transport hardening of GetDocumentPayload / GetCardSetDocument.
	/// Before the fix: no HttpClient timeout (100 s .NET default), no retry on transient
	/// failures, unbounded WaitAsync on the per-host semaphore, and a null payload from a
	/// failed download dereferenced as a NullReferenceException in CardSetInfo. A WAN blip
	/// of a few minutes cost 56 CardSets on 2026-09-06. These tests pin the new contract:
	/// transient failures are retried through, permanent ones fail fast without retry, and
	/// a failed CardSet download throws an error naming the URL and the DataSet.
	/// </summary>
	public class TransportHardeningTests
	{
		/// <summary>
		/// #2499 (correctif a): where an attempt ABSENT from the bench is named when the run stays
		/// GREEN — the test's own output, read in a TRX or with
		/// <c>dotnet test --logger "console;verbosity=detailed"</c>. A failure message carries the
		/// name as well; a green test has no failure message.
		/// </summary>
		private readonly ITestOutputHelper _output;

		public TransportHardeningTests(ITestOutputHelper output)
		{
			_output = output;
		}

		/// <summary>
		/// #2499 (counter-review of #2555, C2): two delays — exactly the budget the persistent-503
		/// test allows. The recovering test then succeeds on its LAST authorised attempt (initial
		/// + 2 retries), so a retry budget shortened by one fails BOTH retry tests; with three
		/// delays it kept one of margin and stayed green under that mutation.
		/// </summary>
		private static readonly TimeSpan[] FastDelays = { TimeSpan.FromMilliseconds(20), TimeSpan.FromMilliseconds(20) };

		/// <summary>
		/// #2499 (P24-105): 30 iterations of the exception-path witness below, to keep it
		/// deterministic — the bench's own habit (50, then 30 iterations, #2555). Driven by the
		/// test itself, never by a build-server retry.
		/// </summary>
		private const int ExceptionWitnessIterations = 30;
		/// <summary>
		/// P24-108: the hold the server places between reading a request and committing to answer
		/// it, in the provoked controls below. A FLOOR, never a ceiling: a control asserts that a
		/// reading is at least this long, and nothing about how much longer it may be — that part
		/// belongs to the runner (P24-106).
		/// </summary>
		private static readonly TimeSpan ServerHold = TimeSpan.FromMilliseconds(300);

		/// <summary>
		/// P24-108: how long the provoked control of the slot wait keeps the slot held AFTER the
		/// observed call has begun to wait for it. Same nature as <see cref="ServerHold"/>.
		/// </summary>
		private static readonly TimeSpan SlotHold = TimeSpan.FromMilliseconds(300);

		/// <summary>
		/// P24-108: blockers queued on the thread pool BEYOND its thread count, in the provoked
		/// control of the pool reading. The pool runs one blocker per thread and the gate is closed,
		/// so this many stay queued — whatever the runner's speed — until the control opens the
		/// gate. Only threads the pool injects meanwhile can start them, one blocker per thread.
		/// </summary>
		private const int BlockersBeyondCapacity = 32;

		/// <summary>
		/// P24-108: the pending-work reading the control asserts at the end of the attempt — a
		/// quarter of <see cref="BlockersBeyondCapacity"/>: the floor breaks if the pool starts 24
		/// of the 32 extra blockers before the reading is taken.
		/// </summary>
		private const int PendingFloorAtEnd = 8;

		/// <summary>
		/// #2499 (P24-108, suite): how long the bench waits for the head of a request on an accepted
		/// connection before giving that connection up. The server must OUTLIVE the client's own
		/// budget: the client abandons an attempt after <c>UtilityExtensions.HttpDownloadTimeout</c>
		/// (30 s), so a server that gives up earlier closes a connection the client is still writing
		/// on. The request is then never read, the scripted queue is not consumed, and every later
		/// attempt lands on the wrong entry — measured on CI on 2026-12-12 (run 48994990627, Release
		/// leg, head 843c473c): 5 688 ms of silence on an accepted connection, then two drops where
		/// a drop and an answer were scripted, and the iteration red on a null payload. The bench's
		/// previous 5 s was BELOW that window; the margin covers the scheduling delay between the
		/// client's write and the server's read.
		/// </summary>
		private static readonly TimeSpan ServerPatience = UtilityExtensions.HttpDownloadTimeout + TimeSpan.FromSeconds(5);

		/// <summary>
		/// #2499 (correctif a): how many attempts ABSENT from the bench one run tolerates — at most
		/// ONE, over the 30 iterations of the exception-path witness. An absent attempt is one the
		/// client announced and of which the bench read no request: the client (the runner) stalled,
		/// the transport did what it is for. The ceiling is what keeps a production defect visible:
		/// without it, a defect that keeps the FIRST attempt from the network on every call would pass
		/// green, the client waiting out its 30 s budget and succeeding on the following attempts.
		/// One absence is a rare stall of the runner; two in one run is no longer a stall.
		/// </summary>
		private const int AbsentAttemptCeiling = 1;

		/// <summary>
		/// #2499 (correctif a): the attempts a call against a per-attempt script must announce — the
		/// initial attempt and the two retries <see cref="FastDelays"/> allows.
		/// </summary>
		private static readonly int[] ExpectedAttempts = { 1, 2, 3 };

		/// <summary>
		/// P24-105 (angle mort relevé dans #2555, #458): the four tests above all reach a STATUS CODE,
		/// so they only exercise the <c>retryIndex &lt; retryDelays.Length</c> predicate of the
		/// status branch. No test produced an exception before 2026-12-08: on the catch branch,
		/// <c>retryIndex &gt;= retryDelays.Length</c> was free to change to <c>&gt;</c> with the
		/// whole class still green (replayed on this bench before these two tests existed).
		/// The witness produces the exception WITHOUT waiting for the HttpClient timeout (30 s per
		/// attempt): the server accepts the connection, reads the request and drops the socket
		/// without writing a byte, so the client sees <see cref="System.Net.Http.HttpRequestException"/>
		/// in milliseconds — no assertion measures that duration any more: P24-106 replaced it with a
		/// server-side count, and the P24-108 trace carries the fact into the failure message. The
		/// guard is the same in every test of this class since P24-106: it counts what the server
		/// answered, never how long the call took.
		/// No production code changes; the delay is injected, as the bench already does.
		/// Measured on the mutants, 2026-12-08 (explicit build, then --no-build, DLL freshness checked):
		/// <c>&gt;=</c> → <c>&gt;</c> is killed by the persistent-drop test below
		/// (IndexOutOfRangeException on the last attempt), and THIS test stays green on it — a
		/// budget consumed one attempt too early still reaches the successful third attempt here,
		/// because the dropped connections cost no budget-visible status. One retry fewer
		/// (<c>retryDelays.Length - 1</c>) turns THIS test red, as it must: the last authorised
		/// attempt is then a dropped connection. This test pins the recovery (the exception branch
		/// is retried through to a payload), not the give-up count.
		/// <c>&gt;=</c> → <c>==</c> stays GREEN on the whole class (measured): on the drop path the
		/// mutated predicate is true exactly when the unmutated one was. That hole is named here
		/// rather than left to be rediscovered; closing it is not part of P24-105, whose declared
		/// target is <c>&gt;=</c> → <c>&gt;</c>.
		/// <para>
		/// #2499 (correctif a, 2026-12-13): the script is indexed on the ATTEMPT NUMBER the client
		/// announces, no longer on the order in which the bench reads requests. Four occurrences on
		/// CI (2026-12-08 05:42Z and 17:56Z, 2026-12-12 16:05Z and 18:21Z) share one shape: the
		/// runner stalls, one attempt reaches the bench late or never, the read-order script shifts
		/// by one entry, and the attempt that should have been answered is dropped. The production
		/// client announces every attempt before it connects (the observer's
		/// <c>OnAttemptStarted</c>), so the bench now plays entry n for attempt n: an attempt that
		/// does not arrive consumes nothing. The iteration affirms THREE attempts announced by the
		/// client and a payload on the last one. An attempt the bench never read is ABSENT: it is
		/// named with the readings of the probe, and at most <see cref="AbsentAttemptCeiling"/> is
		/// tolerated per run. What changed in the assertions: <c>requests == 3</c> no longer holds
		/// when an attempt is absent, so the count is read from the bench's ledger of the call, and
		/// the total is reconciled with the raw counter after the loop.
		/// </para>
		/// </summary>
		[Fact]
		public async Task GetDocumentPayload_RetriesDroppedConnection_AndSucceedsOnLastAuthorisedAttempt()
		{
			var server = new FlakyServer();
			try
			{
				await RunDroppedConnectionWitness(server, ExceptionWitnessIterations);
			}
			finally
			{
				server.Dispose();
			}
		}

		/// <summary>
		/// #2499 (correctif a): the BODY of the witness above — its loop and its assertions, run against
		/// the bench it is given. The witness calls it with <see cref="ExceptionWitnessIterations"/>
		/// calls and no provocation; the control below calls it with three calls and one provoked
		/// absence per call, which is how the ceiling is seen to be applied by the RUN, not only by
		/// the helper it calls. The bench is the caller's: a provocation is set on it beforehand.
		/// </summary>
		private async Task RunDroppedConnectionWitness(FlakyServer server, int iterations)
		{
			// >= → > makes the LAST authorised attempt fall into the retry branch when every attempt
			// drops; the persistent-drop test below is the one that turns red on it (measured).
			// An iteration outcome is recorded and asserted AFTER the loop, and an exception from
			// the production call is itself an iteration failure: a failure that surfaces as an
			// exception mid-loop must not leave the remaining assertions unrun and unnoticed.
			//
			// Behaviours are indexed on the ATTEMPT NUMBER the client announces — not on the order in
			// which the bench reads requests, and not on the absolute request number: a predicate
			// like "n < 3" would drop two connections for the whole lifetime of the server, not two
			// per call (measured on the same draft: the 2nd iteration made 1 request), and a
			// read-order queue shifts by one entry as soon as an attempt reaches the bench late or
			// never (four occurrences on CI, #2499). The same script — attempts 1 and 2 dropped,
			// attempt 3 answered 200 — is replayed for each call.
			var worst = TimeSpan.Zero;
			DownloadTrace? worstTrace = null;
			var verdicts = new List<string?>();
			// #2499 (correctif a): every attempt ABSENT from the bench, named — the ceiling after
			// the loop reads this list, and a failure message quotes it.
			var absent = new List<string>();
			var reads = 0;
			for (var i = 1; i <= iterations; i++)
			{
				server.ReplayPerAttempt(FlakyServer.Drop(), FlakyServer.Drop(), FlakyServer.Answer(200, "{\"name\":\"ok\"}"));
				var elapsed = TimeSpan.Zero;
				DocumentPayload? payload = null;
				Exception? failure = null;
				// #2499 (P24-108): one trace per call. NOT a warm-up call: the bench's sequence is
				// unchanged, the trace only listens — and the first iteration is the one the two CI
				// occurrences hit, so it must carry the instrument from the very first attempt.
				var trace = new DownloadTrace();
				// #2499 (P24-119): the trace carries the probe — every reading of this test
				// lands in the failure message, next to the client-side clock. One probe per call
				// (correctif a): an absent attempt is named with the readings of its own call.
				using var probe = new AttemptProbe(server.AcceptThreadStatus, () => server.ConnectionCount);
				trace.AttachProbe(probe);
				try
				{
					(payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays, new AnnouncingObserver(trace, server)));
				}
				catch (Exception ex)
				{
					failure = ex;
				}
				var ledger = server.Ledger;
				var probeText = probe.Describe();
				reads += ledger.ReadAttempts.Count;
				var verdict = JudgeCall($"iteration {i}", ledger, payload, failure, server, elapsed, trace, probeText, absent);
				verdicts.Add(verdict);
				if (elapsed > worst)
				{
					worst = elapsed;
					worstTrace = trace;
				}
			}
			if (absent.Count > 0)
			{
				// A tolerated absence leaves the run green: this is where its name can still be read.
				_output.WriteLine(string.Join(Environment.NewLine, absent));
			}
			var report = Report(server, worst, worstTrace);
			verdicts.Where(v => v is not null).Should().BeEmpty(
				$"{iterations} iterations of drop, drop, answer-on-the-last-authorised-attempt, each judged on the " +
				$"attempts the CLIENT announced ({report})");
			// #2499 (correctif a): the ceiling. Absent from the bench: nothing to tolerate here.
			AbsentAttemptsBeyondCeiling(absent, $"{iterations} iterations ({report})").Should().BeNull();
			server.RequestCount.Should().Be(reads + server.LateReads + server.UnscriptedReads,
				$"{iterations} iterations; every request the bench read was booked to an attempt of its call — " +
				$"{reads} booked, {server.LateReads} read after their call ended, {server.UnscriptedReads} read for an attempt that " +
				$"already had its request — the raw counter and the ledger tell the same story ({report})");
			// One answer per iteration: the last authorised attempt is the only one that is answered.
			AssertNoAttemptLeftUnanswered(iterations, server, worst, worstTrace);
		}

		/// <summary>
		/// #2499 (correctif a), provoked control — the WITNESS applies the ceiling, not only the helper.
		/// The control below reads the ceiling's sentence from the helper, on a list it built itself;
		/// this one runs the body of the 30-iteration witness under a provoked absence on every call:
		/// three calls, three attempts absent, each call as expected on its own — and the run must
		/// refuse them. A witness that stopped calling the ceiling would stay green here, and let a
		/// defect that keeps the first attempt from the network on EVERY call pass green with it.
		/// The hold is a millisecond and no probe is attached: the absence is provoked, not found.
		/// The figures are literals, for the reason the control below gives.
		/// </summary>
		[Fact]
		public async Task DroppedConnectionWitness_RefusesASecondAttemptAbsentInTheSameRun()
		{
			var server = new FlakyServer { HoldUnread = attempt => attempt == 1 ? TimeSpan.FromMilliseconds(1) : TimeSpan.Zero };
			try
			{
				Func<Task> run = () => RunDroppedConnectionWitness(server, 3);
				var refusal = await run.Should().ThrowAsync<Xunit.Sdk.XunitException>()
					.WithMessage("*at most 1 attempt(s) absent from the bench per run*");
				refusal.Which.Message.Should().Contain("iteration 1, attempt #1 absent from the bench")
					.And.Contain("iteration 2, attempt #1 absent from the bench")
					.And.Contain("iteration 3, attempt #1 absent from the bench");
				server.PlayedAbsent.Should().Be(3, "the provocation ran once per call, on attempt #1");
			}
			finally
			{
				server.Dispose();
			}
		}

		/// <summary>
		/// #2499 (correctif a): the judgement of ONE call against a per-attempt script. Null when the
		/// call is as expected; otherwise the sentence that says what was not.
		/// What the judgement reads:
		/// <list type="bullet">
		/// <item>the attempts the CLIENT announced (the observer's OnAttemptStarted) — the transport's
		/// own count of what it did, independent of what the bench saw;</item>
		/// <item>the attempts whose request the BENCH read, in the order it read them — the script is
		/// played against them, so an attempt that never arrived consumes nothing;</item>
		/// <item>the payload — it must carry the answer on the last authorised attempt.</item>
		/// </list>
		/// Every attempt the client announced and the bench never read is ABSENT: it is named here,
		/// with the readings of the probe, whatever the verdict of the call.
		/// </summary>
		private static string? JudgeCall(
			string label,
			CallLedger ledger,
			DocumentPayload? payload,
			Exception? failure,
			FlakyServer server,
			TimeSpan elapsed,
			DownloadTrace trace,
			string probeText,
			List<string> absent)
		{
			var announced = string.Join(", ", ledger.Announced);
			var read = ledger.ReadAttempts.Count == 0 ? "none" : string.Join(", ", ledger.ReadAttempts);
			string Sentence(string what) =>
				$"{label}: {what} (announced by the client: [{announced}]; read by the bench, in order: [{read}]; " +
				$"absent: [{string.Join(", ", ledger.Absent)}]; {Report(server, elapsed, trace)}; probe: {probeText})";
			foreach (var attempt in ledger.Absent)
			{
				absent.Add(
					$"{label}, attempt #{attempt} absent from the bench — announced by the client, of which the bench read no request " +
					$"while it was in flight ({trace.Describe()}; probe: {probeText})");
			}
			if (failure is not null)
			{
				return Sentence($"the production call threw {failure.GetType().Name}: {failure.Message}");
			}
			if (!ledger.Announced.SequenceEqual(ExpectedAttempts))
			{
				return Sentence($"{ledger.Announced.Count} attempt(s) announced by the client, expected 3 — the initial attempt and 2 retries");
			}
			if (payload is null || !Encoding.UTF8.GetString(payload.Content).Contains("\"ok\""))
			{
				return Sentence(
					$"expected a payload on the 3rd (last authorised) attempt, got payload {(payload is null ? "null" : "non-null")}" +
					(ledger.Absent.Count == 0 ? string.Empty : $"; absent from the bench: [{string.Join(", ", ledger.Absent)}]"));
			}
			if (ledger.Absent.Contains(3))
			{
				return Sentence("attempt #3 is absent from the bench, yet a payload came back — the ledger and the client disagree");
			}
			var expectedReads = ExpectedAttempts.Where(a => !ledger.Absent.Contains(a)).ToArray();
			if (!ledger.ReadAttempts.SequenceEqual(expectedReads))
			{
				return Sentence($"the bench read attempts [{read}], expected [{string.Join(", ", expectedReads)}]");
			}
			return null;
		}

		/// <summary>
		/// #2499 (correctif a): the CEILING, as a sentence — null while at most
		/// <see cref="AbsentAttemptCeiling"/> attempt(s) were absent from the bench in one run, the
		/// sentence beyond it otherwise.
		/// The ceiling is what keeps a production defect visible. Without it, a defect that keeps the
		/// FIRST attempt from the network on every call would pass green: the client waits out its
		/// 30 s budget and succeeds on the following attempts, and the script — indexed on the attempt
		/// number — plays the answer to the attempt that did arrive. One absence is a stall of the
		/// runner; two in one run is not a stall.
		/// </summary>
		private static string? AbsentAttemptsBeyondCeiling(IReadOnlyList<string> absent, string context)
		{
			if (absent.Count <= AbsentAttemptCeiling)
			{
				return null;
			}
			return $"at most {AbsentAttemptCeiling} attempt(s) absent from the bench per run — more is a failure to reach the network " +
			       $"that stays visible ({context}); absent from the bench:{Environment.NewLine}  " +
			       string.Join($"{Environment.NewLine}  ", absent);
		}

		/// <summary>
		/// #2499 (P24-108, suite): the WITNESS of the CI occurrence of 2026-12-12 — a request that arrives
		/// on an accepted connection long after the bench used to give up.
		/// The bench's scripted queue is indexed on the requests it READS. A request the bench never
		/// reads therefore consumes nothing, and every later attempt lands one entry too early: the
		/// attempt that should have been answered is dropped instead. Measured on CI: two drops
		/// where a drop and an answer were scripted, and the iteration red on a null payload.
		/// The witness drives that mechanism with a raw socket — the production client always writes
		/// its request immediately, so it cannot produce a late request by itself.
		/// RED without the fix (the bench gives up at 5 s: the late request is never read, the queue
		/// shifts, the third attempt gets a drop), GREEN with it (the bench waits out the client's
		/// budget, the queue stays aligned, the third attempt gets the scripted answer).
		/// The three waits are what makes the ORDER deterministic: each request is written only
		/// after the bench has read the previous one, whatever the machine's speed.
		/// <para>
		/// #2499 (correctif a): this witness keeps the read-order queue (<see cref="FlakyServer.Replay"/>),
		/// because a raw socket announces no attempt. The tests that drive the production client now
		/// script by attempt number (<see cref="FlakyServer.ReplayPerAttempt"/>): there a request the
		/// bench never reads consumes nothing and shifts no later entry — the witness of the
		/// occurrence of 2026-12-12 remains the record of what the read-order queue did on CI.
		/// </para>
		/// </summary>
		[Fact]
		public void FlakyServer_ReadsARequestThatArrivesLate_AndKeepsTheScriptAligned()
		{
			var server = new FlakyServer();
			server.Replay(FlakyServer.Drop(), FlakyServer.Drop(), FlakyServer.Answer(200, "{\"name\":\"ok\"}"));
			try
			{
				// 1. A client that connects now and writes its request later — the CI shape.
				var late = OpenRawConnection(server.Port);
				Thread.Sleep(TimeSpan.FromSeconds(6));
				var lateWritten = TryWriteRequest(late, server.Port);
				WaitUntil(() => server.RequestCount >= 1, TimeSpan.FromSeconds(10)).Should().BeTrue(
					$"a request written 6 s after the connection was accepted is read like any other " +
					$"({server.Describe()}; written on the wire: {lateWritten})");

				// 2. The two attempts that follow, written at once.
				var second = OpenRawConnection(server.Port);
				TryWriteRequest(second, server.Port);
				WaitUntil(() => server.RequestCount >= 2, TimeSpan.FromSeconds(10)).Should().BeTrue(
					$"the second request is read ({server.Describe()})");
				var third = OpenRawConnection(server.Port);
				TryWriteRequest(third, server.Port);
				WaitUntil(() => server.RequestCount >= 3, TimeSpan.FromSeconds(10)).Should().BeTrue(
					$"the third request is read ({server.Describe()})");
				var thirdResponse = ReadRawResponse(third);

				server.RequestCount.Should().Be(3,
					$"the late request counts like any other — the queue is indexed on the requests READ, " +
					$"so a request the bench never reads shifts every later attempt ({server.Describe()})");
				server.AnsweredCount.Should().Be(1,
					$"only the third scripted entry is an answer ({server.Describe()})");
				thirdResponse.Should().Contain("200 OK",
					$"the third attempt gets the scripted answer, not a drop — the queue did not shift ({server.Describe()})");
			}
			finally
			{
				server.Dispose();
			}
		}

		/// <summary>
		/// #2499 (P24-108, suite): the CONTROL of the expiry record. An instrument that reports "no
		/// connection expired" says nothing unless something can make one expire: the bench's
		/// patience is shortened to provoke exactly that, and the record must name the connection
		/// and the wait that preceded it.
		/// </summary>
		[Fact]
		public void FlakyServer_RecordsAConnectionThatExpiresBeforeAnyRequest()
		{
			var server = new FlakyServer { ReceiveTimeout = TimeSpan.FromSeconds(1) };
			try
			{
				var idle = OpenRawConnection(server.Port);
				Thread.Sleep(TimeSpan.FromSeconds(3));

				server.ExpiredConnectionCount.Should().Be(1,
					$"a connection accepted and never written on is closed by the bench, and the record says so ({server.Describe()})");
				server.Expiries.Should().HaveCount(1, "one connection expired, one record");
				var expiry = server.Expiries[0];
				expiry.ConnectionNumber.Should().Be(1, "the first connection accepted is the one that expired");
				expiry.WaitedFor.Should().BeGreaterThanOrEqualTo(TimeSpan.FromSeconds(1),
					"the bench waited its whole patience before giving the connection up");
				idle.Dispose();
			}
			finally
			{
				server.Dispose();
			}
		}

		/// <summary>
		/// #2499 (P24-108, suite): a raw client, so a request can be written LATE. The production client
		/// always writes its request immediately, which is why the CI occurrence could not be
		/// reproduced by it.
		/// </summary>
		private static TcpClient OpenRawConnection(int port)
		{
			var client = new TcpClient();
			client.Connect(IPAddress.Loopback, port);
			client.ReceiveTimeout = 5000;
			client.SendTimeout = 5000;
			return client;
		}

		/// <summary>
		/// #2499 (P24-108, suite): writes one request; false when the bench had already closed the
		/// connection — that is the failure the witness reproduces, not an error of the witness.
		/// </summary>
		private static bool TryWriteRequest(TcpClient client, int port)
		{
			try
			{
				var request = Encoding.ASCII.GetBytes(
					$"GET / HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n");
				var stream = client.GetStream();
				stream.Write(request, 0, request.Length);
				stream.Flush();
				return true;
			}
			catch (Exception)
			{
				return false;
			}
		}

		/// <summary>
		/// #2499 (P24-108, suite): reads whatever the bench answered; empty when the connection was reset
		/// (the attempt was dropped) — the assertions read that difference.
		/// </summary>
		private static string ReadRawResponse(TcpClient client)
		{
			var buffer = new byte[4096];
			var response = new StringBuilder();
			try
			{
				var stream = client.GetStream();
				int read;
				while ((read = stream.Read(buffer, 0, buffer.Length)) > 0)
				{
					response.Append(Encoding.ASCII.GetString(buffer, 0, read));
				}
			}
			catch (Exception)
			{
				// a reset connection: the attempt was dropped
			}
			return response.ToString();
		}

		[Fact]
		public async Task GetDocumentPayload_ReturnsNull_WhenEveryConnectionDrops()
		{
			// Every attempt drops: the call must return null after exactly 3 attempts, swallowing
			// the transport exception — never throwing it. No try/catch in this test: any exception
			// from the production code is a defect and xUnit reports it, instead of an assertion
			// that would quietly pass on the wrong branch. Measured 2026-12-08: this is the test
			// that turns >= → > red (IndexOutOfRangeException on the last attempt).
			var server = new FlakyServer(_ => (503, "unavailable"), _ => true);
			try
			{
				var trace = new DownloadTrace();
				var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays, trace));

				payload.Should().BeNull("a persistent connection drop must surface as null, not as an exception");
				server.RequestCount.Should().Be(3,
					$"initial attempt + 2 retries, then give up ({Report(server, elapsed, trace)})");
				server.ConnectionCount.Should().Be(3, $"one connection per attempt ({Report(server, elapsed, trace)})");
				// No answer at all: every attempt is dropped by design. A count of 1 or more here would
				// mean the drop path answered something — a different bench, not this contract.
				AssertNoAttemptLeftUnanswered(0, server, elapsed, trace);
			}
			finally
			{
				server.Dispose();
			}
		}

		[Fact]
		public async Task GetDocumentPayload_RetriesTransient503_AndSucceeds()
		{
			using var server = new FlakyServer(n => n < 3 ? (503, "unavailable") : (200, "{\"name\":\"ok\"}"));

			var trace = new DownloadTrace();
			var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays, trace));

			payload.Should().NotBeNull($"the third attempt succeeds — it is the last one the budget authorises ({Report(server, elapsed, trace)})");
			Encoding.UTF8.GetString(payload.Content).Should().Contain("\"ok\"");
			server.RequestCount.Should().Be(3, $"the transient 503s are retried through ({Report(server, elapsed, trace)})");
			// Three attempts read, three committed answers — 503, 503, 200.
			AssertNoAttemptLeftUnanswered(3, server, elapsed, trace);
		}

		[Fact]
		public async Task GetDocumentPayload_ReturnsNull_WhenTransientFailurePersistsAfterAllRetries()
		{
			using var server = new FlakyServer(_ => (503, "unavailable"));

			var trace = new DownloadTrace();
			var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays, trace));

			payload.Should().BeNull("a persistent failure must surface as null, not as an exception");
			server.RequestCount.Should().Be(3,
				$"initial attempt + 2 retries, then give up — {Report(server, elapsed, trace)} (a request on a connection that never arrived means the client timed out before reaching the server)");
			// The C1 witness, now load-independent: three 503s answered. If the third attempt had been
			// read and left unanswered, the payload would still be null and RequestCount still 3 — only
			// this count separates the give-up branch from an expiry.
			AssertNoAttemptLeftUnanswered(3, server, elapsed, trace);
		}

		[Fact]
		public async Task GetDocumentPayload_DoesNotRetry_Permanent404()
		{
			using var server = new FlakyServer(_ => (404, "not found"));

			var trace = new DownloadTrace();
			var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(new[] { TimeSpan.FromSeconds(30) }, trace));

			payload.Should().BeNull();
			server.RequestCount.Should().Be(1, $"404 is permanent — a retry would only add a 30 s delay before the same verdict ({Report(server, elapsed, trace)})");
			AssertNoAttemptLeftUnanswered(1, server, elapsed, trace);
		}

		[Fact]
		public async Task GetCardSetDocument_FailedDownload_ThrowsNamingCardSetAndUrl()
		{
			using var server = new FlakyServer(_ => (404, "not found"));
			// P24-108: GetCardSetDocument has no observer parameter — its signature is public and
			// unchanged — so the trace reaches the download through the internal property.
			var trace = new DownloadTrace();
			var cardSetInfo = new CardSetInfo
			{
				DataSet = KnownCardSets.Scenarii,
				JsonFilePathDebug = server.Url + "template.json",
					DownloadObserver = trace,
				JsonFilePathRelease = server.Url + "template.json"
			};
			var config = new AssetConverterConfig
			{
				ForceDebugParams = true,
				WebBasedGeneratorConfig = new WebBasedGeneratorConfig()
			};

			// Counter-review of #2555 (2026-12-07): the duration is read in a finally. The call is
			// expected to throw here, and a duration taken only after a successful await stays at
			// zero on this test — the one where an expiry is the most invisible (404: a single request
			// expected, no retry count to catch it): same exception, same message, and a duration
			// of zero handed to the guard.
			var elapsed = TimeSpan.Zero;
			var act = async () =>
			{
				var stopwatch = Stopwatch.StartNew();
				try
				{
					await cardSetInfo.GetCardSetDocument(config);
				}
				finally
				{
					stopwatch.Stop();
					elapsed = stopwatch.Elapsed;
				}
			};

			(await act.Should().ThrowAsync<InvalidOperationException>())
				.WithMessage($"*{KnownCardSets.Scenarii}*{server.Url}template.json*");
			AssertNoAttemptLeftUnanswered(1, server, elapsed, trace);
		}

		// ─────────────────────────────────────────────────────────────────────────────────────
		// #2499 (P24-108) — the provoked controls of the trace. The trace is carried in the failure
		// message of every other test of this class, so there it is read only once something went
		// wrong. These controls prove, by provoking each fact the trace names, that the instrument
		// sees what it names. Each asserts only what its provocation FORCES — a lower bound, or an
		// order between two instants of one exchange read on one clock — or what is pure logic over
		// the trace's own records; never a duration the runner decides (P24-106). None of them warms
		// anything up for the other tests: the order inside a class is not guaranteed, and each
		// control runs against its own server.
		// ─────────────────────────────────────────────────────────────────────────────────────
		/// <summary>
		/// #2499 (P24-108), provoked control — the attempt boundaries and the server-side acceptance
		/// hours. The server answers request #1 at once with a 503 (the call retries) and HOLDS
		/// request #2 for <see cref="ServerHold"/> between the moment it reads it and the moment it
		/// commits to answer it. What the provocation forces:
		/// <list type="bullet">
		/// <item>the second attempt lasts at least the hold — its duration is read where it claims to
		/// be: from before the request leaves to after the response is held;</item>
		/// <item>on the server's own record, request #2 is answered at least the hold after it was
		/// read;</item>
		/// <item>the two clocks tell one story. Each inequality is an order of cause and effect: no
		/// request is read before the client began its attempt, none is answered after the client
		/// ended it, and request #2 reaches the server only after request #1 was answered. Client and
		/// server read the same system clock; a backwards step of that clock during the exchange is
		/// the one thing that would break the order, and it would break nothing else in this
		/// suite;</item>
		/// <item>the "worst moment" is the longest attempt — here the held one, not the first.</item>
		/// </list>
		/// No upper bound anywhere: how long the exchange takes beyond the hold is the runner's
		/// business (P24-106).
		/// </summary>
		[Fact]
		public async Task DownloadTrace_ProvokedHold_ShowsWhereTheTimeWent()
		{
			var holds = 0;
			using var server = new FlakyServer(n => n == 1 ? (503, "unavailable") : (200, "{\"name\":\"ok\"}"))
			{
				HoldBeforeAnswering = n =>
				{
					if (n != 2)
					{
						return TimeSpan.Zero;
					}
					holds++;
					return ServerHold;
				}
			};

			var trace = new DownloadTrace();
			var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays, trace));

			holds.Should().Be(1, $"the provocation ran exactly once, on request #2 ({Report(server, elapsed, trace)})");
			payload.Should().NotBeNull($"the second attempt is answered ({Report(server, elapsed, trace)})");
			var attempts = trace.Attempts;
			attempts.Select(a => a.Attempt).Should().Equal(new[] { 1, 2 }, $"two attempts ({Report(server, elapsed, trace)})");
			attempts.Select(a => a.StatusCode).Should().Equal(new int?[] { 503, 200 }, $"a 503, then a 200 ({Report(server, elapsed, trace)})");
			var acceptances = server.Acceptances;
			acceptances.Select(a => a.RequestNumber).Should().Equal(new[] { 1, 2 },
				$"two requests read, in order ({Report(server, elapsed, trace)})");
			acceptances.Should().OnlyContain(a => a.AnsweredAtUtc.HasValue, $"both were answered ({Report(server, elapsed, trace)})");
			var first = attempts[0];
			var second = attempts[1];
			var firstAcceptance = acceptances[0];
			var secondAcceptance = acceptances[1];

			// 1. The duration of the held attempt is read where it claims to be.
			second.Duration.Should().BeGreaterThanOrEqualTo(ServerHold,
				$"attempt #2 contains the hold the server placed in it ({Report(server, elapsed, trace)})");
			(secondAcceptance.AnsweredAtUtc - secondAcceptance.ReadAtUtc).GetValueOrDefault().Should().BeGreaterThanOrEqualTo(ServerHold,
				$"on the server's record too, request #2 is answered at least the hold after it was read ({Report(server, elapsed, trace)})");

			// 2. One clock, one story.
			first.StartedAtUtc.Should().BeOnOrBefore(first.EndedAtUtc, $"attempt #1 ({Report(server, elapsed, trace)})");
			second.StartedAtUtc.Should().BeOnOrAfter(first.EndedAtUtc,
				$"the client begins attempt #2 only once it holds the response of attempt #1 ({Report(server, elapsed, trace)})");
			firstAcceptance.ReadAtUtc.Should().BeOnOrAfter(first.StartedAtUtc,
				$"the server cannot read a request the client has not sent ({Report(server, elapsed, trace)})");
			firstAcceptance.AnsweredAtUtc!.Value.Should().BeOnOrBefore(first.EndedAtUtc,
				$"the client cannot hold a response before the server committed to send it ({Report(server, elapsed, trace)})");
			secondAcceptance.ReadAtUtc.Should().BeOnOrAfter(second.StartedAtUtc,
				$"the server cannot read a request the client has not sent ({Report(server, elapsed, trace)})");
			secondAcceptance.ReadAtUtc.Should().BeOnOrAfter(firstAcceptance.AnsweredAtUtc!.Value,
				$"request #2 reaches the server only after request #1 was answered ({Report(server, elapsed, trace)})");
			secondAcceptance.AnsweredAtUtc!.Value.Should().BeOnOrBefore(second.EndedAtUtc,
				$"the client cannot hold a response before the server committed to send it ({Report(server, elapsed, trace)})");

			// 3. "The worst moment" is the longest attempt — here the held one, not the first.
			trace.WorstAttempt.Should().BeSameAs(attempts.OrderByDescending(a => a.Duration).First(),
				$"the trace names the LONGEST attempt as the worst moment ({Report(server, elapsed, trace)})");
			trace.Describe().Should().Contain($"({second.Duration.TotalMilliseconds:F0} ms)",
				$"the failure message prints the duration of the held attempt ({Report(server, elapsed, trace)})");
		}

		/// <summary>
		/// #2499 (P24-108), provoked control — the inner exception. Two provocations, each with one
		/// shape measured on 2026-12-09 with a standalone probe, then through this bench: a REFUSED
		/// connection (a port whose listener has just been closed) surfaces as a
		/// <see cref="System.Net.Http.HttpRequestException"/> over a <see cref="SocketException"/>; a
		/// DROPPED connection (accepted, read, closed without a byte of response) as the same outer
		/// type over an <see cref="IOException"/> and a <see cref="SocketException"/>. The production
		/// log prints the outer type and message only, where the two failures read the same. The
		/// control asserts what is forced on both — the outer type, and the INNERMOST type — and that
		/// the failure message prints what the log does not. The depth is reported, not asserted: it
		/// is the runtime's doing, not the instrument's.
		/// </summary>
		[Fact]
		public async Task DownloadTrace_ProvokedFailures_CarryTheInnerException()
		{
			// The window in which another process could bind the port between the two lines below is
			// tiny, and not zero: that is the one way this control can turn red on a correct instrument.
			var listener = new TcpListener(IPAddress.Loopback, 0);
			listener.Start();
			var refusedPort = ((IPEndPoint)listener.LocalEndpoint).Port;
			listener.Stop();

			var refused = new DownloadTrace();
			var refusedPayload = await $"http://127.0.0.1:{refusedPort}/".GetDocumentPayload(Array.Empty<TimeSpan>(), refused);

			// the bench's own path — the one the 30-iteration witness replays
			using var server = new FlakyServer(_ => (503, "unavailable"), _ => true);
			var dropped = new DownloadTrace();
			var droppedPayload = await server.Url.GetDocumentPayload(Array.Empty<TimeSpan>(), dropped);

			refusedPayload.Should().BeNull("a refused connection surfaces as null, not as an exception");
			droppedPayload.Should().BeNull("a dropped connection surfaces as null, not as an exception");
			AssertInnermostIsSocketException(refused, "refused connection");
			AssertInnermostIsSocketException(dropped, "dropped connection");
		}

		private static void AssertInnermostIsSocketException(DownloadTrace trace, string provocation)
		{
			var attempt = trace.Attempts.Should().ContainSingle($"{provocation}: one attempt, no retry budget ({trace.Describe()})").Subject;
			attempt.StatusCode.Should().BeNull($"{provocation}: the catch branch fired ({trace.Describe()})");
			var exception = attempt.Exception.Should().BeOfType<System.Net.Http.HttpRequestException>(
				$"{provocation}: the outer type is the one the production log prints ({trace.Describe()})").Subject;
			var innermost = InnermostOf(exception);
			(innermost != exception).Should().BeTrue(
				$"{provocation}: the chain has at least one inner level — what the production log does not print ({trace.Describe()})");
			innermost.Should().BeOfType<SocketException>(
				$"{provocation}: the innermost exception is the socket's own ({trace.Describe()})");
			exception.Message.Should().NotContain(nameof(SocketException),
				$"{provocation}: the log line '{{type}}: {{message}}' does not name the inner type — the trace adds it");
			trace.Describe().Should().Contain($"{innermost.GetType().Name}: {innermost.Message}",
				$"{provocation}: the failure message prints the inner type and its message ({trace.Describe()})");
		}

		private static Exception InnermostOf(Exception exception)
		{
			while (exception.InnerException != null)
			{
				exception = exception.InnerException;
			}
			return exception;
		}

		/// <summary>
		/// #2499 (P24-108), provoked control — the wait for the per-host download slot. The slot is
		/// keyed on the HOST, and every server of this bench listens on 127.0.0.1 (measured: no other
		/// test of the assembly downloads over an http loopback URL, so nothing else takes that key;
		/// the tests of one class run one at a time). A first download is kept in flight on one server
		/// — with the slot in hand — while a second one, the observed call, starts on another server;
		/// the slot is released only once <see cref="SlotHold"/> has passed. What the provocation
		/// forces:
		/// <list type="bullet">
		/// <item>the reported wait is at least <see cref="SlotHold"/>, and it is the difference of the
		/// two instants the trace reports;</item>
		/// <item>the wait is where it claims to be on the timeline: it ends before the first attempt
		/// begins, and the observed server reads its request only after the wait ended — a request is
		/// sent with the slot in hand;</item>
		/// <item>the wait is part of the call, not beside it.</item>
		/// </list>
		/// That wait is not covered by the HttpClient timeout (10 minutes at most): read as one more
		/// attempt, a long wait would look like a slow download.
		/// </summary>
		[Fact]
		public async Task DownloadTrace_ProvokedSlotContention_ShowsTheWaitForTheSlot()
		{
			using var slotGate = new ManualResetEventSlim(false);
			using var holder = new FlakyServer(_ => { slotGate.Wait(TimeSpan.FromSeconds(10)); return (200, "{}"); });
			using var observed = new FlakyServer(_ => (200, "{\"name\":\"ok\"}"));
			try
			{
				// The holder answers nothing until the gate opens, so its download stays in flight. A
				// request is sent only with the slot in hand: once the holder's server has READ its
				// request, the slot is held.
				var holding = holder.Url.GetDocumentPayload(Array.Empty<TimeSpan>());
				(await WaitUntilAsync(() => holder.RequestCount >= 1, TimeSpan.FromSeconds(10))).Should().BeTrue(
					"the holder's request must be read before the observed call starts: that is the proof the slot is held");

				var trace = new DownloadTrace();
				var stopwatch = Stopwatch.StartNew();
				var waiting = observed.Url.GetDocumentPayload(FastDelays, trace);
				// The observed call is now waiting for the slot. The provocation keeps the slot held
				// for at least SlotHold after that instant: Task.Delay is a floor under load, never a ceiling.
				await Task.Delay(SlotHold);
				var heldForAtLeast = stopwatch.Elapsed;
				slotGate.Set();

				var payload = await waiting;
				stopwatch.Stop();
				var holderPayload = await holding;

				payload.Should().NotBeNull(
					$"the observed download succeeds once it has the slot ({Report(observed, stopwatch.Elapsed, trace)})");
				holderPayload.Should().NotBeNull("the holder's download succeeds — it is what held the slot");
				AssertNoAttemptLeftUnanswered(1, observed, stopwatch.Elapsed, trace);
				trace.SlotHost.Should().Be("127.0.0.1", $"the slot is per HOST ({trace.Describe()})");
				trace.SlotAcquired.Should().BeTrue($"the slot was acquired in the end ({trace.Describe()})");
				trace.SlotWait.Should().BeGreaterThanOrEqualTo(SlotHold,
					$"the slot was held at least {SlotHold.TotalMilliseconds:F0} ms after the observed call began to wait for it — " +
					$"held for at least {heldForAtLeast.TotalMilliseconds:F0} ms by the test's own clock ({Report(observed, stopwatch.Elapsed, trace)})");
				trace.SlotWait.Should().Be((trace.SlotWaitEndedAtUtc - trace.SlotWaitStartedAtUtc).GetValueOrDefault(),
					$"the reported wait is the difference of the two instants the trace reports ({trace.Describe()})");
				var attempt = trace.Attempts.Should().ContainSingle($"one attempt ({trace.Describe()})").Subject;
				trace.SlotWaitStartedAtUtc!.Value.Should().BeOnOrBefore(trace.SlotWaitEndedAtUtc!.Value,
					$"the wait begins before it ends ({trace.Describe()})");
				trace.SlotWaitEndedAtUtc!.Value.Should().BeOnOrBefore(attempt.StartedAtUtc,
					$"the first attempt begins only once the slot is acquired ({trace.Describe()})");
				var acceptance = observed.Acceptances.Should()
					.ContainSingle($"one request read ({Report(observed, stopwatch.Elapsed, trace)})").Subject;
				acceptance.ReadAtUtc.Should().BeOnOrAfter(trace.SlotWaitEndedAtUtc!.Value,
					$"the observed server reads its request only after the wait ended — a request is sent with the slot in hand " +
					$"({Report(observed, stopwatch.Elapsed, trace)})");
				trace.SlotWait.Should().BeLessThanOrEqualTo(stopwatch.Elapsed,
					$"the wait is part of the call, not beside it ({trace.Describe()})");
				trace.Describe().Should().Contain($"acquired after {trace.SlotWait.TotalMilliseconds:F0} ms on host '127.0.0.1'",
					$"the failure message prints the wait for the slot ({trace.Describe()})");
			}
			finally
			{
				// bounded and self-released: whatever happened above, the holder's server answers
				slotGate.Set();
			}
		}

		/// <summary>
		/// #2499 (P24-108), provoked control — the thread pool state at the end of the longest
		/// attempt. The server, once it has READ the request — so strictly after the attempt began,
		/// and after the reading the trace takes at its start — queues blockers on the thread pool:
		/// one per thread the pool had when the call began, plus
		/// <see cref="BlockersBeyondCapacity"/>. The pool runs one blocker per thread and the gate
		/// is closed, so the extra ones stay queued. The reading at the END of the attempt must see
		/// them: it is taken when the client holds the response, which happens while the gate is
		/// still closed — the test opens it only once that reading has arrived. What the provocation
		/// forces:
		/// <list type="bullet">
		/// <item>the pending-work reading at the end of the attempt is at least
		/// <see cref="PendingFloorAtEnd"/>: only threads the pool injects meanwhile can start the
		/// extra blockers, and the floor breaks if (<see cref="BlockersBeyondCapacity"/> −
		/// <see cref="PendingFloorAtEnd"/>) of them are started before the reading is taken;</item>
		/// <item>the reading is taken at the END: no blocker exists when the attempt starts, so a
		/// trace that would copy its start reading into its end reports the pool as it was before
		/// the provocation — and fails here, unless 8 foreign work items were already pending at
		/// that instant, which a parallel run cannot rule out. That is the one control of this
		/// class whose power to kill depends on the runner; on a correct instrument it turns red
		/// only if the runner stalls for the 10 s the test waits for the reading.</item>
		/// </list>
		/// The blockers are counted on the thread count, not on the pool's maximum: a thread the pool
		/// will never have starts no blocker. The thread count is read on the same site as the
		/// pending count and printed beside it; it has no floor of its own. The saturation is
		/// bounded and self-released, as in <c>DnnResxGuardSocleTests</c>: the blockers hold 20 s
		/// at most, and the gate is opened and everything joined in the <c>finally</c>.
		/// </summary>
		#pragma warning disable xUnit1031 // the bounded blocking waits ARE the mechanism: a synchronous test must not depend on the pool it saturates
		[Fact]
		public void DownloadTrace_ProvokedPoolSaturation_IsReadAtTheEndOfTheAttempt()
		{
			ThreadPool.GetMaxThreads(out var maxWorkerThreads, out _);
			ThreadPool.GetMinThreads(out var minWorkerThreads, out _);
			// Read before the call, on the test thread. Below its minimum the pool creates threads
			// on demand, at once: that minimum — or the thread count, if higher — is the number of
			// blockers it can start without delay.
			var poolThreads = Math.Max(ThreadPool.ThreadCount, minWorkerThreads);
			var blockers = new Task[poolThreads + BlockersBeyondCapacity];

			using var poolGate = new ManualResetEventSlim(false);
			using var server = new FlakyServer(n =>
			{
				if (n == 1)
				{
					// The request is read: the attempt has begun and its start reading is taken.

					for (var i = 0; i < blockers.Length; i++)
					{
						blockers[i] = Task.Run(() => poolGate.Wait(TimeSpan.FromSeconds(20)));
					}

				}
				return (200, "{\"name\":\"ok\"}");
			});

			var trace = new DownloadTrace();
			// The reading at the START of attempt #1 is taken on this thread, inside the call: no
			// blocker exists at that instant.
			var download = server.Url.GetDocumentPayload(FastDelays, trace);
			try
			{
				// The reading at the END is taken when the client holds the response. The test waits
				// for it here, with the gate still closed.
				var endedUnderSaturation = WaitUntil(() => trace.Attempts.Count == 1, TimeSpan.FromSeconds(10));
				var pendingWhenRead = ThreadPool.PendingWorkItemCount;

				poolGate.Set();
				Task.WhenAll(blockers).Wait(TimeSpan.FromSeconds(10)).Should().BeTrue("the blockers are released and joined");
				download.Wait(TimeSpan.FromSeconds(30)).Should().BeTrue(
					$"the download completes once the pool is released ({trace.Describe()})");


				endedUnderSaturation.Should().BeTrue(
					"the reading at the end of the attempt must arrive while the gate is still closed — the test opens it only " +
					$"afterwards ({trace.Describe()})");
				download.Result.Should().NotBeNull($"the attempt is answered ({trace.Describe()})");
				var attempt = trace.Attempts.Should().ContainSingle($"one attempt ({trace.Describe()})").Subject;
				attempt.PoolPendingAtEnd.Should().BeGreaterThanOrEqualTo(PendingFloorAtEnd,
					$"the reading at the end of the attempt sees the {BlockersBeyondCapacity} blockers queued beyond the pool's " +
					$"{poolThreads} thread(s) — the pool cannot start them while the gate is closed ({trace.Describe()}; " +
					$"{pendingWhenRead} pending work item(s) when the test read the pool, gate closed)");
				trace.Describe().Should().Contain($"{attempt.PoolPendingAtEnd} pending work item(s)",
					$"the failure message prints the pending-work reading of the worst attempt ({trace.Describe()})");
			}
			finally
			{
				poolGate.Set();
				if (Array.TrueForAll(blockers, t => t != null))
				{
					Task.WhenAll(blockers).Wait(TimeSpan.FromSeconds(10));
				}
			}
		}
		#pragma warning restore xUnit1031

	// ─────────────────────────────────────────────────────────────────────────────────────
	// #2499 (P24-143) — the WITNESS of the thread-pool starvation. The CI occurrence of
	// 2026-12-22 (run 51207778219, job build (Debug) 158166516589) is not a defect of the
	// transport: five seconds after the client had announced its attempt, no connection to the
	// bench existed in the TCP table, and the pool read 14 threads and 5 work items waiting.
	// HttpClient queues the opening of a connection on the pool; when the tests running in
	// parallel hold more threads than the pool has, a work item that finds none waits for the
	// throttled injection of .NET above the minimum. The cure is process-wide and set ONCE,
	// before any test: the module initializer of TestProcessSetup raises the pool's minimum.
	// This witness is what reddens without that line.
	// ─────────────────────────────────────────────────────────────────────────────────────
	/// <summary>
	/// #2499 (P24-143): how long the bench is given to ACCEPT the connection of the witness
	/// below, counted from the client's call. A budget, and the one duration this class
	/// asserts: the provocation FORCES the two sides apart. With the minimum in effect the
	/// pool hands the connect a thread at once; without it the connect waits behind
	/// <see cref="StarvationBlockersBeyondCapacity"/> blocked items, and .NET adds threads
	/// above the minimum one or two per second to begin with.
	/// </summary>
	private static readonly TimeSpan AcceptanceBudget = TimeSpan.FromSeconds(2);

	/// <summary>
	/// #2499 (P24-143): blocked work items the witness queues on the pool BEYOND its thread
	/// count. They go to the pool's GLOBAL queue before the client's connect, which is queued
	/// after them: a thread the pool hands out takes a blocker first, the connect last. The
	/// number is what keeps the witness red without the minimum on any runner: the connect
	/// waits for as many injections, and the CI runner had 14 threads when it went red
	/// (measured 2026-12-22).
	/// </summary>
	private const int StarvationBlockersBeyondCapacity = 64;

	/// <summary>#2499 (P24-143): the longest a blocker holds its thread, whatever the test does.</summary>
	private static readonly TimeSpan BlockerHold = TimeSpan.FromSeconds(20);

	/// <summary>
	/// #2499 (P24-143): how long the witness waits for a blocker to start before reading the pool:
	/// a free thread of the pool takes a queued item at once, so this long without a new blocker
	/// means no thread is free.
	/// </summary>
	private static readonly TimeSpan PoolSettle = TimeSpan.FromMilliseconds(200);

	/// <summary>
	/// #2499 (P24-143), the witness of the pool starvation — the cause of the CI occurrence of
	/// 2026-12-22. The pool is occupied by blocked work items — more than the machine has
	/// cores, fewer than <see cref="TestProcessSetup.MinimumWorkerThreads"/> — and the
	/// production client calls a bench whose accept and serving run on dedicated threads. The
	/// bench must accept the connection within <see cref="AcceptanceBudget"/>.
	/// <para>
	/// The two sides of the control, measured on a 16-core workstation (2026-12-23), the witness
	/// alone and inside the whole suite:
	/// </para>
	/// <list type="bullet">
	/// <item>WITHOUT the minimum — the line <c>ThreadPool.SetMinThreads</c> removed from
	/// <c>TestProcessSetup</c> — the witness is RED both times: the pool stays at 16 threads
	/// (31 inside the suite), the connect is queued behind the blockers — 67 of them (85 inside
	/// the suite) — and the bench accepted NO connection within 20 s;</item>
	/// <item>WITH it, all 80 blockers start at once, the pool growing from 16 to 84 threads, and
	/// the bench accepted after 45 ms, then 47 ms on a second run (two runs alone).</item>
	/// </list>
	/// The number of blockers follows the pool: every thread it has when the witness begins is
	/// taken by one blocker, and the others stay queued. It is capped below the minimum, so
	/// that the connect never asks for a thread ABOVE it — where the pool injects at its
	/// throttled rate again. On a machine with as many cores as that cap leaves room for, the
	/// provocation is impossible and the witness says so rather than passing green over nothing.
	/// <para>
	/// The blocked items are released as soon as the bench has accepted, or the budget has run
	/// out. The saturation is bounded and self-released, as in the control above; no disposable
	/// is shared with them, so an item the pool starts after the witness has ended touches
	/// nothing of it.
	/// </para>
	/// </summary>
	#pragma warning disable xUnit1031 // the bounded blocking waits ARE the mechanism: a synchronous test must not depend on the pool it saturates
	[Fact]
	public void StarvedThreadPool_ClientReachesTheBenchWithoutWaitingForAThread()
	{
		ThreadPool.GetMinThreads(out var minimumRead, out _);
		var cores = Environment.ProcessorCount;
		cores.Should().BeLessThan(TestProcessSetup.MinimumWorkerThreads - StarvationBlockersBeyondCapacity,
			"the provocation needs more blocked items than the machine has cores, and fewer than the minimum " +
			$"{TestProcessSetup.MinimumWorkerThreads}: on a machine of {cores} core(s) there is no such number — raise the minimum");

		// Read before the blockers are queued, on the test thread: the thread count the pool has
		// at that instant is the number of blockers it can start without delay.
		var poolThreads = Math.Max(ThreadPool.ThreadCount, cores);
		var blockerCount = Math.Min(poolThreads + StarvationBlockersBeyondCapacity, TestProcessSetup.MinimumWorkerThreads - StarvationBlockersBeyondCapacity);
		var started = 0;
		var finished = 0;
		var released = 0;

		using var server = new FlakyServer(_ => (200, "{\"name\":\"ok\"}"));
		try
		{
			for (var i = 0; i < blockerCount; i++)
			{
				ThreadPool.QueueUserWorkItem(_ =>
				{
					// An item the pool starts only once the blockers are released has nothing left to hold.
					if (Volatile.Read(ref released) == 1)
					{
						return;
					}
					Interlocked.Increment(ref started);
					try
					{
						var hold = Stopwatch.StartNew();
						while (Volatile.Read(ref released) == 0 && hold.Elapsed < BlockerHold)
						{
							Thread.Sleep(1);
						}
					}
					finally
					{
						Interlocked.Increment(ref finished);
					}
				});
			}

			// The reading is taken once the blockers have stopped starting. A thread of the pool that
			// is free takes one at once, so a moment without a new blocker means every thread is
			// held — by a blocker or by the work of another test. What protects the reading is the
			// ORDER of the queue, not that state: the blockers are queued before the connect, and a
			// thread freed meanwhile takes a blocker first.
			var sinceLastStart = Stopwatch.StartNew();
			var lastStarted = 0;
			WaitUntil(() =>
			{
				if (started == lastStarted)
				{
					return started == blockerCount || sinceLastStart.Elapsed > PoolSettle;
				}
				lastStarted = started;
				sinceLastStart.Restart();
				return false;
			}, TimeSpan.FromSeconds(10));
			var startedWhenCalled = started;
			var poolWhenCalled = ThreadPool.ThreadCount;
			var pendingWhenCalled = ThreadPool.PendingWorkItemCount;

			var stopwatch = Stopwatch.StartNew();
			var download = server.Url.GetDocumentPayload(Array.Empty<TimeSpan>());
			var accepted = WaitUntil(() => server.ConnectionCount >= 1, AcceptanceBudget);
			// Beyond the budget, the delay itself is worth reading: the bench is given the blockers'
			// whole hold to say when the connection finally reached it.
			var acceptedLate = accepted || WaitUntil(() => server.ConnectionCount >= 1, BlockerHold);
			var acceptedAfter = stopwatch.Elapsed;
			// Released as soon as the bench has accepted — or the budget has run out.
			Volatile.Write(ref released, 1);
			var heldWhenReleased = started;

			var joined = WaitUntil(() => finished >= heldWhenReleased, TimeSpan.FromSeconds(10));
			download.Wait(TimeSpan.FromSeconds(30)).Should().BeTrue($"the download completes once the blockers are released ({server.Describe()})");
			DocumentPayload? payload = download.Result;

			var acceptance = accepted
				? $"after {acceptedAfter.TotalMilliseconds:F0} ms"
				: acceptedLate ? $"ONLY after {acceptedAfter.TotalSeconds:F1} s" : "not within 20 s";
			var readings =
				$"the pool read {minimumRead} worker thread(s) as its minimum, and had {poolThreads} thread(s) on {cores} core(s) when the witness " +
				$"began; {blockerCount} blocked work item(s) were queued: {startedWhenCalled} had started when the client called, " +
				$"{pendingWhenCalled} work item(s) were pending and the pool then had {poolWhenCalled} thread(s); the bench accepted a connection " +
				$"{acceptance}; {server.Describe()}";
			// A green run says what it read: its own output, read in a TRX or with
			// `dotnet test --logger "console;verbosity=detailed"`.
			_output.WriteLine(readings);

			joined.Should().BeTrue($"the blockers started before the release have let go of their thread ({readings})");
			accepted.Should().BeTrue(
				$"the bench accepts the connection within {AcceptanceBudget.TotalSeconds:F0} s: below the minimum the pool creates a thread at " +
				$"once for a work item that has none, so the client's connect does not wait for the injection .NET throttles above the minimum — " +
				$"the wait of the CI occurrence of 2026-12-22 ({readings})");
			payload.Should().NotBeNull($"the request is read and answered once the connection is accepted ({readings})");
			server.AnsweredCount.Should().Be(1, $"one request, one answer ({readings})");
			minimumRead.Should().Be(TestProcessSetup.MinimumWorkerThreads,
				$"the minimum the module initializer of TestProcessSetup fixed is in effect ({readings})");
		}
		finally
		{
			Volatile.Write(ref released, 1);
		}
	}
	#pragma warning restore xUnit1031

		// ─────────────────────────────────────────────────────────────────────────────────────
		// #2499 (P24-119) — the probe of the transport, its two provoked controls, and the guard
		// of the bench's patience. The probe is an INSTRUMENT: it reads the machine while an
		// attempt is in flight and writes its readings into the failure message; no assertion of
		// this class changes because of it. A control proves the probe sees what it names — it
		// must be able to say "nothing in the table" when the client is held before the network,
		// and "established, not accepted" when the bench's accept thread waits at its gate.
		// The guard pins the bench's patience above the client's own budget: mutant M10 (7 s)
		// leaves every other test of this class green.
		// ─────────────────────────────────────────────────────────────────────────────────────
		/// <summary>
		/// #2499 (P24-119): the guard of the bench's patience. The client abandons an attempt after
		/// <c>UtilityExtensions.HttpDownloadTimeout</c> (30 s); a bench that gives up earlier closes a
		/// connection the client is still writing on, the request is never read, and every later
		/// attempt lands on the wrong entry of the scripted queue. Mutant M10 (patience 7 s) leaves
		/// the twelve tests of this class green — measured by ai-01 in the counter-review of #2594 —
		/// so this defect is only visible through this fact.
		/// </summary>
		[Fact]
		public void FlakyServer_PatienceOutlivesTheClientBudget()
		{
			using var server = new FlakyServer();
			server.ReceiveTimeout.Should().BeGreaterThan(UtilityExtensions.HttpDownloadTimeout,
				"the bench must wait out the client's own budget: a shorter patience closes a connection " +
				"the client is still writing on, the request is never read, and every later attempt lands " +
				"on the wrong entry of the scripted queue");
		}

		/// <summary>
		/// #2499 (P24-119), provoked control — the probe says "nothing in the table". The observer
		/// holds the client 6 s BEFORE it reaches the network: the production code calls the observer
		/// and then connects, so the hold sits between the two. While the client is held, no socket of
		/// the bench's port exists — and the probe must SAY so: a probe that stays silent is
		/// indistinguishable from a probe that looked nowhere.
		/// </summary>
		[Fact]
		public async Task AttemptProbe_ProvokedObserverHold_SeesNoConnectionInTheTcpTable()
		{
			using var server = new FlakyServer(_ => (200, "{\"name\":\"ok\"}"));
			var trace = new DownloadTrace();
			HoldingObserver? observer = null;
			using var probe = new AttemptProbe(server.AcceptThreadStatus, () => server.ConnectionCount,
				() => observer?.IsHolding ?? false);
			trace.AttachProbe(probe);
			observer = new HoldingObserver(trace, TimeSpan.FromSeconds(6));

			var payload = await server.Url.GetDocumentPayload(Array.Empty<TimeSpan>(), observer);

			payload.Should().NotBeNull($"the attempt is answered once the client is released ({probe.Describe()}; {trace.Describe()})");
			var readings = probe.Readings;
			readings.Should().NotBeEmpty($"an attempt of 6 s must be sampled ({probe.Describe()})");
			var held = readings.Where(r => r.ClientHeld).ToArray();
			held.Should().NotBeEmpty($"a reading must fall while the client is held ({probe.Describe()})");
			held.Should().OnlyContain(r => r.ActiveConnections == 0,
				$"while the client is held, no connection to the bench's port exists ({probe.Describe()})");
			held.Should().OnlyContain(r => r.TcpDetail.Contains("no connection"),
				$"the probe SAYS 'no connection' — an absence that is read, not a missing reading ({probe.Describe()})");
		}

		/// <summary>
		/// #2499 (P24-119), provoked control — the probe says "established, not accepted". The bench's
		/// accept thread waits at its gate: the kernel completes the handshake whatever the
		/// application does, so the connection is ESTABLISHED in the TCP table while the bench has
		/// accepted nothing. That is one of the two seats of the CI occurrence of 2026-12-12, and the
		/// probe must be able to name it.
		/// </summary>
		[Fact]
		public async Task AttemptProbe_ProvokedAcceptGate_SeesAnEstablishedButUnacceptedConnection()
		{
			using var server = new FlakyServer(_ => (200, "{\"name\":\"ok\"}"), holdAccepts: true);
			var trace = new DownloadTrace();
			using var probe = new AttemptProbe(server.AcceptThreadStatus, () => server.ConnectionCount);
			trace.AttachProbe(probe);

			var download = server.Url.GetDocumentPayload(FastDelays, trace);
			var arrived = await WaitUntilAsync(() => probe.Readings.Count > 0, TimeSpan.FromSeconds(20));
			server.AcceptGate.Set();
			var payload = await download;

			arrived.Should().BeTrue($"the probe samples the attempt while it is in flight ({probe.Describe()})");
			payload.Should().NotBeNull($"the bench answers once its accept thread is let through ({probe.Describe()}; {trace.Describe()})");
			var reading = probe.Readings.First();
			reading.ActiveConnections.Should().BeGreaterThan(0,
				$"the connection is in the TCP table while the bench's accept thread waits at its gate ({probe.Describe()})");
			reading.TcpStates.Should().Contain("Established",
				$"the connection is ESTABLISHED — the kernel completed the handshake although the bench accepted nothing ({probe.Describe()})");
			reading.BenchAccepted.Should().Be(0,
				$"the bench accepted nothing: its accept thread waits at the gate ({probe.Describe()})");
			probe.Describe().Should().Contain("Established",
				$"the failure message names the state of the connection ({probe.Describe()})");
		}

		/// <summary>
		/// #2499 (P24-119), provoked control — a CLOSING connection is not a live one. The bench
		/// answers a first request and closes the connection: its port then carries a TIME_WAIT row
		/// for minutes. The probe must not count it: a socket that is already over says nothing
		/// about the attempt in flight, and a probe that counted it would name a connection where
		/// there is none.
		/// <para>
		/// Measured on this platform (Windows, 2026-12-12): <c>GetActiveTcpConnections()</c> DOES
		/// expose TIME_WAIT rows (123 of them on the machine at that instant) — but it exposes
		/// NO <c>Listen</c> row at all: a listening socket is not an active connection, so the
		/// probe's exclusion of <c>Listen</c> is a no-op here (it protects the platforms whose
		/// table does list listeners). The witness below makes the control non-vacuous: the
		/// TIME_WAIT row must really be there, otherwise "no TimeWait counted" would prove
		/// nothing.
		/// </para>
		/// </summary>
		[Fact]
		public async Task AttemptProbe_DoesNotCount_AClosingConnection_AsALiveOne()
		{
			using var server = new FlakyServer(_ => (200, "{\"name\":\"ok\"}"));

			// the first download: the bench answers, then closes — its port carries a TIME_WAIT row
			var first = await server.Url.GetDocumentPayload(Array.Empty<TimeSpan>());
			first.Should().NotBeNull("the bench answers the first request");

			// the witness: the row is really there, on the bench's port
			var witness = WaitUntil(() => CountRawRows(server.Port, TcpState.TimeWait) > 0, TimeSpan.FromSeconds(10));
			witness.Should().BeTrue(
				"the closed connection must leave a TIME_WAIT row on the bench's port, otherwise the control " +
				"below would prove nothing (nothing to count)");

			// the second attempt lasts long enough for the probe to sample it
			server.HoldBeforeAnswering = _ => TimeSpan.FromSeconds(3);
			var trace = new DownloadTrace();
			using var probe = new AttemptProbe(server.AcceptThreadStatus, () => server.ConnectionCount);
			trace.AttachProbe(probe);

			var download = server.Url.GetDocumentPayload(Array.Empty<TimeSpan>(), trace);
			var arrived = await WaitUntilAsync(() => probe.Readings.Count > 0, TimeSpan.FromSeconds(20));
			var payload = await download;

			arrived.Should().BeTrue($"the probe samples the attempt while it is in flight ({probe.Describe()})");
			payload.Should().NotBeNull($"the bench answers the second request ({probe.Describe()}; {trace.Describe()})");
			probe.Readings.Should().OnlyContain(r => !r.TcpStates.Contains("TimeWait"),
				$"a closing connection is not a live one ({probe.Describe()})");
			probe.Readings.Should().OnlyContain(r => !r.TcpDetail.Contains("TimeWait"),
				$"the failure message must not name a socket that is already over ({probe.Describe()})");
		}

		/// <summary>
		/// #2499 (correctif a), provoked control — the bench names an attempt it never read. The
		/// provocation: the bench accepts the connection of attempt #1, HOLDS it 3 s without reading
		/// a byte, then closes it — the seat of the CI occurrence of 2026-12-12 16:05Z (a connection
		/// accepted, a request never read). The ledger must say that attempt #1 is absent, the name
		/// must carry the probe's reading of that very attempt, and the script must NOT shift:
		/// attempt #2 is dropped and attempt #3 answered, as scripted for THEM.
		/// The hold is why the probe has a reading to carry: an absence that lasts milliseconds is
		/// sampled by nothing, and "named with the reading" would then be vacuous.
		/// The probe assertion reads the SEAT, not the schedule: <c>server.ConnectionCount</c> below
		/// declares the acceptance by construction, and a sample taken before the client reached the
		/// network is a faithful reading, not a contradiction — measured on the CI runner of
		/// 2026-12-13 22:37Z (run 49173020519), where the +2 s sample saw no connection at all while
		/// the attempt was in flight. So is a sample taken between the kernel's handshake and the
		/// bench's own accept: the rule reads the bench's count of acceptances, not the rows of the
		/// TCP table, and every attempt of this control ends only once the bench has handled the
		/// connection it accepted.
		/// </summary>
		[Fact]
		public async Task FlakyServer_ScriptedByAttempt_NamesAnAttemptTheBenchNeverRead()
		{
			var server = new FlakyServer { HoldUnread = attempt => attempt == 1 ? TimeSpan.FromSeconds(3) : TimeSpan.Zero };
			try
			{
				server.ReplayPerAttempt(FlakyServer.Drop(), FlakyServer.Drop(), FlakyServer.Answer(200, "{\"name\":\"ok\"}"));
				var trace = new DownloadTrace();
				using var probe = new AttemptProbe(server.AcceptThreadStatus, () => server.ConnectionCount);
				trace.AttachProbe(probe);

				var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays, new AnnouncingObserver(trace, server)));

				var ledger = server.Ledger;
				var probeText = probe.Describe();
				var absent = new List<string>();
				var verdict = JudgeCall("the provoked call", ledger, payload, null, server, elapsed, trace, probeText, absent);

				server.PlayedAbsent.Should().Be(1, $"the provocation ran exactly once, on attempt #1 ({Report(server, elapsed, trace)})");
				verdict.Should().BeNull(
					$"an attempt absent on a rank other than the last is tolerated — the call is as expected ({Report(server, elapsed, trace)})");
				absent.Should().ContainSingle($"one absent attempt, one name ({Report(server, elapsed, trace)})");
				absent[0].Should().Contain("the provoked call, attempt #1 absent from the bench",
					"the name says which call and which attempt");
				absent[0].Should().Contain("call #1 attempt #1 at +2 s",
					$"the name carries the probe's reading of the absent attempt itself ({absent[0]})");
				probe.Readings.Should().OnlyContain(r => r.SeesOnlyTheBenchSeat,
					$"the seat the control provokes is the one it names: a connection the bench ACCEPTED and did not read — every attempt before the one in flight was accepted, and whether the one in flight is accepted yet contradicts nothing ({probeText})");
				payload.Should().NotBeNull($"the attempt that is not absent is the one answered ({Report(server, elapsed, trace)})");
				ledger.Announced.Should().Equal(ExpectedAttempts, "three attempts announced by the client");
				ledger.ReadAttempts.Should().Equal(new[] { 2, 3 },
					"the two attempts that reached the bench were read, in order — the script did not shift");
				server.ConnectionCount.Should().Be(3,
					$"the absent attempt's connection WAS accepted — the bench held it, then closed it unread ({Report(server, elapsed, trace)})");
				server.RequestCount.Should().Be(2, "a request the bench never read is not a request read");
				server.AnsweredCount.Should().Be(1, "only the third scripted entry is an answer");
				AssertNoAttemptLeftUnanswered(1, server, elapsed, trace);
				AbsentAttemptsBeyondCeiling(absent, "one provoked absence").Should().BeNull(
					$"one absent attempt is within the ceiling ({Report(server, elapsed, trace)})");
			}
			finally
			{
				server.Dispose();
			}
		}

		/// <summary>
		/// #2499 (correctif a), provoked control — the ceiling has teeth. Two calls, each with one
		/// attempt played absent: one absence is tolerated, two are beyond
		/// <see cref="AbsentAttemptCeiling"/> and the ceiling must SAY so, naming both.
		/// The control drives the real path — the production client, the bench's ledger, the
		/// judgement of a call — and asserts on the ceiling's own sentence, the one the 30-iteration
		/// witness asserts on. The figures are literals on purpose: a control that read
		/// <see cref="AbsentAttemptCeiling"/> would follow the constant and let a change of it pass.
		/// </summary>
		[Fact]
		public async Task AbsentAttemptCeiling_ToleratesOneAbsence_AndNamesTheSecondAsBeyondIt()
		{
			var server = new FlakyServer { HoldUnread = attempt => attempt == 1 ? TimeSpan.FromMilliseconds(1) : TimeSpan.Zero };
			try
			{
				var absent = new List<string>();
				for (var call = 1; call <= 2; call++)
				{
					server.ReplayPerAttempt(FlakyServer.Drop(), FlakyServer.Drop(), FlakyServer.Answer(200, "{\"name\":\"ok\"}"));
					var trace = new DownloadTrace();
					var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays, new AnnouncingObserver(trace, server)));
					const string probeText = "no probe attached — the absence is provoked, not found";
					JudgeCall($"call {call}", server.Ledger, payload, null, server, elapsed, trace, probeText, absent).Should().BeNull(
						$"each call is as expected on its own; the ceiling is what the second absence crosses ({Report(server, elapsed, trace)})");
				}

				server.PlayedAbsent.Should().Be(2, "the provocation ran once per call");
				absent.Should().HaveCount(2, "one absent attempt per call");
				AbsentAttemptsBeyondCeiling(absent.Take(1).ToArray(), "the absence of the first call alone").Should().BeNull(
					"one absent attempt is tolerated");
				var beyond = AbsentAttemptsBeyondCeiling(absent, "the absences of both calls");
				beyond.Should().NotBeNull("two absent attempts in one run are beyond the ceiling");
				beyond!.Should().Contain("call 1, attempt #1 absent from the bench").And.Contain("call 2, attempt #1 absent from the bench");
			}
			finally
			{
				server.Dispose();
			}
		}

		/// <summary>
		/// #2499 (correctif a), provoked control — a request is booked to the attempt its CONNECTION
		/// was accepted for, not to the attempt in flight when the request is read. The client is
		/// sequential, so a late request exists only once it has given its connection up: the
		/// connection of attempt #1 is accepted, its request does not come, attempt #2 is announced —
		/// and the request of #1 arrives THEN. Booked to #2, it would take #2's entry and leave the
		/// request of #2 with none: the shift the per-attempt script exists to remove, rebuilt one
		/// step later.
		/// The bench is told the attempts the way the client tells it (<see cref="FlakyServer.AttemptAnnounced"/>),
		/// and the requests are written on raw sockets — the only way to write one late. The waits on
		/// the accepted-connection count are what make the stamps deterministic: the bench counts a
		/// connection AFTER stamping it, so each connection is known to carry its attempt before the
		/// next one is announced.
		/// </summary>
		[Fact]
		public void FlakyServer_BooksARequestToTheAttemptItsConnectionWasAcceptedFor()
		{
			var server = new FlakyServer();
			try
			{
				server.ReplayPerAttempt(FlakyServer.Answer(200, "{\"name\":\"first\"}"), FlakyServer.Answer(200, "{\"name\":\"second\"}"));
				server.AttemptAnnounced(1);
				using var first = OpenRawConnection(server.Port);
				WaitUntil(() => server.ConnectionCount >= 1, TimeSpan.FromSeconds(10)).Should().BeTrue(
					$"the bench accepts the connection of attempt #1 while #1 is the attempt in flight ({server.Describe()})");
				server.AttemptAnnounced(2);
				using var second = OpenRawConnection(server.Port);
				WaitUntil(() => server.ConnectionCount >= 2, TimeSpan.FromSeconds(10)).Should().BeTrue(
					$"the bench accepts the connection of attempt #2 while #2 is the attempt in flight ({server.Describe()})");

				TryWriteRequest(first, server.Port).Should().BeTrue("the request of connection #1 is written while attempt #2 is in flight");
				var firstResponse = ReadRawResponse(first);
				TryWriteRequest(second, server.Port).Should().BeTrue("the request of connection #2 is written in its turn");
				var secondResponse = ReadRawResponse(second);

				var read = string.Join(", ", server.Ledger.ReadAttempts);
				firstResponse.Should().Contain("\"name\":\"first\"",
					$"the request of connection #1 is played entry #1 — the attempt its connection was accepted for, not the one in " +
					$"flight when it was read ({server.Describe()}; booked to attempts [{read}])");
				secondResponse.Should().Contain("\"name\":\"second\"",
					$"the request of connection #2 keeps entry #2 — no entry was taken from it ({server.Describe()})");
				server.Ledger.ReadAttempts.Should().Equal(new[] { 1, 2 }, "each request is booked to the attempt of its own connection");
				server.LateReads.Should().Be(0, "both requests belong to the call in progress");
				server.UnscriptedReads.Should().Be(0, "no attempt had its entry taken by another's request");
				server.AnsweredCount.Should().Be(2, "two requests, two answers");
			}
			finally
			{
				server.Dispose();
			}
		}

		/// <summary>
		/// #2499 (P24-123), provoked control — a second request for an attempt the bench has
		/// ALREADY read is closed without an answer and consumes no entry. The double-reservation
		/// guard (<c>_readAttempts.Contains(announcedAttempt)</c>) is what refuses it; with the guard
		/// neutralised that second connection would be booked to attempt #1 a second time and served
		/// entry #1 again — the ledger then reads [1, 1]. Attempt #2, announced afterwards, would still
		/// be served entry #2: the script is chosen by the attempt a connection carries
		/// (<c>_scriptByAttempt[announcedAttempt - 1]</c>), which the mutation leaves alone (erratum of
		/// 2026-12-18: this summary said attempt #2 would receive entry #1 too; measured under the
		/// mutation: first, first, second). This control goes red on the SECOND answer and stops
		/// there: it never reads the answer of attempt #2. No other control provokes two reads for
		/// one announced attempt, which is why the mutation of this guard survived the class until
		/// now (ai-01's mutation A1 on #2598).
		/// Two connections are accepted while attempt #1 is announced, so both carry the stamp of
		/// attempt #1 (<see cref="FlakyServer.AttemptAnnounced"/>); the request of the first is read
		/// and answered BEFORE the second one is written, so the booking order is fixed by the test.
		/// </summary>
		[Fact]
		public void FlakyServer_SecondRequestForASeenAttempt_IsClosedWithoutAnswer_AndConsumesNoEntry()
		{
			var server = new FlakyServer();
			try
			{
				server.ReplayPerAttempt(FlakyServer.Answer(200, "{\"name\":\"first\"}"), FlakyServer.Answer(200, "{\"name\":\"second\"}"));
				server.AttemptAnnounced(1);
				using var first = OpenRawConnection(server.Port);
				WaitUntil(() => server.ConnectionCount >= 1, TimeSpan.FromSeconds(10)).Should().BeTrue(
					$"the bench accepts the first connection of attempt #1 ({server.Describe()})");
				using var second = OpenRawConnection(server.Port);
				WaitUntil(() => server.ConnectionCount >= 2, TimeSpan.FromSeconds(10)).Should().BeTrue(
					$"a second connection is accepted while attempt #1 is still announced: both carry the same attempt ({server.Describe()})");

				TryWriteRequest(first, server.Port).Should().BeTrue("the request of the first connection is written");
				var firstResponse = ReadRawResponse(first);
				firstResponse.Should().Contain("\"name\":\"first\"",
					$"the first request for attempt #1 is served entry #1 ({server.Describe()})");
				server.Ledger.ReadAttempts.Should().Equal(new[] { 1 }, "one request for attempt #1, one booking");
				server.AnsweredCount.Should().Be(1, "one request answered so far");

				TryWriteRequest(second, server.Port).Should().BeTrue("the request of the second connection is written in its turn");
				var secondResponse = ReadRawResponse(second);
				secondResponse.Should().BeEmpty(
					$"a second request for an attempt the bench has already read is closed without an answer — it is not served entry #1 again ({server.Describe()}; " +
					$"booked to attempts [{string.Join(", ", server.Ledger.ReadAttempts)}], {server.UnscriptedReads} unscripted read(s))");
				server.UnscriptedReads.Should().Be(1, "the second request for attempt #1 is counted as unscripted, once");
				server.LateReads.Should().Be(0, "both connections were accepted during the call in progress");
				server.Ledger.ReadAttempts.Should().Equal(new[] { 1 }, "the refused request consumed no entry and booked nothing");
				server.AnsweredCount.Should().Be(1, "the refused request was not answered");

				server.AttemptAnnounced(2);
				using var third = OpenRawConnection(server.Port);
				WaitUntil(() => server.ConnectionCount >= 3, TimeSpan.FromSeconds(10)).Should().BeTrue(
					$"the bench accepts the connection of attempt #2 ({server.Describe()})");
				TryWriteRequest(third, server.Port).Should().BeTrue("the request of attempt #2 is written");
				var thirdResponse = ReadRawResponse(third);
				thirdResponse.Should().Contain("\"name\":\"second\"",
					$"attempt #2 keeps entry #2: the refused request took nothing from it ({server.Describe()}; booked to attempts " +
					$"[{string.Join(", ", server.Ledger.ReadAttempts)}])");
				server.Ledger.ReadAttempts.Should().Equal(new[] { 1, 2 }, "one booking per attempt, in the order the requests were read");
				server.AnsweredCount.Should().Be(2, "two answered requests: attempt #1 and attempt #2");
				server.RequestCount.Should().Be(3,
					$"three requests read: 2 booked + {server.LateReads} late + {server.UnscriptedReads} unscripted ({server.Describe()})");
			}
			finally
			{
				server.Dispose();
			}
		}

		/// <summary>
		/// #2499 (correctif a, suite), read on literals — the two readings of the CI occurrence of
		/// 2026-12-13 22:37Z (run 49173020519, job 151267990736), where C11 went red on a runner
		/// whose client had not reached the network at +2 s. The probe read "no connection to port
		/// 57820 … 0 connection(s) accepted" while the attempt was in flight, then "2 connection(s)
		/// … 1 connection(s) accepted" at +5 s. Both readings are true; only a form that requires an
		/// acceptance in EVERY sample calls the first one a contradiction.
		/// The rule reads the bench's count of acceptances, no row of the TCP table. A reading taken
		/// while attempt N is in flight is faithful when the N-1 attempts before it were accepted;
		/// the one in flight is accepted or not yet — not connected, handshake in flight, or
		/// established and waiting for the bench's accept thread, the state the control of the
		/// accept gate provokes. Until the bench accepts, the table shows the client's connection as
		/// it would show any other: the first form of this rule, which refused a connection that no
		/// acceptance accounted for, refused that seat too.
		/// The number of rows is not the number of acceptances — the two ends of one accepted
		/// connection are two rows (57820->57821 and 57821->57820) for one acceptance.
		/// </summary>
		[Fact]
		public void ProbeReading_SeesOnlyTheBenchSeat_OnTheSlowRunnerReadings()
		{
			// the two readings of the occurrence, on their exact literals
			var beforeTheConnect = SlowRunnerReading(1, TimeSpan.FromSeconds(2), TimeSpan.FromMilliseconds(2009), 0);
			var theSeat = SlowRunnerReading(1, TimeSpan.FromSeconds(5), TimeSpan.FromMilliseconds(5010), 1, "Established", "Established");
			theSeat.TcpDetail = "2 connection(s) on port 57820 in the TCP table: Established 127.0.0.1:57820->127.0.0.1:57821, Established 127.0.0.1:57821->127.0.0.1:57820";

			new[] { beforeTheConnect, theSeat }.Should().OnlyContain(r => r.SeesOnlyTheBenchSeat,
				"the two readings of the slow runner are faithful — the first says the connection did not exist yet");

			beforeTheConnect.SeesOnlyTheBenchSeat.Should().BeTrue(
				"a sample taken before the client reached the network sees no connection and says nothing false about the seat — this is the reading the previous form refused");
			theSeat.SeesOnlyTheBenchSeat.Should().BeTrue(
				"the two rows are the two ends of ONE accepted connection: 2 connections, 1 acceptance");

			// the attempt in flight, not accepted yet: the states a faithful reading can meet
			var awaitingTheBench = SlowRunnerReading(1, TimeSpan.FromSeconds(5), TimeSpan.FromMilliseconds(5010), 0, "Established", "Established");
			awaitingTheBench.SeesOnlyTheBenchSeat.Should().BeTrue(
				"the kernel completed the handshake and the bench's accept thread has not returned: 2 rows, 0 accepted — the client's own connection, not a foreign one");
			var handshakeInFlight = SlowRunnerReading(1, TimeSpan.FromSeconds(2), TimeSpan.FromMilliseconds(2009), 0, "SynSent");
			handshakeInFlight.SeesOnlyTheBenchSeat.Should().BeTrue(
				"the kernel is still shaking hands: one SynSent row, nothing accepted — the attempt in flight contradicts nothing");

			UnreadableTableReading().SeesOnlyTheBenchSeat.Should().BeTrue(
				"an unreadable TCP table (-1) names no connection; the count of acceptances is read all the same");

			// the contradiction: an attempt BEFORE the one in flight never reached the bench
			SlowRunnerReading(2, TimeSpan.FromSeconds(2), TimeSpan.FromMilliseconds(2009), 0).SeesOnlyTheBenchSeat.Should().BeFalse(
				"attempt #2 is in flight and the bench accepted nothing: attempt #1 never reached the bench — an absence that is not \"accepted and not read\"");
			SlowRunnerReading(3, TimeSpan.FromSeconds(2), TimeSpan.FromMilliseconds(2009), 1).SeesOnlyTheBenchSeat.Should().BeFalse(
				"attempt #3 is in flight and the bench accepted ONE connection: one attempt before it never reached the bench");
			SlowRunnerReading(2, TimeSpan.FromSeconds(2), TimeSpan.FromMilliseconds(2009), 0, "Established", "Established").SeesOnlyTheBenchSeat.Should().BeFalse(
				"two rows on the port make no acceptance: the rule reads the bench's count, not the table");

			// the boundary, on its faithful side
			SlowRunnerReading(2, TimeSpan.FromSeconds(2), TimeSpan.FromMilliseconds(2009), 1).SeesOnlyTheBenchSeat.Should().BeTrue(
				"attempt #2 is in flight and attempt #1 was accepted: faithful whether or not #2 is accepted yet");
			SlowRunnerReading(3, TimeSpan.FromSeconds(2), TimeSpan.FromMilliseconds(2009), 2, "Established", "Established").SeesOnlyTheBenchSeat.Should().BeTrue(
				"attempt #3 is in flight and attempts #1 and #2 were accepted");
		}

		/// <summary>
		/// #2499 (correctif a, suite): one reading as the probe serialized it on the slow runner of
		/// 2026-12-13 22:37Z — the fields the rule reads, plus the observed sentences. The attempt
		/// number and the states of the TCP rows are given: the two readings of the occurrence carry
		/// theirs, the others walk the states a reading of an attempt in flight can meet.
		/// </summary>
		private static ProbeReading SlowRunnerReading(int attempt, TimeSpan offset, TimeSpan elapsed, int benchAccepted, params string[] tcpStates)
		{
			return new ProbeReading
			{
				Call = 1,
				Attempt = attempt,
				Url = "http://127.0.0.1:57820/",
				Port = 57820,
				Offset = offset,
				Elapsed = elapsed,
				AtUtc = new DateTimeOffset(2026, 12, 13, 22, 37, 13, TimeSpan.Zero),
				ActiveConnections = tcpStates.Length,
				TcpStates = tcpStates,
				TcpDetail = tcpStates.Length == 0
					? "no connection to port 57820 in the TCP table"
					: $"{tcpStates.Length} connection(s) on port 57820 in the TCP table: {string.Join(", ", tcpStates)}",
				BenchStatus = $"waiting in AcceptSocket; accept thread Background; {benchAccepted} connection(s) accepted",
				BenchAccepted = benchAccepted,
				ClientThreadId = 158,
				ClientThreadState = "Stopped, not alive",
				PoolThreads = 20,
				PoolPending = 3,
			};
		}

		/// <summary>#2499 (correctif a, suite): the same reading, as the probe writes it when the TCP table is unreadable.</summary>
		private static ProbeReading UnreadableTableReading()
		{
			var reading = SlowRunnerReading(1, TimeSpan.FromSeconds(2), TimeSpan.FromMilliseconds(2009), 0);
			reading.ActiveConnections = -1;
			reading.TcpDetail = "the TCP table is unreadable (InvalidOperationException: the table did not answer)";
			return reading;
		}

		/// <summary>
		/// #2499 (P24-119): the rows of the machine's TCP table that concern the given port and
		/// are in the given state — WITHOUT the probe's filter. It is the witness of the control
		/// above: it shows what the table really holds, not what the probe kept.
		/// </summary>
		private static int CountRawRows(int port, TcpState state)
		{
			var table = IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpConnections();
			return table.Count(c =>
				(c.LocalEndPoint.Port == port || c.RemoteEndPoint.Port == port) && c.State == state);
		}

		/// <summary>
		/// #2499 (P24-119): an observer that HOLDS the client before it reaches the network. The
		/// production code calls the observer and then connects, so a hold inside
		/// <see cref="OnAttemptStarted"/> sits between the two: while the hold lasts, the client has
		/// issued no connect at all.
		/// </summary>
		private sealed class HoldingObserver : IDownloadObserver
		{
			private readonly IDownloadObserver _inner;
			private readonly TimeSpan _hold;
			private int _holding;

			public bool IsHolding => Volatile.Read(ref _holding) == 1;

			public HoldingObserver(IDownloadObserver inner, TimeSpan hold)
			{
				_inner = inner;
				_hold = hold;
			}

			public void OnSlotWaitEnded(string host, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, bool acquired) =>
				_inner.OnSlotWaitEnded(host, startedAtUtc, endedAtUtc, acquired);

			public void OnAttemptStarted(int attempt, string url, DateTimeOffset startedAtUtc)
			{
				// The inner observer FIRST: the probe must arm before the hold, so that its offsets
				// are counted from the attempt's own start.
				_inner.OnAttemptStarted(attempt, url, startedAtUtc);
				Volatile.Write(ref _holding, 1);
				try
				{
					Thread.Sleep(_hold);
				}
				finally
				{
					Volatile.Write(ref _holding, 0);
				}
			}

			public void OnAttemptEnded(int attempt, string url, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, int? statusCode, Exception exception) =>
				_inner.OnAttemptEnded(attempt, url, startedAtUtc, endedAtUtc, statusCode, exception);
		}

		/// <summary>
		/// #2499 (correctif a): an observer that ANNOUNCES each attempt to the bench, before the client
		/// can reach it. The production code calls <see cref="IDownloadObserver.OnAttemptStarted"/>
		/// with the attempt number and then connects, so the announcement sits between the two: when
		/// a connection arrives, the bench knows which attempt it belongs to.
		/// </summary>
		private sealed class AnnouncingObserver : IDownloadObserver
		{
			private readonly IDownloadObserver _inner;
			private readonly FlakyServer _bench;

			public AnnouncingObserver(IDownloadObserver inner, FlakyServer bench)
			{
				_inner = inner;
				_bench = bench;
			}

			public void OnSlotWaitEnded(string host, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, bool acquired) =>
				_inner.OnSlotWaitEnded(host, startedAtUtc, endedAtUtc, acquired);

			public void OnAttemptStarted(int attempt, string url, DateTimeOffset startedAtUtc)
			{
				// The bench FIRST: it must know the attempt before the client can connect.
				_bench.AttemptAnnounced(attempt);
				_inner.OnAttemptStarted(attempt, url, startedAtUtc);
			}

			public void OnAttemptEnded(int attempt, string url, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, int? statusCode, Exception exception) =>
				_inner.OnAttemptEnded(attempt, url, startedAtUtc, endedAtUtc, statusCode, exception);
		}

		/// <summary>
		/// #2499 (correctif a): what the bench knows of ONE call made against a per-attempt script —
		/// the attempts the client announced, and those whose request the bench read, in the order it
		/// read them. The difference of the two lists is the set of attempts ABSENT from the bench.
		/// </summary>
		private sealed class CallLedger
		{
			public IReadOnlyList<int> Announced { get; init; } = Array.Empty<int>();

			public IReadOnlyList<int> ReadAttempts { get; init; } = Array.Empty<int>();

			/// <summary>The attempts announced by the client of which the bench read no request.</summary>
			public IReadOnlyList<int> Absent => Announced.Where(a => !ReadAttempts.Contains(a)).ToArray();
		}

		/// <summary>Polls the bench's own state; false when the timeout ran out.</summary>
		private static bool WaitUntil(Func<bool> condition, TimeSpan timeout)
		{
			var stopwatch = Stopwatch.StartNew();
			while (!condition())
			{
				if (stopwatch.Elapsed >= timeout)
				{
					return false;
				}
				Thread.Sleep(1);
			}
			return true;
		}

		private static async Task<bool> WaitUntilAsync(Func<bool> condition, TimeSpan timeout)
		{
			var stopwatch = Stopwatch.StartNew();
			while (!condition())
			{
				if (stopwatch.Elapsed >= timeout)
				{
					return false;
				}
				await Task.Delay(1);
			}
			return true;
		}


		/// <summary>
		/// #2499 (counter-review of #2555, C1, then P24-106): "N requests on M connections" is blind
		/// to an attempt the server reads and never answers. Measured 2026-12-07: a third attempt
		/// that REACHES the server and is never answered leaves RequestCount = 3 and a null payload
		/// once the HttpClient timeout has run out — the persistent-503 test stayed green, 30 s later.
		/// P24-106 — the first discriminant was the CALL DURATION ("an attempt that expires costs the
		/// whole timeout, so a call where none does returns after its retries only"). Counter-review of
		/// #2568, then re-measured at the source: in run 47996378089 (attempt 1, Debug leg) the test
		/// that went red is the 30-iteration witness below, in 54 s, and ONE of its calls lasted
		/// 32.142 s with NO attempt expired — 90 requests on 90 connections, 60 failed attempts all
		/// HttpRequestException, not one TaskCanceledException in the job log, the first attempt of
		/// that call returning 27.659 s after the call began (derived from the logger's clock); the
		/// two 503 tests passed (5 s and 232 ms). The guard was red while its premise — "the call is
		/// long because an attempt expired" — was false. Duration is a property of the runner; it
		/// cannot witness a property of the code. The discriminant is now a SERVER-SIDE FACT — how many
		/// requests the server committed to answering — so the assertion reads the same on an idle
		/// workstation and on a slow agent.
		/// What the count does NOT see, and why that is wanted: a request the bench had to DROP and
		/// closes late lets the client take one expiry; production retries through and the count keeps
		/// its expected value (counter-review M3, measured by the reviewer: one expiry, test green).
		/// The guard judges the bench, not the runner's speed.
		/// <paramref name="elapsed"/> is carried for the failure MESSAGE only and is never asserted:
		/// that is the whole point of P24-106.
		/// <param name="trace">P24-108: the trace of the call, carried for the failure MESSAGE only —
		/// it names the boundary of each attempt, the inner exception, the wait for the per-host
		/// slot and the pool state at the worst moment. It is never asserted: an assertion on it
		/// would be an assertion on the machine, which is what P24-106 removed.
		/// </summary>
		private static void AssertNoAttemptLeftUnanswered(int expectedAnswers, FlakyServer server, TimeSpan elapsed, DownloadTrace? trace = null)
		{
			server.AnsweredCount.Should().Be(expectedAnswers,
				$"{Report(server, elapsed, trace)}: every request the bench had to ANSWER was answered — a request " +
				$"the server reads and never answers is invisible to the request count and makes the client " +
				$"wait for the whole HttpClient timeout; the count is a server-side fact, not a duration, " +
				$"so a slow machine cannot make this assertion fail");
		}

		/// <summary>Wall-clock time of one download call, to carry it into the failure messages.</summary>
		private static async Task<(T Value, TimeSpan Elapsed)> Timed<T>(Func<Task<T>> call)
		{
			var stopwatch = Stopwatch.StartNew();
			var value = await call();
			stopwatch.Stop();
			return (value, stopwatch.Elapsed);
		}

		private static string Report(FlakyServer server, TimeSpan elapsed, DownloadTrace? trace = null) =>
			$"{server.Describe()}, {elapsed.TotalMilliseconds:F0} ms" +
			(trace == null ? string.Empty : $"{Environment.NewLine}  client: {trace.Describe()}{Environment.NewLine}  server: {server.DescribeAcceptances()}") +
			(server.ExpiredConnectionCount > 0 ? $"{Environment.NewLine}  expired: {server.DescribeExpiries()}" : string.Empty);


		/// <summary>
		/// Minimal local HTTP server answering from a per-request responder, so the retry
		/// logic is exercised against a real HttpClient round-trip instead of a mock.
		/// #2499: three sources of non-determinism removed, each one a hypothesis of the
		/// 2026-12-04 flake (RequestCount 2 instead of 3, 41 s — a 30 s HttpClient timeout
		/// on an attempt the server did not count):
		///   1. no port window: the listener binds port 0 and the effective port is read
		///      back — the old probe-then-reopen left a gap in which another process could
		///      take the port and accept the third connection without ever answering;
		///   2. no thread-pool dependency: accept and serving run on dedicated threads —
		///      a continuation starved by a loaded CI runner delayed the accept while the
		///      client was already waiting for a response;
		///   3. no socket reuse: every response says <c>Connection: close</c>, so the
		///      shared HttpClient cannot replay the third attempt on a pooled socket the
		///      server has already closed.
		/// The 127.0.0.1 URL also removes the IPv6-first resolution race against an
		/// IPv4-only listener. Counters keep the assertion meaning identical (one count
		/// per accepted request); <see cref="ConnectionCount"/> is extra diagnostics.
		/// Counter-review of #2555 — two facts about this bench that the list above did not say:
		///   - the host change (localhost → 127.0.0.1) is a FOURTH difference:
		///     <c>GetDocumentPayload</c> serialises per host, so the two benches never share
		///     a semaphore key (measured: no other test of this assembly downloads over an
		///     http loopback URL, so neither bench could wait for another test's slot);
		///   - <c>Connection: close</c> on every response removes ALL connection reuse: a
		///     retry is never replayed here on a kept-alive connection, as it usually is in
		///     production (5/10/20 s backoff) — that path is no longer exercised.
		/// </summary>
		private sealed class FlakyServer : IDisposable
		{
			private readonly TcpListener _listener;
			private readonly Thread _acceptThread;
			private readonly Func<int, (int Status, string Body)>? _responder;
			private readonly Func<int, bool>? _dropBeforeAnswering;
			private readonly Queue<(int Status, string Body, bool Drop)> _script = new Queue<(int Status, string Body, bool Drop)>();
			// #2499 (correctif a): the script indexed on the ATTEMPT NUMBER, and the ledger it is played
			// against — see ReplayPerAttempt. Empty: the bench is not in per-attempt mode and nothing
			// below behaves differently. All of it is read and written under the lock of _script.
			private (int Status, string Body, bool Drop)[] _scriptByAttempt = Array.Empty<(int Status, string Body, bool Drop)>();
			private int _callSequence;
			private int _announcedAttempt;
			private readonly List<int> _announced = new List<int>();
			private readonly List<int> _readAttempts = new List<int>();
			private int _lateReads;
			private int _unscriptedReads;
			private int _playedAbsent;
			private volatile Func<int, TimeSpan>? _holdUnread;
			private readonly List<Thread> _workers = new List<Thread>();
			private readonly List<AcceptanceRecord> _acceptances = new List<AcceptanceRecord>();
			private readonly List<ExpiryRecord> _expiries = new List<ExpiryRecord>();
			private int _connectionCount;
			private int _requestCount;
			private int _answeredCount;
			private int _expiredConnectionCount;
			private volatile bool _stopping;
			// #2499 (P24-119): the gate of the accept thread — the bench's accept thread waits here
			// before it dequeues a connection. The kernel completes the handshake whatever the
			// application does, so a connection held at the gate is ESTABLISHED in the TCP table
			// and accepted by nobody: that is the reading the probe's second control needs.
			private readonly ManualResetEventSlim _acceptGate = new ManualResetEventSlim(true);
			private volatile string _acceptPhase = "starting";

			public string Url { get; }


			/// <summary>
			/// P24-108: how long the server HOLDS request number n between reading it and committing to
			/// answer it (null or zero: no hold). The hold sits exactly between the two instants of that
			/// request's acceptance record, so a provoked hold shows there and nowhere else.
			/// </summary>
			public Func<int, TimeSpan>? HoldBeforeAnswering { get; set; }

			/// <summary>
			/// #2499 (correctif a): how long the bench HOLDS the connection of attempt n after accepting
			/// it, WITHOUT reading a byte, before closing it (null or zero: the request is read as
			/// usual). A non-zero hold PLAYS an attempt absent from the bench — the seat of the CI
			/// occurrence of 2026-12-12 16:05Z. It is the provocation of the controls, never something
			/// a test that measures the transport sets.
			/// </summary>
			public Func<int, TimeSpan>? HoldUnread
			{
				get => _holdUnread;
				set => _holdUnread = value;
			}

			public int RequestCount => Volatile.Read(ref _requestCount);

			public int ConnectionCount => Volatile.Read(ref _connectionCount);

			/// <summary>
			/// #2499 (correctif a): connections the bench held unread, then closed, because
			/// <see cref="HoldUnread"/> said so — the count of played absences.
			/// </summary>
			public int PlayedAbsent => Volatile.Read(ref _playedAbsent);

			/// <summary>
			/// #2499 (correctif a): requests read on a connection the bench accepted before the call in
			/// progress announced its first attempt — the request of an earlier call, read late. It
			/// belongs to no attempt of the current call: it consumes no entry and is closed without
			/// an answer.
			/// </summary>
			public int LateReads => Volatile.Read(ref _lateReads);

			/// <summary>
			/// #2499 (correctif a): requests read for an attempt whose request the bench had ALREADY
			/// read — a second connection during one attempt. They never consume another attempt's
			/// entry: closed without an answer. Every request the bench reads falls in exactly one of
			/// three counts — booked to an attempt of its call, <see cref="LateReads"/>, or this one —
			/// which is what lets a test reconcile the raw counter with the ledger.
			/// </summary>
			public int UnscriptedReads => Volatile.Read(ref _unscriptedReads);

			/// <summary>#2499 (correctif a): the ledger of the call in progress — since the last <see cref="ReplayPerAttempt"/>.</summary>
			public CallLedger Ledger
			{
				get
				{
					lock (_script)
					{
						return new CallLedger { Announced = _announced.ToArray(), ReadAttempts = _readAttempts.ToArray() };
					}
				}
			}

			/// <summary>
			/// #2499 (P24-108, suite): how long the bench waits for the head of a request on an accepted
			/// connection before giving that connection up. The default is the CLIENT's own budget
			/// plus a margin — the server must not give up before the client does, or the request is
			/// never read and the scripted queue shifts (see <see cref="ServerPatience"/>). A control
			/// shortens it to provoke an expiry, which is the only way to see the expiry record.
			/// </summary>
			public TimeSpan ReceiveTimeout { get; set; } = ServerPatience;

			/// <summary>The port the listener actually bound — the bench binds port 0.</summary>
			public int Port => ((IPEndPoint)_listener.LocalEndpoint).Port;

			/// <summary>
			/// #2499 (P24-119): the gate of the accept thread. Closed, it holds the bench's accept
			/// thread BEFORE it dequeues a connection — the connection is then established by the
			/// kernel and accepted by nobody. Opened, it lets the accept thread through.
			/// </summary>
			public ManualResetEventSlim AcceptGate => _acceptGate;

			/// <summary>
			/// #2499 (P24-119): where the bench's accept thread stands, as a sentence — the seat the
			/// probe reads when a connection is established but nobody answered it.
			/// </summary>
			public string AcceptThreadStatus() =>
				$"{_acceptPhase}; accept thread {_acceptThread?.ThreadState.ToString() ?? "?"}; {ConnectionCount} connection(s) accepted";

			/// <summary>
			/// #2499 (P24-108, suite): connections accepted and closed WITHOUT any request read — the bench
			/// gave up while the client was still writing. Before this counter existed, such a
			/// connection left no trace at all.
			/// </summary>
			public int ExpiredConnectionCount => Volatile.Read(ref _expiredConnectionCount);

			/// <summary>
			/// #2499 (P24-108, suite): one record per expired connection — accepted, then closed without a
			/// request. The wait that preceded the expiry is carried, so the reader can tell a
			/// patience too short from a patience never reached.
			/// </summary>
			public IReadOnlyList<ExpiryRecord> Expiries
			{
				get { lock (_expiries) { return _expiries.ToArray(); } }
			}

			/// <summary>
			/// P24-106: requests the server has committed to answering (the count is taken BEFORE the
			/// response is written). It is the load-independent witness that replaced the call duration:
			/// a request the server read and had to answer, and never answered, leaves this count one
			/// short of <see cref="RequestCount"/>, whatever the machine's load, whereas the duration
			/// said the same thing only when the runner was idle. A request the bench had to DROP is not
			/// counted here by design: closed late, it costs the client one expiry and production
			/// retries through, so the count keeps its expected value and the test stays green
			/// (counter-review M3). Counting at commitment rather than after the
			/// write removes a race the other order would introduce: the client holds its response as
			/// soon as the bytes are in its socket, and a counter incremented after <c>Send</c> can lag
			/// that return by a scheduler slice — the very class of race #2499 removed from this bench.
			/// The residual window (a committed answer whose write then throws) is covered by the
			/// assertions on the payload and on the request count, which the same failure moves — on
			/// five of the six tests this class had when P24-106 was written. NOT on
			/// <see cref="GetDocumentPayload_ReturnsNull_WhenTransientFailurePersistsAfterAllRetries"/>:
			/// there a null payload and three requests are the two expected values and the third attempt
			/// is the last authorised one, so no replay can move a counter — a write that fails after
			/// the commitment passes.
			/// </summary>
			public int AnsweredCount => Volatile.Read(ref _answeredCount);

			/// <summary>#2499 (P24-105): one request that is read, counted and dropped without a byte of response.</summary>
			public static (int Status, string Body, bool Drop) Drop() => (0, string.Empty, true);

			/// <summary>#2499 (P24-105): one request answered with a status and a body.</summary>
			public static (int Status, string Body, bool Drop) Answer(int status, string body) => (status, body, false);

			/// <summary>
			/// #2499 (P24-105): replace the per-request behaviours by an explicit queue. The next
			/// requests consume it in order, whatever their absolute number — that is what lets a
			/// 30-iteration test replay the same "drop, drop, answer" sequence 30 times. Behaviour
			/// is deterministic: exhausting the queue closes the connection (and the count of
			/// requests is asserted, so an early exhaustion cannot pass unnoticed).
			/// </summary>
			public void Replay(params (int Status, string Body, bool Drop)[] behaviours)
			{
				lock (_script)
				{
					_script.Clear();
					_scriptByAttempt = Array.Empty<(int Status, string Body, bool Drop)>();
					foreach (var behaviour in behaviours)
					{
						_script.Enqueue(behaviour);
					}
				}
			}

			/// <summary>
			/// #2499 (correctif a): replace the behaviours by a script indexed on the ATTEMPT NUMBER the
			/// client announces — entry n is played for attempt n of each call — and open the ledger of
			/// a new call. A request the bench never reads consumes nothing: an attempt that reaches the
			/// bench late or never no longer shifts the later ones, as the read-order queue of
			/// <see cref="Replay"/> made them shift (four occurrences on CI, #2499). The bench must then
			/// be told each attempt before the client connects (<see cref="AttemptAnnounced"/>, through
			/// <see cref="AnnouncingObserver"/>). A request of an attempt with no entry left — the script
			/// is shorter than the attempt number, or the entry was already played — is read, counted and
			/// closed without an answer: never answered from another attempt's entry.
			/// </summary>
			public void ReplayPerAttempt(params (int Status, string Body, bool Drop)[] behaviours)
			{
				lock (_script)
				{
					_script.Clear();
					_scriptByAttempt = behaviours;
					_callSequence++;
					_announcedAttempt = 0;
					_announced.Clear();
					_readAttempts.Clear();
				}
			}

			/// <summary>
			/// #2499 (correctif a): the client announced attempt n — it is about to connect. Every
			/// connection the bench accepts from now on carries that number, until the next
			/// announcement or the next call.
			/// </summary>
			public void AttemptAnnounced(int attempt)
			{
				lock (_script)
				{
					_announcedAttempt = attempt;
					_announced.Add(attempt);
				}
			}

			private (int Status, string Body, bool Drop)? NextScripted()
			{
				lock (_script)
				{
					return _script.Count > 0 ? _script.Dequeue() : ((int, string, bool)?)null;
				}
			}

			/// <param name="responder">Status and body of each request that is answered. Null: the per-request behaviours are given by <see cref="Replay"/>.</param>
			/// <param name="dropBeforeAnswering">
			/// #2499 (P24-105): when it returns true for a request, the request IS counted (it reached
			/// the server and was fully read) and the connection is closed without a single byte of
			/// response — the client then takes the catch branch of GetDocumentPayload instead of
			/// the status branch. Existing callers keep their behaviour (null: always answer).
			/// </param>
			public FlakyServer(Func<int, (int Status, string Body)>? responder = null, Func<int, bool>? dropBeforeAnswering = null, bool holdAccepts = false)
			{
				_responder = responder;
				_dropBeforeAnswering = dropBeforeAnswering;
				_listener = new TcpListener(IPAddress.Loopback, 0);
				_listener.Start();
				var port = ((IPEndPoint)_listener.LocalEndpoint).Port;
				Url = $"http://127.0.0.1:{port}/";
				// #2499 (P24-119): the gate is closed BEFORE the accept thread starts, so the thread
				// waits at it from its very first moment — it dequeues nothing the test did not ask
				// it to.
				if (holdAccepts)
				{
					_acceptGate.Reset();
				}
				_acceptThread = new Thread(AcceptLoop) { IsBackground = true, Name = "FlakyServer-accept" };
				_acceptThread.Start();
			}

			public string Describe() =>
				$"{RequestCount} request(s) on {ConnectionCount} connection(s) to {Url}" +
				(ExpiredConnectionCount > 0
					? $", {ExpiredConnectionCount} connection(s) expired before any request"
					: string.Empty);


			/// <summary>
			/// P24-108: the server-side clock of every request read so far, in the order they were read
			/// — one record per request, numbered the way <see cref="RequestCount"/> counts them.
			/// </summary>
			public IReadOnlyList<AcceptanceRecord> Acceptances
			{
				get { lock (_acceptances) { return _acceptances.ToArray(); } }
			}

			public string DescribeAcceptances()
			{
				var acceptances = Acceptances;
				return acceptances.Count == 0
					? "no request read"
					: string.Join(", ", acceptances.Select(a => a.Describe()));
			}

			/// <summary>
			/// #2499 (P24-108, suite): the expired connections, in the order they expired.
			/// </summary>
			public string DescribeExpiries()
			{
				var expiries = Expiries;
				return expiries.Count == 0
					? "no connection expired"
					: string.Join(", ", expiries.Select(e => e.Describe()));
			}

			private void RecordAcceptance(int requestNumber, DateTimeOffset readAtUtc, DateTimeOffset? answeredAtUtc)
			{
				lock (_acceptances)
				{
					_acceptances.Add(new AcceptanceRecord
					{
						RequestNumber = requestNumber,
						ReadAtUtc = readAtUtc,
						AnsweredAtUtc = answeredAtUtc
					});
				}
			}

			/// <summary>
			/// #2499 (P24-108, suite): a connection accepted and closed without any request read. The count
			/// is taken first, so a reader that sees the count also sees the record.
			/// </summary>
			private void RecordExpiry(int connectionNumber, DateTimeOffset acceptedAtUtc)
			{
				Interlocked.Increment(ref _expiredConnectionCount);
				lock (_expiries)
				{
					_expiries.Add(new ExpiryRecord
					{
						ConnectionNumber = connectionNumber,
						AcceptedAtUtc = acceptedAtUtc,
						ExpiredAtUtc = DateTimeOffset.UtcNow
					});
				}
			}

			private void AcceptLoop()
			{
				while (!_stopping)
				{
					Socket socket;
					try
					{
						// #2499 (P24-119): the gate — held, this thread dequeues no connection at all.
						_acceptPhase = "waiting at the accept gate";
						_acceptGate.Wait();
						_acceptPhase = "waiting in AcceptSocket";
						socket = _listener.AcceptSocket();
					}
					catch (Exception)
					{
						// listener stopped — exit the loop
						return;
					}

					var acceptedAtUtc = DateTimeOffset.UtcNow;
					// #2499 (correctif a): the connection carries the call and the attempt that were in
					// progress when the bench accepted it — the request it will hold belongs to them,
					// whenever it is read. The stamp is taken BEFORE the connection is counted, so a
					// reader that sees the count also sees a stamped connection.
					int callSequence;
					int announcedAttempt;
					lock (_script)
					{
						callSequence = _callSequence;
						announcedAttempt = _announcedAttempt;
					}
					var connectionNumber = Interlocked.Increment(ref _connectionCount);
					_acceptPhase = $"accepted connection #{connectionNumber}";
					var worker = new Thread(() => Serve(socket, connectionNumber, acceptedAtUtc, callSequence, announcedAttempt)) { IsBackground = true, Name = "FlakyServer-serve" };
					lock (_workers)
					{
						_workers.Add(worker);
					}
					worker.Start();
				}
			}

			private void Serve(Socket socket, int connectionNumber, DateTimeOffset acceptedAtUtc, int callSequence, int announcedAttempt)
			{
				try
				{
					socket.ReceiveTimeout = (int)ReceiveTimeout.TotalMilliseconds;
					// #2499 (correctif a): the played absence — accepted, held without a byte read, then
					// closed. A dedicated thread, never a pool one: the hold blocks it and nothing else.
					var unreadHold = _holdUnread?.Invoke(announcedAttempt) ?? TimeSpan.Zero;
					if (unreadHold > TimeSpan.Zero)
					{
						Interlocked.Increment(ref _playedAbsent);
						Thread.Sleep(unreadHold);
						try
						{
							socket.Close(0);
						}
						catch (Exception)
						{
							// already closed by the client
						}
						return;
					}
					var head = new StringBuilder();
					var buffer = new byte[4096];
					while (!head.ToString().EndsWith("\r\n\r\n", StringComparison.Ordinal))
					{
						var read = socket.Receive(buffer);
						if (read <= 0)
						{
							return;
						}
						head.Append(Encoding.ASCII.GetString(buffer, 0, read));
						if (head.Length > 64 * 1024)
						{
							return; // malformed request — do not buffer forever
						}
					}

					// P24-108: the server-side clock of THIS request — sampled the moment its head is fully
					// read. The commitment to answer is sampled below, at the count P24-106 asserts. Read
					// against the client-side boundaries of the trace, the two clocks say where a long attempt
					// spent its time: before the request reached the server, between the read and the
					// commitment, or after it.
					var readAtUtc = DateTimeOffset.UtcNow;
					var requestNumber = Interlocked.Increment(ref _requestCount);
					(int Status, string Body, bool Drop)? scripted;
					var closeWithoutAnswer = false;
					lock (_script)
					{
						if (_scriptByAttempt.Length > 0)
						{
							// #2499 (correctif a): the request is booked to the attempt its connection
							// carries, and the script is played by that number — never by the order in
							// which requests are read.
							if (callSequence != _callSequence || announcedAttempt == 0)
							{
								_lateReads++;
								closeWithoutAnswer = true;
								scripted = null;
							}
							else if (_readAttempts.Contains(announcedAttempt))
							{
								_unscriptedReads++;
								closeWithoutAnswer = true;
								scripted = null;
							}
							else if (announcedAttempt > _scriptByAttempt.Length)
							{
								// Read and booked — it is a request of an attempt of this call — but the script
								// has no entry for that attempt. Counted ONCE, here: the raw counter and the
								// ledger reconcile on it.
								_readAttempts.Add(announcedAttempt);
								closeWithoutAnswer = true;
								scripted = null;
							}
							else
							{
								_readAttempts.Add(announcedAttempt);
								scripted = _scriptByAttempt[announcedAttempt - 1];
							}
						}
						else
						{
							scripted = NextScripted();
						}
					}
					var drop = closeWithoutAnswer || (scripted?.Drop ?? (_dropBeforeAnswering?.Invoke(requestNumber) == true));
					var (statusCode, body) = scripted.HasValue
						? (scripted.Value.Status, scripted.Value.Body)
						: _responder?.Invoke(requestNumber) ?? (503, "unavailable");
					if (drop)
					{
						RecordAcceptance(requestNumber, readAtUtc, null);
						// Abort rather than Shutdown: the client sees a connection reset with an
						// unfinished response (HttpRequestException), whatever its buffering state.
						try
						{
							socket.Close(0);
						}
						catch (Exception)
						{
							// already closed by the client
						}
						return;
					}
					var payload = Encoding.UTF8.GetBytes(body);
					var reason = statusCode == 503 ? "Service Unavailable" : statusCode == 404 ? "Not Found" : "OK";
					var head0 = $"HTTP/1.1 {statusCode} {reason}\r\nContent-Type: application/json\r\n" +
					            $"Content-Length: {payload.Length}\r\nConnection: close\r\n\r\n";
					// P24-108: the provoked hold of the controls — between the read and the commitment.
					var hold = HoldBeforeAnswering?.Invoke(requestNumber) ?? TimeSpan.Zero;
					if (hold > TimeSpan.Zero)
					{
						// a dedicated thread, never a pool one: the hold blocks it and nothing else
						Thread.Sleep(hold);
					}
					// P24-106: counted BEFORE the first byte goes out — see AnsweredCount. P24-108: the same
					// instant is the "answered at" of the acceptance record, so the two readings of one
					// commitment cannot disagree.
					var committedAtUtc = DateTimeOffset.UtcNow;
					RecordAcceptance(requestNumber, readAtUtc, committedAtUtc);
					Interlocked.Increment(ref _answeredCount);
					socket.Send(Encoding.ASCII.GetBytes(head0));
					socket.Send(payload);
					socket.Shutdown(SocketShutdown.Send);
				}
				catch (SocketException ex) when (ex.SocketErrorCode == SocketError.TimedOut)
				{
					// #2499 (P24-108, suite): the bench gave up on a connection the client had not finished
					// writing on. No request was read, so nothing is counted and the scripted queue
					// does not move — the record is what makes that visible.
					RecordExpiry(connectionNumber, acceptedAtUtc);
				}
				catch (Exception)
				{
					// connection aborted by the client — nothing to answer
				}
				finally
				{
					try
					{
						socket.Dispose();
					}
					catch (Exception)
					{
						// already disposed
					}
				}
			}

			public void Dispose()
			{
				// #2499 (P24-119): the accept thread may be waiting at the gate — let it through
				// before the listener stops, so it never blocks on a gate nobody will open.
				_acceptGate.Set();
				_stopping = true;
				try
				{
					_listener.Stop();
				}
				catch (Exception)
				{
					// already stopped
				}
				try
				{
					_acceptThread.Join(TimeSpan.FromSeconds(2));
				}
				catch (Exception)
				{
					// the accept thread never outlives the listener by design
				}
				Thread[] workers;
				lock (_workers)
				{
					workers = _workers.ToArray();
				}
				foreach (var worker in workers)
				{
					try
					{
						worker.Join(TimeSpan.FromSeconds(2));
					}
					catch (Exception)
					{
						// a worker blocked on a dead connection times out on its own
					}
				}
			}
		}
	}
}
