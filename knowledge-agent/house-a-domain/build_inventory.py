"""Build a reviewed-scope House A inventory from manual tour observations.

Does not change the upstream core, iStaging tour, or identity decisions.
"""
from pathlib import Path
import json, csv

ROOT=Path(__file__).resolve().parent
TOUR='https://livetour.istaging.com/5dbfef55-0b14-4f3f-ac35-719ad5dee219'
SCENES=['接待廳','客廳','島台','走廊','廚房']
data={'version':'house-a-domain-1.0.0','identityPolicy':'Merge only after same physical object is confirmed; pending remains separate; same model does not imply same asset.',
 'scope':'Five scenes manually surveyed. Visible, independently recognizable items are tagged; hidden areas and unresolved segmentation remain explicit gaps. Not a complete certified asset census.',
 'houses':[{'id':'HOUSE-A','label':'房屋 A／Taya_Neihu 展示場域','tourUrl':TOUR,'kind':'showroomTour',
   'address':{'full':'台北市內湖區內湖路一段120巷8號','street':'內湖路一段120巷8號','district':'內湖區','city':'台北市','postalCode':'114','countryCode':'TW'},
   'latitude':25.0830,'longitude':121.5680}],
 'spaces':[],'scenes':[],'capturePoints':[],'objects':[],'observations':[],'media':[],'identityReviews':[],'gaps':[],
 'productModels':[],'quotes':[],'manuals':[],
 'sources':[{'id':'SRC-A-TOUR','kind':'VisualSurvey','url':TOUR,'note':'本次全景人工巡看筆記，非全景自動偵測、量測或現場查核。'},
 {'id':'SRC-A-USER','kind':'UserConfirmation','note':'使用者確認接待廳兩段影片對象、非實體媒體、每空間一拍攝點、相同實體才合併，不確定先分開。'},
 {'id':'SRC-A-LEGACY','kind':'PreviousInventory','note':'接待廳 v1 盤點；本次保留原物件 ID 並加上房屋與觀察紀錄。'}]}
for i,label in enumerate(SCENES,1):
 s=f'A-SC{i:02}';sp=f'A-SP{i:02}';cp=f'A-CP{i:02}'
 data['scenes'].append({'id':s,'houseId':'HOUSE-A','label':label,'capturePointId':cp,'url':TOUR+f'?index={i}',
     'surveyStatus':'surroundingsReviewed','platformSceneId':None,'note':'index 是目前導覽入口，不是已取得的平台永久場景 UUID。'})
 data['capturePoints'].append({'id':cp,'houseId':'HOUSE-A','spaceId':sp,'sceneId':s,'coordinates':None})
 data['spaces'].append({'id':sp,'houseId':'HOUSE-A','label':label+'拍攝區','capturePointId':cp,
     'boundaryStatus':'needsConfirmation','independentRoom':None,'note':'拍攝點對應的辨識區域，不宣告獨立房間、封閉邊界或與其他區域互斥。'})

def add(scene,id,label,kind,anchor,aliases=(),part=None,placed=None,status='visuallyObserved',source='SRC-A-TOUR',note='',suggest=True):
    o={'id':id,'houseId':'HOUSE-A','label':label,'kind':kind,'aliases':list(aliases),'anchor':anchor,
       'firstSceneId':f'A-SC{scene:02}','actualSpaceId':None,'suggestedSpaceId':f'A-SP{scene:02}'if suggest else None,
       'locationStatus':'needsConfirmation','identityStatus':'unreviewedAcrossScenes','status':status,
       'partOf':part,'placedOn':placed,'productModelId':None,'price':None,'dimensions':None,'material':None,
       'usageSteps':None,'instructionMediaIds':[],'sourceIds':[source],'note':note}
    data['objects'].append(o)
    data['observations'].append({'id':'OBS-'+id,'houseId':'HOUSE-A','sceneId':f'A-SC{scene:02}',
       'objectId':id,'anchor':anchor,'sourceId':source,'hotspotId':None,'sphericalCoordinates':None,
       'note':'資料標記；尚未寫入 iStaging 熱點，無虛構座標。'})
    return o
