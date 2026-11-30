# 0003: Use the OpenAI SDK, wrapped in our own LLMClient

- Status: Accepted
- Date: 2026-11-29

## Context
Forge needs a common interface to communicate with multiple LLM providers.

## Options considered
- Separate provider SDKs
- Direct HTTP requests
- OpenAI SDK

## Decision
Use the OpenAI SDK inside our own `LLMClient` to handle provider configuration, requests, retries and logging.

Set the SDK's `max_retries` to 0 because Forge manages retries itself, avoiding nested retry mechanisms.

## Consequences
- Consistent interface across providers.
- Centralised error handling and logging.
- Provider-specific features may need additional integration.