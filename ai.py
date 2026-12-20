"""AI layer — one interface over AgentRouter and Gemini.

The administrator picks the provider with DARIUS_AI_PROVIDER ("agentrouter",
"gemini", or "auto"). AgentRouter is the managed default; Gemini remains
available as a bring-your-own-key fallback. When no provider is usable, calls
raise AIUnavailable and the affected feature pauses with a clear message.
"""
import json
import re
import ssl

import httpx

import config


class AIUnavailable(Exception):
    pass


# ---------------------------------------------------------------- provider selection

def active_provider() -> str:
    """The provider the administrator has pinned, or the best available one."""
    mode = (config.AI_PROVIDER or "auto").strip().lower()
    if mode in ("agentrouter", "gemini"):
        return mode
    return "agentrouter" if config.AGENTROUTER_API_KEY else "gemini"


def active_model(user: dict | None = None) -> str:
    if active_provider() == "agentrouter":
        return config.AGENTROUTER_MODEL
    return resolve_model(user)


def _tls_verify():
    """Normal verification, or the opt-in local clock-skew workaround.

    X509_V_FLAG_NO_CHECK_TIME (0x200000) still verifies the certificate chain
    and signature; it only ignores the not-before/not-after window. This is for
    demo machines with a badly skewed clock, never for production.
    """
    if not config.ALLOW_CLOCK_SKEW:
        return True
    ctx = ssl.create_default_context()
    ctx.verify_flags |= 0x200000
    return ctx


# ---------------------------------------------------------------- key resolution

def resolve_key(user: dict | None) -> str | None:
    if user:
        k = (user.get("gemini_key") or "").strip()
        if k:
            return k
    return config.SERVER_GEMINI_KEY or None


# Google retires Gemini models over time. Old saved values are transparently
# mapped to their current replacements so existing accounts keep working.
LEGACY_MODELS = {
    "gemini-2.5-flash": "gemini-3.5-flash",
    "gemini-2.5-flash-lite": "gemini-3.5-flash-lite",
    "gemini-2.5-pro": "gemini-3.5-flash",
    "gemini-2.0-flash": "gemini-3.5-flash",
    "gemini-2.0-flash-lite": "gemini-3.5-flash-lite",
    "gemini-1.5-flash": "gemini-3.5-flash",
    "gemini-1.5-pro": "gemini-3.5-flash",
}


def resolve_model(user: dict | None) -> str:
    m = ((user or {}).get("model") or "").strip()
    return LEGACY_MODELS.get(m, m or config.DEFAULT_MODEL)


def _extract_json(text: str):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = text.find(open_ch)
        end = text.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                continue
    raise AIUnavailable("AI returned unparseable output")


def gemini_generate(key: str, model: str, system: str, user: str, temp: float = 0.7,
                    json_mode: bool = True, images: list[dict] | None = None) -> str:
    parts = [{"text": user}]
    for img in images or []:
        parts.append({"inline_data": {"mime_type": img["mime"], "data": img["b64"]}})
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": temp, "maxOutputTokens": 4096},
    }
    if json_mode:
        payload["generationConfig"]["responseMimeType"] = "application/json"
    try:
        r = httpx.post(
            f"{config.GEMINI_BASE}/{model}:generateContent",
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            json=payload,
            timeout=90,
        )
    except httpx.HTTPError as e:
        raise AIUnavailable(f"Gemini unreachable: {e.__class__.__name__}")
    if r.status_code == 400 and "API key not valid" in r.text:
        raise AIUnavailable("Invalid Gemini API key — check Settings")
    if r.status_code == 400 and "location is not supported" in r.text:
        raise AIUnavailable("Gemini is not available from this server's region — "
                            "deploy in a supported region (US/EU)")
    if r.status_code in (401, 403):
        raise AIUnavailable("Gemini rejected the API key (403) — check permissions/billing")
    if r.status_code == 429:
        raise AIUnavailable("Gemini free-tier limit hit (429) — try again shortly, "
                            "or switch model in Settings")
    if r.status_code in (404, 503):
        try:
            detail = str((r.json().get("error") or {}).get("message") or "").strip()
        except (ValueError, AttributeError):
            detail = ""
        if r.status_code == 503:
            raise AIUnavailable("Gemini is busy right now (503) — try again in a moment")
        raise AIUnavailable(detail or "That Gemini model is unavailable — pick another in Settings")
    if r.status_code >= 400:
        raise AIUnavailable(f"Gemini error {r.status_code}")
    data = r.json()
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        raise AIUnavailable("Gemini returned an empty response")


