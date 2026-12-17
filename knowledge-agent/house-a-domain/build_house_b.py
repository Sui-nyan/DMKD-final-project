"""Manual panorama survey transcription. Rebuilding overwrites the B draft only."""
import json,csv
from pathlib import Path
from enrichment import profile,ROLE_LABEL,NOTICE
ROOT=Path(__file__).resolve().parent
URL='https://livetour.istaging.com/8e2a2f47-3b20-4f77-9fcf-03c2f2bc0ea9'
objects=[];observations=[];media=[];gaps=[];reviews=[]

def add(scene,id,kind,label,anchor,aliases=(),part=None,on=None,status='visuallyObserved'):
    oid=f'B-S{scene:02}-{id}'
    o={'id':oid,'houseId':'HOUSE-B','label':label,'kind':kind,'aliases':list(aliases),'anchor':anchor,
       'firstSceneId':f'B-SC{scene:02}','actualSpaceId':None,'suggestedSpaceId':f'B-SP{scene:02}',
       'locationStatus':'needsConfirmation','identityStatus':'unreviewedAcrossScenes','status':status,
       'partOf':part,'placedOn':on,'productModelId':None,'price':None,'dimensions':None,'material':None,'usageSteps':None,
       'instructionMediaIds':[],'sourceIds':['SRC-B-TOUR'],
       'note':'人工環視辨識；非自動偵測或現場查核。門面不等於獨立櫃箱，隱藏部分與細分類待確認。'}
    objects.append(o)
    observations.append({'id':'OBS-'+oid,'houseId':'HOUSE-B','sceneId':o['firstSceneId'],'objectId':oid,'anchor':anchor,
      'sourceId':'SRC-B-TOUR','hotspotId':None,'sphericalCoordinates':None,'note':'可見紀錄；未寫入平台熱點，不代表實際歸屬空間。'})
    return oid

def group(s,prefix,n,kind,label,anchor,aliases=()):
    for i in range(1,n+1):add(s,f'{prefix}{i:02}',kind,f'{label}第{i}單元',f'{anchor}；按本面視角由左至右第{i}單元',aliases,status='boundaryProvisional')

def gap(s,title,reason):gaps.append({'id':f'GAP-B-{len(gaps)+1:03}','houseId':'HOUSE-B','sceneId':f'B-SC{s:02}','title':title,'reason':reason,'status':'open'})

