import AppBar from "@mui/material/AppBar";
import Container from "@mui/material/Container";
import Toolbar from "@mui/material/Toolbar";
import { getTranslations } from "next-intl/server";

import { BrandLink } from "@/components/brand-link";
import { LocaleSwitcher } from "@/components/locale-switcher";

export async function SiteHeader() {
  const t = await getTranslations("Common");

  return (
    <AppBar
      position="static"
      color="transparent"
      elevation={0}
      sx={{ bgcolor: "background.paper", borderBottom: 1, borderColor: "divider" }}
    >
      <Container maxWidth="lg">
        <Toolbar
          disableGutters
          sx={{ minHeight: 64, gap: 2, justifyContent: "space-between" }}
        >
          <BrandLink brand={t("brand")} tagline={t("brandTagline")} />
          <LocaleSwitcher />
        </Toolbar>
      </Container>
    </AppBar>
  );
}