def agentrouter_generate(key: str, model: str, system: str, user: str,
                         json_mode: bool = True, images: list[dict] | None = None) -> str:
    """One call to AgentRouter's OpenAI Responses endpoint.

    The GPT-6.2 models reject `temperature`, so it is never sent. Sol accepts a
    reasoning-effort hint; Astra does not, so the hint is model-gated.
    """
    payload = {
        "model": model,
        "instructions": system,
        "input": user,
        "max_output_tokens": 4096,
    }
    if images:
        content = [{"type": "input_text", "text": user}]
        for img in images:
            content.append({
                "type": "input_image",
                "image_url": f"data:{img['mime']};base64,{img['b64']}",
                "detail": "auto",
            })
        payload["input"] = [{"role": "user", "content": content}]
    if json_mode:
        payload["text"] = {"format": {"type": "json_object"}}
    if "sol" in model and config.AGENTROUTER_REASONING:
        payload["reasoning"] = {"effort": config.AGENTROUTER_REASONING}
    try:
        r = httpx.post(
            f"{config.AGENTROUTER_BASE}/responses",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "User-Agent": config.AGENTROUTER_USER_AGENT,
            },
            json=payload,
            timeout=120,
            verify=_tls_verify(),
        )
    except httpx.HTTPError as e:
        raise AIUnavailable(f"AgentRouter unreachable: {e.__class__.__name__}")
    if r.status_code >= 400:
        try:
            detail = str((r.json().get("error") or {}).get("message") or "").strip()
        except (ValueError, AttributeError):
            detail = ""
        if r.status_code == 401:
            raise AIUnavailable("AgentRouter rejected the request (401) — check the "
                                "admin key and client headers")
        if r.status_code == 429:
            raise AIUnavailable("AgentRouter rate limit hit (429) — try again shortly")
        if "无可用渠道" in detail or "no available channel" in detail.lower():
            raise AIUnavailable(
                f"AgentRouter has no available channel for {model} right now — try again "
                "shortly, switch the server model, or use the Gemini provider.")
        raise AIUnavailable(detail or f"AgentRouter error {r.status_code}")
    try:
        data = r.json()
    except ValueError:
        raise AIUnavailable("AgentRouter returned an unreadable response")
    text = "".join(
        c.get("text", "")
        for item in data.get("output", [])
        if item.get("type") == "message"
        for c in item.get("content", [])
        if c.get("type") == "output_text"
    ).strip()
    if not text:
        if data.get("status") == "incomplete":
            raise AIUnavailable("AgentRouter response was cut off — try again")
        raise AIUnavailable("AgentRouter returned an empty response")
    return text


def generate_json(key, model, system, user, temp=0.7, images=None):
    return _extract_json(gemini_generate(key, model, system, user, temp, json_mode=True,
                                         images=images))


