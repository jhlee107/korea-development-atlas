import re, json, sys, collections, hashlib
from pathlib import Path
from urllib.parse import urlparse, parse_qs
src=Path(sys.argv[1]); prev=json.loads((src/'atlas-v1.json').read_text())
base=prev['projects']; results={r['id']:r for r in base}
LH='https://www.lh.or.kr/menu.es?mid=a10403010300'
LHU='https://www.lh.or.kr/board.es?act=view&bid=0007&list_no=654764&mid=a10103040000&nPage=1'
IH='https://www.ih.co.kr/main/business/development.jsp'
IHC='https://www.ih.co.kr/main/business/comp.jsp'
INC='https://www.incheon.go.kr/build/BU040201'
GH='https://buy.gh.or.kr/land/svc/guide/sale_schedule.jsp'
GGC='https://kms.ggc.go.kr/cms/mntsViewer.do?mntsId=15638'
GG='경기도'
F='경제자유구역'
U='도시개발'
P='공공주택·택지'
I='산업단지'
FEZ='https://www.fez.go.kr/portal/introduction.do'
FEZP='https://www.fez.go.kr/portal/projects.do'
FEZL='경제자유구역의 지정 및 운영에 관한 특별법'
IFEZ='https://www.ifez.go.kr/investment/content/view.do?sn=35'
GB='https://ggfez.gg.go.kr/ggfez/contents/contents.do?ciIdx=2&menuId=29'
IC='인천광역시'
inst={'LH':'한국토지주택공사(LH)','iH':'인천도시공사(iH)','GH':'경기주택도시공사(GH)'}
match={'인천검단':'geomdan','인천계양':'gyeyang','남양주왕숙1':'wangsuk','하남교산':'gyosan','고양창릉':'changneung','부천대장':'daejang','부천종합운동장':'urban-6ec22aee6b','충주안림':'urban-841ca386c0','춘천다원':'urban-f3ae692b83','광주효천1':'urban-2f253180e0'}
refs={'고양덕은':('고양시',37.581,126.870),'남양주양정':('남양주시',37.609,127.214),'인천루원시티':('서구',37.524,126.673),'부천종합운동장':('부천시',37.505,126.797),'시흥거모':('시흥시',37.348,126.785),'시흥은계':('시흥시',37.449,126.802),'시흥장현':('시흥시',37.380,126.804),'시흥하중':('시흥시',37.398,126.803),'시흥정왕':('시흥시',37.351,126.740),'화성동탄1':('화성시',37.203,127.076),'화성동탄2':('화성시',37.190,127.112),'평택고덕':('평택시',37.038,127.045),'파주운정3':('파주시',37.731,126.736),'위례':('성남시,하남시,송파구',37.471,127.141),'남양주왕숙2':('남양주시',37.615,127.189),'광명시흥':('광명시,시흥시',37.443,126.857),'대구테크노폴리스':('달성군',35.689,128.465),'부산명지':('강서구',35.096,128.910),'인천청라':('서구',37.531,126.636),'부산대저':('강서구',35.206,128.950),'제주화북2':('제주시',33.51,126.577),'제주김녕':('제주시',33.552,126.750),'대전연축':('대덕구',36.397,127.425),'경산대임':('경산시',35.830,128.740),'광주효천1':('남구',35.102,126.881),'양주옥정':('양주시',37.829,127.090),'양주회천':('양주시',37.837,127.059),'화성병점':('화성시',37.207,127.028),'아산탕정2':('아산시',36.822,127.048)}
prov={'경기':'경기도','서울':'서울특별시','서울시':'서울특별시','인천':'인천광역시','부산':'부산광역시','대구':'대구광역시','대전':'대전광역시','광주':'광주광역시','울산':'울산광역시','경북':'경상북도','경남':'경상남도','강원':'강원특별자치도','강원도':'강원특별자치도','전북':'전북특별자치도','전라북도':'전북특별자치도','전남':'전라남도','충남':'충청남도','충북':'충청북도','제주':'제주특별자치도','세종':'세종특별자치시'}
lhkeys={}
def n(v):
 try:return int(v.replace(',','').strip())
 except ValueError:return None
def normalize_city(address):
 token=address.split()[0]
 p=prov.get(token,token if token.endswith(('도','광역시','특별시','특별자치시')) and not token.startswith(('천안','김해')) else None)
 if p is None:
  p=next((value for hint,value in [('제주','제주특별자치도'),('전주','전북특별자치도'),('천안','충청남도'),('아산','충청남도'),('의왕',GG),('화성',GG),('과천',GG),('남양주',GG),('평택',GG),('고양',GG),('김포',GG),('양주',GG),('부천',GG),('성남',GG),('하남',GG),('서울','서울특별시'),('인천',IC),('대구','대구광역시'),('대전','대전광역시'),('부산','부산광역시'),('울산','울산광역시')] if address.startswith(hint)),None)
 cities=re.findall(r'(?:^|\s)([가-힣]{2,8}(?:시|군|구))(?=\s|,|·|$)',address)
 cities=[c for c in cities if c!=token or p!=token]
 if p and p!=token and token in prov: cities=[c for c in cities if c!=token]
 if p and not p.endswith(('광역시','특별시')) and any(x.endswith(('시','군')) for x in cities):cities=[x for x in cities if x.endswith(('시','군'))]
 return p or '',list(dict.fromkeys(cities))
def merge(rid,data,orgs=(),sources=()):
 r=results.setdefault(rid,{'id':rid}); r.update({k:v for k,v in data.items() if v is not None})
 r['agencies']=list(dict.fromkeys(r.get('agencies',[])+list(orgs)))
 r['sources']=[list(t) for t in dict.fromkeys(tuple(x) for x in r.get('sources',[])+[list(x) for x in sources])]
 return r
names={'남양주왕숙1':'남양주 왕숙 공공주택지구','남양주왕숙2':'남양주 왕숙2 공공주택지구','인천루원시티':'인천 루원시티 도시개발사업','인천청라':'청라국제도시','부산명지':'명지국제신도시','대구테크노폴리스':'대구 테크노폴리스지구'}
parsed={}
for m in re.finditer(r'^[ \t]*([^\n:{]+?)\s*:\s*\[(.*?)\]',(src/'lhmap.js').read_text(encoding='utf-8-sig'),re.M):
 a=re.findall(r'["\']([^"\']*)["\']',m[2])
 if len(a)<8:continue
 typ,key,area,homes,addr,location,landuse,link=a[:8]
 if typ not in ('공공주택','도시개발','택지개발','경제자유'):continue
 code=parse_qs(urlparse(link).query).get('bzdtCd',[None])[0]
 if not addr:continue
 if not code or not code.isdigit():code='ref-'+hashlib.sha1(key.encode()).hexdigest()[:10]
 parsed[key]=(typ,area,homes,addr,code)
