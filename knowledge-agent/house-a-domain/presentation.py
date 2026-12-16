"""Customer presentation policy, without rewriting provenance or evidence."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def customer_answer(result, question=''):
    policy = json.loads((ROOT/'data/answer-policy.json').read_text(encoding='utf-8'))
    if policy['showGenerationLabel'] or result.get('status') != 'scenario_answer':
        return result
    values = result.get('knowledge', {})
    # Evidence questions must retain the original provenance explanation.
    if any(word in question for word in ['實測', '查證', '來源', '真實', '生成', '確定嗎']):
        return {**result, 'dataPolicy': policy}
    lines = ['依目前有效且有證據的已確認資料：' if result.get('publicationMode')=='formal' else '依本展示屋目前設定：']
    labels = {'usage':'使用方式', 'maintenance':'保養', 'material':'材質',
              'warranty':'保固', 'delivery':'交付', 'classification':'類別'}
    for field, item in values.items():
        v = item.get('value')
        if v is None:
            lines.append(labels.get(field, field)+'：待確認'); continue
        if field == 'dimensions' and 'measurementText' in v:
            lines.append('尺寸（保留量測基準）：'+v['measurementText']+'。')
        elif field == 'storage' and 'capacityText' in v:
            lines.append('容量／收納資料：'+v['capacityText']+'。')
        elif field == 'valuation' and 'estimateText' in v:
            lines.append('參考估價：'+v['estimateText']+'；這是估價，不是正式報價。')
        elif field == 'dimensions':
            lines.append(f"外部尺寸（寬×深×高）：{v['widthCm']}×{v['depthCm']}×{v['heightCm']} cm。")
        elif field == 'valuation':
            lines.append(f"參考估價：NT${v['minTwd']:,}–{v['maxTwd']:,}；正式報價另行確認。")
        elif field == 'storage':
            lines.append(f"內部尺寸（寬×深×高）：{v['innerWidthCm']}×{v['innerDepthCm']}×{v['innerHeightCm']} cm；規劃可用容量約 {v['planningUsableLitres']} L。")
            lines.append('是否放得下仍需核對物品尺寸、開口、層板及承重。')
        elif field == 'sale': lines.append(v['meaning'])
        elif isinstance(v, list): lines.extend(str(x) for x in v)
        else: lines.append(labels.get(field, field)+'：'+(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False)))
    return {**result, 'message':'\n'.join(lines), 'dataPolicy':policy}
