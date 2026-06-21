import { NextResponse } from "next/server";
import { ApiError, apiFetch } from "@/lib/api";

export async function POST() {
  try {
    const { response, data } = await apiFetch("/auth/logout", {
      method: "POST",
    });

    const nextResponse = NextResponse.json(data, { status: 200 });

    // FastAPI's logout clears cookies via Set-Cookie with an expired date
    // (see clear_auth_cookies in app/core/cookies.py) — same relay pattern
    // as login, just clearing instead of setting.
    const setCookieHeaders = response.headers.getSetCookie?.() ?? [];
    for (const cookieString of setCookieHeaders) {
      nextResponse.headers.append("Set-Cookie", cookieString);
    }

    return nextResponse;
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(err.body, { status: err.status });
    }
    return NextResponse.json(
      { detail: "Something went wrong" },
      { status: 500 },
    );
  }
}
