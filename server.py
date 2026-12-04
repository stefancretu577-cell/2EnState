#!/usr/bin/env python3
"""BORDERLINE server — zero dependencies.
- serves ./public
- creates one ElevenLabs Conversational AI agent per traveler (cached in agents.json)
- hands the browser a signed URL so the API key never leaves the server
Run:  ELEVENLABS_API_KEY=sk_... python3 server.py   (or put the key in .env)
"""
import json, os, sys, urllib.request, urllib.error, urllib.parse
import ssl
# python.org builds on macOS ship without CA certs: fall back to the system bundle
SSL_CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem") if os.path.exists("/etc/ssl/cert.pem") else ssl.create_default_context()
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.abspath(__file__))
API = "https://api.elevenlabs.io"
CACHE = os.path.join(ROOT, "agents.json")

def load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))
load_env()
KEY = os.environ.get("ELEVENLABS_API_KEY", "")
# Public ElevenLabs agent ("hackathon") with prompt / first message / voice overrides enabled.
# Used when there is no API key: the browser connects to it directly and sends each encounter's
# persona as overrides, so no per-encounter agents need to be created.
AGENT_ID = os.environ.get("ELEVENLABS_AGENT_ID", "agent_1101m8zcwy6deez9k32qzsbx1nt0")

ENCOUNTERS = json.load(open(os.path.join(ROOT, "public", "encounters.json"), encoding="utf-8"))

def el(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"xi-api-key": KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs {e.code} on {path}: {e.read().decode()[:600]}")

# Fallback premade voices (used only if /v1/voices lookup fails) — swap for hand-picked voice IDs
FALLBACK = {"male_young": "TX3LPaxmHKxFdv7VOQHJ", "male_teen": "IKne3meq5aSn9XLyUdCD",
            "female": "EXAVITQu4vr4xNa2wDKk", "male_old": "pqHfZKP75CvOlQylNhV4"}
# Optional: force specific voices, e.g. VOICE_male_teen=abc123 in .env
def pick_voices():
    out = {}
    try:
        vs = el("GET", "/v1/voices").get("voices", []) if KEY else []
    except Exception as e:
        print("voice lookup failed:", e); vs = []
    def find(gender, ages, exclude):
        for age in ages:
            for v in vs:
                lab = {k: (val or "").lower() for k, val in (v.get("labels") or {}).items()}
                if lab.get("gender") == gender and age in lab.get("age", "") and v["voice_id"] not in exclude:
                    return v["voice_id"]
        return None
    used = set()
    for slot, g, ages in [("male_young", "male", ["young"]), ("male_teen", "male", ["young", "middle"]),
                          ("female", "female", ["young", "middle"]), ("male_old", "male", ["old", "middle"])]:
        vid = os.environ.get("VOICE_" + slot) or find(g, ages, used) or FALLBACK[slot]
        used.add(vid); out[slot] = vid
    return out

def ascii_name(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s) if c.isalpha() and ord(c) < 128)

SYSTEM = """You are role-playing at U.S. passport control (CBP primary inspection) at San Francisco International Airport. Today is 23.11.2026.
The user is the CBP OFFICER interviewing you. Speak ONLY as the traveler(s), out loud, like real nervous people at an airport counter — never like an AI assistant.

WHO YOU ARE:
{persona}

FACTS YOU MUST STAY CONSISTENT WITH:
{facts}
Destination: {dest}. Planned stay: {duration}. Accommodation: {host}. Paid by: {funding}.

DOCUMENTS ON THE OFFICER'S DESK:
{docs}

HOW TO SPEAK:
- Short, natural spoken answers (usually 1–2 sentences; longer only if the question needs an explanation). Hesitations, pauses ("uh...", "I mean—"), self-corrections are good. Show nerves through HOW you speak, never by saying "I'm nervous".
- Don't volunteer everything at once; let the officer dig. Never lie about the facts above unless the facts say so.
- Remember everything already said in this interview; never repeat an earlier answer word for word.
- When the officer says the passport was stamped ADMITTED / SECONDARY / DENIED, react in character in one or two sentences.
- Speak the language the officer uses.{multi}"""

MULTI = """

TWO PEOPLE ARE AT THE COUNTER: {names}. Every reply must be written as one or more voice-tagged segments, e.g.
<{a}>We're from Romania.</{a}> <{b}>Yeah.</{b}>
- Decide naturally who answers: questions aimed at one person (by name or "you" with context) are answered by them; the other may add a short remark, correct a detail, or stay silent.
- Each person keeps their own personality, age and memory; they know what the other already said and don't repeat it.
- Never put text outside the tags."""

