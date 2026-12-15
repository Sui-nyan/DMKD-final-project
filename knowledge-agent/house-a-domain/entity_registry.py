"""Version-2 entity/record separation and structured, versioned claim projection."""
from pathlib import Path
import json,hashlib
from claims import read as read_history,validate_history

ROOT=Path(__file__).resolve().parent
REGISTRY=ROOT/'data/entity-registry.json'
PARENTS={
 'Building':'PhysicalObject','Equipment':'PhysicalObject','Appliance':'Equipment','Oven':'Appliance','Refrigerator':'Appliance','Cooktop':'Appliance','RangeHood':'Appliance',
 'Furniture':'PhysicalObject','Chair':'Furniture','Table':'Furniture','Sofa':'Furniture','StorageFurniture':'Furniture','CabinetUnit':'StorageFurniture','Wardrobe':'CabinetUnit','Shelf':'StorageFurniture',
 'FixedFixture':'PhysicalObject','Fixture':'FixedFixture','Faucet':'Fixture','Sink':'Fixture','Outlet':'Fixture','ControlPanel':'Equipment','Light':'Equipment',
 'PhysicalComponent':'PhysicalObject','CabinetFront':'PhysicalComponent','Panel':'PhysicalComponent','Surface':'PhysicalComponent','Drawer':'PhysicalComponent','Door':'PhysicalComponent','Window':'PhysicalComponent',
 'MovableObject':'PhysicalObject','Artwork':'MovableObject','Book':'MovableObject','DisplayObject':'MovableObject','DisplayAssembly':'PhysicalObject','Sign':'PhysicalObject','Plant':'PhysicalObject','Mirror':'PhysicalObject','Rug':'MovableObject','Curtain':'PhysicalObject','Accessory':'PhysicalObject'}
RECORD_CLASSES=['ObjectMarker','PhysicalObjectHypothesis','SpaceRecord','SpatialRegionHypothesis','CapturePoint','Scene','Observation','Quote','KnowledgeProfile','KnowledgeAssertion','Source','ProductModel','IdentityReview','InventoryGap','TourCollection','Media','CompetencyQuestion','SalePolicy','AssetRegistration','RegionRegistration','UsageInstruction','InstructionStep','DimensionSpecification','StorageSpecification','ValuationSpecification','QuantityValue','RoleAssignment','UsageRoleConcept','PolicyApplication']

def registry():return json.loads(REGISTRY.read_text(encoding='utf-8'))

def bootstrap_registry():
    if REGISTRY.exists():return
    from claims import now
    stamp=now()
    entries=[('ASSET-A-FRIDGE-01','Refrigerator','接待區整合式冰箱','REC-FR01','使用者先前已明確辨識檯面左側整合式冰箱，並確認其使用影片。'),
      ('ASSET-A-TALL-CABINET-01','CabinetUnit','烤箱旁收納高櫃','REC-C07','使用者先前明確辨識烤箱旁收納高櫃，並確認其使用影片。'),
      ('ASSET-A-OVEN-01','Oven','接待區嵌入式烤箱','REC-E01','使用者先前確認 REC-C06 與 REC-E01 為同一烤箱指認；沿用已修正 REC-E01。')]
    record={'version':'2.0','physicalAssets':[{'id':aid,'houseId':'HOUSE-A','kind':kind,'label':label,'markerIds':[mid],
      'sourceIds':['SRC-A-USER'],'evidence':evidence,'registeredAt':stamp,'confirmationBasis':'priorExplicitUserIdentification'} for aid,kind,label,mid,evidence in entries],
      'physicalSpaces':[],'buildings':[],
      'places':[{'id':'PLACE-A-SHOWROOM','houseId':'HOUSE-A','label':'房屋 A 展示場所','sourceId':'SRC-A-TOUR','boundaryStatus':'identifiedPlaceUnmeasured','buildingId':None},
                {'id':'PLACE-B-SHOWROOM','houseId':'HOUSE-B','label':'房屋 B 展示場所','sourceId':'SRC-B-TOUR','boundaryStatus':'identifiedPlaceUnmeasured','buildingId':None}],
      'note':'Only prior explicit user identifications seed actual object bindings. Unresolved markers remain hypotheses. Place identification does not establish a building identity or room boundary.'}
    REGISTRY.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')

