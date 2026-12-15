"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import ArrowBackIosNewRoundedIcon from "@mui/icons-material/ArrowBackIosNewRounded";
import ArrowForwardIosRoundedIcon from "@mui/icons-material/ArrowForwardIosRounded";
import ExploreOutlinedIcon from "@mui/icons-material/ExploreOutlined";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import IconButton from "@mui/material/IconButton";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useTranslations } from "next-intl";

import { useActiveChatId } from "@/components/chat/use-active-chat";
import { LinkButton } from "@/components/link-button";
import { SHOWROOM_TOURS } from "@/lib/kg/showrooms";

const CARD_GAP = 24;

export function TourCarousel() {
  const t = useTranslations("Home.carousel");
  const activeChatId = useActiveChatId();
  const trackRef = useRef<HTMLDivElement>(null);
  const [canScrollBack, setCanScrollBack] = useState(false);
  const [canScrollForward, setCanScrollForward] = useState(false);

  const updateControls = useCallback(() => {
    const track = trackRef.current;
    if (!track) {
      return;
    }
    const maxScroll = track.scrollWidth - track.clientWidth;
    setCanScrollBack(track.scrollLeft > 4);
    setCanScrollForward(maxScroll - track.scrollLeft > 4);
  }, []);

  useEffect(() => {
    updateControls();
    const track = trackRef.current;
    if (!track) {
      return;
    }
    const observer = new ResizeObserver(updateControls);
    observer.observe(track);
    return () => observer.disconnect();
  }, [updateControls]);

  const scrollByCard = (direction: -1 | 1) => {
    const track = trackRef.current;
    const card = track?.querySelector<HTMLElement>("[data-tour-card]");
    if (!track || !card) {
      return;
    }
    track.scrollBy({
      left: direction * (card.offsetWidth + CARD_GAP),
      behavior: "smooth",
    });
  };

  return (
    <Box
      component="section"
      aria-labelledby="tour-carousel-title"
      sx={{ py: { xs: 7, lg: 10 }, borderTop: 1, borderColor: "divider" }}
    >
      <Stack
        direction="row"
        spacing={2}
        sx={{
          alignItems: "flex-end",
          justifyContent: "space-between",
          mb: 3,
        }}
      >
        <Box>
          <Typography
            id="tour-carousel-title"
            variant="h4"
            component="h2"
            sx={{ fontWeight: 600, letterSpacing: "-0.01em" }}
          >
            {t("title")}
          </Typography>
          <Typography
            variant="body2"
            color="text.secondary"
            sx={{ mt: 0.75, maxWidth: 520, lineHeight: 1.7 }}
          >
            {t("subtitle")}
          </Typography>
        </Box>

        <Stack direction="row" spacing={1} sx={{ flexShrink: 0 }}>
          <IconButton
            aria-label={t("previous")}
            onClick={() => scrollByCard(-1)}
            disabled={!canScrollBack}
            sx={{
              border: 1,
              borderColor: "divider",
              bgcolor: "background.paper",
            }}
          >
            <ArrowBackIosNewRoundedIcon sx={{ fontSize: 16 }} />
          </IconButton>
          <IconButton
            aria-label={t("next")}
            onClick={() => scrollByCard(1)}
            disabled={!canScrollForward}
            sx={{
              border: 1,
              borderColor: "divider",
              bgcolor: "background.paper",
            }}
          >
            <ArrowForwardIosRoundedIcon sx={{ fontSize: 16 }} />
          </IconButton>
        </Stack>
      </Stack>

      <Box
        ref={trackRef}
        onScroll={updateControls}
        sx={{
          display: "flex",
          gap: `${CARD_GAP}px`,
          overflowX: "auto",
          scrollSnapType: "x mandatory",
          scrollbarWidth: "none",
          "&::-webkit-scrollbar": { display: "none" },
          pb: 1,
          mx: { xs: -2, sm: 0 },
          px: { xs: 2, sm: 0 },
        }}
      >
        {SHOWROOM_TOURS.map((tour, index) => {
          const href = activeChatId
            ? `/tour/${tour.tourSlug}?chat=${encodeURIComponent(activeChatId)}`
            : `/tour/${tour.tourSlug}`;
          const title =
            tour.tourSlug === "house-a" ? t("houseA") : t("houseB");
          const palette =
            tour.tourSlug === "house-a"
              ? "linear-gradient(135deg, #173f35 0%, #2d6b57 55%, #8bb69e 100%)"
              : "linear-gradient(135deg, #26324f 0%, #465a86 55%, #a8b7da 100%)";

          return (
            <Paper
              key={tour.tourSlug}
              data-tour-card
              variant="outlined"
              sx={{
                flex: { xs: "0 0 86%", sm: "0 0 420px" },
                scrollSnapAlign: "start",
                borderRadius: 4,
                overflow: "hidden",
                display: "flex",
                flexDirection: "column",
                boxShadow: 1,
              }}
            >
              <Box
                sx={{
                  position: "relative",
                  minHeight: 190,
                  p: 3,
                  color: "#fff",
                  background: palette,
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                }}
              >
                <Stack
                  direction="row"
                  sx={{ alignItems: "center", justifyContent: "space-between" }}
                >
                  <Typography
                    variant="overline"
                    sx={{ letterSpacing: "0.12em", opacity: 0.8 }}
                  >
                    {t("label", { number: index + 1 })}
                  </Typography>
                  <ExploreOutlinedIcon />
                </Stack>
                <Box>
                  <Typography
                    variant="h5"
                    component="h3"
                    sx={{ fontWeight: 600, lineHeight: 1.3 }}
                  >
                    {title}
                  </Typography>
                  <Typography variant="body2" sx={{ mt: 0.5, opacity: 0.82 }}>
                    {t("sceneCount", { count: tour.scenes.length })}
                  </Typography>
                </Box>
              </Box>

              <Stack spacing={2} sx={{ p: 2.5, flex: 1 }}>
                <Stack
                  direction="row"
                  useFlexGap
                  spacing={0.75}
                  sx={{ flexWrap: "wrap" }}
                >
                  {tour.scenes.map((scene) => (
                    <Chip
                      key={scene.sceneId}
                      label={scene.label}
                      size="small"
                      variant="outlined"
                    />
                  ))}
                </Stack>

                <Box sx={{ mt: "auto", pt: 1 }}>
                  <LinkButton
                    href={href}
                    variant="contained"
                    disableElevation
                    endIcon={<ArrowForwardIosRoundedIcon sx={{ fontSize: 14 }} />}
                    sx={{ px: 2.25 }}
                  >
                    {t("explore")}
                  </LinkButton>
                </Box>
              </Stack>
            </Paper>
          );
        })}
      </Box>
    </Box>
  );
}