def gap(scene,title,reason,old=None):
    data['gaps'].append({'id':f'GAP-A-{len(data["gaps"])+1:03}','houseId':'HOUSE-A','sceneId':f'A-SC{scene:02}',
                        'title':title,'reason':reason,'legacyId':old,'status':'open'})
def pair(a,b,reason):
    data['identityReviews'].append({'id':f'IDR-A-{len(data["identityReviews"])+1:03}','leftId':a,'rightId':b,
        'status':'pending','reason':reason,'evidence':None,'decision':None})

# Import only physical/part records, preserving all stable reception IDs.
oldpath=ROOT.parent.parent/'reception-kg-v1/reception.jsonld'
old=json.loads(oldpath.read_text(encoding='utf-8'))['@graph']
oldkind={'CabinetUnit':'CabinetFront','Appliance':'Appliance','Fixture':'Fixture','Surface':'Surface',
         'Furniture':'Furniture','DisplayObject':'DisplayObject','Sign':'Sign','Light':'Light','Drawer':'Drawer','Panel':'Panel'}
for n in old:
    if 'visibleIn'not in n:continue
    kind=oldkind[n['@type']]
    if n['@id']=='REC-FR01':kind='Refrigerator'
    if n['@id']=='REC-E01':kind='Oven'
    a=add(1,n['@id'],n['label'],kind,n['anchor'],n.get('aliases',[]),
          part=n.get('partOf',{}).get('@id'),placed=n.get('placedOn',{}).get('@id'),
          status=n['status'],source='SRC-A-LEGACY',note=n.get('note',''),
          suggest=n['@id']not in ['REC-F01','REC-F02','REC-B08'])
    a['legacyIri']='https://example.org/taya-reception/'+n['@id']
    if n['@type']=='CabinetUnit':a['note']+='；依可見外觀分界建立辨識單元，不保證獨立櫃箱。'
for id,target,label,kind,anchor in [
 ('REC-V01','REC-FR01','整合式冰箱使用影片','Video','冰箱左側'),
 ('REC-V02','REC-C07','收納高櫃使用影片','Video','高櫃右側'),
 ('REC-M01',None,'大雅廚具聯繫方式照片','Image','接待檯附近照片熱點')]:
 data['media'].append({'id':id,'houseId':'HOUSE-A','sceneId':'A-SC01','label':label,'kind':kind,
   'aboutObjectId':target,'anchor':anchor,'sourceId':'SRC-A-USER','bindingStatus':'userConfirmed',
   'url':None,'platformMediaId':None,'transcript':None})
 if target:next(o for o in data['objects']if o['id']==target)['instructionMediaIds'].append(id)
for i in range(1,4):
 add(1,f'A-S01-L{i:02}',f'接待廳上櫃下方第{i}段條燈','Light',f'面向櫃牆，由冰箱往烤箱第{i}段',['燈','條燈'],note='只記可見燈段，電路與是否共用驅動器待確認。')
for n in old:
 if n['@type']=='InventoryTask':gap(1,n['label'],n['note'],n['@id'])
data['legacyRedirects']=[{'oldId':'REC-C06','canonicalId':'REC-E01','reason':'先前重複盤點；非宣稱實體櫃箱與烤箱相同'},
                         {'oldId':'REC-S02','canonicalId':'REC-S01','reason':'同一相連檯面的區段重複標記'}]

