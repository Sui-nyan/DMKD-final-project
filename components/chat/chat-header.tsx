"use client";

import AddCommentOutlinedIcon from "@mui/icons-material/AddCommentOutlined";
import CloseRoundedIcon from "@mui/icons-material/CloseRounded";
import SmartToyOutlinedIcon from "@mui/icons-material/SmartToyOutlined";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

export type ChatHeaderProps = {
  onNewConversation: () => void;
  onClose?: () => void;
};

export function ChatHeader({ onNewConversation, onClose }: ChatHeaderProps) {
  const t = useTranslations("Chat");

  return (
    <Stack
      direction="row"
      spacing={1.5}
      sx={{
        alignItems: "center",
        justifyContent: "space-between",
        borderBottom: 1,
        borderColor: "divider",
        px: 2,
        py: 1.5,
        flexShrink: 0,
      }}
    >
      <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
        <Avatar
          sx={{
            width: 36,
            height: 36,
            bgcolor: "primary.main",
            color: "primary.contrastText",
          }}
        >
          <SmartToyOutlinedIcon fontSize="small" />
        </Avatar>

        <Box>
          <Typography variant="body2" sx={{ fontWeight: 600 }}>
            {t("assistantName")}
          </Typography>
        </Box>
      </Stack>

      <Stack direction="row" spacing={0.5}>
        <Tooltip title={t("newConversation")}>
          <IconButton
            aria-label={t("newConversation")}
            onClick={onNewConversation}
            size="small"
          >
            <AddCommentOutlinedIcon fontSize="small" />
          </IconButton>
        </Tooltip>
        {onClose && (
          <Tooltip title={t("closeAssistant")}>
            <IconButton
              aria-label={t("closeAssistant")}
              onClick={onClose}
              size="small"
            >
              <CloseRoundedIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        )}
      </Stack>
    </Stack>
  );
}
