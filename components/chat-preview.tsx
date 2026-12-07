import ChatBubbleOutlineRoundedIcon from "@mui/icons-material/ChatBubbleOutlineRounded";
import SmartToyOutlinedIcon from "@mui/icons-material/SmartToyOutlined";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";

import { MessageBubble } from "@/components/chat/message-bubble";

export type ChatPreviewProps = {
  assistantName: string;
  greeting: string;
  followUp: string;
  sampleAnswer: string;
  inputPlaceholder: string;
};

/**
 * Static mock of the assistant conversation. The live chat lives at /chat.
 */
export function ChatPreview({
  assistantName,
  greeting,
  followUp,
  sampleAnswer,
  inputPlaceholder,
}: ChatPreviewProps) {
  return (
    <Paper
      component="section"
      aria-label={assistantName}
      variant="outlined"
      sx={{ overflow: "hidden", borderRadius: 4, boxShadow: 1 }}
    >
      <Stack
        direction="row"
        spacing={1.5}
        sx={{
          alignItems: "center",
          borderBottom: 1,
          borderColor: "divider",
          px: 2,
          py: 1.5,
        }}
      >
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

        <Typography variant="body2" sx={{ fontWeight: 600 }}>
          {assistantName}
        </Typography>
      </Stack>

      <Stack spacing={1.5} sx={{ px: 2, py: 2.5 }}>
        <MessageBubble from="assistant">{greeting}</MessageBubble>
        <MessageBubble from="assistant">{followUp}</MessageBubble>
        <MessageBubble from="user">{sampleAnswer}</MessageBubble>
      </Stack>

      <Box sx={{ borderTop: 1, borderColor: "divider", px: 2, py: 2 }}>
        <Stack
          direction="row"
          spacing={1}
          sx={{
            alignItems: "center",
            border: 1,
            borderStyle: "dashed",
            borderColor: "divider",
            borderRadius: 1.5,
            bgcolor: "action.hover",
            px: 1.5,
            py: 1.25,
            color: "text.secondary",
          }}
        >
          <ChatBubbleOutlineRoundedIcon fontSize="small" />
          <Typography variant="body2">{inputPlaceholder}</Typography>
        </Stack>
      </Box>
    </Paper>
  );
}
