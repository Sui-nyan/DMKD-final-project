import { getTranslations } from "next-intl/server";

import { SiteHeader } from "@/components/site-header";
import { buttonVariants } from "@/components/ui/button";
import { Link } from "@/i18n/navigation";

export default async function NotFoundPage() {
  const t = await getTranslations("NotFound");

  return (
    <>
      <SiteHeader />

      <main className="flex flex-1 flex-col items-center justify-center gap-4 px-4 py-24 text-center">
        <p className="text-sm font-medium tracking-widest text-muted-foreground">
          404
        </p>
        <h1 className="text-2xl font-semibold tracking-tight">{t("title")}</h1>
        <p className="max-w-sm text-sm leading-6 text-muted-foreground">
          {t("body")}
        </p>
        <Link href="/" className={buttonVariants({ size: "lg" })}>
          {t("cta")}
        </Link>
      </main>
    </>
  );
}
