import { useCallback, useMemo, useState } from "react";

type FieldValidator = (value: string) => string | null;

/**
 * Reusable field validation state shared by the auth forms.
 *
 * - Errors only appear on blur or explicit validation (never while typing).
 * - Typing clears a previously shown error so it doesn't linger.
 * - `touched` + `isValid` gate the subtle success checkmark.
 * - `validateNow()` forces validation for form submission.
 */
export function useFieldValidation(validate: FieldValidator) {
  const [value, setValue] = useState("");
  const [touched, setTouched] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleChange = useCallback((next: string) => {
    setValue(next);
    setError(null);
  }, []);

  const handleBlur = useCallback(() => {
    setTouched(true);
    setError(validate(value));
  }, [value, validate]);

  const validateNow = useCallback(() => {
    setTouched(true);
    const err = validate(value);
    setError(err);
    return err;
  }, [value, validate]);

  const isValid = useMemo(
    () => value !== "" && validate(value) === null,
    [value, validate]
  );

  return { value, handleChange, handleBlur, validateNow, error, touched, isValid };
}
