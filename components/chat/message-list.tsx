"use client";

import { useEffect, useRef } from "react";
import type { ChatStatus, TextUIPart, UIMessage } from "ai";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { keyframes } from "@mui/material/styles";
import { useTranslations } from "next-intl";

import { MessageBubble } from "./message-bubble";

const dotPulse = keyframes`
  0%, 80%, 100% { opacity: 0.35; transform: translateY(0); }
  40% { opacity: 1; transform: translateY(-2px); }
`;

export type MessageListProps = {
  messages: UIMessage[];
  status: ChatStatus;
  onSuggestion: (text: string) => void;
};

function getMessageText(message: UIMessage) {
  return message.parts
    .filter((part): part is TextUIPart => part.type === "text")
    .map((part) => part.text)
    .join("");
}

function TypingIndicator({ label }: { label: string }) {
  return (
    <Box
      role="status"
      aria-label={label}
      sx={{
        display: "flex",
        alignItems: "center",
        gap: 0.75,
        bgcolor: "action.hover",
        borderRadius: 2,
        borderTopLeftRadius: 0.5,
        px: 1.75,
        py: 1.75,
      }}
    >
      {[0, 1, 2].map((index) => (
        <Box
          key={index}
          aria-hidden
          sx={{
            width: 6,
            height: 6,
            borderRadius: "50%",
            bgcolor: "text.secondary",
            animation: `${dotPulse} 1.2s ease-in-out ${index * 0.15}s infinite`,
            "@media (prefers-reduced-motion: reduce)": {
              animation: "none",
            },
          }}
        />
      ))}
    </Box>
  );
}

export function MessageList({
  messages,
  status,
  onSuggestion,
}: MessageListProps) {
  const t = useTranslations("Chat");
  const scrollRef = useRef<HTMLDivElement>(null);
  const shouldAutoScrollRef = useRef(true);

  useEffect(() => {
    const lastMessage = messages.at(-1);
    if (lastMessage?.role === "user") {
      shouldAutoScrollRef.current = true;
    }

    const container = scrollRef.current;
    if (!container || !shouldAutoScrollRef.current) {
      return;
    }

    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;

    container.scrollTo({
      top: container.scrollHeight,
      behavior:
        prefersReducedMotion || status === "streaming" ? "auto" : "smooth",
    });
  }, [messages, status]);

  const handleScroll = () => {
    const container = scrollRef.current;
    if (!container) {
      return;
    }

    const distanceFromBottom =
      container.scrollHeight - container.scrollTop - container.clientHeight;
    shouldAutoScrollRef.current = distanceFromBottom < 96;
  };

  return (
    <Box
      ref={scrollRef}
      onScroll={handleScroll}
      sx={{
        flex: 1,
        minHeight: 0,
        overflowY: "auto",
        overscrollBehavior: "contain",
        scrollbarGutter: "stable",
        px: { xs: 2, sm: 3 },
        py: 2.5,
      }}
    >
      <Box
        role="log"
        aria-live="polite"
        aria-relevant="additions text"
        aria-label={t("transcriptLabel")}
      >
        <Stack
          component="ol"
          spacing={1.5}
          sx={{ listStyle: "none", m: 0, p: 0 }}
        >
          <Box component="li" sx={{ display: "flex" }}>
            <MessageBubble from="assistant">{t("greeting")}</MessageBubble>
          </Box>

          {messages.length === 0 && (
            <Box component="li" sx={{ pt: 1 }}>
              <Stack spacing={1}>
                <Typography variant="caption" color="text.secondary">
                  {t("suggestions.label")}
                </Typography>
                <Stack
                  direction="row"
                  useFlexGap
                  spacing={1}
                  sx={{ flexWrap: "wrap" }}
                >
                  <Chip
                    label={t("suggestions.buy")}
                    variant="outlined"
                    size="small"
                    onClick={() => onSuggestion(t("suggestions.buy"))}
                  />
                  <Chip
                    label={t("suggestions.budget")}
                    variant="outlined"
                    size="small"
                    onClick={() => onSuggestion(t("suggestions.budget"))}
                  />
                  <Chip
                    label={t("suggestions.family")}
                    variant="outlined"
                    size="small"
                    onClick={() => onSuggestion(t("suggestions.family"))}
                  />
                </Stack>
              </Stack>
            </Box>
          )}

          {messages.map((message) => {
            const text = getMessageText(message);
            if (!text) {
              return null;
            }

            return (
              <Box component="li" key={message.id} sx={{ display: "flex" }}>
                <MessageBubble
                  from={message.role === "user" ? "user" : "assistant"}
                >
                  {text}
                </MessageBubble>
              </Box>
            );
          })}

          {status === "submitted" && (
            <Box component="li" sx={{ display: "flex" }}>
              <TypingIndicator label={t("typing")} />
            </Box>
          )}
        </Stack>
      </Box>
    </Box>
  );
}
