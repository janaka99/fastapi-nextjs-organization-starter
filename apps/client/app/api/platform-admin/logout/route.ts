import { NextResponse } from "next/server";
import { ApiError, apiFetch } from "@/lib/api";

export async function POST() {
  try {
    const { response, data } = await apiFetch("/platform-admin/logout", {
      method: "POST",
    });

    const nextResponse = NextResponse.json(data, { status: 200 });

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
