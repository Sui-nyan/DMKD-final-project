"use client";

import { getToolName, isToolUIPart, type UIMessage } from "ai";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import type { AppLocale } from "@/i18n/routing";
import {
  recommendHousingOutputSchema,
  searchHousingOutputSchema,
} from "@/lib/agent/tools/schemas";
import type { KgCandidate } from "@/lib/kg/port";
import type { TourSlug } from "@/lib/kg/showrooms";

import { CriteriaSnapshot } from "./criteria-snapshot";
import {
  KgResultCard,
  extractKgPresentations,
} from "./kg-result-card";
import { PropertyCard } from "./property-card";
import { getTourBlocks, TourResults } from "./tour-results";

export type ToolResultsProps = {
  message: UIMessage;
  locale: AppLocale;
  chatId: string;
  tourSlug?: TourSlug;
  activeSelectionTurnId: string | null;
  isBusy: boolean;
  onSelectCandidate?: (turnId: string, candidate: KgCandidate) => void;
};

/**
 * Renders recommendation output and legacy search results as property cards,
 * tour tool outputs and KG presentations as authoritative KG cards. Every
 * payload is validated at runtime so a provider change cannot crash the chat UI.
 */
export function ToolResults({
  message,
  locale,
  chatId,
  tourSlug,
  activeSelectionTurnId,
  isBusy,
  onSelectCandidate,
}: ToolResultsProps) {
  const t = useTranslations("Chat.tools");

  const recommendationGroups = message.parts.flatMap((part) => {
    if (!isToolUIPart(part) || getToolName(part) !== "recommend_housing") {
      return [];
    }

    if (part.state !== "output-available") {
      return [];
    }

    const parsed = recommendHousingOutputSchema.safeParse(part.output);
    if (!parsed.success) {
      return [];
    }

    return [{ key: part.toolCallId, result: parsed.data }];
  });

  // Old tab-scoped transcripts can still contain the removed search tool.
  const legacyGroups = message.parts.flatMap((part) => {
    if (!isToolUIPart(part) || getToolName(part) !== "search_housing") {
      return [];
    }

    if (part.state !== "output-available") {
      return [];
    }

    const parsed = searchHousingOutputSchema.safeParse(part.output);
    if (!parsed.success || parsed.data.items.length === 0) {
      return [];
    }

    return [{ key: part.toolCallId, items: parsed.data.items }];
  });

  const tourBlocks = getTourBlocks(message);
  const kgResults = extractKgPresentations(message);

  if (
    recommendationGroups.length === 0 &&
    legacyGroups.length === 0 &&
    tourBlocks.length === 0 &&
    kgResults.length === 0
  ) {
    return null;
  }

  return (
    <Stack spacing={1.5} sx={{ width: "100%" }}>
      {recommendationGroups.map(({ key, result }) => {
        if (!result.available) {
          return (
            <Stack key={key} spacing={0.5}>
              {result.criteria && (
                <CriteriaSnapshot criteria={result.criteria} locale={locale} />
              )}
              <Typography variant="caption" color="text.secondary">
                {t("recommendationUnavailable")}
              </Typography>
            </Stack>
          );
        }

        if (result.items.length === 0) {
          return (
            <Stack key={key} spacing={0.5}>
              {result.criteria && (
                <CriteriaSnapshot criteria={result.criteria} locale={locale} />
              )}
              <Typography variant="caption" color="text.secondary">
                {t("recommendationEmpty")}
              </Typography>
            </Stack>
          );
        }

        const matches = result.items.filter((item) => item.tier === "match");
        const nearMatches = result.items.filter((item) => item.tier === "near");

        return (
          <Stack key={key} spacing={1}>
            {result.criteria && (
              <CriteriaSnapshot criteria={result.criteria} locale={locale} />
            )}
            {matches.length > 0 && (
              <Typography variant="caption" color="text.secondary">
                {result.totalEligible > matches.length
                  ? t("showingMatches", {
                      shown: matches.length,
                      total: result.totalEligible,
                    })
                  : t("bestMatchesLabel")}
              </Typography>
            )}
            {matches.map((item) => (
              <PropertyCard
                key={item.option.id}
                item={item.option}
                locale={locale}
                rank={item.rank}
                reasons={item.reasons}
              />
            ))}

            {nearMatches.length > 0 && (
              <Typography
                variant="caption"
                color="text.secondary"
                sx={{ pt: matches.length > 0 ? 0.5 : 0 }}
              >
                {t("nearMatchesLabel")}
              </Typography>
            )}
            {nearMatches.map((item) => (
              <PropertyCard
                key={item.option.id}
                item={item.option}
                locale={locale}
                rank={item.rank}
                rankKind="near"
                reasons={item.reasons}
              />
            ))}
          </Stack>
        );
      })}

      {legacyGroups.map((group) => (
        <Stack key={group.key} spacing={1}>
          <Typography variant="caption" color="text.secondary">
            {t("resultsLabel")}
          </Typography>
          {group.items.map((item) => (
            <PropertyCard key={item.id} item={item} locale={locale} />
          ))}
        </Stack>
      ))}

      <TourResults message={message} locale={locale} blocks={tourBlocks} />

      {kgResults.map((result) => (
        <KgResultCard
          key={result.key}
          presentation={result.presentation}
          locale={locale}
          chatId={chatId}
          tourSlug={tourSlug}
          isSelectionActive={
            Boolean(result.presentation.selectionTurnId) &&
            result.presentation.selectionTurnId === activeSelectionTurnId
          }
          isBusy={isBusy}
          onSelectCandidate={onSelectCandidate}
        />
      ))}
    </Stack>
  );
}
