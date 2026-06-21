import { redirect } from "next/navigation";
import { ApiError, apiGet } from "@/lib/api";
import LogoutButton from "@/components/LogoutButton";

interface OrganizationMembership {
  organization_id: string;
  organization_name: string;
  organization_slug: string;
  role: string;
}

interface CurrentUser {
  user_id: string;
  email: string;
  name: string | null;
  is_email_verified: boolean;
  organizations: OrganizationMembership[];
}

export default async function DashboardPage() {
  let user: CurrentUser;

  try {
    // This is the REAL auth check — calls FastAPI's /auth/me, which fully
    // verifies the JWT signature, expiry, sub_type, and that the user
    // still exists. Middleware's cookie-presence check was just a cheap
    // pre-filter; this is the source of truth.
    user = await apiGet<CurrentUser>("/auth/me");
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      redirect("/login");
    }
    throw err;
  }

  return (
    <main
      style={{ maxWidth: 600, margin: "3rem auto", fontFamily: "sans-serif" }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <h1>Dashboard</h1>
        <LogoutButton />
      </div>

      <p>
        Logged in as <strong>{user.name ?? user.email}</strong> ({user.email})
      </p>

      <h2 style={{ marginTop: "2rem" }}>Your organizations</h2>
      <ul>
        {user.organizations.map((org) => (
          <li key={org.organization_id}>
            <strong>{org.organization_name}</strong> — role: {org.role} (
            <code>{org.organization_slug}</code>)
          </li>
        ))}
      </ul>
    </main>
  );
}