# Scene 2: each distinguishable front or asset has its own record.
living=[
 ('A-S02-C01','白色高櫃左側長把手門單元','CabinetFront','白色設備牆靠窗雙長把手中左片',['櫃子','置物櫃','高櫃']),
 ('A-S02-C02','白色高櫃右側長把手門單元','CabinetFront','白色設備牆靠窗雙長把手中右片',['櫃子','置物櫃','高櫃']),
 ('A-S02-E01','設備牆左側黑色嵌入式設備','Appliance','長把手門旁，三台黑色設備中最左台',['設備','嵌入式設備']),
 ('A-S02-E02','設備牆中央咖啡機外觀設備','Appliance','三台黑色設備中間，可見出液區',['設備','咖啡機']),
 ('A-S02-E03','設備牆右側玻璃門設備','Appliance','三台黑色設備中最右台，玻璃門與層架可見',['設備','玻璃門設備']),
 ('A-S02-E04','黑色三爐頭爐具','Cooktop','木框玻璃上櫃區左端工作檯面',['爐子','爐面','瓦斯爐']),
 ('A-S02-E05','黑色壁掛式抽油煙機','RangeHood','三爐頭爐具上方',['抽油煙機','排油煙機']),
 ('A-S02-E06','金屬色水槽','Sink','木框玻璃上櫃區右端',['水槽','洗碗槽']),
 ('A-S02-E07','弧形水龍頭','Faucet','金屬色水槽後方',['水龍頭','龍頭']),
 ('A-S02-E08','水槽右側黑色玻璃門下嵌設備','Appliance','壁面檯面靠通道端下方',['設備','玻璃門設備']),
 ('A-S02-T01','壁面廚具工作檯面','Surface','從三爐頭爐具連到水槽的一側',['檯面','工作檯面']),
 ('A-S02-T02','淺色大型島台檯面','Surface','白色花朵及深色花器下方的大檯面',['檯面','島台']),
 ('A-S02-X01','島台黑色長方形嵌入區','Panel','淺色島台遠端',['嵌入區','黑色面板']),
 ('A-S02-O01','深色玻璃花器','DisplayObject','淺色島台中央',['花瓶','花器']),
 ('A-S02-O02','白色花朵插花','DisplayObject','深色玻璃花器內',['花','插花']),
 ('A-S02-O03','金屬色展示支架','DisplayObject','深色花器旁',['支架','裝飾品']),
 ('A-S02-F01','窗側深色高背座椅','Chair','黑框落地窗旁',['椅子','座椅']),
 ('A-S02-F02','島台旁木框座椅','Chair','淺色檯面靠窗側邊',['椅子','座椅']),
 ('A-S02-F03','窗側低桌','Table','深色高背座椅前方',['桌子','茶几']),
 ('A-S02-O04','低桌淺色碗形器皿','DisplayObject','窗側低桌上',['碗','器皿']),
 ('A-S02-O05','低桌托盤與器皿展示組','DisplayAssembly','窗側低桌較遠端',['展示組']),
 ('A-S02-O06','窗邊植物','Plant','白色設備牆與落地窗之間',['植物']),
 ('A-S02-O07','窗邊灰色花盆','DisplayObject','窗邊植物下方',['花盆']),
 ('A-S02-L01','遠端透明裝飾吊燈標記','Light','接待廳方向遠端上方',['吊燈','燈'])]
for row in living:add(2,*row,note='依可見外觀暫定；型號、功能細分類與實際所在空間待確認。')
for i in range(1,5):
 add(2,f'A-S02-U{i:02}',f'木框玻璃上櫃第{i}門單元','CabinetFront',
     f'面向壁面檯面，由爐具往水槽第{i}個可辨識黑框玻璃門面',['櫃子','置物櫃','上櫃'],
     status='boundaryProvisional',note='以本次視角可辨識分界暫編；完整門數與櫃箱結構待複核，不宣告總數僅四個。')
for i in range(1,4):
 add(2,f'A-S02-WU{i:02}',f'白色設備牆上方第{i}面板單元','CabinetFront',
     f'三台嵌入設備上方，由長把手門往黑色爐具方向第{i}片',['櫃子','置物櫃','上櫃'],status='boundaryProvisional')
 add(2,f'A-S02-WD{i:02}',f'白色設備牆下方第{i}面板單元','CabinetFront',
     f'三台嵌入設備下方，由長把手門往爐具方向第{i}片',['櫃子','置物櫃','下櫃'],status='boundaryProvisional')
