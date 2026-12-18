"""Offline checks of the trial sample, using only Python 3.9+."""
from pathlib import Path
from collections import Counter
import csv
import json
import math
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from grid import project

def check(condition,label):
    if not condition:
        raise ValueError(label)

def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))

def rows(name):
    with (ROOT/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def sides(r):
    return zip(r,r[1:]+r[:1])

def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def intersect(a,b,c,d):
    if any(max(a[k],b[k]) < min(c[k],d[k]) or max(c[k],d[k]) < min(a[k],b[k])
           for k in [0,1]):
        return False
    return cross(a,b,c)*cross(a,b,d)<=0 and cross(c,d,a)*cross(c,d,b)<=0

def simple(r):
    lines=list(sides(r))
    return len(set(map(tuple,r)))==len(r) and not any(
        intersect(a,b,c,d) for i,(a,b) in enumerate(lines)
        for j,(c,d) in enumerate(lines) if j>i+1 and (i,j)!=(0,len(r)-1))

def area(r):
    return sum(cross(r[0],p,q) for p,q in sides(r))/2

def inside(p,r):
    return sum((b[1]>p[1])!=(a[1]>p[1]) and
               (cross(a,b,p)>0)==(b[1]>a[1]) for a,b in sides(r))%2==1

def polygons(name,count):
    d=read('data/'+name+'.geojson')
    m=d['metadata']
    check(d['type']=='FeatureCollection' and m['synthetic'] is False and
          not m['navigation'] and not m['publicationCleared'], name+' draft metadata')
    items=d['features']
    check(len(items)==count==len(set(f['id'] for f in items)),name+' unique IDs')
    for f in items:
        g=f['geometry']
        check(f['type']=='Feature' and g['type']=='Polygon' and len(g['coordinates'])==1,f['id'])
        r=g['coordinates'][0]
        check(r[0]==r[-1] and len(r)>=4,f['id']+' closure')
        check(all(len(p)==2 and all(math.isfinite(v) for v in p) for p in r),f['id']+' coordinates')
        check(simple(r[:-1]) and area(r[:-1])>0,f['id']+' simple CCW polygon')
    return items

def main():
    scene=read('data/review-local.json')
    summary=read('checks/summary.json')
    check(scene['audit']==summary and summary['verifiedEntrances']==0,'no verified entrance')
    check(len(scene['region'])==41 and simple(scene['region']) and
          abs(abs(area(scene['region']))-119693.54526)<.001,'land polygon')
    controls=rows('checks/control.csv')
    stats=read('checks/transforms.json')
    check(stats==scene['stats'] and len(stats)==3 and len(controls)==123,'three sets of residuals')
    for s in stats:
        test=[r for r in controls if r['pmid']==s['pmid']]
        check(Counter(r['role'] for r in test)==dict(control=8,holdout=26,cluster_excluded=7),'roles')
        errors=[float(r['error_m']) for r in test if r['role']=='holdout']
        check(max(errors)<.1 and abs(max(errors)-s['holdMaxM'])<.000002,'holdout max')
        check(abs(math.sqrt(sum(x*x for x in errors)/26)-s['holdRmseM'])<.000002,'holdout RMS')
        check(set(int(r['vertex']) for r in test if r['role']=='control')=={2,5,9,16,23,26,33,38},'control IDs')
    cat=rows('data/catalog.csv')
    check(len(cat)==17 and [m['id'] for m in scene['meta']]==[r['id'] for r in cat],'catalog')
    check([int(r['plan_no']) for r in cat]==list(range(1,18)),'plan sequence')
    check(Counter(r['status'] for r in cat)==dict(single=10,group=3,unlocated=1,plan_only=3),'record states')
    check(all(r['verified_entrances']=='0' for r in cat),'entrance counter')
    check(cat[16]['path_indices']==cat[16]['school_index']=='' and scene['meta'][16]['area'] is None,'no location for 17')
    check(cat[2]['display_zh']=='学术楼五座' and cat[4]['display_zh']=='学术楼三座','school labels')
    fills=polygons('plan-shapes',24)
    draft=polygons('campus-draft',10)
    pilot=polygons('pilot',1)
    check([int(f['properties']['code']) for f in draft]==[2,3,4,5,6,7,8,9,10,13],'single candidates')
    check(pilot==draft[:1] and pilot[0]['id']=='dg-p1-02','pilot subset')
    assignments=[(int(i),r['id']) for r in cat for i in r['path_indices'].split()]
    check(len(assignments)==len(dict(assignments))==17 and len({k for _,k in assignments})==16,'assignments')
    mapping=dict(assignments)
    check(summary['unassigned']==[i for i in range(24) if i not in mapping],'unassigned')
    origin=summary['originEN_m']
    check(len(scene['fills'])==24,'local polygons')
    largest=0.
    for i,f in enumerate(fills):
        p=f['properties']
        check(p['sourceIndex']==i and p['planCandidate']==mapping.get(i),'source index and plan ID')
        ring=f['geometry']['coordinates'][0][:-1]
        r=scene['fills'][i]
        check(len(r)==len(ring) and simple(r) and area(r)>0,'local geometry '+str(i))
        check(abs(area(r)-p['areaM2'])<.25,'area '+str(i))
        for xy,pt in zip(r,ring):
            recovered=[v-z for v,z in zip(project(pt),origin)]
            largest=max(largest,math.dist(recovered,xy))
    check(largest<.002,'projection round trip')
    for f in draft:
        p=f['properties']
        check(p['kind']=='building' and p['heightM']>0 and not p['navigation'],f['id'])
        i=p['sourceIndex']
        check(mapping[i]==f['id'] and f['geometry']==fills[i]['geometry'],f['id']+' source geometry')
        check(all(inside(pt,scene['region']) for pt in scene['fills'][i]),f['id']+' outside boundary')
        check(not any(intersect(a,b,c,d) for a,b in sides(scene['fills'][i])
                      for c,d in sides(scene['region'])),f['id']+' crosses boundary')
    singles=[scene['fills'][f['properties']['sourceIndex']] for f in draft]
    for i,p in enumerate(singles):
        for q in singles[:i]:
            check(not inside(p[0],q) and not inside(q[0],p) and
                  not any(intersect(*a,*b) for a in sides(p) for b in sides(q)), 'single overlap')
    check(len(scene['road'])>0 and all(len(s) in (2,4) for s in scene['road']),'road strokes')
    check(len(scene['halls'])==4 and all(simple(r) and area(r)>0 for r in scene['halls']),'roof outlines')
    review=rows('data/entrance-template.csv')
    check(len(review)==len(summary['adminSymbolsLocalM'])==2,'review template')
    for i,a in enumerate(summary['adminSymbolsLocalM']):
        check(inside(a['tip'],scene['fills'][15])==a['insideFill']==bool(i),'symbol side')
        check(abs(math.dist(a['tip'],a['nearestEdgePoint'])-a['distanceM'])<.006,'plan-only distance')
        check(float(review[i]['plan_symbol_to_fill_m'])==a['distanceM'] and
              review[i]['building_id']=='dg-p1-02' and not review[i]['observed_date'],'blank fieldwork form')
    print('PASS | 41 boundary vertices, 3 plans, 8 fit + 26 holdout per plan, 17 records, 24 fills, 10 singles, 1 pilot.')
    print('PASS | max numerical discrepancy %.6f m, %d design road segments, 0 verified doors.'%(largest,len(scene['road'])))

if __name__=='__main__':
    main()
