"use client";

import { Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import * as React from "react";
import { Switch } from "@/components/ui/switch";

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const [mounted, setMounted] = React.useState(false);
  React.useEffect(() => setMounted(true), []);

  const isDark = mounted && theme === "dark";

  return (
    <label className="flex items-center gap-2 text-xs font-medium text-muted-foreground cursor-pointer">
      {isDark ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
      <span className="hidden sm:inline">Koyu Tema</span>
      <Switch
        checked={isDark}
        onCheckedChange={(c) => setTheme(c ? "dark" : "light")}
        aria-label="Koyu tema değiştir"
      />
    </label>
  );
}
