# 0001: Develop in WSL2 with Ubuntu

- Status: Accepted
- Date: 2026-11-29

(Written by Claude as a worked example of an ADR. 0002 and 0003 are yours to write.)

## Context

Forge runs AI-written code inside Docker containers and its services will be deployed to Linux. The development machine is a Windows laptop (Ryzen 7 8840U, 32 GB RAM, no NVIDIA GPU). The budget is $0 and the developer is new to Linux.

## Options considered

- **Native Windows:** no new tools to learn. But Docker still needs a Linux VM, and paths, line endings and permissions differ from production, so we would debug two operating systems.
- **WSL2 + Ubuntu:** a real Linux kernel managed by Windows. Production-like, fast and free, and VS Code and Docker Desktop integrate with it. Needs one-time setup and a little Linux learning.
- **Full VM (VirtualBox):** total isolation, but slower and clunkier than WSL2, with no extra benefit.
- **Cloud dev box (Codespaces):** zero setup, but limited free hours and cannot run local models well.

## Decision

Use WSL2 with Ubuntu 24.04 because it matches the production environment at no cost and keeps local models usable.

## Consequences

- Code lives in the Linux filesystem (`~/forge`); working under `/mnt/c` is slow and is avoided.
- WSL is capped at 20 GB of RAM via `.wslconfig` so Windows stays responsive.
- Learning the Linux shell is a prerequisite (Day 0).
- Revisit if WSL2 causes repeated Docker or GPU problems; Codespaces is the fallback.
