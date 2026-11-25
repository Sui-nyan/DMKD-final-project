import type { Metadata } from "next";
import Container from "@mui/material/Container";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { ChatWorkspace } from "@/components/chat/chat-workspace";
import { resolveLocale } from "@/i18n/routing";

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

export default async function ChatPage({
  params,
}: PageProps<"/[locale]/chat">) {
  const { locale } = await params;
  const activeLocale = resolveLocale(locale);
  setRequestLocale(activeLocale);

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
      <ChatWorkspace key={activeLocale} locale={activeLocale} />
    </Container>
  );
}
