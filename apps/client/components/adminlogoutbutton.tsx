"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

export default function AdminLogoutButton() {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(false);

  async function handleLogout() {
    setIsLoading(true);
    try {
      await fetch("/api/platform-admin/logout", { method: "POST" });
    } finally {
      router.push("/platform-admin/login");
      router.refresh();
    }
  }

  return (
    <button
      onClick={handleLogout}
      disabled={isLoading}
      style={{
        padding: "0.5rem 1rem",
        background: "#444",
        color: "#fff",
        border: "1px solid #666",
      }}
    >
      {isLoading ? "Logging out..." : "Log out"}
    </button>
  );
}
