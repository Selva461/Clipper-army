"""Optional AI judge. The pipeline never needs it: with no AI it runs on signals (chat, loudness, viewer
clips, fingerprints, lip-sync, the reaction cascade). With AI it also writes sharper hooks and judges windows.

Free options first, picked from whatever .env has (or CLIPPER_AI=gemini|groq|openrouter|ollama|anthropic|off):
  GEMINI_API_KEY      free key from Google AI Studio, tried first (free-tier prompts may be used by Google)
  GROQ_API_KEY        free key from console.groq.com, the backup when Gemini is busy
  OPENROUTER_API_KEY  free key from openrouter.ai, only ":free" models are used
  Ollama              runs on your own laptop (ollama.com), no key, no limits, slower
  ANTHROPIC_API_KEY   paid, optional
Model names change every few months, so each provider's live model list is read and the best match picked;
set GEMINI_MODEL / GROQ_MODEL / OPENROUTER_MODEL / OLLAMA_MODEL / CLIPPER_MODEL to pin one.
If a provider fails (rate limit, outage), the next configured one is tried.
Same question within 7 days = the saved answer (data/ai_cache), and every call's tokens are counted per
day in data/ai_usage.json; Groq is skipped for the rest of the day near its free 200K tokens/day (30 Nov).
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import threading
import time
from pathlib import Path

from .common import DATA_DIR, ClipperError, env, http_json

API = "https://api.anthropic.com/v1/messages"
DEFAULT_MODEL = "claude-sonnet-5-5"
GEMINI = "https://generativelanguage.googleapis.com/v1beta"
OPENAI_LIKE = {"groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "GROQ_MODEL"),
               "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "OPENROUTER_MODEL")}
ORDER = ["gemini", "groq", "openrouter", "ollama", "anthropic"]  # Gemini Flash first (stronger writer, sees images), Groq backup (Avles 30 Nov)
_LOCK = threading.Lock()
_MODELS: dict[str, str | None] = {}
_OLLAMA_UP: list[bool] = []
LAST: dict = {}  # the last _call's provider, model, finish reason and token use, for callers' logs
CACHE_DIR = DATA_DIR / "ai_cache"
USAGE = DATA_DIR / "ai_usage.json"
CACHE_DAYS = 7
DAILY_TOKENS = {"groq": 190_000}  # Groq free plan: 200K tokens/day (official limits page, 30 Nov); 10K kept spare
_USE_LOCK = threading.Lock()
_COOL: dict[str, float] = {}  # provider -> time it may be asked again (after HTTP 429)
COOL_S = 1800


def _ollama_url() -> str:
    return env("OLLAMA_HOST", "http://localhost:11434").rstrip("/")


def _ollama_up() -> bool:
    if not _OLLAMA_UP:
        try:
            _OLLAMA_UP.append(bool(http_json("GET", _ollama_url() + "/api/tags", timeout=1.5, retries=0).get("models")))
        except ClipperError:
            _OLLAMA_UP.append(False)
    return _OLLAMA_UP[0]


def providers() -> list[str]:
    """Configured providers, in the order they're tried."""
    force = env("CLIPPER_AI").lower()
    if force in ("off", "none", "0"):
        return []
    have = {"gemini": bool(env("GEMINI_API_KEY")), "groq": bool(env("GROQ_API_KEY")),
            "openrouter": bool(env("OPENROUTER_API_KEY")), "anthropic": bool(env("ANTHROPIC_API_KEY"))}
    found = [p for p in ORDER if have.get(p) or (p == "ollama" and _ollama_up())]
    return [force] + [p for p in found if p != force] if force in ORDER else found


def available() -> bool:
    return bool(providers())


def describe() -> str:
    ps = providers()
    return " -> ".join(ps) if ps else "off (signals only)"


# ------------------------------------------------------------------ picking a model from the live list
def _ver(name: str) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)", name)
    return float(m.group(1)) if m else 0.0


def pick_gemini(models: list[dict]) -> str | None:
    """Newest stable Flash that can generate text (Flash = the free-tier workhorse)."""
    bad = ("image", "tts", "live", "audio", "embedding", "vision", "thinking", "robotics", "computer")
    ok = [m["name"].split("/")[-1] for m in models if "generateContent" in m.get("supportedGenerationMethods", [])
          and "flash" in m["name"] and not any(b in m["name"] for b in bad)]
    for stable in (True, False):
        pool = [n for n in ok if stable is not any(t in n for t in ("preview", "exp"))]
        if pool:
            return max(pool, key=lambda n: (_ver(n), "lite" not in n, -len(n)))
    return None


