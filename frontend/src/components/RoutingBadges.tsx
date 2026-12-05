const COLORS: Record<string, string> = {
  financial: "#2563eb",
  quant: "#059669",
  medical: "#7c3aed",
};

export default function RoutingBadges({ routedTo }: { routedTo: string[] }) {
  if (!routedTo?.length) return null;
  return (
    <div className="badges">
      <span className="badges-label">Routed to:</span>
      {routedTo.map((name) => (
        <span key={name} className="badge" style={{ background: COLORS[name] ?? "#555" }}>
          {name}
        </span>
      ))}
    </div>
  );
}