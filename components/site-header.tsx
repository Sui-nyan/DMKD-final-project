import { Sparkles } from "lucide-react";
import { getTranslations } from "next-intl/server";

import { LocaleSwitcher } from "@/components/locale-switcher";
import { Link } from "@/i18n/navigation";

export async function SiteHeader() {
  const t = await getTranslations("Common");

  return (
    <header className="border-b border-border/60">
      <div className="mx-auto flex h-16 w-full max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5">
          <span className="grid size-9 place-items-center rounded-xl bg-primary text-primary-foreground">
            <Sparkles className="size-4" aria-hidden />
          </span>
          <span className="flex flex-col leading-tight">
            <span className="text-sm font-semibold tracking-tight">
              {t("brand")}
            </span>
            <span className="text-[0.7rem] text-muted-foreground">
              {t("brandTagline")}
            </span>
          </span>
        </Link>

        <LocaleSwitcher />
      </div>
    </header>
  );
}
