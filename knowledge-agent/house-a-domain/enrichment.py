"""Scenario knowledge kept separate from observed/confirmed facts."""
import json
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NOTICE = '【生成示例／待確認】以下是專案展示用假設，不是實測尺寸、廠商報價或交屋承諾。'
ROLE_LABEL = {'decoration':'擺設','furniture':'家具','storage':'置物櫃／收納部件','equipment':'設備','fixture':'固定配備','component':'構件'}

def wrapped(value, status='generatedExample', source='SRC-A-GENERATED', note=''):
    return {'value':value,'status':status,'sourceId':source,'note':note}

def role_for(o):
    k=o['kind']
    if k in {'DisplayObject','DisplayAssembly','Artwork','Book','Plant'}:return 'decoration'
    if k=='Sign':return 'fixture' if o['id']=='REC-B05' else 'decoration'
    if k in {'Furniture','Chair','Table','Sofa'}:return 'furniture'
    if k in {'CabinetFront','Drawer','Shelf','Wardrobe'}:return 'storage'
    if k in {'Refrigerator','Oven','Cooktop','RangeHood','Appliance'}:return 'equipment'
    if k in {'Sink','Faucet','Fixture','Light','Outlet','ControlPanel','Door','Curtain','Accessory','Mirror','Rug','Window'}:return 'fixture'
    return 'component'

