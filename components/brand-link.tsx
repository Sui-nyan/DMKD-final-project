"use client";

import AutoAwesomeOutlinedIcon from "@mui/icons-material/AutoAwesomeOutlined";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

import { Link } from "@/i18n/navigation";

export function BrandLink({ brand, tagline }: { brand: string; tagline: string }) {
  return (
    <Box
      component={Link}
      href="/"
      sx={{
        display: "flex",
        alignItems: "center",
        gap: 1.25,
        color: "inherit",
        textDecoration: "none",
      }}
    >
      <Avatar
        variant="rounded"
        sx={{
          width: 36,
          height: 36,
          borderRadius: 1.5,
          bgcolor: "primary.main",
          color: "primary.contrastText",
        }}
      >
        <AutoAwesomeOutlinedIcon fontSize="small" />
      </Avatar>

      <Box sx={{ display: "flex", flexDirection: "column", lineHeight: 1.2 }}>
        <Typography variant="body2" sx={{ fontWeight: 600 }}>
          {brand}
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {tagline}
        </Typography>
      </Box>
    </Box>
  );
}
