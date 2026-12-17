"use client";

import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import type { AppLocale } from "@/i18n/routing";
import type { RecommendationCriteriaSnapshot } from "@/lib/agent/tools/schemas";
import type { HousingFeature, HousingPriceInclusion } from "@/lib/housing/port";

const intentKeys = {
  buy: "criteria.intent.buy",
  rent: "criteria.intent.rent",
} as const satisfies Record<NonNullable<RecommendationCriteriaSnapshot["intent"]>, string>;

const periodKeys = {
  month: "criteria.period.month",
  total: "criteria.period.total",
} as const satisfies Record<"month" | "total", string>;

const inclusionKeys = {
  managementFee: "criteria.includesItem.managementFee",
  utilities: "criteria.includesItem.utilities",
  parking: "criteria.includesItem.parking",
} as const satisfies Record<HousingPriceInclusion, string>;

const featureKeys = {
  parking: "feature.parking",
  elevator: "feature.elevator",
  balcony: "feature.balcony",
  renovated: "feature.renovated",
  furnished: "feature.furnished",
  petFriendly: "feature.petFriendly",
  nearMrt: "feature.nearMrt",
} as const satisfies Record<HousingFeature, string>;

function formatTwd(amount: number, locale: AppLocale) {
  // zh-TW renders TWD as "$", which reads as USD; en-US gives NT$.
  return new Intl.NumberFormat(locale === "zh-TW" ? "en-US" : locale, {
    style: "currency",
    currency: "TWD",
    maximumFractionDigits: 0,
  }).format(amount);
}

/**
 * Labels a shortlist with the criteria snapshot it evaluated, so a later
 * refinement in the same conversation is visibly a new result.
 */
export function CriteriaSnapshot({
  criteria,
  locale,
}: {
  criteria: RecommendationCriteriaSnapshot;
  locale: AppLocale;
}) {
  const t = useTranslations("Chat.tools");
  const parts: string[] = [];

  if (criteria.intent) {
    parts.push(t(intentKeys[criteria.intent]));
  }

  if (criteria.budget) {
    const { min, max, period, includes } = criteria.budget;
    if (min !== undefined && max !== undefined) {
      parts.push(
        t("criteria.budgetRange", {
          min: formatTwd(min, locale),
          max: formatTwd(max, locale),
        }),
      );
    } else if (max !== undefined) {
      parts.push(t("criteria.budgetMax", { max: formatTwd(max, locale) }));
    } else if (min !== undefined) {
      parts.push(t("criteria.budgetMin", { min: formatTwd(min, locale) }));
    }
    parts.push(t(periodKeys[period]));
    if (includes && includes.length > 0) {
      parts.push(
        t("criteria.includes", {
          items: includes.map((item) => t(inclusionKeys[item])).join(", "),
        }),
      );
    }
  }

  if (criteria.locations && criteria.locations.length > 0) {
    parts.push(t("criteria.locations", { locations: criteria.locations.join(", ") }));
  }
  if (criteria.minBedrooms !== undefined) {
    parts.push(t("criteria.bedrooms", { count: criteria.minBedrooms }));
  }
  if (criteria.minBathrooms !== undefined) {
    parts.push(t("criteria.bathrooms", { count: criteria.minBathrooms }));
  }
  if (criteria.minAreaSquareFeet !== undefined) {
    parts.push(
      t("criteria.area", {
        area: new Intl.NumberFormat(locale).format(criteria.minAreaSquareFeet),
      }),
    );
  }
  if (criteria.mustHave && criteria.mustHave.length > 0) {
    parts.push(
      t("criteria.mustHave", {
        items: criteria.mustHave.map((feature) => t(featureKeys[feature])).join(", "),
      }),
    );
  }
  if (criteria.prefer && criteria.prefer.length > 0) {
    parts.push(
      t("criteria.prefer", {
        items: criteria.prefer.map((feature) => t(featureKeys[feature])).join(", "),
      }),
    );
  }

  return (
    <Box sx={{ maxWidth: 520 }}>
      <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
        {t("criteria.label", {
          summary: parts.length > 0 ? parts.join(" · ") : t("criteria.empty"),
        })}
      </Typography>
    </Box>
  );
}
