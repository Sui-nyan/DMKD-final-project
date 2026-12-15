"use client";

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

export const tourToolNames = new Set([
  "get_property_tour",
  "list_tour_markers",
  "find_tour_marker",
  "get_tour_marker",
]);

export type TourResultsProps = {
  message: UIMessage;
  locale: AppLocale;
};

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
          href={url}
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
                label={category}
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

/**
 * Renders tour tool outputs. Every payload is validated at runtime so a scene
 * backend change cannot crash the chat UI.
 */
export function TourResults({ message, locale }: TourResultsProps) {
  const t = useTranslations("Chat.tools");

  const blocks = message.parts.flatMap((part) => {
    if (
      !isToolUIPart(part) ||
      part.state !== "output-available" ||
      !tourToolNames.has(getToolName(part))
    ) {
      return [];
    }

    const toolName = getToolName(part);

    if (toolName === "get_property_tour") {
      const parsed = getPropertyTourOutputSchema.safeParse(part.output);
      if (!parsed.success || !parsed.data.tour) {
        return [];
      }

      return [
        <Stack key={part.toolCallId} spacing={1}>
          <Typography variant="caption" color="text.secondary">
            {t("tourLabel")}
          </Typography>
          <TourLinkCard
            url={parsed.data.tour.url}
            panoramas={parsed.data.panoramas}
            locale={locale}
          />
        </Stack>,
      ];
    }

    if (toolName === "list_tour_markers") {
      const parsed = tourMarkersOutputSchema.safeParse(part.output);
      if (!parsed.success || parsed.data.markers.length === 0) {
        return [];
      }

      return [
        <Stack key={part.toolCallId} spacing={1}>
          <Typography variant="caption" color="text.secondary">
            {t("markersLabel")}
          </Typography>
          {parsed.data.markers.map((marker) => (
            <MarkerCard key={marker.id} marker={marker} locale={locale} />
          ))}
        </Stack>,
      ];
    }

    if (toolName === "find_tour_marker") {
      const parsed = findTourMarkerOutputSchema.safeParse(part.output);
      if (!parsed.success || parsed.data.matches.length === 0) {
        return [];
      }

      return [
        <Stack key={part.toolCallId} spacing={1}>
          <Typography variant="caption" color="text.secondary">
            {t("matchesLabel")}
          </Typography>
          {parsed.data.matches.map((marker) => (
            <MarkerCard key={marker.id} marker={marker} locale={locale} />
          ))}
        </Stack>,
      ];
    }

    const parsed = getTourMarkerOutputSchema.safeParse(part.output);
    if (!parsed.success || !parsed.data.marker) {
      return [];
    }

    return [
      <Stack key={part.toolCallId} spacing={1}>
        <Typography variant="caption" color="text.secondary">
          {t("markerLabel")}
        </Typography>
        <MarkerCard marker={parsed.data.marker} locale={locale} />
      </Stack>,
    ];
  });

  if (blocks.length === 0) {
    return null;
  }

  return <>{blocks}</>;
}
