"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token");

  const [status, setStatus] = useState<"verifying" | "success" | "error">(
    "verifying",
  );
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!token) {
      setStatus("error");
      setMessage("No verification token found in the link.");
      return;
    }

    fetch("/api/auth/verify-email", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    })
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) {
          setStatus("error");
          setMessage(data.detail ?? "Verification failed");
          return;
        }
        setStatus("success");
        setMessage(data.message);
      })
      .catch(() => {
        setStatus("error");
        setMessage("Something went wrong. Please try again.");
      });
  }, [token]);

  return (
    <>
      {status === "verifying" && <p>Verifying your email...</p>}
      {status === "success" && (
        <>
          <p>{message}</p>
          <a href="/login">Go to login</a>
        </>
      )}
      {status === "error" && <p style={{ color: "crimson" }}>{message}</p>}
    </>
  );
}

export default function VerifyEmailPage() {
  return (
    <main
      style={{ maxWidth: 400, margin: "4rem auto", fontFamily: "sans-serif" }}
    >
      <h1>Email verification</h1>
      {/*
        useSearchParams() forces this part of the tree to bail out of
        static prerendering (Next.js can't know the query string ahead of
        time). Wrapping it in Suspense is REQUIRED — without this,
        `next build` fails outright (we hit this for real, not a
        hypothetical) because Next.js has no fallback to render while the
        client-only part resolves.
      */}
      <Suspense fallback={<p>Loading...</p>}>
        <VerifyEmailContent />
      </Suspense>
    </main>
  );
}
