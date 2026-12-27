"use client";

import { Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";

export function ThemeToggle() {
  const [isDark, setIsDark] = useState<boolean | null>(null);

  useEffect(() => {
    setIsDark(document.documentElement.classList.contains("dark"));
  }, []);

  function handleToggle() {
    const nextDark = !document.documentElement.classList.contains("dark");
    document.documentElement.classList.toggle("dark", nextDark);
    try {
      localStorage.setItem("enghub-theme", nextDark ? "dark" : "light");
    } catch {
      // Ignore storage failures in restricted environments.
    }
    setIsDark(nextDark);
  }

  const label = isDark ? "Switch to light theme" : "Switch to dark theme";

  return (
    <Button
      variant="ghost"
      size="icon-lg"
      onClick={handleToggle}
      aria-label={label}
      title={label}
    >
      {isDark === true ? <Sun className="size-4" /> : <Moon className="size-4" />}
    </Button>
  );
}