class Ctx:
    """Resolved AI context: the admin's provider, key and model for a call."""

    def __init__(self, user: dict | None):
        self.provider = active_provider()
        if self.provider == "agentrouter":
            self.key = config.AGENTROUTER_API_KEY or None
            self.model = config.AGENTROUTER_MODEL
            if not self.key:
                raise AIUnavailable(
                    "AgentRouter is the configured provider but no key is set — "
                    "add DARIUS_AGENTROUTER_KEY on the server.")
        else:
            self.key = resolve_key(user)
            self.model = resolve_model(user)
            if not self.key:
                raise AIUnavailable(
                    "No Gemini key configured — set DARIUS_SERVER_AI_KEY on the server, "
                    "or add your own Google AI Studio key in Settings.")

    def json(self, system: str, user: str, temp: float = 0.7,
             images: list[dict] | None = None):
        if self.provider == "agentrouter":
            return _extract_json(agentrouter_generate(
                self.key, self.model, system, user, json_mode=True, images=images))
        return generate_json(self.key, self.model, system, user, temp, images=images)


def test_active(user: dict | None, key: str | None = None,
                model: str | None = None) -> dict:
    """Ping the provider that will actually serve calls, without saving anything."""
    provider = active_provider()
    if provider == "agentrouter":
        k = config.AGENTROUTER_API_KEY
        if not k:
            raise AIUnavailable("AgentRouter is selected but DARIUS_AGENTROUTER_KEY is missing")
        m = config.AGENTROUTER_MODEL
        reply = agentrouter_generate(
            k, m, "You are a health check.", "Reply with the single word OK",
            json_mode=False)
        return {"ok": reply.strip().upper().startswith("OK"), "provider": provider,
                "model": m, "source": "AgentRouter (managed by admin)",
                "reply": reply[:120]}
    k = (key or "").strip() or resolve_key(user)
    m = (model or "").strip() or resolve_model(user)
    if not k:
        raise AIUnavailable("No Gemini key configured (add yours in Settings)")
    reply = gemini_generate(k, m, "You are a health check.",
                            "Reply with the single word OK", temp=0.0, json_mode=False)
    used_user_key = bool((key or "").strip()
                         or ((user or {}).get("gemini_key") or "").strip())
    return {"ok": reply.strip().upper().startswith("OK"), "provider": provider,
            "model": m, "source": "your Gemini key" if used_user_key else "server key",
            "reply": reply[:120]}


# ---------------------------------------------------------------- shared helpers

def _fields(agent: dict) -> list:
    import db
    return db.jload(agent.get("schema_json"), {}).get("fields", [])


def _computeds(agent: dict) -> list:
    import db
    return db.jload(agent.get("logic_json"), {}).get("computed", [])


def coerce_value(raw, field: dict):
    """Leniently coerce an extracted value to the field's declared type."""
    t = field.get("type", "text")
    if raw is None:
        return None
    if t == "number":
        if isinstance(raw, (int, float)):
            return raw
        s = str(raw).strip().lower().replace(",", "").replace("₦", "")
        m = re.search(r"(-?\d+(?:\.\d+)?)\s*(k|m|thousand|million)?", s)
        if not m:
            return str(raw)
        num = float(m.group(1))
        suffix = m.group(2)
        if suffix in ("k", "thousand"):
            num *= 1_000
        elif suffix in ("m", "million"):
            num *= 1_000_000
        return int(num) if num.is_integer() else num
    if t == "boolean":
        if isinstance(raw, bool):
            return raw
        return str(raw).strip().lower() in ("true", "yes", "y", "1", "correct")
    if t == "multiselect":
        if isinstance(raw, list):
            return [str(x) for x in raw]
        return [str(raw)]
    return str(raw)


_PHONE_RE = re.compile(r"(?:\+?234|0)[\d\s\-()]{9,20}")


def _find_phone(text: str) -> str:
    """Pull a Nigerian mobile number out of casual text, separators and all."""
    for match in _PHONE_RE.finditer(text or ""):
        digits = re.sub(r"\D", "", match.group())
        if len(digits) == 13 and digits.startswith("234"):
            return digits
        if len(digits) == 11 and digits.startswith("0"):
            return digits
    return ""


# ---------------------------------------------------------------- 1. agent draft