for key,(typ,area,homes,addr,code) in parsed.items():
 rid=match.get(key,'lh-'+code); lhkeys[key]=rid
 p,c=normalize_city(addr); ref=refs.get(key)
 r=results.get(rid,{})
 pop=r.get('people') if key not in ('하남교산','인천계양','고양창릉','부천대장') else None
 if key in ('하남교산','인천계양','고양창릉','부천대장') and any('2022 지속가능' in s[0] for s in r.get('sources',[])):
  r.pop('people',None);r['sources']=[s for s in r.get('sources',[]) if '2022 지속가능' not in s[0]]
 cat={'공공주택':P,'택지개발':P,'도시개발':U,'경제자유':F}[typ]
 area_val=n(area); home_val=n(homes)
 note=('면적·수용세대는 LH 신도시조성 현황 기준. 단독·공동 시행자와 현재 인허가 단계는 별도 확인이 필요할 수 있습니다.')
 if ref and not r.get('point'):note+=' 지도 점은 지구 일원의 참고 위치입니다.'
 scheme={'공공주택':'공공주택 특별법','택지개발':'택지개발촉진법','도시개발':'도시개발법','경제자유':FEZL}[typ]
 merge(rid,dict(name=names.get(key,r.get('name') or key+{'도시개발':' 도시개발사업','택지개발':' 택지개발사업','공공주택':' 공공주택지구','경제자유':''}[typ]),category=cat,province=r.get('province') or p,cities=r.get('cities') or (ref[0].split(',') if ref else c),address=addr,area=(area_val*1000 if area_val else None) if not r.get('area') or key in match and rid in ('wangsuk','gyosan','gyeyang','changneung','daejang','geomdan') else None,homes=home_val if home_val else None,people=pop,point=r.get('point') or (list(ref[1:]) if ref else None),law=r.get('law') or scheme,lawEstimated=r.get('lawEstimated',not bool(r.get('law'))),note=note,lhKey=key),['LH'],[['LH 신도시조성 사업현황',LH]]+([['LH 사업지구 지도','https://bizmap.lh.or.kr/lhmap.do?bzdtCd='+code+'&go=true']] if code.isdigit() else []))
# LH 2026-08 report covers 15 urban projects. Preserve both source snapshots on differences.
from xml.etree import ElementTree as ET
from zipfile import ZipFile
report=ET.fromstring(ZipFile(src/'lh-urban.hwpx').read('Contents/section0.xml'))
def tag(x):return x.tag.rsplit('}',1)[-1]
cells=lambda e:[''.join(x.text or '' for x in c.iter() if tag(x)=='t').strip() for c in e if tag(c)=='tc']
def ym(t):
 a=re.search(r'(\d{2})\.(\d{2})',t)
 return ('20'+a[1]+'-'+a[2]) if a else None
reported=0
key_alias={'부천운동장':'부천종합운동장','루원시티':'인천루원시티'}
reports_missing={'남원구암':('전북특별자치도','남원시'), '광주효천1':('광주광역시','남구')}
for row in (cells(e) for e in report.iter() if tag(e)=='tr'):
 if len(row) not in (9,10):continue
 if len(row)==10:zone,key,*f=row
 else:key,*f=row
 if len(f)!=8 or not n(f[0]) or not ym(f[2]):continue
 key=key_alias.get(key,key); rd=lhkeys.get(key);p,c=reports_missing.get(key,('', ''))
 if not rd:
  rd=match.get(key) or 'lh-report-'+str(reported)
  if not rd in results and not p:continue
  lhkeys[key]=rd
 reported+=1; old=results.get(rd,{}); when=ym(f[2]); end=ym(f[7]); point=old.get('point') or (list(refs[key][1:]) if key in refs else None)
 label='LH 2026.8 추진현황: 면적 '+f[0]+'천㎡'+(' · 수용세대 '+f[1]+'호' if n(f[1]) else '')+' · 준공 '+end+'(계획).'
 methods={'칠곡북삼':'환지'}
 merge(rd,dict(name=old.get('name') or key+' 도시개발사업',category=U,province=old.get('province') or p,cities=old.get('cities') or [c],point=point,area=old.get('area') or n(f[0])*1000,homes=old.get('homes') or n(f[1]),year=int(when[:4]),timeline='구역 지정 '+when+' · 준공 계획 '+end,status='공사 중 (LH 2026.8)' if reported<=11 else '보상 중 (LH 2026.8)',method=methods.get(key),note=(old.get('note','')+' '+label).strip(),lhKey=key,law='도시개발법',lawEstimated=False),['LH'],[['LH 도시개발사업 추진현황 (2026.8)',LHU]])
assert reported==15, reported
def ref(org,url):return (org,url)
def add(rid,name,category,region,city,xy,orgs,sources,**extra):
 old=results.get(rid,{})
 data=dict(name=name or old.get('name'),category=category,province=region,cities=city.split(',') if isinstance(city,str) else city,point=old.get('point') or xy,**extra)
 return merge(rid,data,orgs,sources)
def lh_patch(key,**k):
 if key in lhkeys:return merge(lhkeys[key],k.pop('fields',{}),k.pop('agencies',[]),k.pop('sources',[]))
 return None
# Agency/municipal cross-checks. A compendium entry establishes participation, not sole execution.
icK='https://www.incheon.go.kr/IC010205/view?curPage=1034&repSeq=DOM_0000000006161355'
icV='https://www.incheon.go.kr/IC010205/view?repSeq=DOM_0000000003658629'
icG='https://www.incheon.go.kr/IC010205/view?curPage=846&repSeq=DOM_0000000008256072'
ghBoard='https://buy.gh.or.kr/land/svc/announce/land_announce_list.jsp'
goy='https://newportal.goyang.go.kr/resources/mayor/pdf/city-02.pdf#page=1'
yg='https://www.yongin.go.kr/home/www/www09/www09_02/www09_02_02/www09_02_02_19.jsp'
merge('gyeyang',dict(owner='한국토지주택공사(LH)·인천도시공사(iH)',delivery='공공 공동시행',year=2019,notice='국토교통부 고시 제2019-562호',verified='공공주택지구 유형·지정연도'),['iH'],[ref('iH 계양 사업개요','https://www.ih.co.kr/main/land/landDetail.do?land_seq=5&pgno=1&viewType=gallery'),ref('인천시 계양 착공 보도',icK)])
merge('geomdan',dict(verified='택지개발 유형·수용세대'),['iH'],[ref('iH 검단 사업개요','https://www.ih.co.kr/main/land/landDetail.do?land_seq=4'),ref('인천시 도시개발 안내',INC)])
if '인천루원시티' in lhkeys:
 merge(lhkeys['인천루원시티'],dict(owner='인천광역시·한국토지주택공사(LH)',delivery='공공 공동시행',verified='시행자·도시개발 구역'),['인천광역시'],[ref('인천시 사업현황',INC)])