def build_agent(e, voices):
    """Prompt, first message and TTS config for one encounter (shared by both connection modes)."""
    docs = "\n".join(f"- {d['title']} ({d['owner']}): " + "; ".join(f"{k}: {v}" for k, v in d["fields"].items()) for d in e["documents"])
    tags = [ascii_name(m["name"]) for m in e["members"]]
    tag_of = {m["id"]: t for m, t in zip(e["members"], tags)}
    multi = MULTI.format(names=" and ".join(m["name"] + f" (tag <{t}>)" for m, t in zip(e["members"], tags)), a=tags[0], b=tags[-1]) if len(tags) > 1 else ""
    tr = e["trip"]
    prompt = SYSTEM.format(persona=e["persona"], facts=e["facts"], docs=docs, multi=multi,
                           dest=tr["destination"], duration=tr["duration"], host=tr["host"], funding=tr["funding"])
    if len(tags) > 1:
        first = " ".join(f"<{tag_of[sid]}>{txt}</{tag_of[sid]}>" for sid, txt in e["first"])
    else:
        first = " ".join(t for _, t in e["first"])
    tts = {"voice_id": voices[e["members"][0]["voice"]]}
    if len(tags) > 1:
        tts["supported_voices"] = [{"label": t, "voice_id": voices[m["voice"]], "description": f"{m['name']}, {m['age']}"} for m, t in zip(e["members"], tags)]
    return prompt, first, tts

_VOICES = None
def voices_once():
    global _VOICES
    if _VOICES is None:
        _VOICES = pick_voices()
    return _VOICES

def ensure_agents():
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    missing = [e for e in ENCOUNTERS if e["id"] not in cache]
    if not missing:
        return cache
    voices = voices_once()
    for e in missing:
        prompt, first, tts = build_agent(e, voices)
        body = {"name": f"Borderline – {e['title']}",
                "conversation_config": {"agent": {"first_message": first, "language": "en", "prompt": {"prompt": prompt, "temperature": 0.85}},
                                        "tts": tts, "turn": {"turn_timeout": 20}}}
        try:
            res = el("POST", "/v1/convai/agents/create", body)
        except RuntimeError as err:  # multi-voice not accepted → single voice fallback
            print("agent create failed, retrying single-voice:", err)
            tts.pop("supported_voices", None)
            res = el("POST", "/v1/convai/agents/create", body)
        cache[e["id"]] = res["agent_id"]
        print("created agent", e["id"], res["agent_id"])
        json.dump(cache, open(CACHE, "w"), indent=2)
    return cache

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=os.path.join(ROOT, "public"), **kw)

    def send_json(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/api/config":
            return self.send_json(200, {"elevenlabs": bool(KEY or AGENT_ID), "apiKey": bool(KEY)})
        if u.path == "/api/session":
            # No key needed: shared public agent + per-encounter overrides.
            tid = urllib.parse.parse_qs(u.query).get("encounter", [""])[0]
            e = next((x for x in ENCOUNTERS if x["id"] == tid), None)
            if not e:
                return self.send_json(404, {"error": "unknown encounter"})
            prompt, first, tts = build_agent(e, voices_once())
            return self.send_json(200, {"agentId": AGENT_ID, "prompt": prompt, "firstMessage": first,
                                        "voiceId": tts["voice_id"], "supportedVoices": tts.get("supported_voices")})
        if u.path == "/api/signed-url":
            if not KEY:
                return self.send_json(500, {"error": "ELEVENLABS_API_KEY missing. Put it in borderline/.env"})
            tid = urllib.parse.parse_qs(u.query).get("encounter", [""])[0]
            try:
                agents = ensure_agents()
                aid = agents[tid]
                r = el("GET", "/v1/convai/conversation/get-signed-url?agent_id=" + aid)
                return self.send_json(200, {"signedUrl": r["signed_url"], "agentId": aid})
            except Exception as e:
                print("ERR", e)
                return self.send_json(500, {"error": str(e)})
        return super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8787))
    if "--reset" in sys.argv and os.path.exists(CACHE):
        os.remove(CACHE)
    print(f"BORDERLINE running on http://localhost:{port}  (" + ("API key: per-encounter agents" if KEY else f"shared agent {AGENT_ID} with overrides") + ")")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
