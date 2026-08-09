export type PasswordRequirementKey =
  | "length"
  | "uppercase"
  | "lowercase"
  | "number"
  | "special";

export type PasswordRequirementsState = Record<PasswordRequirementKey, boolean>;

export type PasswordRequirement = {
  key: PasswordRequirementKey;
  label: string;
  shortLabel: string;
};

export const PASSWORD_REQUIREMENTS: PasswordRequirement[] = [
  { key: "length", label: "At least 8 characters", shortLabel: "8+ characters" },
  { key: "uppercase", label: "One uppercase letter", shortLabel: "Casing" },
  { key: "number", label: "One number", shortLabel: "Number" },
  { key: "special", label: "One special character", shortLabel: "Special character" },
];

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

export function isEmailValid(email: string): boolean {
  return EMAIL_PATTERN.test(email.trim());
}

export function checkPasswordRequirements(
  password: string
): PasswordRequirementsState {
  return {
    length: password.length >= 8,
    uppercase: /[A-Z]/.test(password),
    lowercase: /[a-z]/.test(password),
    number: /\d/.test(password),
    special: /[^A-Za-z0-9]/.test(password),
  };
}

export function isPasswordValid(
  requirements: PasswordRequirementsState
): boolean {
  return PASSWORD_REQUIREMENTS.every(({ key }) => requirements[key]);
}


/**
 * Shared field validators. Each returns a human-readable error message when the
 * value is invalid, or `null` when it is valid. Used by both auth forms so the
 * rules stay in a single place.
 */
export function validateFullName(value: string): string | null {
  return value.trim() === "" ? "Full name is required." : null;
}

export function validateEmail(value: string): string | null {
  const v = value.trim();
  if (v === "") return "Email address is required.";
  return isEmailValid(v) ? null : "Enter a valid email address.";
}

/**
 * Sign-in passwords may be any legacy length — we only check presence and let
 * Supabase validate credentials.
 */
export function validatePasswordPresence(value: string): string | null {
  return value === "" ? "Password is required." : null;
}

export function validatePasswordRequirements(value: string): string | null {
  if (value === "") return "Password is required.";
  return isPasswordValid(checkPasswordRequirements(value))
    ? null
    : "Password does not meet the requirements.";
}
