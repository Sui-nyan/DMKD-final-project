"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import Paper from "@mui/material/Paper";

import type { AppLocale } from "@/i18n/routing";
import { withLocalePath } from "@/lib/kg/showrooms";

import { ChatConversation, type ChatLocation } from "./chat-conversation";
import {
  createChatId,
  getActiveChatId,
  isValidChatId,
  setActiveChatId,
} from "./chat-persistence";

export type ChatWorkspaceProps = {
  locale: AppLocale;
  initialChatId?: string;
};

const subscribeHydration = () => () => {};
const getClientSnapshot = () => true;
const getServerSnapshot = () => false;

const DISCOVERY_LOCATION: ChatLocation = { surface: "discovery" };

export function ChatWorkspace(props: ChatWorkspaceProps) {
  const hydrated = useSyncExternalStore(
    subscribeHydration,
    getClientSnapshot,
    getServerSnapshot,
  );

  if (!hydrated) {
    return (
      <Paper
        variant="outlined"
        sx={{
          flex: 1,
          minHeight: 0,
          borderRadius: 4,
          boxShadow: 1,
          p: 3,
        }}
        aria-busy="true"
      />
    );
  }

  return <ChatWorkspaceClient {...props} />;
}

function ChatWorkspaceClient({ locale, initialChatId }: ChatWorkspaceProps) {
  const [chatId, setChatId] = useState(() => {
    if (isValidChatId(initialChatId)) {
      return initialChatId;
    }
    return getActiveChatId() ?? createChatId();
  });

  useEffect(() => {
    setActiveChatId(chatId);
  }, [chatId]);

  useEffect(() => {
    window.history.replaceState(
      null,
      "",
      withLocalePath(locale, `/chat?chat=${encodeURIComponent(chatId)}`),
    );
  }, [chatId, locale]);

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
      <ChatConversation
        chatId={chatId}
        locale={locale}
        location={DISCOVERY_LOCATION}
        onNewConversation={() => setChatId(createChatId())}
      />
    </Paper>
  );
}
