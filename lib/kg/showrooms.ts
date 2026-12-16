import type { AppLocale } from "@/i18n/routing";

export type TourSlug = "house-a" | "house-b";
export type HouseId = "HOUSE-A" | "HOUSE-B";
export type PublicationMode = "showroom" | "formal";

export type ShowroomTour = {
  tourSlug: TourSlug;
  houseId: HouseId;
  label: string;
  tourUrl: string;
  scenes: Array<{
    sceneId: string;
    label: string;
    url: string;
  }>;
};

/**
 * The only browser-facing slug/scene allowlist. Labels and URLs mirror the KG
 * house JSON files; tests fail if the registry drifts from that data.
 */
export const SHOWROOM_TOURS: readonly ShowroomTour[] = [
  {
    tourSlug: "house-a",
    houseId: "HOUSE-A",
    label: "房屋 A／Taya_Neihu 展示場域",
    tourUrl:
      "https://livetour.istaging.com/5dbfef55-0b14-4f3f-ac35-719ad5dee219",
    scenes: [
      {
        sceneId: "A-SC01",
        label: "接待廳",
        url: "https://livetour.istaging.com/5dbfef55-0b14-4f3f-ac35-719ad5dee219?index=1",
      },
      {
        sceneId: "A-SC02",
        label: "客廳",
        url: "https://livetour.istaging.com/5dbfef55-0b14-4f3f-ac35-719ad5dee219?index=2",
      },
      {
        sceneId: "A-SC03",
        label: "島台",
        url: "https://livetour.istaging.com/5dbfef55-0b14-4f3f-ac35-719ad5dee219?index=3",
      },
      {
        sceneId: "A-SC04",
        label: "走廊",
        url: "https://livetour.istaging.com/5dbfef55-0b14-4f3f-ac35-719ad5dee219?index=4",
      },
      {
        sceneId: "A-SC05",
        label: "廚房",
        url: "https://livetour.istaging.com/5dbfef55-0b14-4f3f-ac35-719ad5dee219?index=5",
      },
    ],
  },
  {
    tourSlug: "house-b",
    houseId: "HOUSE-B",
    label: "房屋 B：Taya_Taichung 展示場域",
    tourUrl:
      "https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9",
    scenes: [
      {
        sceneId: "B-SC01",
        label: "會客廳",
        url: "https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9?index=1",
      },
      {
        sceneId: "B-SC02",
        label: "大客廳",
        url: "https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9?index=2",
      },
      {
        sceneId: "B-SC03",
        label: "廚房",
        url: "https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9?index=3",
      },
      {
        sceneId: "B-SC04",
        label: "更衣間",
        url: "https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9?index=4",
      },
    ],
  },
] as const;

export type ShowroomScene = ShowroomTour["scenes"][number];

export type ResolvedShowroomContext = {
  tourSlug: TourSlug;
  houseId: HouseId;
  label: string;
  tourUrl: string;
  sceneId?: string;
};

export function isTourSlug(value: string): value is TourSlug {
  return SHOWROOM_TOURS.some((tour) => tour.tourSlug === value);
}

export function isHouseId(value: string): value is HouseId {
  return SHOWROOM_TOURS.some((tour) => tour.houseId === value);
}

export function getShowroomTour(slug: string | undefined): ShowroomTour | undefined {
  if (!slug) {
    return undefined;
  }
  return SHOWROOM_TOURS.find((tour) => tour.tourSlug === slug);
}

export function getShowroomScene(
  slug: TourSlug | string,
  sceneId: string | undefined,
): ShowroomScene | undefined {
  if (!sceneId) {
    return undefined;
  }
  return getShowroomTour(slug)?.scenes.find((scene) => scene.sceneId === sceneId);
}

export function getSceneById(sceneId: string): {
  tour: ShowroomTour;
  scene: ShowroomScene;
} | undefined {
  for (const tour of SHOWROOM_TOURS) {
    const scene = tour.scenes.find((item) => item.sceneId === sceneId);
    if (scene) {
      return { tour, scene };
    }
  }
  return undefined;
}

export function isSceneInTour(slug: TourSlug | string, sceneId: string): boolean {
  return Boolean(getShowroomScene(slug, sceneId));
}

/**
 * Resolve the chat query parameters. An invalid scene is reported separately
 * and omitted from the context; it is never swapped for another scene.
 */
export function resolveChatParams(input: {
  tour?: string;
  scene?: string;
}): {
  context?: ResolvedShowroomContext;
  invalidScene: boolean;
} {
  const tour = getShowroomTour(input.tour);
  if (!tour) {
    return {
      context: undefined,
      invalidScene: false,
    };
  }

  const rawScene = input.scene?.trim();
  if (!rawScene) {
    return {
      context: {
        tourSlug: tour.tourSlug,
        houseId: tour.houseId,
        label: tour.label,
        tourUrl: tour.tourUrl,
      },
      invalidScene: false,
    };
  }

  const scene = tour.scenes.find((item) => item.sceneId === rawScene);
  if (!scene) {
    return {
      context: {
        tourSlug: tour.tourSlug,
        houseId: tour.houseId,
        label: tour.label,
        tourUrl: tour.tourUrl,
      },
      invalidScene: true,
    };
  }

  return {
    context: {
      tourSlug: tour.tourSlug,
      houseId: tour.houseId,
      label: tour.label,
      tourUrl: tour.tourUrl,
      sceneId: scene.sceneId,
    },
    invalidScene: false,
  };
}

export function resolveRequestContext(input?: {
  tour?: string;
  scene?: string;
}): ResolvedShowroomContext | undefined {
  if (!input?.tour) {
    return undefined;
  }
  const resolved = resolveChatParams({ tour: input.tour, scene: input.scene });
  return resolved.context;
}

export function buildChatUrl(input: {
  chatId?: string;
  tour?: TourSlug;
  scene?: string;
}): string {
  const params = new URLSearchParams();
  if (input.chatId) {
    params.set("chat", input.chatId);
  }
  if (input.tour) {
    params.set("tour", input.tour);
  }
  if (input.scene) {
    params.set("scene", input.scene);
  }
  const query = params.toString();
  return query ? `/chat?${query}` : "/chat";
}

export function buildTourUrl(input: {
  tour: TourSlug;
  chatId?: string;
  scene?: string;
  chatOpen?: boolean;
}): string {
  const params = new URLSearchParams();
  if (input.chatId) {
    params.set("chat", input.chatId);
  }
  if (input.scene) {
    params.set("scene", input.scene);
  }
  if (input.chatOpen) {
    params.set("chatOpen", "1");
  }
  const query = params.toString();
  return query ? `/tour/${input.tour}?${query}` : `/tour/${input.tour}`;
}

/** Prefix a locale-less app pathname for window.history / plain anchors. */
export function withLocalePath(locale: AppLocale, path: string): string {
  if (locale === "zh-TW") {
    const separator = path.startsWith("/") ? path : `/${path}`;
    return `/zh-TW${separator}`;
  }
  return path.startsWith("/") ? path : `/${path}`;
}

export function getTourLabel(tour: ResolvedShowroomContext): string {
  return getShowroomTour(tour.tourSlug)?.label ?? tour.label;
}
