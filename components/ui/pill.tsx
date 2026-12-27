import type { ComponentProps } from "react";
import { Button } from "@/components/ui/button";

export interface PillProps extends Omit<ComponentProps<typeof Button>, "variant"> {
  selected?: boolean;
}

export function Pill({ selected = false, ...props }: PillProps) {
  return (
    <Button
      variant={selected ? "default" : "secondary"}
      aria-pressed={selected}
      {...props}
    />
  );
}
