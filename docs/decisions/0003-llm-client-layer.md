# 0003: Use the OpenAI SDK, wrapped in our own LLMClient

- Status: Accepted
- Date: 2026-11-29 (options and trade-offs expanded 2026-12-06)

## Context

Forge needs a common interface to communicate with multiple LLM providers.

Constraints that shaped the choice:
- **$0 budget and several free providers.** Ollama, OpenRouter, Google AI Studio and Groq each
  have small, different limits, so Forge must switch between them freely (the Day 11 router).
- **All of them speak the OpenAI chat-completions format**, either natively or through an
  OpenAI-compatible endpoint.
- **Every call must be retried, timed and logged the same way**, without each agent doing it.
- **Learning goal.** Understanding retries, backoff and logging is part of the point.

## Options considered

- **Separate provider SDKs** (google-genai, groq, ollama-python...).
  - Pro: access to every provider-specific feature.
  - Con: a different API, error type and retry behaviour per provider; agents would need to know
    which provider they use.
- **Direct HTTP requests with httpx.**
  - Pro: no dependency, full control.
  - Con: we would re-implement request/response types, streaming and error mapping that the SDK
    already gets right.
- **LiteLLM.** A library that translates one call format to 100+ providers, with built-in
  retries, fallbacks and cost tracking.
  - Pro: least code; a mature, popular choice in industry.
  - Con: a large dependency that hides exactly the reliability logic we want to learn, and we
    only need providers that are already OpenAI-compatible.
- **OpenAI SDK with a per-provider `base_url`, wrapped in our own `LLMClient`.**
  - Pro: one well-typed, well-tested client for all four providers; our wrapper owns retries,
    logging and (later) routing in one place.
  - Con: provider-only features (Gemini's native API, Ollama's model management) are out of
    reach without extra code.

## Decision

Use the OpenAI SDK inside our own `LLMClient` to handle provider configuration, requests,
retries and logging, because every provider we use is OpenAI-compatible and owning the
reliability layer is part of what this project teaches.

Set the SDK's `max_retries` to 0 because Forge manages retries itself. If both retried, the
SDK's default 2 retries inside each of our 4 attempts would send up to 12 requests to a provider
that is already rate-limiting us, two backoff policies would fight each other, and our
`attempts` count and measured latency would both be wrong. One layer must own retries, and it
should be ours, because only `LLMClient` logs each attempt and will later decide to fail over to
another provider instead of retrying.

## Consequences

- Consistent interface across providers; agents only ever see `complete(messages, model)`.
- Centralised error handling and logging (the `llm_calls` table).
- Provider-specific features may need additional integration.
- Revisit if we need many non-OpenAI-compatible providers, or if maintaining the router costs
  more than it teaches: LiteLLM would then be the obvious replacement behind the same
  `LLMClient` interface.