for i in range(1,5):
 add(2,f'A-S02-D{i:02}',f'壁面檯面下第{i}可辨識門面','CabinetFront',
     f'由爐具往水槽排列的第{i}個可辨識下櫃門面',['櫃子','置物櫃','下櫃'],status='boundaryProvisional',
     note='非完整下櫃總數或獨立櫃箱數，尚需近照核對轉角及門面分界。')
data['media'].append({'id':'A-M02-01','houseId':'HOUSE-A','sceneId':'A-SC02','label':'開門烤箱疊加展示媒體',
 'kind':'MediaUnconfirmedFormat','aboutObjectId':None,'candidateObjectIds':['A-S02-E01','A-S02-E03'],
 'anchor':'白色設備牆右側','bindingStatus':'needsConfirmation','sourceId':'SRC-A-TOUR','url':None,
 'platformMediaId':None,'transcript':None,'note':'可見烤箱內部畫面，但不據此新增實體烤箱或判斷實拍哪台設備。'})
gap(2,'壁面及白色設備牆櫃門結構','暫編可辨識門面；需核對門片是否同櫃箱、完整門數及開啟方式。')
gap(2,'遠端桌椅與小物','遠端、反射與遮蔽區域尚未逐件確認。')
gap(2,'天花燈具、窗格與格柵','已巡看上部；逐盞逐片定位需補圖，不以一筆概括成單一物件。')

# Scene 3: island, cabinet niche, and physically different recognizable objects.
island=[
 ('A-S03-T01','深灰色大型島台檯面','Surface','前景深灰色檯面',['檯面','島台']),
 ('A-S03-C01','壁龕左側灰色高櫃單元','CabinetFront','面向書籍壁龕時左側',['櫃子','置物櫃','高櫃']),
 ('A-S03-C02','壁龕上方左門單元','CabinetFront','書籍壁龕上方左片',['櫃子','置物櫃','上櫃']),
 ('A-S03-C03','壁龕上方右門單元','CabinetFront','書籍壁龕上方右片',['櫃子','置物櫃','上櫃']),
 ('A-S03-C04','壁龕下方左門單元','CabinetFront','書籍壁龕下方左片',['櫃子','置物櫃','下櫃']),
 ('A-S03-C05','壁龕下方右門單元','CabinetFront','書籍壁龕下方右片',['櫃子','置物櫃','下櫃']),
 ('A-S03-C06','壁龕右側左高櫃單元','CabinetFront','壁龕右側兩個寬高櫃面中左側',['櫃子','置物櫃','高櫃']),
 ('A-S03-C07','壁龕右側右高櫃單元','CabinetFront','壁龕右側兩個寬高櫃面中右側',['櫃子','置物櫃','高櫃']),
 ('A-S03-O01','條紋長頸花器','DisplayObject','深灰檯面靠品牌建築照片一端',['花瓶','花器']),
 ('A-S03-O02','銀色人形雕飾','DisplayObject','條紋花器旁',['雕像','裝飾品']),
 ('A-S03-O03','Beckermann 建築照片實體畫作','Artwork','條紋花器後方白牆',['照片','掛畫']),
 ('A-S03-O04','壁龕內彩色畫作','Artwork','書籍壁龕右側',['畫','裝飾畫']),
 ('A-S03-O05','壁龕內小型花器','DisplayObject','書籍與彩色畫作之間',['花器','裝飾品']),
 ('A-S03-E01','島台上方白色抽油煙機','RangeHood','深灰檯面上方的大型白色設備',['抽油煙機']),
 ('A-S03-E02','側邊灰色廚具爐面','Cooktop','金屬鍋下方的黑色爐面',['爐子','爐面']),
 ('A-S03-E03','側邊灰色廚具抽油煙機','RangeHood','金屬鍋上方，嵌於上櫃下',['抽油煙機']),
 ('A-S03-E04','側邊灰色廚具水槽','Sink','金屬鍋右側廚具檯面',['水槽']),
 ('A-S03-E05','側邊灰色廚具弧形龍頭','Faucet','側邊灰色廚具水槽後方',['水龍頭']),
 ('A-S03-E06','側邊高櫃黑色上嵌設備','Appliance','側邊灰色廚具最右高櫃上方黑色設備',['設備','咖啡機']),
 ('A-S03-E07','側邊高櫃銀黑色下嵌設備','Appliance','上嵌設備下方的銀黑色設備',['設備','烤箱']),
 ('A-S03-O06','側邊爐面有蓋金屬鍋','DisplayObject','側邊灰色廚具爐面上',['鍋子','鍋']),
 ('A-S03-F01','窗側洽談桌','Table','監視器前方的大桌面',['桌子','洽談桌']),
 ('A-S03-E08','洽談桌後方顯示器','Appliance','窗側洽談桌後方黑色螢幕',['螢幕','顯示器']),
 ('A-S03-D01','灰色布簾','Curtain','黑色掛衣門旁',['窗簾','布簾']),
 ('A-S03-D02','黑色門扇','Door','掛有兩件圍裙的位置',['門','黑門']),
 ('A-S03-O07','深色圍裙','DisplayObject','黑色門扇上的左側深色衣物',['圍裙']),
 ('A-S03-O08','淺色圍裙','DisplayObject','黑色門扇上的右側淺色衣物',['圍裙']),
 ('A-S03-F02','小型深色邊桌','Table','黑門旁靠布簾一側',['桌子','邊桌']),
 ('A-S03-O09','邊桌淺色擺飾','DisplayObject','小型深色邊桌上',['裝飾品']),
 ('A-S03-E09','壁面黑色控制面板','ControlPanel','黑門與布簾之間的白牆',['面板','控制面板']),
 ('A-S03-E10','壁面小型開關面板','ControlPanel','黑色控制面板旁',['開關','面板'])]
