using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using FluentAssertions;
using Xunit;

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
		/// P24-105 (angle mort relevé dans #2555, #458): the four tests above all reach a STATUS CODE,
		/// so they only exercise the <c>retryIndex &lt; retryDelays.Length</c> predicate of the
		/// status branch. No test produced an exception before 2026-12-08: on the catch branch,
		/// <c>retryIndex &gt;= retryDelays.Length</c> was free to change to <c>&gt;</c> with the
		/// whole class still green (replayed on this bench before these two tests existed).
		/// The witness produces the exception WITHOUT waiting for the HttpClient timeout (30 s per
		/// attempt): the server accepts the connection, reads the request and drops the socket
		/// without writing a byte, so the client sees <see cref="System.Net.Http.HttpRequestException"/>
		/// in milliseconds — measured below. The guard is the same in every test of this class since
		/// P24-106: it counts what the server answered, never how long the call took.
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
		/// </summary>
		[Fact]
		public async Task GetDocumentPayload_RetriesDroppedConnection_AndSucceedsOnLastAuthorisedAttempt()
		{
			// >= → > makes the LAST authorised attempt fall into the retry branch when every attempt
			// drops; the persistent-drop test below is the one that turns red on it (measured).
			// An iteration outcome is recorded and asserted AFTER the loop, and an exception from
			// the production call is itself an iteration failure: a failure that surfaces as an
			// exception mid-loop must not leave the remaining assertions unrun and unnoticed.
			//
			// Behaviours are QUEUED, not derived from the absolute request number: a predicate like
			// "n < 3" would drop two connections for the whole lifetime of the server, not two per
			// call (measured on the same draft: the 2nd iteration made 1 request). The same queue —
			// drop, drop, answer 200 — is replayed for each of the 30 iterations.
			var server = new FlakyServer();
			try
			{
				var worst = TimeSpan.Zero;
				var iterations = new List<string>();
				for (var i = 1; i <= ExceptionWitnessIterations; i++)
				{
					server.Replay(FlakyServer.Drop(), FlakyServer.Drop(), FlakyServer.Answer(200, "{\"name\":\"ok\"}"));
					var requestsBefore = server.RequestCount;
					var connectionsBefore = server.ConnectionCount;
					var elapsed = TimeSpan.Zero;
					DocumentPayload? payload = null;
					Exception? failure = null;
					try
					{
						(payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays));
					}
					catch (Exception ex)
					{
						failure = ex;
					}
					var requests = server.RequestCount - requestsBefore;
					var connections = server.ConnectionCount - connectionsBefore;
					if (failure is null && payload is not null && requests == 3 && connections == 3 &&
					    Encoding.UTF8.GetString(payload.Content).Contains("\"ok\""))
					{
						iterations.Add(string.Empty);
					}
					else
					{
						iterations.Add(
							$"iteration {i}: expected a payload on the 3rd (last authorised) attempt, got " +
							$"{(failure is null ? "no exception" : failure.GetType().Name + ": " + failure.Message)}, " +
							$"payload {(payload is null ? "null" : "non-null")}, {requests} request(s), {connections} connection(s)");
					}
					if (elapsed > worst)
					{
						worst = elapsed;
					}
				}
				iterations.Where(s => s.Length > 0).Should().BeEmpty(
					$"{ExceptionWitnessIterations} iterations of drop, drop, answer-on-the-last-authorised-attempt ({Report(server, worst)})");
				server.RequestCount.Should().Be(3 * ExceptionWitnessIterations,
					$"{ExceptionWitnessIterations} iterations, each exactly 3 attempts — the count is derived, not assumed ({Report(server, worst)})");
				// One answer per iteration: the last authorised attempt is the only one that is answered.
				AssertNoAttemptLeftUnanswered(ExceptionWitnessIterations, server, worst);
			}
			finally
			{
				server.Dispose();
			}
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
				var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays));

				payload.Should().BeNull("a persistent connection drop must surface as null, not as an exception");
				server.RequestCount.Should().Be(3,
					$"initial attempt + 2 retries, then give up ({Report(server, elapsed)})");
				server.ConnectionCount.Should().Be(3, $"one connection per attempt ({Report(server, elapsed)})");
				// No answer at all: every attempt is dropped by design. A count of 1 or more here would
				// mean the drop path answered something — a different bench, not this contract.
				AssertNoAttemptLeftUnanswered(0, server, elapsed);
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

			var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays));

			payload.Should().NotBeNull($"the third attempt succeeds — it is the last one the budget authorises ({Report(server, elapsed)})");
			Encoding.UTF8.GetString(payload.Content).Should().Contain("\"ok\"");
			server.RequestCount.Should().Be(3, $"the transient 503s are retried through ({Report(server, elapsed)})");
			// Three attempts read, three committed answers — 503, 503, 200.
			AssertNoAttemptLeftUnanswered(3, server, elapsed);
		}

		[Fact]
		public async Task GetDocumentPayload_ReturnsNull_WhenTransientFailurePersistsAfterAllRetries()
		{
			using var server = new FlakyServer(_ => (503, "unavailable"));

			var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(FastDelays));

			payload.Should().BeNull("a persistent failure must surface as null, not as an exception");
			server.RequestCount.Should().Be(3,
				$"initial attempt + 2 retries, then give up — {Report(server, elapsed)} (a request on a connection that never arrived means the client timed out before reaching the server)");
			// The C1 witness, now load-independent: three 503s answered. If the third attempt had been
			// read and left unanswered, the payload would still be null and RequestCount still 3 — only
			// this count separates the give-up branch from an expiry.
			AssertNoAttemptLeftUnanswered(3, server, elapsed);
		}

		[Fact]
		public async Task GetDocumentPayload_DoesNotRetry_Permanent404()
		{
			using var server = new FlakyServer(_ => (404, "not found"));

			var (payload, elapsed) = await Timed(() => server.Url.GetDocumentPayload(new[] { TimeSpan.FromSeconds(30) }));

			payload.Should().BeNull();
			server.RequestCount.Should().Be(1, $"404 is permanent — a retry would only add a 30 s delay before the same verdict ({Report(server, elapsed)})");
			AssertNoAttemptLeftUnanswered(1, server, elapsed);
		}

		[Fact]
		public async Task GetCardSetDocument_FailedDownload_ThrowsNamingCardSetAndUrl()
		{
			using var server = new FlakyServer(_ => (404, "not found"));
			var cardSetInfo = new CardSetInfo
			{
				DataSet = KnownCardSets.Scenarii,
				JsonFilePathDebug = server.Url + "template.json",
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
			AssertNoAttemptLeftUnanswered(1, server, elapsed);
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
		/// </summary>
		private static void AssertNoAttemptLeftUnanswered(int expectedAnswers, FlakyServer server, TimeSpan elapsed)
		{
			server.AnsweredCount.Should().Be(expectedAnswers,
				$"{Report(server, elapsed)}: every request the bench had to ANSWER was answered — a request " +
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

		private static string Report(FlakyServer server, TimeSpan elapsed) =>
			$"{server.Describe()}, {elapsed.TotalMilliseconds:F0} ms";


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
			private readonly List<Thread> _workers = new List<Thread>();
			private int _connectionCount;
			private int _requestCount;
			private int _answeredCount;
			private volatile bool _stopping;

			public string Url { get; }

			public int RequestCount => Volatile.Read(ref _requestCount);

			public int ConnectionCount => Volatile.Read(ref _connectionCount);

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
			/// assertions on the payload and on the request count, which the same failure moves.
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
					foreach (var behaviour in behaviours)
					{
						_script.Enqueue(behaviour);
					}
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
			public FlakyServer(Func<int, (int Status, string Body)>? responder = null, Func<int, bool>? dropBeforeAnswering = null)
			{
				_responder = responder;
				_dropBeforeAnswering = dropBeforeAnswering;
				_listener = new TcpListener(IPAddress.Loopback, 0);
				_listener.Start();
				var port = ((IPEndPoint)_listener.LocalEndpoint).Port;
				Url = $"http://127.0.0.1:{port}/";
				_acceptThread = new Thread(AcceptLoop) { IsBackground = true, Name = "FlakyServer-accept" };
				_acceptThread.Start();
			}

			public string Describe() =>
				$"{RequestCount} request(s) on {ConnectionCount} connection(s) to {Url}";

			private void AcceptLoop()
			{
				while (!_stopping)
				{
					Socket socket;
					try
					{
						socket = _listener.AcceptSocket();
					}
					catch (Exception)
					{
						// listener stopped — exit the loop
						return;
					}

					Interlocked.Increment(ref _connectionCount);
					var worker = new Thread(() => Serve(socket)) { IsBackground = true, Name = "FlakyServer-serve" };
					lock (_workers)
					{
						_workers.Add(worker);
					}
					worker.Start();
				}
			}

			private void Serve(Socket socket)
			{
				try
				{
					socket.ReceiveTimeout = 5000;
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

					var requestNumber = Interlocked.Increment(ref _requestCount);
					var scripted = NextScripted();
					var drop = scripted?.Drop ?? (_dropBeforeAnswering?.Invoke(requestNumber) == true);
					var (statusCode, body) = scripted.HasValue
						? (scripted.Value.Status, scripted.Value.Body)
						: _responder?.Invoke(requestNumber) ?? (503, "unavailable");
					if (drop)
					{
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
					// P24-106: counted BEFORE the first byte goes out — see AnsweredCount.
					Interlocked.Increment(ref _answeredCount);
					socket.Send(Encoding.ASCII.GetBytes(head0));
					socket.Send(payload);
					socket.Shutdown(SocketShutdown.Send);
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