# 1 會客廳：白色 L 形廚具、中島、遠側會客家具。
group(1,'U',3,'CabinetFront','檯面左段白色上櫃門面','面向攪拌機與酒櫃上方',['上櫃','櫃子','置物櫃'])
group(1,'V',2,'CabinetFront','轉角右段白色上櫃門面','黑色斜面煙機左上方',['上櫃','櫃子','置物櫃'])
group(1,'D',4,'CabinetFront','L形工作檯下可見白色門面','酒櫃右側至轉角；分箱待確認',['下櫃','櫃子','置物櫃'])
group(1,'H',2,'CabinetFront','雙嵌入設備上方白色高櫃門面','黑色嵌入設備上方',['高櫃','櫃子','置物櫃'])
add(1,'C01','CabinetFront','嵌入設備右側長把手高櫃門面','雙設備右側靠隔牆',['高櫃','置物櫃','櫃子'])
add(1,'E01','RangeHood','黑色斜面抽油煙機','灰色背板中央、右段檯面上方',['抽油煙機'])
add(1,'E02','Oven','左側嵌入式烤箱','右側白色高櫃的兩台黑色設備中左側；爐腔與烤架外觀可辨',['烤箱'])
add(1,'E03','Appliance','右側黑色玻璃門嵌入設備','左側烤箱右邊',['設備'])
add(1,'E04','Appliance','工作檯下玻璃門層架設備','攪拌機下方、轉角工作檯最左端',['設備','酒櫃外觀設備'])
add(1,'E05','Appliance','銀色攪拌機外觀設備','L形檯面左端、資訊立牌右側',['設備','攪拌機'])
add(1,'E06','Sink','中島雙圓槽水槽組','中島靠白色高櫃一端',['水槽'])
add(1,'E07','Appliance','工作檯左側平板顯示設備','攪拌機左側、立起的螢幕',['設備','螢幕'])
add(1,'T01','Surface','L形白色工作檯面','沿灰色背板轉角延伸',['檯面'])
add(1,'T02','Surface','淺色中島檯面','雙圓槽與雙色花器所在中島',['檯面','島台'])
add(1,'X01','Panel','中島長方形蓋板','花器旁的灰色平板',['蓋板'])
add(1,'O01','DisplayObject','雙色圓肚玻璃花器','中島靠工作檯一側',['花器','擺設'],on='B-S01-T02')
add(1,'O02','DisplayObject','花器內乾燥枝條','雙色花器內',['擺設'],on='B-S01-O01')
add(1,'O03','DisplayObject','有蓋透明展示罐','煙機右側檯面',['罐子','擺設'],on='B-S01-T01')
add(1,'O04','DisplayObject','深色展示瓶','高櫃左側檯面',['瓶子','擺設'],on='B-S01-T01')
group(1,'G',2,'DisplayObject','藍色矮玻璃杯','透明罐與深色瓶之間',['杯子','擺設'])
add(1,'O05','DisplayAssembly','工作檯香料罐展示組','煙機左側；各小罐未清楚分界',['擺設'])
add(1,'O06','Sign','攪拌機左側資訊立牌','工作檯左端',['資訊牌','擺設'])
add(1,'O07','Artwork','隔牆左側抽象畫','會客區右側隔牆較大畫框',['畫作','擺設'])
add(1,'O08','Artwork','隔牆右側小型畫作','抽象畫右側上方',['畫作','擺設'])
add(1,'F01','Sofa','黃框淺色會客沙發','遠側地毯與展示書櫃之間',['沙發','家具'])
add(1,'F02','Table','黑色長方形會客桌','黃框沙發旁、三盞吊燈下',['桌子','家具'])
add(1,'R01','Rug','會客區淺色地毯','黃框沙發左前方',['地毯'])
group(1,'L',3,'Light','會客桌上方白色吊燈','會客桌長向排列',['吊燈'])
group(1,'S',4,'Shelf','遠側開放展示書架模組','黃框沙發背後',['置物架','置物櫃','櫃子'])
add(1,'O09','DisplayObject','會客桌花器','黑色會客桌上',['花器','擺設'])
add(1,'O10','DisplayObject','會客桌插花','會客桌花器內',['擺設'],on='B-S01-O09')
add(1,'O11','Artwork','靠牆地面大型抽象畫','黃框沙發左前方牆下',['畫作','擺設'])
add(1,'E08','Appliance','會客桌旁白色立式設備','黑色長桌右側地面；功能不明',['設備'])
add(1,'E09','Fixture','牆面黑色突出五金','抽象畫隔牆下部',['五金'])
gap(1,'上櫃門面與下櫃分箱','門片數依可見分界暫定；需正面照片、櫃體圖或現場確認。')
gap(1,'中島下部與水槽配件','下部被畫面遮擋；未辨識的配件與管路不補造。')
gap(1,'遠側書架小物與書籍','各模組保留獨立標記；小框、書籍、瓶器及插座未能全部逐件辨識。')
gap(1,'設備型號及能源','右側嵌入設備、酒櫃外觀設備、攪拌機與爐具型號及功能待確認。')

