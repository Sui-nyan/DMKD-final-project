import Container from "@mui/material/Container";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { getTranslations } from "next-intl/server";

import { LinkButton } from "@/components/link-button";
import { SiteHeader } from "@/components/site-header";

export default async function NotFoundPage() {
  const t = await getTranslations("NotFound");

  return (
    <>
      <SiteHeader />

      <Container maxWidth="sm" sx={{ flexGrow: 1 }}>
        <Stack
          component="main"
          spacing={2}
          sx={{
            alignItems: "center",
            justifyContent: "center",
            minHeight: "100%",
            py: 12,
            textAlign: "center",
          }}
        >
          <Typography variant="overline" color="text.secondary">
            404
          </Typography>
          <Typography variant="h5" component="h1" sx={{ fontWeight: 600 }}>
            {t("title")}
          </Typography>
          <Typography
            variant="body2"
            color="text.secondary"
            sx={{ maxWidth: 360, lineHeight: 1.75 }}
          >
            {t("body")}
          </Typography>
          <LinkButton
            href="/"
            variant="contained"
            size="large"
            disableElevation
            sx={{ mt: 1 }}
          >
            {t("cta")}
          </LinkButton>
        </Stack>
      </Container>
    </>
  );
}
