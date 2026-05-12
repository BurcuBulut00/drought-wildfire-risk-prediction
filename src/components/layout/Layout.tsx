import { Outlet } from "@tanstack/react-router";
import { TopBar } from "./TopBar";
import { SideBar } from "./SideBar";
import { DisclaimerBanner } from "./DisclaimerBanner";
import { RegionProvider } from "@/components/providers/RegionContext";

export function Layout() {
  return (
    <RegionProvider>
      <div className="min-h-screen bg-background text-foreground">
        <TopBar />
        <DisclaimerBanner />
        <div className="mx-auto flex max-w-[1600px]">
          <div className="hidden lg:block w-72 shrink-0 border-r min-h-[calc(100vh-7rem)] sticky top-[3.5rem] self-start max-h-[calc(100vh-3.5rem)] overflow-y-auto">
            <SideBar />
          </div>
          <main className="flex-1 min-w-0 px-4 sm:px-6 py-6">
            <Outlet />
          </main>
        </div>
      </div>
    </RegionProvider>
  );
}
