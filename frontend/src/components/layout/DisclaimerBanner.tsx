import { AlertTriangle } from "lucide-react";

export function DisclaimerBanner() {
  return (
    <div
      role="alert"
      className="border-b bg-amber-50 dark:bg-amber-950/30 text-amber-900 dark:text-amber-200"
    >
      <div className="mx-auto flex max-w-[1600px] items-start gap-3 px-4 py-2.5 text-xs sm:text-sm">
        <AlertTriangle className="h-4 w-4 mt-0.5 flex-shrink-0" />
        <p>
          <span className="font-semibold">Karar Destek Uyarısı:</span> Bu platform karar destek
          amaçlıdır; resmi acil durum uyarısı değildir. Kuraklık çıktıları havza-yıllık, yangın
          çıktıları il-aylık çözünürlüktedir.
        </p>
      </div>
    </div>
  );
}
