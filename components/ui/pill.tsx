import type { ButtonHTMLAttributes } from "react";

export function Pill(props: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button type="button" {...props} />;
}
