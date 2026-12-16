"use client";

import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useChat } from "@ai-sdk/react";
import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { DefaultChatTransport, type UIMessage } from "ai";
import { useTranslations } from "next-intl";

import type { AppLocale } from "@/i18n/routing";
import type { KgCandidate } from "@/lib/kg/port";
import type { TourSlug } from "@/lib/kg/showrooms";

import { ChatComposer } from "./chat-composer";
import { ChatHeader } from "./chat-header";
import {
  clearChatMessages,
  loadChatMessages,
  saveChatMessages,
} from "./chat-persistence";
import { extractKgPresentations } from "./kg-result-card";
import { MessageList } from "./message-list";

export type ChatLocation =
  | { surface: "discovery" }
  | { surface: "tour"; tour: TourSlug; scene?: string };

export type ChatConversationProps = {
  chatId: string;
  locale: AppLocale;
  location: ChatLocation;
  sceneLabel?: string;
  contextHeader?: (state: { isBusy: boolean }) => ReactNode;
  onNewConversation: () => void;
  onClose?: () => void;
};

function deriveActiveSelectionTurnId(messages: UIMessage[]): string | null {
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    const message = messages[index];
    if (message.role !== "assistant") {
      continue;
    }
    const results = extractKgPresentations(message);
    if (results.length > 0) {
      return results[results.length - 1].presentation.selectionTurnId ?? null;
    }
  }
  return null;
}

function locationKey(location: ChatLocation) {
  return location.surface === "tour"
    ? `tour:${location.tour}:${location.scene ?? "all"}`
    : "discovery";
}

export function ChatConversation(props: ChatConversationProps) {
  return <ChatRuntime key={props.chatId} {...props} />;
}

function ChatRuntime({
  chatId,
  locale,
  location,
  sceneLabel,
  contextHeader,
  onNewConversation,
  onClose,
}: ChatConversationProps) {
  const t = useTranslations("Chat");
  const [initialMessages] = useState<UIMessage[]>(() =>
    loadChatMessages(chatId).slice(-40),
  );
  const [activeSelectionTurnId, setActiveSelectionTurnId] = useState<
    string | null
  >(() => deriveActiveSelectionTurnId(initialMessages));
  const scopeKey = locationKey(location);
  const previousScopeKeyRef = useRef(scopeKey);

  useEffect(() => {
    if (previousScopeKeyRef.current === scopeKey) {
      return;
    }
    previousScopeKeyRef.current = scopeKey;
    setActiveSelectionTurnId(null);
  }, [scopeKey]);

  // The API has a strict body contract. Send only that contract plus the
  // transcript, without the default transport's id/trigger envelope fields.
  const transport = useMemo(
    () =>
      new DefaultChatTransport({
        api: "/api/chat",
        prepareSendMessagesRequest: ({ messages: outgoing, body }) => ({
          body: {
            ...(body ?? {}),
            messages: outgoing,
          },
        }),
      }),
    [],
  );

  const {
    messages,
    sendMessage,
    status,
    error,
    regenerate,
    stop,
    clearError,
  } = useChat({
    id: chatId,
    messages: initialMessages,
    transport,
    onFinish: ({ messages: finishedMessages }) => {
      setActiveSelectionTurnId(deriveActiveSelectionTurnId(finishedMessages));
    },
  });

  const isBusy = status === "submitted" || status === "streaming";

  useEffect(() => {
    saveChatMessages(chatId, messages);
  }, [chatId, messages]);

  const buildBody = () => ({
    locale,
    chatId,
    ...(location.surface === "tour"
      ? {
          showroomContext: {
            tour: location.tour,
            ...(location.scene ? { scene: location.scene } : {}),
          },
        }
      : {}),
  });

  const handleSend = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || isBusy) {
      return;
    }

    setActiveSelectionTurnId(null);
    void sendMessage({ text: trimmed }, { body: buildBody() });
  };

  const handleSelectCandidate = (turnId: string, candidate: KgCandidate) => {
    if (isBusy) {
      return;
    }

    setActiveSelectionTurnId(null);
    void sendMessage(
      { text: candidate.label },
      {
        body: {
          ...buildBody(),
          kgSelection: {
            turnId,
            objectId: candidate.objectId,
          },
        },
      },
    );
  };

  const handleNewConversation = () => {
    if (isBusy) {
      stop();
    }
    clearError();
    clearChatMessages(chatId);
    onNewConversation();
  };

  const handleRetry = () => {
    clearError();
    void regenerate({ body: buildBody() });
  };

  const tourSlug = location.surface === "tour" ? location.tour : undefined;

  return (
    <Stack sx={{ flex: 1, minHeight: 0, height: "100%" }}>
      <ChatHeader
        onNewConversation={handleNewConversation}
        onClose={onClose}
      />

      {contextHeader?.({ isBusy })}

      <MessageList
        messages={messages}
        status={status}
        locale={locale}
        chatId={chatId}
        tourSlug={tourSlug}
        mode={location.surface}
        sceneLabel={sceneLabel}
        activeSelectionTurnId={activeSelectionTurnId}
        isBusy={isBusy}
        onSuggestion={handleSend}
        onSelectCandidate={handleSelectCandidate}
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
    </Stack>
  );
}
