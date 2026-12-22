import { NextResponse } from "next/server";

const BACKEND_URL = (process.env.BACKEND_API_URL ?? "http://localhost:8000").replace(/\/+$/, "");

const OFFLINE_MESSAGE =
  "I can't reach the AetherChat service right now. Please make sure the backend is running, then try again in a moment.";

export async function POST(req: Request) {
  let message = "";

  try {
    const body = await req.json();
    message = typeof body?.message === "string" ? body.message.trim() : "";
  } catch {
    return NextResponse.json(
      { response: "Please send a valid JSON body with a message.", mode: "fallback" },
      { status: 400 }
    );
  }

  if (!message) {
    return NextResponse.json(
      { response: "Please type a message before sending.", mode: "fallback" },
      { status: 400 }
    );
  }

  try {
    const res = await fetch(`${BACKEND_URL}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
      cache: "no-store",
      signal: AbortSignal.timeout(30_000),
    });

    if (!res.ok) {
      return NextResponse.json({ response: OFFLINE_MESSAGE, mode: "offline" });
    }

    const data = await res.json().catch(() => null);
    if (!data || typeof data.response !== "string") {
      return NextResponse.json({ response: OFFLINE_MESSAGE, mode: "offline" });
    }

    return NextResponse.json({
      response: data.response,
      mode: data.mode === "ai" ? "ai" : "fallback",
    });
  } catch {
    return NextResponse.json({ response: OFFLINE_MESSAGE, mode: "offline" });
  }
}