def pick_chat(ids: list[str], free_only: bool = False) -> str | None:
    """A big general chat model from an OpenAI-style model list."""
    bad = ("whisper", "guard", "tts", "orpheus", "compound", "embed", "distil", "playai", "allam", "safeguard")
    pool = [i for i in ids if not any(b in i.lower() for b in bad) and (not free_only or i.endswith(":free"))]
    prefs = ("gpt-oss-120b", "llama-4-maverick", "deepseek", "qwen", "kimi", "llama-4", "gemma", "llama", "mistral")
    for p in prefs:
        hit = sorted((i for i in pool if p in i.lower()), key=lambda i: (-_ver(i.split("/")[-1]), len(i)))
        if hit:
            return hit[0]
    return pool[0] if pool else None


def _model(p: str) -> str | None:
    pinned = {"gemini": "GEMINI_MODEL", "ollama": "OLLAMA_MODEL", "anthropic": "CLIPPER_MODEL",
              **{k: v[2] for k, v in OPENAI_LIKE.items()}}[p]
    if env(pinned):
        return env(pinned)
    if p == "anthropic":
        return DEFAULT_MODEL
    with _LOCK:
        if p not in _MODELS:
            if p == "gemini":
                data = http_json("GET", GEMINI + "/models", params={"pageSize": 200},
                                 headers={"x-goog-api-key": env("GEMINI_API_KEY")}, timeout=30)
                _MODELS[p] = pick_gemini(data.get("models", []))
            elif p == "ollama":
                ms = http_json("GET", _ollama_url() + "/api/tags", timeout=5).get("models", [])
                _MODELS[p] = max(ms, key=lambda m: m.get("size", 0))["name"] if ms else None
            else:
                base, key, _ = OPENAI_LIKE[p]
                data = http_json("GET", base + "/models", headers={"Authorization": f"Bearer {env(key)}"}, timeout=30)
                _MODELS[p] = pick_chat([m["id"] for m in data.get("data", [])], free_only=p == "openrouter")
        return _MODELS[p]


# ------------------------------------------------------------------------------------------ calling
def image_block(path: str | Path) -> dict:
    data = base64.b64encode(Path(path).read_bytes()).decode()
    media = "image/png" if str(path).lower().endswith(".png") else "image/jpeg"
    return {"type": "image", "source": {"type": "base64", "media_type": media, "data": data}}


def _strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def _call(p: str, system: str, blocks: list[dict], max_tokens: int, model: str | None,
          thinking: str | None = None, retries: int | None = None) -> str:
    """thinking: Gemini thinkingLevel ("low", ...). Gemini 3.x Flash thinks at "medium" by default and its thinking
    counts toward maxOutputTokens, so a long reply can stop after a few hundred characters (v2, 17 Dec).
    retries: HTTP retries on 429/5xx; 0 for callers that track rate limits themselves (each retry spends quota)."""
    LAST.clear()
    text = "\n\n".join(b["text"] for b in blocks if b.get("type") == "text")
    images = [b["source"] for b in blocks if b.get("type") == "image"]
    if p == "anthropic":
        body = {"model": model or DEFAULT_MODEL, "max_tokens": max_tokens, "system": system,
                "messages": [{"role": "user", "content": blocks}]}
        data = http_json("POST", API, headers={"x-api-key": env("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01",
                                               "content-type": "application/json"}, json_body=body, timeout=300)
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    model = _model(p)
    if not model:
        raise ClipperError(f"{p}: no usable model found in its model list")
    if p == "gemini":
        parts = [{"text": text}] + [{"inline_data": {"mime_type": s["media_type"], "data": s["data"]}} for s in images]
        body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.4}}
        if thinking:
            body["generationConfig"]["thinkingConfig"] = {"thinkingLevel": thinking}
        data = http_json("POST", f"{GEMINI}/models/{model}:generateContent", json_body=body, timeout=300,
                         retries=1 if retries is None else retries, headers={"x-goog-api-key": env("GEMINI_API_KEY"), "content-type": "application/json"})
        cand = (data.get("candidates") or [{}])[0]
        use = data.get("usageMetadata", {})
        LAST.update(provider=p, model=model, finish=cand.get("finishReason"), out_tokens=use.get("candidatesTokenCount"),
                    thought_tokens=use.get("thoughtsTokenCount"))
        return "".join(x.get("text", "") for x in cand.get("content", {}).get("parts", []) if not x.get("thought"))
    if p == "ollama":  # images only reach vision models, so text only here
        body = {"model": model, "stream": False, "options": {"num_predict": max_tokens, "temperature": 0.4},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}]}
        return _strip_think(http_json("POST", _ollama_url() + "/api/chat", json_body=body, timeout=900)
                            .get("message", {}).get("content", ""))
    base, key, _ = OPENAI_LIKE[p]  # free open models are text-only, so images are left out
    body = {"model": model, "max_tokens": max_tokens, "temperature": 0.4,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}]}
    m = model.lower()
    if p == "groq" and "gpt-oss" in m:  # reasoning model: without this its thinking eats the token budget
        body["reasoning_effort"] = "low"  # (empty reply / JSON cut off mid-way, seen 28 Nov)
    elif p == "groq" and ("qwen3" in m or "deepseek-r1" in m):
        body["reasoning_format"] = "hidden"
    data = http_json("POST", base + "/chat/completions", json_body=body, timeout=300,
                     **({} if retries is None else {"retries": retries}), headers={"Authorization": f"Bearer {env(key)}", "content-type": "application/json"})
    choice = (data.get("choices") or [{}])[0]
    LAST.update(provider=p, model=model, finish=choice.get("finish_reason"),
                out_tokens=data.get("usage", {}).get("completion_tokens"))
    return _strip_think((choice.get("message") or {}).get("content") or "")


