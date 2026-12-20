"""Run the Lagos DM extraction set against the live interviewer prompt.

Usage (from the repo root):
    .\\.venv\\Scripts\\python.exe tests\\eval_lagos_dms.py
    .\\.venv\\Scripts\\python.exe tests\\eval_lagos_dms.py --only photo-family-pidgin
    .\\.venv\\Scripts\\python.exe tests\\eval_lagos_dms.py --limit 3 --verbose
    .\\.venv\\Scripts\\python.exe tests\\eval_lagos_dms.py --insecure

--insecure is a local-only escape hatch for machines whose clock is behind the
provider certificate's start date. It skips TLS verification for the benchmark
process only; the application keeps normal verification.

The script calls the provider directly through ai.interview_turn, so it does not
create conversations or pollute the database. Hard checks: name, budget, phone,
guest count, and face count. Dates are reported as warnings because relative
phrases ("this weekend", "next month") can legitimately resolve differently.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ai  # noqa: E402

DATA = Path(__file__).with_name("lagos_dm_set.json")


def norm_phone(value) -> str:
    return re.sub(r"\D", "", str(value or ""))


def phone_matches(expected: str, got) -> bool:
    e, g = norm_phone(expected), norm_phone(got)
    if not e or not g:
        return False
    return g == e or (len(e) >= 10 and g[-10:] == e[-10:])


def norm_money(value) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value or "").lower().replace(",", "").replace("₦", "")
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*(k|m|thousand|million)?", s)
    if not m:
        return None
    num = float(m.group(1))
    if m.group(2) in ("k", "thousand"):
        num *= 1_000
    elif m.group(2) in ("m", "million"):
        num *= 1_000_000
    return num


def date_matches(needles, got) -> bool:
    text = str(got or "").lower()
    return any(str(n).lower() in text for n in needles or [])


def run_case(ctx, verticals, case, verbose=False):
    vertical = verticals[case["vertical"]]
    agent = {
        "name": vertical["name"],
        "personality": vertical.get("personality", ""),
        "disclose_ai": 1,
        "schema_json": json.dumps({"fields": vertical["fields"]}, ensure_ascii=False),
        "logic_json": json.dumps({"computed": []}, ensure_ascii=False),
    }
    fields = {f["key"]: f for f in vertical["fields"]}
    data, note, history = {}, "", []
    replies = []

    for message in case["messages"]:
        history.append({"role": "user", "text": message})
        turn = ai.interview_turn(ctx, agent, data, note, history[-30:], message)
        note = turn.get("note") or note
        for key, raw in (turn.get("updates") or {}).items():
            field = fields.get(key)
            if field:
                data[key] = ai.coerce_value(raw, field)
            else:
                data[key] = raw
        history.append({"role": "agent", "text": turn.get("reply", "")})
        replies.append(turn.get("reply", ""))

    expect = case.get("expect", {})
    checks = {}

    if "name" in expect:
        checks["name"] = str(expect["name"]).lower() in str(data.get("name", "")).lower()
    if "budget" in expect:
        checks["budget"] = norm_money(data.get("budget")) == float(expect["budget"])
    if "phone" in expect:
        checks["phone"] = phone_matches(expect["phone"], data.get("whatsapp"))
    if "guests" in expect:
        checks["guests"] = norm_money(data.get("guest_count")) == float(expect["guests"])
    if "faces" in expect:
        checks["faces"] = norm_money(data.get("faces")) == float(expect["faces"])
    if "date_contains" in expect:
        checks["date"] = date_matches(expect["date_contains"], data.get("event_date")
                                      or data.get("shoot_date") or data.get("booking_date"))

    hard = [k for k in checks if k != "date"]
    passed = all(checks[k] for k in hard)
    if verbose:
        print(f"\n  replies: {replies}")
        print(f"  extracted: {json.dumps(data, ensure_ascii=False)}")
    return passed, checks, data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--only", default="")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--insecure", action="store_true",
                        help="local clock-skew workaround; skips TLS verification for this run")
    args = parser.parse_args()

    if args.insecure:
        import httpx
        original_post = httpx.post

        def post_without_verify(*a, **kw):
            kw.setdefault("verify", False)
            return original_post(*a, **kw)

        httpx.post = post_without_verify
        print("WARNING: TLS verification disabled for this benchmark run only.")

    payload = json.loads(DATA.read_text(encoding="utf-8"))
    cases = payload["cases"]
    if args.only:
        cases = [c for c in cases if c["id"] == args.only]
    if args.limit:
        cases = cases[: args.limit]
    if not cases:
        print("No cases matched.")
        return 2

    try:
        ctx = ai.Ctx({"gemini_key": "", "model": ""})
    except ai.AIUnavailable as e:
        print(f"AI unavailable: {e}")
        return 2

    print(f"Lagos DM set — {len(cases)} conversations, "
          f"{sum(len(c['messages']) for c in cases)} messages — "
          f"{ctx.provider}/{ctx.model}")

    totals = {"name": 0, "budget": 0, "phone": 0, "guests": 0, "faces": 0, "date": 0}
    seen = {k: 0 for k in totals}
    failed = 0

    for case in cases:
        passed = checks = None
        for attempt in range(4):
            try:
                passed, checks, _ = run_case(ctx, payload["verticals"], case, args.verbose)
                break
            except ai.AIUnavailable as e:
                text = str(e).lower()
                transient = any(tok in text for tok in
                                ("429", "503", "rate limit", "busy", "timeout", "unreachable"))
                if transient and attempt < 3:
                    wait = 20 * (attempt + 1)
                    print(f"  retry {case['id']} in {wait}s ({e})", flush=True)
                    time.sleep(wait)
                    continue
                print(f"FAIL {case['id']}: {e}", flush=True)
                return 2
        for key, ok in checks.items():
            seen[key] += 1
            totals[key] += 1 if ok else 0
        failed += 0 if passed else 1
        status = "PASS" if passed else "FAIL"
        marks = " ".join(f"{k}={'ok' if v else 'x'}" for k, v in checks.items())
        print(f"{status} {case['id']:<32} {marks}", flush=True)

    print("\nExtraction accuracy")
    for key in totals:
        if seen[key]:
            print(f"  {key:<7} {totals[key]}/{seen[key]}")
    print(f"\n{len(cases) - failed}/{len(cases)} conversations passed hard checks")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
