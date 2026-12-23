using System.Runtime.CompilerServices;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// Process-wide state the whole test run needs, set ONCE before any test executes.
	/// <para>
	/// <see cref="Program.IsInteractive"/> defaults to <c>true</c> for the console app: when the
	/// mind map generators find no SVG export, they print instructions and wait for a key press
	/// (<c>DisplaySvgFileNotFoundMessage</c>). No test process has anyone at the keyboard, so in
	/// a test that wait never ends.
	/// </para>
	/// <para>
	/// The flag used to be flipped by each test that needed it (save, assign <c>false</c>,
	/// restore in <c>finally</c>). That is the #1192 hazard: two classes doing it are two xUnit
	/// collections running in parallel, and the restore of one puts <c>true</c> back while the
	/// other is still generating. Measured on CI: <c>CrossLinkTintTableTests</c> and
	/// <c>MmGeneratorTests</c> overlapping in time, and the job stalled at the key press until
	/// it was cancelled (runs 42412342409 attempt 1, 42479460671 attempt 1) — the same four
	/// <c>CrossLinkTintTableTests</c> missing from both logs, while the jobs where the two
	/// classes did not overlap passed.
	/// </para>
	/// <para>
	/// The cure follows the #1192 doctrine: remove the mutation from the tests. One value, set
	/// before the first test, never written again — there is nothing left to race with.
	/// <c>ProcessWideStaticMutationGuardTests</c> forbids any test from assigning the flag again.
	/// </para>
	/// </summary>
	internal static class TestProcessSetup
	{
		/// <summary>
		/// #2499 (P24-143): the minimum of WORKER threads of the test process — the number the module
		/// initializer of this class asks the pool for, once, before any test executes.
		/// <para>
		/// <c>HttpClient</c> queues the opening of a connection on the thread pool. The tests of this
		/// assembly run up to 32 at a time (<c>xunit.runner.json</c>) and several of them hold pool
		/// threads; when more threads are held than the pool has, a work item that finds none waits,
		/// because .NET adds threads ABOVE the minimum at a throttled rate only. That wait counts in the
		/// client's own 30 s budget. Measured on CI (run 51207778219, job 158166516589, 2026-12-22):
		/// five seconds after the client had announced its attempt, no connection to the bench existed
		/// in the TCP table, and the pool read 14 threads and 5 work items waiting.
		/// </para>
		/// <para>
		/// The cure is the minimum, not the suite: below the minimum the pool creates a thread for a
		/// work item that has none WITHOUT the throttle it applies above it. A thread still has to
		/// get a processor: on the CI runner in Debug, inside the parallel lot (job 158348654802,
		/// 2026-12-23), the witness saw the pool at 44 threads after 12.8 s with the minimum at 256
		/// read back — the line removes the throttle, not the load. The witness
		/// (<c>ThreadPoolMinimumWitnessTests</c>, collection <c>ThreadPoolWitnessCollection</c>,
		/// <c>DisableParallelization = true</c>) therefore runs alone, and the benches of
		/// <c>TransportHardeningTests</c> stay in the parallel lot: under that load a connection can
		/// still wait. 256 leaves room for the parallel tests and for the blocked items that
		/// provoke a reading (<c>TransportHardeningTests</c>, <c>DnnResxGuardSocleTests</c>), which
		/// is what the witness reddens without. The witness reads this constant: change them together.
		/// </para>
		/// </summary>
		internal const int MinimumWorkerThreads = 256;

#pragma warning disable CA2255 // A test assembly is the documented legitimate use of a module initializer.
		[ModuleInitializer]
		internal static void DisableInteractivePrompts() => Program.IsInteractive = false;

		/// <summary>
		/// #2499 (P24-143): raise the pool's minimum of WORKER threads for the whole run — the line
		/// the witness <c>StarvedThreadPool_ClientReachesTheBenchWithoutWaitingForAThread</c> of
		/// <c>ThreadPoolMinimumWitnessTests</c> reddens without.
		/// <para>
		/// Set ONCE, before any test, like the flag above: nothing in this assembly lowers it again.
		/// The minimum of asynchronous I/O threads is left as it was found — the CI occurrence of
		/// 2026-12-22 names work items waiting, not completions. <see cref="ThreadPool.SetMinThreads"/>
		/// returns false when the runtime refuses the value; nothing here can report it, and nothing
		/// needs to: the witness reads the minimum back from the pool and turns red on the difference.
		/// </para>
		/// </summary>
		[ModuleInitializer]
		internal static void RaiseTheThreadPoolMinimum()
		{
			ThreadPool.GetMinThreads(out _, out var minIoThreads);
			ThreadPool.SetMinThreads(MinimumWorkerThreads, minIoThreads);
		}
#pragma warning restore CA2255
	}
}
