using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Threading;

namespace Argumentum.AssetConverter.Tests.Utility
{
	/// <summary>
	/// #2499 (P24-108) — what the download path reports about itself, gathered in one object.
	/// The two CI occurrences since #2555 left a job log carrying neither the boundary of an
	/// attempt (one first attempt at 27.659 s, no expiry), nor the inner exception (the
	/// production log prints the outer type and message only), nor the wait for the per-host
	/// download slot, nor the state of the thread pool. All four live inside
	/// <c>GetDocumentPayload</c>; the observer is handed to the call explicitly, so this object is
	/// where they are read from.
	/// It is NOT a process-wide static: the suite runs its collections in parallel, and a
	/// shared mutable holder would be one more race of the kind #2499 is about
	/// (<c>ProcessWideStaticMutationGuardTests</c>, #1192).
	/// </summary>
	internal sealed class DownloadTrace : IDownloadObserver
	{
		private readonly object _lock = new object();
		private readonly List<AttemptRecord> _attempts = new List<AttemptRecord>();
		private string? _slotHost;
		private bool _slotAcquired;
		private DateTimeOffset? _slotWaitStartedAtUtc;
		private DateTimeOffset? _slotWaitEndedAtUtc;
		private int _poolThreadsAtStart;
		private long _poolPendingAtStart;
		private AttemptProbe? _probe;

		/// <summary>The host whose per-host download slot was waited for; null when nothing was reported.</summary>
		public string? SlotHost
		{
			get { lock (_lock) { return _slotHost; } }
		}

		/// <summary>False when the 10-minute slot timeout ran out: the call gave up before any attempt.</summary>
		public bool SlotAcquired
		{
			get { lock (_lock) { return _slotAcquired; } }
		}

		/// <summary>When the call began to wait for the slot.</summary>
		public DateTimeOffset? SlotWaitStartedAtUtc
		{
			get { lock (_lock) { return _slotWaitStartedAtUtc; } }
		}

		/// <summary>When the call stopped waiting for the slot — the slot acquired, or the timeout run out.</summary>
		public DateTimeOffset? SlotWaitEndedAtUtc
		{
			get { lock (_lock) { return _slotWaitEndedAtUtc; } }
		}

		/// <summary>The wait for the per-host download slot: how long, and whether the slot was got.</summary>
		public TimeSpan SlotWait
		{
			get { lock (_lock) { return _slotWaitEndedAtUtc - _slotWaitStartedAtUtc ?? TimeSpan.Zero; } }
		}

		/// <summary>One entry per attempt, in the order the production code ran them.</summary>
		public IReadOnlyList<AttemptRecord> Attempts
		{
			get { lock (_lock) { return _attempts.ToArray(); } }
		}

		/// <summary>
		/// The attempt that took the longest — the "worst moment", at whose end the pool state is
		/// read. Null when no attempt was reported.
		/// </summary>
		public AttemptRecord? WorstAttempt
		{
			get
			{
				lock (_lock)
				{
					// OrderByDescending is a stable sort: on equal durations the earliest attempt.
					return _attempts.Count == 0 ? null : _attempts.OrderByDescending(a => a.Duration).First();
				}
			}
		}

		/// <summary>
		/// #2499 (P24-119): the probe that reads the machine while an attempt is in flight. It is
		/// optional — a trace without one behaves exactly as before.
		/// </summary>
		public void AttachProbe(AttemptProbe probe)
		{
			lock (_lock)
			{
				_probe = probe;
			}
		}

		public void OnSlotWaitEnded(string host, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, bool acquired)
		{
			lock (_lock)
			{
				_slotHost = host;
				_slotWaitStartedAtUtc = startedAtUtc;
				_slotWaitEndedAtUtc = endedAtUtc;
				_slotAcquired = acquired;
			}
		}