# 2 大客廳：中島、沙發、藍灰櫃牆與其他廚具展示區的視野。
add(2,'E01','Sink','中央中島金屬色矩形水槽','高弧形黑色龍頭旁',['水槽'])
add(2,'E02','Faucet','中島高弧形深色水龍頭','矩形水槽靠工作檯側',['水龍頭'])
add(2,'E03','Faucet','中島另一端白色弧形龍頭','長方形木色凹槽旁；功能待確認',['水龍頭'])
add(2,'T01','Surface','中央淺色長中島檯面','金屬水槽、白色龍頭與木色凹槽所在區',['島台','檯面'])
add(2,'X01','Accessory','水槽右側金屬瀝水架','中央矩形水槽內',['瀝水架'],part='B-S02-E01')
add(2,'X02','Surface','中島木色凹槽','白色龍頭前方',['凹槽'])
add(2,'O01','DisplayObject','中島深色橢圓托盤','兩支高腳杯與長花器下',['擺設'],on='B-S02-T01')
group(2,'G',2,'DisplayObject','中島透明細長高腳杯','橢圓托盤兩側',['杯子','擺設'])
add(2,'O02','DisplayObject','中島細長玻璃花器','橢圓托盤中央',['花器','擺設'])
add(2,'O03','DisplayObject','細長花器內枝條','中島托盤上',['擺設'],on='B-S02-O02')
add(2,'O04','DisplayObject','中島水果盤','中島另一端、黑色圓背椅旁',['擺設'])
add(2,'O05','DisplayAssembly','水果盤展示水果組','水果盤內；個數與真偽待確認',['擺設'],on='B-S02-O04')
group(2,'F',2,'Chair','中島黑色圓背椅','中島靠沙發側的兩張可辨座椅',['椅子','家具'])
add(2,'F03','Sofa','大客廳淺灰色沙發組','藍灰櫃牆前方；連續靠背視為一組、分件待核對',['沙發','家具'])
group(2,'C',4,'CabinetFront','藍灰櫃牆高櫃門面','沙發後方左右兩組長把手門面',['高櫃','置物櫃','櫃子'])
group(2,'S',2,'Shelf','櫃牆中央長展示層架','兩組藍灰高櫃之間',['置物架','櫃子'])
group(2,'N',2,'Shelf','櫃牆窄型開放層架','藍灰高櫃兩側的窄型書格',['置物架','櫃子'])
group(2,'L',2,'Light','大客廳金色放射狀吊燈','沙發與藍灰櫃牆上方',['吊燈'])
add(2,'L03','Light','窗側深色落地燈','沙發靠落地窗一端',['落地燈'])
add(2,'W01','Window','大客廳落地窗組','藍灰櫃牆右側；窗扇與玻璃分片另待核對',['窗戶'])
add(2,'E04','RangeHood','遠側金屬煙囪式抽油煙機','木色下櫃展示廚具爐面上方',['抽油煙機'])
add(2,'E05','Cooktop','遠側木色廚具黑色爐具','金屬煙囪煙機下方',['爐具','爐面'])
add(2,'E06','Sink','遠側工作檯深色水槽','木色下櫃長檯左側',['水槽'])
add(2,'E07','Faucet','遠側工作檯低位水龍頭','木色長檯左側水槽旁',['水龍頭'])
group(2,'U',4,'CabinetFront','遠側亮面上櫃門面','木色廚具左段上方',['上櫃','置物櫃','櫃子'])
group(2,'D',5,'CabinetFront','遠側木色下櫃可辨門面','木色長工作檯下方',['下櫃','置物櫃','櫃子'])
add(2,'O06','DisplayObject','遠側爐面金屬有蓋鍋','遠側煙囪煙機下方爐面左側',['鍋子','擺設'])
add(2,'O07','DisplayObject','遠側爐面紅色鍋','遠側煙囪煙機下方爐面右側',['鍋子','擺設'])
add(2,'O08','DisplayObject','遠側工作檯透明有蓋罐','紅色鍋右側',['罐子','擺設'])
add(2,'E08','Sink','深灰框展示廚具水槽','沙發左側深灰框展示區右端',['水槽'])
add(2,'E09','Faucet','深灰框展示廚具黑色龍頭','深灰框展示區水槽旁',['水龍頭'])
group(2,'K',3,'CabinetFront','深灰框展示區白色下櫃門面','深灰框工作檯下',['下櫃','置物櫃','櫃子'])
add(2,'O09','DisplayObject','深灰框工作檯金屬蒸鍋','深灰框檯面左側',['鍋子','擺設'])
add(2,'O10','DisplayObject','深灰框工作檯平底鍋','蒸鍋右側',['鍋子','擺設'])
add(2,'O11','DisplayObject','深灰框工作檯麵包狀擺設','深灰框檯面水槽左側',['擺設'])
add(2,'T02','Surface','深灰框展示廚具白色工作檯','沙發左側深灰框內',['檯面'])
gap(2,'中島下櫃與沙發組分件','背面與坐面遮擋，櫃面及沙發模組數未完成確認。')
gap(2,'櫃牆全部小物','書籍、相框、展示盒及小器皿無法逐件清楚辨識，不以一個擺設取代所有小物。')
gap(2,'同屋多套廚具對應','煙機、爐具及鍋具與廚房場景可能相似，但設備相對位置及鍋具配置不完全一致，暫不合併。')
gap(2,'白色廚具高櫃與冰箱外觀','遠側銀色高櫃功能未確認，不能直接標為冰箱。')

