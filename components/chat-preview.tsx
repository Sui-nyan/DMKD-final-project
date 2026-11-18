import ChatBubbleOutlineRoundedIcon from "@mui/icons-material/ChatBubbleOutlineRounded";
import SmartToyOutlinedIcon from "@mui/icons-material/SmartToyOutlined";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";

export type ChatPreviewProps = {
  assistantName: string;
  status: string;
  greeting: string;
  followUp: string;
  sampleAnswer: string;
  inputPlaceholder: string;
};

function MessageBubble({
  children,
  from,
}: {
  children: string;
  from: "assistant" | "user";
}) {
  const isFromUser = from === "user";

  return (
    <Box
      sx={{
        alignSelf: isFromUser ? "flex-end" : "flex-start",
        maxWidth: "85%",
        borderRadius: 2,
        borderTopLeftRadius: isFromUser ? 2 : 0.5,
        borderBottomRightRadius: isFromUser ? 0.5 : 2,
        bgcolor: isFromUser ? "primary.main" : "action.hover",
        color: isFromUser ? "primary.contrastText" : "text.primary",
        px: 1.75,
        py: 1.25,
      }}
    >
      <Typography variant="body2">{children}</Typography>
    </Box>
  );
}

/**
 * Static mock of the assistant conversation. It only renders the shell; the
 * live chat is wired up in a later milestone.
 */
export function ChatPreview({
  assistantName,
  status,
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

        <Box>
          <Typography variant="body2" sx={{ fontWeight: 600 }}>
            {assistantName}
          </Typography>
          <Stack direction="row" spacing={0.75} sx={{ alignItems: "center" }}>
            <Box
              sx={{
                width: 6,
                height: 6,
                flexShrink: 0,
                borderRadius: "50%",
                bgcolor: "success.main",
              }}
            />
            <Typography variant="caption" color="text.secondary">
              {status}
            </Typography>
          </Stack>
        </Box>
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
