"use client";

import LocationOnOutlinedIcon from "@mui/icons-material/LocationOnOutlined";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import { Link } from "@/i18n/navigation";
import {
  SHOWROOM_TOURS,
  buildTourUrl,
  isTourSlug,
  type TourSlug,
} from "@/lib/kg/showrooms";

export type ChatScopeSelection = {
  tour: TourSlug;
  scene?: string;
};

export type ShowroomContextBarProps = {
  chatId: string;
  scope?: ChatScopeSelection;
  invalidSceneNotice: boolean;
  disabled?: boolean;
  onScopeChange: (scope: ChatScopeSelection | undefined) => void;
};

export function ShowroomContextBar({
  chatId,
  scope,
  invalidSceneNotice,
  disabled = false,
  onScopeChange,
}: ShowroomContextBarProps) {
  const t = useTranslations("Chat.context");
  const activeTour = SHOWROOM_TOURS.find(
    (tour) => tour.tourSlug === scope?.tour,
  );
  const activeScene = activeTour?.scenes.find(
    (scene) => scene.sceneId === scope?.scene,
  );

  const handleTourChange = (value: string) => {
    if (!value) {
      onScopeChange(undefined);
      return;
    }
    if (isTourSlug(value)) {
      const nextTour = SHOWROOM_TOURS.find((tour) => tour.tourSlug === value);
      const nextScene = nextTour?.scenes.find(
        (scene) => scene.sceneId === scope?.scene,
      );
      onScopeChange({
        tour: value,
        ...(nextScene ? { scene: nextScene.sceneId } : {}),
      });
    }
  };

  const handleSceneChange = (value: string) => {
    if (!scope) {
      return;
    }
    onScopeChange({
      tour: scope.tour,
      ...(value ? { scene: value } : {}),
    });
  };

  const chipLabel = activeTour
    ? activeScene
      ? t("chipWithScene", {
          house: activeTour.label,
          scene: activeScene.label,
        })
      : t("chipNoScene", { house: activeTour.label })
    : "";

  return (
    <Box
      sx={{
        borderBottom: 1,
        borderColor: "divider",
        px: 2,
        py: 1.25,
        flexShrink: 0,
      }}
    >
      <Stack spacing={1}>
        {invalidSceneNotice && (
          <Alert severity="warning">{t("invalidScene")}</Alert>
        )}

        <Stack
          direction={{ xs: "column", sm: "row" }}
          spacing={1}
          useFlexGap
          sx={{ flexWrap: "wrap", alignItems: { xs: "stretch", sm: "center" } }}
        >
          {activeTour && scope && (
            <Link
              href={buildTourUrl({
                tour: scope.tour,
                chatId,
                scene: scope.scene,
              })}
              style={{ textDecoration: "none", color: "inherit" }}
            >
              <Chip
                icon={<LocationOnOutlinedIcon />}
                label={chipLabel}
                size="small"
                clickable
                sx={{ maxWidth: 360 }}
              />
            </Link>
          )}

          <TextField
            select
            size="small"
            label={t("houseLabel")}
            value={scope?.tour ?? ""}
            disabled={disabled}
            onChange={(event) => handleTourChange(event.target.value)}
            sx={{ minWidth: 220 }}
            slotProps={{ select: { native: true } }}
          >
            <option value="">{t("noShowroom")}</option>
            {SHOWROOM_TOURS.map((tour) => (
              <option key={tour.tourSlug} value={tour.tourSlug}>
                {tour.label}
              </option>
            ))}
          </TextField>

          <TextField
            select
            size="small"
            label={t("sceneLabel")}
            value={scope?.scene ?? ""}
            onChange={(event) => handleSceneChange(event.target.value)}
            disabled={!scope || disabled}
            sx={{ minWidth: 190 }}
            slotProps={{ select: { native: true } }}
          >
            <option value="">{t("noScene")}</option>
            {(activeTour?.scenes ?? []).map((scene) => (
              <option key={scene.sceneId} value={scene.sceneId}>
                {scene.label}
              </option>
            ))}
          </TextField>
        </Stack>

        <Typography variant="caption" color="text.secondary">
          {t("sceneNote")}
        </Typography>
      </Stack>
    </Box>
  );
}
