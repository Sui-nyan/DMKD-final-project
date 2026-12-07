import ArrowBackRoundedIcon from "@mui/icons-material/ArrowBackRounded";
import LocationOnOutlinedIcon from "@mui/icons-material/LocationOnOutlined";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import Container from "@mui/material/Container";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { LinkButton } from "@/components/link-button";
import { SiteHeader } from "@/components/site-header";
import { resolveLocale } from "@/i18n/routing";

export default async function TourPage({
  params,
}: PageProps<"/[locale]/tour/[slug]">) {
  const { locale, slug } = await params;
  setRequestLocale(resolveLocale(locale));

  const t = await getTranslations("Tour");
  const common = await getTranslations("Common");

  return (
    <>
      <SiteHeader />

      <Box component="main" sx={{ flexGrow: 1 }}>
        <Container maxWidth="md" sx={{ maxWidth: 768, py: { xs: 7, lg: 10 } }}>
          <LinkButton
            href="/chat"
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
            <Chip
              icon={<LocationOnOutlinedIcon />}
              label={`${t("slugLabel")}: ${slug}`}
              size="small"
              sx={{ bgcolor: "action.hover", fontWeight: 500 }}
            />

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
