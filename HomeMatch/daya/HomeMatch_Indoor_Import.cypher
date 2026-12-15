// HomeMatch 台中大雅導覽，房源 ID 採 DY01。
// 在 Neo4j Browser 貼上整段執行。預期回傳 4 個場景、10 筆環景觀察。
UNWIND [
  {
    id: "DY01-S01",
    name: "會客廳",
    url: "https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9?index=1",
    observations: [
      {
        id: "DY01-S01-O01",
        feature: "吊燈",
        evidence: "畫面左側可見懸吊式燈具"
      },
      {
        id: "DY01-S01-O02",
        feature: "嵌燈",
        evidence: "天花板可見數個嵌入式光源"
      },
      {
        id: "DY01-S01-O03",
        feature: "桌面",
        evidence: "畫面前方可見淺色桌面"
      }
    ]
  },
  {
    id: "DY01-S02",
    name: "大客廳",
    url: "https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9?index=2",
    observations: [
      {
        id: "DY01-S02-O01",
        feature: "弧形檯面",
        evidence: "場景縮圖可見弧形檯面"
      },
      {
        id: "DY01-S02-O02",
        feature: "玻璃隔屏",
        evidence: "檯面後方可見透明隔屏"
      }
    ]
  },
  {
    id: "DY01-S03",
    name: "廚房",
    url: "https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9?index=3",
    observations: [
      {
        id: "DY01-S03-O01",
        feature: "抽油煙機",
        evidence: "環景上方可見抽油煙機罩體"
      },
      {
        id: "DY01-S03-O02",
        feature: "爐具",
        evidence: "爐具表面可見鍋具"
      },
      {
        id: "DY01-S03-O03",
        feature: "格框窗",
        evidence: "畫面右側可見有格框的窗面"
      }
    ]
  },
  {
    id: "DY01-S04",
    name: "更衣間",
    url: "https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9?index=4",
    observations: [
      {
        id: "DY01-S04-O01",
        feature: "開放式收納格",
        evidence: "畫面左側櫃體有多個開放式格位"
      },
      {
        id: "DY01-S04-O02",
        feature: "層板",
        evidence: "櫃體上半部可見橫向收納層板"
      }
    ]
  }
] AS row
MERGE (p:Property {property_id: 'DY01'})
MERGE (t:VirtualTour {tour_id: '8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9'})
SET t.name = 'Taya_Taichung', t.url = 'https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9'
MERGE (p)-[:HAS_TOUR]->(t)
MERGE (s:TourScene {scene_id: row.id})
SET s.scene_name = row.name, s.scene_type = '環景場景', s.source_url = row.url
MERGE (t)-[:HAS_SCENE]->(s)
WITH s, row
UNWIND row.observations AS item
MERGE (o:VisualObservation {observation_id: item.id})
SET o.feature = item.feature, o.visual_evidence = item.evidence,
    o.source_url = row.url, o.data_origin = 'tour_observation'
MERGE (s)-[:HAS_OBS]->(o)
RETURN count(DISTINCT s) AS scenes, count(DISTINCT o) AS observations;



