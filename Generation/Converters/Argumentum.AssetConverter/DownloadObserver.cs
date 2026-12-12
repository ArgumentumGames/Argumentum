using System;

namespace Argumentum.AssetConverter
{
	/// <summary>
	/// #2499 (P24-108) — what the download path reports about itself, attempt by attempt.
	/// The two CI occurrences since #2555 left a job log that carries neither the boundary of
	/// an attempt (one first attempt at 27.659 s, no expiry), nor the inner exception (the
	/// production log prints the outer type and message only), nor the wait for the per-host
	/// download slot: all three exist only inside <c>GetDocumentPayload</c>, so an observer
	/// handed to the call is the only place they can be read from.
	/// The observer is passed EXPLICITLY and is null for every existing caller; it is never a
	/// process-wide static, which a test must not mutate while the suite runs in parallel
	/// (#1192, <c>ProcessWideStaticMutationGuardTests</c>). The callbacks only report: no
	/// callback result is ever consulted for a decision, so a null observer and a silent
	/// observer leave the download byte-identical.
	/// </summary>
	internal interface IDownloadObserver
	{
		/// <summary>
		/// The wait for the per-host download slot, ended — from the instant the call began to
		/// wait to the instant it stopped waiting. <paramref name="acquired"/> is false when the
		/// <c>HttpSemaphoreAcquireTimeout</c> (10 min) ran out and the call gave up before any
		/// attempt. That wait is NOT covered by the HttpClient timeout, which is why #2499 wants it
		/// read apart from the attempts. The two instants are reported rather than a duration, so
		/// they stand on the same clock as the attempts.
		/// </summary>
		void OnSlotWaitEnded(string host, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, bool acquired);

		/// <summary>The first instruction of attempt number <paramref name="attempt"/>.</summary>
		void OnAttemptStarted(int attempt, string url, DateTimeOffset startedAtUtc);

		/// <summary>
		/// The outcome of one attempt, from its first instruction to the client knowing it:
		/// exactly one of <paramref name="statusCode"/> (an HTTP status came back, whatever it
		/// was) and <paramref name="exception"/> (the catch branch fired) is non-null. The
		/// exception is the caught object as-is, so its <see cref="Exception.InnerException"/>
		/// chain — the fact the production log does not print — is available to the observer.
		/// </summary>
		void OnAttemptEnded(int attempt, string url, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, int? statusCode, Exception exception);
	}
}
