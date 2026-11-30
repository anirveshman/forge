# 0002: Use Ollama as the local inference engine

- Status: Accepted
- Date: 2026-11-29

## Context
Forge needs local LLM inference for development without relying entirely on cloud APIs.

## Options considered
- Ollama
- Direct model libraries
- Cloud-only inference

## Decision
Use Ollama to run and manage local models through its API.

## Consequences
- No per-request API costs for local inference.
- Greater control over data.
- Inference speed and model size depend on local hardware.