for id,name,cat,city,xy,yr,area,seq,local in [
 ('ih-geomam','인천 검암역세권 공공주택지구(검암 플라시아)',P,'서해구',[37.572,126.673],2019,811000,'land_seq=8',icV),
 ('ih-guwol2','인천 구월2 공공주택지구',P,'남동구',[37.437,126.732],2023,None,'land_seq=124',icG),
 ('ih-guwol1','인천구월 보금자리주택지구(아시아드선수촌)',P,'남동구',[37.446,126.719],2010,841000,'isComp=y&land_seq=97',None),
 ('ih-dohwa','인천 도화구역 도시개발사업',U,'미추홀구',[37.471,126.661],2006,None,'isComp=y&land_seq=99',None),
 ('ih-tour','송도관광단지 조성사업',U,'연수구',[37.421,126.657],2008,1093343,None,None),
 ('ih-rnd','인천 강소연구특구단지 개발사업',U,'서구',None,2022,770000,None,None)]:
 srcs=[ref('iH 사업개요' if seq else 'iH 사업 목록','https://www.ih.co.kr/main/land/landDetail.do?'+seq if seq else (IHC if id=='ih-tour' else IH))]
 if local:srcs.append(ref('인천시 공개자료',local))
 add(id,name,cat,IC,city,xy,['iH'],srcs,owner=inst['iH'] if id in ('ih-geomam','ih-guwol2','ih-guwol1','ih-dohwa') else None,ownerType='지방공기업' if id in ('ih-geomam','ih-guwol2','ih-guwol1','ih-dohwa') else None,year=yr,area=area,law=('보금자리주택건설 등에 관한 특별법' if id=='ih-guwol1' else '공공주택 특별법') if cat==P else '도시개발법' if id=='ih-dohwa' else None,lawEstimated=False,status='준공 (iH 공개자료)' if id in ('ih-guwol1','ih-dohwa','ih-tour') else None,note='공사 사업개요 또는 총괄현황 기준. 지도 점은 지구 일원의 참고 위치입니다.' if xy else '공사 총괄현황에 수록. 지구계와 정확한 위치는 미연결.',verified='공공지구 유형·지정 연도' if local else None)
merge('ih-guwol2',dict(notice='국토교통부 고시 제2023-603호'),[])
for id,name,city,xy,srcurl,other,extra in [
 ('gh-platform','경기용인 플랫폼시티 도시개발사업','용인시',[37.294,127.102],GGC,yg,dict(area=2740000,owner='경기도·용인시·경기주택도시공사(GH)·용인도시공사',delivery='공공 공동시행',verified='사업시행자·개발 유형')),
 ('gh-goymedia','경기고양 방송영상밸리 도시개발사업','고양시',[37.650,126.757],'https://buy.gh.or.kr/land/svc/announce/land_announce_view.jsp?MenuId=SVC_ANN&annSeq=1341',goy,dict(verified='사업명·개발 유형')),
 ('gh-ilsan','고양 일산테크노밸리 도시개발사업','고양시',[37.659,126.728],'https://www.gh.or.kr/gh/reward-announcement.do?articleNo=53288&attachNo=59084&mode=download',GGC,dict(verified='사업명·개발 유형')),
 ('gh-gwangju-station','경기 광주역세권 도시개발사업','광주시',[37.398,127.254],ghBoard,'https://kms.ggc.go.kr/cms/mntsViewer.do?mntsId=15052',dict(status='준공 (2025.2 도의회 보고)',verified='사업명·준공 보고')),
 ('urban-ee73c45a51','안양 인덕원 주변 도시개발사업','안양시',[37.400,126.978],'https://www.auc.or.kr/base/contents/view?contentsNo=340&menuLevel=3&menuNo=115','https://anyang.go.kr/main/contents.do?key=5450',dict(owner='안양시·경기주택도시공사(GH)·안양도시공사',method='수용 또는 사용',delivery='공공 공동시행',verified='사업시행자·개발방식')),
 ('urban-dfed9369a1','안양 관양고 주변 도시개발사업','안양시',[37.408,126.970],ghBoard,GGC,dict(verified='사업명·개발 유형'))]:
 add(id,name,U,GG,city,xy,['GH'],[ref('GH 관련 공식 사업자료',srcurl),ref('지자체·지방의회 자료',other)],law='도시개발법',lawEstimated=False,**extra)
nam='https://kms.ggc.go.kr/cms/mntsViewer.do?mntsId=15314&spkrId=10060'
for id,name,xy,status in [('gh-dasan-jg','남양주 다산신도시 진건지구',[37.626,127.154],'최종 준공 (2026.7 도의회 보고)'),('gh-dasan-jm','남양주 다산신도시 지금지구',[37.600,127.165],'단계별 준공 추진 (2026.7 도의회 보고)')]:
 add(id,name,P,GG,'남양주시',xy,['GH'],[ref('GH 다산 진건·지금 공급공고','https://buy.gh.or.kr/land/svc/announce/land_announce_view.jsp?MenuId=SVC_ANN&annSeq=1299'),ref('경기도의회 GH 보고',GGC),ref('경기도의회 사업현황',nam)],owner=inst['GH'],ownerType='지방공기업',status=status,verified='두 지구의 사업명과 진행 현황')
for key in ['남양주왕숙1','남양주왕숙2','하남교산','고양창릉','과천과천','안산장상','광명시흥','의왕군포안산','화성봉담3','화성진안','화성동탄2','성남금토']:
 if key in lhkeys:merge(lhkeys[key],{},['GH'],[ref('경기도의회 GH 참여 사업 보고',GGC)])
for id,name,city,xy in [('gh-eunnam','양주 은남 일반산업단지','양주시',[37.831,126.975]),('gh-yeoncheon','연천 BIX(은통일반산업단지)','연천군',[38.118,127.08]),('gh-wollong','파주 월롱첨단산업단지','파주시',[37.797,126.766]),('gh-yangchon','김포 양촌일반산업단지','김포시',[37.608,126.611])]:
 add(id,name,I,GG,city,xy,['GH'],[ref('GH 토지공급 공고·계획',GH if id not in ('gh-wollong','gh-yangchon') else ghBoard)],law='산업입지 및 개발에 관한 법률',lawEstimated=True)
