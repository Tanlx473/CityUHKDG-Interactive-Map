"""Rebuild the CityUHKDG phase I working sample using Python 3.9+ only."""
from pathlib import Path
from statistics import mean
import cmath
import csv
import json
import math
from grid import lonlat

ROOT=Path(__file__).resolve().parent
CONTROL={2,5,9,16,23,26,33,38}
CLUSTERS={6,7,17,18,19,20,21}
HOLD=set(range(1,42))-CONTROL-CLUSTERS
LABELS={'245535':'2022-06','248288':'2022-11','283322':'2024-08'}
# 2024 fill paths are indexed in the order in which the PDF paints them.
# A single path can describe a complex. An additional 7 paths are unassigned.
FACES={1:[0,1],2:[15],3:[11],4:[9],5:[7],6:[6],7:[21],8:[5],9:[20],10:[3],
       11:[2],12:[8],13:[13],14:[16],15:[22],16:[23],17:[]}
SINGLE={2,3,4,5,6,7,8,9,10,13}
# Coordinates relative to this working origin are shown in the 3D inspection tool.
BASE=complex(38492920,2531980)

def read(name):
    with (ROOT/'source'/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def write(name,keys,rows):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(keys.split())
        w.writerows(rows)

def dump(path,data):
    (ROOT/path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def pairs(a):
    return zip(a,a[1:]+a[:1])

def area(p):
    # Translate before computing the determinant to avoid loss of significance.
    q=[a-p[0] for a in p]
    return sum((a.conjugate()*b).imag for a,b in pairs(q))/2

def clean(points):
    if points[0]!=points[-1]:
        raise ValueError('Expected closed ring')
    r=[]
    for p in points[:-1]:
        if not r or p!=r[-1]:
            r.append(p)
    if len(set(r))!=len(r) or abs(area(r))<1:
        raise ValueError('Unexpected ring')
    return r if area(r)>0 else r[::-1]

def nearest_on_segment(p,a,b):
    nearest = a+(b-a)*min(1,max(0,((p-a)/(b-a)).real))
    return nearest

def inside(p,ring):
    y=p.imag
    return sum(1 for a,b in pairs(ring) if (a.imag>y)!=(b.imag>y) and
               p.real < (b.real-a.real)*(y-a.imag)/(b.imag-a.imag)+a.real) % 2 == 1

def xy(p):
    return [round((p-BASE).real,3),round((p-BASE).imag,3)]

def lonlat_ring(points):
    r=list(map(lonlat,points))
    return [r+r[:1]]

def match(doc,path,targets):
    # The drawing begins with vertex 3. Near coincident survey points may be
    # merged by the PDF exporter. They are excluded from both fit and holdout.
    omitted={'245535':{7,18,21},'248288':{18,21},'283322':set()}[doc]
    seq=[i for i in [*range(3,42),1,2] if i not in omitted]
    if path[0]!=path[-1] or len(path)!=len(seq)+1:
        raise ValueError('Boundary order changed')
    p=dict(zip(seq,[complex(*a) for a in path[:-1]]))
    centre=sum(p[i] for i in sorted(CONTROL))/len(CONTROL)
    target=sum(targets[i] for i in sorted(CONTROL))/len(CONTROL)
    a=sum((p[i]-centre).conjugate()*(targets[i]-target) for i in sorted(CONTROL))
    a/=sum(abs(p[i]-centre)**2 for i in sorted(CONTROL))
    b=target-a*centre
    error={i:a*p[i]+b-targets[i] for i in p}
    if max(abs(error[i]) for i in HOLD)>.1:
        raise ValueError('Check source, vertex order and units')
    def rms(ids):return math.sqrt(mean(abs(error[i])**2 for i in ids))
    info={'date':LABELS[doc],'pmid':doc,'uniquePositions':len(set(p.values())),
          'a':a.real,'b':a.imag,'eastOffset':b.real,'northOffset':b.imag,
          'scaleM':abs(a),'angleDeg':math.degrees(cmath.phase(a)),
          'controlN':len(CONTROL),'controlRmseM':round(rms(CONTROL),6),
          'holdN':len(HOLD),'holdRmseM':round(rms(HOLD),6),
          'holdMaxM':round(max(abs(error[i]) for i in HOLD),6),
          'worstVertex':max(HOLD,key=lambda k:abs(error[k]))}
    detail=[]
    for i in sorted(targets):
        role='control' if i in CONTROL else 'holdout' if i in HOLD else 'cluster_excluded'
        raw=[int(p[i].real),int(p[i].imag)] if i in p and i not in CLUSTERS else ['','']
        de=[round(x,6) for x in (error[i].real,error[i].imag,abs(error[i]))] if i not in CLUSTERS else ['']*3
        detail.append([doc,i,role,*raw,*de])
    return (lambda v:a*complex(*v)+b),info,detail

def meta(note):
    return {'version':1,'source':note,'synthetic':False,'phase':1,'reviewedOn':'2026-12-18',
            'boundaryPmid':'243213','planPmid':'283322','campusKey':'https://www.cityu-dg.edu.cn/zh/campus-map.html',
            'reviewStatus':'draft_plan_only','navigation':False,'publicationCleared':False,
            'coordinates':'EPSG:4526 assumed. Inverse projection to lon/lat with zero datum shift for trial use. Unconfirmed.',
            'geometryBasis':'Building fill on plan, not surveyed ground-level walls.',
            'heightBasis':'Drawing H label in metres, not measured or eaves height.',
            'entranceStatus':'No ground-verified entrances. Symbols are separate.'}

def collection(features,source):
    return {'type':'FeatureCollection','metadata':meta(source),'features':features}

def feature(fid,p,props):
    return {'type':'Feature','id':fid,'properties':props,
            'geometry':{'type':'Polygon','coordinates':lonlat_ring(p)}}

def identity(n):
    return 'dg-p1-'+str(n).zfill(2)

def build():
    for folder in ('checks','data'):
        (ROOT/folder).mkdir(exist_ok=True)
    names = ['vectors.json', 'phase1-boundary-xy.csv', 'documents.csv', 'buildings.csv', 'campus-labels.csv']
    missing = [name for name in names if not (ROOT/'source'/name).is_file()]
    if missing:
        raise SystemExit('Missing local source inputs: ' + ', '.join(missing)
                         + '. Rendering from checked-in data only needs npm run build:m1.2.')
    v=json.loads((ROOT/'source/vectors.json').read_text(encoding='utf-8'))
    boundary = read('phase1-boundary-xy.csv')
    if [int(r['vertex']) for r in boundary] != list(range(1, 42)):
        raise ValueError('Expected boundary points 1–41 in source order')
    ctrl={int(r['vertex']):complex(float(r['Y_m']),float(r['X_m'])) for r in boundary}
    docs={r['pmid']:r for r in read('documents.csv')}
    links={k:r['pdf_url'] for k,r in docs.items()}
    proj={};stats=[];res=[]
    for doc in LABELS:
        proj[doc],info,rows=match(doc,v[doc]['boundary'],ctrl)
        stats.append(info)
        res+=rows
    dump('checks/transforms.json',stats)
    write('checks/control.csv','pmid vertex role u v east_error_m north_error_m error_m',res)
    nov,aug=proj['248288'],proj['283322']
    old=v['248288'];new=v['283322']
    mapped=[clean(list(map(aug,p))) for p in new['fills']]
    assignments={j:i for i,indices in FACES.items() for j in indices}
    shape_features=[];catalog=[];viewer=[];draft=[]
    for j,p in enumerate(mapped):
        n=assignments.get(j)
        shape_features.append(feature('fill-'+str(j).zfill(2),p,{
            'planCandidate':identity(n) if n else None,'sourceIndex':j,
            'role':'main_candidate' if n else 'unassigned','areaM2':round(area(p),2),
            'sourcePmid':'283322','status':'unverified_plan_fill'}))
    source=links['283322']
    dump('data/plan-shapes.geojson',collection(shape_features,source))
    labels=read('campus-labels.csv')
    for row in read('buildings.csv'):
        n=int(row['plan_no'])
        school=[r for r in labels if r['plan_no_candidate']==str(n)]
        name=row['campus_name_candidate'] or row['plan_name']
        en=' / '.join(r['name_en'] for r in school)
        if n==12:
            name='学生宿舍二至四座'
            en='Student Residence Halls 2–4'
        floors=row['floors_label_2022']
        h=float(row['h_2024_m'])
        code=f'{n:02d}'
        aliases=list(dict.fromkeys([str(n)+'栋', code+'栋', '规划'+str(n)+'栋',row['plan_name']]+
                      [r['name_zh'] for r in school]+[r['name_en'] for r in school]+
                      {2:['行政楼','Administration Building'],7:['生活服务中心'],13:['食堂','体育馆']}.get(n,[])))
        state=('single' if n in SINGLE else 'group' if n in [1,11,12] else
               'unlocated' if n==17 else 'plan_only')
        notes={1:'两个填色面包含不同层数和悬挑，约 48.90 米只标在高区。分段体量供观察。',
               2:'东侧和南侧各有一处出入口图示。两处均未核实门牌、开放时间或通行条件。',
               3:'校图 03 标为学术楼五座。搜索“学术楼三座”会定位到规划 05。',
               4:'主楼与东侧相邻填色分开。庭院、架空层及门口高差需现场核对。',
               5:'校图 05 是学术楼三座。主楼外的通道没有并入轮廓。',
               6:'仅选取主体填色面。与相邻楼栋相连的部分需核对归属。',
               7:'两版高度标注分别为 9.70 米与 9.22 米。当前采用 2024 年值。',
               8:'校图 08 对应学术楼一座。历史规划用途仅用于辅助检索。',
               9:'圆形建筑按原图折线取点。规划名为师生活动中心。',
               10:'规划用途与现用名称不同。与宿舍一座相邻的部分需要单独核实。',
               11:'连续填色覆盖 7 层与 8 层两段。宿舍一座所在的 8 层区按屋顶线示意，邻段归属待核。',
               12:'同一图例号对应三座。43.27 米只标在北段，另两段均为 10 层。各座顺序待核。',
               13:'校方图例为综合楼。填色面跨越局部凹口，其面积不能当作占地。',
               17:'仅录入规划属性。未分离出可信的独立轮廓。校图 17 指慢跑道。'}
        note=notes.get(n,'校方导览图未单独列出。名称与用途来自规划标注。')
        item={'id':identity(n),'code':code,'nameZh':name,'nameEn':en,'aliases':aliases,
              'planName':row['plan_name'],'heightM':h,'h22':float(row['h_2022_m']),
              'floors':floors,'state':state,'note':note,'paths':FACES[n],
              'schoolIndex':school[0]['map_index'] if school else '',
              'area':round(sum(area(mapped[j]) for j in FACES[n]),1) if n!=17 else None,
              'cert':row['certificate_url'],'certRead':row['cert_read']=='已读'}
        viewer.append(item)
        catalog.append([identity(n),n,row['plan_name'],item['schoolIndex'],name,en,
                        floors,row['h_2022_m'],row['h_2024_m'],state,
                        ' '.join(map(str,FACES[n])),item['area'],0,note,source,row['certificate_url']])
        if n in SINGLE:
            props={key:item[key] for key in ['code','nameZh','nameEn','aliases','planName','heightM','schoolIndex']}
            props.update(kind='building',sourcePmid='283322',sourceIndex=FACES[n][0],
                         designFloors2022=floors,geometryBasis='plan_fill',heightBasis='design_label_2024',
                         status='needs_field_check',navigation=False)
            draft.append(feature(identity(n),mapped[FACES[n][0]],props))
    write('data/catalog.csv','id plan_no plan_name school_index display_zh display_en design_floors_2022 h_2022_m h_2024_m status path_indices fill_area_m2 verified_entrances note plan_url certificate_url',catalog)
    dump('data/campus-draft.geojson',collection(draft,source))
    dump('data/pilot.geojson',collection([p for p in draft if p['id']==identity(2)],source))
    # All distances below compare plan features only.
    admin=mapped[15]
    roofs={doc:clean(list(map(proj[doc],v[doc]['admin']))) for doc in ['245535','248288']}
    def compare(A,B):
        return [min(abs(p-q) for q in B) for p in A]
    arrow_data=[]
    for key,direction,arrow in zip(['E','S'],['东侧','南侧'],new['adminSymbols']):
        tip=aug(arrow[-2])
        nearest=min((nearest_on_segment(tip,a,b) for a,b in pairs(admin)),key=lambda q:abs(q-tip))
        gap=abs(tip-nearest)
        arrow_data.append({'key':key,'side':direction,'tip':xy(tip),'distanceM':round(gap,2),
                           'nearestEdgePoint':xy(nearest),'insideFill':inside(tip,admin),
                           'symbol':[xy(aug(arrow[j])) for j in (0,3,4)]})
    write('data/entrance-template.csv','id building_id plan_side plan_symbol_to_fill_m tip_vs_fill status observed_date door_sign public_access hours step_free approach landmark source notes',
          [[a['key'],identity(2),a['side'],a['distanceM'],'面内' if a['insideFill'] else '面外','需现场核查',*(['']*9)] for a in arrow_data])
    audit={'originEN_m':xy_abs(BASE),'landAreaM2':round(abs(area(list(ctrl.values()))),5),
           'planFills':len(mapped),'unassigned':[i for i in range(len(mapped)) if i not in assignments],
           'adminFillAreaM2':round(area(admin),2),'adminRoofAreaM2':{k:round(area(p),2) for k,p in roofs.items()},
           'adminRoofDiffM':round(max(compare(*roofs.values())),3),
           'adminFillToNovCornersM':[round(x,3) for x in compare(admin,roofs['248288'])],
           'adminSymbolsLocalM':arrow_data,'verifiedEntrances':0}
    dump('checks/summary.json',audit)
    vis={'region':[xy(p) for p in ctrl.values()],'stats':stats,'meta':viewer,'links':links,
         'fills':[[xy(x) for x in p] for p in mapped],
         'roofs':{k:[xy(x) for x in r] for k,r in roofs.items()},'audit':audit,
         'school':labels[0]['source'],
         'halls':[[xy(x) for x in clean(list(map(nov,p)))] for p in [old['hall11Roof'],*old['dormRoofs']]],
         'road':[[xy(nov(p)) for p in seg] for seg in old['road']]}
    dump('data/review-local.json',vis)
    # Only data consumed by the interactive view crosses into the display files.
    # The full audit, registration parameters and document links stay local.
    display_fields = ('id','code','nameZh','nameEn','aliases','planName','heightM',
                      'floors','state','note','paths','schoolIndex','area')
    display_meta = [{k:m[k] for k in display_fields} for m in viewer]
    display_symbols = [{k:s[k] for k in ('key','side','tip','distanceM','nearestEdgePoint','symbol')}
                       for s in arrow_data]
    dump('data/building-outlines.json', {'fills':vis['fills'],'halls':vis['halls'],
                                         'adminRoof':vis['roofs']['248288']})
    dump('data/scene.json', {'meta':display_meta, 'region':vis['region'], 'road':vis['road'],
                            'unassigned':audit['unassigned'], 'markers':display_symbols})
    print('Generated 17 catalog entries,',len(mapped),'plan fills,',len(draft),'single candidates, 0 verified doors.')

def xy_abs(p):
    return [p.real,p.imag]

if __name__=='__main__':
    build()
