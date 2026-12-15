"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { useChat } from "@ai-sdk/react";
import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import type { UIMessage } from "ai";
import { useTranslations } from "next-intl";

import type { AppLocale } from "@/i18n/routing";
import type { KgCandidate } from "@/lib/kg/port";
import { buildChatUrl, withLocalePath } from "@/lib/kg/showrooms";

import { ChatComposer } from "./chat-composer";
import { ChatHeader } from "./chat-header";
import {
  clearChatMessages,
  createChatId,
  isValidChatId,
  readInitialChatMessages,
  saveChatMessages,
} from "./chat-persistence";
import { extractKgPresentations } from "./kg-result-card";
import { MessageList } from "./message-list";
import {
  ShowroomContextBar,
  type ChatScopeSelection,
} from "./showroom-context";

export type ChatWorkspaceProps = {
  locale: AppLocale;
  initialChatId?: string;
  initialScope?: ChatScopeSelection;
  initialInvalidScene?: boolean;
};

const subscribeHydration = () => () => {};
const getClientSnapshot = () => true;
const getServerSnapshot = () => false;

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

export function ChatWorkspace({
  locale,
  initialChatId,
  initialScope,
  initialInvalidScene = false,
}: ChatWorkspaceProps) {
  // Avoid SSR/client mismatch while still initializing URL/sessionStorage on
  // the client without a setState-in-effect cascade.
  const hydrated = useSyncExternalStore(
    subscribeHydration,
    getClientSnapshot,
    getServerSnapshot,
  );
  const [fallbackChatId] = useState(() => createChatId());
  const initialResolvedChatId =
    initialChatId && isValidChatId(initialChatId)
      ? initialChatId
      : fallbackChatId;
  const [rotatedChatId, setRotatedChatId] = useState<string | null>(null);
  const chatId = rotatedChatId ?? initialResolvedChatId;

  const [scope, setScope] = useState<ChatScopeSelection | undefined>(
    initialScope,
  );
  const [invalidSceneNotice, setInvalidSceneNotice] = useState(
    initialInvalidScene,
  );

  // Keep the canonical URL in sync with chat id/scope on mount and on every
  // explicit change (refresh, back/forward and /tour handoff keep them).
  useEffect(() => {
    if (!hydrated) {
      return;
    }
    window.history.replaceState(
      null,
      "",
      withLocalePath(
        locale,
        buildChatUrl({
          chatId,
          tour: scope?.tour,
          scene: scope?.scene,
        }),
      ),
    );
  }, [hydrated, locale, chatId, scope]);

  const handleScopeChange = (next: ChatScopeSelection | undefined) => {
    setScope(next);
    setInvalidSceneNotice(false);
  };

  const handleNewConversation = () => {
    clearChatMessages(chatId);
    setInvalidSceneNotice(false);
    setRotatedChatId(createChatId());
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
      {hydrated && (
        <ChatSession
          key={chatId}
          locale={locale}
          chatId={chatId}
          scope={scope}
          invalidSceneNotice={invalidSceneNotice}
          onScopeChange={handleScopeChange}
          onNewConversation={handleNewConversation}
        />
      )}
    </Paper>
  );
}

type ChatSessionProps = {
  locale: AppLocale;
  chatId: string;
  scope?: ChatScopeSelection;
  invalidSceneNotice: boolean;
  onScopeChange: (scope: ChatScopeSelection | undefined) => void;
  onNewConversation: () => void;
};

function ChatSession({
  locale,
  chatId,
  scope,
  invalidSceneNotice,
  onScopeChange,
  onNewConversation,
}: ChatSessionProps) {
  const t = useTranslations("Chat");
  // ChatSession mounts only on the client, after hydration, so reading tab
  // scoped sessionStorage in the initializer is safe and synchronous.
  const [initialMessages] = useState<UIMessage[]>(() =>
    readInitialChatMessages(chatId),
  );
  const [activeSelectionTurnId, setActiveSelectionTurnId] = useState<
    string | null
  >(() => deriveActiveSelectionTurnId(initialMessages));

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
    ...(scope
      ? {
          showroomContext: {
            tour: scope.tour,
            ...(scope.scene ? { scene: scope.scene } : {}),
          },
        }
      : {}),
  });

  const handleSend = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || isBusy) {
      return;
    }

    void sendMessage({ text: trimmed }, { body: buildBody() });
  };

  const handleSelectCandidate = (turnId: string, candidate: KgCandidate) => {
    if (isBusy) {
      return;
    }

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

  const handleScopeChange = (next: ChatScopeSelection | undefined) => {
    setActiveSelectionTurnId(null);
    onScopeChange(next);
  };

  const handleNewConversation = () => {
    if (isBusy) {
      stop();
    }
    clearError();
    onNewConversation();
  };

  const handleRetry = () => {
    clearError();
    void regenerate({ body: buildBody() });
  };

  return (
    <>
      <ChatHeader onNewConversation={handleNewConversation} />

      <ShowroomContextBar
        chatId={chatId}
        scope={scope}
        invalidSceneNotice={invalidSceneNotice}
        disabled={isBusy}
        onScopeChange={handleScopeChange}
      />

      <MessageList
        messages={messages}
        status={status}
        locale={locale}
        chatId={chatId}
        tourSlug={scope?.tour}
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
    </>
  );
}
