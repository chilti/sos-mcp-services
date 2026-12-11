# Multilingual Support, Neural TTS Voices & Rate Limiting

`research-onboarding-kit` adapts its HTML UI, generated documents, Web Speech fallback, and `edge-tts` dual-voice dialogue synthesizer to any language via `--lang <code>`.

## 1. Curated Neural Voice Pairs (`edge-tts`)

When `--lang` matches a locale prefix below, `media_compilers.py` uses distinct female and male neural voices (`Speaker 1: Domain Specialist`, `Speaker 2: Data Scientist`) with `+4%` speaking rate and `0.28 s` inter-turn pause:

| Language / `--lang` | Female Voice (Speaker 1) | Male Voice (Speaker 2) | Web Speech `lang` |
| :--- | :--- | :--- | :--- |
| `es-MX`, `es` | `es-MX-DaliaNeural` | `es-MX-JorgeNeural` | `es-MX` |
| `es-ES` | `es-ES-ElviraNeural` | `es-ES-AlvaroNeural` | `es-ES` |
| `es-AR` | `es-AR-ElenaNeural` | `es-AR-TomasNeural` | `es-AR` |
| `es-CO` | `es-CO-SalomeNeural` | `es-CO-GonzaloNeural` | `es-CO` |
| `en`, `en-US` | `en-US-JennyNeural` | `en-US-AndrewNeural` | `en-US` |
| `en-GB` | `en-GB-SoniaNeural` | `en-GB-RyanNeural` | `en-GB` |
| `pt`, `pt-BR` | `pt-BR-FranciscaNeural` | `pt-BR-AntonioNeural` | `pt-BR` |
| `fr`, `fr-FR` | `fr-FR-DeniseNeural` | `fr-FR-HenriNeural` | `fr-FR` |
| `de`, `de-DE` | `de-DE-KatjaNeural` | `de-DE-ConradNeural` | `de-DE` |
| `it`, `it-IT` | `it-IT-ElsaNeural` | `it-IT-DiegoNeural` | `it-IT` |

> **Dynamic Locale Discovery:** For any unlisted locale (e.g., `ja`, `ko`, `nl`, `es-CL`), `media_compilers.py` calls `edge_tts.list_voices()`, filters matching `Locale`, and selects one Female + one Male neural voice automatically (overrideable via `--voice-a` / `--voice-b`).

## 2. Inter-Process Rate Limiting & Fallback Chain

1. **Inter-process lock:** `<tempdir>/sos_onboarding_edge_tts.lock` with `time.monotonic()` guarantees at least **`1.0 s`** between consecutive turn requests across concurrent sub-agents (`<= 1 req/s`).
2. **Exponential backoff:** Retries transient HTTP/WebSocket errors up to `3` attempts (`1.5 s`, `3.0 s`, `6.0 s`) logging attempts to `stderr`.
3. **Concatenation:**
   - Primary: `ffmpeg` normalizes each turn to `24 kHz` mono PCM WAV (`_tmp`) -> writes `.wav` + `128k` `.mp3`.
   - No `ffmpeg` fallback: writes clean concatenated `.mp3` stream directly so Level 1 audio still works.
4. **Offline / No-network fallback:** Windows SAPI (`win32com.client`) -> Linux/macOS `piper` / `espeak-ng` if installed -> omits audio binary gracefully and highlights interactive **Web Speech API** in the HTML Portal.

## 3. Phonetic Cleaning Rules (Spoken Text Only)

The visual `.md` transcript stays editorial, while spoken payloads apply language-appropriate readability cleanup:
- Replace em-dashes (`—`) with brief commas for natural breath pauses.
- Spell out hard-to-read uppercase consonant acronyms (`JCR`, `JNCI`, `FPI`, `EPI`) in Spanish without altering the displayed Markdown/HTML script.
