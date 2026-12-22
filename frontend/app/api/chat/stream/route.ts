const BACKEND_URL = (process.env.BACKEND_API_URL ?? "http://localhost:8000").replace(/\/+$/, "");

const OFFLINE_MESSAGE =
  "I can't reach the AetherChat service right now. Please make sure the backend is running, then try again in a moment.";

function textResponse(message: string, mode: "fallback" | "offline", status = 200) {
  return new Response(message, {
    status,
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "no-store",
      "X-AetherChat-Mode": mode,
    },
  });
}

export async function POST(req: Request) {
  let message = "";

  try {
    const body = await req.json();
    message = typeof body?.message === "string" ? body.message.trim() : "";
  } catch {
    return textResponse("Please send a valid JSON body with a message.", "fallback", 400);
  }

  if (!message) {
    return textResponse("Please type a message before sending.", "fallback", 400);
  }

  try {
    const res = await fetch(`${BACKEND_URL}/api/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
      cache: "no-store",
      signal: AbortSignal.timeout(45_000),
    });

    if (!res.ok || !res.body) {
      return textResponse(OFFLINE_MESSAGE, "offline");
    }

    const mode = res.headers.get("x-aetherchat-mode") === "ai" ? "ai" : "fallback";

    return new Response(res.body, {
      headers: {
        "Content-Type": "text/plain; charset=utf-8",
        "Cache-Control": "no-store",
        "X-AetherChat-Mode": mode,
      },
    });
  } catch {
    return textResponse(OFFLINE_MESSAGE, "offline");
  }
}
