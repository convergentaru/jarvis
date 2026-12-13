# Olezhek GSM assistant — Sasha case corpus acceptance runbook

**Target date:** 2026-12-13  
**Goal:** an incoming call to the Huawei GSM SIM is answered by the existing local assistant, which identifies itself as **Олежек**, listens in Russian, answers through the configured Hermes/Qwen model, and speaks using the user's authorized Olezhek voice profile. Answers about Sasha's case must be grounded in the local case corpus.

This file is an acceptance runbook, not evidence that the live system currently passes. The most recent recorded runtime verification is dated 2026-12-10; re-check every process, route, model and voice profile before acting on that checkpoint.

## Preserve the existing working path

- Reuse the existing `/home/oleg/projects/pipecat-hermes-skill` bridge and its штатный launcher. Do not write a second custom telephony bridge.
- Preserve Huawei E173 / `dongle0`, `chan_dongle`, the current live gain values, `/etc/asterisk/dongle.conf`, and the existing `from-gsm` context.
- Preserve the existing Asterisk ARI/Stasis path and Hermes Gateway. Do not restart healthy components merely to test one layer.
- Do not start a duplicate bridge or TTS worker.
- Keep all STT, LLM and TTS processing local. Do not silently fall back to a cloud voice or cloud transcription service.

## Required call behaviour

1. An incoming GSM call is answered once and enters the existing `Stasis(hermes)` application.
2. The assistant gives one short greeting: “Здравствуйте, я Олежек. Слушаю вас.” It must not replay the greeting after every recognized phrase or after a short pause.
3. The call has one persistent session. It listens after the greeting, transcribes Russian speech, sends the utterance and relevant case context to Hermes, plays the answer, then returns to listening.
4. A caller can interrupt or ask a follow-up without the session being reset to the greeting.
5. On hangup, the session and its transcript/metadata are closed cleanly. Do not speak private case details before the caller asks for them.

## Voice profile

- The required spoken identity is **Олежек**, using the user's own authorized voice-clone profile.
- Verify the actual configured profile, model, speaker/reference audio and worker logs before the call.
- The 2026-12-10 checkpoint names Qwen3-TTS 0.6B CustomVoice with speaker `Serena`; that is not proof that the Olezhek voice clone is selected. Do not accept Serena or a generic system voice as success.
- Keep the existing Qwen TTS worker and model files. Do not download or replace voice models during this repair.

## Sasha case corpus and retrieval

- Store source case files and OCR text only on the local machine. Never commit originals, OCR dumps, transcripts, embeddings, phone numbers, API keys, or other case/personal data to GitHub.
- A Library item named `obvinzakluch(1).pdf` (about 121 MB) was found during preparation. This is a candidate source, not proof that the complete case corpus is on the PC or indexed.
- The separate PravoAI installation guide describes `~/projects/pravoai/data/docs/` and `data/pravoai.sqlite3`, but its current basic ingest path skips scanned PDFs without a searchable text layer. Do not assume that PravoAI already contains Sasha's files.
- Inspect the real local case-data directory and index status. Include OCR for scans, preserve page boundaries and source filenames, and rebuild/update the local index only when safe for the active GPU workload.
- Each case answer must retrieve supporting passages from the local corpus. Prefer concise citations in speech such as “в обвинительном заключении, том/страница …”; show the exact file and page in the transcript/log.
- If retrieval returns no relevant passage, Олежек must say that the local materials do not contain a verified answer. Never invent dates, names, document contents, evidence, or procedural events.

## Acceptance test — do not mark complete before all checks pass

| Check | Required evidence |
|---|---|
| GSM route | Live Asterisk dialplan shows the correct `from-gsm` route to `Stasis(hermes)`; no static Hello World loop |
| Bridge | Existing bridge receives the incoming Stasis event and creates one call session |
| Audio in | Russian caller speech is transcribed; input audio/RMS or equivalent bridge evidence is present |
| Retrieval | A known question returns a relevant Sasha-case passage with source filename and page |
| Reasoning | The reply is grounded in retrieved passages and says when evidence is absent |
| Voice out | Audible response uses the Olezhek clone, not Serena or a system fallback |
| Session | Greeting plays once; a follow-up question is answered without restarting the greeting |
| Hangup | Call ends cleanly; no stuck channel or duplicate session |

Run diagnostics and synthetic tests first; only then place one real test call. Keep the known Qwen 9B runtime constraint in mind: on the RTX 3060 12 GB, the 2026-12-10 checkpoint used a 32,768-token runtime context so the LLM and TTS worker could coexist. Do not increase it blindly.

## Last recorded checkpoint (2026-12-10; must be re-verified)

The prior note recorded Asterisk, Hermes Gateway, the existing bridge, Qwen 9B and Qwen TTS as running; the Hermes API returned HTTP 200. It explicitly did **not** record a successful fresh end-to-end GSM call after the model switch. The saved telephony log also contains a prepared privileged dialplan helper; inspect its current state before running it, and do not assume it is still pending or already applied.

**Definition of done:** the user can call the SIM today, hear Олежек in the intended cloned voice, ask a question grounded in Sasha's indexed case documents, and receive a correct spoken answer with a verifiable source reference. Until the live call passes the checks above, report the system as not yet accepted.
