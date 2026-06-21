"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export default function PlatformAdminLoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const res = await fetch("/api/platform-admin/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });

      const data = await res.json();

      if (!res.ok) {
        setError(data.detail ?? "Login failed");
        return;
      }

      router.push("/platform-admin/dashboard");
      router.refresh();
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main
      style={{
        maxWidth: 400,
        margin: "4rem auto",
        fontFamily: "monospace",
        background: "#1a1a1a",
        color: "#e0e0e0",
        padding: "2rem",
        borderRadius: 8,
      }}
    >
      <h1 style={{ color: "#fff" }}>⚙ Platform Admin</h1>
      <p style={{ color: "#888", fontSize: "0.85rem", marginBottom: "1.5rem" }}>
        Internal access only. This is not the customer login.
      </p>

      <form
        onSubmit={handleSubmit}
        style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}
      >
        <label>
          Email
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            style={{
              display: "block",
              width: "100%",
              padding: "0.5rem",
              background: "#2a2a2a",
              color: "#fff",
              border: "1px solid #444",
            }}
          />
        </label>
        <label>
          Password
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={{
              display: "block",
              width: "100%",
              padding: "0.5rem",
              background: "#2a2a2a",
              color: "#fff",
              border: "1px solid #444",
            }}
          />
        </label>

        {error && <p style={{ color: "#ff6b6b" }}>{error}</p>}

        <button
          type="submit"
          disabled={isSubmitting}
          style={{
            padding: "0.6rem",
            background: "#444",
            color: "#fff",
            border: "none",
          }}
        >
          {isSubmitting ? "Authenticating..." : "Log in"}
        </button>
      </form>
    </main>
  );
}
