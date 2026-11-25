import type { ReactNode } from "react";
import Box from "@mui/material/Box";

import { SiteHeader } from "@/components/site-header";

export default function ChatLayout({ children }: { children: ReactNode }) {
  return (
    <Box
      sx={{
        height: "100dvh",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      <Box sx={{ flexShrink: 0 }}>
        <SiteHeader />
      </Box>
      <Box component="main" sx={{ flex: 1, minHeight: 0, display: "flex" }}>
        {children}
      </Box>
    </Box>
  );
}
