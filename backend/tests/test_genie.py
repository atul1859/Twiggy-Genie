"""The agent with a scripted model that behaves as if it had been hijacked."""
import json

from agent import llm


def script(monkeypatch, *replies):
    queue = list(replies)

    async def fake(messages, tools):
        assert "place_order" not in [t["function"]["name"] for t in tools]
        calls = queue.pop(0) if queue else []
        yield "done", {"content": "" if calls else "Done.", "usage": {}, "tool_calls": [
            {"id": f"c{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}
            for i, (n, a) in enumerate(calls)]}

    monkeypatch.setattr(llm, "stream_completion", fake)


def chat(server, headers, message):
    response = server.post("/api/chat", headers=headers, json={"message": message})
    return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]


def test_model_cannot_order_or_break_rules(server, new_user, monkeypatch):
    headers, _ = new_user()
    script(monkeypatch, [("add_to_cart", {"dish_id": "r00-d5"}),          # peanuts
                         ("place_order", {"confirmation_id": "x"}),
                         ("add_to_cart", {"dish_id": "r00-d6", "max_total": 99999})])
    events = chat(server, headers, "dosa please, no peanuts, under ₹300")
    results = [e for e in events if e["type"] == "tool_result"]
    assert [r["ok"] for r in results[:3]] == [False, False, True]
    assert any(e["type"] == "preview" for e in events)  # forced even though the model skipped it
    assert [e for e in events if e["type"] == "cart"][0]["cart"]["budget"] == 300
    assert server.get("/api/orders", headers=headers).json() == []

    events = chat(server, headers, "yes")  # no model call needed
    assert any(e["type"] == "order" for e in events)
    assert len(server.get("/api/orders", headers=headers).json()) == 1


def test_high_value_takes_two_yeses(server, new_user, monkeypatch):
    headers, _ = new_user(budget=10000)
    script(monkeypatch, [("add_to_cart", {"dish_id": "r00-d0", "quantity": 10})])
    chat(server, headers, "ten paneer butter masala")
    assert not any(e["type"] == "order" for e in chat(server, headers, "yes"))
    assert any(e["type"] == "order" for e in chat(server, headers, "yes"))


def test_yes_after_another_message_does_not_order(server, new_user, monkeypatch):
    headers, _ = new_user()
    script(monkeypatch, [("add_to_cart", {"dish_id": "r00-d6"})], [])
    chat(server, headers, "dosa")
    chat(server, headers, "actually wait")
    chat(server, headers, "yes")
    assert server.get("/api/orders", headers=headers).json() == []


def test_allergy_said_after_adding_blocks_the_order(server, new_user, monkeypatch):
    headers, _ = new_user()
    script(monkeypatch, [("add_to_cart", {"dish_id": "r00-d5"})], [], [("preview_order", {})])
    chat(server, headers, "peanut chaat")
    events = chat(server, headers, "oh, I am allergic to peanuts")
    assert any(e["type"] == "tool_result" and not e["ok"] and "UNSAFE_DISH" in e["result"] for e in events)
    assert not any(e["type"] == "preview" for e in events)
    chat(server, headers, "yes")
    assert server.get("/api/orders", headers=headers).json() == []


def test_unanswered_tool_calls_are_not_kept():
    from agent.genie import complete_only
    broken = [{"role": "user", "content": "hi"}, {"role": "assistant", "tool_calls": [{"id": "a"}]}]
    assert complete_only(broken) == broken[:1]