# 3 廚房：近景爐具、設備櫃、餐桌、展示層架。
add(3,'E01','RangeHood','廚房大型金屬抽油煙機','拍攝點旁近景爐具正上方',['抽油煙機'])
add(3,'E02','Cooktop','廚房黑色多爐頭爐具','近景金屬煙機下方',['爐具','爐面'])
add(3,'O01','DisplayObject','近景深身金屬有蓋鍋','近景爐具靠窗端左側',['鍋子','擺設'])
add(3,'O02','DisplayObject','近景圓頂蓋金屬炒鍋','近景爐具右側、金屬背板前',['鍋子','擺設'])
add(3,'T01','Surface','廚房近景工作檯面','爐具旁延伸至展示層架',['檯面'])
add(3,'S01','Shelf','靠窗金屬框開放層架','近景爐具右側',['置物架','置物櫃','櫃子'])
group(3,'J',3,'DisplayObject','展示層架澆水壺','靠窗層架不同層位，各自保留標記',['澆水壺','擺設'])
add(3,'O03','DisplayObject','層架內黑色淺盤','靠窗展示層架中層左側',['盤子','擺設'])
add(3,'O04','DisplayObject','黑色圓柱展示桶','開放層架底部靠餐桌側',['擺設'])
add(3,'O05','DisplayObject','紅色圓柱展示桶','黑色展示桶右側',['擺設'])
add(3,'E03','Appliance','設備牆左側方形黑色嵌入設備','三台嵌入設備中最左側',['設備'])
add(3,'E04','Appliance','設備牆中央嵌入設備','三台嵌入設備中間，功能型號待確認',['設備'])
add(3,'E05','Oven','設備牆右側嵌入式烤箱','三台嵌入設備最右側，可辨烤架腔體',['烤箱'])
group(3,'C',4,'CabinetFront','設備牆下部可見櫃門單元','三台嵌入設備下方與左側',['下櫃','置物櫃','櫃子'])
add(3,'C05','CabinetFront','設備牆右側高櫃門面','右側烤箱右邊',['高櫃','置物櫃','櫃子'])
add(3,'S02','Shelf','設備牆上方長展示層架','三台設備上方長橫板',['置物架','櫃子'])
group(3,'P',3,'Artwork','設備牆上方相框','長展示層架上由左至右可辨三框',['相框','擺設'])
add(3,'O06','DisplayObject','長層架乾燥花器','設備牆上方中央',['花器','擺設'])
add(3,'C06','CabinetFront','遠側玻璃展示櫃左門','餐桌對側、深色玻璃門展示櫃',['置物櫃','櫃子'])
add(3,'C07','CabinetFront','遠側玻璃展示櫃右門','左門右側',['置物櫃','櫃子'])
add(3,'F01','Table','木色洽談餐桌','黑紅展示桶後方',['桌子','家具'])
group(3,'CH',2,'Chair','餐桌深色編織紋靠背椅','餐桌後方可辨兩張椅子',['椅子','家具'])
group(3,'L',2,'Light','餐桌白色幾何吊燈','木色餐桌上方',['吊燈'])
add(3,'O07','DisplayObject','玻璃水果碗','近景中島另一側的透明碗',['碗','擺設'])
add(3,'O08','DisplayAssembly','水果碗展示水果組','透明碗內，個數與材質待核對',['擺設'],on='B-S03-O07')
add(3,'O09','DisplayAssembly','中島金屬疊鍋展示組','水果碗旁；各鍋未完全分界',['擺設'])
gap(3,'近景檯面下櫃門','下部被縮圖列與檯面遮擋，需補正面近照，不推定門片數。')
gap(3,'層架壺具及餐桌椅細節','壺具外型相似，記錄可辨標記但順序與是否鏡面反射需人工核對；遠側椅子尚未全數可辨。')
gap(3,'嵌入設備與玻璃櫃內容物','左及中央設備功能、品牌型號、玻璃櫃內每個杯碗待補。')
gap(3,'烤箱操作與影片','僅記錄可見烤箱外觀，不虛構操作影片、型號專用手冊與供電。')

