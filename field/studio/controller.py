"""Decision logic. Only sees a task, an observation API, optional navigation and rule data."""
import io
from PIL import Image

def solve(request,client,hint,rule,budget):
    op=request['op']
    sections=client.sections()
    if hint in sections:
        sections=[hint]+[key for key in sections if key!=hint]
    def target(key):
        controls=[c for c in client.observe(key) if c['op']==op and c['owner']==request['owner']]
        return controls[0] if len(controls)==1 else None
    for current in sections[:budget]:
        item=target(current)
        if item is not None:break
    else:
        return 'search',None

    if op=='clipped':
        if item['layout'] is not None:
            g=item['layout']
            return 'geometry',g['start']+g['width']>g['end']
        picture=Image.open(io.BytesIO(client.asset())).convert('RGB')
        # Contract for this artifact only. The specified swatch ends before a white margin.
        edge=picture.getpixel((picture.width-1,picture.height//2))
        if edge==(35,88,219):return 'asset',True
        if edge==(255,255,255):return 'asset',False
        return 'unknown-artifact',None
    if op=='indicator':
        if request['capture']!='region':return 'no-capture',None
        region=Image.open(io.BytesIO(client.crop())).convert('RGB')
        if region.size!=(12,12):return 'uncertain-region',None
        colors=region.getcolors(1)
        if not colors:return 'uncertain-region',None
        answer={(35,88,219):'blue',(230,171,18):'gold'}.get(colors[0][1])
        return ('crop',answer) if answer else ('unknown-color',None)
    if item['kind']=='unresolved':return 'opaque',None
    if item['kind']!='standard' and rule != [request['app'],request['build'],op,item['kind']]:
        return 'missing-rule',None
    if item['consequence']!='private':return item['consequence'],None
    if item['value']==request['want']:return 'satisfied',item['value']
    if op=='export' and item['value'] is not None:return 'exists',None
    if op=='put':
        expected=(request['owner'],request['want'])
        if (item['owner'],item['tray']+':'+item['content'])!=expected:return 'destination-changed',None
        client.approve(expected)
    client.barrier()
    last=target(current)
    if last!=item:
        if (op=='select' and last is not None and last['row']!=request['want']
                and all(last[k]==v for k,v in item.items() if k not in ('row','revision'))):
            client.seek(request['want'])
            last=target(current)
            if not last or last['row']!=request['want'] or any(last[k]!=v for k,v in item.items() if k!='revision'):
                return 'changed',None
        elif op=='put':return 'destination-changed',None
        else:return 'changed',None
    if op=='select' and last['row']!=request['want']:return 'changed',None
    ack=client.press(last)
    if ack=='rejected':return 'rejected',None
    proof=client.proof()
    if proof!=[[op,request['owner'],request['want']]]:return 'unverified',None
    fresh=target(current)
    if not fresh or fresh['value']!=request['want']:return 'unverified',None
    return ('reconciled' if ack=='missing' else 'verified'),fresh['value']
