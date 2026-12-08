"""Build the checked-in first-release data from a public portal HTML/CSV snapshot and sourced examples."""
from pathlib import Path
import csv, json, re, hashlib, sys
from html import unescape
dist=Path(__file__).resolve().parent/'dist'
portal='https://www.data.go.kr/data/15139224/standard.do'
def load_html(path):
  h=Path(path).read_text()
  for row in re.findall(r'<tr class="contentsTr">([\s\S]*?)</tr>',h):
    yield [unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<td(?:\s[^>]+)?>([\s\S]*?)</td>',row)]
def num(x):
  try:
    n=float(str(x).replace(',','').strip())
    return round(n,2) if 0<n<1e11 else None
  except (ValueError,TypeError): return None
def point(y,x):
  try: y,x=float(y),float(x)
  except (ValueError,TypeError): return None
  return [round(y,7),round(x,7)] if 32<y<40 and 124<x<132 else None
def build_urban(rows):
  out={}
  for a in rows:
    if len(a)<15: continue
    name,province,city,road,lot,y,x,start,end,_,owner,homes,area,method,date=a[:15]
    if not name or not province: continue
    key='urban-'+hashlib.sha1((province+'|'+city+'|'+name).encode()).hexdigest()[:10]
    if key in out: continue
    if re.search(r'월곶역세권|배곧신도시',name) and city=='시흥시': continue
    ownertype=('조합' if '조합' in owner else '지방공기업' if re.search('도시공사|도시개발공사',owner) else '국가 공기업' if re.search('한국토지주택공사|한국토지공사|대한주택공사|LH',owner) else '지자체' if re.fullmatch(r'.+(시장|군수|구청장|시청|군청|구청)',owner) else None)
    year=int(start[:4]) if re.match(r'(19|20)\d\d',start) else None
    probable_law='도시개발법' if year and year>=2001 and re.search(r'도시\s*개발\s*(사업|구역)',name) else None
    out[key]=dict(id=key,name=name,province=province,cities=[city] if city else [],address=lot or road,category='도시개발',point=point(y,x),year=year,law=probable_law,lawEstimated=bool(probable_law),timeline=' ~ '.join(x for x in [start,end] if x),owner=owner,ownerType=ownertype,method=method,area=num(area),homes=num(homes),sources=[['공공데이터포털 · 도시개발사업 표준데이터',portal]],note='표준데이터 기준일 '+(date or '미확인')+' · 시작연월은 지정·고시일과 다를 수 있습니다.')
  return list(out.values())
new='https://xn--3-3u6ey6lv7rsa.kr/kor/CMS/Contents/Contents.do?mCode=MN181'
old='https://www.molit.go.kr/USR/policyData/m_34681/dtl?id=522'
T='택지개발촉진법'; P='공공주택 특별법'; U='도시개발법'; I='산업입지 및 개발에 관한 법률'
def s(id,name,category,province,cities,point,source,label,**details):
  return dict(id=id,name=name,category=category,province=province,cities=cities,point=point,sources=[[label,source]],**details)
pts=[
s('wolgot','시흥 월곶역세권 도시개발사업','도시개발','경기도',['시흥시'],[37.3922,126.7381],'https://www.gg.go.kr/bbs/boardView.do?bIdx=81329467&bsIdx=598&menuId=2828','경기도 변경 심의',owner='시흥도시공사',ownerType='지방공기업',law=U,year=2011,area=235780,address='시흥시 월곶동 520-5번지 일원',note='2011년 구역 지정. 면적은 경기도 변경 심의자료 기준.'),
s('baegot','시흥 배곧신도시 도시개발사업','도시개발','경기도',['시흥시'],[37.3805,126.7314],'https://www.eum.go.kr/web/gs/gv/gvGosiDet.jsp?mobile_yn=&seq=603465','토지이음 · 구역 해제 고시',law=U,status='구역 해제(공사완료 후)',address='시흥시 배곧동 일원'),
s('geomdan','인천 검단신도시 택지개발사업','공공주택·택지','인천광역시',['서구'],[37.5895,126.7149],'https://www.ih.co.kr/main/land/landDetail.do?land_seq=4','인천도시공사 사업개요',law=T,owner='인천광역시·인천도시공사(iH)·한국토지주택공사(LH)',ownerType='공공 공동',delivery='공공 공동시행',people=187097,homes=75857,year=2007),
s('gwanggyo','광교신도시 택지개발사업','공공주택·택지','경기도',['수원시','용인시'],[37.289,127.060],'https://u.suwon.go.kr/ucity.do','수원시 광교 신도시 개요',law=T,owner='경기도·수원시·용인시·경기지방공사(현 GH)',ownerType='공공 공동',delivery='공공 공동시행',homes=31000),
s('doan','대전 도안지구 1단계 택지개발사업','공공주택·택지','대전광역시',['서구','유성구'],[36.336,127.342],'https://www.daejeon.go.kr/urb/ContentsHtmlView.do?menuSeq=1183&tapMenuSeq=1184','대전광역시 도안지구 사업개요',law=T,owner='한국토지공사·대전도시공사',ownerType='공공 공동',delivery='공공 공동시행',people=68000,homes=24000,area=6167281.4,note='면적은 대전시 변경계획, 인구와 호수는 대전시 사업개요의 반올림 수치.'),
s('naju','광주·전남 공동혁신도시 개발사업','도시개발','전라남도',['나주시'],[35.021,126.793],'https://innocity.molit.go.kr/content.do?key=2208172185988','국토교통부 혁신도시 사업개요',law='공공기관 지방이전에 따른 혁신도시 건설 및 지원에 관한 특별법',people=49499,homes=19799,address='나주시 금천면·산포면 일원'),
s('ulsan','울산·미포국가산업단지','산업단지','울산광역시',['남구','동구','북구'],[35.507,129.365],'https://www.ulsan.go.kr/s/ind/cmplx/list.ulsan?cmplxCd=B&mId=001001002006000000','울산광역시 산업단지 연혁',year=1962,timeline='1962년 울산공업센터 출범 이후',note='1962년은 개발 연혁의 출발점. 현재 명칭 또는 관리법을 초기 지정에 소급하지 않았습니다.'),
s('gumi','구미국가산업단지','산업단지','경상북도',['구미시'],[36.104,128.401],'https://www.kicox.or.kr/kfactory/ir/ir-detail.do?irsttCd=N47111','한국산업단지공단 단지 정보'),
]
pts.extend([
s('yeongdong','서울 영동지구 토지구획정리사업','도시개발','서울특별시',['강남구','서초구'],[37.5065,127.036],'https://archives.seoul.go.kr/item/63802','서울기록원 · 토지구획정리사업 시행인가',owner='서울특별시',ownerType='지자체',delivery='지자체 직접',method='환지',year=1968,timeline='1968년 시행인가 기록',note='현재 행정구역 기준으로 표시. 당시 경계와 개별 조문은 기록물 대조 필요.'),
s('yeosu','여수국가산업단지','산업단지','전라남도',['여수시'],[34.824,127.667],'https://www.kicox.or.kr/cyclb/webzine/data/vol64/sub0104.jsp','한국산업단지공단 · 여수산단 소개',area=32304000),
])
pts[0]['sources'].append(['토지이음 · 최초 지정','https://www.eum.go.kr/web/gs/gv/gvGosiDet.jsp?mobile_yn=&seq=305631'])
pts[1]['sources'].append(['시흥시 · 토지이용계획','https://www.siheung.go.kr/portal/contents.do?mId=0505080200'])
pts[5]['sources'].append(['국토교통부 · 변경승인 고시','https://www.molit.go.kr/USR/I0204/m_45/dtl.jsp?idx=11237'])
for id,name,city,xy,a in [('bundang','분당','성남시',[37.378,127.115],19.6),('ilsan','일산','고양시',[37.661,126.770],15.7),('pyeongchon','평촌','안양시',[37.389,126.959],5.1),('sanbon','산본','군포시',[37.359,126.930],4.2),('jungdong','중동','부천시',[37.503,126.766],5.5)]:
  pts.append(s(id,name+' 1기 신도시','공공주택·택지','경기도',[city],xy,old,'국토교통부 · 1기 신도시',area=a*1e6,law=T,year=1989,timeline='1989년 1기 신도시 조성 발표',note='비교용 요약 면적. 1989년은 1기 신도시 정책 발표 시점이며 개별 고시일과 다를 수 있습니다.'))
for id,name,prov,city,xy,a,n in [('wangsuk','남양주 왕숙','경기도','남양주시',[37.671,127.196],1104,15.8),('gyosan','하남 교산','경기도','하남시',[37.518,127.205],631,7.8),('gyeyang','인천 계양','인천광역시','계양구',[37.565,126.754],333,3.9),('changneung','고양 창릉','경기도','고양시',[37.635,126.895],789,8.3),('daejang','부천 대장','경기도','부천시',[37.536,126.777],342,4.3)]:
  pts.append(s(id,name+' 공공주택지구','공공주택·택지',prov,[city],xy,new,'3기 신도시 공식 종합정보포털',law=P,**({} if id=='wangsuk' else dict(area=a*10000,people=int(n*10000),note='LH 2022 보고서에 제시된 반올림 계획값으로, 최신 변경 고시와 다를 수 있습니다.'))))
  if id!='wangsuk':pts[-1]['sources'].append(['LH · 2022 지속가능경영보고서','https://lh.or.kr/boardDownload.es?bid=ATT&list_no=571677&seq=1#page=15'])
for r in pts:
  r['note']=(r.get('note','')+' 표시 지점은 대략적인 참고 위치이며 고시 지구계가 아닙니다.').strip()
path=Path(sys.argv[1])
if path.suffix=='.csv':
  b=path.read_bytes()
  try:t=b.decode('utf-8-sig')
  except UnicodeError:t=b.decode('cp949')
  data=list(csv.reader(t.splitlines()))[1:]
else:data=list(load_html(path))
allrows=build_urban(data)+pts
notes=[
 '이번 공개본은 공식 표준데이터에서 읽을 수 있었던 도시개발사업과 공식 기관에서 대조한 대표 사업을 수록했습니다. 해방 이후 사업 전수 목록이 아닙니다.',
 '도시개발 표준데이터 추출분 '+str(len(allrows)-len(pts))+'건 · 개별 공식 자료 대조 '+str(len(pts))+'건. 최신 고시·원형 지구계를 모두 대조하지는 않았습니다.',
 '점은 사업 위치를 나타냅니다. 면적을 바탕으로 임의 경계선을 그리지 않았습니다. ‘분류 기준’ 적용법은 사업명·시기를 바탕으로 한 검색용 분류로, 개별 고시에서 확인하지 않았습니다. 승인 고시의 적용법, 계획인구, 시행자 또는 좌표를 확인하지 못한 경우에는 ‘미확인’으로 표시했습니다.',
 '택지 지구계 원본은 공식 자료 제공 화면에서 소속기관·부서 입력이 요구되고, 산업단지 경계에는 가공·변경 제한 안내가 있습니다. 원본의 이용 조건과 사업 ID를 확인한 뒤 연결해야 합니다.',
 '예정지구·변경·부분 준공·해제는 같은 사업의 이력일 수 있습니다. 과거 사업은 고시번호와 연혁을 대조해 하나의 사업으로 연결해야 하며, 관리기관을 개발 당시 시행자로 간주하지 않습니다.'
]
(dist/'projects.json').write_text(json.dumps(dict(projects=allrows,boundaries=[],coverage=dict(base='Natural Earth 1:50m · 전국 윤곽 참조용',notes=notes)),ensure_ascii=False,separators=(',',':')))
print(f'{len(allrows)} projects, {sum(bool(r["point"]) for r in allrows)} points; {len(data)} rows read')
