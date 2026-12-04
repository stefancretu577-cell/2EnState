# VOICE BORDER — voice-driven immigration interview (ElevenLabs hackathon)

First-person 3D CBP booth at SFO. You **talk** to travelers (hold SPACE), check their passports,
cover the 5-topic checklist, then **ADMIT / SECONDARY / DENY** with wooden stamps.

First encounter: **Rareș (18) & Ștefan (16)** — Romanian hackathon co-founders, staying with Răzvan
(met online, never in person), trip paid by family. Then Anya (expired passport) and Viktor (work on a tourism ESTA).

## Run
```bash
python3 server.py                 # http://localhost:8787  (open in Chrome)
```
- No key → **shared-agent live mode** (default): the browser connects to the public ElevenLabs agent
  `agent_1101m8zcwy6deez9k32qzsbx1nt0` ("hackathon") and sends each encounter's persona, first line and voices as
  conversation overrides (`/api/session`). That agent needs the System prompt, First message, Voice and Additional
  voices overrides enabled (Agent settings → Security). Point at another agent with `ELEVENLABS_AGENT_ID=...`.
- `?voice=scripted` → **scripted mode**: your speech is transcribed by Chrome, travelers answer with placeholder browser voices.
- `ELEVENLABS_API_KEY=sk_...` in `.env` → **live mode**: one ElevenLabs agent per encounter is auto-created
  (`agents.json` cache; `python3 server.py --reset` to recreate after editing the scenario). Open mic, real voices.
- Force a mode: `?voice=scripted` or `?voice=elevenlabs`. Pick voices: `VOICE_male_young=...`, `VOICE_male_teen=...`,
  `VOICE_female=...`, `VOICE_male_old=...` in `.env`.

## Files
| file | what |
|---|---|
| `public/encounters.json` | the scenarios: people, documents, shared facts, scripted lines, assessment. **Trip duration is configurable here** (`trip.duration`). |
| `public/index.html` | the 3D game (Three.js): booth, characters, docs, stamps, terminal (mic state, checklist, transcript), decisions, endings |
| `public/voice-scripted.js` / `voice-elevenlabs.js` | two voice engines, same interface (`send`, `context`, `volume(id)`, `speaker()`, `end`) |
| `server.py` | static server + ElevenLabs agent creation + signed URLs (key never reaches the browser) |
| `blender/characters.py` | Blender script: models every character → `public/models/*.glb` + portrait renders `public/img/*` |

Two travelers in one conversation use ElevenLabs **multi-voice** (`tts.supported_voices`, replies tagged
`<Rares>…</Rares><Stefan>…</Stefan>`). If the API rejects that field the server falls back to one voice — verify the
field name against the current ElevenLabs docs.

Re-export characters:
```bash
/Applications/Blender.app/Contents/MacOS/Blender -b -P blender/characters.py -- $PWD/public/models glb stefan rares
/Applications/Blender.app/Contents/MacOS/Blender -b -P blender/characters.py -- $PWD/public/img stefan rares
```
