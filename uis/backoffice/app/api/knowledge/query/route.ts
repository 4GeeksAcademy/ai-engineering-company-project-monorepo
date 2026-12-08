import { NextResponse } from "next/server";

export async function POST(request: Request) {
  try {
    const body = await request.json();

    const apiUrl =
      process.env.API_URL ?? "http://localhost:8000";

    const response = await fetch(
      `${apiUrl}/knowledge/query`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(body),
        cache: "no-store",
      }
    );

    const data = await response.json();

    return NextResponse.json(data, {
      status: response.status,
    });
  } catch {
    return NextResponse.json(
      { detail: "No se pudo conectar con el asistente." },
      { status: 503 }
    );
  }
}
