import React from "react";
type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement>;

function Button({ className = "", children, variant = "primary", ...props }: ButtonProps & { variant?: "primary" | "secondary" | "danger" | "ghost" | "ghost-danger" | "subtle-danger" }) {
  const variantClasses = {
    primary: "bg-primary text-white hover:bg-primary-dark",
    secondary: "bg-secondary text-white hover:bg-secondary-dark",
    danger: "bg-danger text-white hover:bg-red-700",
    ghost: "bg-transparent text-primary-ink hover:bg-primary-dark/15",
    // Action destructive discrète (ex. confirmer une suppression).
    "ghost-danger": "bg-transparent text-danger hover:bg-danger/10",
    // Même action, sur un fond qui se détache d'une surface (ex. dans un dialogue) :
    // plus foncé en mode clair, plus clair en mode sombre.
    "subtle-danger": "bg-surface-raised text-danger hover:bg-danger/10",
  }[variant];

  return (
    <button 
      className={`rounded-2xl p-2 shadow-sm ${variantClasses} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}


export default Button;