# 4 更衣間：門面、開放收納、島櫃、鏡子及展示衣物。
group(4,'C',6,'Wardrobe','黑框玻璃衣櫃門面','更衣間大面玻璃櫃牆，由左至右',['衣櫃','高櫃','置物櫃','櫃子'])
group(4,'D',4,'Drawer','玻璃衣櫃中央抽屜','玻璃衣櫃中段可辨抽屜由上至下',['抽屜'],)
for o in objects:
    if o['id'].startswith('B-S04-D'):o['suggestedPartOf']='B-S04-C03';o['note']+='抽屜所屬門面為暫定，櫃箱分界須確認。'
add(4,'C07','Wardrobe','右側開放掛衣櫃','玻璃櫃牆最右側、可見衣架',['衣櫃','置物櫃','櫃子'])
add(4,'D05','Drawer','右側開放衣櫃白色淺抽','右側開放掛衣櫃中段',['抽屜'],part='B-S04-C07')
add(4,'C08','CabinetFront','窗側木紋抽屜櫃單元','黃色提袋旁、鏡面左側木紋櫃',['置物櫃','櫃子'])
group(4,'N',2,'Drawer','窗側木紋櫃抽屜','窗側木紋櫃可辨兩層',['抽屜'])
add(4,'S01','Shelf','窗側黑框開放掛衣層架','黃色提袋上方黑色橫架',['置物架','置物櫃','櫃子'])
add(4,'S02','Shelf','鏡面旁小物收納格模組','木紋工作檯上方多格收納',['置物架','置物櫃','櫃子'])
add(4,'S03','Shelf','長鏡前工作檯與層架','小物格模組旁的長檯',['置物架','置物櫃','櫃子'])
add(4,'S04','Shelf','走道端黑框收納架','窗與走道交界處，可見多層格',['置物架','置物櫃','櫃子'])
add(4,'M01','Mirror','更衣間長方形鏡面','小物格與木紋工作檯背後',['鏡子'])
add(4,'D06','Door','更衣間黑框玻璃隔門','通往走道的黑框雙片玻璃區',['門'])
add(4,'W01','Window','更衣間窗組','窗側掛衣架後方',['窗戶'])
add(4,'F01','Furniture','更衣間中央島櫃檯','草編籃所在長形中央島櫃；收納結構待補',['家具','中島'])
add(4,'O01','DisplayObject','中央草編收納籃','中央島櫃近端',['籃子','擺設'],on='B-S04-F01')
add(4,'O02','DisplayObject','黃色展示提袋','窗側黑框掛衣架檯面',['提袋','擺設'])
group(4,'B',3,'DisplayObject','玻璃櫃內橘色展示盒','左半玻璃櫃檯面可辨盒件',['盒子','擺設'])
add(4,'O03','DisplayObject','右側開放櫃橘色展示盒','開放掛衣櫃下部',['盒子','擺設'])
add(4,'O04','DisplayObject','玻璃衣櫃內深色展示衣物','玻璃櫃右半掛衣桿',['衣物','擺設'])
add(4,'O05','DisplayObject','靠走道淺色展示衣物','靠走道黑框掛衣架內',['衣物','擺設'])
add(4,'O06','DisplayObject','右側開放衣櫃衣架','最右開放掛衣櫃上方',['衣架','擺設'])
add(4,'O07','Plant','窗側高枝展示植物','黃色提袋左側地面花盆',['植物','擺設'])
add(4,'O08','DisplayObject','高枝植物編紋花盆','窗側高枝植物下',['花盆','擺設'])
add(4,'O09','Plant','窗側低矮展示植物','高枝花盆右側地面',['植物','擺設'])
add(4,'O10','DisplayObject','低矮植物花盆','低矮植物下',['花盆','擺設'])
add(4,'O11','DisplayObject','開放衣櫃底部鞋狀擺設','右側白色掛衣櫃底格',['擺設'])
add(4,'O12','Artwork','開放衣櫃檯面小相框','右側白色淺抽上',['相框','擺設'])
add(4,'P01','Outlet','更衣間隔牆白色插座','中央島櫃右側隔牆下部',['插座'])
gap(4,'衣櫃門面與抽屜歸屬','六個門面暫定分界，不宣稱六個獨立櫃箱；中央抽屜與門面歸屬待核對。')
gap(4,'收納格、衣架與衣物逐件數量','可辨衣物與盒件各自標記；更小物件、上方格數、鞋子雙數與衣架總數待近照。')
gap(4,'島櫃與窗側櫃面分界','島櫃內部、背面門片與實際尺寸未知；鏡面反射不另算第二個實體。')
gap(4,'樓層窗扇與照明數量','保留可見窗組；全屋嵌燈、軌道燈、窗扇分片及通風設備數量待逐件核對。')