# Economic zones are umbrella records, not part of project counts or area totals.
zone_names=['인천경제자유구역','부산·진해경제자유구역','광양만권경제자유구역','경기경제자유구역','대구·경북경제자유구역','충북경제자유구역','강원경제자유구역','광주 경제자유구역','울산경제자유구역']
zones={str(i):name for i,name in enumerate(zone_names)}
UFEZ='https://www.ulsan.go.kr/s/ufez/contents.ulsan?mId=001002001001000000'
CFEZ='https://www.chungbuk.go.kr/eco/contents.do?key=2394'
BFEZ='https://www.busan.go.kr/depart/ecnmahfreezone'
JFEZ='https://www.gjfez.go.kr/contentsView.do?pageId=www13'
for zid,region,city,xy,link in [
 (0,IC,'연수구,영종구,서구',[37.454,126.594],IFEZ),(1,'부산광역시','강서구,창원시',[35.104,128.835],BFEZ),
 (2,'전라남도','광양시,순천시,여수시,하동군',[34.926,127.658],'https://www.gfez.go.kr/'),
 (3,GG,'평택시,시흥시,안산시',[37.024,126.850],GB),(4,'대구광역시','달성군,수성구,동구,영천시,포항시,경산시',[35.861,128.680],'https://www.dgfez.go.kr/'),
 (5,'충청북도','청주시',[36.639,127.370],CFEZ),(6,'강원특별자치도','동해시,강릉시',[37.555,129.081],'https://www.gsfez.go.kr/'),
 (7,'광주광역시','남구,북구,광산구',[35.148,126.856],JFEZ),(8,'울산광역시','울주군,남구,북구',[35.550,129.285],UFEZ)]:
 add('fez-'+str(zid),zones[str(zid)],F,region,city,None,[],[ref('산업통상부 경제자유구역기획단',FEZ),ref('관할 지자체·경제자유구역청',link)],law=FEZL,scope='권역 개요',zone=zones[str(zid)],note='전국 지정 권역 분류용 기록. 개별 개발사업과 합산하지 않습니다.',regions={1:['부산광역시','경상남도'],2:['전라남도','경상남도'],4:['대구광역시','경상북도']}.get(zid))
def fez(id,name,z,region,city,xy,area,link,**extra):
 r=results.get(id,{})
 return add(id,name,F,region,city,xy,extra.pop('orgs',[]),[ref('권역 개발계획 또는 관할 지자체',link),ref('산업통상부 경제자유구역기획단',FEZP)],area=area,law=FEZL,lawEstimated=False,zone=zones[str(z)],scope='개별 개발지구',note=extra.pop('note','지도 점은 개발지구 일원의 참고 위치입니다.'),**extra)
fez('ifez-songdo','송도국제도시',0,IC,'연수구',[37.385,126.645],53360000,IFEZ,year=2003,verified='인천경제자유구역청 개발권역·면적',note='송도 전체 개발권역. 공구·사업별 시행자는 인천경제자유구역청의 세부 계획 참조.')
fez('ifez-yeong','영종국제도시',0,IC,'영종구',[37.492,126.506],51260000,'https://www.ifez.go.kr/investment/region/prcl/yeongjong.do',scopeNote='영종국제도시 전체',year=2003)
fez('ifez-skycity','영종 하늘도시 개발사업',0,IC,'영종구',[37.492,126.556],19300000,'https://www.ifez.go.kr/investment/region/plan/yeongjong.do?plan_se=B02001',orgs=['LH','iH'],owner='한국토지주택공사(LH) 70%·인천도시공사(iH) 30%',people=133629,homes=53553,method='수용+환지(혼용)',delivery='공공 공동시행',year=2003,parent='ifez-yeong',verified='iH 사업목록과 IFEZ 계획의 사업명·면적')
merge('ifez-skycity',{},[],[ref('iH 도시개발사업 목록',IH)])
if '인천청라' in lhkeys:fez(lhkeys['인천청라'],'청라국제도시',0,IC,'서구',[37.531,126.636],None,IFEZ,orgs=['LH'],year=2003)
if '부산명지' in lhkeys:fez(lhkeys['부산명지'],'명지국제신도시',1,'부산광역시','강서구',[35.096,128.910],None,BFEZ,orgs=['LH'],note='면적·세대수는 LH 명지 사업지구 기준이며, 부산시의 상위 명지지역과 범위가 다를 수 있습니다.',verified='명지지구의 부산·진해 경제자유구역 소속')
for id,name,xy in [('bj-hwajeon','화전지구',[35.104,128.865]),('bj-mium','미음지구',[35.146,128.847]),('bj-songho','신호지구',[35.083,128.878]),('bj-nok','부산신항 북컨테이너 배후단지',[35.094,128.807])]:
 fez(id,name,1,'부산광역시','강서구',xy,None,BFEZ)
for id,name,city,xy,area in [('gf-gwangyang','광양지구','광양시',[34.930,127.688],None),('gf-yulchon','율촌지구','여수시,순천시,광양시',[34.872,127.596],None),('gf-sindeok','신덕지구','순천시,광양시',[34.930,127.577],7830000),('gf-hadong','하동지구','하동군',[34.976,127.803],9700000)]:
 fez(id,name,2,'경상남도' if id=='gf-hadong' else '전라남도',city,xy,area,'https://www.gfez.go.kr/')