for row in island:
 add(3,*row,status='boundaryProvisional'if row[2]=='CabinetFront'else'visuallyObserved',
     note='位置與名稱依外觀；設備功能細分類、櫃箱結構與跨場景身分未確認。')
for i in range(1,3):
 add(3,f'A-S03-P{i:02}',f'照片下方第{i}個插座面板','Outlet',f'品牌建築照片下方白牆，左右第{i}個插座',['插座'])
for i in range(1,3):
 add(3,f'A-S03-CH{i:02}',f'洽談桌近側第{i}張木框椅','Chair',f'洽談桌近側，由黑門方向往窗側第{i}張',['椅子','座椅'],note='只記本次可區分的兩張，其他椅子另待盤點。')
gap(3,'側邊灰色廚具的上櫃與下櫃分界','可見一排上、下櫃，未可靠逐門計數，暫不合成一個置物櫃。')
gap(3,'壁龕書籍、層板與高櫃下半部','需要逐本、逐部件與獨立櫃箱確認。')
gap(3,'遠處櫃組與接待桌椅','與其他場景可能重複，需補近照及身分確認。')

# Scene 4 remains separate from the look-alike side kitchen in scene 3.
corridor=[
 ('A-S04-E01','近景弧形深色水龍頭','Faucet','近景水槽後方',['水龍頭']),
 ('A-S04-E02','近景金屬色水槽','Sink','深色龍頭下方',['水槽']),
 ('A-S04-E03','近景黑色玻璃爐面','Cooktop','金屬鍋下方',['爐子','爐面']),
 ('A-S04-E04','近景上櫃下抽油煙機','RangeHood','近景金屬鍋上方',['抽油煙機']),
 ('A-S04-T01','近景淺色工作檯面','Surface','連接近景爐面與水槽',['檯面']),
 ('A-S04-T02','通道另一側深灰島台標記','Surface','近景水槽對面，帶斜面支撐',['檯面','島台']),
 ('A-S04-O01','爐面有蓋金屬鍋','DisplayObject','近景黑色爐面上',['鍋子','鍋']),
 ('A-S04-O02','長柄金屬麵食夾／撈具','DisplayObject','壁面掛桿上，靠爐面',['廚具','掛具']),
 ('A-S04-O03','木製長柄湯匙','DisplayObject','壁面掛桿上，靠水槽',['木匙','湯匙','掛具']),
 ('A-S04-O04','黑色杯架','DisplayObject','近景水槽旁',['杯架']),
 ('A-S04-O05','白色杯子','DisplayObject','黑色杯架上',['杯子']),
 ('A-S04-O06','水槽上方金屬置物架','Shelf','近景水槽上方壁面',['置物架','層架']),
 ('A-S04-O07','置物架左側白色圖案容器','DisplayObject','金屬架上左側',['容器','罐子']),
 ('A-S04-O08','置物架中央白色圖案容器','DisplayObject','金屬架上中央',['容器','罐子']),
 ('A-S04-O09','置物架右側黃色容器','DisplayObject','金屬架上右側',['容器','罐子']),
 ('A-S04-O10','水槽瀝水配件','Accessory','近景水槽上的黑色條狀瀝水板',['瀝水架','瀝水板']),
 ('A-S04-P01','壁面深色插座','Outlet','爐具與木匙附近',['插座']),
 ('A-S04-D01','通道布簾標記','Curtain','通往白色框門廚具展示的通道側',['窗簾','布簾']),
 ('A-S04-P02','通道壁面深色控制面板','ControlPanel','布簾旁白牆',['面板','控制面板'])]
