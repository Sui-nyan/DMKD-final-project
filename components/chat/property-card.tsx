"use client";

import { listingTourUrl } from "@/lib/housing/tour-url";

import OpenInNewRoundedIcon from "@mui/icons-material/OpenInNewRounded";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import type { AppLocale } from "@/i18n/routing";
import type {
  RecommendationReason,
  ToolHousingOption,
} from "@/lib/agent/tools/schemas";
import type { HousingFeature } from "@/lib/housing/port";

import { pickLocalizedText } from "./localized-text";

function formatPrice(
  price: ToolHousingOption["price"],
  locale: AppLocale,
  perMonthLabel: string,
) {
  if (!price) {
    return null;
  }

  const currency = price.currency || "TWD";
  // zh-TW formats TWD as a bare "$", which reads as USD; en-US gives NT$.
  const formatLocale =
    locale === "zh-TW" && currency !== "TWD" ? "zh-TW" : "en-US";

  const formatted = new Intl.NumberFormat(formatLocale, {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(price.amount);

  return price.period === "month" ? `${formatted} ${perMonthLabel}` : formatted;
}

const featureLabels = {
  parking: "feature.parking",
  elevator: "feature.elevator",
  balcony: "feature.balcony",
  renovated: "feature.renovated",
  furnished: "feature.furnished",
  petFriendly: "feature.petFriendly",
  nearMrt: "feature.nearMrt",
} as const satisfies Record<HousingFeature, string>;

const reasonKeys = {
  availability: {
    matched: "reason.availability.matched",
    unmet: "reason.availability.unmet",
    unverified: "reason.availability.unverified",
  },
  intent: {
    matched: "reason.intent.matched",
    unmet: "reason.intent.unmet",
    unverified: "reason.intent.unverified",
  },
  budget: {
    matched: "reason.budget.matched",
    unmet: "reason.budget.unmet",
    unverified: "reason.budget.unverified",
  },
  location: {
    matched: "reason.location.matched",
    unmet: "reason.location.unmet",
    unverified: "reason.location.unverified",
  },
  bedrooms: {
    matched: "reason.bedrooms.matched",
    unmet: "reason.bedrooms.unmet",
    unverified: "reason.bedrooms.unverified",
  },
  bathrooms: {
    matched: "reason.bathrooms.matched",
    unmet: "reason.bathrooms.unmet",
    unverified: "reason.bathrooms.unverified",
  },
  area: {
    matched: "reason.area.matched",
    unmet: "reason.area.unmet",
    unverified: "reason.area.unverified",
  },
} as const;

const featureReasonKeys = {
  matched: "reason.feature.matched",
  unmet: "reason.feature.unmet",
  unverified: "reason.feature.unverified",
} as const;

export type PropertyCardProps = {
  item: ToolHousingOption;
  locale: AppLocale;
  rank?: number;
  rankKind?: "match" | "near";
  reasons?: RecommendationReason[];
};

export function PropertyCard({
  item,
  locale,
  rank,
  rankKind = "match",
  reasons,
}: PropertyCardProps) {
  const t = useTranslations("Chat.tools");
  const title = pickLocalizedText(item.title, locale);
  const price = formatPrice(item.price, locale, t("perMonth"));
  const attributes = Object.entries(item.attributes ?? {}).slice(0, 5);
  const shownReasons = (() => {
    const tradeoffs = (reasons ?? []).filter(
      (reason) => reason.status !== "matched",
    );
    const positives = (reasons ?? []).filter(
      (reason) => reason.status === "matched",
    );
    return [...tradeoffs.slice(0, 4), ...positives].slice(0, 6);
  })();

  function reasonLabel(reason: RecommendationReason) {
    if (reason.code === "feature") {
      if (!reason.feature) {
        return null;
      }
      return t(featureReasonKeys[reason.status], {
        feature: t(featureLabels[reason.feature]),
      });
    }

    return t(reasonKeys[reason.code][reason.status]);
  }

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
          <Stack spacing={0.25} sx={{ minWidth: 0 }}>
            {rank !== undefined && (
              <Typography
                variant="caption"
                color="text.secondary"
                sx={{ fontWeight: 600 }}
              >
                {rankKind === "near"
                  ? t("nearRank", { rank })
                  : t("recommendationRank", { rank })}
              </Typography>
            )}
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              {title}
            </Typography>
          </Stack>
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

        {shownReasons.length > 0 && (
          <Stack direction="row" useFlexGap spacing={0.75} sx={{ flexWrap: "wrap" }}>
            {shownReasons.map((reason, index) => {
              const label = reasonLabel(reason);
              if (!label) {
                return null;
              }

              return (
                <Chip
                  key={`${reason.code}-${reason.feature ?? "value"}-${index}`}
                  label={label}
                  size="small"
                  color={
                    reason.status === "matched"
                      ? "success"
                      : reason.status === "unmet"
                        ? "error"
                        : "warning"
                  }
                  variant="outlined"
                />
              );
            })}
          </Stack>
        )}

        {item.tourUrl && (
          <Box>
            <Button
              component="a"
              href={listingTourUrl(item.tourUrl, locale)}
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