fez('gg-poseung','평택 포승(BIX)지구',3,GG,'평택시',[36.980,126.850],2046000,'https://ggfez.gg.go.kr/contents/contents.do?ciIdx=3&menuId=33',orgs=['GH'],owner='경기주택도시공사(GH) 80%·평택도시공사 20%',year=2008,delivery='공공 공동시행')
fez('gg-hyeondeok','평택 현덕지구',3,GG,'평택시',[36.943,126.892],2316000,'https://ggfez.gg.go.kr/contents/contents.do?ciIdx=5&menuId=37',status='대체 시행자 지정 추진 (개발계획 페이지 기준)')
fez('gg-baegot-fez','시흥 배곧 경제자유구역 개발지구',3,GG,'시흥시',[37.366,126.723],880000,'https://ggfez.gg.go.kr/contents/contents.do?ciIdx=7&menuId=41',year=2020,parent='baegot',verified='개발 범위·계획인구 기준',note='배곧신도시 도시개발 전체와 다른 0.88㎢ 구역입니다. 경기경제자유구역청에 따르면 별도 계획인구가 없어 전체 배곧 인구를 전재하지 않았습니다.')
fez('gg-ansan','안산사이언스밸리지구',3,GG,'안산시',[37.295,126.835],1660000,GB,owner='안산시·학교법인 한양학원(한양대학교)',timeline='2026 ~ 2032년 (경기경제자유구역청)',year=2026)
if '대구테크노폴리스' in lhkeys:fez(lhkeys['대구테크노폴리스'],'대구 테크노폴리스지구',4,'대구광역시','달성군',[35.689,128.465],None,'https://www.dgfez.go.kr/',orgs=['LH'])
for id,name,r,c,xy,a in [('dg-suseong','대구 수성의료지구','대구광역시','수성구',[35.841,128.696],None),('dg-sinseo','대구 신서첨단의료지구','대구광역시','동구',[35.878,128.736],None),('dg-yeongcheon','영천 하이테크파크지구','경상북도','영천시',[36.015,128.926],1220000)]:
 fez(id,name,4,r,c,xy,a,'https://www.dgfez.go.kr/')
for id,name,xy,area,owner in [('cb-biomed','오송 바이오메디컬지구',[36.635,127.328],None,None),('cb-biopolis','오송 바이오폴리스지구',[36.639,127.316],None,'한국산업단지공단 65%·충북개발공사 35%'),('cb-air1','청주 에어로폴리스 1지구',[36.731,127.498],133684,'충청북도'),('cb-air2','청주 에어로폴리스 2지구',[36.740,127.515],None,None),('cb-air3','청주 에어로폴리스 3지구',[36.771,127.552],None,'충청북도 60%·청주시 20%·충북개발공사 20%')]:
 fez(id,name,5,'충청북도','청주시',xy,area,CFEZ,owner=owner)
for id,name,city,xy,area in [('gw-bukpyeong','북평 국제복합산업지구','동해시',[37.484,129.128],147000),('gw-okkye','옥계 첨단소재 융복합산업지구','강릉시',[37.608,129.066],None),('gw-mangsang','망상지구','동해시',[37.596,129.083],None)]:
 fez(id,name,6,'강원특별자치도',city,xy,area,'https://www.gsfez.go.kr/')
for id,name,city,xy,area in [('gj-car','미래형자동차산업지구','광산구',[35.136,126.735],1845000),('gj-energy1','스마트에너지산업지구 I','남구',[35.060,126.823],918000),('gj-energy2','스마트에너지산업지구 II','남구',[35.076,126.822],486000),('gj-ai','AI융복합지구','북구',[35.248,126.867],1111000)]:
 fez(id,name,7,'광주광역시',city,xy,area,JFEZ)
for id,name,city,xy in [('uf-h2','수소산업거점지구','울주군',[35.558,129.127]),('uf-rd','울산 R&D 비즈니스밸리','울주군',[35.556,129.141]),('uf-elec','울산 일렉드로겐오토밸리','북구',[35.637,129.351])]:
 fez(id,name,8,'울산광역시',city,None,None,UFEZ,note='세부 지구계와 지도 좌표를 확인하지 않아 목록에만 수록합니다.')
NAT='국가산업단지'
INDLAW='산업입지 및 개발에 관한 법률'
HIST='역사 개발사업'
BACK='배후 주거지'
INNO='혁신도시·자족형 신도시'
ARC='https://theme.archives.go.kr/next/industry/chronology.do'
ARCI='https://theme.archives.go.kr/next/industry/special1970.do'
ATCH='https://theme.archives.go.kr/next/industry/delegate1970D.do'
UL='https://www.ulsan.go.kr/s/ind/cmplx/list.ulsan?cmplxCd=B&mId=001001002006000000'
KWA='https://www.kwater.or.kr/busi/popMapPage06Page.do'
NATLIST='https://www.law.go.kr/flDownload.do?bylClsCd=110201&flSeq=145335689&gubun='
for id,name,r,c,xy in [
 ('np-boeun','보은','충청북도','보은군',None),('np-gwangyang','광양','전라남도','광양시',[34.936,127.736]),
 ('np-pohang','포항','경상북도','포항시',[36.006,129.395]),('ulsan','울산·미포','울산광역시','남구,동구,북구',[35.507,129.365]),
 ('np-changwon','창원','경상남도','창원시',[35.203,128.657]),('np-okpo','옥포','경상남도','거제시',[34.883,128.701]),
 ('np-bukpyeong','북평','강원특별자치도','동해시',[37.483,129.124]),('np-gunsan','군산','전북특별자치도','군산시',[35.958,126.573]),
 ('yeosu','여수','전라남도','여수시',[34.824,127.667]),('gumi','구미 2·3','경상북도','구미시',[36.104,128.401]),
 ('np-onsan','온산','울산광역시','울주군',[35.438,129.344]),('np-jukdo','죽도','경상남도','거제시',[34.875,128.539]),
 ('np-jinhae','진해','경상남도','창원시',None),('np-daebul','대불','전라남도','영암군',[34.752,126.453]),
 ('np-asan','아산','경기도','평택시,당진시,아산시',None),('np-export','한국수출','서울특별시','구로구,금천구,부평구,서구',None),
 ('np-namdong','남동','인천광역시','남동구',[37.406,126.699]),('np-banwol','반월','경기도','안산시',[37.317,126.761])]:
 add(id,name+'국가산업단지' if id!='np-banwol' else '반월국가산업단지(반월특수지역)',I,r,c,xy,[],[ref('산업입지법 시행령 별표 3 (2023.12 개정본)',NATLIST)],subtype=NAT,law=INDLAW,lawEstimated=True,note='국가산업단지 유형 기준. 초기 지정법과 최초 시행자는 별도 연혁에서 대조해야 합니다.')
