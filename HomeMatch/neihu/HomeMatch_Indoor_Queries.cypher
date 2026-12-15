MATCH p=(:Property {property_id:'NH01'})-[:HAS_TOUR]->(:VirtualTour)
  -[:HAS_SCENE]->(s:TourScene)-[:HAS_OBS]->(o:VisualObservation)
WHERE o.feature CONTAINS '烤箱'
RETURN s.scene_name AS scene, o.visual_evidence AS evidence, o.source_url AS source_url;

MATCH (:Property {property_id:'DEMO-01'})-[:HAS_SPACE]->(s:Space)
  -[:HAS_OBJECT]->(o:IndoorObject {name:'備料檯面'})-[:HAS_RECORD]->(r:IndoorRecord {data_origin:'synthetic'})
WITH s, o, collect(r) AS records
WITH s, o, head([r IN records WHERE r.field='counter_clear_span_cm' | r.value]) AS total_cm,
  head([r IN records WHERE r.field='appliance_occupied_cm' | r.value]) AS occupied_cm,
  head([r IN records WHERE r.field='prep_target_cm' | r.value]) AS target_cm
WHERE total_cm IS NOT NULL AND occupied_cm IS NOT NULL AND target_cm IS NOT NULL
RETURN s.name AS space, total_cm, occupied_cm, total_cm-occupied_cm AS remaining_cm,
  target_cm, total_cm-occupied_cm>=target_cm AS meets_target, 'synthetic' AS data_origin;


MATCH (:Property {property_id:'DEMO-01'})-[:HAS_SPACE]->(s:Space)-[:HAS_OBJECT]->(o:IndoorObject)
  -[:HAS_RECORD]->(r:IndoorRecord {data_origin:'synthetic'})
WHERE r.field IN ['has_exterior_window', 'exhaust_destination']
RETURN s.name AS bathroom, r.field AS field, r.value AS value, r.data_origin AS source
ORDER BY bathroom, field;

MATCH (:Property {property_id:'DEMO-01'})-[:HAS_SPACE]->(:Space)
  -[:HAS_OBJECT]->(:IndoorObject {name:'家電開門動線'})-[:HAS_RECORD]->(r:IndoorRecord {data_origin:'synthetic'})
WITH max(CASE WHEN r.field='fridge_and_oven_open_clearance_cm' THEN r.value END) AS remaining_cm,
     max(CASE WHEN r.field='single_person_target_cm' THEN r.value END) AS target_cm
RETURN remaining_cm, target_cm, remaining_cm >= target_cm AS meets_target, 'synthetic' AS source;
