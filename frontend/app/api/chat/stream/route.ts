export async function POST(req: Request) {
  try {
    const body = await req.json();

    // Fetch from backend streaming endpoint
    const res = await fetch("http://localhost:8000/api/chat/stream", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message: body.message,
      }),
    });

    if (!res.ok) {
      throw new Error("Failed to fetch from backend");
    }

    // Return the stream directly
    return new Response(res.body, {
      headers: {
        "Content-Type": "text/plain",
        "Transfer-Encoding": "chunked",
      },
    });
  } catch (error) {
    return new Response("Error processing request", { status: 500 });
  }
}
