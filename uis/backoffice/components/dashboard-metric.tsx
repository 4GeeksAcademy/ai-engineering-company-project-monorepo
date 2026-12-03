interface DashboardMetricProps {
  area: string;
  tone: string;
  tag: string;
  value: string;
  label: string;
  detail: string;
}

export function DashboardMetric({ area, tone, tag, value, label, detail }: DashboardMetricProps) {
  return (
    <article className={`metric metric-${tone}`}>
      <div className="metric-heading">
        <span>{area}</span>
        <span className="metric-tag">{tag}</span>
      </div>
      <strong>{value}</strong>
      <p>{label}</p>
      <small>{detail}</small>
    </article>
  );
}
