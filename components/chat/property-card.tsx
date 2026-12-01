"use client";

import OpenInNewRoundedIcon from "@mui/icons-material/OpenInNewRounded";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import type { AppLocale } from "@/i18n/routing";
import type { ToolHousingOption } from "@/lib/agent/tools/schemas";

function pickLocalizedText(
  value: ToolHousingOption["title"],
  locale: AppLocale,
) {
  if (typeof value === "string") {
    return value;
  }

  const order = locale === "zh-TW" ? ["zh-TW", "en"] : ["en", "zh-TW"];
  for (const key of order) {
    const text = value[key];
    if (text) {
      return text;
    }
  }

  return Object.values(value)[0] ?? "";
}

function formatPrice(
  price: ToolHousingOption["price"],
  locale: AppLocale,
  perMonthLabel: string,
) {
  if (!price) {
    return null;
  }

  const formatted = new Intl.NumberFormat(
    locale === "zh-TW" ? "zh-TW" : "en-US",
    {
      style: "currency",
      currency: price.currency || "TWD",
      maximumFractionDigits: 0,
    },
  ).format(price.amount);

  return price.period === "month" ? `${formatted} ${perMonthLabel}` : formatted;
}

export type PropertyCardProps = {
  item: ToolHousingOption;
  locale: AppLocale;
};

export function PropertyCard({ item, locale }: PropertyCardProps) {
  const t = useTranslations("Chat.tools");
  const title = pickLocalizedText(item.title, locale);
  const price = formatPrice(item.price, locale, t("perMonth"));
  const attributes = Object.entries(item.attributes ?? {}).slice(0, 5);

  return (
    <Box
      sx={{
        width: "100%",
        maxWidth: 520,
        border: 1,
        borderColor: "divider",
        borderRadius: 3,
        bgcolor: "background.paper",
        p: 2,
      }}
    >
      <Stack spacing={1}>
        <Stack
          direction="row"
          spacing={1}
          sx={{ alignItems: "flex-start", justifyContent: "space-between" }}
        >
          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
            {title}
          </Typography>
          {price && (
            <Typography
              variant="subtitle2"
              color="primary"
              sx={{ flexShrink: 0, fontWeight: 600 }}
            >
              {price}
            </Typography>
          )}
        </Stack>

        {item.location && (
          <Typography variant="caption" color="text.secondary">
            {item.location}
          </Typography>
        )}

        {item.summary && (
          <Typography variant="body2" color="text.secondary">
            {item.summary}
          </Typography>
        )}

        {attributes.length > 0 && (
          <Stack direction="row" useFlexGap spacing={0.75} sx={{ flexWrap: "wrap" }}>
            {attributes.map(([key, value]) => (
              <Chip
                key={key}
                label={`${key.replace(/([A-Z])/g, " $1")}: ${String(value)}`}
                size="small"
                variant="outlined"
              />
            ))}
          </Stack>
        )}

        {item.tourUrl && (
          <Box>
            <Button
              component="a"
              href={item.tourUrl}
              target="_blank"
              rel="noreferrer"
              size="small"
              variant="outlined"
              endIcon={<OpenInNewRoundedIcon />}
            >
              {t("viewTour")}
            </Button>
          </Box>
        )}
      </Stack>
    </Box>
  );
}
