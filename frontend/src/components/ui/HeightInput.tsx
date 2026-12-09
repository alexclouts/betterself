import Input from "./Input";
import { HeightUnit, type HeightFields } from "../../lib/measurementUnits";

type HeightInputProps = {
  // Identifiant du premier champ, pour le <label htmlFor> du parent.
  id: string;
  unit: HeightUnit;
  value: HeightFields;
  onChange: (patch: Partial<HeightFields>) => void;
  invalid?: boolean;
  describedBy?: string;
  className?: string;
};

// Saisie de la taille : un champ en cm, ou deux champs (pieds, pouces).
export function HeightInput({ id, unit, value, onChange, invalid = false, describedBy, className = "" }: HeightInputProps) {
  if (unit === HeightUnit.cm) {
    return (
      <Input
        id={id}
        type="text"
        inputMode="decimal"
        value={value.heightCm}
        onChange={(event) => onChange({ heightCm: event.target.value })}
        aria-invalid={invalid}
        aria-describedby={describedBy}
        className={className}
        required
      />
    );
  }

  return (
    <div className={`grid grid-cols-2 gap-2 ${className}`}>
      <div className="flex items-center gap-2">
        <Input
          id={id}
          type="text"
          inputMode="numeric"
          value={value.heightFeet}
          onChange={(event) => onChange({ heightFeet: event.target.value })}
          aria-label="Taille, pieds"
          aria-invalid={invalid}
          aria-describedby={describedBy}
          required
        />
        <span aria-hidden="true">pi</span>
      </div>
      <div className="flex items-center gap-2">
        <Input
          id={`${id}-inches`}
          type="text"
          inputMode="numeric"
          value={value.heightInches}
          onChange={(event) => onChange({ heightInches: event.target.value })}
          aria-label="Taille, pouces"
          aria-invalid={invalid}
          aria-describedby={describedBy}
        />
        <span aria-hidden="true">po</span>
      </div>
    </div>
  );
}