def profile(o):
    role=role_for(o);label=o['label'];oid=o['id']
    p={'id':'KP-'+oid,'objectId':oid,'classification':wrapped(role,'inferredRole','SRC-A-CLASSIFICATION','依既有標記與用途暫分；裝飾性吊燈仍是照明配備，非活動擺設。'),
       'maintenance':wrapped('以柔軟乾布除塵；需濕擦時先在不顯眼處測試，擦後保持乾燥；材質與清潔劑相容性待確認。'),
       'material':wrapped(None,'unknown','SRC-A-CLASSIFICATION','不由外觀判定材質。'),
       'warranty':wrapped(None,'unknown','SRC-A-POLICY','保固年限、負責廠商與起算日待提供。'),
       'delivery':wrapped(None,'unknown','SRC-A-POLICY','交付日期、搬運費及安裝責任待確認。')}
    sale={'included':False if role=='decoration' else True if role=='furniture' else None,
          'scope':o['houseId']+'-demo-handover','policyId':'POL-A-DECOR' if role=='decoration' else 'POL-A-FURNITURE' if role=='furniture' else 'POL-A-PENDING',
          'meaning':'展示屋裝飾，不隨屋出售' if role=='decoration' else '依本專案設定隨實體房屋交付；不是單獨追加收費承諾' if role=='furniture' else '隨屋出售範圍尚未指定，不從外觀或固定方式推定'}
    p['sale']=wrapped(sale,'projectPolicy','SRC-A-POLICY','使用者設定的展示情境；不是實際買賣契約。分類仍待人工核對。')
    if role=='decoration':
        p['purpose']=wrapped('showroomDecoration','projectPolicy','SRC-A-POLICY')
        p['usage']=wrapped(['僅作展示情境使用，不以展示鍋具、容器、食品包裝或書籍推定功能、內容物或設備相容性。','移動與購買需另詢展示方；本專案交付清單不含此物件。'])
    elif role=='furniture':
        if o['kind']=='Sofa':dims=(220,90,85);cost=(25000,60000);purpose='seating';steps=['置於平整地面並確認腳座固定。','正常坐姿使用；不站立或在扶手跳躍，清潔方式需先確認布料。'];clearance=80
        elif o['kind']=='Chair':dims=(55,55,85);cost=(3000,9000);purpose='seating';steps=['放置在平整地面並檢查腳座穩定。','正常坐姿使用，不站立或攀爬；靠背、扶手不作座面。'];clearance=60
        elif '島櫃' in label:dims=(160,60,90);cost=(18000,40000);purpose='showroomIsland';steps=['先確認島櫃固定方式與周圍通道淨空。','檯面放置一般衣物或小物；不坐上或攀爬，內部收納結構待確認。'];clearance=90
        elif '接待' in label:dims=(180,65,105);cost=(25000,60000);purpose='reception';steps=['確認檯體固定與通道暢通後使用。','文件、接待用品分區擺放；不可坐上或攀爬檯面。'];clearance=90
        elif '小型' in label or '低桌' in label:dims=(55,45,50);cost=(3500,9000);purpose='smallItemPlacement';steps=['置於平整地面並檢查穩定。','小物均勻放置；熱杯使用隔熱墊，不坐立或攀爬。'];clearance=60
        else:dims=(160,80,75);cost=(12000,30000);purpose='meetingOrDining';steps=['檢查桌腳及連接件穩定。','一般洽談或用餐；熱器皿加隔熱墊，不站上桌面。'];clearance=90
        p['dimensions']=wrapped(dict(zip(['widthCm','depthCm','heightCm'],dims)),note='人工選定的示例規格；不是從 360 影像量測。')
        p['valuation']=wrapped({'minTwd':cost[0],'maxTwd':cost[1],'currency':'TWD','basis':'fictionalPlanningAllowance','includesInstallation':None,'includesTax':None,'isAdditionalCharge':False},note='示例採購預算帶，沒有市場調查，不是成交價；隨屋出售不表示另收此款。')
        p['usage']=wrapped(steps);p['purpose']=wrapped(purpose)
        p['clearance']=wrapped({'recommendedCm':clearance,'basis':'示例使用通道；尚未量測現場通道，非無障礙或法規符合性判定。'})
        p['relocation']=wrapped('可規劃移動；先確認固定方式、搬運路徑與地板保護，未確認前不保證可直接移走。')
        p['loadLimit']=wrapped(None,'unknown','SRC-A-CLASSIFICATION','未取得承重測試與原廠資料，不生成安全承重值。')
    elif role=='storage':
        if o['kind']=='Shelf':outer=(80,25,25);inner=(76,22,22);factor=.8;template='openShelf';usage=['先確認固定方式與原廠承重，再由下而上均勻放置小物。','物品不突出架緣；不攀爬，不以示例容積推定承重。']
        elif o['kind']=='Drawer':outer=(60,55,18);inner=(52,45,12);factor=.85;template='singleDrawer';usage=['確認前方淨空後，握把手緩慢拉出單一抽屜。','小物均勻放置，關閉前確認物品未突出；滑軌型式、伸出長度與承重待確認。']
        elif o['kind']=='Wardrobe' or '高櫃' in label or '長把手' in label:outer=(60,60,210);inner=(56,54,190);factor=.7;template='tallCabinet';usage=['確認門前無人與障礙後，握把手緩開門。','較重物放低處，小物分類；實際開門方向、拉籃與防傾倒固定需依現場確認。']
        elif '上' in label:outer=(60,35,70);inner=(56,30,62);factor=.75;template='upperModule';usage=['確認門前淨空，緩慢開啟可操作門片。','常用輕物放可及處；不可踩家具取物，層板及鉸鏈規格待確認。']
        else:outer=(60,60,85);inner=(56,54,70);factor=.65;template='lowerModule';usage=['先確認該門面確為可開啟收納單元；不可強拉飾板。','確認管線及內部障礙後再收納；開關時留意手指與相鄰門片。']
        gross=round(inner[0]*inner[1]*inner[2]/1000,2)
        p['dimensions']=wrapped(dict(zip(['widthCm','depthCm','heightCm'],outer)),note='假設整個收納單元的外包絡，不是已確認門片厚度或櫃體分箱。')
        p['storage']=wrapped({'template':template,'innerWidthCm':inner[0],'innerDepthCm':inner[1],'innerHeightCm':inner[2],
           'envelopeLitres':gross,'usableFactor':factor,'planningUsableLitres':round(gross*factor,2),'formula':'W*D*H/1000; planningUsableLitres=envelopeLitres*usableFactor',
           'compartmentCount':None,'shelfAdjustable':None,'openingDirection':None,'hardwareType':None,'loadLimitKg':None,
           'capacityBasis':'hypotheticalModuleNotMeasured','aggregation':'不可與子抽屜、相似標記或待去重標記加總；層板、管線與門鉸等未實測。'},
           note='CabinetFront 是暫定識別單元，不保證每個門面背後有獨立櫃箱。容積僅供示例問答，不能保證放得下。')
        p['usage']=wrapped(usage)
        p['suitableContents']=wrapped(['一般乾燥小物；以示例內徑初步比較，實際須確認分隔、開口與門片路徑。'])
        p['unsuitableContents']=wrapped(['易燃危險物、超出原廠承重的重物或超過開口的物品；水槽下方不放怕潮物。'])
        p['clearance']=wrapped({'recommendedCm':90,'basis':'示例操作通道；門寬、抽出長度與現場淨空均待量測。'})
        p['valuation']=wrapped(None,'unknown','SRC-A-CLASSIFICATION','櫃體分箱、五金與工程範圍不明，先不建立單門報價。')
    elif role=='equipment':
        p['usage']=wrapped(['先確認實際設備類型、型號與原廠手冊。','展示機是否接水、接電、接氣及可運作尚未確認；勿直接通電或點火測試。'],note='僅是使用前核對清單，不是此型號的操作程序。')
        p['power']=wrapped(None,'unknown','SRC-A-CLASSIFICATION','電壓、功率、能源種類、插座及迴路需求待型號與安裝資料。')
    else:
        p['usage']=wrapped(['先確認用途、固定方式與維護資料；不強拆或改動。'],note='一般維護前核對示例，不代表已確認操作功能。')
    return p