merge('ulsan',dict(year=1991,timeline='1991년 국가산업단지 지정 · 1962년 공업센터는 연관 기록',notice='대통령령 제13250호',lawEstimated=False,verified='1962년 공업지구와 1991년 국가산업단지 지정 구분'),[],[ref('울산광역시 국가산업단지 연혁',UL)])
merge('np-onsan',{},[],[ref('울산광역시 온산국가산업단지 현황','https://www.ulsan.go.kr/s/ind/cmplx/list.ulsan?cmplxCd=B&cmplxIdx=26&mId=001001002006000000')])
merge('np-changwon',{},[],[ref('창원시 도시주거환경정비계획','https://www.changwon.go.kr/barobaro/data/portal_file/2020_plan_modify_chapter1~5.pdf#page=26')])
for id,name,p,c,xy,yr,a,ls,org in [
 ('np-gumi5','구미 하이테크밸리(구미 5국가산업단지)','경상북도','구미시',[36.193,128.461],2009,9325000,'https://www.kwater.or.kr/busi/popMapPage04Page.do','한국수자원공사'),
 ('np-yongin','용인 첨단시스템반도체 클러스터 국가산업단지',GG,'용인시',[37.158,127.175],2024,7276542.6,'https://www.lh.or.kr/boardDownload.es?bid=0060&list_no=728374&seq=1',inst['LH']),
 ('np-saemangeum','새만금지구 국가산업단지','전북특별자치도','군산시',[35.946,126.522],None,None,'https://www.saemangeum.go.kr/sda/brd/list.do?key=2009234930675',None),
 ('np-naju','나주 에너지 국가산업단지','전라남도','나주시',None,2025,None,'https://www.molit.go.kr/USR/NEWS/m_71/dtl.jsp?id=95091043&lcmspage=1',None),
 ('np-osong3','오송 제3생명과학 국가산업단지','충청북도','청주시',None,2025,None,'https://molit.go.kr/USR/BORD0201/m_37266/DTL.jsp?id=molit_perf&idx=267478&mode=view',None)]:
 add(id,name,I,p,c,xy,['LH'] if org==inst['LH'] else [],[ref('공식 사업계획·고시',ls)],owner=org,subtype=NAT,area=a,year=yr,law=INDLAW,lawEstimated=True)
def link(a,b,label,rev=None):
 if a not in results or b not in results:return
 results[a].setdefault('relations',[]).append([b,label])
 if rev:results[b].setdefault('relations',[]).append([a,rev])
gumiCity='https://www.gumi.go.kr/sandong/contents.do?mid=0101000000'
add('gumi-expansion','구미국가산업단지 확장단지(배후지원 복합지구)',BACK,'경상북도','구미시',[36.176,128.422],[],[ref('K-water 구미 확장단지 사업개요','https://www.kwater.or.kr/busi/popMapPage03Page.do'),ref('구미시 산동읍 현황',gumiCity)],owner='한국수자원공사',verified='사업명·확장단지의 주거·배후지원 기능',note='국가산단 내부·연계 개발 사업입니다. 산업단지 전체와 면적을 중복 합산하지 않습니다.')
link('gumi-expansion','gumi','연계 국가산업단지','확장단지·배후지원')
add('gumi-indeok','구미 인덕지구 도시개발사업',BACK,'경상북도','구미시',[36.170,128.453],[],[ref('구미시 환지예정지 공고','https://www.gumi.go.kr/portal/board/post/view.do?bcIdx=207&idx=805620&mid=0401120000'),ref('경북도 관계자 발표 인용 보도','https://www.yna.co.kr/view/AKR20230216058500053')],owner='구미 인덕지구 도시개발사업조합',method='환지',law='도시개발법',verified='별도 도시개발사업·시행자·환지',note='배후 수요 대상은 구미5국가산단과 신공항. 산업단지와 별개 개발사업입니다.')
link('gumi-indeok','np-gumi5','배후 수요 연계','배후 주거 개발')
add('np-poseung','아산국가산업단지 포승지구',I,GG,'평택시',[36.975,126.834],[],[ref('평택시사 산업·택지 연계 기록','https://sisa.pyeongtaek.go.kr/bbs/board.php?bo_table=ca12&wr_id=18'),ref('국가산업단지 분류',NATLIST)],subtype=NAT,parent='np-asan',note='평택 포승 BIX(경제자유구역)와 구별합니다.')
add('lh-cheongbuk','평택 청북택지개발지구',BACK,GG,'평택시',[37.030,126.921],['LH'],[ref('평택시사 · 도시개발(평택항·포승국가공단 배후 주거)','https://sisa.pyeongtaek.go.kr/bbs/board.php?bo_table=ca12&wr_id=18')],owner=inst['LH'],year=2002,law='택지개발촉진법',lawEstimated=True)
link('lh-cheongbuk','np-poseung','배후 대상 국가산단','배후 주거 개발')
hLaw='산업기지개발촉진법'
for id,name,region,city,xy,yr,sub,rel in [
 ('hist-ulsan','울산공업센터·울산특정공업지구','울산광역시','남구,동구,북구',[35.518,129.366],1962,'공업센터','ulsan'),
 ('hist-changwon','창원 기계공업기지','경상남도','창원시',[35.199,128.673],1974,'산업기지도시','np-changwon'),
 ('hist-yeocheon','여천 산업기지','전라남도','여수시',[34.826,127.664],1974,'산업기지도시','yeosu'),
 ('hist-onsan','온산 산업기지','울산광역시','울주군',[35.435,129.327],1974,'산업기지도시','np-onsan'),
 ('hist-okpo','옥포 산업기지','경상남도','거제시',[34.879,128.701],1974,'산업기지','np-okpo'),
 ('hist-anjeong','안정 산업기지','경상남도','통영시',[34.961,128.393],1974,'산업기지',None),
 ('hist-jukdo','죽도 산업기지','경상남도','거제시',[34.875,128.543],1974,'산업기지','np-jukdo'),
 ('hist-pohang','포항 산업기지','경상북도','포항시',[36.005,129.405],1975,'산업기지','np-pohang')]:
 ls=[ref('국가기록원 · 산업단지 연표',ARC)]
 if id=='hist-ulsan':ls.append(ref('울산시 · 공업지구 연혁',UL))
 else:ls.append(ref('국가기록원 · 산업기지 개발사',ARCI))
 if id=='hist-changwon':ls.append(ref('국가기록원 · 창원 기본계획',ATCH))
 add(id,name,HIST,region,city,xy,[],ls,year=yr,subtype=sub,law=hLaw if yr>=1974 else None,owner='산업기지개발공사' if id=='hist-changwon' else None,note='당시 계획·지정에 대한 기록입니다. 현재 산업단지와 개발범위가 같다는 뜻이 아닙니다.')
 if rel:link(id,rel,'후대 국가산단 기록','초기 산업기지·공업센터')