		public void OnAttemptStarted(int attempt, string url, DateTimeOffset startedAtUtc)
		{
			// The pool state is read HERE as well as at the end of the attempt: the difference
			// between the two readings is what a starved pool leaves behind (threads injected
			// while the attempt ran). The boundaries themselves are closed by OnAttemptEnded; a
			// start without an end (a call cut short) shows up as a missing record.
			var poolThreads = ThreadPool.ThreadCount;
			var poolPending = ThreadPool.PendingWorkItemCount;
			// #2499 (P24-119): the probe arms itself HERE — the production code stamps the start of
			// the attempt and calls the observer on the very thread that is about to connect, so
			// the thread handed to the probe is the one that issues the connect.
			_probe?.Start(attempt, url, startedAtUtc, Thread.CurrentThread);
			lock (_lock)
			{
				_poolThreadsAtStart = poolThreads;
				_poolPendingAtStart = poolPending;
			}
		}

		public void OnAttemptEnded(int attempt, string url, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, int? statusCode, Exception exception)
		{
			// The pool state is read HERE, at the end of the attempt: the worst moment of the
			// call is the moment its longest attempt ends.
			var poolThreads = ThreadPool.ThreadCount;
			var poolPending = ThreadPool.PendingWorkItemCount;
			// #2499 (P24-119): the attempt is over — the probe stops reading against it.
			_probe?.Stop(attempt);
			lock (_lock)
			{
				_attempts.Add(new AttemptRecord
				{
					Attempt = attempt,
					Url = url,
					StartedAtUtc = startedAtUtc,
					EndedAtUtc = endedAtUtc,
					StatusCode = statusCode,
					Exception = exception,
					PoolThreadsAtStart = _poolThreadsAtStart,
					PoolPendingAtStart = _poolPendingAtStart,
					PoolThreadsAtEnd = poolThreads,
					PoolPendingAtEnd = poolPending
				});
			}
		}

		/// <summary>
		/// The trace as a block of text for a failure message — one timeline: the wait for the
		/// per-host slot, then every attempt between its two boundaries with the pool state at
		/// each, the exception chain of the failed ones, and the pool state at the end of the
		/// longest attempt.
		/// </summary>
		public string Describe()
		{
			lock (_lock)
			{
				if (_attempts.Count == 0 && _slotHost == null)
				{
					return _probe == null ? "no attempt was observed" : $"no attempt was observed; probe: {_probe.Describe()}";
				}
				var builder = new StringBuilder();
				builder.Append("slot wait: ");
				if (_slotHost == null)
				{
					builder.Append("not reported");
				}
				else
				{
					builder.Append($"{(_slotAcquired ? "acquired" : "NOT acquired")} after {Format(SlotWait)} on host '{_slotHost}' " +
					               $"({Utc(_slotWaitStartedAtUtc)} -> {Utc(_slotWaitEndedAtUtc)})");
				}
				var worst = WorstAttempt;
				builder.Append($"; worst attempt: ");
				if (worst == null)
				{
					builder.Append("none");
				}
				else
				{
					builder.Append($"#{worst.Attempt} ({Format(worst.Duration)}) — pool at its start: {worst.PoolThreadsAtStart} thread(s), " +
					               $"{worst.PoolPendingAtStart} pending work item(s); at its end: {worst.PoolThreadsAtEnd} thread(s), " +
					               $"{worst.PoolPendingAtEnd} pending work item(s)");
				}
				builder.Append($"; {_attempts.Count} attempt(s):");
				foreach (var attempt in _attempts)
				{
					builder.AppendLine();
					builder.Append($"  #{attempt.Attempt} {Utc(attempt.StartedAtUtc)} -> {Utc(attempt.EndedAtUtc)} ({Format(attempt.Duration)}) ");
					if (attempt.StatusCode.HasValue)
					{
						builder.Append($"status {attempt.StatusCode.Value}");
					}
					else if (attempt.Exception != null)
					{
						builder.Append(DescribeException(attempt.Exception));
					}
					else
					{
						builder.Append("no status and no exception");
					}
					builder.Append($" [pool {attempt.PoolThreadsAtStart} thread(s), {attempt.PoolPendingAtStart} pending -> " +
					               $"{attempt.PoolThreadsAtEnd} thread(s), {attempt.PoolPendingAtEnd} pending]");
				}
				// #2499 (P24-119): the readings of the probe — the TCP table, the bench's accept
				// thread, the client thread and the pool, taken while the attempt was in flight.
				if (_probe != null)
				{
					builder.AppendLine();
					builder.Append("  probe: ").Append(_probe.Describe());
				}
				return builder.ToString();
			}
		}