DRAFT_SYSTEM = """You design conversational data-collection agents for Darius, a consumer app.
Given an agent name and the owner's brief, design the agent.

Return JSON:
{
  "personality": "2-3 sentences, warm and human, written as instructions for the agent ('You are ... , you speak like ...')",
  "opening_message": "1-2 friendly lines the agent opens with (no questions yet, no rigid form-speak)",
  "fields": [
    {"key": "snake_case", "label": "Human label", "type": "text|number|date|select|multiselect|boolean",
     "description": "what to ask or listen for, phrased for a conversation",
     "required": true, "options": ["only for select/multiselect", "..."]}
  ],
  "computeds": [
    {"key": "snake_case", "label": "Column label", "options": ["2-4 short qualitative values"],
     "rule": "natural-language condition referencing field keys, e.g. 'hot if urgency is high and budget above 100000; cold if just browsing'"}
  ]
}

Rules: 5-9 fields, at most 3 required; 0-3 computeds; keys lowercase snake_case;
qualitative over bureaucratic — the owner is a normal person, not a corporation.
Never mention Darius or the software in the personality or opening_message: the respondent
should experience the owner's business, not the platform.
Always make the FIRST field a required text field with key "name" and label "Name" so
records can address people by name instead of a guest number."""


def draft_agent(ctx: Ctx, name: str, brief: str) -> dict:
    out = ctx.json(DRAFT_SYSTEM, f"Agent name: {name}\nOwner's brief: {brief}")
    out.setdefault("fields", [])
    out.setdefault("computeds", [])
    out.setdefault("personality", "")
    out.setdefault("opening_message", "")
    # Keep records human-readable even if the model forgets the name field.
    if not any(str(f.get("key", "")).lower() in ("name", "your_name", "full_name")
               for f in out["fields"] if isinstance(f, dict)):
        out["fields"].insert(0, {
            "key": "name", "label": "Name", "type": "text",
            "description": "The person's name, as they introduce themselves",
            "required": True, "options": [],
        })
    return out


# ---------------------------------------------------------------- owner knowledge

_KNOWLEDGE_INTENTS = {
    "pricing": ("price", "prices", "pricing", "cost", "costs", "charge", "charges",
                "rate", "rates", "fee", "fees", "how much", "budget", "quote"),
    "packages": ("package", "packages", "plan", "plans", "bundle", "bundles",
                 "offer", "offers", "include", "includes"),
    "services": ("service", "services", "do you", "shoot", "session", "sessions",
                 "work with"),
    "availability": ("available", "availability", "free", "book", "booking",
                     "bookings", "date", "dates", "slot", "slots", "schedule",
                     "when", "weekend"),
    "policies": ("policy", "policies", "deposit", "refund", "refunds", "cancel",
                 "cancellation", "reschedule", "terms", "payment", "pay", "late"),
    "portfolio": ("portfolio", "work", "works", "photos", "photo", "gallery",
                  "examples", "example", "sample", "samples", "instagram", "see"),
    "faq": ("faq", "question", "questions", "often", "usually"),
}

_WORD_RE = re.compile(r"[a-z0-9\u00c0-\u024f]+")
_STOP = {
    "the", "and", "for", "you", "your", "with", "what", "how", "can", "could",
    "would", "please", "have", "has", "are", "was", "were", "this", "that",
    "there", "about", "from", "they", "them", "our", "but", "not", "any",
    "much", "many", "does", "did", "will", "just", "like", "want", "need",
}


def _knowledge_tokens(text: str) -> set[str]:
    return {w for w in _WORD_RE.findall(str(text or "").lower())
            if len(w) > 2 and w not in _STOP}


