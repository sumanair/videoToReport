# Provider Exploration Overview

This document summarizes the providers explored during the PoC and records the current choices for the MCP server deployment.

## What We Explored

### Speech-to-Text
- **IBM Watson STT**: validated end‑to‑end transcription flow and metadata support.
- **Azure Speech STT**: implemented and tested as an alternative provider.

### LLM / Summarization
- **Azure OpenAI**: primary cloud LLM provider for summaries, chat, and report generation.
- **OpenAI API**: supported as an alternative provider.
- **Ollama (local)**: integrated for offline/local LLM testing.

### Storage
- **Azure Blob Storage**: used for video/audio/transcript/report artifacts.
- **IBM COS**: supported for IBM App Studio integration.
- **Local storage**: used for development and fallback.

## Current Conclusion (MCP Server)

For the MCP server and agentic flow, **Azure services are the default/active choice**:
- **Azure Speech‑to‑Text** for transcription
- **Azure OpenAI** for summarization, chat, and report generation
- **Azure Blob Storage** for artifacts

Other providers remain supported, but the MCP server’s production‑like configuration targets Azure for consistency and reliability in the agentic workflow.

## References

See these docs for setup details:
- `backend/TRANSCRIPTION_PROVIDERS.md`
- `backend/README.md`
- `backend/IBM_SETUP.md`
- `backend/ENHANCEMENTS.md`
