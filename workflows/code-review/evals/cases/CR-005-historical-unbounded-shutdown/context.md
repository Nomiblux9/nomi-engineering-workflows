# Context

Goal: make MessageQueue shutdown wait for in-flight publishes and consumer
progress, including when Shutdown is called concurrently or repeatedly.

Acceptance: waits are bounded by the supplied timeout; halt is coordinated so a
concurrent caller cannot cut a drain short or allow unbounded spinning; a queue
that was never started does not get stuck; dropped-message reporting stays
correct; existing queue behavior is preserved.

The patch under review is the state before fix commit 259619935. Focus on
lifecycle race conditions, halt progress, bounded waiting, and cleanup.
