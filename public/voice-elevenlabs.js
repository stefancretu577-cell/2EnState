// ElevenLabs Conversational AI voice engine (send, context, volume(id), speaker(), end).
// One agent per encounter (created by server.py from encounters.json). For two travelers the agent
// uses ElevenLabs multi-voice: it wraps each character's words in <Rares>…</Rares> / <Stefan>…</Stefan>.
import { Conversation } from "https://esm.sh/@elevenlabs/client";

const ascii = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^A-Za-z]/g, "");

export async function createVoice(enc, { onLine, onMode, onTopic = () => {} }) {
  // With an API key on the server: per-encounter agent via signed URL.
  // Without: the shared public "hackathon" agent, configured per encounter through overrides.
  const cfg = await fetch("/api/config").then(r => r.json()).catch(() => ({}));
  let session;
  if (cfg.apiKey) {
    const r = await fetch(`/api/signed-url?encounter=${enc.id}`).then(r => r.json());
    if (!r.signedUrl) throw new Error(r.error || "no signed url");
    session = { signedUrl: r.signedUrl };
  } else {
    // Local python server → /api/session. Static hosting (GitHub Pages, no server) → build the same overrides in the browser.
    const s = await fetch(`/api/session?encounter=${enc.id}`).then(r => r.json()).catch(() => null)
      ?? (await import("./agent-config.js")).buildSession(enc);
    if (!s.agentId) throw new Error(s.error || "no agent");
    session = {
      agentId: s.agentId,
      overrides: {
        agent: { prompt: { prompt: s.prompt }, firstMessage: s.firstMessage },
        tts: { voiceId: s.voiceId, ...(s.supportedVoices ? { supportedVoices: s.supportedVoices } : {}) },
      },
    };
  }
  const byTag = Object.fromEntries(enc.members.map(m => [ascii(m.name).toLowerCase(), m.id]));
  let mode = "listening", current = null;

  // split "<Rares>hi</Rares> <Stefan>hey</Stefan>" into [[id,text],...]
  function segments(text) {
    const out = [], rx = /<\s*([A-Za-z]+)\s*>([\s\S]*?)<\s*\/\s*\1\s*>/g; let m;
    while ((m = rx.exec(text))) if (m[2].trim()) out.push([byTag[m[1].toLowerCase()] || enc.members[0].id, m[2].trim()]);
    if (!out.length) out.push([current || enc.members[0].id, text.replace(/<[^>]+>/g, "").trim()]);
    return out;
  }

  const conv = await Conversation.startSession({
    ...session,
    connectionType: "websocket",
    onModeChange: m => { mode = m.mode; if (mode !== "speaking") current = null; onMode(mode === "speaking" ? "speaking" : "listening", current); },
    onMessage: m => {
      const who = (m.source || m.role) === "user" ? "user" : "ai", text = m.message || m.text;
      if (!text) return;
      if (who === "user") return onLine(text, "user", null);
      for (const [id, t] of segments(text)) { current = id; onLine(t, "ai", id); onMode("speaking", id); }
    },
    onError: e => console.error("ElevenLabs:", e),
  });
  return {
    send(text) { conv.sendUserMessage?.(text); },
    context(text) { conv.sendContextualUpdate?.(text); },
    speaker: () => (mode === "speaking" ? current || enc.members[0].id : null),
    volume(id) { try { if (mode !== "speaking") return 0; if (id && current && id !== current) return 0; return conv.getOutputVolume(); } catch { return 0; } },
    end() { conv.endSession().catch(() => {}); },
    live: true, // mic is always open: the officer just talks
  };
}
