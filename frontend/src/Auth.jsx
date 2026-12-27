import React, { useState } from "react";
import { api } from "./api.js";
import ProfileFields, { emptyProfile, toProfile } from "./ProfileFields.jsx";

export default function Auth({ onSuccess }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "", ...emptyProfile });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const signup = mode === "signup";
  const update = key => e => setForm({ ...form, [key]: e.target.value });

  const submit = async e => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      const body = { email: form.email.trim(), password: form.password };
      onSuccess(await api.post(`/auth/${signup ? "register" : "login"}`,
        signup ? { ...body, name: form.name.trim(), ...toProfile(form) } : body));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="page-panel auth-panel">
      <h2>{signup ? "Create your " : "Welcome "}<span>{signup ? "account" : "back"}</span></h2>
      <form className="checkout auth-card" onSubmit={submit}>
        {signup && <input required minLength={2} maxLength={80} placeholder="Full name" autoComplete="name" value={form.name} onChange={update("name")} />}
        <input required type="email" placeholder="Email" autoComplete="email" value={form.email} onChange={update("email")} />
        <input required type="password" minLength={signup ? 6 : undefined} placeholder="Password" autoComplete={signup ? "new-password" : "current-password"} value={form.password} onChange={update("password")} />
        {signup && <ProfileFields form={form} update={update} />}
        {error && <p className="form-error">{error}</p>}
        <button className="primary full" disabled={busy}>{busy ? "Please wait..." : signup ? "Sign up" : "Log in"}</button>
        <button type="button" className="auth-switch" onClick={() => { setMode(signup ? "login" : "signup"); setError(""); }}>
          {signup ? "Already have an account? Log in" : "New here? Create an account"}
        </button>
      </form>
    </section>
  );
}