for row in corridor:add(4,*row,note='近景可見；與島台場景相似物件先各自保存，尚未合併。')
gap(4,'近景上櫃與檯面下櫃門','相機靠檯面，部分櫃門被遮擋，未取得可靠完整分界。')
gap(4,'遠端白框廚具及其他區域','與廚房場景的可見物可能重複，待確認後增加同一物件觀察關係。')
gap(4,'上部與地面零件','尚未逐盞、逐格、逐片盤點。')
for a,b in [('A-S03-E05','A-S04-E01'),('A-S03-E04','A-S04-E02'),('A-S03-E02','A-S04-E03'),
            ('A-S03-E03','A-S04-E04'),('A-S03-O06','A-S04-O01'),('A-S03-T01','A-S04-T02'),
            ('A-S03-D01','A-S04-D01'),('A-S03-E09','A-S04-P02'),('REC-B08','A-S02-L01'),
            ('REC-F02','A-S03-F01')]:pair(a,b,'跨拍攝點外觀、配置或地標相似；無正式空間圖或使用者逐項確認，暫不合併。')

# Scene 5: distinguish physical jars from the overlaid storage demonstration.
kitchen=[
 ('A-S05-E01','白色水槽','Sink','兩本展示書籍右側',['水槽']),
 ('A-S05-E02','金屬色水平出水龍頭','Faucet','白色水槽後方',['水龍頭']),
 ('A-S05-E03','黑色三爐頭爐具','Cooktop','白框門廚房爐具側檯面',['爐子','爐面','瓦斯爐']),
 ('A-S05-E04','銀黑色抽油煙機','RangeHood','黑色三爐頭爐具上方',['抽油煙機']),
 ('A-S05-E05','爐具下方嵌入式設備','Appliance','由通道可見的爐具下方',['設備','烤箱']),
 ('A-S05-T01','帶灰色紋路的廚房檯面','Surface','沿白色水槽、轉角與爐具分布',['檯面']),
 ('A-S05-C01','窗側白色高櫃門面','CabinetFront','水槽窗側、收納展示媒體旁',['櫃子','置物櫃','高櫃']),
 ('A-S05-O01','Apartment 展示書','Book','水槽側檯面靠轉角的較大展示書',['書','書籍']),
 ('A-S05-O02','BAKING 展示書','Book','Apartment 展示書右側',['書','書籍']),
 ('A-S05-O03','STORER 小型展示書','Book','Apartment 書左側',['書','書籍']),
 ('A-S05-O04','書籍旁實體資訊牌','Sign','BAKING 書與罐子之間',['資訊牌','展示牌']),
 ('A-S05-O05','水槽旁小型透明有蓋罐','DisplayObject','書籍與水槽間，較小的一罐',['罐子','容器']),
 ('A-S05-O06','水槽旁大型透明有蓋罐','DisplayObject','小型罐右側，白色顆粒內容物',['罐子','容器']),
 ('A-S05-O07','轉角白色花器','DisplayObject','轉角插花下方',['花瓶','花器']),
 ('A-S05-O08','轉角綠白色插花','DisplayObject','白色花器內',['花','插花']),
 ('A-S05-O09','紅色茶罐','DisplayObject','轉角花器前方',['茶罐','罐子']),
 ('A-S05-O10','綠色圓形展示牌','Sign','轉角花器左側',['展示牌','圓牌']),
 ('A-S05-O11','金屬色桌上器皿架一','DisplayAssembly','轉角檯面靠爐具一側',['器皿架','展示組']),
 ('A-S05-O12','金屬色桌上器皿架二','DisplayAssembly','綠色圓牌前方',['器皿架','展示組']),
 ('A-S05-O13','資訊展示牌一','Sign','爐具與綠色圓牌之間，靠爐具側',['資訊牌','展示牌']),
 ('A-S05-O14','資訊展示牌二','Sign','資訊牌一右側',['資訊牌','展示牌']),
 ('A-S05-O15','綠色瓶身展示瓶','DisplayObject','爐具側檯面、白色波紋器皿左側',['瓶子','展示瓶']),
 ('A-S05-O16','白色波紋器皿一','DisplayObject','綠色瓶子右側，三個白色波紋器皿最左',['器皿','裝飾品']),
 ('A-S05-O17','白色波紋器皿二','DisplayObject','三個白色波紋器皿中間',['器皿','裝飾品']),
 ('A-S05-O18','白色波紋器皿三','DisplayObject','三個白色波紋器皿最右',['器皿','裝飾品']),
 ('A-S05-O19','壁面調味架','Shelf','轉角上方，承放五個容器',['置物架','層架']),
 ('A-S05-O20','調味架左側圓罐','DisplayObject','壁面架由左到右第一罐',['罐子','調味罐']),
 ('A-S05-O21','調味架中央圓罐','DisplayObject','壁面架由左到右第二罐',['罐子','調味罐']),
 ('A-S05-O22','調味架右側圓罐','DisplayObject','壁面架由左到右第三罐',['罐子','調味罐']),
 ('A-S05-O23','調味架左側長嘴容器','DisplayObject','三個圓罐右側、兩個長嘴容器中的左個',['容器','調味容器']),
 ('A-S05-O24','調味架右側長嘴容器','DisplayObject','壁面架最右長嘴容器',['容器','調味容器']),
 ('A-S05-O25','壁面紙巾架','Accessory','壁面調味架左上方',['紙巾架']),
 ('A-S05-O26','紙巾捲','DisplayObject','壁面紙巾架上',['紙巾']),
 ('A-S05-O27','爐具旁小型德國旗','DisplayObject','爐具靠通道一端的檯面',['旗子','德國旗']),
 ('A-S05-O28','爐具旁黑白圖案牌','Sign','小型旗子旁',['展示牌','圖案牌'])]
