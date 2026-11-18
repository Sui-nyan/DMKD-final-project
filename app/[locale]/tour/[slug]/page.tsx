import { ArrowLeft, MapPin } from "lucide-react";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { SiteHeader } from "@/components/site-header";
import { Link } from "@/i18n/navigation";
import { resolveLocale } from "@/i18n/routing";

export default async function TourPage({
  params,
}: PageProps<"/[locale]/tour/[slug]">) {
  const { locale, slug } = await params;
  setRequestLocale(resolveLocale(locale));

  const t = await getTranslations("Tour");
  const common = await getTranslations("Common");

  return (
    <>
      <SiteHeader />

      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-14 sm:px-6 lg:py-20">
        <Link
          href="/"
          className="inline-flex w-fit items-center gap-1.5 text-sm text-muted-foreground transition-colors hover:text-foreground"
        >
          <ArrowLeft className="size-4" aria-hidden />
          {t("backToChat")}
        </Link>

        <div className="rounded-2xl border border-border/70 bg-card p-6 shadow-sm sm:p-8">
          <span className="inline-flex items-center gap-2 rounded-full bg-muted px-3 py-1 text-xs font-medium text-muted-foreground">
            <MapPin className="size-3.5" aria-hidden />
            {t("slugLabel")}: {slug}
          </span>

          <h1 className="mt-4 text-2xl font-semibold tracking-tight">
            {t("title")}
          </h1>
          <p className="mt-2 max-w-lg text-sm leading-6 text-muted-foreground">
            {t("subtitle")}
          </p>

          <div className="mt-6 grid aspect-video place-items-center rounded-xl border border-dashed border-border/80 bg-muted/30 text-sm text-muted-foreground">
            {common("comingSoon")}
          </div>
        </div>
      </main>
    </>
  );
}
