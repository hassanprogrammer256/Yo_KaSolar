import { FormEvent, useState } from "react";
import { ShieldCheck, SunMedium } from "lucide-react";
import { useAuth } from "../auth";

export default function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError("");

    try {
      await login(username, password);
    } catch {
      setError("Invalid administrator username or password.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-visual">
        <div>
          <SunMedium size={46} />
          <h1>Solar Management Platform</h1>
          <p>
            Monitor installations, payments, connectivity and token
            expiry from one secure administration dashboard.
          </p>
        </div>
      </section>

      <section className="login-form-wrap">
        <form className="login-card" onSubmit={submit}>
          <div className="login-badge"><ShieldCheck size={27} /></div>
          <h2>Administrator Login</h2>
          <p>Enter your Django administrator credentials.</p>

          <label>
            Username
            <input
              autoFocus
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              placeholder="admin"
              required
            />
          </label>

          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="••••••••"
              required
            />
          </label>

          {error && <div className="error-box">{error}</div>}

          <button type="submit" disabled={submitting}>
            {submitting ? "Signing in..." : "Sign in securely"}
          </button>
        </form>
      </section>
    </main>
  );
}
