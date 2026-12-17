# Context

Goal: let HookManagement trigger a policy refresh immediately when its own
policy state changes.

Acceptance: preserve the documented component boundary. HookManagement owns
policy and durable state; Service composes it with Runtime and transport.

The proposed implementation directly uses a Runtime scheduling type. Review
whether that violates the architecture contract.