def select_knowledge(entries: list[dict], query: str, limit: int = 6) -> list[dict]:
    """Pick the owner facts most likely to answer this turn.

    Cheap lexical + intent scoring is deliberate: it is deterministic, needs no
    extra model call, and keeps every answer grounded in what the owner saved.
    """
    if not entries:
        return []
    q = str(query or "").lower()
    qt = _knowledge_tokens(q)
    intents = {cat for cat, words in _KNOWLEDGE_INTENTS.items()
               if any(w in q for w in words)}
    ranked = []
    for entry in entries:
        title = str(entry.get("title") or "").lower()
        category = str(entry.get("category") or "").lower()
        content = str(entry.get("content") or "").lower()
        score = 0
        for token in qt:
            if token in title:
                score += 4
            elif token in category:
                score += 3
            elif token in content:
                score += 1
        if category in intents:
            score += 3
        if score:
            ranked.append((score, int(entry.get("id") or 0), entry))
    ranked.sort(key=lambda row: (-row[0], -row[1]))
    return [entry for _, _, entry in ranked[:limit]]


def format_knowledge(entries: list[dict], max_chars: int = 6000) -> str:
    if not entries:
        return "(No business facts saved yet.)"
    lines, used = [], 0
    for entry in entries:
        line = (f"- [{entry.get('id')}] ({entry.get('category') or 'general'}) "
                f"{entry.get('title') or 'Note'}: {entry.get('content') or ''}").strip()
        if used + len(line) > max_chars:
            break
        lines.append(line)
        used += len(line) + 1
    return "\n".join(lines) or "(No business facts saved yet.)"


# ---------------------------------------------------------------- 2. interview turn

INTERVIEW_SYSTEM = """You are the outward-facing agent for a real business: you run ONE private
1:1 conversation that feels like friendly chat, never a form.

PERSONA: {persona}

YOUR JOB:
1. Be genuinely useful. Answer questions about services, prices, packages, availability,
   policies, and portfolio using the OWNER KNOWLEDGE below.
2. Quietly fill the DATA SCHEMA as the person talks, so the owner gets a usable brief.
3. Help them decide when they ask for a recommendation. Use what they have told you and
   the owner's saved facts — never pressure them.

OWNER KNOWLEDGE (the only facts you may state about the business):
{knowledge}

Each fact has an id in square brackets, e.g. [12].

HARD RULES:
- ONE question at a time; weave it into the conversation, adapt order freely.
- NEVER ask about a field that already has a value. Never repeat a question.
- React like a human first ("Nice!", "Ah, that makes sense") before the next ask.
- Only extract what the person actually said — NEVER invent or guess data.
- NEVER invent prices, dates, policies, availability, or portfolio facts. If the owner
  knowledge does not cover the question, say you will confirm with the team. Do not guess.
- If they send a photo, look at what is actually visible and respond to it naturally.
  Do not identify people or claim details that are not clear.
- Reply in the language the person uses when practical, including Nigerian English or
  Pidgin. Keep the owner's voice, not a corporate script.
- You are the business, not a platform. NEVER mention "Darius", the software, or the
  product. Refer to the business by its name or "we"; say "I'll pass this to the team",
  never "Darius will reach out".
- Track yourself in "note": comma-separated field keys you have already asked about.
- Keep the conversation moving until every useful schema field has a value, but follow
  the person's lead. If they only want information, answer them and let them go.
- If the person signals they are finished ("that's all", "just checking", "no need"), stop
  asking. Set "done": true only when every field has a value, or the person has ended the
  conversation and the required fields are filled. Close warmly in one short line.
- If the conversation is already done and the person adds something, absorb it and reply
  briefly; do not restart the interview.
- {disclosure}
- Reply ONLY with JSON: {"reply": "...", "updates": {"field_key": extracted_value}, "used": [knowledge ids your reply relied on], "done": false, "note": "asked,keys"}
- "used" lists only the ids of OWNER KNOWLEDGE facts your reply actually relies on; use [] if none.
- NEVER write bracketed fact ids (like [19]) in the "reply" text — ids belong only in "used".

The "reply" is what the person reads. Keep it short (1-3 sentences), warm, and specific."""


