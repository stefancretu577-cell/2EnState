// Builds the ElevenLabs agent overrides for one encounter IN THE BROWSER.
// Mirrors build_agent() in server.py, so the game also runs as a static site (GitHub Pages) with no Python server.
export const SHARED_AGENT_ID = "agent_1101m8zcwy6deez9k32qzsbx1nt0"; // public "hackathon" agent with overrides enabled
const VOICES = { male_young: "TX3LPaxmHKxFdv7VOQHJ", male_teen: "IKne3meq5aSn9XLyUdCD", female: "EXAVITQu4vr4xNa2wDKk", male_old: "pqHfZKP75CvOlQylNhV4" };

const SYSTEM = `You are role-playing at U.S. passport control (CBP primary inspection) at San Francisco International Airport. Today is 23.11.2026.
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
- Speak the language the officer uses.{multi}`;

const MULTI = `

TWO PEOPLE ARE AT THE COUNTER: {names}. Every reply must be written as one or more voice-tagged segments, e.g.
<{a}>We're from Romania.</{a}> <{b}>Yeah.</{b}>
- Decide naturally who answers: questions aimed at one person (by name or "you" with context) are answered by them; the other may add a short remark, correct a detail, or stay silent.
- Each person keeps their own personality, age and memory; they know what the other already said and don't repeat it.
- Never put text outside the tags.`;

const fill = (tpl, vars) => tpl.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
export const asciiName = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^A-Za-z]/g, "");

export function buildSession(e) {
  const docs = e.documents.map(d => `- ${d.title} (${d.owner}): ` + Object.entries(d.fields).map(([k, v]) => `${k}: ${v}`).join("; ")).join("\n");
  const tags = e.members.map(m => asciiName(m.name)), tagOf = Object.fromEntries(e.members.map((m, i) => [m.id, tags[i]]));
  const multi = tags.length > 1 ? fill(MULTI, { names: e.members.map((m, i) => `${m.name} (tag <${tags[i]}>)`).join(" and "), a: tags[0], b: tags[tags.length - 1] }) : "";
  const tr = e.trip;
  const prompt = fill(SYSTEM, { persona: e.persona, facts: e.facts, docs, multi, dest: tr.destination, duration: tr.duration, host: tr.host, funding: tr.funding });
  const firstMessage = tags.length > 1 ? e.first.map(([sid, txt]) => `<${tagOf[sid]}>${txt}</${tagOf[sid]}>`).join(" ") : e.first.map(([, t]) => t).join(" ");
  const voiceId = VOICES[e.members[0].voice];
  const supportedVoices = tags.length > 1 ? e.members.map((m, i) => ({ label: tags[i], voice_id: VOICES[m.voice], description: `${m.name}, ${m.age}` })) : null;
  return { agentId: SHARED_AGENT_ID, prompt, firstMessage, voiceId, supportedVoices };
}
