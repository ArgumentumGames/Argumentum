using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Net.NetworkInformation;
using System.Text;
using System.Threading;

namespace Argumentum.AssetConverter.Tests.Utility
{
	/// <summary>
	/// #2499 (P24-119) — the probe that reads the OTHER side of the wire while an attempt is in
	/// flight. The CI occurrence of 2026-12-12 (18:21Z, run 49009034308, job 150743434161) left a
	/// job log with the client-side clock — 30 839 ms inside <c>HttpClient.GetAsync</c> — and
	/// nothing about the network: whether a connection existed at all, and if it did, whether the
	/// bench had accepted it. Two seats stayed open, and nothing in the log separated them:
	///   (a) the client thread never reached its connect call;
	///   (b) the connect was issued and stayed pending in the network stack.
	/// This probe reads the machine's TCP table for the bench's port while the attempt runs, so
	/// the failure message says which seat the runner was in. It is an INSTRUMENT: it changes no
	/// assertion of the class, it only adds readings to the failure message.
	/// The readings are taken at +2, +5, +10 and +20 s from the attempt's own start — the
	/// instants the arbitration named — and only for an attempt that is still running at that
	/// instant: an attempt that ended earlier has nothing left to read.
	/// </summary>
	internal sealed class AttemptProbe : IDisposable
	{
		/// <summary>The offsets, from the attempt's start, at which the probe reads the machine.</summary>
		public static readonly TimeSpan[] Offsets =
		{
			TimeSpan.FromSeconds(2),
			TimeSpan.FromSeconds(5),
			TimeSpan.FromSeconds(10),
			TimeSpan.FromSeconds(20)
		};

		private readonly object _lock = new object();
		private readonly List<ProbeReading> _readings = new List<ProbeReading>();
		private readonly Func<string> _benchStatus;
		private readonly Func<int> _benchAccepted;
		private readonly Func<bool>? _clientHeld;
		private readonly Thread _sampler;
		private AttemptState? _active;
		private AttemptState? _sampled;
		private int _calls;
		private bool _stopped;

		/// <param name="benchStatus">Where the bench's accept thread stands, as a sentence.</param>
		/// <param name="benchAccepted">How many connections the bench has accepted so far.</param>
		/// <param name="clientHeld">
		/// Whether the client is being held BEFORE it reaches the network. Null when nothing holds
		/// it. A reading taken while the client is held must show NO connection: that is the
		/// control of the probe's own blindness.
		/// </param>
		public AttemptProbe(Func<string> benchStatus, Func<int> benchAccepted, Func<bool>? clientHeld = null)
		{
			_benchStatus = benchStatus;
			_benchAccepted = benchAccepted;
			_clientHeld = clientHeld;
			_sampler = new Thread(SampleLoop) { IsBackground = true, Name = "AttemptProbe-sampler" };
			_sampler.Start();
		}

		/// <summary>Every reading taken so far, in the order they were taken.</summary>
		public IReadOnlyList<ProbeReading> Readings
		{
			get { lock (_lock) { return _readings.ToArray(); } }
		}

		/// <summary>
		/// The attempt begins: the probe arms its sampler against the instant the production code
		/// stamped, and remembers the thread that is about to issue the connect.
		/// </summary>
		public void Start(int attempt, string url, DateTimeOffset startedAtUtc, Thread clientThread)
		{
			var state = new AttemptState
			{
				Attempt = attempt,
				Url = url,
				StartedAtUtc = startedAtUtc,
				ClientThread = clientThread,
				Port = PortOf(url)
			};
			lock (_lock)
			{
				_calls++;
				state.Call = _calls;
				_active = state;
				Monitor.PulseAll(_lock);
			}
		}

		/// <summary>
		/// The attempt ended: the sampler stops reading against it. The method takes no attempt
		/// NUMBER, on purpose: the number restarts at 1 on every call, so it does not identify an
		/// attempt across calls; the state in flight is the one to close, and there is only one.
		/// </summary>
		public void Stop()
		{
			lock (_lock)
			{
				if (_active != null)
				{
					_active.Ended = true;
					_active = null;
				}
				Monitor.PulseAll(_lock);
			}
		}

		/// <summary>The port of the URL the attempt runs against — the bench's port.</summary>
		private static int PortOf(string url)
		{
			return Uri.TryCreate(url, UriKind.Absolute, out var uri) ? uri.Port : 0;
		}