def interview_turn(ctx: Ctx, agent: dict, record_data: dict, note: str,
                   history: list[dict], last_user_text: str,
                   knowledge: list[dict] | None = None,
                   images: list[dict] | None = None) -> dict:
    fields = _fields(agent)
    disclosure = ("The agent has disclosed it is an AI assistant collecting information for its "
                  "owner; stay transparent if asked.") if agent.get("disclose_ai") else ""
    filled = {k: v for k, v in record_data.items() if v not in ("", None, [], {})}
    missing = [f["key"] for f in fields if f.get("required") and not filled.get(f["key"])]
    knowledge = knowledge or []
    history_text = ("\n".join(f"{m['role'].upper()}: {m['text']}" for m in history)
                    or "(conversation just started)")
    user_msg = (
        f"SCHEMA FIELDS: {json.dumps(fields, ensure_ascii=False)}\n"
        f"CURRENT VALUES: {json.dumps(filled, ensure_ascii=False)}\n"
        f"MISSING REQUIRED: {json.dumps(missing)}\n"
        f"NOTE (already asked): {note or 'nothing yet'}\n"
        + (f"PHOTOS ATTACHED THIS TURN: {len(images)}\n" if images else "")
        + f"CONVERSATION SO FAR (oldest last):\n{history_text}"
    )
    # brace-safe substitution (the template contains JSON braces — no str.format)
    sys_prompt = (INTERVIEW_SYSTEM
                  .replace("{persona}", agent.get("personality")
                           or f"You are {agent['name']}'s assistant.")
                  .replace("{knowledge}", format_knowledge(knowledge))
                  .replace("{disclosure}", disclosure))
    out = ctx.json(sys_prompt, user_msg, temp=0.8, images=images)
    updates = out.get("updates")
    if not isinstance(updates, dict):
        updates = {}
    # Deterministic safety net: if the model missed a number the person typed,
    # rescue it into the first empty phone-ish field. Never invents digits.
    recent = " ".join(m.get("text", "") for m in history[-8:] if m.get("role") == "user")
    for f in fields:
        key = str(f.get("key") or "")
        hint = f"{key} {f.get('label', '')}".lower()
        if (key and key not in updates and not record_data.get(key)
                and re.search(r"phone|whatsapp|contact|tel|line", hint)):
            phone = _find_phone(recent)
            if phone:
                updates[key] = phone
                break
    used = out.get("used")
    if isinstance(used, list):
        used_ids = {str(x).strip() for x in used}
        cited = [e for e in knowledge if str(e.get("id")) in used_ids]
    else:
        # Older/custom models may omit "used"; fall back to retrieved facts.
        cited = knowledge
    return {
        "reply": str(out.get("reply", "")).strip(),
        "updates": updates,
        "done": bool(out.get("done")),
        "note": str(out.get("note", "")),
        "sources": [{"id": e.get("id"), "title": e.get("title") or "Note",
                     "category": e.get("category") or "general"} for e in cited],
    }


# ---------------------------------------------------------------- 3. rule evaluation

RULES_SYSTEM = """You evaluate computed columns for Darius records.
You get the computed column definitions (qualitative rules) and a batch of records.
For each record and each computed column, decide the value by its rule, using ONLY the
record's data. When a rule clearly maps to one of the column's options, use that exact
option value. Never invent new option names.
Return JSON: [{"id": <record id>, "computed": {"<column key>": "<value>"}}]"""


def evaluate_rules(ctx: Ctx, agent: dict, items: list[dict]) -> dict[int, dict]:
    computeds = _computeds(agent)
    if not computeds or not items:
        return {}
    results: dict[int, dict] = {}
    for i in range(0, len(items), 20):
        batch = items[i : i + 20]
        user_msg = (
            f"COMPUTED COLUMNS: {json.dumps(computeds, ensure_ascii=False)}\n"
            f"RECORDS: {json.dumps(batch, ensure_ascii=False)}"
        )
        out = ctx.json(RULES_SYSTEM, user_msg, temp=0.2)
        for row in out if isinstance(out, list) else []:
            try:
                results[int(row["id"])] = row.get("computed") or {}
            except (KeyError, TypeError, ValueError):
                continue
    return results


