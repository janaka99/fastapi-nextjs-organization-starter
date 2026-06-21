import { NextRequest, NextResponse } from "next/server";
import { ApiError, apiFetch } from "@/lib/api";

export async function POST(request: NextRequest) {
  const body = await request.json();

  try {
    const { response, data } = await apiFetch("/platform-admin/login", {
      method: "POST",
      body: JSON.stringify(body),
    });

    const nextResponse = NextResponse.json(data, { status: 200 });

    // Relays admin_access_token / admin_refresh_token — completely
    // different cookie names from the regular user login handler, so
    // this can never collide with a customer session in the same browser.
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
