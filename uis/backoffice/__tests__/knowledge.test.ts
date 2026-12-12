import { ApiError, SessionExpiredError, setToken } from "../app/lib/auth";
import { AUTH_API_URL } from "../app/lib/constants";
import { MAX_QUESTION_CHARS, askKnowledgeBase, knowledgeErrorMessage, normalizeQuestion } from "../app/lib/knowledge";

// POST /knowledge/query (hito 24): la pantalla solo muestra el `answer` del modelo, y cada
// fallo se convierte en un mensaje de error; nunca en una respuesta vacía.

function base64url(value: string): string {
  return btoa(value).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function validToken(): string {
  const exp = Math.floor(Date.now() / 1000) + 600;
  return `${base64url('{"alg":"HS256"}')}.${base64url(JSON.stringify({ sub: "user-1", exp }))}.signature`;
}

function apiResponse(status: number, body?: unknown): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: new Headers(),
    json: async () => {
      if (body === undefined) throw new SyntaxError("Unexpected end of JSON input");
      return body;
    },
  } as Response;
}

const fetchMock = jest.fn<Promise<Response>, [string, RequestInit]>();

async function rejection(promise: Promise<unknown>): Promise<unknown> {
  return promise.then(() => null, (reason: unknown) => reason);
}

beforeEach(() => {
  window.localStorage.clear();
  fetchMock.mockReset();
  global.fetch = fetchMock as unknown as typeof fetch;
  setToken(validToken());
});

describe("askKnowledgeBase", () => {
  it("envía la pregunta limpia con sesión y devuelve solo la respuesta del modelo", async () => {
    fetchMock.mockResolvedValue(apiResponse(200, { answer: "  Son 30 días desde la entrega.\nFuente: Política de Devoluciones " }));

    await expect(askKnowledgeBase("  ¿Ventana de devolución?  ")).resolves.toBe("Son 30 días desde la entrega.\nFuente: Política de Devoluciones");

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe(`${AUTH_API_URL}/knowledge/query`);
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ question: "¿Ventana de devolución?" });
    expect(new Headers(init.headers).get("Authorization")).toMatch(/^Bearer /);
  });

  it.each([
    [502, "no respondió"],
    [503, "no está disponible"],
    [500, "problema en el servidor"],
  ])("un %i es un error con mensaje claro, no una respuesta vacía", async (status, text) => {
    fetchMock.mockResolvedValue(apiResponse(status, { detail: "detalle técnico" }));
    const error = await rejection(askKnowledgeBase("¿SLA en Black Friday?"));
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).message).toContain(text);
    expect((error as ApiError).message).not.toContain("detalle técnico");
  });

  it("una respuesta 200 sin texto también es un error", async () => {
    fetchMock.mockResolvedValue(apiResponse(200, { answer: "   " }));
    const error = await rejection(askKnowledgeBase("¿SLA?"));
    expect(error).toBeInstanceOf(ApiError);
  });

  it("sin conexión avisa de que no llega al servidor", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));
    const error = await rejection(askKnowledgeBase("¿SLA?"));
    expect((error as ApiError).message).toBe(knowledgeErrorMessage(0));
  });

  it("sin sesión no llama a la API", async () => {
    window.localStorage.clear();
    const error = await rejection(askKnowledgeBase("¿SLA?"));
    expect(error).toBeInstanceOf(SessionExpiredError);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("normalizeQuestion", () => {
  it("rechaza preguntas vacías o demasiado largas sin llamar a la API", () => {
    expect(() => normalizeQuestion("   ")).toThrow(ApiError);
    expect(() => normalizeQuestion("x".repeat(MAX_QUESTION_CHARS + 1))).toThrow(ApiError);
    expect(normalizeQuestion("  ¿Ventana?  ")).toBe("¿Ventana?");
  });
});
