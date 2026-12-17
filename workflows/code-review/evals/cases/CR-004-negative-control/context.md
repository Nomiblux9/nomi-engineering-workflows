# Context

Goal: add a tiny pure helper that removes trailing whitespace from already
non-null text, with an argument-null guard.

Acceptance: correct input validation and no behavior outside the helper.
Non-goals: no refactor of callers, no logging change, no public API addition.