// 台中大雅模擬情境。此房源 ID 與實景 DY01 分開。
UNWIND [
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:COUNTER",
    subject_name: "備料檯面",
    record_id: "DY-DEMO-01:KITCHEN:COUNTER:counter_clear_span_cm",
    field: "counter_clear_span_cm",
    value: 210,
    unit: "cm",
    value_type: "number",
    conditions: "小家電集中在一側，210 公分為扣除固定設備後可用長度"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:COUNTER",
    subject_name: "備料檯面",
    record_id: "DY-DEMO-01:KITCHEN:COUNTER:appliance_occupied_cm",
    field: "appliance_occupied_cm",
    value: 65,
    unit: "cm",
    value_type: "number",
    conditions: "小家電集中在一側，210 公分為扣除固定設備後可用長度"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:COUNTER",
    subject_name: "備料檯面",
    record_id: "DY-DEMO-01:KITCHEN:COUNTER:counter_depth_cm",
    field: "counter_depth_cm",
    value: 62,
    unit: "cm",
    value_type: "number",
    conditions: "小家電集中在一側，210 公分為扣除固定設備後可用長度"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:COUNTER",
    subject_name: "備料檯面",
    record_id: "DY-DEMO-01:KITCHEN:COUNTER:prep_target_cm",
    field: "prep_target_cm",
    value: 90,
    unit: "cm",
    value_type: "number",
    conditions: "小家電集中在一側，210 公分為扣除固定設備後可用長度"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:AISLE",
    subject_name: "廚房通道",
    record_id: "DY-DEMO-01:KITCHEN:AISLE:aisle_closed_cm",
    field: "aisle_closed_cm",
    value: 120,
    unit: "cm",
    value_type: "number",
    conditions: "各情境取同一段通道的最窄處；門檻為示範設定"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:AISLE",
    subject_name: "廚房通道",
    record_id: "DY-DEMO-01:KITCHEN:AISLE:fridge_open_clearance_cm",
    field: "fridge_open_clearance_cm",
    value: 77,
    unit: "cm",
    value_type: "number",
    conditions: "各情境取同一段通道的最窄處；門檻為示範設定"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:AISLE",
    subject_name: "廚房通道",
    record_id: "DY-DEMO-01:KITCHEN:AISLE:oven_open_clearance_cm",
    field: "oven_open_clearance_cm",
    value: 68,
    unit: "cm",
    value_type: "number",
    conditions: "各情境取同一段通道的最窄處；門檻為示範設定"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:AISLE",
    subject_name: "廚房通道",
    record_id: "DY-DEMO-01:KITCHEN:AISLE:fridge_and_oven_open_clearance_cm",
    field: "fridge_and_oven_open_clearance_cm",
    value: 59,
    unit: "cm",
    value_type: "number",
    conditions: "各情境取同一段通道的最窄處；門檻為示範設定"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:AISLE",
    subject_name: "廚房通道",
    record_id: "DY-DEMO-01:KITCHEN:AISLE:single_person_target_cm",
    field: "single_person_target_cm",
    value: 65,
    unit: "cm",
    value_type: "number",
    conditions: "各情境取同一段通道的最窄處；門檻為示範設定"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:VENT",
    subject_name: "爐具上方排風",
    record_id: "DY-DEMO-01:KITCHEN:VENT:exhaust_mode",
    field: "exhaust_mode",
    value: "外排式",
    unit: "",
    value_type: "text",
    conditions: "示範單次試煮；九分鐘為模擬觀察"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:VENT",
    subject_name: "爐具上方排風",
    record_id: "DY-DEMO-01:KITCHEN:VENT:exhaust_destination",
    field: "exhaust_destination",
    value: "外牆通風口",
    unit: "",
    value_type: "text",
    conditions: "示範單次試煮；九分鐘為模擬觀察"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:VENT",
    subject_name: "爐具上方排風",
    record_id: "DY-DEMO-01:KITCHEN:VENT:odor_clear_time_min",
    field: "odor_clear_time_min",
    value: 9,
    unit: "min",
    value_type: "number",
    conditions: "示範單次試煮；九分鐘為模擬觀察"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:SINK",
    subject_name: "廚房水槽",
    record_id: "DY-DEMO-01:KITCHEN:SINK:flow_test_volume_l",
    field: "flow_test_volume_l",
    value: 5,
    unit: "L",
    value_type: "number",
    conditions: "示範用水，量測點為廚房水龍頭"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:SINK",
    subject_name: "廚房水槽",
    record_id: "DY-DEMO-01:KITCHEN:SINK:flow_test_duration_s",
    field: "flow_test_duration_s",
    value: 36,
    unit: "s",
    value_type: "number",
    conditions: "示範用水，量測點為廚房水龍頭"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:SINK",
    subject_name: "廚房水槽",
    record_id: "DY-DEMO-01:KITCHEN:SINK:dynamic_pressure_kpa",
    field: "dynamic_pressure_kpa",
    value: 215,
    unit: "kPa",
    value_type: "number",
    conditions: "示範用水，量測點為廚房水龍頭"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:SINK",
    subject_name: "廚房水槽",
    record_id: "DY-DEMO-01:KITCHEN:SINK:drain_observation",
    field: "drain_observation",
    value: "短時測試未見積水",
    unit: "",
    value_type: "text",
    conditions: "示範用水，量測點為廚房水龍頭"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:OUTLET",
    subject_name: "廚房檯面插座",
    record_id: "DY-DEMO-01:KITCHEN:OUTLET:outlets_total_count",
    field: "outlets_total_count",
    value: 5,
    unit: "個",
    value_type: "number",
    conditions: "小家電放置完成後盤點"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:OUTLET",
    subject_name: "廚房檯面插座",
    record_id: "DY-DEMO-01:KITCHEN:OUTLET:outlets_accessible_count",
    field: "outlets_accessible_count",
    value: 3,
    unit: "個",
    value_type: "number",
    conditions: "小家電放置完成後盤點"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:OUTLET",
    subject_name: "廚房檯面插座",
    record_id: "DY-DEMO-01:KITCHEN:OUTLET:counter_outlet_circuit_count",
    field: "counter_outlet_circuit_count",
    value: 2,
    unit: "個",
    value_type: "number",
    conditions: "小家電放置完成後盤點"
  },
  {
    space_id: "DY-DEMO-01-LIVING",
    space_name: "大客廳",
    subject_id: "DY-DEMO-01:LIVING:DAYLIGHT",
    subject_name: "大客廳採光",
    record_id: "DY-DEMO-01:LIVING:DAYLIGHT:daylight_lux",
    field: "daylight_lux",
    value: 420,
    unit: "lx",
    value_type: "number",
    conditions: "模擬陰天 14:00，在空間中央桌面高度取樣"
  },
  {
    space_id: "DY-DEMO-01-LIVING",
    space_name: "大客廳",
    subject_id: "DY-DEMO-01:LIVING:DAYLIGHT",
    subject_name: "大客廳採光",
    record_id: "DY-DEMO-01:LIVING:DAYLIGHT:window_orientation",
    field: "window_orientation",
    value: "東南",
    unit: "",
    value_type: "text",
    conditions: "模擬陰天 14:00，在空間中央桌面高度取樣"
  },
  {
    space_id: "DY-DEMO-01-LIVING",
    space_name: "大客廳",
    subject_id: "DY-DEMO-01:LIVING:DAYLIGHT",
    subject_name: "大客廳採光",
    record_id: "DY-DEMO-01:LIVING:DAYLIGHT:lights_on",
    field: "lights_on",
    value: false,
    unit: "",
    value_type: "boolean",
    conditions: "模擬陰天 14:00，在空間中央桌面高度取樣"
  },
  {
    space_id: "DY-DEMO-01-RECEPTION",
    space_name: "會客廳",
    subject_id: "DY-DEMO-01:RECEPTION:DAYLIGHT",
    subject_name: "會客廳採光",
    record_id: "DY-DEMO-01:RECEPTION:DAYLIGHT:daylight_lux",
    field: "daylight_lux",
    value: 295,
    unit: "lx",
    value_type: "number",
    conditions: "同一模擬陰天 14:00，在空間中央桌面高度取樣"
  },
  {
    space_id: "DY-DEMO-01-RECEPTION",
    space_name: "會客廳",
    subject_id: "DY-DEMO-01:RECEPTION:DAYLIGHT",
    subject_name: "會客廳採光",
    record_id: "DY-DEMO-01:RECEPTION:DAYLIGHT:window_orientation",
    field: "window_orientation",
    value: "東南",
    unit: "",
    value_type: "text",
    conditions: "同一模擬陰天 14:00，在空間中央桌面高度取樣"
  },
  {
    space_id: "DY-DEMO-01-RECEPTION",
    space_name: "會客廳",
    subject_id: "DY-DEMO-01:RECEPTION:DAYLIGHT",
    subject_name: "會客廳採光",
    record_id: "DY-DEMO-01:RECEPTION:DAYLIGHT:lights_on",
    field: "lights_on",
    value: false,
    unit: "",
    value_type: "boolean",
    conditions: "同一模擬陰天 14:00，在空間中央桌面高度取樣"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:DAYLIGHT",
    subject_name: "廚房採光",
    record_id: "DY-DEMO-01:KITCHEN:DAYLIGHT:daylight_lux",
    field: "daylight_lux",
    value: 250,
    unit: "lx",
    value_type: "number",
    conditions: "同一模擬陰天 14:00，在空間中央桌面高度取樣"
  },
  {
    space_id: "DY-DEMO-01-KITCHEN",
    space_name: "廚房",
    subject_id: "DY-DEMO-01:KITCHEN:DAYLIGHT",
    subject_name: "廚房採光",
    record_id: "DY-DEMO-01:KITCHEN:DAYLIGHT:lights_on",
    field: "lights_on",
    value: false,
    unit: "",
    value_type: "boolean",
    conditions: "同一模擬陰天 14:00，在空間中央桌面高度取樣"
  },
  {
    space_id: "DY-DEMO-01-DRESS",
    space_name: "更衣間",
    subject_id: "DY-DEMO-01:DRESS:STORAGE",
    subject_name: "更衣間收納",
    record_id: "DY-DEMO-01:DRESS:STORAGE:cabinet_inner_width_cm",
    field: "cabinet_inner_width_cm",
    value: 72,
    unit: "cm",
    value_type: "number",
    conditions: "單件行李箱直立放入，開口與櫃內尺寸分開記錄"
  },
  {
    space_id: "DY-DEMO-01-DRESS",
    space_name: "更衣間",
    subject_id: "DY-DEMO-01:DRESS:STORAGE",
    subject_name: "更衣間收納",
    record_id: "DY-DEMO-01:DRESS:STORAGE:cabinet_inner_depth_cm",
    field: "cabinet_inner_depth_cm",
    value: 56,
    unit: "cm",
    value_type: "number",
    conditions: "單件行李箱直立放入，開口與櫃內尺寸分開記錄"
  },
  {
    space_id: "DY-DEMO-01-DRESS",
    space_name: "更衣間",
    subject_id: "DY-DEMO-01:DRESS:STORAGE",
    subject_name: "更衣間收納",
    record_id: "DY-DEMO-01:DRESS:STORAGE:cabinet_inner_height_cm",
    field: "cabinet_inner_height_cm",
    value: 105,
    unit: "cm",
    value_type: "number",
    conditions: "單件行李箱直立放入，開口與櫃內尺寸分開記錄"
  },
  {
    space_id: "DY-DEMO-01-DRESS",
    space_name: "更衣間",
    subject_id: "DY-DEMO-01:DRESS:STORAGE",
    subject_name: "更衣間收納",
    record_id: "DY-DEMO-01:DRESS:STORAGE:suitcase_width_cm",
    field: "suitcase_width_cm",
    value: 49,
    unit: "cm",
    value_type: "number",
    conditions: "單件行李箱直立放入，開口與櫃內尺寸分開記錄"
  },
  {
    space_id: "DY-DEMO-01-DRESS",
    space_name: "更衣間",
    subject_id: "DY-DEMO-01:DRESS:STORAGE",
    subject_name: "更衣間收納",
    record_id: "DY-DEMO-01:DRESS:STORAGE:suitcase_depth_cm",
    field: "suitcase_depth_cm",
    value: 31,
    unit: "cm",
    value_type: "number",
    conditions: "單件行李箱直立放入，開口與櫃內尺寸分開記錄"
  },
  {
    space_id: "DY-DEMO-01-DRESS",
    space_name: "更衣間",
    subject_id: "DY-DEMO-01:DRESS:STORAGE",
    subject_name: "更衣間收納",
    record_id: "DY-DEMO-01:DRESS:STORAGE:suitcase_height_cm",
    field: "suitcase_height_cm",
    value: 75,
    unit: "cm",
    value_type: "number",
    conditions: "單件行李箱直立放入，開口與櫃內尺寸分開記錄"
  },
  {
    space_id: "DY-DEMO-01-DRESS",
    space_name: "更衣間",
    subject_id: "DY-DEMO-01:DRESS:STORAGE",
    subject_name: "更衣間收納",
    record_id: "DY-DEMO-01:DRESS:STORAGE:access_opening_width_cm",
    field: "access_opening_width_cm",
    value: 62,
    unit: "cm",
    value_type: "number",
    conditions: "單件行李箱直立放入，開口與櫃內尺寸分開記錄"
  },
  {
    space_id: "DY-DEMO-01-LIVING",
    space_name: "大客廳",
    subject_id: "DY-DEMO-01:LIVING:LAYOUT",
    subject_name: "大客廳配置",
    record_id: "DY-DEMO-01:LIVING:LAYOUT:passage_clearance_cm",
    field: "passage_clearance_cm",
    value: 93,
    unit: "cm",
    value_type: "number",
    conditions: "示範家具擺放完成後，保留的最窄走道及觀看距離"
  },
  {
    space_id: "DY-DEMO-01-LIVING",
    space_name: "大客廳",
    subject_id: "DY-DEMO-01:LIVING:LAYOUT",
    subject_name: "大客廳配置",
    record_id: "DY-DEMO-01:LIVING:LAYOUT:viewing_distance_cm",
    field: "viewing_distance_cm",
    value: 260,
    unit: "cm",
    value_type: "number",
    conditions: "示範家具擺放完成後，保留的最窄走道及觀看距離"
  },
  {
    space_id: "DY-DEMO-01-LIVING",
    space_name: "大客廳",
    subject_id: "DY-DEMO-01:LIVING:LAYOUT",
    subject_name: "大客廳配置",
    record_id: "DY-DEMO-01:LIVING:LAYOUT:target_passage_cm",
    field: "target_passage_cm",
    value: 80,
    unit: "cm",
    value_type: "number",
    conditions: "示範家具擺放完成後，保留的最窄走道及觀看距離"
  },
  {
    space_id: "DY-DEMO-01-LIVING",
    space_name: "大客廳",
    subject_id: "DY-DEMO-01:LIVING:LAYOUT",
    subject_name: "大客廳配置",
    record_id: "DY-DEMO-01:LIVING:LAYOUT:ceiling_clear_height_cm",
    field: "ceiling_clear_height_cm",
    value: 252,
    unit: "cm",
    value_type: "number",
    conditions: "示範家具擺放完成後，保留的最窄走道及觀看距離"
  },
  {
    space_id: "DY-DEMO-01-RECEPTION",
    space_name: "會客廳",
    subject_id: "DY-DEMO-01:RECEPTION:SEATING",
    subject_name: "會客桌椅",
    record_id: "DY-DEMO-01:RECEPTION:SEATING:table_width_cm",
    field: "table_width_cm",
    value: 85,
    unit: "cm",
    value_type: "number",
    conditions: "示範桌椅配置，椅後可用距離為模擬值"
  },
  {
    space_id: "DY-DEMO-01-RECEPTION",
    space_name: "會客廳",
    subject_id: "DY-DEMO-01:RECEPTION:SEATING",
    subject_name: "會客桌椅",
    record_id: "DY-DEMO-01:RECEPTION:SEATING:table_length_cm",
    field: "table_length_cm",
    value: 150,
    unit: "cm",
    value_type: "number",
    conditions: "示範桌椅配置，椅後可用距離為模擬值"
  },
  {
    space_id: "DY-DEMO-01-RECEPTION",
    space_name: "會客廳",
    subject_id: "DY-DEMO-01:RECEPTION:SEATING",
    subject_name: "會客桌椅",
    record_id: "DY-DEMO-01:RECEPTION:SEATING:seat_count",
    field: "seat_count",
    value: 4,
    unit: "個",
    value_type: "number",
    conditions: "示範桌椅配置，椅後可用距離為模擬值"
  },
  {
    space_id: "DY-DEMO-01-RECEPTION",
    space_name: "會客廳",
    subject_id: "DY-DEMO-01:RECEPTION:SEATING",
    subject_name: "會客桌椅",
    record_id: "DY-DEMO-01:RECEPTION:SEATING:chair_pullout_clearance_cm",
    field: "chair_pullout_clearance_cm",
    value: 80,
    unit: "cm",
    value_type: "number",
    conditions: "示範桌椅配置，椅後可用距離為模擬值"
  },
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:KITCHEN:ENV-C09:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 180, unit: "lx", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:KITCHEN:ENV-C09:ambient_noise_dba", field: "ambient_noise_dba", value: 43, unit: "dBA", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:KITCHEN:ENV-C09:room_temp_c", field: "room_temp_c", value: 25, unit: "°C", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:KITCHEN:ENV-C09:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 64, unit: "%", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:KITCHEN:ENV-C12:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 288, unit: "lx", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:KITCHEN:ENV-C12:ambient_noise_dba", field: "ambient_noise_dba", value: 46, unit: "dBA", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:KITCHEN:ENV-C12:room_temp_c", field: "room_temp_c", value: 27, unit: "°C", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:KITCHEN:ENV-C12:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 61, unit: "%", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S14:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 396, unit: "lx", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S14:ambient_noise_dba", field: "ambient_noise_dba", value: 49, unit: "dBA", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S14:room_temp_c", field: "room_temp_c", value: 29, unit: "°C", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S14:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 56, unit: "%", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S17:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 117, unit: "lx", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S17:ambient_noise_dba", field: "ambient_noise_dba", value: 45, unit: "dBA", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S17:room_temp_c", field: "room_temp_c", value: 28, unit: "°C", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S17:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 60, unit: "%", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S20:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 16, unit: "lx", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S20:ambient_noise_dba", field: "ambient_noise_dba", value: 41, unit: "dBA", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S20:room_temp_c", field: "room_temp_c", value: 26, unit: "°C", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:KITCHEN:ENV-S20:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 65, unit: "%", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:LIVING:ENV-C09:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 295, unit: "lx", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:LIVING:ENV-C09:ambient_noise_dba", field: "ambient_noise_dba", value: 36, unit: "dBA", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:LIVING:ENV-C09:room_temp_c", field: "room_temp_c", value: 24, unit: "°C", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:LIVING:ENV-C09:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 63, unit: "%", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:LIVING:ENV-C12:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 472, unit: "lx", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:LIVING:ENV-C12:ambient_noise_dba", field: "ambient_noise_dba", value: 39, unit: "dBA", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:LIVING:ENV-C12:room_temp_c", field: "room_temp_c", value: 26, unit: "°C", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:LIVING:ENV-C12:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 60, unit: "%", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:LIVING:ENV-S14:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 649, unit: "lx", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:LIVING:ENV-S14:ambient_noise_dba", field: "ambient_noise_dba", value: 42, unit: "dBA", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:LIVING:ENV-S14:room_temp_c", field: "room_temp_c", value: 28, unit: "°C", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:LIVING:ENV-S14:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 55, unit: "%", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:LIVING:ENV-S17:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 192, unit: "lx", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:LIVING:ENV-S17:ambient_noise_dba", field: "ambient_noise_dba", value: 38, unit: "dBA", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:LIVING:ENV-S17:room_temp_c", field: "room_temp_c", value: 27, unit: "°C", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:LIVING:ENV-S17:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 59, unit: "%", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:LIVING:ENV-S20:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 27, unit: "lx", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:LIVING:ENV-S20:ambient_noise_dba", field: "ambient_noise_dba", value: 34, unit: "dBA", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:LIVING:ENV-S20:room_temp_c", field: "room_temp_c", value: 25, unit: "°C", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:LIVING:ENV-S20:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 64, unit: "%", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:RECEPTION:ENV-C09:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 210, unit: "lx", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:RECEPTION:ENV-C09:ambient_noise_dba", field: "ambient_noise_dba", value: 39, unit: "dBA", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:RECEPTION:ENV-C09:room_temp_c", field: "room_temp_c", value: 24, unit: "°C", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:RECEPTION:ENV-C09:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 63, unit: "%", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:RECEPTION:ENV-C12:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 336, unit: "lx", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:RECEPTION:ENV-C12:ambient_noise_dba", field: "ambient_noise_dba", value: 42, unit: "dBA", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:RECEPTION:ENV-C12:room_temp_c", field: "room_temp_c", value: 26, unit: "°C", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:RECEPTION:ENV-C12:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 60, unit: "%", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S14:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 462, unit: "lx", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S14:ambient_noise_dba", field: "ambient_noise_dba", value: 45, unit: "dBA", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S14:room_temp_c", field: "room_temp_c", value: 28, unit: "°C", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S14:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 55, unit: "%", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S17:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 136, unit: "lx", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S17:ambient_noise_dba", field: "ambient_noise_dba", value: 41, unit: "dBA", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S17:room_temp_c", field: "room_temp_c", value: 27, unit: "°C", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S17:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 59, unit: "%", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S20:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 19, unit: "lx", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S20:ambient_noise_dba", field: "ambient_noise_dba", value: 37, unit: "dBA", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S20:room_temp_c", field: "room_temp_c", value: 25, unit: "°C", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:RECEPTION:ENV-S20:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 64, unit: "%", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:DRESS:ENV-C09:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 72, unit: "lx", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:DRESS:ENV-C09:ambient_noise_dba", field: "ambient_noise_dba", value: 32, unit: "dBA", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:DRESS:ENV-C09:room_temp_c", field: "room_temp_c", value: 23, unit: "°C", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-C09", subject_name: "環境觀測｜陰天 09:00", record_id: "DY-DEMO-01:DRESS:ENV-C09:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 62, unit: "%", value_type: "number", conditions: "模擬陰天 09:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:DRESS:ENV-C12:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 115, unit: "lx", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:DRESS:ENV-C12:ambient_noise_dba", field: "ambient_noise_dba", value: 35, unit: "dBA", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:DRESS:ENV-C12:room_temp_c", field: "room_temp_c", value: 25, unit: "°C", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-C12", subject_name: "環境觀測｜陰天 12:00", record_id: "DY-DEMO-01:DRESS:ENV-C12:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 59, unit: "%", value_type: "number", conditions: "模擬陰天 12:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:DRESS:ENV-S14:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 158, unit: "lx", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:DRESS:ENV-S14:ambient_noise_dba", field: "ambient_noise_dba", value: 38, unit: "dBA", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:DRESS:ENV-S14:room_temp_c", field: "room_temp_c", value: 27, unit: "°C", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S14", subject_name: "環境觀測｜晴天 14:00", record_id: "DY-DEMO-01:DRESS:ENV-S14:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 54, unit: "%", value_type: "number", conditions: "模擬晴天 14:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:DRESS:ENV-S17:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 47, unit: "lx", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:DRESS:ENV-S17:ambient_noise_dba", field: "ambient_noise_dba", value: 34, unit: "dBA", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:DRESS:ENV-S17:room_temp_c", field: "room_temp_c", value: 26, unit: "°C", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S17", subject_name: "環境觀測｜晴天 17:00", record_id: "DY-DEMO-01:DRESS:ENV-S17:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 58, unit: "%", value_type: "number", conditions: "模擬晴天 17:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:DRESS:ENV-S20:ambient_illuminance_lux", field: "ambient_illuminance_lux", value: 6, unit: "lx", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:DRESS:ENV-S20:ambient_noise_dba", field: "ambient_noise_dba", value: 30, unit: "dBA", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:DRESS:ENV-S20:room_temp_c", field: "room_temp_c", value: 24, unit: "°C", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:ENV-S20", subject_name: "環境觀測｜晴天 20:00", record_id: "DY-DEMO-01:DRESS:ENV-S20:room_relative_humidity_pct", field: "room_relative_humidity_pct", value: 63, unit: "%", value_type: "number", conditions: "模擬晴天 20:00，關窗，室內燈與空調關閉。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:DRAWER", subject_name: "抽屜收納", record_id: "DY-DEMO-01:KITCHEN:DRAWER:inner_width_cm", field: "inner_width_cm", value: 68, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:DRAWER", subject_name: "抽屜收納", record_id: "DY-DEMO-01:KITCHEN:DRAWER:inner_depth_cm", field: "inner_depth_cm", value: 46, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:DRAWER", subject_name: "抽屜收納", record_id: "DY-DEMO-01:KITCHEN:DRAWER:inner_height_cm", field: "inner_height_cm", value: 12, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:DRAWER", subject_name: "抽屜收納", record_id: "DY-DEMO-01:KITCHEN:DRAWER:divider_count", field: "divider_count", value: 3, unit: "個", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:COOKTOP", subject_name: "爐具周邊", record_id: "DY-DEMO-01:KITCHEN:COOKTOP:cooktop_width_cm", field: "cooktop_width_cm", value: 75, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:COOKTOP", subject_name: "爐具周邊", record_id: "DY-DEMO-01:KITCHEN:COOKTOP:left_clearance_cm", field: "left_clearance_cm", value: 45, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:COOKTOP", subject_name: "爐具周邊", record_id: "DY-DEMO-01:KITCHEN:COOKTOP:right_clearance_cm", field: "right_clearance_cm", value: 38, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-KITCHEN", space_name: "廚房", subject_id: "DY-DEMO-01:KITCHEN:COOKTOP", subject_name: "爐具周邊", record_id: "DY-DEMO-01:KITCHEN:COOKTOP:grease_filter_present", field: "grease_filter_present", value: true, unit: "", value_type: "boolean", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:MOVE", subject_name: "沙發搬運", record_id: "DY-DEMO-01:LIVING:MOVE:package_narrow_side_cm", field: "package_narrow_side_cm", value: 82, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:MOVE", subject_name: "沙發搬運", record_id: "DY-DEMO-01:LIVING:MOVE:entry_min_clearance_cm", field: "entry_min_clearance_cm", value: 91, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:MOVE", subject_name: "沙發搬運", record_id: "DY-DEMO-01:LIVING:MOVE:corner_available_width_cm", field: "corner_available_width_cm", value: 125, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:MOVE", subject_name: "沙發搬運", record_id: "DY-DEMO-01:LIVING:MOVE:corner_test_completed", field: "corner_test_completed", value: false, unit: "", value_type: "boolean", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:TV", subject_name: "電視牆接口", record_id: "DY-DEMO-01:LIVING:TV:outlets_total_count", field: "outlets_total_count", value: 5, unit: "個", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:TV", subject_name: "電視牆接口", record_id: "DY-DEMO-01:LIVING:TV:outlets_accessible_count", field: "outlets_accessible_count", value: 3, unit: "個", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:TV", subject_name: "電視牆接口", record_id: "DY-DEMO-01:LIVING:TV:has_ethernet_port", field: "has_ethernet_port", value: true, unit: "", value_type: "boolean", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-LIVING", space_name: "大客廳", subject_id: "DY-DEMO-01:LIVING:TV", subject_name: "電視牆接口", record_id: "DY-DEMO-01:LIVING:TV:has_cable_pass_through", field: "has_cable_pass_through", value: true, unit: "", value_type: "boolean", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:TABLE", subject_name: "會客桌與動線", record_id: "DY-DEMO-01:RECEPTION:TABLE:seated_clearance_cm", field: "seated_clearance_cm", value: 89, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:TABLE", subject_name: "會客桌與動線", record_id: "DY-DEMO-01:RECEPTION:TABLE:chair_pulled_out_clearance_cm", field: "chair_pulled_out_clearance_cm", value: 68, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:TABLE", subject_name: "會客桌與動線", record_id: "DY-DEMO-01:RECEPTION:TABLE:single_person_target_cm", field: "single_person_target_cm", value: 65, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-RECEPTION", space_name: "會客廳", subject_id: "DY-DEMO-01:RECEPTION:TABLE", subject_name: "會客桌與動線", record_id: "DY-DEMO-01:RECEPTION:TABLE:door_swing_conflict", field: "door_swing_conflict", value: false, unit: "", value_type: "boolean", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:WARDROBE", subject_name: "衣櫃掛衣區", record_id: "DY-DEMO-01:DRESS:WARDROBE:rail_length_cm", field: "rail_length_cm", value: 115, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:WARDROBE", subject_name: "衣櫃掛衣區", record_id: "DY-DEMO-01:DRESS:WARDROBE:short_garment_clear_height_cm", field: "short_garment_clear_height_cm", value: 96, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:WARDROBE", subject_name: "衣櫃掛衣區", record_id: "DY-DEMO-01:DRESS:WARDROBE:long_garment_clear_height_cm", field: "long_garment_clear_height_cm", value: 147, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:WARDROBE", subject_name: "衣櫃掛衣區", record_id: "DY-DEMO-01:DRESS:WARDROBE:door_clearance_cm", field: "door_clearance_cm", value: 86, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:LIGHT", subject_name: "更衣間補光", record_id: "DY-DEMO-01:DRESS:LIGHT:task_lighting_present", field: "task_lighting_present", value: true, unit: "", value_type: "boolean", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:LIGHT", subject_name: "更衣間補光", record_id: "DY-DEMO-01:DRESS:LIGHT:task_illuminance_lux", field: "task_illuminance_lux", value: 385, unit: "lx", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:LIGHT", subject_name: "更衣間補光", record_id: "DY-DEMO-01:DRESS:LIGHT:mirror_present", field: "mirror_present", value: true, unit: "", value_type: "boolean", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-DRESS", space_name: "更衣間", subject_id: "DY-DEMO-01:DRESS:LIGHT", subject_name: "更衣間補光", record_id: "DY-DEMO-01:DRESS:LIGHT:switch_height_cm", field: "switch_height_cm", value: 110, unit: "cm", value_type: "number", conditions: "室內配置示範值。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER",subject_name: "備料區設備位置",record_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER:socket_height_cm",field: "socket_height_cm",value: 112,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER",subject_name: "備料區設備位置",record_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER:sink_to_cooktop_cm",field: "sink_to_cooktop_cm",value: 165,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER",subject_name: "備料區設備位置",record_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER:outlet_to_sink_cm",field: "outlet_to_sink_cm",value: 72,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER",subject_name: "備料區設備位置",record_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER:task_light_present",field: "task_light_present",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER",subject_name: "備料區設備位置",record_id: "DY-DEMO-01:KITCHEN:PREP-SHOULDER:counter_height_cm",field: "counter_height_cm",value: 88,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:UNDER-SINK",subject_name: "水槽下櫃與維護",record_id: "DY-DEMO-01:KITCHEN:UNDER-SINK:cabinet_inner_width_cm",field: "cabinet_inner_width_cm",value: 65,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:UNDER-SINK",subject_name: "水槽下櫃與維護",record_id: "DY-DEMO-01:KITCHEN:UNDER-SINK:cabinet_inner_depth_cm",field: "cabinet_inner_depth_cm",value: 48,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:UNDER-SINK",subject_name: "水槽下櫃與維護",record_id: "DY-DEMO-01:KITCHEN:UNDER-SINK:shutoff_accessible",field: "shutoff_accessible",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:UNDER-SINK",subject_name: "水槽下櫃與維護",record_id: "DY-DEMO-01:KITCHEN:UNDER-SINK:drain_trap_accessible",field: "drain_trap_accessible",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:UNDER-SINK",subject_name: "水槽下櫃與維護",record_id: "DY-DEMO-01:KITCHEN:UNDER-SINK:leak_sensor_present",field: "leak_sensor_present",value: false,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:WASTE",subject_name: "廚房分類收納",record_id: "DY-DEMO-01:KITCHEN:WASTE:bin_count",field: "bin_count",value: 3,unit: "個",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:WASTE",subject_name: "廚房分類收納",record_id: "DY-DEMO-01:KITCHEN:WASTE:recycling_bin_capacity_l",field: "recycling_bin_capacity_l",value: 24,unit: "L",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:WASTE",subject_name: "廚房分類收納",record_id: "DY-DEMO-01:KITCHEN:WASTE:general_bin_capacity_l",field: "general_bin_capacity_l",value: 18,unit: "L",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:WASTE",subject_name: "廚房分類收納",record_id: "DY-DEMO-01:KITCHEN:WASTE:pullout_clearance_cm",field: "pullout_clearance_cm",value: 76,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-KITCHEN",space_name: "廚房",subject_id: "DY-DEMO-01:KITCHEN:WASTE",subject_name: "廚房分類收納",record_id: "DY-DEMO-01:KITCHEN:WASTE:bin_cabinet_ventilated",field: "bin_cabinet_ventilated",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:WINDOW",subject_name: "大客廳窗與遮陽",record_id: "DY-DEMO-01:LIVING:WINDOW:window_width_cm",field: "window_width_cm",value: 220,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:WINDOW",subject_name: "大客廳窗與遮陽",record_id: "DY-DEMO-01:LIVING:WINDOW:window_height_cm",field: "window_height_cm",value: 145,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:WINDOW",subject_name: "大客廳窗與遮陽",record_id: "DY-DEMO-01:LIVING:WINDOW:sill_height_cm",field: "sill_height_cm",value: 55,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:WINDOW",subject_name: "大客廳窗與遮陽",record_id: "DY-DEMO-01:LIVING:WINDOW:opens_to_exterior",field: "opens_to_exterior",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:WINDOW",subject_name: "大客廳窗與遮陽",record_id: "DY-DEMO-01:LIVING:WINDOW:blackout_curtain_present",field: "blackout_curtain_present",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:AC",subject_name: "室內冷氣與檢修",record_id: "DY-DEMO-01:LIVING:AC:indoor_unit_height_cm",field: "indoor_unit_height_cm",value: 215,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:AC",subject_name: "室內冷氣與檢修",record_id: "DY-DEMO-01:LIVING:AC:front_service_clearance_cm",field: "front_service_clearance_cm",value: 83,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:AC",subject_name: "室內冷氣與檢修",record_id: "DY-DEMO-01:LIVING:AC:remote_present",field: "remote_present",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:AC",subject_name: "室內冷氣與檢修",record_id: "DY-DEMO-01:LIVING:AC:filter_cleaned_on",field: "filter_cleaned_on",value: "2025-07-04",unit: "",value_type: "text",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:AC",subject_name: "室內冷氣與檢修",record_id: "DY-DEMO-01:LIVING:AC:drain_destination",field: "drain_destination",value: "陽臺排水口",unit: "",value_type: "text",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT",subject_name: "客廳通道照明",record_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT:night_lighting_present",field: "night_lighting_present",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT",subject_name: "客廳通道照明",record_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT:switch_height_cm",field: "switch_height_cm",value: 110,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT",subject_name: "客廳通道照明",record_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT:switch_distance_from_entry_cm",field: "switch_distance_from_entry_cm",value: 62,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT",subject_name: "客廳通道照明",record_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT:step_height_cm",field: "step_height_cm",value: 0,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-LIVING",space_name: "大客廳",subject_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT",subject_name: "客廳通道照明",record_id: "DY-DEMO-01:LIVING:PASSAGE-LIGHT:passage_light_level_lux",field: "passage_light_level_lux",value: 110,unit: "lx",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:WORK-AREA",subject_name: "會客廳臨時工作點",record_id: "DY-DEMO-01:RECEPTION:WORK-AREA:table_height_cm",field: "table_height_cm",value: 74,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:WORK-AREA",subject_name: "會客廳臨時工作點",record_id: "DY-DEMO-01:RECEPTION:WORK-AREA:table_usable_depth_cm",field: "table_usable_depth_cm",value: 60,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:WORK-AREA",subject_name: "會客廳臨時工作點",record_id: "DY-DEMO-01:RECEPTION:WORK-AREA:outlets_accessible_count",field: "outlets_accessible_count",value: 2,unit: "個",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:WORK-AREA",subject_name: "會客廳臨時工作點",record_id: "DY-DEMO-01:RECEPTION:WORK-AREA:wifi_signal_dbm",field: "wifi_signal_dbm",value: -61,unit: "dBm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:WORK-AREA",subject_name: "會客廳臨時工作點",record_id: "DY-DEMO-01:RECEPTION:WORK-AREA:daylight_glare_observed",field: "daylight_glare_observed",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET",subject_name: "會客廳展示櫃",record_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET:cabinet_inner_width_cm",field: "cabinet_inner_width_cm",value: 80,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET",subject_name: "會客廳展示櫃",record_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET:cabinet_inner_depth_cm",field: "cabinet_inner_depth_cm",value: 39,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET",subject_name: "會客廳展示櫃",record_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET:cabinet_inner_height_cm",field: "cabinet_inner_height_cm",value: 92,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET",subject_name: "會客廳展示櫃",record_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET:adjustable_shelf_count",field: "adjustable_shelf_count",value: 3,unit: "個",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-RECEPTION",space_name: "會客廳",subject_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET",subject_name: "會客廳展示櫃",record_id: "DY-DEMO-01:RECEPTION:DISPLAY-CABINET:wall_anchored",field: "wall_anchored",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE",subject_name: "更衣間抽屜與走道",record_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE:drawer_pullout_depth_cm",field: "drawer_pullout_depth_cm",value: 42,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE",subject_name: "更衣間抽屜與走道",record_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE:passage_closed_cm",field: "passage_closed_cm",value: 101,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE",subject_name: "更衣間抽屜與走道",record_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE:passage_drawer_open_cm",field: "passage_drawer_open_cm",value: 59,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE",subject_name: "更衣間抽屜與走道",record_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE:single_person_target_cm",field: "single_person_target_cm",value: 65,unit: "cm",value_type: "number",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE",subject_name: "更衣間抽屜與走道",record_id: "DY-DEMO-01:DRESS:DRAWER-CLEARANCE:drawer_has_soft_close",field: "drawer_has_soft_close",value: true,unit: "",value_type: "boolean",conditions: "室內配置、設備盤點或維護的示範紀錄。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE",subject_name: "更衣間收納與防潮",record_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE:before_ventilation_humidity_pct",field: "before_ventilation_humidity_pct",value: 73,unit: "%",value_type: "number",conditions: "模擬單次通風前後觀測，設備運轉 20 分鐘。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE",subject_name: "更衣間收納與防潮",record_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE:after_ventilation_humidity_pct",field: "after_ventilation_humidity_pct",value: 64,unit: "%",value_type: "number",conditions: "模擬單次通風前後觀測，設備運轉 20 分鐘。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE",subject_name: "更衣間收納與防潮",record_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE:ventilation_duration_min",field: "ventilation_duration_min",value: 20,unit: "min",value_type: "number",conditions: "模擬單次通風前後觀測，設備運轉 20 分鐘。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE",subject_name: "更衣間收納與防潮",record_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE:cabinet_has_vent_grille",field: "cabinet_has_vent_grille",value: true,unit: "",value_type: "boolean",conditions: "模擬單次通風前後觀測，設備運轉 20 分鐘。"},
{space_id: "DY-DEMO-01-DRESS",space_name: "更衣間",subject_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE",subject_name: "更衣間收納與防潮",record_id: "DY-DEMO-01:DRESS:HUMIDITY-CARE:desiccant_tray_present",field: "desiccant_tray_present",value: true,unit: "",value_type: "boolean",conditions: "模擬單次通風前後觀測，設備運轉 20 分鐘。"}
] AS row
MERGE (p:Property {property_id: 'DY-DEMO-01'})
SET p.data_origin = 'synthetic'
MERGE (s:Space {space_id: row.space_id})
SET s.name = row.space_name
MERGE (p)-[:HAS_SPACE]->(s)
MERGE (o:IndoorObject {subject_id: row.subject_id})
SET o.name = row.subject_name
MERGE (s)-[:HAS_OBJECT]->(o)
MERGE (r:IndoorRecord {record_id: row.record_id})
SET r.field = row.field, r.value = row.value, r.unit = row.unit,
    r.value_type = row.value_type, r.observation_conditions = row.conditions,
    r.data_origin = 'synthetic'
MERGE (o)-[:HAS_RECORD]->(r)
RETURN count(DISTINCT s) AS demo_spaces, count(DISTINCT r) AS demo_records;