def load_knowledge(house='HOUSE-A'):
    f=ROOT/('data/scenario-knowledge-b.json' if house=='HOUSE-B' else 'data/scenario-knowledge.json')
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {'profiles':[],'questions':[]}

def enrich_data(data):
    ks=[load_knowledge(h['id']) for h in data['houses']]
    k={name:[x for item in ks for x in item.get(name,[])] for name in ['profiles','questions']}
    from claims import current_profiles
    profiles={p['objectId']:p for p in current_profiles(k['profiles'])}
    for o in data['objects']:o['scenarioKnowledge']=profiles.get(o['id'])
    data['scenarioQuestions']=k['questions'];data['scenarioNotice']=NOTICE
    return data

def answer(data,q,obj=None,scene=None,house='HOUSE-A'):
    profiles=[o.get('scenarioKnowledge') for o in data['objects'] if o['houseId']==house and o.get('scenarioKnowledge')]
    if obj is None:
        role='decoration' if '全部擺設' in q else 'furniture' if '哪些家具' in q else None
        if role:
            visible={o['objectId'] for o in data['observations'] if not scene or o['sceneId']==scene}
            ids=[p['objectId'] for p in profiles if p['classification']['value']==role and p['objectId'] in visible]
            names={o['id']:o['label'] for o in data['objects']}
            return {'status':'scenario_list','message':'依專案暫定分類列出標記；不是已去重交屋清單。\n'+'\n'.join(i+' '+names[i] for i in ids),'objectIds':ids,'notice':NOTICE}
        if any(t in q for t in ['總價','總容量','加總']):
            return {'status':'aggregation_blocked','message':'尚有未去重標記及整體／部件重疊，且價格、容積含生成示例，不能加總為本屋總價或總容量。'}
        return None
    p=obj.get('scenarioKnowledge')
    if not p:return None
    keys=[]
    intents=[(['擺設','裝飾','分類'],['classification','purpose','sale']),(['一起賣','隨屋','交屋','包含','帶走'],['sale']),
      (['估價','多少錢','價格','報價'],['valuation']),(['尺寸','多大','大小','寬度','深度','高度'],['dimensions']),
      (['容納','容量','收納空間','內徑','放得下','幾公升'],['storage']),(['使用','操作','打開','開門','影片','教學'],['usage']),
      (['保養','清潔'],['maintenance']),(['材質'],['material']),(['承重','幾公斤'],['loadLimit','storage']),
      (['層板','拉籃','鉸鏈','開啟方向','滑軌'],['storage']),(['保固'],['warranty']),(['搬運','交付','安裝費'],['delivery','relocation']),
      (['移動','搬動'],['relocation']),(['通道','淨空'],['clearance']),(['電壓','功率','能源','點火','通電'],['power','usage']),
      (['適合放','不能放'],['suitableContents','unsuitableContents'])]
    for terms,fields in intents:
        if any(t in q for t in terms):keys.extend(fields)
    keys=list(dict.fromkeys(keys))
    if not keys:return None
    values={k:p[k] for k in keys if k in p}
    if not values:return None
    generated=any(v['status']=='generatedExample' for v in values.values())
    policy=any(v['status']=='projectPolicy' for v in values.values())
    confirmed=any(v['status']=='confirmed' and v['value'] is not None for v in values.values())
    msg=NOTICE if generated else '【專案政策／分類待核對】依你設定的展示情境回答，實際交付須確認清單。' if policy else '【已確認資料】依指定來源與現行版本回答；生成示例不覆蓋此版本。' if confirmed else '目前沒有此項已確認資料；欄位已保留，不能推定。'
    media=[m for m in data['media'] if m.get('aboutObjectId')==obj['id'] and m['bindingStatus']=='userConfirmed'] if 'usage' in keys else []
    if media:msg+=' 已另附使用者確認的影片關係；生成清單不是影片內容摘要。'
    lines=[]
    for k,v in values.items():
        value=v['value']
        if value is None:lines.append(k+'：待確認');continue
        if k=='sale':lines.append(value['meaning'])
        elif k=='dimensions' and 'measurementText' in value:lines.append('尺寸（保留量測基準）：'+value['measurementText'])
        elif k=='valuation' and 'estimateText' in value:lines.append('參考估價：'+value['estimateText']+'；不是正式報價。')
        elif k=='storage' and 'capacityText' in value:lines.append('容量／收納資料：'+value['capacityText'])
        elif k=='dimensions':lines.append(f"示例外部寬×深×高：{value['widthCm']}×{value['depthCm']}×{value['heightCm']} cm。")
        elif k=='valuation':lines.append(f"示例預算：NT${value['minTwd']:,}–{value['maxTwd']:,}；非市場報價，不是額外售價。")
        elif k=='storage':lines.append(f"示例內部寬×深×高：{value['innerWidthCm']}×{value['innerDepthCm']}×{value['innerHeightCm']} cm；包絡 {value['envelopeLitres']} L，規劃可用約 {value['planningUsableLitres']} L。層板數、可調性、開門方向、拉籃、滑軌與承重均未確認；不保證放得下。")
        elif isinstance(value,list):lines.extend(value)
        else:lines.append(ROLE_LABEL.get(value,value) if isinstance(value,str) else json.dumps(value,ensure_ascii=False))
    if '放得下' in q:
        lines.append('請提供物品含把手的最大外寬、外深及高度，並量測櫃門開口與實際分隔，才能進一步核對；不能只看示例公升數。')
    # Even when two candidate IDs merge later, their conflicting profiles must not be silently consolidated.
    return {'status':'scenario_answer','message':msg+'\n'+'\n'.join(lines),'knowledge':values,'media':media,
            'sourceIds':sorted({v['sourceId'] for v in values.values()}),'objectId':obj['id']}

