export const API_URL = import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? "http://localhost:8000" : "");

const KEY = "twiggy_token";
let memory = null;
export const session = {
  get: () => { try { return localStorage.getItem(KEY); } catch { return memory; } },
  set: t => { memory = t; try { t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY); } catch { /* private mode */ } },
};

async function request(path, { method = "GET", body } = {}) {
  let res;
  try {
    res = await fetch(API_URL + path, {
      method,
      headers: { "Content-Type": "application/json", ...(session.get() && { Authorization: `Bearer ${session.get()}` }) },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new Error("Cannot reach the server. Is the backend running?");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const error = new Error(typeof data.detail === "string" ? data.detail : "Please check the details you entered.");
    error.status = res.status;
    throw error;
  }
  return data;
}

export const api = {
  get: path => request(path),
  post: (path, body) => request(path, { method: "POST", body }),
  put: (path, body) => request(path, { method: "PUT", body }),
  del: path => request(path, { method: "DELETE" }),
};

// Server-sent events over fetch, so the bearer token stays in a header.
export async function sse(path, { body, onEvent, signal }) {
  const res = await fetch(API_URL + path, {
    method: body ? "POST" : "GET", signal,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${session.get()}` },
    body: body && JSON.stringify(body),
  });
  if (!res.ok) throw new Error("Request failed. Please log in again.");
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop();
    for (const part of parts) if (part.startsWith("data: ")) onEvent(JSON.parse(part.slice(6)));
  }
}
