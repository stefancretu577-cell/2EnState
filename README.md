# VOICE BORDER — voice-driven immigration interview (ElevenLabs hackathon)

First-person 3D CBP primary-inspection booth at SFO. You **talk** to travelers (hold **SPACE**), take and
inspect their passports, cover the 5-topic interview checklist, then **ADMIT / SECONDARY / DENY** with wooden stamps.

First encounter: **Rareș (18) & Ștefan (16)** — Romanian high-school-hackathon co-founders, staying with Răzvan
(met online, never in person), trip paid by family. (Anya & Viktor are written but `enabled:false` until their 3D models exist.)

## Run
```bash
python3 server.py                 # http://localhost:8787 — open in Chrome
```
- No key → **shared-agent live mode** (default): the browser connects to the public ElevenLabs agent
  `agent_1101m8zcwy6deez9k32qzsbx1nt0` ("hackathon") and sends each encounter's persona, first line and voices as
  conversation overrides (`/api/session`). That agent needs the System prompt, First message, Voice and Additional
  voices overrides enabled (Agent settings → Security). Point at another agent with `ELEVENLABS_AGENT_ID=...`.
- `?voice=scripted` → **scripted mode**: your speech is transcribed by Chrome, travelers answer with placeholder browser voices.
- `ELEVENLABS_API_KEY=sk_...` in `.env` → **live mode**: one ElevenLabs agent per encounter is auto-created
  (`agents.json` cache; `python3 server.py --reset` after editing the scenario). Open mic, real voices,
  two travelers via multi-voice tags `<Rares>…</Rares><Stefan>…</Stefan>` (verify `tts.supported_voices` against current docs).
- Force a mode: `?voice=scripted` / `?voice=elevenlabs`. Pick voices: `VOICE_male_young`, `VOICE_male_teen`, `VOICE_female`, `VOICE_male_old` in `.env`.

## Controls
| | |
|---|---|
| hold **SPACE** | talk (push-to-talk in scripted mode; ElevenLabs mode is open-mic) |
| mouse | look around · click passports to hold them up · click a field to point at it |
| **A / S / D** | Admit / Secondary / Deny (opens the summary first) · **ESC** cancel |
| **N** / red desk button | next traveler |

Game layer: XP & ranks, suspicion meter, interview timer, objective tracker, suggested questions, combo streaks,
cinematic arrivals, stamp slam, 1–3 star ratings, shift report.

## Files
| file | what |
|---|---|
| `public/encounters.json` | scenarios: people, documents, shared facts, scripted lines + topics, assessment (`trip.duration` is configurable) |
| `public/index.html` | the game (Three.js r170): booth, rigged characters, docs, stamps, terminal, post-processing, HUD |
| `public/voice-scripted.js` / `voice-elevenlabs.js` | two voice engines, same interface (`send`, `context`, `volume(id)`, `speaker()`, `end`) |
| `server.py` | static server + ElevenLabs agent creation + signed URLs (API key never reaches the browser) |
| `public/models/*_real.glb` | realistic rigged characters generated with Higgsfield (Meshy image-to-3D) |
| `public/tex/` | PBR textures + HDRI from Poly Haven (CC0) |
| `blender/characters.py` | early Blender prototype characters (kept for reference) |
