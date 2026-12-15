import ArrowBackRoundedIcon from "@mui/icons-material/ArrowBackRounded";
import LocationOnOutlinedIcon from "@mui/icons-material/LocationOnOutlined";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import Container from "@mui/material/Container";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { LinkButton } from "@/components/link-button";
import { SiteHeader } from "@/components/site-header";
import { resolveLocale } from "@/i18n/routing";
import { chatIdSchema } from "@/lib/kg/schemas";
import {
  buildChatUrl,
  getShowroomScene,
  getShowroomTour,
  isTourSlug,
} from "@/lib/kg/showrooms";

function firstParam(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export default async function TourPage({
  params,
  searchParams,
}: PageProps<"/[locale]/tour/[slug]">) {
  const { locale, slug } = await params;
  setRequestLocale(resolveLocale(locale));

  const t = await getTranslations("Tour");
  const common = await getTranslations("Common");

  if (!isTourSlug(slug)) {
    notFound();
  }
  const tour = getShowroomTour(slug);
  if (!tour) {
    notFound();
  }

  const query = await searchParams;
  const rawChat = firstParam(query.chat);
  const chatId =
    rawChat && chatIdSchema.safeParse(rawChat).success ? rawChat : undefined;
  const rawScene = firstParam(query.scene);
  const scene = getShowroomScene(slug, rawScene);

  const backHref = buildChatUrl({
    chatId,
    tour: slug,
    ...(scene ? { scene: scene.sceneId } : {}),
  });

  return (
    <>
      <SiteHeader />

      <Box component="main" sx={{ flexGrow: 1 }}>
        <Container maxWidth="md" sx={{ maxWidth: 768, py: { xs: 7, lg: 10 } }}>
          <LinkButton
            href={backHref}
            color="inherit"
            size="small"
            startIcon={<ArrowBackRoundedIcon />}
            sx={{ px: 0, color: "text.secondary", "&:hover": { bgcolor: "transparent", color: "text.primary" } }}
          >
            {t("backToChat")}
          </LinkButton>

          <Paper
            variant="outlined"
            sx={{ mt: 3, p: { xs: 3, sm: 4 }, borderRadius: 4, boxShadow: 1 }}
          >
            <Stack direction="row" useFlexGap spacing={1} sx={{ flexWrap: "wrap" }}>
              <Chip
                icon={<LocationOnOutlinedIcon />}
                label={tour.label}
                size="small"
                sx={{ bgcolor: "action.hover", fontWeight: 500 }}
              />
              {scene && (
                <Chip
                  label={`${t("sceneLabel")}: ${scene.label}`}
                  size="small"
                  variant="outlined"
                />
              )}
            </Stack>

            <Typography
              variant="h4"
              component="h1"
              sx={{ mt: 2, fontWeight: 600, letterSpacing: "-0.01em" }}
            >
              {t("title")}
            </Typography>
            <Typography
              variant="body2"
              color="text.secondary"
              sx={{ mt: 1, maxWidth: 480, lineHeight: 1.75 }}
            >
              {t("subtitle")}
            </Typography>

            <Box
              sx={{
                display: "grid",
                placeItems: "center",
                aspectRatio: "16 / 9",
                mt: 3,
                border: 1,
                borderStyle: "dashed",
                borderColor: "divider",
                borderRadius: 3,
                bgcolor: "action.hover",
                color: "text.secondary",
              }}
            >
              <Typography variant="body2">{common("comingSoon")}</Typography>
            </Box>
          </Paper>
        </Container>
      </Box>
    </>
  );
}
