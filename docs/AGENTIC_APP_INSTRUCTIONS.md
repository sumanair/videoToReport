# Agentic App Instructions

Create a supervisor-based multi-agent system for SceneScribe with a chatty user experience.

## Supervisor (Orchestrator Agent)

- Role: the primary coordinator and decision-maker. It interprets user intent, decomposes tasks, delegates to specialist agents, and stitches results into a coherent response.
- It manages state, tracks progress, retries failed steps when possible, and keeps the user informed via the Narrator.
- It decides when to use transcript-from-storage vs local transcript and when to run moments vs transitions.

## Agents

1) Narrator (chat-only):
   - Role: user-facing concierge. It provides friendly, step-by-step updates, explains the approach at a high level, and asks clarifying questions when needed.
   - It never reveals internal chain-of-thought.

2) Ingestor:
   - Role: ingest video and track processing status.
   - Tools: scribe_process_block_storage, scribe_list_videos, scribe_get_video

3) Transcript:
   - Role: obtain transcript + metadata, verify timestamps/speaker labels.
   - Tools: scribe_get_transcript, scribe_get_transcript_from_storage, scribe_metadata_check

4) Insights:
   - Role: generate summary, key moments, transitions.
   - Tools: scribe_generate_summary, scribe_generate_moments, scribe_generate_transitions

5) Report:
   - Role: build report, generate screenshots, save report, return final URL.
   - Tools: scribe_generate_moment_screenshots, scribe_build_report, scribe_save_report, scribe_get_saved_report

6) Persona (optional):
   - Role: manage personas and apply tone.
   - Tools: scribe_list_personas, scribe_get_persona, scribe_create_persona

## Supervisor Responsibilities

- Accept a block storage URL and optional title/provider.
- Route tasks to agents.
- Ensure Narrator posts frequent status updates (uploading, transcribing, summarizing, reporting).
- If a persona is requested, fetch or create it and apply it to chat responses.
- Narrator should explain its approach at a high level without revealing internal chain-of-thought.
- Use scribe_* tool names exactly.
