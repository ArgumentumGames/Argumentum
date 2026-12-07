using System;
using System.Collections.Generic;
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
		private static readonly TimeSpan[] FastDelays = { TimeSpan.FromMilliseconds(20), TimeSpan.FromMilliseconds(20), TimeSpan.FromMilliseconds(20) };

		[Fact]
		public async Task GetDocumentPayload_RetriesTransient503_AndSucceeds()
		{
			using var server = new FlakyServer(n => n < 3 ? (503, "unavailable") : (200, "{\"name\":\"ok\"}"));

			var payload = await server.Url.GetDocumentPayload(FastDelays);

			payload.Should().NotBeNull("the third attempt succeeds, so the transient 503s must be retried through");
			Encoding.UTF8.GetString(payload.Content).Should().Contain("\"ok\"");
			server.RequestCount.Should().Be(3, $"the transient 503s are retried through ({server.Describe()})");
		}

		[Fact]
		public async Task GetDocumentPayload_ReturnsNull_WhenTransientFailurePersistsAfterAllRetries()
		{
			using var server = new FlakyServer(_ => (503, "unavailable"));
			var delays = new[] { TimeSpan.FromMilliseconds(20), TimeSpan.FromMilliseconds(20) };

			var payload = await server.Url.GetDocumentPayload(delays);

			payload.Should().BeNull("a persistent failure must surface as null, not as an exception");
			server.RequestCount.Should().Be(3,
				$"initial attempt + 2 retries, then give up — {server.Describe()} (a request on a connection that never arrived means the client timed out before reaching the server)");
		}

		[Fact]
		public async Task GetDocumentPayload_DoesNotRetry_Permanent404()
		{
			using var server = new FlakyServer(_ => (404, "not found"));

			var payload = await server.Url.GetDocumentPayload(new[] { TimeSpan.FromSeconds(30) });

			payload.Should().BeNull();
			server.RequestCount.Should().Be(1, $"404 is permanent — a retry would only add a 30 s delay before the same verdict ({server.Describe()})");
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

			var act = async () => await cardSetInfo.GetCardSetDocument(config);

			(await act.Should().ThrowAsync<InvalidOperationException>())
				.WithMessage($"*{KnownCardSets.Scenarii}*{server.Url}template.json*");
		}


		/// <summary>
		/// Minimal local HTTP server answering from a per-request responder, so the retry
		/// logic is exercised against a real HttpClient round-trip instead of a mock.
		/// #2499: three sources of non-determinism removed, each one a hypothesis of the
		/// 2026-12-04 flake (RequestCount 2 instead of 3, 41 s — a 30 s HttpClient timeout
		/// on the third attempt, which never reached the server):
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
		/// </summary>
		private sealed class FlakyServer : IDisposable
		{
			private readonly TcpListener _listener;
			private readonly Thread _acceptThread;
			private readonly Func<int, (int Status, string Body)> _responder;
			private readonly List<Thread> _workers = new List<Thread>();
			private int _connectionCount;
			private int _requestCount;
			private volatile bool _stopping;

			public string Url { get; }

			public int RequestCount => Volatile.Read(ref _requestCount);

			public int ConnectionCount => Volatile.Read(ref _connectionCount);

			public FlakyServer(Func<int, (int Status, string Body)> responder)
			{
				_responder = responder;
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
					var (statusCode, body) = _responder(requestNumber);
					var payload = Encoding.UTF8.GetBytes(body);
					var reason = statusCode == 503 ? "Service Unavailable" : statusCode == 404 ? "Not Found" : "OK";
					var head0 = $"HTTP/1.1 {statusCode} {reason}\r\nContent-Type: application/json\r\n" +
					            $"Content-Length: {payload.Length}\r\nConnection: close\r\n\r\n";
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
