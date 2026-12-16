"""Value validation shared by revision CLI and semantic regression tests."""
import math

def positive(value):return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>0

def validate_profile_values(profiles):
    for p in profiles:
        home='HOUSE-B' if p['objectId'].startswith('B-') else 'HOUSE-A'
        role=p['classification']['value']
        if role not in {'decoration','furniture','storage','equipment','fixture','component'} and not (role is None and p['classification']['status'] in {'unknown','pending','withdrawn','refuted'}):raise ValueError('Invalid role')
        for field,v in p.items():
            if field in {'id','objectId'}:continue
            value=v['value']
            if value is None:continue
            if field=='dimensions':
                if 'measurementText' in value:
                    if not isinstance(value['measurementText'],str) or not value['measurementText'].strip() or value.get('basis') not in {'userConfirmedInnerDimensions','userConfirmedDescribedDimensions'}:raise ValueError('Dimension description needs measurement basis')
                    for k in ['widthCm','depthCm','heightCm','innerWidthCm','innerDepthCm','innerHeightCm']:
                        if k in value and not positive(value[k]):raise ValueError('Invalid recorded dimension')
                elif not all(positive(value.get(k)) for k in ['widthCm','depthCm','heightCm']):raise ValueError('Positive centimetre dimensions required')
            if field=='valuation':
                bundled=value.get('includedInParentId') and value.get('minTwd') is None and value.get('maxTwd') is None
                reference=value.get('basis')=='userConfirmedReferenceEstimate' and value.get('minTwd') is None and value.get('maxTwd') is None and isinstance(value.get('referenceObjectIds'),list) and bool(value['referenceObjectIds']) and all(isinstance(x,str) and x.startswith(('REC-','A-S','B-S')) for x in value['referenceObjectIds'])
                if not bundled and not reference and (not positive(value.get('minTwd')) or not positive(value.get('maxTwd')) or value['minTwd']>value['maxTwd']):raise ValueError('Invalid price range')
                if bundled and not value['includedInParentId'].startswith('REC-C'):raise ValueError('Invalid bundled estimate parent')
                if value.get('currency')!='TWD':raise ValueError('This valuation schema requires TWD')
            if field=='storage':
                if 'capacityText' in value:
                    if not isinstance(value['capacityText'],str) or not value['capacityText'].strip() or value.get('capacityBasis')!='userAttestedNotComputed':raise ValueError('Reported capacity needs text and basis')
                    continue
                if not all(positive(value.get(k)) for k in ['innerWidthCm','innerDepthCm','innerHeightCm','envelopeLitres','planningUsableLitres','usableFactor']):raise ValueError('Invalid storage values')
                if not 0<value['usableFactor']<=1:raise ValueError('Invalid usable factor')
                litres=value['innerWidthCm']*value['innerDepthCm']*value['innerHeightCm']/1000
                if abs(value['envelopeLitres']-litres)>.011 or abs(value['planningUsableLitres']-value['envelopeLitres']*value['usableFactor'])>.011:raise ValueError('Storage arithmetic mismatch')
                dim=p.get('dimensions',{}).get('value')
                if dim and any(value[a]>=dim[b] for a,b in [('innerWidthCm','widthCm'),('innerDepthCm','depthCm'),('innerHeightCm','heightCm')]):raise ValueError('Inner dimensions must be smaller than outer')
            if field in {'usage','maintenance','suitableContents','unsuitableContents'}:
                if not isinstance(value,(list,str)):raise ValueError('Instruction needs a string/list')
                if isinstance(value,list) and not all(isinstance(s,str) and s.strip() for s in value):raise ValueError('Empty/invalid instruction step')
            if field=='sale':
                if value.get('scope')!=home+'-demo-handover':raise ValueError('Sale policy crossed tour scope')
                if value.get('included') is not None and type(value['included']) is not bool:raise ValueError('Sale inclusion must be boolean/null')

