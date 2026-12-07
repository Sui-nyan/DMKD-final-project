import type {
  HousingOption,
  HousingProvider,
  HousingQuery,
  HousingSearchResult,
  TourRef,
} from "./port";

const STUB_OPTIONS: HousingOption[] = [
  {
    id: "stub-daan-3br",
    title: {
      en: "Sunlit three-bedroom near Daan Park",
      "zh-TW": "大安森林公園旁採光三房",
    },
    price: { amount: 24_800_000, currency: "TWD", period: "total" },
    location: "Daan, Taipei",
    summary:
      "Quiet lane, two minutes to the MRT, with a parking space included.",
    tourUrl: "https://tour.istaging.com/stub-daan-3br",
    attributes: {
      bedrooms: 3,
      bathrooms: 2,
      sizePing: 32.5,
      hasParking: true,
      hasElevator: true,
    },
  },
  {
    id: "stub-xinyi-2br",
    title: {
      en: "Two-bedroom rental in Xinyi",
      "zh-TW": "信義區兩房出租",
    },
    price: { amount: 38_000, currency: "TWD", period: "month" },
    location: "Xinyi, Taipei",
    summary:
      "Walk-up apartment close to Taipei 101, unfurnished and available now.",
    tourUrl: "https://tour.istaging.com/stub-xinyi-2br",
    attributes: {
      bedrooms: 2,
      bathrooms: 1,
      sizePing: 21,
      hasParking: false,
      hasElevator: false,
    },
  },
  {
    id: "stub-zhongshan-1br",
    title: {
      en: "One-bedroom near Zhongshan station",
      "zh-TW": "中山站旁一房",
    },
    price: { amount: 26_000, currency: "TWD", period: "month" },
    location: "Zhongshan, Taipei",
    summary: "Compact renovated unit with a balcony and an elevator.",
    tourUrl: "https://tour.istaging.com/stub-zhongshan-1br",
    attributes: {
      bedrooms: 1,
      bathrooms: 1,
      sizePing: 14,
      hasBalcony: true,
      hasElevator: true,
    },
  },
];

function matchesLocation(option: HousingOption, locations: string[]) {
  if (locations.length === 0) {
    return true;
  }

  const haystack = option.location?.toLowerCase() ?? "";
  return locations.some((location) =>
    haystack.includes(location.toLowerCase()),
  );
}

/**
 * Temporary provider used until the real knowledge graph exists. It exists so
 * the tool layer, prompt and UI can be built and tested end to end.
 */
export class StubHousingProvider implements HousingProvider {
  async search(query: HousingQuery): Promise<HousingSearchResult> {
    const locations = query.locations ?? [];

    const items = STUB_OPTIONS.filter((option) => {
      if (!matchesLocation(option, locations)) {
        return false;
      }

      const amount = option.price?.amount;
      if (amount === undefined) {
        return true;
      }

      if (query.budgetMin !== undefined && amount < query.budgetMin) {
        return false;
      }

      if (query.budgetMax !== undefined && amount > query.budgetMax) {
        return false;
      }

      return true;
    }).slice(0, query.limit);

    return { items, total: items.length };
  }

  async getDetails(id: string): Promise<HousingOption | null> {
    return STUB_OPTIONS.find((option) => option.id === id) ?? null;
  }

  async getTour(id: string): Promise<TourRef | null> {
    const option = STUB_OPTIONS.find((candidate) => candidate.id === id);
    if (!option?.tourUrl) {
      return null;
    }

    return {
      url: option.tourUrl,
      embedUrl: option.tourUrl,
      provider: "istaging",
    };
  }
}
