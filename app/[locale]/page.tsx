import {
  ArrowRight,
  Compass,
  MapPin,
  MessageCircle,
  Sparkles,
} from "lucide-react";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { SiteHeader } from "@/components/site-header";
import { Button } from "@/components/ui/button";
import { resolveLocale } from "@/i18n/routing";

const stepIcons = [MessageCircle, Compass, MapPin] as const;

export default async function HomePage({ params }: PageProps<"/[locale]">) {
  const { locale } = await params;
  setRequestLocale(resolveLocale(locale));

  const t = await getTranslations("Home");
  const common = await getTranslations("Common");
  const stepKeys = ["talk", "match", "tour"] as const;

  return (
    <>
      <SiteHeader />

      <main className="flex-1">
        <section className="mx-auto grid w-full max-w-6xl gap-12 px-4 py-14 sm:px-6 lg:grid-cols-[1.05fr_0.95fr] lg:items-center lg:py-24">
          <div className="flex flex-col items-start gap-6">
            <span className="inline-flex items-center gap-2 rounded-full border border-border/70 bg-muted/40 px-3 py-1 text-xs font-medium text-muted-foreground">
              <Compass className="size-3.5" aria-hidden />
              {t("badge")}
            </span>

            <h1 className="text-balance text-4xl font-semibold tracking-tight sm:text-5xl">
              {t("title")}
            </h1>

            <p className="max-w-xl text-pretty text-base leading-7 text-muted-foreground sm:text-lg">
              {t("subtitle")}
            </p>

            <div className="flex flex-col gap-2">
              <Button size="lg" disabled className="h-10 px-5 text-sm">
                {t("primaryCta")}
                <ArrowRight data-icon="inline-end" aria-hidden />
              </Button>
              <span className="text-xs text-muted-foreground">
                {t("primaryCtaNote")}
              </span>
            </div>
          </div>

          <div className="rounded-2xl border border-border/70 bg-card shadow-sm">
            <div className="flex items-center gap-3 border-b border-border/60 px-4 py-3">
              <span className="grid size-9 place-items-center rounded-full bg-primary/10 text-primary">
                <Sparkles className="size-4" aria-hidden />
              </span>
              <div>
                <p className="text-sm font-medium">{t("preview.assistantName")}</p>
                <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
                  <span className="size-1.5 rounded-full bg-emerald-500" />
                  {t("preview.status")}
                </p>
              </div>
            </div>

            <div className="space-y-3 px-4 py-5">
              <p className="max-w-[85%] rounded-2xl rounded-tl-sm bg-muted px-3.5 py-2.5 text-sm">
                {t("preview.greeting")}
              </p>
              <p className="max-w-[85%] rounded-2xl rounded-tl-sm bg-muted px-3.5 py-2.5 text-sm">
                {t("preview.followUp")}
              </p>
              <p className="ml-auto max-w-[80%] rounded-2xl rounded-br-sm bg-primary px-3.5 py-2.5 text-sm text-primary-foreground">
                {t("preview.sampleAnswer")}
              </p>
            </div>

            <div className="border-t border-border/60 px-4 py-4">
              <div className="flex items-center gap-2 rounded-xl border border-dashed border-border/80 bg-muted/30 px-3 py-2.5 text-sm text-muted-foreground">
                <MessageCircle className="size-4" aria-hidden />
                {t("preview.inputPlaceholder")}
              </div>
              <div className="mt-3 rounded-xl bg-amber-50 px-3 py-2.5 text-xs leading-5 text-amber-900 dark:bg-amber-500/10 dark:text-amber-200">
                <span className="font-medium">{t("preview.noteTitle")}</span>{" "}
                {t("preview.noteBody")}
              </div>
            </div>
          </div>
        </section>

        <section
          id="how-it-works"
          className="border-t border-border/60 bg-muted/20"
        >
          <div className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6 lg:py-20">
            <h2 className="text-2xl font-semibold tracking-tight">
              {t("steps.title")}
            </h2>

            <div className="mt-8 grid gap-4 md:grid-cols-3">
              {stepKeys.map((key, index) => {
                const Icon = stepIcons[index];
                const title = t(`steps.${key}.title`);
                const body = t(`steps.${key}.body`);

                return (
                  <div
                    key={key}
                    className="rounded-2xl border border-border/70 bg-background p-5"
                  >
                    <span className="grid size-9 place-items-center rounded-xl bg-primary/10 text-primary">
                      <Icon className="size-4" aria-hidden />
                    </span>
                    <p className="mt-4 text-sm font-medium">{title}</p>
                    <p className="mt-1.5 text-sm leading-6 text-muted-foreground">
                      {body}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-border/60">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-2 px-4 py-8 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <span>{t("disclaimer")}</span>
          <span>{common("brandTagline")}</span>
        </div>
      </footer>
    </>
  );
}
