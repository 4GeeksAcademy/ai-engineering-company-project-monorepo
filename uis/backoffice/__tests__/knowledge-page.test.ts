import { createElement } from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import { KnowledgeClient } from "../app/(protected)/knowledge/knowledge-client";

// Pantalla del asistente comercial (hito 24): la red se simula en fetch y la llamada pasa por el
// backofficeFetch real, con el JWT de la sesión en localStorage.
const fetchMock = jest.fn<Promise<Response>, [string, RequestInit]>();

function sessionToken(): string {
  const payload = btoa(JSON.stringify({ sub: "account-manager", exp: Math.floor(Date.now() / 1000) + 3600 }));
  return `header.${payload}.signature`;
}

function respond(status: number, body: unknown) {
  return Promise.resolve({ ok: status < 400, status, headers: new Headers(), json: () => Promise.resolve(body) } as unknown as Response);
}

beforeEach(() => {
  fetchMock.mockReset();
  global.fetch = fetchMock as unknown as typeof fetch;
  window.localStorage.setItem("trackflow.access_token", sessionToken());
});

function askQuestion(text: string) {
  fireEvent.change(screen.getByLabelText("Tu pregunta"), { target: { value: text } });
  fireEvent.click(screen.getByRole("button", { name: "Preguntar" }));
}

it("muestra la respuesta generada debajo de la pregunta", async () => {
  fetchMock.mockReturnValue(respond(200, { answer: "La ventana estándar es de 30 días desde la entrega.\nFuente: Política de Devoluciones" }));
  render(createElement(KnowledgeClient));

  askQuestion("¿Cuál es la ventana de devolución estándar?");

  expect((await screen.findByTestId("knowledge-answer")).textContent).toContain("30 días desde la entrega");
  expect((screen.getByTestId("knowledge-answer")).textContent).toContain("«¿Cuál es la ventana de devolución estándar?»");
  expect(screen.getByRole("alert", { hidden: true }).textContent).toBe("");
});

it("muestra el estado de carga mientras espera", async () => {
  let resolve: (value: Response) => void = () => {};
  fetchMock.mockReturnValue(new Promise<Response>((r) => { resolve = r; }));
  render(createElement(KnowledgeClient));

  askQuestion("¿SLA en Black Friday?");

  expect(await screen.findByText(/Buscando en la base de conocimiento/)).toBeTruthy();
  expect((screen.getByRole("button", { name: "Consultando…" }) as HTMLButtonElement).disabled).toBe(true);
  resolve(await respond(200, { answer: "No se garantiza SLA en fechas de alta demanda." }));
  await waitFor(() => expect(screen.queryByText(/Buscando en la base de conocimiento/)).toBeNull());
});

it("un fallo de la API es una alerta de error, no una respuesta vacía", async () => {
  fetchMock.mockReturnValue(respond(503, { detail: "El asistente no está configurado" }));
  render(createElement(KnowledgeClient));

  askQuestion("¿Qué transportista cubre Aragón rural?");

  expect((await screen.findByRole("alert")).textContent).toContain("no está disponible");
  expect(screen.queryByTestId("knowledge-answer")).toBeNull();
});

it("los ejemplos envían su pregunta directamente", async () => {
  fetchMock.mockReturnValue(respond(200, { answer: "SEUR tiene la mejor cobertura en zonas rurales de Aragón." }));
  render(createElement(KnowledgeClient));

  fireEvent.click(screen.getByRole("button", { name: "¿Qué transportista cubre mejor Aragón rural?" }));

  expect((await screen.findByTestId("knowledge-answer")).textContent).toContain("SEUR");
  expect(JSON.parse(fetchMock.mock.calls[0][1].body as string)).toEqual({ question: "¿Qué transportista cubre mejor Aragón rural?" });
});
