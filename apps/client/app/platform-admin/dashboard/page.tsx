import { redirect } from "next/navigation";
import { ApiError, apiGet } from "@/lib/api";
import AdminLogoutButton from "@/components/adminlogoutbutton";

interface CurrentPlatformAdmin {
  admin_id: string;
  email: string;
  name: string | null;
  is_active: boolean;
}

export default async function PlatformAdminDashboardPage() {
  let admin: CurrentPlatformAdmin;

  try {
    // Real auth check — calls FastAPI's /platform-admin/me, which goes
    // through get_current_platform_admin (Part C Step 3): verifies the
    // admin_access_token cookie specifically, checks sub_type ==
    // "platform_admin", confirms the admin row still exists and is active.
    admin = await apiGet<CurrentPlatformAdmin>("/platform-admin/me");
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      redirect("/platform-admin/login");
    }
    throw err;
  }

  return (
    <main
      style={{
        maxWidth: 600,
        margin: "3rem auto",
        fontFamily: "monospace",
        background: "#1a1a1a",
        color: "#e0e0e0",
        padding: "2rem",
        borderRadius: 8,
        minHeight: "60vh",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <h1 style={{ color: "#fff" }}>⚙ Platform Admin</h1>
        <AdminLogoutButton />
      </div>

      <p>
        Logged in as <strong>{admin.name ?? admin.email}</strong> ({admin.email}
        )
      </p>
      <p style={{ color: admin.is_active ? "#6bff8e" : "#ff6b6b" }}>
        Status: {admin.is_active ? "Active" : "Deactivated"}
      </p>

      <hr style={{ borderColor: "#444", margin: "2rem 0" }} />

      <p style={{ color: "#888" }}>
        Org management, billing oversight, and platform-wide tooling land here
        in later parts.
      </p>
    </main>
  );
}
