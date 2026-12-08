type SegmentedControlProps<T extends string> = {
  // Nom du groupe, lu par les lecteurs d'écran.
  label: string;
  options: readonly { value: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
  // Couleur de l'option choisie (secondaire par défaut, pour tous les boutons à bascule).
  // « neutral » : rail gris, option choisie en pilule claire, texte couleur du texte.
  color?: "primary" | "secondary" | "neutral";
  className?: string;
};

// Choix exclusif entre quelques options, présentées comme une pilule à segments.
export function SegmentedControl<T extends string>({
  label,
  options,
  value,
  onChange,
  color = "secondary",
  className = "",
}: SegmentedControlProps<T>) {
  const isNeutral = color === "neutral";
  const selectedClass = {
    primary: "bg-primary text-white",
    secondary: "bg-secondary text-white",
    neutral: "bg-[var(--segment-selected)] shadow-sm",
  }[color];
  const unselectedClass = isNeutral ? "" : "text-muted hover:text-foreground";

  return (
    <div
      role="group"
      aria-label={label}
      className={`inline-flex rounded-full border border-border p-0.5 text-sm ${
        isNeutral ? "bg-[var(--segment-track)] text-[var(--text)]" : ""
      } ${className}`}
    >
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          onClick={() => onChange(option.value)}
          aria-pressed={value === option.value}
          className={`rounded-full px-3 py-0.5 ${
            value === option.value ? selectedClass : unselectedClass
          }`}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