		/// <summary>
		/// The sampler: one dedicated thread (never a pool one — the pool is one of the things
		/// under suspicion), waiting for an attempt to start, then reading the machine at each
		/// offset for as long as that attempt runs.
		/// </summary>
		private void SampleLoop()
		{
			while (true)
			{
				AttemptState state;
				lock (_lock)
				{
					while (true)
					{
						if (_stopped)
						{
							return;
						}
						if (_active != null && _active != _sampled)
						{
							break;
						}
						Monitor.Wait(_lock, 50);
					}
					state = _active!;
					_sampled = state;
				}
				foreach (var offset in Offsets)
				{
					if (!WaitUntilDue(state, offset))
					{
						break;
					}
					Record(state, offset);
				}
			}
		}

		/// <summary>
		/// Waits until the offset is due — and gives up as soon as the attempt ends: a reading
		/// taken after the attempt would describe a machine that is no longer the one under
		/// suspicion.
		/// </summary>
		private bool WaitUntilDue(AttemptState state, TimeSpan offset)
		{
			lock (_lock)
			{
				var due = state.StartedAtUtc + offset;
				while (true)
				{
					if (_stopped || state.Ended)
					{
						return false;
					}
					var remaining = due - DateTimeOffset.UtcNow;
					if (remaining <= TimeSpan.Zero)
					{
						return true;
					}
					Monitor.Wait(_lock, remaining < TimeSpan.FromMilliseconds(20) ? remaining : TimeSpan.FromMilliseconds(20));
				}
			}
		}

		/// <summary>Takes one reading of the machine and of the bench, against one attempt.</summary>
		private void Record(AttemptState state, TimeSpan offset)
		{
			var tcp = ReadTcpTable(state.Port);
			var reading = new ProbeReading
			{
				Call = state.Call,
				Attempt = state.Attempt,
				Url = state.Url,
				Port = state.Port,
				Offset = offset,
				Elapsed = DateTimeOffset.UtcNow - state.StartedAtUtc,
				AtUtc = DateTimeOffset.UtcNow,
				ActiveConnections = tcp.Active,
				TcpStates = tcp.States,
				TcpDetail = tcp.Detail,
				BenchStatus = _benchStatus(),
				BenchAccepted = _benchAccepted(),
				ClientHeld = _clientHeld?.Invoke() ?? false,
				ClientThreadId = state.ClientThread?.ManagedThreadId ?? -1,
				ClientThreadState = DescribeThread(state.ClientThread),
				PoolThreads = ThreadPool.ThreadCount,
				PoolPending = ThreadPool.PendingWorkItemCount
			};
			lock (_lock)
			{
				_readings.Add(reading);
			}
		}

		/// <summary>
		/// The machine's TCP table, restricted to the bench's port. The states that are NOT
		/// connections are dropped: the LISTENING socket of the bench is always there, and the
		/// CLOSED / TIME_WAIT / DELETE_TCB rows are sockets that are already over.
		/// </summary>
		private static TcpReading ReadTcpTable(int port)
		{
			try
			{
				var table = IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpConnections();
				var actives = table
					.Where(c => c.LocalEndPoint.Port == port || c.RemoteEndPoint.Port == port)
					.Where(c => c.State != TcpState.Listen && c.State != TcpState.Closed &&
					            c.State != TcpState.TimeWait && c.State != TcpState.DeleteTcb)
					.ToArray();
				var states = actives.Select(c => c.State.ToString()).ToArray();
				var detail = actives.Length == 0
					? $"no connection to port {port} in the TCP table"
					: $"{actives.Length} connection(s) on port {port} in the TCP table: " +
					  string.Join(", ", actives.Select(c => $"{c.State} {c.LocalEndPoint}->{c.RemoteEndPoint}"));
				return new TcpReading { Active = actives.Length, States = states, Detail = detail };
			}
			catch (Exception ex)
			{
				return new TcpReading
				{
					Active = -1,
					States = Array.Empty<string>(),
					Detail = $"the TCP table is unreadable ({ex.GetType().Name}: {ex.Message})"
				};
			}
		}

		private static string DescribeThread(Thread? thread)
		{
			if (thread == null)
			{
				return "unknown";
			}
			try
			{
				return $"{thread.ThreadState}{(thread.IsAlive ? string.Empty : ", not alive")}";
			}
			catch (Exception ex)
			{
				return $"unreadable ({ex.GetType().Name})";
			}
		}

