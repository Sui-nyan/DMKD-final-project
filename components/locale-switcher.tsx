"use client";

import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";
import { useLocale, useTranslations } from "next-intl";

import { Link, usePathname } from "@/i18n/navigation";
import { routing, type AppLocale } from "@/i18n/routing";

const labels: Record<AppLocale, string> = {
  en: "EN",
  "zh-TW": "繁中",
};

export function LocaleSwitcher() {
  const t = useTranslations("Common");
  const activeLocale = useLocale();
  const pathname = usePathname();

  return (
    <ToggleButtonGroup
      exclusive
      size="small"
      value={activeLocale}
      aria-label={t("language")}
      sx={{
        gap: 0.25,
        p: 0.5,
        borderRadius: 999,
        bgcolor: "action.hover",
        "& .MuiToggleButton-root": {
          border: 0,
          borderRadius: "999px !important",
          px: 1.25,
          py: 0.25,
          color: "text.secondary",
          typography: "caption",
          fontWeight: 500,
          lineHeight: 1.6,
          "&:hover": {
            bgcolor: "action.selected",
            color: "text.primary",
          },
          "&.Mui-selected": {
            bgcolor: "background.paper",
            color: "text.primary",
            boxShadow: 1,
            "&:hover": {
              bgcolor: "background.paper",
            },
          },
        },
      }}
    >
      {routing.locales.map((locale) => {
        const isActive = locale === activeLocale;

        return (
          <ToggleButton
            key={locale}
            value={locale}
            component={Link}
            href={pathname}
            locale={locale}
            aria-current={isActive ? "true" : undefined}
          >
            {labels[locale]}
          </ToggleButton>
        );
      })}
    </ToggleButtonGroup>
  );
}
