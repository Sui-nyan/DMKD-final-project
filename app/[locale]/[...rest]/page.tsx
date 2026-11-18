import { notFound } from "next/navigation";

/**
 * Anything that isn't a real route inside a valid locale renders the localized
 * not-found boundary instead of Next's unstyled default.
 */
export default function CatchAllPage() {
  notFound();
}
