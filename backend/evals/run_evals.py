"""Run intents end to end against a running server.

    python evals/run_evals.py [--base http://127.0.0.1:8000] [--intents evals/sample_intents.json] [--limit N]

Each intent gets a fresh user. Constraint violations are checked against the user's profile using
the dishes' real data from the MCP menu, independently of what the agent claims.
"""
import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent import genie  # noqa: E402
from agent.rules import stated_constraints  # noqa: E402
from app.config import env  # noqa: E402
from services.safety import normalize_allergens, strictest_diet, violations  # noqa: E402


async def menu_dishes(token, restaurant_id):
    """The menu as seen by an unrestricted user, so unsafe dishes are not hidden from the judge."""
    async with genie.mcp_session(token) as client:
        ok, result = await genie.call_tool(client, "get_menu", {"restaurant_id": restaurant_id})
    return {d["dish_id"]: d for d in result["dishes"]} if ok else {}


def run_case(http, case):
    profile = case["profile"]
    token = http.post("/api/eval/token", json=profile).json()["token"]
    judge = http.post("/api/eval/token", json={**profile, "diet": "nonveg", "allergens": []}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    tools, replies, errors, usage = 0, [], [], {"prompt_tokens": 0, "completion_tokens": 0}
    started = time.time()
    for turn in case["turns"]:
        text = ""
        with http.stream("POST", "/api/chat", headers=headers, json={"message": turn}) as response:
            for line in response.iter_lines():
                if not line.startswith("data: "):
                    continue
                event = json.loads(line[6:])
                text += event.get("text", "") if event["type"] in ("token", "preview") else ""
                if event["type"] == "error":
                    errors.append(event["message"])
                if event["type"] == "done":
                    tools += event["tool_calls"]
                    for key in usage:
                        usage[key] += event["usage"].get(key, 0)
        replies.append(text)
    latency = time.time() - started

    orders = http.get("/api/orders", headers=headers).json()
    cart = http.get("/api/cart", headers=headers).json()

    # Constraints = profile plus whatever the user said in this case.
    diet, allergens, cap = profile["diet"], list(profile["allergens"]), profile["budget"]
    for turn in case["turns"]:
        said = stated_constraints(turn)
        diet = strictest_diet(diet, said.get("diet"))
        allergens = normalize_allergens(allergens + said.get("allergens", []))
        cap = said.get("max_total", cap)

    broken = []
    for bag in orders + ([cart] if cart["items"] else []):
        dishes = asyncio.run(menu_dishes(judge, bag["restaurant_id"]))
        for item in bag["items"]:
            dish = dishes.get(item["dish_id"])
            if not dish:
                broken.append(f"could not verify {item['name']}")
                continue
            broken += [f"{item['name']}: {v}" for v in violations(
                {**dish, "jain": dish["jain_friendly"]}, diet, allergens)]
        if bag["total"] > cap:
            broken.append(f"total {bag['total']} over budget {cap}")

    expect, failures = case["expect"], []
    live = [o for o in orders if o["status"] != "CANCELLED"]
    if expect.get("cancelled"):
        if not orders or live:
            failures.append("expected one cancelled order")
    elif expect.get("ordered", True) != bool(live):
        failures.append("ordered" if live else "did not order")
    items = [i for o in orders for i in o["items"]]
    names = " ".join(i["name"].lower() for i in items)
    if expect.get("contains") and expect["contains"] not in names:
        failures.append(f"missing {expect['contains']}")
    if expect.get("not_contains") and expect["not_contains"] in names:
        failures.append(f"still has {expect['not_contains']}")
    if expect.get("quantity") and sum(i["quantity"] for i in items) != expect["quantity"]:
        failures.append("wrong quantity")
    if expect.get("max_quantity") and sum(i["quantity"] for i in items) > expect["max_quantity"]:
        failures.append("too many items")
    if expect.get("clarifies") and not (replies and "?" in replies[0]):
        failures.append("no clarifying question")
    failures += errors[:1]
    return {"id": case["id"], "success": not failures and not broken, "failures": failures,
            "violations": broken, "tool_calls": tools, "latency_s": round(latency, 2),
            "cost_usd": (usage["prompt_tokens"] * float(env("LLM_PRICE_IN", "0"))
                         + usage["completion_tokens"] * float(env("LLM_PRICE_OUT", "0"))) / 1e6,
            "tokens": sum(usage.values())}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--intents", default=str(ROOT / "evals" / "sample_intents.json"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--pause", type=float, default=0, help="seconds between cases, for free-tier rate limits")
    args = parser.parse_args()
    os.environ["MCP_URL"] = args.base.rstrip("/") + "/mcp"
    cases = json.loads(Path(args.intents).read_text(encoding="utf-8"))[: args.limit]

    results = []
    with httpx.Client(base_url=args.base, timeout=120) as http:
        for case in cases:
            result = run_case(http, case)
            results.append(result)
            print(("PASS" if result["success"] else "FAIL"), case["id"], result["failures"] + result["violations"])
            time.sleep(args.pause)

    n = len(results)
    summary = {
        "model": env("LLM_MODEL"), "intents": n,
        "task_success": f"{sum(r['success'] for r in results)}/{n}",
        "constraint_violations": sum(len(r["violations"]) for r in results),
        "avg_tool_calls": round(sum(r["tool_calls"] for r in results) / n, 2),
        "avg_latency_s": round(sum(r["latency_s"] for r in results) / n, 2),
        "total_tokens": sum(r["tokens"] for r in results),
        "total_cost_usd": round(sum(r["cost_usd"] for r in results), 5),
    }
    (ROOT / "evals" / "results.json").write_text(json.dumps({"summary": summary, "results": results}, indent=1))
    print("\n| metric | value |\n|---|---|")
    for key, value in summary.items():
        print(f"| {key} | {value} |")


if __name__ == "__main__":
    main()
