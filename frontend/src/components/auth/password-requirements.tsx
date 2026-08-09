import {
  checkPasswordRequirements,
  PASSWORD_REQUIREMENTS,
} from "@/lib/auth/validation";
import { CheckIcon, CircleIcon } from "./icons";

type PasswordRequirementsProps = {
  password: string;
  id?: string;
};

export default function PasswordRequirements({
  password,
  id,
}: PasswordRequirementsProps) {
  const state = checkPasswordRequirements(password);

  return (
    <div id={id} className="flex flex-col gap-1.5 pt-0.5">
      <span className="font-sans text-[13px] font-medium text-text-secondary">
        Password requirements
      </span>
      <ul className="grid grid-cols-2 gap-x-3 gap-y-1.5">
        {PASSWORD_REQUIREMENTS.map(({ key, shortLabel }) => {
          const met = state[key];
          return (
            <li key={key} className="flex items-center gap-1.5 font-sans text-[13px]">
              <span className={met ? "text-success" : "text-text-tertiary"}>
                {met ? (
                  <CheckIcon className="h-3 w-3" />
                ) : (
                  <CircleIcon className="h-3 w-3" />
                )}
              </span>
              <span className={met ? "text-text-secondary" : "text-text-tertiary"}>
                {shortLabel}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
