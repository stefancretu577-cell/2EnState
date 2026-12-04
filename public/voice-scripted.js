// Scripted voice (placeholder until ElevenLabs is wired in). SAME interface as voice-elevenlabs.js:
//   const v = await createVoice(encounter, { onLine(text, who, speakerId), onMode(mode, speakerId), onTopic(topic) })
//   v.send(text)        officer says something → traveler(s) answer
//   v.context(text)     silent info for the travelers
//   v.volume(id)        0..1 loudness of that traveler (drives Blender lip-sync)
//   v.speaker()         id of whoever is talking now (or null)
//   v.end()
export async function createVoice(enc, { onLine, onMode, onTopic = () => {} }) {
  const synth = window.speechSynthesis;
  const members = Object.fromEntries(enc.members.map(m => [m.id, m]));
  const intents = enc.intents.map(i => ({ ...i, rx: new RegExp(i.re, "i"), n: 0 }));
  let fallbackN = 0, current = null, ended = false, gen = 0, queue = Promise.resolve();

  const voices = () => (synth?.getVoices?.() || []).filter(v => v.lang.startsWith("en"));
  const FEM = /female|samantha|victoria|karen|moira|tessa|fiona|zira|susan|serena|allison|ava/i;
  function pickVoice(m) {
    const vs = voices(), pool = vs.filter(v => (m.gender === "female") === FEM.test(v.name));
    const list = pool.length ? pool : vs, i = enc.members.indexOf(m) + (m.id.length % 3);
    return list.length ? list[i % list.length] : null;
  }

  function speakOne(id, text, g, topic) {
    return new Promise(res => {
      if (ended || g !== gen) return res();
      const m = members[id] || enc.members[0];
      current = m.id; onLine(text, "ai", m.id, { topic: topic || null }); onMode("speaking", m.id);
      let fin = false;
      const done = () => { if (fin) return; fin = true; if (g === gen) current = null; res(); };
      const fallbackMs = 400 + text.length * 72 / (m.rate || 1); // ≈ real speaking speed
      if (synth) {
        const u = new SpeechSynthesisUtterance(text);
        u.voice = pickVoice(m); u.rate = m.rate || 1; u.pitch = m.pitch || 1;
        u.onend = done; u.onerror = done; synth.speak(u);
        setTimeout(done, fallbackMs + 1500); // Chrome sometimes never fires onend on long utterances
      } else setTimeout(done, fallbackMs);
    });
  }
  function play(lines, g = gen, topic) {
    queue = queue.then(async () => {
      for (const [id, text] of lines) {
        if (ended || g !== gen) return;
        await speakOne(id, text, g, topic);
        await new Promise(r => setTimeout(r, 260 + Math.random() * 300)); // natural gap between speakers
      }
      if (g === gen && !ended) onMode("listening", null);
    });
  }

  setTimeout(() => play(enc.first), 400);

  return {
    send(text) {
      if (ended) return;
      const verdict = /\(the officer/i.test(text);
      if (verdict) { gen++; queue = Promise.resolve(); current = null; synth?.cancel(); }
      const hit = intents.find(i => i.rx.test(text));
      let lines, topic = null;
      if (hit) { lines = hit.lines[hit.n % hit.lines.length]; hit.n++; topic = hit.topic || null; if (topic) onTopic(topic); }
      else lines = enc.fallback[fallbackN++ % enc.fallback.length];
      onMode("processing", null);
      const g = gen;
      setTimeout(() => play(lines, g, topic), 450 + Math.random() * 500); // "thinking" before answering
    },
    context() {},
    speaker: () => current,
    volume(id) {
      if (!current || (id && id !== current)) return 0;
      const n = performance.now();
      return Math.max(0, 0.12 + 0.12 * Math.sin(n / 70) + 0.08 * Math.sin(n / 23));
    },
    end() { ended = true; current = null; synth?.cancel(); },
  };
}