def export_scenario(schema,g,data,D,A):
    from rdflib import RDF,RDFS,OWL,Literal,XSD
    ks=[load_knowledge(h['id']) for h in data['houses']]
    k={name:[x for item in ks for x in item.get(name,[])] for name in ['sources','policies','profiles','questions']}
    for c in ['KnowledgeProfile','KnowledgeAssertion','SalePolicy','CompetencyQuestion','DimensionExample','ValuationExample','StorageExample']:
        schema.add((D[c],RDF.type,OWL.Class))
    for p in ['hasKnowledgeProfile','hasAssertion','assertionSource','governedByPolicy','questionAboutObject']:
        schema.add((D[p],RDF.type,OWL.ObjectProperty))
    for name,domain,range_ in [('hasKnowledgeProfile','ObjectMarker','KnowledgeProfile'),('hasAssertion','KnowledgeProfile','KnowledgeAssertion'),('assertionSource',None,'Source'),('governedByPolicy','KnowledgeAssertion','SalePolicy'),('questionAboutObject','CompetencyQuestion','ObjectMarker')]:
        if domain:schema.add((D[name],RDFS.domain,D[domain]))
        schema.add((D[name],RDFS.range,D[range_]))
    for p in ['fieldName','valueJson','knowledgeStatus','questionText','expectedIntent','role','includedInSale','widthCm','depthCm','heightCm','minTwd','maxTwd','currency','innerWidthCm','innerDepthCm','innerHeightCm','envelopeLitres','planningUsableLitres','usableFactor','formula','capacityBasis']:
        schema.add((D[p],RDF.type,OWL.DatatypeProperty))
    for s in k['sources']:
        g.add((A[s['id']],RDF.type,D.Source));g.add((A[s['id']],RDFS.comment,Literal(s['note'],lang='zh-Hant')))
    for policy in k['policies']:
        u=A[policy['id']];g.add((u,RDF.type,D.SalePolicy));g.add((u,RDFS.label,Literal(policy['label'],lang='zh-Hant')))
        g.add((u,D.knowledgeStatus,Literal('projectPolicy')));g.add((u,D.assertionSource,A['SRC-B-POLICY' if policy['id'].startswith('POL-B-') else 'SRC-A-POLICY']))
    from claims import current_profiles
    for p in current_profiles(k['profiles']):
        u=A[p['id']];g.add((u,RDF.type,D.KnowledgeProfile));g.add((A[p['objectId']],D.hasKnowledgeProfile,u))
        for field,v in p.items():
            if field in {'id','objectId'}:continue
            a=A[v.get('assertionId',p['id']+'-'+field)];g.add((u,D.hasAssertion,a));g.add((a,RDF.type,D.KnowledgeAssertion))
            g.add((a,D.fieldName,Literal(field)));g.add((a,D.knowledgeStatus,Literal(v['status'])));g.add((a,D.assertionSource,A[v['sourceId']]))
            g.add((a,D.valueJson,Literal(json.dumps(v['value'],ensure_ascii=False),datatype=RDF.JSON)))
            if v['note']:g.add((a,RDFS.comment,Literal(v['note'],lang='zh-Hant')))
            if field=='classification':g.add((a,D.role,Literal(v['value'])))
            if field=='sale':
                g.add((a,D.governedByPolicy,A[v['value']['policyId']]))
                if v['value']['included'] is not None:g.add((a,D.includedInSale,Literal(v['value']['included'],datatype=XSD.boolean)))
            if field in {'dimensions','valuation','storage'} and isinstance(v['value'],dict):
                if v['status']=='generatedExample':g.add((a,RDF.type,D[{'dimensions':'DimensionExample','valuation':'ValuationExample','storage':'StorageExample'}[field]]))
                for name,value in v['value'].items():
                    if isinstance(value,(int,float,str)) and not isinstance(value,bool):
                        schema.add((D[name],RDF.type,OWL.DatatypeProperty));g.add((a,D[name],Literal(value)))
    for q in k['questions']:
        u=A[q['id']];g.add((u,D.inHouse,A['HOUSE-B' if q['id'].startswith('CQ-B-') else 'HOUSE-A']));g.add((u,RDF.type,D.CompetencyQuestion));g.add((u,D.questionText,Literal(q['question'],lang='zh-Hant')))
        g.add((u,D.expectedIntent,Literal(q['intent'])))
        if q['objectId']:g.add((u,D.questionAboutObject,A[q['objectId']]))