# On-screen image hotspots are information resources, never furniture in the photographed room.
for sid,anchors in [(1,['左段上櫃前','酒櫃右側下櫃前','中島近側','中島右側']), (2,['遠側亮面上櫃前','遠側木色下櫃前']), (4,['走道端黑框收納架前'])]:
    for anchor in anchors:media.append({'id':f'B-M{len(media)+1:02}','houseId':'HOUSE-B','sceneId':f'B-SC{sid:02}',
      'label':'畫面資訊熱點（內容待開啟核對）','kind':'ImageHotspot' if sid!=4 else 'InformationHotspot','aboutObjectId':None,'anchor':anchor,
      'sourceId':'SRC-B-TOUR','bindingStatus':'unconfirmed','url':None,'platformMediaId':None,'transcript':None,
      'note':'只確認熱點存在；未將熱點內容當成實體物件或使用影片，也未建立未確認的操作影片關係。'})

for left,right,why in [('B-S02-E04','B-S03-E01','均為金屬抽油煙機，配置與鍋具不同，須核對是否同一套。'),
 ('B-S02-E05','B-S03-E02','遠景與近景爐具可能相同，需確認爐頭排列。'),
 ('B-S02-O06','B-S03-O01','有蓋金屬鍋外觀相似，尚無唯一特徵可確認。'),
 ('B-S02-O04','B-S03-O07','不同視角均見水果盤／碗；形狀及位置需核對。'),
 ('B-S03-J01','B-S03-J02','層架中相似壺具可能受玻璃或鏡面反射影響；在確認前保留不同觀察標記，不宣稱兩個獨立實體。')]:
    reviews.append({'id':f'IDR-B-{len(reviews)+1:03}','leftId':left,'rightId':right,'reason':why,'status':'pending'})
data={'version':'house-b-domain-1.0','identityPolicy':'Only confirmed same physical objects share an ID; uncertainty stays separate; never merge houses.',
 'scope':'Four scenes visually reviewed. This is a traceable first inventory, not a certified exhaustive census.',
 'houses':[{'id':'HOUSE-B','label':'房屋 B：Taya_Taichung 展示場域','kind':'showroomTour','tourUrl':URL,
   'address':{'full':'台中市西屯區台灣大道二段939號','street':'台灣大道二段939號','district':'西屯區','city':'台中市','postalCode':'407','countryCode':'TW'},
   'latitude':24.1626,'longitude':120.6485}],
 'spaces':[{'id':f'B-SP{i:02}','houseId':'HOUSE-B','label':name+'觀察區域','capturePointId':f'B-CP{i:02}','boundaryStatus':'needsConfirmation','independentRoom':None,'note':'拍攝點區域，不代表獨立房間或實際封閉邊界。'} for i,name in enumerate(['會客廳','大客廳','廚房','更衣間'],1)],
 'scenes':[{'id':f'B-SC{i:02}','houseId':'HOUSE-B','label':name,'capturePointId':f'B-CP{i:02}','url':URL+f'?index={i}','surveyStatus':'surroundingsReviewed','platformSceneId':None,'note':'index 入口已由畫面切換核對；非平台永久 UUID。'} for i,name in enumerate(['會客廳','大客廳','廚房','更衣間'],1)],
 'capturePoints':[{'id':f'B-CP{i:02}','houseId':'HOUSE-B','spaceId':f'B-SP{i:02}'} for i in range(1,5)],
 'objects':objects,'observations':observations,'media':media,'identityReviews':reviews,'gaps':gaps,
 'productModels':[],'quotes':[],'manuals':[],'legacyRedirects':[],
 'sources':[{'id':'SRC-B-TOUR','kind':'VisualSurvey','url':URL,'note':'人工逐場景環視記錄，包含四向視野；非現場量測、認證或隱藏部位完整盤點。'}]}

