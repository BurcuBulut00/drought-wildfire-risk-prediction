import { Link, useRouterState } from "@tanstack/react-router";
import { Menu } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { ThemeToggle } from "./ThemeToggle";
import { SideBar } from "./SideBar";
import { cn } from "@/lib/utils";

export const NAV_ITEMS = [
  { to: "/", label: "Ana Sayfa" },
  { to: "/kuraklik", label: "Kuraklık Riski" },
  { to: "/yangin", label: "Yangın Riski" },
  { to: "/entegre", label: "Entegre Risk" },
  { to: "/harita", label: "Harita" },
  { to: "/gecmis", label: "Geçmiş" },
  { to: "/aciklanabilirlik", label: "Açıklanabilirlik" },
  { to: "/senaryo", label: "Senaryo Testi" },
  { to: "/disa-aktar", label: "Dışa Aktar" },
] as const;

export function TopBar() {
  const pathname = useRouterState({ select: (s) => s.location.pathname });

  return (
    <header className="sticky top-0 z-40 border-b bg-background/85 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-[1600px] items-center gap-3 px-4">
        <Sheet>
          <SheetTrigger asChild>
            <Button variant="ghost" size="icon" className="lg:hidden" aria-label="Menüyü aç">
              <Menu className="h-5 w-5" />
            </Button>
          </SheetTrigger>
          <SheetContent side="left" className="w-80 p-0">
            <SheetHeader className="px-4 py-3 border-b">
              <SheetTitle className="text-left text-sm">Kontrol Paneli</SheetTitle>
            </SheetHeader>
            <div className="overflow-y-auto h-[calc(100vh-3rem)]">
              <SideBar />
            </div>
          </SheetContent>
        </Sheet>

        <Link to="/" className="flex items-center gap-2 min-w-0">
          <div
            className="h-8 w-8 rounded-md flex items-center justify-center text-primary-foreground text-xs font-bold"
            style={{
              background:
                "linear-gradient(135deg, var(--risk-dusuk), var(--risk-yuksek))",
            }}
            aria-hidden
          >
            ÇR
          </div>
          <span className="font-semibold tracking-tight text-sm sm:text-base truncate">
            Entegre Risk Karar Destek Platformu
          </span>
        </Link>

        <nav className="hidden xl:flex items-center gap-0.5 ml-4 flex-1 overflow-x-auto" aria-label="Birincil">
          {NAV_ITEMS.map((item) => {
            const active =
              item.to === "/"
                ? pathname === "/"
                : pathname.startsWith(item.to);
            return (
              <Link
                key={item.to}
                to={item.to}
                className={cn(
                  "px-2.5 py-1.5 rounded-md text-xs font-medium whitespace-nowrap transition-colors",
                  active
                    ? "bg-secondary text-secondary-foreground"
                    : "text-muted-foreground hover:text-foreground hover:bg-muted",
                )}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-3 ml-auto">
          <ThemeToggle />
          <Badge variant="outline" className="hidden sm:inline-flex text-[10px] font-mono">
            Dil: TR
          </Badge>
          <Badge
            variant="secondary"
            className="hidden md:inline-flex text-[10px] rounded-full"
          >
            v0.1 — Tez Sürümü
          </Badge>
        </div>
      </div>

      {/* Tablet/desktop secondary nav (visible below xl) */}
      <nav
        className="hidden lg:flex xl:hidden items-center gap-0.5 px-4 pb-2 overflow-x-auto"
        aria-label="Birincil"
      >
        {NAV_ITEMS.map((item) => {
          const active =
            item.to === "/" ? pathname === "/" : pathname.startsWith(item.to);
          return (
            <Link
              key={item.to}
              to={item.to}
              className={cn(
                "px-2.5 py-1.5 rounded-md text-xs font-medium whitespace-nowrap transition-colors",
                active
                  ? "bg-secondary text-secondary-foreground"
                  : "text-muted-foreground hover:text-foreground hover:bg-muted",
              )}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
    </header>
  );
}
