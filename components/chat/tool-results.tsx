"use client";

import { getToolName, isToolUIPart, type UIMessage } from "ai";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import type { AppLocale } from "@/i18n/routing";
import { searchHousingOutputSchema } from "@/lib/agent/tools/schemas";

import { PropertyCard } from "./property-card";
import { TourResults, tourToolNames } from "./tour-results";

export type ToolResultsProps = {
  message: UIMessage;
  locale: AppLocale;
};

/**
 * Renders successful search_housing outputs as property cards, then any tour
 * output from the same message. Every payload is validated at runtime so a
 * provider change cannot crash the chat UI.
 */
export function ToolResults({ message, locale }: ToolResultsProps) {
  const t = useTranslations("Chat.tools");

  const groups = message.parts.flatMap((part) => {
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

  const hasTourOutput = message.parts.some(
    (part) =>
      isToolUIPart(part) &&
      part.state === "output-available" &&
      tourToolNames.has(getToolName(part)),
  );

  if (groups.length === 0 && !hasTourOutput) {
    return null;
  }

  return (
    <Stack spacing={1.5} sx={{ width: "100%" }}>
      {groups.map((group) => (
        <Stack key={group.key} spacing={1}>
          <Typography variant="caption" color="text.secondary">
            {t("resultsLabel")}
          </Typography>
          {group.items.map((item) => (
            <PropertyCard key={item.id} item={item} locale={locale} />
          ))}
        </Stack>
      ))}
      <TourResults message={message} locale={locale} />
    </Stack>
  );
}
