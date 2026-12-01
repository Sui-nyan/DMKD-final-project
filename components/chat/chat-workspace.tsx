"use client";

import { useChat } from "@ai-sdk/react";
import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import type { AppLocale } from "@/i18n/routing";

import { ChatComposer } from "./chat-composer";
import { ChatHeader } from "./chat-header";
import { MessageList } from "./message-list";

export type ChatWorkspaceProps = {
  locale: AppLocale;
};

export function ChatWorkspace({ locale }: ChatWorkspaceProps) {
  const t = useTranslations("Chat");
  const {
    messages,
    sendMessage,
    status,
    error,
    regenerate,
    stop,
    clearError,
    setMessages,
  } = useChat();

  const isBusy = status === "submitted" || status === "streaming";

  const handleSend = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || isBusy) {
      return;
    }

    void sendMessage({ text: trimmed }, { body: { locale } });
  };

  const handleNewConversation = () => {
    if (isBusy) {
      stop();
    }

    clearError();
    setMessages([]);
  };

  const handleRetry = () => {
    clearError();
    // Regenerate starts a new request, so the locale must be sent again.
    void regenerate({ body: { locale } });
  };

  return (
    <Paper
      variant="outlined"
      sx={{
        flex: 1,
        minHeight: 0,
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        borderRadius: 4,
        boxShadow: 1,
      }}
    >
      <ChatHeader onNewConversation={handleNewConversation} />

      <MessageList
        messages={messages}
        status={status}
        locale={locale}
        onSuggestion={handleSend}
      />

      {error && (
        <Alert
          severity="error"
          action={
            <Button color="inherit" size="small" onClick={handleRetry}>
              {t("errors.retry")}
            </Button>
          }
          sx={{
            flexShrink: 0,
            borderTop: 1,
            borderColor: "divider",
            borderRadius: 0,
          }}
        >
          <Stack spacing={0.25}>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>
              {t("errors.title")}
            </Typography>
            <Typography variant="caption">{t("errors.body")}</Typography>
          </Stack>
        </Alert>
      )}

      <ChatComposer isBusy={isBusy} onSend={handleSend} onStop={stop} />
    </Paper>
  );
}
