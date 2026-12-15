import { env } from "@/lib/env";

import type { TourPanorama, TourScene, TourSceneProvider } from "./port";

/**
 * Hand-written tour scenes keyed by the tour ids in data/housing.json, because
 * the iStaging embed cannot be read back. Replace with an iStaging API or
 * Neo4j backend that implements `TourSceneProvider`.
 */
const STUB_SCENES: Record<string, TourPanorama[]> = {
  "5dbfef55-0b14-4f3f-ac35-719ad5dee219": [
    {
      id: "living-room",
      name: { en: "Living room", "zh-TW": "客廳" },
      markers: [
        {
          id: "window-wall",
          name: { en: "Floor-to-ceiling window", "zh-TW": "落地窗" },
          category: ["Living room", "Window"],
          description: {
            en: "A full-height south-facing glass wall that lights the whole living area.",
            "zh-TW": "朝南的整面落地玻璃，讓整個客廳都有自然光。",
          },
        },
        {
          id: "open-plan-dining",
          name: { en: "Open-plan dining area", "zh-TW": "開放式餐廳" },
          category: ["Living room"],
          description: {
            en: "The dining table sits between the living room and the kitchen.",
            "zh-TW": "餐桌位在客廳與廚房之間，動線開放。",
          },
        },
      ],
    },
    {
      id: "kitchen",
      name: { en: "Kitchen", "zh-TW": "廚房" },
      markers: [
        {
          id: "kitchen-island",
          name: { en: "Kitchen island", "zh-TW": "中島" },
          category: ["Kitchen"],
          description: {
            en: "An island with a sink and two stools; the main prep surface.",
            "zh-TW": "附水槽與兩張高腳椅，是主要的備餐檯面。",
          },
        },
        {
          id: "induction-cooktop",
          name: { en: "Induction cooktop", "zh-TW": "電磁爐" },
          category: ["Kitchen", "Appliance"],
          description: {
            en: "A four-zone induction cooktop set into the island.",
            "zh-TW": "嵌入中島的四口電磁爐。",
          },
        },
        {
          id: "built-in-fridge",
          name: { en: "Built-in fridge", "zh-TW": "嵌入式冰箱" },
          category: ["Kitchen", "Appliance"],
          description: {
            en: "Full-height fridge that sits flush with the cabinet wall.",
            "zh-TW": "與櫥櫃齊平的整高冰箱。",
          },
        },
      ],
    },
    {
      id: "primary-bedroom",
      name: { en: "Primary bedroom", "zh-TW": "主臥" },
      markers: [
        {
          id: "walk-in-closet",
          name: { en: "Walk-in closet", "zh-TW": "更衣室" },
          category: ["Bedroom", "Storage"],
          description: {
            en: "A separate closet room off the bedroom, with hanging rails on both sides.",
            "zh-TW": "主臥旁獨立更衣間，兩側都有吊衣桿。",
          },
        },
        {
          id: "ensuite-bathroom",
          name: { en: "En-suite bathroom", "zh-TW": "主臥衛浴" },
          category: ["Bedroom", "Bathroom"],
          description: {
            en: "The primary bathroom is reached from the bedroom, with a window for ventilation.",
            "zh-TW": "由主臥進出的衛浴，附對外窗可通風。",
          },
        },
      ],
    },
  ],
  "8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9": [
    {
      id: "living-room",
      name: { en: "Living room", "zh-TW": "客廳" },
      markers: [
        {
          id: "bay-window",
          name: { en: "Bay window", "zh-TW": "凸窗" },
          category: ["Living room", "Window"],
          description: {
            en: "A projecting bay window with a built-in seat.",
            "zh-TW": "外凸的窗台，下方設有臥榻。",
          },
        },
        {
          id: "hardwood-floor",
          name: { en: "Oak hardwood floor", "zh-TW": "橡木地板" },
          category: ["Living room"],
          description: {
            en: "Solid oak flooring runs from the entrance through the living room.",
            "zh-TW": "實木橡木地板從玄關延伸到客廳。",
          },
        },
      ],
    },
    {
      id: "kitchen",
      name: { en: "Kitchen", "zh-TW": "廚房" },
      markers: [
        {
          id: "galley-kitchen",
          name: { en: "Galley kitchen", "zh-TW": "一字型廚房" },
          category: ["Kitchen"],
          description: {
            en: "A single run of counter with the sink under the window.",
            "zh-TW": "一字型檯面，水槽位在窗下。",
          },
        },
        {
          id: "washer-dryer",
          name: { en: "Washer and dryer", "zh-TW": "洗衣機與烘衣機" },
          category: ["Kitchen", "Appliance"],
          description: {
            en: "Stacked washer and dryer at the end of the kitchen counter.",
            "zh-TW": "洗衣機與烘衣機堆疊於廚房檯面末端。",
          },
        },
      ],
    },
    {
      id: "bedroom",
      name: { en: "Bedroom", "zh-TW": "臥室" },
      markers: [
        {
          id: "built-in-wardrobe",
          name: { en: "Built-in wardrobe", "zh-TW": "系統衣櫃" },
          category: ["Bedroom", "Storage"],
          description: {
            en: "A floor-to-ceiling wardrobe along the interior wall.",
            "zh-TW": "沿內牆做到頂的系統衣櫃。",
          },
        },
      ],
    },
  ],
};

export class StubTourSceneProvider implements TourSceneProvider {
  async getScene(tourId: string): Promise<TourScene | null> {
    const panoramas = STUB_SCENES[tourId];
    if (!panoramas) {
      return null;
    }

    return {
      tourId,
      panoramas,
      embedUrl: env.ISTAGING_EMBED_URL_TEMPLATE.replace("{id}", tourId),
    };
  }
}
