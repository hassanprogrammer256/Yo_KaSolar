import type { LucideIcon } from "lucide-react";

export default function StatCard({
  icon: Icon,
  title,
  value,
  helper
}: {
  icon: LucideIcon;
  title: string;
  value: string | number;
  helper: string;
}) {
  return (
    <article className="stat-card">
      <div className="stat-icon"><Icon size={22} /></div>
      <div>
        <p>{title}</p>
        <h3>{value}</h3>
        <small>{helper}</small>
      </div>
    </article>
  );
}