def _tokens(*texts: str) -> int:
    return sum(len(t or "") for t in texts) // 4 + 1  # rough: ~4 characters per token


def used_today(p: str | None = None) -> int | dict:
    """Tokens counted today (local date), for one provider or all."""
    try:
        day = json.loads(USAGE.read_text(encoding="utf-8")).get(time.strftime("%Y-%m-%d"), {})
    except (OSError, ValueError):
        day = {}
    return int(day.get(p, 0)) if p else day


def _count(p: str, n: int) -> None:
    with _USE_LOCK:
        try:
            log = json.loads(USAGE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            log = {}
        today = time.strftime("%Y-%m-%d")
        log = {d: v for d, v in log.items() if d >= time.strftime("%Y-%m-%d", time.localtime(time.time() - 30 * 86400))}
        log.setdefault(today, {})[p] = int(log.get(today, {}).get(p, 0)) + n
        USAGE.parent.mkdir(parents=True, exist_ok=True)
        USAGE.write_text(json.dumps(log, indent=1), encoding="utf-8")


def _cache_file(system: str, blocks: list[dict], max_tokens: int) -> Path | None:
    if any(b.get("type") != "text" for b in blocks):
        return None  # images: not cached
    key = json.dumps([system, [b["text"] for b in blocks], max_tokens], ensure_ascii=False)
    return CACHE_DIR / (hashlib.sha256(key.encode("utf-8")).hexdigest()[:32] + ".txt")


def ask(system: str, content: str | list, *, max_tokens: int = 4000, model: str | None = None) -> str:
    blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content
    ps = providers()
    if not ps:
        raise ClipperError("No AI configured (optional). Free: GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY "
                           "or Ollama on this laptop.")
    cf = _cache_file(system, blocks, max_tokens)
    try:
        if cf and time.time() - cf.stat().st_mtime < CACHE_DAYS * 86400:
            return cf.read_text(encoding="utf-8")
    except OSError:
        pass
    sent = _tokens(system, *(b.get("text", "") for b in blocks))
    errors = []
    for p in ps:
        if _COOL.get(p, 0) > time.time():
            errors.append(f"{p}: rate-limited earlier, resting")
            continue
        if p in DAILY_TOKENS and used_today(p) + sent + max_tokens > DAILY_TOKENS[p]:
            errors.append(f"{p}: daily free tokens nearly used ({used_today(p):,})")
            continue
        try:
            out = _call(p, system, blocks, max_tokens, model if p == "anthropic" else None)
            _count(p, sent + _tokens(out))
            if out.strip():
                if cf:
                    try:
                        cf.parent.mkdir(parents=True, exist_ok=True)
                        cf.write_text(out, encoding="utf-8")
                    except OSError:
                        pass
                return out
            errors.append(f"{p}: empty reply")
        except ClipperError as e:
            errors.append(f"{p}: {str(e)[:160]}")
            if "429" in str(e):  # 1 Dec: Gemini answered 429 to every call; rest it instead of asking again each time
                _COOL[p] = time.time() + COOL_S
    raise ClipperError("All AI providers failed: " + " | ".join(errors))


def parse_json(text: str):
    """First JSON object/array in a model reply (tolerates ```json fences and chatter)."""
    m = re.search(r"```(?:json)?\s*(.+?)```", text, re.S)
    if m:
        text = m.group(1)
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        raise ClipperError(f"No JSON in model reply: {text[:200]}")
    start = min(starts)
    for end in range(len(text), start, -1):
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            continue
    raise ClipperError(f"Couldn't parse JSON from model reply: {text[:200]}")
