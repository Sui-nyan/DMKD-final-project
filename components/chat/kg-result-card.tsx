"use client";

import {
  getToolName,
  isDataUIPart,
  isToolUIPart,
  type UIMessage,
} from "ai";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import { useContext } from "react";
import { SceneNavigation } from "@/components/tour/scene-navigation";
import { LinkButton } from "@/components/link-button";
import type { AppLocale } from "@/i18n/routing";
import type { KgCandidate, KgPresentation } from "@/lib/kg/port";
import { kgPresentationSchema } from "@/lib/kg/schemas";
import {
  buildTourUrl,
  getShowroomTour,
  type TourSlug,
} from "@/lib/kg/showrooms";

export type ExtractedKgResult = {
  key: string;
  presentation: KgPresentation;
};

/** Extract validated KG presentations from tool outputs and data parts. */
export function extractKgPresentations(message: UIMessage): ExtractedKgResult[] {
  const results: ExtractedKgResult[] = [];

  message.parts.forEach((part, index) => {
    if (isDataUIPart(part) && part.type === "data-kg-result") {
      const data = (part as { data?: unknown }).data;
      const parsed = kgPresentationSchema.safeParse(data);
      if (parsed.success) {
        const partId = (part as { id?: string }).id;
        results.push({
          key: `data:${partId ?? index}`,
          presentation: parsed.data,
        });
      }
      return;
    }

    if (
      isToolUIPart(part) &&
      getToolName(part) === "ask_showroom_kg" &&
      part.state === "output-available"
    ) {
      const parsed = kgPresentationSchema.safeParse(part.output);
      if (parsed.success) {
        results.push({
          key: `tool:${part.toolCallId}`,
          presentation: parsed.data,
        });
      }
    }
  });

  return results;
}

export function messageHasKgResult(message: UIMessage): boolean {
  return message.parts.some(
    (part) =>
      (isDataUIPart(part) && part.type === "data-kg-result") ||
      (isToolUIPart(part) &&
        getToolName(part) === "ask_showroom_kg" &&
        part.state === "output-available"),
  );
}

export type KgResultCardProps = {
  presentation: KgPresentation;
  locale: AppLocale;
  chatId: string;
  tourSlug?: TourSlug;
  isSelectionActive: boolean;
  isBusy: boolean;
  onSelectCandidate?: (turnId: string, candidate: KgCandidate) => void;
};

