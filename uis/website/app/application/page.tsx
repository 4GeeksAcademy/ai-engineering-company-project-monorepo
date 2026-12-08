import type { Metadata } from "next";
import dynamic from "next/dynamic";

const ApplicationPage = dynamic(
  () => import("@/components/application-page").then((module) => module.ApplicationPage),
  { loading: () => <div className="form-page" role="status">Loading appointment form…</div> },
);

export const metadata: Metadata = {
  title: "HealthCore | Request an appointment",
  description: "Request an appointment with HealthCore. Our front desk team will contact you within one business day.",
};

export default function Application() {
  return <ApplicationPage />;
}