def build():
    data=json.loads((ROOT/'data/house-a.json').read_text(encoding='utf-8'))
    # Exactly fifty reviewable customer questions, each linked to an object and intended field.
    rows=[
    ('全部擺設有哪些？',None,'classification'),('哪些家具會隨屋交付？',None,'sale'),('這間房全部家具總價多少？',None,'aggregation'),
    ('這個花器是擺設嗎？','REC-O02','classification'),('插花會一起賣嗎？','REC-O03','sale'),('這本展示書會隨屋交屋嗎？','A-S05-O01','sale'),
    ('鍋子是裝飾還是附送？','REC-O01','classification'),('牆上的畫會一起賣嗎？','A-S03-O03','sale'),('窗邊植物可以帶走嗎？','A-S02-O06','sale'),
    ('接待櫃會隨屋一起賣嗎？','REC-F01','sale'),('接待櫃估價多少？','REC-F01','valuation'),('接待櫃尺寸多大？','REC-F01','dimensions'),
    ('接待櫃如何使用？','REC-F01','usage'),('接待櫃怎麼清潔？','REC-F01','maintenance'),('後方桌子的大小？','REC-F02','dimensions'),
    ('洽談桌估價多少錢？','A-S03-F01','valuation'),('洽談桌尺寸？','A-S03-F01','dimensions'),('洽談桌使用方式？','A-S03-F01','usage'),
    ('這張椅子會一起賣嗎？','A-S02-F01','sale'),('這張椅子的估價？','A-S02-F01','valuation'),('椅子寬度和高度？','A-S02-F01','dimensions'),
    ('椅子怎麼使用？','A-S02-F01','usage'),('這張椅子承重幾公斤？','A-S02-F01','loadLimit'),('低桌可以搬動嗎？','A-S02-F03','relocation'),
    ('低桌的材質？','A-S02-F03','material'),('桌旁需要多少通道淨空？','A-S03-F01','clearance'),('家具保固多久？','A-S03-F01','warranty'),
    ('家具交付時間與搬運費？','A-S03-F01','delivery'),('靠冰箱上櫃怎麼打開？','REC-C01','usage'),('這個上櫃的外部尺寸？','REC-C01','dimensions'),
    ('上櫃可容納空間大小？','REC-C01','storage'),('高櫃的容量幾公升？','REC-C07','storage'),('高櫃如何使用，有教學影片嗎？','REC-C07','usage'),
    ('高櫃會隨屋出售嗎？','REC-C07','sale'),('高櫃層板能調整嗎？','REC-C07','storage'),('高櫃承重幾公斤？','REC-C07','storage'),
    ('高櫃有拉籃嗎？','REC-C07','storage'),('上櫃開啟方向？','REC-C01','storage'),('淺抽屜的內徑？','REC-C04-D01','storage'),
    ('抽屜怎麼操作？','REC-C05-D01','usage'),('抽屜滑軌是哪一種？','REC-C05-D01','storage'),('置物架適合放什麼？','A-S04-O06','suitableContents'),
    ('置物櫃不能放什麼？','REC-C04','unsuitableContents'),('櫃體怎麼保養？','REC-C07','maintenance'),('置物櫃操作需要多少淨空？','REC-C07','clearance'),
    ('這些櫃子總容量可以加總嗎？',None,'aggregation'),('高櫃放得下大型鍋子嗎？','REC-C07','storage'),('冰箱使用教學影片在哪？','REC-FR01','usage'),
    ('爐具能直接點火測試嗎？','A-S05-E03','power'),('咖啡機外觀設備的電壓功率？','A-S02-E02','power')]
    questions=[{'id':f'CQ-A-{i:03}','question':q,'objectId':o,'sceneId':next((x['firstSceneId'] for x in data['objects'] if x['id']==o),None),
       'intent':intent,'requiredFields':{'classification':['classification','purpose','sale'],'aggregation':['identityReviews','partOf','knowledgeStatus']}.get(intent,[intent]),
       'expectedStatus':'aggregation_blocked' if intent=='aggregation' else 'scenario_list' if o is None else 'scenario_answer'} for i,(q,o,intent) in enumerate(rows,1)]
    k={'version':'house-a-scenario-1.1.0','notice':NOTICE,
       'sources':[{'id':'SRC-A-POLICY','note':'使用者本輪指定：擺設僅展示、不隨屋售；家具隨屋售。僅專案情境政策。'},
                  {'id':'SRC-A-GENERATED','note':'依通用示例模板人工生成；無廠商或市場來源，需現場及供應商確認。'},
                  {'id':'SRC-A-CLASSIFICATION','note':'依既有物件標記推定角色；未確認材質、品牌、規格或實際分箱。'}],
       'policies':[{'id':'POL-A-DECOR','label':'擺設僅展示、不隨屋出售'}, {'id':'POL-A-FURNITURE','label':'家具依專案設定隨屋交付'}, {'id':'POL-A-PENDING','label':'設備、櫃體與固定配備出售範圍待確認'}],
       'profiles':[profile(o) for o in data['objects']],'questions':questions}
    (ROOT/'data/scenario-knowledge.json').write_text(json.dumps(k,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# 房屋 A：50 個顧客問題與知識需求','',NOTICE,'','| 編號 | 顧客問題 | 物件 ID | 屬性／關係 |','|---|---|---|---|']
    lines += [f"| {q['id']} | {q['question']} | {q['objectId'] or '全屋／當前場景'} | {', '.join(q['requiredFields'])} |" for q in questions]
    (ROOT/'CUSTOMER-QUESTIONS-50.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    columns=['objectId','label','role','roleStatus','includedInSale','saleStatus','outerWidthCm','outerDepthCm','outerHeightCm','dimensionsStatus','valuationMinTwd','valuationMaxTwd','valuationStatus','innerWidthCm','innerDepthCm','innerHeightCm','envelopeLitres','planningUsableLitres','storageStatus','usage','usageStatus','notice']
    objects={o['id']:o for o in data['objects']}
    with (ROOT/'data/scenario-object-summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=columns);writer.writeheader()
        for p in k['profiles']:
            dim=p.get('dimensions',{});v=p.get('valuation',{});s=p.get('storage',{});u=p.get('usage',{})
            row={'objectId':p['objectId'],'label':objects[p['objectId']]['label'],'role':ROLE_LABEL[p['classification']['value']],'roleStatus':p['classification']['status'],
                 'includedInSale':p['sale']['value']['included'],'saleStatus':p['sale']['status'],'dimensionsStatus':dim.get('status','unknown'),
                 'valuationMinTwd':(v.get('value') or {}).get('minTwd'),'valuationMaxTwd':(v.get('value') or {}).get('maxTwd'),'valuationStatus':v.get('status','unknown'),
                 'storageStatus':s.get('status','notApplicable'),'usage':'；'.join(u.get('value') or []),'usageStatus':u.get('status','unknown'),'notice':NOTICE}
            row.update({'outer'+name[0].upper()+name[1:]:value for name,value in (dim.get('value') or {}).items()})
            row.update({name:(s.get('value') or {}).get(name) for name in ['innerWidthCm','innerDepthCm','innerHeightCm','envelopeLitres','planningUsableLitres']})
            writer.writerow(row)
    print(json.dumps({'profiles':len(k['profiles']),'questions':len(questions)}))

if __name__=='__main__':build()
