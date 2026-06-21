import { NextRequest, NextResponse } from "next/server";
import { ApiError, apiFetch } from "@/lib/api";

export async function POST(request: NextRequest) {
  const body = await request.json();

  try {
    const { data } = await apiFetch("/auth/signup", {
      method: "POST",
      body: JSON.stringify(body),
    });
    // Signup doesn't set cookies (no login until email is verified — see
    // Part C), so no Set-Cookie relay needed here, unlike login/refresh.
    return NextResponse.json(data, { status: 201 });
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