for row in kitchen:
 add(5,*row,status='boundaryProvisional'if row[2]=='CabinetFront'else'visuallyObserved',
     note='外觀名稱；標示文字不作為設備品牌、購買日期、食品種類或材質的推定。')
for i in range(1,5):
 add(5,f'A-S05-U{i:02}',f'水槽側白框上櫃第{i}門面','CabinetFront',
     f'面向水槽側上櫃，轉角往窗側第{i}個可辨識把手門面',['櫃子','置物櫃','上櫃'],
     status='boundaryProvisional',note='依本次可辨識把手與門面暫編，完整門數、方向與櫃箱需使用者近照複核。')
data['media'].append({'id':'A-M05-01','houseId':'HOUSE-A','sceneId':'A-SC05','label':'拉籃收納疊加展示媒體',
 'kind':'MediaUnconfirmedFormat','aboutObjectId':None,'candidateObjectIds':['A-S05-C01'],
 'anchor':'水槽窗側高櫃旁','bindingStatus':'needsConfirmation','sourceId':'SRC-A-TOUR',
 'url':None,'platformMediaId':None,'transcript':None,
 'note':'畫面內的拉籃與瓶罐不計入實體盤點；媒體格式與介紹的精確櫃體待確認。'})
gap(5,'爐具側與轉角上櫃完整分界','只暫編可清楚辨識的水槽側門面；其他門片須補足近照與順序核對。')
gap(5,'全部下櫃、抽屜與轉角機構','多被檯面遮蔽，透過通道僅見部分；不以一個置物櫃涵蓋全部。')
gap(5,'小型器皿架內的零件與背側小物','目前保留兩個組件標記，不虛構每個內部零件或食品內容。')
gap(5,'條形照明、窗格與其他天花設備','可見但尚未逐件完成位置與身分確認。')

