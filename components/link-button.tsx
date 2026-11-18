"use client";

import type { ComponentProps } from "react";
import Button from "@mui/material/Button";

import { Link } from "@/i18n/navigation";

type LinkButtonProps = Omit<
  ComponentProps<typeof Button>,
  "LinkComponent" | "component" | "href" | "ref"
> & {
  href: string;
};

/**
 * MUI Button that renders a locale-aware next-intl link. The wrapper keeps the
 * client-only Link wiring out of Server Components.
 */
export function LinkButton({ href, ...props }: LinkButtonProps) {
  return <Button LinkComponent={Link} href={href} {...props} />;
}
