import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

export type MessageBubbleProps = {
  children: string;
  from: "assistant" | "user";
};

export function MessageBubble({ children, from }: MessageBubbleProps) {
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
      <Typography
        variant="body2"
        sx={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}
      >
        {children}
      </Typography>
    </Box>
  );
}