# Same-scene relationships are explicit, never inferred solely from similar names.
byid={o['id']:o for o in data['objects']}
for child,parent in [('A-S02-O02','A-S02-O01'),('A-S02-O01','A-S02-T02'),('A-S02-O03','A-S02-T02'),
                     ('A-S02-O04','A-S02-F03'),('A-S02-O06','A-S02-O07'),
                     ('A-S03-O01','A-S03-T01'),('A-S03-O02','A-S03-T01'),('A-S03-O06','A-S03-E02'),
                     ('A-S03-O07','A-S03-D02'),('A-S03-O08','A-S03-D02'),('A-S03-O09','A-S03-F02'),
                     ('A-S04-O01','A-S04-E03'),('A-S04-O05','A-S04-O04'),('A-S04-O07','A-S04-O06'),
                     ('A-S04-O08','A-S04-O06'),('A-S04-O09','A-S04-O06'),('A-S04-O10','A-S04-E02'),
                     ('A-S05-O08','A-S05-O07'),('A-S05-O20','A-S05-O19'),('A-S05-O21','A-S05-O19'),
                     ('A-S05-O22','A-S05-O19'),('A-S05-O23','A-S05-O19'),('A-S05-O24','A-S05-O19'),
                     ('A-S05-O26','A-S05-O25')]:byid[child]['placedOn']=parent
for i in range(1,4):byid[f'A-S01-L{i:02}']['associatedCabinetId']=f'REC-C0{i}'

(ROOT/'data').mkdir(exist_ok=True)
for obj in data['objects']:
    for alias,kind in [('烤箱','Oven'),('冰箱','Refrigerator')]:
        if obj['kind']=='Appliance' and alias in obj['aliases']:
            obj['aliases'].remove(alias)
            obj.setdefault('unconfirmedAliases',[]).append(alias)
(ROOT/'data/house-a.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
for scene in data['scenes']:
    rows=[o for o in data['objects']if o['firstSceneId']==scene['id']]
    path=ROOT/'data'/f'{scene["id"]}-objects.csv'
    with path.open('w',encoding='utf-8-sig',newline='')as f:
        fields=['id','houseId','label','kind','anchor','status','actualSpaceId','suggestedSpaceId','note']
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
if not(ROOT/'data/identity-decisions.json').exists():
 (ROOT/'data/identity-decisions.json').write_text('[]\n',encoding='utf-8')
print(json.dumps({'object_markers':len(data['objects']),'observations':len(data['observations']),
 'media':len(data['media']),'identity_candidates':len(data['identityReviews']),'gaps':len(data['gaps']),
 'per_scene':{s['label']:sum(o['firstSceneId']==s['id']for o in data['objects'])for s in data['scenes']}},ensure_ascii=False))