def b_profile(o):
    p=profile(o)
    for key,value in p.items():
        if isinstance(value,dict) and 'sourceId' in value:value['sourceId']=value['sourceId'].replace('SRC-A-','SRC-B-')
    p['sale']['value']['policyId']=p['sale']['value']['policyId'].replace('POL-A-','POL-B-')
    return p

rows=[('全部擺設有哪些？',None,'classification'),('哪些家具會隨屋交付？',None,'sale'),('這間房家具總價多少？',None,'aggregation'),
 ('中島花器是擺設嗎？','B-S01-O01','classification'),('花器會一起賣嗎？','B-S01-O01','sale'),('乾燥枝條會隨屋交屋嗎？','B-S01-O02','sale'),
 ('黃色提袋可以帶走嗎？','B-S04-O02','sale'),('衣櫃裡展示衣物會一起賣嗎？','B-S04-O04','sale'),('牆上的畫是裝飾嗎？','B-S01-O07','classification'),
 ('金屬鍋會附送一起賣嗎？','B-S03-O01','sale'),('黃框沙發會一起賣嗎？','B-S01-F01','sale'),('沙發的估價？','B-S01-F01','valuation'),
 ('沙發大小？','B-S01-F01','dimensions'),('沙發如何使用？','B-S01-F01','usage'),('沙發怎麼清潔？','B-S01-F01','maintenance'),
 ('會客桌估價？','B-S01-F02','valuation'),('會客桌尺寸？','B-S01-F02','dimensions'),('會客桌怎麼使用？','B-S01-F02','usage'),
 ('黑色圓背椅隨屋交付嗎？','B-S02-F01','sale'),('黑色圓背椅估價？','B-S02-F01','valuation'),('椅子寬度與高度？','B-S02-F01','dimensions'),
 ('椅子如何使用？','B-S02-F01','usage'),('椅子承重幾公斤？','B-S02-F01','loadLimit'),('餐桌可搬動嗎？','B-S03-F01','relocation'),
 ('餐桌材質？','B-S03-F01','material'),('餐桌需要多少淨空？','B-S03-F01','clearance'),('家具保固多久？','B-S03-F01','warranty'),
 ('家具交付時間與搬運費？','B-S03-F01','delivery'),('上櫃如何打開？','B-S01-U01','usage'),('上櫃外部尺寸？','B-S01-U01','dimensions'),
 ('上櫃的可容納空間？','B-S01-U01','storage'),('玻璃衣櫃容量幾公升？','B-S04-C01','storage'),('衣櫃如何使用？','B-S04-C01','usage'),
 ('衣櫃會一起賣嗎？','B-S04-C01','sale'),('衣櫃層板能調整嗎？','B-S04-C01','storage'),('衣櫃承重幾公斤？','B-S04-C01','storage'),
 ('衣櫃有拉籃嗎？','B-S04-C01','storage'),('衣櫃開啟方向？','B-S04-C01','storage'),('衣櫃抽屜內徑？','B-S04-D01','storage'),
 ('衣櫃抽屜如何操作？','B-S04-D01','usage'),('衣櫃抽屜滑軌哪一種？','B-S04-D01','storage'),('開放層架適合放什麼？','B-S04-S01','suitableContents'),
 ('置物櫃不能放什麼？','B-S04-C08','unsuitableContents'),('衣櫃怎麼保養？','B-S04-C01','maintenance'),('衣櫃前需要多少通道淨空？','B-S04-C01','clearance'),
 ('櫃子總容量可以加總嗎？',None,'aggregation'),('衣櫃放得下大行李箱嗎？','B-S04-C01','storage'),
 ('為什麼更衣間沒有看到烤箱？',None,'navigation'),('廚房烤箱有使用教學影片嗎？','B-S03-E05','usage'),('爐具能直接點火嗎？','B-S03-E02','power')]
