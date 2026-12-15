import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { TourExperience } from "@/components/tour/tour-experience";
import { resolveLocale } from "@/i18n/routing";
import { chatIdSchema } from "@/lib/kg/schemas";
import {
  getShowroomScene,
  getShowroomTour,
  isTourSlug,
} from "@/lib/kg/showrooms";

function firstParam(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export async function generateMetadata({
  params,
}: PageProps<"/[locale]/tour/[slug]">): Promise<Metadata> {
  const { locale, slug } = await params;
  const activeLocale = resolveLocale(locale);
  const tour = isTourSlug(slug) ? getShowroomTour(slug) : undefined;
  const t = await getTranslations({
    locale: activeLocale,
    namespace: "Tour.metadata",
  });

  return {
    title: tour ? t("title", { house: tour.label }) : t("fallbackTitle"),
    description: t("description"),
  };
}

export default async function TourPage({
  params,
  searchParams,
}: PageProps<"/[locale]/tour/[slug]">) {
  const { locale, slug } = await params;
  setRequestLocale(resolveLocale(locale));

  if (!isTourSlug(slug)) {
    notFound();
  }
  const tour = getShowroomTour(slug);
  if (!tour) {
    notFound();
  }

  const query = await searchParams;
  const rawChat = firstParam(query.chat);
  const chatId =
    rawChat && chatIdSchema.safeParse(rawChat).success ? rawChat : undefined;
  const validScene = getShowroomScene(slug, firstParam(query.scene));
  const initialSceneId = validScene?.sceneId ?? tour.scenes[0]?.sceneId;

  return (
    <TourExperience
      locale={resolveLocale(locale)}
      tour={tour}
      initialChatId={chatId}
      initialSceneId={initialSceneId}
      initialChatOpen={firstParam(query.chatOpen) === "1"}
    />
  );
}
