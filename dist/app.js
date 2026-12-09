'use strict';
const $=id=>document.getElementById(id);
const el=(tag,t,cls)=>{const n=document.createElement(tag);if(t!=null)n.textContent=t;if(cls)n.className=cls;return n};
const cat=['공공주택·택지','도시개발','산업단지','경제자유구역','배후 주거지','역사 개발사업','혁신도시·자족형 신도시'];
const color={'공공주택·택지':'#187c70','도시개발':'#8e67b2','산업단지':'#b35d2d','경제자유구역':'#227aaf','배후 주거지':'#a73366','역사 개발사업':'#73513a','혁신도시·자족형 신도시':'#5159a0'};
const aliases={
 LH:/한국토지주택공사|한국토지공사|대한주택공사|\bLH\b/i,GH:/경기주택도시공사|경기도시공사|\bGH\b/i,iH:/인천도시공사|인천광역시도시개발공사|\biH\b/i,SH:/서울주택도시공사|서울주택도시개발공사|\bSH\b/i};
const finder=[['province','시·도'],['category','사업 유형'],['subtype','세부 유형'],['agencies','연계기관'],['zone','경제자유구역 권역'],['zoneFeatures','구역 특징'],['scope','기록 단위'],['city','시·군·구'],['owner','사업시행자'],['ownerType','시행자 구분'],['law','적용법'],['method','토지확보 방식'],['delivery','시행 구조'],['period','시기'],['shape','지도 자료']];
const opts={};let rows=[],rangeInfo={},view='map',sel=null,visible=[],map,markers,pointRenderer,shapes=new Map(),layers=new Map(),cap=45;
const num=new Intl.NumberFormat('ko-KR',{maximumFractionDigits:2});
const labels={map:['전국 도시개발 지도','마우스 휠로 확대하고, 사업을 클릭해 지구 위치와 사업개요를 확인하세요.'],catalog:['사업 검색','지자체, 시행자, 적용법, 사업방식, 시기를 조합해 찾을 수 있습니다.'],sources:['자료 범위','1945년 이후를 대상으로 합니다. 등록되지 않은 사업이나 미확인 지구계는 공식 원자료를 확인하세요.']};
function values(r,k){
 if(k==='province')return r.regions?.length?r.regions:[r.province||'미확인'];
 if(k==='agencies')return r.agencies?.length?r.agencies:['별도 정보 없음'];
 if(k==='scope')return [r.scope==='권역 개요'?'권역 개요':'개별 사업·지구'];
 if(k==='shape')return [shapes.has(r.id)?'지구계 연결됨':r.point?'위치점만 있음':'위치 미확인'];
 if(k==='period')return [r.year?Math.floor(r.year/10)*10+'년대':'연도 미확인'];
 if(k==='city')return Array.isArray(r.cities)&&r.cities.length?r.cities:['미확인'];
 if(k==='zoneFeatures')return r.zoneFeatures?.length?r.zoneFeatures:['미확인'];
 if(k==='owner'){if(!r.owner)return ['미확인'];return [...new Set([r.owner,...Object.keys(aliases).filter(key=>aliases[key].test(r.owner))])]}
 return [r[k]||'미확인'];
}
function searchText(r){
 if(r._ix!=null)return r._ix;
 r._ix=[r.name,...values(r,'province'),...values(r,'city'),...values(r,'owner'),...values(r,'agencies'),...(r.tags||[]),r.law,r.category,r.subtype,r.zone,...(r.zoneFeatures||[]),r.address,r.id,r.method,r.delivery,r.year].join(' ').toLowerCase();
 return r._ix;
}
function matches(r){
 const q=$('q').value.trim().toLowerCase().split(/\s+/).filter(Boolean);
 const s=searchText(r);
 return q.every(w=>s.includes(w)||s.replace(/\s/g,'').includes(w))&&finder.every(([k])=>!opts[k].value||values(r,k).includes(opts[k].value));
}
function option(k, subset){
 const d=opts[k], should=d.value, vals=[...new Set(subset.flatMap(r=>values(r,k)))].sort((a,b)=>a.localeCompare(b,'ko'));
 if(k==='period'){for(let y=1940;y<=Math.floor(new Date().getFullYear()/10)*10;y+=10){const p=y+'년대';if(!vals.includes(p))vals.push(p)} vals.sort((a,b)=>a.localeCompare(b,'ko'))}
 d.replaceChildren(new Option('전체',''),...vals.map(v=>new Option(v,v)));if(vals.includes(should))d.value=should;
}
function memo(r){
 const out=el('article',null,'memo');out.append(el('div',r.category+' · '+(shapes.has(r.id)?'지구계':r.point?'위치점':'위치 미확인'),'tag'),el('h3',r.name));
 const dl=el('dl');
 const items=[['지자체',[r.province,...values(r,'city')].filter(Boolean).join(' ')],['위치',r.address],['사업시행자',r.owner],['연계기관',r.agencies?.join(' · ')],['인허가·주관',r.authority],['세부 유형',r.subtype],['권역·구역특징',[r.zone,...(r.zoneFeatures||[])].filter(Boolean).join(' · ')],['시행자 구분',r.ownerType],['시행 구조',r.delivery],['토지확보 방식',r.method],['적용법',r.law?(r.law+(r.lawEstimated?' (분류 기준 · 고시 미대조)':'')):null],['사업면적',r.area==null?null:num.format(r.area)+' ㎡'],['계획인구',r.people==null?null:num.format(r.people)+' 명'],['수용세대',r.homes==null?null:num.format(r.homes)+' 세대'],['사업 시기',r.timeline||(r.year?String(r.year):null)],['사업 상태',r.status],['지정 고시',r.notice],['대조 확인',r.verified],['자료 ID',r.id]];
 for(const [label,value] of items)dl.append(el('dt',label),el('dd',value||'미확인'));
 if(r.authorityNote)dl.append(el('dt','인허가 기준'),el('dd',r.authorityNote));
 out.append(dl);if(r.note)out.append(el('p',r.note,'muted'));
 if(r.relations?.length){
  const related=el('div',null,'rel');related.append(el('b','연관 개발 기록'));
  for(const [id,label] of r.relations){const target=rows.find(t=>t.id===id);if(!target)continue;
   const a=el('button',label+' · '+target.name);a.type='button';a.onclick=()=>{for(const d of Object.values(opts))d.value='';option('city',rows);$('q').value=id;setView('catalog');const d=$('rows').querySelector('details');if(d){d.open=true;d.scrollIntoView({block:'nearest'})}};
   related.append(a);
  }out.append(related);
 }
 (r.sources||[]).forEach((s,i)=>{try{const u=new URL(s[1]);if(u.protocol!=='https:')return;const a=el('a',s[0]);a.href=u.href;a.target='_blank';a.rel='noopener noreferrer';if(i)out.append(document.createTextNode(' · '));out.append(a)}catch{}});return out;
}
function style(r,chosen){
 const c=chosen?'#e3ad16':color[r.category]||'#366f79';
 return {color:chosen?'#765400':c,fillColor:c,fillOpacity:chosen?.86:.67,weight:chosen?3:1.3};
}
function highlight(id){
 if(sel&&layers.has(sel)){const {layer,r}=layers.get(sel);layer.setStyle(style(r,false));layer.setRadius?.(6)}
 sel=id;if(id&&layers.has(id)){const {layer,r}=layers.get(id);layer.setStyle(style(r,true));layer.setRadius?.(9);if(layer._renderer&&layer._renderer._bringToFront)layer.bringToFront()}
}
const nationalView=()=>map.fitBounds([[33.0,124.65],[38.65,131.35]],{padding:[10,10],maxZoom:7});
function pointRadius(){
 const z=map?map.getZoom():7;
 if(z>=11)return 6;
 if(z>=9)return 5;
 return visible.length>1200?3.2:visible.length>600?4.4:6;
}
function renderMap(){
 if(!map)return;map.closePopup();sel=null;markers.clearLayers();layers.clear();
 const rad=pointRadius();
 visible.forEach(r=>{
   const g=shapes.get(r.id);let layer;
   if(g)layer=L.geoJSON(g,{style:style(r,false)});
   else if(r.point)layer=L.circleMarker(r.point,{...style(r,false),radius:rad,renderer:pointRenderer});
   if(!layer)return;
   layer.addTo(markers).bindTooltip(el('span',r.name)).bindPopup(()=>memo(r),{maxWidth:310});
   layer.on('popupopen',()=>highlight(r.id));layer.on('popupclose',()=>{if(sel===r.id)highlight(null)});
   layers.set(r.id,{layer,r});
 });
}
function locate(id){
 setView('map');requestAnimationFrame(()=>{const y=layers.get(id);if(!map||!y)return;
 const {layer}=y;if(layer.getBounds)map.fitBounds(layer.getBounds(),{maxZoom:14,padding:[40,40]});
 else map.setView(layer.getLatLng(),13);layer.openPopup();});
}
function renderList(){
 const how=$('order').value, g=[...visible];g.sort((a,b)=>how==='area'?(b.area??-1)-(a.area??-1):how==='old'?(a.year??Infinity)-(b.year??Infinity):how==='new'?(b.year??-1)-(a.year??-1):a.name.localeCompare(b.name,'ko'));
 $('rows').replaceChildren();g.slice(0,cap).forEach(r=>{const d=el('details',null,'record'),head=el('summary',r.name);head.append(el('span',r.category+' · '+[r.province,...values(r,'city')].filter(Boolean).join(' ')));d.append(head,memo(r));if(shapes.has(r.id)||r.point){const a=el('button','지도에서 보기');a.addEventListener('click',()=>locate(r.id));d.append(a)}$('rows').append(d)});
 if(!g.length)$('rows').append(el('p','조건에 맞는 사업이 없습니다. 검색어나 필터를 바꿔보세요.','notes'));$('more').hidden=g.length<=cap;
}
function refresh(reset=true){
 if(reset)cap=45;visible=rows.filter(matches);const mapped=visible.filter(r=>shapes.has(r.id)||r.point).length;
 const umbrella=visible.filter(r=>r.scope==='권역 개요').length; $('count').textContent='사업·지구 '+num.format(visible.length-umbrella)+'건'+(umbrella?' · 권역 개요 '+umbrella+'건':'')+' / 전체 기록 '+num.format(rows.length)+'건';
 $('countMap').textContent='지구계 '+visible.filter(r=>shapes.has(r.id)).length+'건 · 위치점 '+(mapped-visible.filter(r=>shapes.has(r.id)).length)+'건 · 위치 미확인 '+(visible.length-mapped)+'건';
 if(view==='map')renderMap();if(view==='catalog')renderList();
}
function setView(v,hash=true){
 if(!labels[v])v='map';view=v;['map','catalog','sources'].forEach(k=>$(k+'View').hidden=k!==v);
 [$('title').textContent,$('subtitle').textContent]=labels[v];$('finder').hidden=v==='sources';$('all').hidden=v!=='map';
 document.querySelectorAll('nav [data-view]').forEach(b=>b.dataset.view===v?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current'));
 if(hash&&location.hash!=='#'+v)history.replaceState(null,'','#'+v);refresh(false);if(v==='map'&&map)requestAnimationFrame(()=>map.invalidateSize());
}
function validateGeometry(g){
 if(!g||!['Polygon','MultiPolygon'].includes(g.type))return false;
 const ring=a=>Array.isArray(a)&&a.length>=4&&a.every(p=>Array.isArray(p)&&Number.isFinite(p[0])&&Number.isFinite(p[1])&&p[0]>=123&&p[0]<=133&&p[1]>=31&&p[1]<=40)&&a[0][0]===a.at(-1)[0]&&a[0][1]===a.at(-1)[1];
 const poly=a=>Array.isArray(a)&&a.length>0&&a.every(ring);
 return g.type==='Polygon'?poly(g.coordinates):Array.isArray(g.coordinates)&&g.coordinates.length>0&&g.coordinates.every(poly);
}
function acceptBoundary(f){
 const id=f?.properties?.atlas_id;
 if(!rows.some(r=>r.id===id)||!validateGeometry(f.geometry))return false;
 const previous=shapes.get(id);if(!previous)shapes.set(id,f.geometry);
 else{const multi=g=>g.type==='Polygon'?[g.coordinates]:g.coordinates;shapes.set(id,{type:'MultiPolygon',coordinates:[...multi(previous),...multi(f.geometry)]})}return true;
}
$('import').addEventListener('change',async e=>{try{
 const file=e.target.files[0];if(!file)return;if(file.size>20*1024*1024)throw Error('20MB 이하 파일만 열 수 있습니다.');
 const data=JSON.parse(await file.text());if(data.type!=='FeatureCollection'||!Array.isArray(data.features))throw Error('FeatureCollection 형식이 필요합니다.');
 const ids=new Set();let skipped=0;
 for(const f of data.features){if(rows.some(r=>r.id===f?.properties?.atlas_id)&&validateGeometry(f.geometry)){const id=f.properties.atlas_id;if(!ids.has(id))shapes.delete(id);acceptBoundary(f);ids.add(id)}else skipped++}
 $('importMsg').textContent='연결 '+ids.size+'개 사업 · 제외 '+skipped+'개 도형. ID, 좌표계와 Polygon 형식을 확인하세요.';
 option('shape',rows);refresh();
 }catch(err){$('importMsg').textContent='불러오지 못했습니다: '+err.message}finally{e.target.value=''}});
function addAdminOverlay(){
  const pane=map.createPane('adminPane');pane.style.zIndex='370';pane.style.pointerEvents='none';
  const layers={}, requested=new Set(); const control=$('adminToggle');
  const refreshAdmin=()=>{
    const z=map.getZoom();
    if(control.checked){load('sido','province'); if(z>=9)load('sgg','district')}
    for(const [name,layer] of Object.entries(layers)){
      const enabled=control.checked && (name==='provinceLabels'?z<9:name==='districtLines'?z>=9:name==='districtLabels'?z>=10:true);
      if(enabled&&!map.hasLayer(layer))layer.addTo(map);
      else if(!enabled&&map.hasLayer(layer))map.removeLayer(layer);
    }
  };
  function load(code,key){
    if(requested.has(code))return; requested.add(code);
    Promise.resolve(window['__ATLAS_ADMIN_'+code.toUpperCase()+'__']).then(d=>{if(!d)throw Error();
      const province=key==='province';
      const style=province?{color:'#3a655c',weight:1.55,opacity:.9}:{color:'#586577',weight:1.25,opacity:.78,dashArray:'4 5'};
      layers[key+'Lines']=L.geoJSON(d.lines,{interactive:false,pane:'adminPane',style});
      layers[key+'Labels']=L.layerGroup(d.labels.map(t=>L.marker(t.point,{pane:'adminPane',interactive:false,keyboard:false,icon:L.divIcon({className:'atlas-admin-label '+key,html:el('span',t.name),iconSize:[0,0]})})));
      refreshAdmin();
    }).catch(()=>{control.title='일부 행정구역 경계를 불러오지 못했습니다.'});
  }
  control.addEventListener('change',refreshAdmin);
  map.on('zoomend',refreshAdmin);
  refreshAdmin();
  map.attributionControl.addAttribution('<a href="https://github.com/vuski/admdongkor/tree/master/ver20261001" title="SGIS 공공누리 1유형 · 가공 admdongkor CC BY 4.0">SGIS · admdongkor (2026.10.1)</a>');
}
async function start(){
 try{
 const data=window.__ATLAS_PROJECTS__;if(!data)throw Error('사업 자료를 열지 못했습니다.');
 rows=data.projects;rangeInfo=data.coverage;
 (data.boundaries||[]).forEach(acceptBoundary);
 for(const [k,name] of finder){const l=el('label',name);const d=el('select');d.id='f-'+k;l.append(d);$('filters').append(l);opts[k]=d;option(k,rows);
 d.addEventListener('change',()=>{if(k==='province'){opts.city.value='';option('city',rows.filter(r=>!d.value||values(r,'province').includes(d.value)))}refresh();})}
 document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>setView(b.dataset.view)));
 window.addEventListener('hashchange',()=>setView(location.hash.slice(1),false));
 $('reset').addEventListener('click',()=>{$('q').value='';for(const d of Object.values(opts))d.value='';option('city',rows);refresh();if(map)nationalView()});
 $('q').addEventListener('input',()=>refresh());$('order').addEventListener('change',()=>renderList());$('more').addEventListener('click',()=>{cap+=45;renderList()});
 const specific=rows.filter(r=>r.scope!=='권역 개요'); $('coverage').append(el('p','사업·지구 '+num.format(specific.length)+'건 · 권역 개요 '+(rows.length-specific.length)+'건')); $('coverage').append(el('p',cat.map(c=>c+' '+specific.filter(r=>r.category===c).length+'건').join(' · ')));
 for(const item of rangeInfo.notes||[])$('coverage').append(el('p',item));
 if(window.L){
 map=L.map('map',{maxBounds:[[31,122],[41,134]],minZoom:6,maxZoom:18,scrollWheelZoom:true,preferCanvas:false}).setView([36.15,127.8],7);
 pointRenderer=L.canvas({padding:0.5});
 nationalView(); map.attributionControl.setPrefix(false);markers=L.layerGroup().addTo(map);
 map.on('zoomend',()=>{if(view!=='map')return;const rad=pointRadius();for(const {layer} of layers.values())if(layer.setRadius)layer.setRadius(rad)});
 const national=L.layerGroup().addTo(map);
 const background=map.createPane('outlinePane');background.style.zIndex='250';background.style.pointerEvents='none';
 try{const b=window.__ATLAS_BASE__;if(!b)throw Error();L.geoJSON(b,{pane:'outlinePane',interactive:false,style:{color:'#86a699',weight:1,fillColor:'#f0f6ed',fillOpacity:1}}).addTo(national);map.attributionControl.addAttribution(rangeInfo.base||'대한민국 참조 지도')}catch{}
 addAdminOverlay();
 const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{minZoom:6,maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'});
 L.control.layers({'전국 윤곽':national,'상세 배경지도':tiles},{},{position:'topright'}).addTo(map);
 L.control.scale({imperial:false}).addTo(map);
 }else{$('adminToggle').disabled=true;$('map').hidden=true;$('mapFallback').hidden=false;$('mapFallback').textContent='지도를 불러오지 못했습니다. 사업 검색은 사용할 수 있습니다.'}
 setView(location.hash.slice(1)||'map',false);
 }catch(err){$('countMap').textContent='오류: '+err.message}
}
start();
