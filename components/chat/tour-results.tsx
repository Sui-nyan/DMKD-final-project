"use client";

import { listingTourUrl } from "@/lib/housing/tour-url";

import OpenInNewRoundedIcon from "@mui/icons-material/OpenInNewRounded";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { getToolName, isToolUIPart, type UIMessage } from "ai";
import { useTranslations } from "next-intl";
import type { ReactNode } from "react";

import type { AppLocale } from "@/i18n/routing";
import {
  findTourMarkerOutputSchema,
  getPropertyTourOutputSchema,
  getTourMarkerOutputSchema,
  tourMarkersOutputSchema,
  type ToolTourMarker,
  type ToolTourPanoramaSummary,
} from "@/lib/agent/tools/schemas";

import { pickLocalizedText } from "./localized-text";

const tourToolNames = new Set([
  "get_property_tour",
  "list_tour_markers",
  "find_tour_marker",
  "get_tour_marker",
]);

/** A validated payload from one tour tool call, ready to render. */
export type TourBlock =
  | {
      kind: "tour";
      key: string;
      url: string;
      panoramas: ToolTourPanoramaSummary[];
    }
  | { kind: "markers"; key: string; markers: ToolTourMarker[] }
  | { kind: "matches"; key: string; matches: ToolTourMarker[] }
  | { kind: "marker"; key: string; marker: ToolTourMarker };

export type TourResultsProps = {
  message: UIMessage;
  locale: AppLocale;
  blocks?: TourBlock[];
};

/**
 * Validate every tour payload before rendering: a scene backend change must not
 * be able to crash the chat UI. `tool-results.tsx` reuses the list to decide
 * whether the message has anything to show at all.
 */
export function getTourBlocks(message: UIMessage): TourBlock[] {
  return message.parts.flatMap((part): TourBlock[] => {
    if (!isToolUIPart(part) || part.state !== "output-available") {
      return [];
    }

    const toolName = getToolName(part);
    if (!tourToolNames.has(toolName)) {
      return [];
    }

    if (toolName === "get_property_tour") {
      const parsed = getPropertyTourOutputSchema.safeParse(part.output);
      if (!parsed.success || !parsed.data.tour) {
        return [];
      }

      return [
        {
          kind: "tour",
          key: part.toolCallId,
          url: parsed.data.tour.url,
          panoramas: parsed.data.panoramas,
        },
      ];
    }

    if (toolName === "list_tour_markers") {
      const parsed = tourMarkersOutputSchema.safeParse(part.output);
      if (!parsed.success || parsed.data.markers.length === 0) {
        return [];
      }

      return [
        { kind: "markers", key: part.toolCallId, markers: parsed.data.markers },
      ];
    }

    if (toolName === "find_tour_marker") {
      const parsed = findTourMarkerOutputSchema.safeParse(part.output);
      if (!parsed.success || parsed.data.matches.length === 0) {
        return [];
      }

      return [
        { kind: "matches", key: part.toolCallId, matches: parsed.data.matches },
      ];
    }

    const parsed = getTourMarkerOutputSchema.safeParse(part.output);
    if (!parsed.success || !parsed.data.marker) {
      return [];
    }

    return [{ kind: "marker", key: part.toolCallId, marker: parsed.data.marker }];
  });
}

function TourCard({ children }: { children: ReactNode }) {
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
      {children}
    </Box>
  );
}

function TourLinkCard({
  url,
  panoramas,
  locale,
}: {
  url: string;
  panoramas: ToolTourPanoramaSummary[];
  locale: AppLocale;
}) {
  const t = useTranslations("Chat.tools");

  return (
    <TourCard>
      <Stack spacing={1}>
        <Button
          component="a"
          href={listingTourUrl(url, locale)}
          target="_blank"
          rel="noreferrer"
          size="small"
          variant="outlined"
          endIcon={<OpenInNewRoundedIcon />}
          sx={{ alignSelf: "flex-start" }}
        >
          {t("viewTour")}
        </Button>

        {panoramas.length > 0 && (
          <Stack spacing={0.75}>
            <Typography variant="caption" color="text.secondary">
              {t("scenesLabel")}
            </Typography>
            <Stack
              direction="row"
              useFlexGap
              spacing={0.75}
              sx={{ flexWrap: "wrap" }}
            >
              {panoramas.map((panorama) => (
                <Chip
                  key={panorama.id}
                  size="small"
                  variant="outlined"
                  label={`${pickLocalizedText(panorama.name, locale)} (${panorama.markerCount})`}
                />
              ))}
            </Stack>
          </Stack>
        )}
      </Stack>
    </TourCard>
  );
}