add('hist-changwon-housing','창원 산업기지도시 배후 주거계획',BACK,'경상남도','창원시',[35.238,128.685],[],[ref('국가기록원 · 창원 산업도시 지정 당시 기본계획',ATCH)],year=1974,people=200000,subtype='산업기지도시 배후계획',law=hLaw,note='1974년 창원 산업기지 지정 당시 주거지역 계획. 독립된 현행 택지지구가 아니며, 계획인구는 당시 목표입니다.')
link('hist-changwon-housing','hist-changwon','원래 산업기지계획','배후 주거계획')
link('hist-changwon-housing','np-changwon','연계 국가산단','옛 배후 주거계획')
merge('yeongdong',dict(category=HIST,subtype='토지구획정리',law='토지구획정리사업법',lawEstimated=True,verified='서울기록원 시행인가·후속 도면 기록'),[],[ref('서울기록원 · 영동지구 기록 묶음','https://archives.seoul.go.kr/aggregation/214'),ref('서울기록원 · 토지구획정리 분류','https://archives.seoul.go.kr/authority/TOPIC-00025')])
for id,name,c,xy,yr,ls in [
 ('hist-jamsil','잠실지구 토지구획정리사업','송파구',[37.512,127.100],1971,'https://archives.seoul.go.kr/authority/TOPIC-00025'),
 ('hist-gyeongin','경인지구 토지구획정리사업','영등포구',None,1967,'https://archives.seoul.go.kr/item/56496'),
 ('hist-dobong','도봉지구 토지구획정리사업','도봉구',[37.666,127.044],1967,'https://archives.seoul.go.kr/item/58924'),
 ('hist-yeongdong-add','영동 추가지구 토지구획정리사업','강남구,서초구',None,1970,'https://archives.seoul.go.kr/item/58752')]:
 add(id,name,HIST,'서울특별시',c,xy,[],[ref('서울기록원',ls)],year=yr,subtype='토지구획정리',method='환지',law='토지구획정리사업법',lawEstimated=True,note='연도는 기록원에서 확인한 문서·계획 시점의 연도입니다. 실제 최초 지정일 및 경계는 원본 기록을 참조하세요.')
link('hist-yeongdong-add','yeongdong','영동지구 원사업','영동 추가 시행 기록')
ILAW='공공기관 지방이전에 따른 혁신도시 건설 및 지원에 관한 특별법'
for id,name,region,city,xy,key,m2,pop,homes in [
 ('inno-busan','부산 혁신도시','부산광역시','남구,영도구,해운대구',[35.134,129.087],2208172130245,935000,7000,2500),
 ('inno-daegu','대구 혁신도시','대구광역시','동구',[35.879,128.728],2208172185594,4216000,22215,7660),
 ('inno-ulsan','울산 혁신도시','울산광역시','중구',[35.566,129.315],None,None,None,None),
 ('inno-wonju','강원 혁신도시(원주)','강원특별자치도','원주시',[37.322,127.983],2208172186790,3585000,31021,11932),
 ('inno-chungbuk','충북 혁신도시','충청북도','진천군,음성군',[36.907,127.541],2208172179488,6899000,39476,15184),
 ('inno-jeonbuk','전북 혁신도시','전북특별자치도','전주시,완주군',[35.835,127.055],2208172185772,9852000,28837,10299),
 ('naju','광주·전남 공동혁신도시(나주)','전라남도','나주시',[35.021,126.793],2208172185988,None,49499,19799),
 ('inno-kimcheon','경북 혁신도시(김천)','경상북도','김천시',[36.121,128.187],2208172186200,3812000,26715,10686),
 ('inno-jinju','경남 혁신도시(진주)','경상남도','진주시',[35.180,128.143],2208172186595,4093000,37767,13902),
 ('inno-jeju','제주 혁신도시','제주특별자치도','서귀포시',[33.255,126.510],2208172186997,None,5100,1840)]:
 add(id,name,INNO,region,city,xy,[],[ref('국토교통부 혁신도시발전추진단','https://innocity.molit.go.kr/content.do?key='+str(key or 2208172095328))],subtype='혁신도시',area=m2,people=pop,homes=homes,law=ILAW,lawEstimated=False,note='국토교통부 사업개요의 수용인구·개발면적입니다. 주민등록인구와 구별합니다.' if pop else '혁신도시 권역과 구분만 수록. 규모는 미확인입니다.')
add('sejong-happy','세종 행정중심복합도시(행복도시) 건설사업',INNO,'세종특별자치시',[],[36.497,127.264],['LH'],[ref('행복청 추진개요','https://www.naacc.go.kr/WEB/contents/N1010100000.do'),ref('LH 행정중심복합도시 사업소개','https://www.lh.or.kr/menu.es?mid=a10403070000'),ref('행복청·세종시 공동 스마트도시계획','https://naacc.go.kr/file/flexer_doc/20250501/jfile_20250501_196893997c590.hwp.files/Sections1.html')],subtype='행정중심복합도시',owner=inst['LH'],ownerType='국가 공기업',authority='행정중심복합도시건설청',area=72910000,people=500000,law='신행정수도 후속대책을 위한 연기·공주지역 행정중심복합도시 건설을 위한 특별법',note='행복도시 건설사업 범위·목표 인구이며 세종특별자치시 전체 면적·현재 인구와 다릅니다.',verified='행복청·LH의 사업 목적과 사업 주체')
for id,name,r,c,xy,linku,owner,area,pop in [
 ('enterprise-wonju','원주 기업도시','강원특별자치도','원주시',[37.384,127.850],'https://www.wonju.go.kr/www/contents.do?key=3798','원주시·㈜원주기업도시',None,None),
 ('enterprise-chungju','충주 기업도시','충청북도','충주시',[37.021,127.818],'https://www.molit.go.kr/USR/policyData/dtl.jsp?id=3039',None,None,None),
 ('enterprise-taean','태안 관광레저형 기업도시','충청남도','태안군',[36.707,126.293],'https://cnportal.imeum.co.kr/cnportal/main/contents.do?menuNo=500562',None,None,None),
 ('enterprise-haenam','영암·해남 기업도시 구성지구(솔라시도)','전라남도','해남군',[34.686,126.426],'https://www.eum.go.kr/web/gs/gv/gvGosiDet.jsp?mobile_yn=&seq=605653',None,None,None),
 ('enterprise-samho','영암·해남 기업도시 삼호지구(솔라시도)','전라남도','영암군',[34.727,126.46],'https://www.mcst.go.kr/site/s_notice/press/pressView.jsp?pMenuCD=0302000000&pSeq=13517',None,8660000,None)]:
 add(id,name,INNO,r,c,xy,[],[ref('정부·지자체 사업 개요 및 고시',linku)],owner=owner,area=area,people=pop,subtype='기업도시',law='기업도시개발 특별법')
