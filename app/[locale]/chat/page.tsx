import type { Metadata } from "next";
import Container from "@mui/material/Container";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { ChatWorkspace } from "@/components/chat/chat-workspace";
import { resolveLocale } from "@/i18n/routing";
import { chatIdSchema } from "@/lib/kg/schemas";
import { resolveChatParams } from "@/lib/kg/showrooms";

export async function generateMetadata({
  params,
}: PageProps<"/[locale]/chat">): Promise<Metadata> {
  const { locale } = await params;
  const activeLocale = resolveLocale(locale);
  const t = await getTranslations({
    locale: activeLocale,
    namespace: "Chat.metadata",
  });

  return {
    title: t("title"),
    description: t("description"),
  };
}

function firstParam(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export default async function ChatPage({
  params,
  searchParams,
}: PageProps<"/[locale]/chat">) {
  const { locale } = await params;
  const activeLocale = resolveLocale(locale);
  setRequestLocale(activeLocale);

  const query = await searchParams;
  const rawChat = firstParam(query.chat);
  const initialChatId =
    rawChat && chatIdSchema.safeParse(rawChat).success ? rawChat : undefined;

  const { context, invalidScene } = resolveChatParams({
    tour: firstParam(query.tour),
    scene: firstParam(query.scene),
  });
  const initialScope = context
    ? {
        tour: context.tourSlug,
        ...(context.sceneId ? { scene: context.sceneId } : {}),
      }
    : undefined;

  const workspaceKey = [
    activeLocale,
    initialChatId ?? "new",
    initialScope?.tour ?? "none",
    initialScope?.scene ?? "all",
    invalidScene ? "invalid-scene" : "ok",
  ].join(":");

  return (
    <Container
      maxWidth="md"
      sx={{
        flex: 1,
        minHeight: 0,
        display: "flex",
        flexDirection: "column",
        maxWidth: 860,
        width: "100%",
        px: { xs: 1.5, sm: 3 },
        py: { xs: 1.5, sm: 2.5 },
      }}
    >
      <ChatWorkspace
        key={workspaceKey}
        locale={activeLocale}
        initialChatId={initialChatId}
        initialScope={initialScope}
        initialInvalidScene={invalidScene}
      />
    </Container>
  );
}