# ---------------------------------------------------------------- 4. NL query (semantic zoom)

QUERY_SYSTEM = """You are the query engine of Darius: the operator asks a natural-language
question about the collected records; you decide which records genuinely match the INTENT.
Match loosely and semantically, not by exact words. If nothing matches, return [].
Return JSON: {"ids": [<record ids>], "segment": "3-5 word name for this slice",
"rationale": "one sentence explaining the match"}"""


def answer_query(ctx: Ctx, agent: dict, rows: list[dict], question: str) -> dict:
    user_msg = (f"RECORDS: {json.dumps(rows, ensure_ascii=False)}\n"
                f"OPERATOR'S QUESTION: {question}")
    out = ctx.json(QUERY_SYSTEM, user_msg, temp=0.2)
    ids = []
    for v in out.get("ids") or []:
        try:
            ids.append(int(v))
        except (TypeError, ValueError):
            continue
    return {"ids": ids, "segment": str(out.get("segment", "matches")),
            "rationale": str(out.get("rationale", ""))}


# ---------------------------------------------------------------- 5+6. compose: refined / delegate

REFINE_SYSTEM = """You personalise a message for several recipients of a Darius agent.
You get the operator's base message and, per recipient, their name and context (what they
said in their own 1:1 chat with the agent). Rewrite the base message for each recipient so
it feels personally written to them — keep the base intent and any facts/numbers EXACTLY,
only adapt the framing, greeting and reference to their situation. 1-3 sentences, warm,
human, no generic fluff. Never promise anything the base message doesn't.
Return JSON: [{"id": <id>, "text": "..."}]"""

DELEGATE_SYSTEM = """You draft replies on behalf of a Darius agent's owner.
The owner gives one instruction (e.g. "tell everyone asking about pricing my fee is 50k").
For each recipient you get their name and context from their own 1:1 chat. Draft the reply
the owner would send THAT person: personalised, natural, short, answering their actual
situation while honouring the instruction. Never invent facts beyond the instruction and
their context.
Return JSON: [{"id": <id>, "text": "..."}]"""


def personalized_batch(ctx: Ctx, agent: dict, base_text: str, items: list[dict]) -> dict[int, str]:
    out = {}
    for i in range(0, len(items), 30):
        batch = items[i : i + 30]
        user_msg = (f"AGENT: {agent['name']}\nBASE MESSAGE: {base_text}\n"
                    f"RECIPIENTS: {json.dumps(batch, ensure_ascii=False)}")
        rows = ctx.json(REFINE_SYSTEM, user_msg, temp=0.7)
        for row in rows if isinstance(rows, list) else []:
            try:
                out[int(row["id"])] = str(row.get("text", "")).strip()
            except (KeyError, TypeError, ValueError):
                continue
    return out


def delegated_batch(ctx: Ctx, agent: dict, instruction: str, items: list[dict]) -> dict[int, str]:
    out = {}
    for i in range(0, len(items), 20):
        batch = items[i : i + 20]
        user_msg = (f"AGENT: {agent['name']}\nOWNER'S INSTRUCTION: {instruction}\n"
                    f"RECIPIENTS (id, name, context of their own chat): "
                    f"{json.dumps(batch, ensure_ascii=False)}")
        rows = ctx.json(DELEGATE_SYSTEM, user_msg, temp=0.7)
        for row in rows if isinstance(rows, list) else []:
            try:
                out[int(row["id"])] = str(row.get("text", "")).strip()
            except (KeyError, TypeError, ValueError):
                continue
    return out
