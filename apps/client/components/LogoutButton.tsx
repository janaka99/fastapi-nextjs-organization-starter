"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

export default function LogoutButton() {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(false);

  async function handleLogout() {
    setIsLoading(true);
    try {
      await fetch("/api/auth/logout", { method: "POST" });
    } finally {
      // Always redirect, even if the network call fails — logout should
      // never trap the user on the page. middleware will catch the now
      // (hopefully) cleared cookie on the next navigation regardless.
      router.push("/login");
      router.refresh();
    }
  }

  return (
    <button
      onClick={handleLogout}
      disabled={isLoading}
      style={{ padding: "0.5rem 1rem" }}
    >
      {isLoading ? "Logging out..." : "Log out"}
    </button>
  );
}