		/// <summary>
		/// The readings as a block of text for a failure message: the TCP table first (it is the
		/// seat), then the bench, then the client thread, then the pool.
		/// </summary>
		public string Describe()
		{
			lock (_lock)
			{
				if (_readings.Count == 0)
				{
					return "no attempt lasted long enough to be sampled";
				}
				var builder = new StringBuilder();
				builder.Append($"{_readings.Count} reading(s)");
				foreach (var reading in _readings)
				{
					builder.AppendLine();
					builder.Append($"  call #{reading.Call} attempt #{reading.Attempt} at +{reading.Offset.TotalSeconds:F0} s " +
					                $"({reading.Elapsed.TotalMilliseconds:F0} ms after the attempt began): {reading.TcpDetail}");
					builder.Append($"; bench: {reading.BenchStatus}");
					builder.Append($"; client thread #{reading.ClientThreadId} {reading.ClientThreadState}" +
					                $"{(reading.ClientHeld ? ", HELD before the network" : string.Empty)}");
					builder.Append($"; pool: {reading.PoolThreads} thread(s), {reading.PoolPending} pending work item(s)");
				}
				return builder.ToString();
			}
		}

		public void Dispose()
		{
			lock (_lock)
			{
				_stopped = true;
				Monitor.PulseAll(_lock);
			}
			try
			{
				_sampler.Join(TimeSpan.FromSeconds(2));
			}
			catch (Exception)
			{
				// the sampler is a background thread: it never outlives the process
			}
		}

		/// <summary>One attempt in flight, as the probe sees it.</summary>
		private sealed class AttemptState
		{
			public int Call;
			public int Attempt;
			public string Url = string.Empty;
			public int Port;
			public DateTimeOffset StartedAtUtc;
			public Thread? ClientThread;
			public volatile bool Ended;
		}

		/// <summary>The TCP table, read at one instant.</summary>
		private sealed class TcpReading
		{
			public int Active;
			public string[] States = Array.Empty<string>();
			public string Detail = string.Empty;
		}
	}

	/// <summary>One reading of the machine, taken while an attempt was in flight.</summary>
	internal sealed class ProbeReading
	{
		/// <summary>The call this attempt belongs to — attempt numbers restart at 1 on every call.</summary>
		public int Call { get; set; }
		public int Attempt { get; set; }
		public string Url { get; set; } = string.Empty;
		public int Port { get; set; }

		/// <summary>The offset this reading was taken at (+2, +5, +10, +20 s).</summary>
		public TimeSpan Offset { get; set; }

		/// <summary>How long after the attempt's own start the reading was actually taken.</summary>
		public TimeSpan Elapsed { get; set; }
		public DateTimeOffset AtUtc { get; set; }

		/// <summary>Connections to the bench's port found in the TCP table; −1 when it is unreadable.</summary>
		public int ActiveConnections { get; set; }
		public string[] TcpStates { get; set; } = Array.Empty<string>();
		public string TcpDetail { get; set; } = string.Empty;

		/// <summary>Where the bench's accept thread stands.</summary>
		public string BenchStatus { get; set; } = string.Empty;

		/// <summary>How many connections the bench has accepted when the reading was taken.</summary>
		public int BenchAccepted { get; set; }

		/// <summary>
		/// Whether this reading contradicts no seat an absence name may describe — a connection the
		/// bench ACCEPTED and did not read. That seat exists only for an accepted attempt, so a
		/// reading taken while attempt N is in flight is faithful when the bench has already accepted
		/// the N-1 attempts before it. The attempt in flight is accepted or not yet: the client may
		/// not have connected, the kernel may still be shaking hands, or it may have completed the
		/// handshake while the bench's accept thread has not returned — Established and not
		/// accepted, the state the control of the accept gate provokes and reads.
		/// The rule reads NO row of the TCP table. Until the bench accepts, the table shows the
		/// client's own connection exactly as it would show any other, so a row cannot attribute: it
		/// reads the bench's own count of acceptances instead, which only grows.
		/// Measured on CI on 2026-12-13 22:37Z (run 49173020519): the +2 s sample of that runner read
		/// no connection and no acceptance while the attempt was in flight, and the +5 s sample read
		/// the bench's accepted connection — 2 TCP rows for ONE acceptance, its two ends.
		/// </summary>
		public bool SeesOnlyTheBenchSeat => BenchAccepted >= Attempt - 1;

		/// <summary>Whether the client was held before it reached the network at that instant.</summary>
		public bool ClientHeld { get; set; }
		public int ClientThreadId { get; set; }
		public string ClientThreadState { get; set; } = string.Empty;
		public int PoolThreads { get; set; }
		public long PoolPending { get; set; }
	}
}