function MarkerCard({
  marker,
  locale,
}: {
  marker: ToolTourMarker;
  locale: AppLocale;
}) {
  const t = useTranslations("Chat.tools");

  /** Category codes are language-neutral; unknown codes stay as they are. */
  const categoryLabel = (code: string) => {
    switch (code) {
      case "Living room":
        return t("categories.livingRoom");
      case "Kitchen":
        return t("categories.kitchen");
      case "Bedroom":
        return t("categories.bedroom");
      case "Bathroom":
        return t("categories.bathroom");
      case "Window":
        return t("categories.window");
      case "Storage":
        return t("categories.storage");
      case "Appliance":
        return t("categories.appliance");
      default:
        return code;
    }
  };

  return (
    <Box
      sx={{
        width: "100%",
        border: 1,
        borderColor: "divider",
        borderRadius: 2,
        bgcolor: "background.paper",
        p: 1.5,
      }}
    >
      <Stack spacing={0.75}>
        <Stack
          direction="row"
          spacing={1}
          sx={{ alignItems: "flex-start", justifyContent: "space-between" }}
        >
          <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
            {pickLocalizedText(marker.name, locale)}
          </Typography>
          <Typography
            variant="caption"
            color="text.secondary"
            sx={{ flexShrink: 0 }}
          >
            {pickLocalizedText(marker.panoramaName, locale)}
          </Typography>
        </Stack>

        {marker.description && (
          <Typography variant="body2" color="text.secondary">
            {pickLocalizedText(marker.description, locale)}
          </Typography>
        )}

        {marker.category && marker.category.length > 0 && (
          <Stack
            direction="row"
            useFlexGap
            spacing={0.5}
            sx={{ flexWrap: "wrap" }}
          >
            {marker.category.map((category) => (
              <Chip
                key={category}
                label={categoryLabel(category)}
                size="small"
                variant="outlined"
              />
            ))}
          </Stack>
        )}
      </Stack>
    </Box>
  );
}

/** Renders the validated tour tool outputs of one assistant message. */
export function TourResults({
  message,
  locale,
  blocks = getTourBlocks(message),
}: TourResultsProps) {
  const t = useTranslations("Chat.tools");

  if (blocks.length === 0) {
    return null;
  }

  return (
    <>
      {blocks.map((block) => {
        if (block.kind === "tour") {
          return (
            <Stack key={block.key} spacing={1}>
              <Typography variant="caption" color="text.secondary">
                {t("tourLabel")}
              </Typography>
              <TourLinkCard
                url={block.url}
                panoramas={block.panoramas}
                locale={locale}
              />
            </Stack>
          );
        }

        if (block.kind === "markers") {
          return (
            <Stack key={block.key} spacing={1}>
              <Typography variant="caption" color="text.secondary">
                {t("markersLabel")}
              </Typography>
              {block.markers.map((marker) => (
                <MarkerCard
                  key={`${marker.panoramaId}:${marker.id}`}
                  marker={marker}
                  locale={locale}
                />
              ))}
            </Stack>
          );
        }

        if (block.kind === "matches") {
          return (
            <Stack key={block.key} spacing={1}>
              <Typography variant="caption" color="text.secondary">
                {t("matchesLabel")}
              </Typography>
              {block.matches.map((marker) => (
                <MarkerCard
                  key={`${marker.panoramaId}:${marker.id}`}
                  marker={marker}
                  locale={locale}
                />
              ))}
            </Stack>
          );
        }

        return (
          <Stack key={block.key} spacing={1}>
            <Typography variant="caption" color="text.secondary">
              {t("markerLabel")}
            </Typography>
            <MarkerCard marker={block.marker} locale={locale} />
          </Stack>
        );
      })}
    </>
  );
}
