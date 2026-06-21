"use client";

import { useState } from "react";

export default function SignupPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [organizationName, setOrganizationName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const res = await fetch("/api/auth/signup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          password,
          name,
          organization_name: organizationName,
        }),
      });

      const data = await res.json();

      if (!res.ok) {
        // FastAPI's validation errors (422) come back as a structured
        // `detail` array rather than a single string — handle both shapes.
        const message = Array.isArray(data.detail)
          ? data.detail.map((d: any) => d.msg).join(", ")
          : (data.detail ?? "Signup failed");
        setError(message);
        return;
      }

      setSuccess(true);
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  if (success) {
    return (
      <main
        style={{ maxWidth: 400, margin: "4rem auto", fontFamily: "sans-serif" }}
      >
        <h1>Check your email</h1>
        <p>
          We sent a verification link to <strong>{email}</strong>. Click it to
          activate your account, then come back and log in.
        </p>
        <p style={{ color: "#666", fontSize: "0.9rem" }}>
          (Local dev: check <code>docker compose logs server</code> for the link
          — real email sending isn&apos;t wired up yet.)
        </p>
        <a href="/login">Go to login</a>
      </main>
    );
  }

  return (
    <main
      style={{ maxWidth: 400, margin: "4rem auto", fontFamily: "sans-serif" }}
    >
      <h1>Create your account</h1>
      <form
        onSubmit={handleSubmit}
        style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}
      >
        <label>
          Your name
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            style={{ display: "block", width: "100%", padding: "0.5rem" }}
          />
        </label>
        <label>
          Organization name
          <input
            type="text"
            required
            value={organizationName}
            onChange={(e) => setOrganizationName(e.target.value)}
            style={{ display: "block", width: "100%", padding: "0.5rem" }}
          />
        </label>
        <label>
          Email
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            style={{ display: "block", width: "100%", padding: "0.5rem" }}
          />
        </label>
        <label>
          Password
          <input
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={{ display: "block", width: "100%", padding: "0.5rem" }}
          />
        </label>

        {error && <p style={{ color: "crimson" }}>{error}</p>}

        <button
          type="submit"
          disabled={isSubmitting}
          style={{ padding: "0.6rem" }}
        >
          {isSubmitting ? "Creating account..." : "Create account"}
        </button>
      </form>

      <p style={{ marginTop: "1rem" }}>
        Already have an account? <a href="/login">Log in</a>
      </p>
    </main>
  );
}