export function KgResultCard({
  presentation,
  locale,
  chatId,
  tourSlug,
  isSelectionActive,
  isBusy,
  onSelectCandidate,
}: KgResultCardProps) {
  const navigation = useContext(SceneNavigation);
  const t = useTranslations("Chat.kg");
  const tour = tourSlug ? getShowroomTour(tourSlug) : undefined;

  const validRoutes = tour
    ? presentation.routes.filter((route) =>
        tour.scenes.some((scene) => scene.sceneId === route.sceneId),
      )
    : [];

  const isDegraded =
    presentation.outcome === "degraded" || presentation.outcome === "reset";

  return (
    <Box
      sx={{
        width: "100%",
        maxWidth: 620,
        border: 1,
        borderColor: isDegraded ? "warning.main" : "divider",
        borderRadius: 3,
        bgcolor: "background.paper",
        p: 2,
      }}
    >
      <Stack spacing={1.5}>
        <Typography
          variant="body2"
          sx={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}
        >
          {presentation.displayMessage}
        </Typography>

        {presentation.selectionTurnId &&
          presentation.candidates.length > 0 && (
            <Stack spacing={0.75}>
              <Typography variant="caption" color="text.secondary">
                {t("candidates")}
              </Typography>
              <Stack
                direction="row"
                useFlexGap
                spacing={0.75}
                sx={{ flexWrap: "wrap" }}
              >
                {presentation.candidates.map((candidate, index) => {
                  const disabled = !isSelectionActive || isBusy;
                  return (
                    <Button
                      key={candidate.objectId}
                      size="small"
                      variant="outlined"
                      disabled={disabled}
                      onClick={() =>
                        onSelectCandidate?.(
                          presentation.selectionTurnId!,
                          candidate,
                        )
                      }
                    >
                      {index + 1}. {candidate.label}
                    </Button>
                  );
                })}
              </Stack>
            </Stack>
          )}

        {presentation.citations.length > 0 && (
          <Stack spacing={0.75}>
            <Typography variant="caption" color="text.secondary">
              {t("sources")}
            </Typography>
            <Stack
              direction="row"
              useFlexGap
              spacing={0.75}
              sx={{ flexWrap: "wrap" }}
            >
              {presentation.citations.map((citation) => {
                const label =
                  citation.sourceId && citation.sourceId !== citation.id
                    ? `${citation.sourceId} (${citation.id})`
                    : (citation.sourceId ?? citation.id);
                return (
                  <Chip
                    key={citation.id}
                    label={label}
                    size="small"
                    variant="outlined"
                  />
                );
              })}
            </Stack>
          </Stack>
        )}

        {presentation.withheldFields.length > 0 && (
          <Stack spacing={0.75}>
            <Typography variant="caption" color="text.secondary">
              {t("notConfirmed")}
            </Typography>
            <Stack
              direction="row"
              useFlexGap
              spacing={0.75}
              sx={{ flexWrap: "wrap" }}
            >
              {presentation.withheldFields.map((item) => (
                <Chip
                  key={`${item.field}:${item.reason}`}
                  label={t("withheldItem", {
                    field: item.field,
                    reason: item.reason,
                  })}
                  size="small"
                  variant="outlined"
                  color="warning"
                />
              ))}
            </Stack>
          </Stack>
        )}

        {validRoutes.length > 0 && tourSlug && (
          <Stack spacing={0.75}>
            <Typography variant="caption" color="text.secondary">
              {t("sceneSwitches")}
            </Typography>
            <Stack
              direction="row"
              useFlexGap
              spacing={0.75}
              sx={{ flexWrap: "wrap", alignItems: "center" }}
            >
              {validRoutes.map((route) => {
                const scene = tour?.scenes.find(
                  (item) => item.sceneId === route.sceneId,
                );
                if (!scene) {
                  return null;
                }
                return (
                  <Stack
                    key={route.sceneId}
                    direction="row"
                    spacing={0.5}
                    sx={{ alignItems: "center" }}
                  >
                    <LinkButton
                      onClick={(event) => {
                        if (!navigation || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
                        event.preventDefault();
                        navigation.switchTo(route.sceneId);
                      }}
                      href={buildTourUrl({
                        tour: tourSlug,
                        chatId,
                        scene: route.sceneId,
                      })}
                      size="small"
                      variant="outlined"
                    >
                      {t("switchScene", { scene: scene.label })}
                    </LinkButton>
                    {(navigation ? navigation.sceneId === route.sceneId : route.isCurrentScene) && (
                      <Chip
                        label={t("currentScene")}
                        size="small"
                        variant="outlined"
                      />
                    )}
                  </Stack>
                );
              })}
            </Stack>
          </Stack>
        )}

        {locale === "en" &&
          presentation.originalMessage &&
          !presentation.displayMessage.includes(
            presentation.originalMessage,
          ) && (
            <Box component="details" sx={{ fontSize: "0.8rem" }}>
              <Box
                component="summary"
                sx={{ cursor: "pointer", color: "text.secondary" }}
              >
                {t("originalLabel")}
              </Box>
              <Typography
                variant="body2"
                sx={{
                  mt: 1,
                  whiteSpace: "pre-wrap",
                  overflowWrap: "anywhere",
                  color: "text.secondary",
                }}
              >
                {presentation.originalMessage}
              </Typography>
            </Box>
          )}
      </Stack>
    </Box>
  );
}