questions=[]
for i,(q,oid,intent) in enumerate(rows,1):
    sid=next((o['firstSceneId'] for o in objects if o['id']==oid),None)
    if intent=='navigation':sid='B-SC04'
    questions.append({'id':f'CQ-B-{i:03}','houseId':'HOUSE-B','question':q,'objectId':oid,'sceneId':sid,'intent':intent,
      'requiredFields':{'classification':['classification','purpose','sale'],'aggregation':['identityReviews','partOf','knowledgeStatus'],'navigation':['destinations']}.get(intent,[intent]),
      'expectedStatus':'navigation_clarify' if intent=='navigation' else 'aggregation_blocked' if intent=='aggregation' else 'scenario_list' if oid is None else 'scenario_answer'})
k={'version':'house-b-scenario-1.0','notice':NOTICE,
 'sources':[{'id':'SRC-B-POLICY','note':'依使用者本輪指定沿用擺設不隨屋售、家具隨屋交付的專案政策；非實際契約。'},
 {'id':'SRC-B-GENERATED','note':'依共享模板生成示例，非實測、廠商資料或市場報價。'},
 {'id':'SRC-B-CLASSIFICATION','note':'依人工環視標記暫定用途；功能、分箱與型號仍待確認。'}],
 'policies':[{'id':'POL-B-DECOR','label':'B 擺設僅展示、不隨屋出售'},{'id':'POL-B-FURNITURE','label':'B 家具按專案政策隨屋交付'},{'id':'POL-B-PENDING','label':'B 設備、櫃體與固定配備出售範圍待確認'}],
 'profiles':[b_profile(o) for o in objects],'questions':questions}
(ROOT/'data/house-b.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'data/scenario-knowledge-b.json').write_text(json.dumps(k,ensure_ascii=False,indent=2),encoding='utf-8')
if not (ROOT/'data/identity-decisions-b.json').exists():(ROOT/'data/identity-decisions-b.json').write_text('[]\n',encoding='utf-8')
fields=['id','houseId','label','kind','anchor','firstSceneId','actualSpaceId','status','partOf','aliases']
for s in data['scenes']:
    with (ROOT/f"data/{s['id']}-objects.csv").open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader()
        for o in objects:
            if o['firstSceneId']==s['id']:w.writerow({**o,'aliases':' | '.join(o['aliases'])})
with (ROOT/'data/house-b-object-knowledge.csv').open('w',encoding='utf-8-sig',newline='') as f:
    fields=['id','label','role','roleStatus','sale','dimensions','valuation','storage','usage','notice'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
    for p in k['profiles']:
        row={'id':p['objectId'],'label':next(o['label'] for o in objects if o['id']==p['objectId']),'role':ROLE_LABEL[p['classification']['value']],'roleStatus':'inferredRole','notice':NOTICE}
        for key in ['sale','dimensions','valuation','storage','usage']:row[key]=json.dumps(p.get(key,{'value':None,'status':'unknown'}),ensure_ascii=False)
        w.writerow(row)
lines=['# 房屋 B：50 個顧客問題與知識需求','',NOTICE,'','| 編號 | 問題 | 物件 | 屬性／關係 |','|---|---|---|---|']
lines += [f"| {q['id']} | {q['question']} | {q['objectId'] or '房屋 B／指定場景'} | {', '.join(q['requiredFields'])} |" for q in questions]
(ROOT/'HOUSE-B-QUESTIONS-50.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({'markers':len(objects),'observations':len(observations),'mediaHotspots':len(media),'pendingIdentity':len(reviews),'gaps':len(gaps),'questions':len(questions)}))
