import type { Metadata } from "next";
import { KnowledgeClient } from "./knowledge-client";

export const metadata: Metadata = {
  title: "Asistente comercial",
  description: "Respuestas sobre SLA, devoluciones, transportistas y tarifas de almacenamiento de TrackFlow.",
};

export default function KnowledgePage() {
  return <KnowledgeClient />;
}