		/// <summary>
		/// The exception as-is, then its inner chain: the production log prints the outer type
		/// and message only, and the inner chain is what separates a refused connection
		/// (HttpRequestException over SocketException) from a dropped one
		/// (HttpRequestException over IOException over SocketException).
		/// </summary>
		private static string DescribeException(Exception exception)
		{
			var builder = new StringBuilder();
			builder.Append(exception.GetType().Name).Append(": ").Append(exception.Message);
			var inner = exception.InnerException;
			var depth = 0;
			while (inner != null)
			{
				depth++;
				builder.Append($" | inner[{depth}] {inner.GetType().Name}: {inner.Message}");
				inner = inner.InnerException;
			}
			return builder.ToString();
		}

		private static string Format(TimeSpan duration) => $"{duration.TotalMilliseconds:F0} ms";

		private static string Utc(DateTimeOffset? instant) =>
			instant.HasValue ? instant.Value.UtcDateTime.ToString("HH:mm:ss.fff", CultureInfo.InvariantCulture) + "Z" : "?";
	}

	/// <summary>One attempt, as the download path reported it.</summary>
	internal sealed class AttemptRecord
	{
		public int Attempt { get; set; }
		public string? Url { get; set; }
		public DateTimeOffset StartedAtUtc { get; set; }
		public DateTimeOffset EndedAtUtc { get; set; }
		public int? StatusCode { get; set; }
		/// <summary>The caught exception, as-is — null when the attempt ended on a status code.</summary>
		public Exception? Exception { get; set; }

		/// <summary>The thread pool when the attempt began (threads / work items queued).</summary>
		public int PoolThreadsAtStart { get; set; }
		public long PoolPendingAtStart { get; set; }

		/// <summary>The thread pool when the attempt ended — read at the end of the longest attempt, this is the "worst moment".</summary>
		public int PoolThreadsAtEnd { get; set; }
		public long PoolPendingAtEnd { get; set; }

		public TimeSpan Duration => EndedAtUtc - StartedAtUtc;
	}

	/// <summary>
	/// #2499 (P24-108) — the server-side clock of one request of the bench: when the server had
	/// fully read it, and when it committed to answer it (null when the request was read and
	/// dropped). Read against the client-side boundaries of <see cref="AttemptRecord"/>, the two
	/// clocks say where a long attempt spent its time.
	/// </summary>
	internal sealed class AcceptanceRecord
	{
		public int RequestNumber { get; set; }
		public DateTimeOffset ReadAtUtc { get; set; }
		public DateTimeOffset? AnsweredAtUtc { get; set; }

		public string Describe() =>
			$"#{RequestNumber} read {Utc(ReadAtUtc)}" +
			(AnsweredAtUtc.HasValue ? $" answered {Utc(AnsweredAtUtc.Value)}" : " dropped without an answer");

		private static string Utc(DateTimeOffset instant) =>
			instant.UtcDateTime.ToString("HH:mm:ss.fff", CultureInfo.InvariantCulture) + "Z";
	}

	/// <summary>
	/// #2499 (P24-108, suite) — a connection the bench ACCEPTED and closed without ever reading a request:
	/// the client was still writing on it when the bench gave up. Such a connection left no trace
	/// at all before this record existed — it is neither a request nor an acceptance — so the
	/// CI occurrence of 2026-12-12 could only be named by reading the client-side clock against
	/// the server's, several minutes after the fact.
	/// </summary>
	internal sealed class ExpiryRecord
	{
		public int ConnectionNumber { get; set; }
		public DateTimeOffset AcceptedAtUtc { get; set; }
		public DateTimeOffset ExpiredAtUtc { get; set; }

		public TimeSpan WaitedFor => ExpiredAtUtc - AcceptedAtUtc;

		public string Describe() =>
			$"connection #{ConnectionNumber} accepted {Utc(AcceptedAtUtc)} expired {Utc(ExpiredAtUtc)} " +
			$"after {WaitedFor.TotalMilliseconds:F0} ms without a request";

		private static string Utc(DateTimeOffset instant) =>
			instant.UtcDateTime.ToString("HH:mm:ss.fff", CultureInfo.InvariantCulture) + "Z";
	}
}
