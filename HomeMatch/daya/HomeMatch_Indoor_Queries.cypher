MATCH (:Property {property_id:'DY01'})-[:HAS_TOUR]->(:VirtualTour)-[:HAS_SCENE]->(s:TourScene)-[:HAS_OBS]->(o:VisualObservation)
RETURN count(DISTINCT s) AS daya_scenes, count(DISTINCT o) AS daya_observations;
MATCH (:Property {property_id:'DY-DEMO-01'})-[:HAS_SPACE]->(:Space)-[:HAS_OBJECT]->(:IndoorObject)-[:HAS_RECORD]->(r:IndoorRecord {data_origin:'synthetic'})
RETURN count(DISTINCT r) AS daya_synthetic_records;
