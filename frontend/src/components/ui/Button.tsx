import React from "react";
type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement>;

function Button({ className = "", children, variant = "primary", ...props }: ButtonProps & { variant?: "primary" | "secondary" | "danger" | "ghost" | "ghost-danger" | "soft-danger" }) {
  const variantClasses = {
    primary: "bg-primary text-white hover:bg-primary-dark",
    secondary: "bg-secondary text-white hover:bg-secondary-dark",
    danger: "bg-danger text-white hover:bg-red-700",
    ghost: "bg-transparent text-primary-ink hover:bg-primary-dark/15",
    // Action destructive discrète (ex. confirmer une suppression).
    "ghost-danger": "bg-transparent text-danger hover:bg-danger/10",
    // Action destructive posée sur une carte : teinte légère pour se détacher du fond.
    "soft-danger": "bg-danger/10 text-danger hover:bg-danger/20",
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