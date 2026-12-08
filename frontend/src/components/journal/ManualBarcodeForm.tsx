import { useState } from "react";
import Button from "../ui/Button";
import Input from "../ui/Input";
import { normalizeBarcode } from "../../lib/barcode";

type ManualBarcodeFormProps = {
  onSubmit: (code: string) => void;
};

// Saisie du code-barres : sans caméra, ou si l'étiquette ne se lit pas.
export function ManualBarcodeForm({ onSubmit }: ManualBarcodeFormProps) {
  const [manualCode, setManualCode] = useState("");
  const [error, setError] = useState<string | null>(null);

  function handleSubmit(event: React.SubmitEvent) {
    event.preventDefault();
    const code = normalizeBarcode(manualCode);
    if (!code) {
      setError("Entrez les 8 à 14 chiffres sous le code-barres.");
      return;
    }
    setError(null);
    onSubmit(code);
  }

  return (
    <form onSubmit={handleSubmit} className="mt-6 space-y-2 text-left" noValidate>
      <label className="block">
        <span className="text-sm font-medium">Saisissez le code</span>
        <Input
          type="text"
          inputMode="numeric"
          autoComplete="off"
          placeholder="ex. 0055653170259"
          value={manualCode}
          onChange={(event) => setManualCode(event.target.value)}
          className="mt-1"
          aria-invalid={error !== null}
        />
      </label>
      {error && <p className="text-sm text-danger">{error}</p>}
      <Button
        type="submit"
        variant="secondary"
        className="w-full disabled:cursor-not-allowed disabled:opacity-50 mt-2"
        disabled={manualCode.trim() === ""}
      >
        Rechercher
      </Button>
    </form>
  );
}
