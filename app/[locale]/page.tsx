import ArrowForwardRoundedIcon from "@mui/icons-material/ArrowForwardRounded";
import ExploreOutlinedIcon from "@mui/icons-material/ExploreOutlined";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import Container from "@mui/material/Container";
import Grid from "@mui/material/Grid";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { ChatPreview } from "@/components/chat-preview";
import { LinkButton } from "@/components/link-button";
import { SiteHeader } from "@/components/site-header";
import { TourCarousel } from "@/components/tour/tour-carousel";
import { resolveLocale } from "@/i18n/routing";

export default async function HomePage({ params }: PageProps<"/[locale]">) {
  const { locale } = await params;
  setRequestLocale(resolveLocale(locale));

  const t = await getTranslations("Home");
  const common = await getTranslations("Common");

  return (
    <>
      <SiteHeader />

      <Box component="main" sx={{ flexGrow: 1 }}>
        <Container maxWidth="lg" sx={{ py: { xs: 7, lg: 12 } }}>
          <Grid container spacing={6} sx={{ alignItems: "center" }}>
            <Grid size={{ xs: 12, lg: 6 }}>
              <Stack spacing={3} sx={{ alignItems: "flex-start" }}>
                <Chip
                  icon={<ExploreOutlinedIcon />}
                  label={t("badge")}
                  variant="outlined"
                  size="small"
                  sx={{
                    bgcolor: "action.hover",
                    borderColor: "divider",
                    color: "text.secondary",
                    fontWeight: 500,
                  }}
                />

                <Typography
                  variant="h1"
                  sx={{
                    fontSize: { xs: "2.25rem", sm: "3rem" },
                    fontWeight: 600,
                    lineHeight: 1.15,
                    letterSpacing: "-0.02em",
                    textWrap: "balance",
                  }}
                >
                  {t("title")}
                </Typography>

                <Typography
                  variant="body1"
                  sx={{
                    maxWidth: 560,
                    fontSize: { xs: "1rem", sm: "1.125rem" },
                    lineHeight: 1.75,
                    color: "text.secondary",
                    textWrap: "pretty",
                  }}
                >
                  {t("subtitle")}
                </Typography>

                <LinkButton
                  href="/chat"
                  variant="contained"
                  size="large"
                  disableElevation
                  endIcon={<ArrowForwardRoundedIcon />}
                  sx={{ px: 2.5, py: 1.25 }}
                >
                  {t("primaryCta")}
                </LinkButton>
              </Stack>
            </Grid>

            <Grid size={{ xs: 12, lg: 6 }}>
              <ChatPreview
                assistantName={t("preview.assistantName")}
                greeting={t("preview.greeting")}
                followUp={t("preview.followUp")}
                sampleAnswer={t("preview.sampleAnswer")}
                inputPlaceholder={t("preview.inputPlaceholder")}
              />
            </Grid>
          </Grid>

          <TourCarousel />
        </Container>
      </Box>

      <Box component="footer" sx={{ borderTop: 1, borderColor: "divider" }}>
        <Container maxWidth="lg">
          <Stack
            direction={{ xs: "column", sm: "row" }}
            spacing={1}
            sx={{
              alignItems: { sm: "center" },
              justifyContent: { sm: "space-between" },
              py: 4,
            }}
          >
            <Typography variant="caption" color="text.secondary">
              {t("disclaimer")}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {common("brandTagline")}
            </Typography>
          </Stack>
        </Container>
      </Box>
    </>
  );
}
