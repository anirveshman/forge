# 0002: Use Ollama as the local inference engine

- Status: Accepted
- Date: 2026-11-29 (options and trade-offs expanded 2026-12-06)

## Context

Forge needs local LLM inference for development without relying entirely on cloud APIs.

Constraints that shaped the choice:
- **$0 budget.** Cloud free tiers are small (OpenRouter allows 50 requests/day at $0), so the
  hundreds of calls an eval sweep makes have to run locally.
- **Hardware.** A Ryzen 7 8840U laptop with 32 GB RAM and an integrated Radeon 780M, under
  WSL2. No discrete GPU and no CUDA, so only small quantized models (1.5B to 7B) are practical.
- **Privacy.** Free cloud tiers may log or train on prompts; anything private stays local.
- **Learning goal.** The point is the pipeline around the model, not running inference servers.

## Options considered

- **Ollama.** A model manager and server built on llama.cpp, with an OpenAI-compatible API.
  - Pro: one command to pull and run a quantized model; same API shape as the cloud providers,
    so `LLMClient` treats it as just another provider.
  - Con: hides llama.cpp's tuning knobs, and its GPU support for an AMD iGPU is limited, so it
    mostly runs on CPU here.
- **llama.cpp server directly.** The engine Ollama wraps, run by hand.
  - Pro: full control (Vulkan backend for the iGPU, batch and context settings); fastest option
    on this hardware.
  - Con: you download GGUF files and manage flags yourself; more setup for little learning value
    on Day 1.
- **LM Studio.** A desktop app around llama.cpp with a local OpenAI-compatible server.
  - Pro: friendly GUI, Vulkan support.
  - Con: GUI-first and closed source; awkward to script from WSL2 and CI.
- **vLLM or Hugging Face transformers.** Production servers / Python libraries.
  - Pro: what GPU clusters use in industry; transformers gives full model access.
  - Con: built for NVIDIA GPUs; slow or unsupported on this CPU/iGPU laptop.
- **Cloud only.**
  - Pro: no local setup, stronger models.
  - Con: rate limits make evals impossible at $0, and private data would leave the machine.

## Decision

Use Ollama to run and manage local models through its OpenAI-compatible API, because it gives
working local inference in minutes and plugs into `LLMClient` like any cloud provider.

## Consequences

- No per-request API costs for local inference, and private data never leaves the laptop.
- Inference speed and model size depend on local hardware: the Day 1 benchmark measured an end-to-end
  throughput of about 30 tok/s for Qwen 2.5 1.5B and 8 tok/s for the 7B coder.
- Switching engines later is cheap, because llama.cpp server and LM Studio expose the same API.
- Revisit if speed becomes the bottleneck: llama.cpp with the Vulkan backend may use the iGPU
  better (measure with `llama-bench` before switching).
