"use client";

import type { FormEvent, KeyboardEvent } from "react";
import { useRef, useState } from "react";
import SendRoundedIcon from "@mui/icons-material/SendRounded";
import StopRoundedIcon from "@mui/icons-material/StopRounded";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

export type ChatComposerProps = {
  isBusy: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
};

export function ChatComposer({ isBusy, onSend, onStop }: ChatComposerProps) {
  const t = useTranslations("Chat");
  const [input, setInput] = useState("");
  const isComposingRef = useRef(false);

  const canSend = input.trim().length > 0 && !isBusy;

  const submit = () => {
    if (!canSend) {
      return;
    }

    onSend(input.trim());
    setInput("");
  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    submit();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key !== "Enter" || event.shiftKey) {
      return;
    }

    // Do not submit while an IME is composing, e.g. when typing Chinese.
    if (isComposingRef.current || event.nativeEvent.isComposing) {
      return;
    }

    event.preventDefault();
    submit();
  };

  return (
    <Box
      component="form"
      onSubmit={handleSubmit}
      sx={{
        borderTop: 1,
        borderColor: "divider",
        px: 2,
        py: 1.5,
        pb: "calc(12px + env(safe-area-inset-bottom))",
        flexShrink: 0,
        bgcolor: "background.paper",
      }}
    >
      <Stack direction="row" spacing={1} sx={{ alignItems: "flex-end" }}>
        <TextField
          value={input}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={handleKeyDown}
          onCompositionStart={() => {
            isComposingRef.current = true;
          }}
          onCompositionEnd={() => {
            isComposingRef.current = false;
          }}
          placeholder={t("composer.placeholder")}
          size="small"
          fullWidth
          multiline
          minRows={1}
          maxRows={6}
          slotProps={{
            htmlInput: {
              maxLength: 2000,
              "aria-label": t("composer.label"),
            },
          }}
        />

        <IconButton
          type={isBusy ? "button" : "submit"}
          aria-label={isBusy ? t("composer.stop") : t("composer.send")}
          onClick={isBusy ? onStop : undefined}
          disabled={!isBusy && !canSend}
          sx={{
            flexShrink: 0,
            bgcolor: isBusy ? "action.selected" : "primary.main",
            color: isBusy ? "text.primary" : "primary.contrastText",
            "&:hover": {
              bgcolor: isBusy ? "action.selected" : "primary.dark",
            },
            "&.Mui-disabled": {
              bgcolor: "action.disabledBackground",
              color: "action.disabled",
            },
          }}
        >
          {isBusy ? (
            <StopRoundedIcon fontSize="small" />
          ) : (
            <SendRoundedIcon fontSize="small" />
          )}
        </IconButton>
      </Stack>

      <Typography
        variant="caption"
        color="text.secondary"
        sx={{ display: { xs: "none", sm: "block" }, mt: 1, px: 0.5 }}
      >
        {t("composer.hint")}
      </Typography>
    </Box>
  );
}
