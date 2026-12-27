import React, { useEffect, useRef, useState } from "react";
import { ChefHat, Mic, Minus, RotateCcw, Send, Volume2, VolumeX } from "lucide-react";
import { api, sse } from "./api.js";

const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
const GREETING = { from: "bot", text: "Hi! 👋 I'm Twiggy Genie. Try “something spicy under ₹300 in 30 minutes, no peanuts”." };

const rich = text => text.split(/(\*\*[^*]+\*\*)/).map((part, i) =>
  part.startsWith("**") ? <b key={i}>{part.slice(2, -2)}</b> : part);

function Trace({ step }) {
  return <details className={"trace" + (step.ok === false ? " failed" : "")}>
    <summary>{step.ok === undefined ? "⏳" : step.ok ? "✓" : "✕"} {step.name}</summary>
    <pre>{JSON.stringify(step.args, null, 1)}{step.result !== undefined && "\n→ " + JSON.stringify(step.result, null, 1)}</pre>
  </details>;
}

export default function Chat({ cart, onCart, onOrder, onClose, orderUpdate }) {
  const [messages, setMessages] = useState([GREETING]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [voice, setVoice] = useState(false);
  const end = useRef(null);

  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [messages]);
  useEffect(() => {
    if (orderUpdate) setMessages(m => [...m, { from: "bot", text: `🛵 Order ${orderUpdate.order_id}: ${orderUpdate.status.replaceAll("_", " ")}` }]);
  }, [orderUpdate?.status, orderUpdate?.order_id]);

  const send = async (text = input) => {
    if (!text.trim() || busy) return;
    setInput(""); setBusy(true);
    setMessages(m => [...m, { from: "user", text }]);
    let spoken = "";
    // Append streamed text to the last bot bubble, or start a new one.
    const append = chunk => setMessages(m => {
      const last = m.at(-1);
      return last?.streaming
        ? [...m.slice(0, -1), { ...last, text: last.text + chunk }]
        : [...m, { from: "bot", text: chunk, streaming: true }];
    });
    const close = list => list.map(x => (x.streaming ? { ...x, streaming: false } : x));
    try {
      await sse("/api/chat", {
        body: { message: text },
        onEvent: e => {
          if (e.type === "token") { spoken += e.text; append(e.text); }
          if (e.type === "tool_call") setMessages(m => [...close(m), { trace: { name: e.name, args: e.args } }]);
          if (e.type === "tool_result") setMessages(m => {
            const i = m.findLastIndex(x => x.trace?.name === e.name && x.trace.ok === undefined);
            return m.map((x, j) => (j === i ? { trace: { ...x.trace, ok: e.ok, result: e.result } } : x));
          });
          if (e.type === "preview") { spoken += " " + e.text; setMessages(m => [...close(m), { from: "bot", text: e.text, confirm: true }]); }
          if (e.type === "cart") onCart(e.cart);
          if (e.type === "order") onOrder(e.order);
          if (e.type === "error") setMessages(m => [...close(m), { from: "bot", text: "⚠️ " + e.message }]);
        },
      });
    } catch (err) {
      setMessages(m => [...m, { from: "bot", text: "⚠️ " + err.message }]);
    } finally {
      setMessages(close); setBusy(false);
      if (voice && spoken && window.speechSynthesis) {
        speechSynthesis.cancel();
        speechSynthesis.speak(new SpeechSynthesisUtterance(spoken.replace(/[*•"]/g, "")));
      }
    }
  };

  const listen = () => {
    const recognition = new Speech();
    recognition.lang = "en-IN";
    recognition.onresult = e => { setVoice(true); send(e.results[0][0].transcript); };
    recognition.onend = () => setListening(false);
    setListening(true); recognition.start();
  };
  const reset = async () => { await api.del("/api/chat").catch(() => {}); setMessages([GREETING]); onCart(await api.get("/api/cart")); };
  const last = messages.at(-1);

  return <aside className="chat-widget">
    <div className="chat-head">
      <div className="bot-avatar"><ChefHat size={20} /></div>
      <div><b>Twiggy Genie</b><small><i></i> {busy ? "Working…" : "Online"}</small></div>
      <button onClick={() => setVoice(!voice)} aria-label="Read replies aloud">{voice ? <Volume2 size={17} /> : <VolumeX size={17} />}</button>
      <button className="next" onClick={reset} disabled={busy} aria-label="New chat"><RotateCcw size={16} /></button>
      <button className="next" onClick={onClose} aria-label="Minimise"><Minus size={19} /></button>
    </div>
    <div className="chat-messages">
      {messages.map((m, i) => m.trace
        ? <Trace key={i} step={m.trace} />
        : <div className={"message " + m.from} key={i}><p>{rich(m.text)}</p></div>)}
      {last?.confirm && !busy && <div className="suggestions">
        <button onClick={() => send("yes")}>✅ yes</button><button onClick={() => send("make it two")}>2️⃣ Make it two</button>
      </div>}
      {messages.length === 1 && <div className="suggestions">
        {["Something spicy under ₹300 in 30 minutes, no peanuts, I'm vegetarian", "My usual please", "Kuch teekha khana hai"].map(s =>
          <button key={s} onClick={() => send(s)}>{s}</button>)}
      </div>}
      <div ref={end} />
    </div>
    {cart?.items.length > 0 && <div className="chat-cart">
      <b>🛒 {cart.restaurant_name}</b>
      {cart.items.map(i => <span key={i.dish_id}>{i.quantity} × {i.name} <em>₹{i.line_total}</em></span>)}
      <span><strong>Total</strong><em>₹{cart.total} of ₹{cart.budget}</em></span>
    </div>}
    <form className="chat-input" onSubmit={e => { e.preventDefault(); send(); }}>
      <input value={input} onChange={e => setInput(e.target.value)} placeholder="Ask Twiggy anything..." maxLength={1000} />
      {Speech && <button type="button" onClick={listen} disabled={busy || listening} aria-label="Speak">{listening ? "…" : <Mic size={16} />}</button>}
      <button disabled={busy} aria-label="Send"><Send size={16} /></button>
    </form>
  </aside>;
}