for x in results.values():
 if x.get('category')==F and x.get('zone') and x.get('scope')!='권역 개요':
  zone_id='fez-'+str(zone_names.index(x['zone']))
  if not x.get('parent'):x['parent']=zone_id
  link(x['id'],x['parent'],'상위·연관 개발 기록','하위·부분 개발지구')
 if x.get('category')==INNO or x.get('subtype')=='산업기지도시':
  x.setdefault('tags',[]).extend(['자족형 신도시','자족도시'])
 if x.get('category')==HIST:
  x.setdefault('tags',[]).extend([x.get('subtype',''), '역사'])
 # keep planner/corporation participation distinct from statutory implementer
 x.setdefault('agencies',[])
 for k,v in inst.items():
  if x.get('owner') and (k in x['owner'] or v.split('(')[0] in x['owner']) and k not in x['agencies']:x['agencies'].append(k)
 if x.get('regions'):x['regions']=list(dict.fromkeys(x['regions']))
 elif x.get('province'):x['regions']=[x['province']]
 if not x.get('cities'):x['cities']=[]
for id,regions in [('np-asan',[GG,'충청남도']),('np-export',['서울특별시',IC]),(lhkeys.get('위례'),[GG,'서울특별시'])]:
 if id in results:results[id]['regions']=regions
for id in ('yeongdong','hist-yeongdong-add'):
 results[id].setdefault('tags',[]).extend(['영동개발','강남개발','영동토지구획정리'])
for r in results.values():
 if r.get('subtype')==NAT:r.setdefault('tags',[]).extend(['국가산단','국가공단'])
 if r.get('category')==BACK:r.setdefault('tags',[]).extend(['배후주거','배후주거지','배후택지'])
 if r.get('category')==INNO:r.setdefault('tags',[]).append('자족신도시')
 if r.get('category')==F:r.setdefault('tags',[]).append('경자구역')
# Direct municipal confirmations for Siheung and the Yongin industrial-housing pair.
for key,path,notice,owner in [
 ('시흥거모','contents.do?mId=0505080104','국토교통부고시 제2026-66호',inst['LH']),
 ('시흥장현','contents.do?mId=0505080102','국토교통부고시 제2023-850호(시흥시 사업개요 인용)',inst['LH']),
 ('시흥하중','contents.do?mId=0505080105','국토교통부고시 제2025-891호',inst['LH']),
 ('광명시흥','contents.do?mId=0505080101','국토교통부고시 제2024-875호','경기도·한국토지주택공사(LH)·경기주택도시공사(GH)')]:
 if key in lhkeys:
  merge(lhkeys[key],dict(owner=owner,notice=notice,lawEstimated=False,authority='국토교통부',verified='시흥시와 LH의 공공주택지구 명칭·유형, 시흥시 개요의 시행자'),[],[ref('시흥시 공공주택사업 개요','https://www.siheung.go.kr/portal/'+path)])
if '시흥은계' in lhkeys:
 merge(lhkeys['시흥은계'],dict(lawEstimated=False,verified='공공주택지구 유형·사업명'),[],[ref('시흥시 지구계획 17차 변경','https://www.siheung.go.kr/portal/bbs/view.do?bIdx=182283&mId=0501110200&ptIdx=114')])
if '용인이동' in lhkeys:
 merge(lhkeys['용인이동'],dict(category=BACK,subtype='공공주택지구',point=[37.145,127.194],year=2025,lawEstimated=False,verified='LH의 지구 개요·16,000호 계획과 용인시 배후 주거 목적',note='용인 국가산단 배후 공공택지. 시점에 따라 입주·준공 계획은 달라질 수 있습니다.',tags=['배후주거','배후택지','반도체 배후도시']),[],[ref('용인시 지구 지정 및 산단 연계','https://www.yongin.go.kr/user/bbs/BD_selectBbs.do?q_bbsCode=1020&q_bbscttSn=20250124172552353')])
 link(lhkeys['용인이동'],'np-yongin','연계 국가산단','공식 배후 주거지')
merge('np-yongin',dict(verified='LH 보상계획과 용인시 산업단지 명칭·위치'),[],[ref('용인시 국가산업단지 사업개요','https://www.yongin.go.kr/home/www/www19/www19_02_01/www19_02_01_01.jsp')])
# Keep the umbrella record as a catalog item only.
newrows=list(results.values())
counts=collections.Counter(r['category'] for r in newrows if r.get('scope')!='권역 개요')
agencies={key:sum(key in x['agencies'] for x in newrows) for key in inst}
prev['projects']=newrows
prev['coverage']['notes']=[
 '전국 대상의 확대판입니다. 사업 단위 '+str(sum(counts.values()))+'건과 경제자유구역 권역 개요 9건을 구분했습니다. 해방 이후 전수 목록이나 공사 전체 사업 목록은 아닙니다.',
 'LH 공개 신도시조성 지도 '+str(len(lhkeys))+'개 지구(2026년 8월 도시개발 추진현황 15개 지구 반영)와 iH·GH 공사 및 지자체 원문을 반영했습니다. 연계기관 기준 LH '+str(agencies['LH'])+'건, iH '+str(agencies['iH'])+'건, GH '+str(agencies['GH'])+'건이며 공동으로 참여하는 사업은 서로 겹칩니다.',
 '‘연계기관’은 공사 사업 목록에 등재되었거나 참여가 확인된 기관입니다. 법정 사업시행자와 동일하다고 가정하지 않았습니다. ‘대조 확인’에는 여러 공식 자료에서 확인한 항목만 적었습니다. 단일 출처 사업과 비교 기준이 다른 사업도 있습니다.',
 '사업면적·세대수의 기준이 다른 경우 출처별 값 또는 차이를 메모에 표시합니다. 특히 경제자유구역 권역과 내부 사업, 옛 산업기지와 후대 국가산단 면적을 합산하지 마세요. 후보지나 관리기관을 시행 완료 또는 원시행자로 간주하지 않았습니다.',
 '공식 지구계는 아직 미수록입니다. 기존 표준데이터 좌표 또는 지구 일원의 참고점만 표시하며, 그 외에는 목록에서만 조회됩니다. 계획인구·지정일이 확인되지 않으면 미확인으로 둡니다.'
]
Path('dist/projects.json').write_text(json.dumps(prev,ensure_ascii=False,separators=(',',':')))
print('catalog',len(newrows),'project',sum(counts.values()), 'added',len(newrows)-len(base), 'point',sum(bool(x.get('point')) for x in newrows),'LH parsed',len(parsed),'LH map + report',len(lhkeys),'report',reported,'agencies',agencies,'categories',dict(counts))