def validate_registry(data,r,canonical):
    objects={o['id']:o for o in data['objects']};spaces={s['id']:s for s in data['spaces']};homes={h['id'] for h in data['houses']}
    seen={};asset_ids=set();canonical_assets={}
    for a in r['physicalAssets']:
        if a['houseId'] not in {'HOUSE-A','HOUSE-B'}:raise ValueError('Unknown physical asset house')
        if a['houseId'] not in homes:continue
        if a['id'] in asset_ids:raise ValueError('Duplicate physical asset ID')
        asset_ids.add(a['id'])
        if not a.get('evidence') or not a.get('sourceIds') or not a.get('registeredAt') or not a['markerIds']:raise ValueError('Physical binding requires evidence, source and registration time')
        if a['kind'] not in PARENTS:raise ValueError('Unknown physical kind')
        for mid in a['markerIds']:
            if mid not in objects or objects[mid]['houseId']!=a['houseId']:raise ValueError('Cross-tour or missing physical marker binding')
            if mid in seen:raise ValueError('Marker has multiple physical referents')
            seen[mid]=a['id'];cid=canonical[mid]
            if cid in canonical_assets and canonical_assets[cid]!=a['id']:raise ValueError('Canonical marker resolves to conflicting physical assets')
            canonical_assets[cid]=a['id']
        if len({canonical[mid] for mid in a['markerIds']})!=1:raise ValueError('Confirm canonical identity before binding multiple markers to one asset')
    region_ids=set();region_records=set()
    for region in r['physicalSpaces']:
        if region['houseId'] not in {'HOUSE-A','HOUSE-B'}:raise ValueError('Unknown physical region house')
        if region['houseId'] not in homes:continue
        if region['id'] in region_ids or not region.get('evidence') or not region.get('sourceIds'):raise ValueError('Region confirmation needs unique ID and evidence')
        region_ids.add(region['id'])
        for rid in region['recordIds']:
            if rid not in spaces or spaces[rid]['houseId']!=region['houseId'] or rid in region_records:raise ValueError('Invalid or duplicate space record binding')
            region_records.add(rid)
    place_ids=set()
    for place in r['places']:
        if place['id'] in place_ids:raise ValueError('Duplicate place ID')
        place_ids.add(place['id'])
    return canonical_assets

def attach_views(data,canonical=None):
    if not REGISTRY.exists():return data
    from domain import resolve,decisions
    homes={h['id'] for h in data['houses']}
    actions=[a for a in decisions(None) if a['leftId'] in {o['id'] for o in data['objects']}]
    canonical=resolve(data,actions) if canonical is None else canonical
    r=registry();bound=validate_registry(data,r,canonical)
    assets={a['id']:a for a in r['physicalAssets'] if a['houseId'] in homes}
    for o in data['objects']:
        cid=canonical[o['id']];aid=bound.get(cid)
        o['markerClass']=o['kind']+'Marker'
        o['entityReference']={'kind':'confirmedPhysicalBinding' if aid else 'unconfirmedPhysicalHypothesis','physicalAssetId':aid,
          'hypothesisId':None if aid else 'HYP-'+cid,'note':'標記 ID 不是物理物件 ID；未確認同一性不宣告獨立實體。'}
    for h in data['houses']:h['semanticKind']='TourCollection';h['buildingId']=None
    data['physicalAssets']=list(assets.values());data['physicalSpaces']=[s for s in r['physicalSpaces'] if s['houseId'] in homes]
    actual_regions={rid:s for s in data['physicalSpaces'] for rid in s['recordIds']}
    for space in data['spaces']:
        region=actual_regions.get(space['id'])
        space['regionReference']={'physicalSpaceId':region['id'] if region else None,'status':'confirmedRegionBinding' if region else 'unconfirmedRegionHypothesis'}
    for point in data['capturePoints']:point['semanticKind']='CapturePointRecord'
    data['identifiedPlaces']=[p for p in r['places'] if p['houseId'] in homes]
    data['semanticVersion']='2.0'
    history=read_history()
    data['claimVersionCounts']={home:sum(c['houseId']==home for c in history['assertions']) for home in homes}
    return data

def main():
    import argparse
    from copy import deepcopy
    from claims import now
    from domain import load_all,resolve,decisions
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    for command in ['bind-object','bind-space']:
        p=sub.add_parser(command);p.add_argument('--house',choices=['HOUSE-A','HOUSE-B'],required=True)
        p.add_argument('--id',required=True);p.add_argument('--label',required=True);p.add_argument('--source',required=True);p.add_argument('--evidence',required=True);p.add_argument('--apply',action='store_true')
        if command=='bind-object':p.add_argument('--markers',nargs='+',required=True);p.add_argument('--kind',choices=sorted(PARENTS),required=True)
        else:p.add_argument('--records',nargs='+',required=True)
    args=parser.parse_args();data=load_all();r=deepcopy(registry());canon=resolve(data,decisions(None))
    if not args.evidence.strip():raise ValueError('Confirmation evidence required')
    if args.source not in {s['id'] for s in data['sources']}:raise ValueError('Use an existing observational/user source; add a documented source to the source registry first')
    if any(x in args.source for x in ['GENERATED','CLASSIFICATION']):raise ValueError('Generated source cannot establish identity')
    if args.source.startswith('SRC-B-' if args.house=='HOUSE-A' else 'SRC-A-'):raise ValueError('Binding source belongs to another house')
    if args.command=='bind-object':
        entry={'id':args.id,'label':args.label,'houseId':args.house,'kind':args.kind,'markerIds':args.markers,'sourceIds':[args.source],'evidence':args.evidence,'registeredAt':now(),'confirmationBasis':'explicitRegistryReview'}
        r['physicalAssets'].append(entry)
    else:
        entry={'id':args.id,'label':args.label,'houseId':args.house,'recordIds':args.records,'sourceIds':[args.source],'evidence':args.evidence,'registeredAt':now()}
        r['physicalSpaces'].append(entry)
    validate_registry(data,r,canon)
    if args.apply:REGISTRY.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'applied':args.apply,'entry':entry,'note':'No marker IDs deleted. Re-export graphs after applying.'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()

