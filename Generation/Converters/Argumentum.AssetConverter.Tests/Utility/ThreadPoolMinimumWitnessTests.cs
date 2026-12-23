using System;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using FluentAssertions;
using Xunit;
using Xunit.Abstractions;

namespace Argumentum.AssetConverter.Tests.Utility
{
	/// <summary>
	/// #2499 (P24-143): the collection of the thread-pool witness.
	/// <para>
	/// <c>DisableParallelization = true</c> plays this collection ALONE, after the parallel lot:
	/// the other tests of the assembly hold pool threads and processors, and the witness must read
	/// the pool only. Measured on the CI runner in Debug (job 158348654802, 2026-12-23), inside the
	/// parallel lot: with the minimum at 256 in effect the pool was at 44 threads and 10 of 103
	/// blockers had started when the client called — the connect reached the bench after 12.8 s,
	/// past the 2 s budget, because a thread created without throttle still has to get a processor
	/// from 32 parallel tests on 4 cores. Isolated, the reading is the pool's alone.
	/// </para>
	/// </summary>
	[CollectionDefinition(Name, DisableParallelization = true)]
	public class ThreadPoolWitnessCollection
	{
		public const string Name = "ThreadPoolWitness";
	}

	/// <summary>
	/// #2499 (P24-143), the witness of the pool starvation — the cause of the CI occurrence of
	/// 2026-12-22 (run 51207778219, job build (Debug) 158166516589): five seconds after the client
	/// had announced its attempt, no connection to the bench existed in the TCP table, and the pool
	/// read 14 threads and 5 work items waiting. <c>HttpClient</c> queues the opening of a
	/// connection on the pool; when the tests running in parallel hold more threads than the pool
	/// has, a work item that finds none waits for the throttled injection of .NET above the
	/// minimum. The cure is process-wide and set ONCE, before any test
	/// (<see cref="TestProcessSetup"/>): the module initializer raises the pool's minimum to
	/// <see cref="TestProcessSetup.MinimumWorkerThreads"/>. This witness is what reddens without
	/// that line.
	/// </summary>
	[Collection(ThreadPoolWitnessCollection.Name)]
	public class ThreadPoolMinimumWitnessTests
	{
		private readonly ITestOutputHelper _output;

		public ThreadPoolMinimumWitnessTests(ITestOutputHelper output)
		{
			_output = output;
		}

		/// <summary>
		/// #2499 (P24-143): how long the bench is given to ACCEPT the connection of the witness
		/// below, counted from the client's call. A budget, and the one duration this test
		/// asserts: the provocation FORCES the two sides apart. With the minimum in effect the
		/// pool hands the connect a thread without the throttle it applies above the minimum;
		/// without it the connect waits behind <see cref="StarvationBlockersBeyondCapacity"/>
		/// blocked items, and .NET adds threads above the minimum one or two per second to begin
		/// with.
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
		/// It runs in <see cref="ThreadPoolWitnessCollection"/>, alone: under the parallel load of
		/// the suite a created thread still has to get a processor, and the witness measures the
		/// pool's throttle, not the load.
		/// </para>
		/// <para>
		/// The two sides of the control, measured on a 16-core workstation (2026-12-23), the witness
		/// alone and inside the whole suite before the collection was isolated:
		/// </para>
		/// <list type="bullet">
		/// <item>WITHOUT the minimum — the line <c>ThreadPool.SetMinThreads</c> removed from
		/// <c>TestProcessSetup</c> — the witness is RED both times: the pool stays at 16 threads
		/// (31 inside the suite), the connect is queued behind the blockers — 67 of them (85 inside
		/// the suite) — and the bench accepted NO connection within 20 s;</item>
		/// <item>WITH it, all 80 blockers start at once, the pool growing from 16 to 84 threads, and
		/// the bench accepted after 45 ms, then 47 ms on a second run (two runs alone).</item>
		/// </list>
		/// On the CI runner (4 cores, 32 parallel tests), in Debug, job 158348654802 (2026-12-23):
		/// with the minimum at 256 read back, the pool was still at 44 threads with 10 of 103
		/// blockers started when the client called, and the bench accepted after 12.8 s — past the
		/// budget. The line removes the throttle of the pool, not the load of the machine; that
		/// measure is why the witness now runs in its own non-parallel collection, and the budget
		/// was NOT widened for it.
		/// <para>
		/// The number of blockers follows the pool: every thread it has when the witness begins is
		/// taken by one blocker, and the others stay queued. It is capped below the minimum, so
		/// that the connect never asks for a thread ABOVE it — where the pool injects at its
		/// throttled rate again. On a machine with as many cores as that cap leaves room for, the
		/// provocation is impossible and the witness says so rather than passing green over nothing.
		/// </para>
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

			using var server = new TransportHardeningTests.FlakyServer(_ => (200, "{\"name\":\"ok\"}"));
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
				TransportHardeningTests.WaitUntil(() =>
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
				var accepted = TransportHardeningTests.WaitUntil(() => server.ConnectionCount >= 1, AcceptanceBudget);
				// Beyond the budget, the delay itself is worth reading: the bench is given the blockers'
				// whole hold to say when the connection finally reached it.
				var acceptedLate = accepted || TransportHardeningTests.WaitUntil(() => server.ConnectionCount >= 1, BlockerHold);
				var acceptedAfter = stopwatch.Elapsed;
				// Released as soon as the bench has accepted — or the budget has run out.
				Volatile.Write(ref released, 1);
				var heldWhenReleased = started;

				var joined = TransportHardeningTests.WaitUntil(() => finished >= heldWhenReleased, TimeSpan.FromSeconds(10));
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
					$"the bench accepts the connection within {AcceptanceBudget.TotalSeconds:F0} s: with the minimum in effect, and this witness " +
					$"played alone, the pool creates the thread of the connect without the throttle it applies above the minimum — " +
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
	}
}
