<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>JoeZ EPUB Writer — 離線電子書編輯器</title>
<style>
:root{--bg:#f2f4f6;--sf:#fff;--ink:#1d2433;--mu:#5f6b7a;--ln:#d9dee5;--ac:#0f6b6b;--as:#e3f1f1;--er:#b3261e;--ok:#1b7a43;--wn:#9a6700;--ok-bg:#e8f6ee;--wn-bg:#fff4d6;--er-bg:#fdecec;--pv-bd:#20242c}
body.th-sepia{--bg:#efe8dc;--sf:#f8f3e9;--ink:#2b241d;--mu:#6e6254;--ln:#d8cebe;--ac:#7c4d25;--as:#e5d8c5;--er:#a6261e;--ok:#25693d;--wn:#8a5a00;--ok-bg:#dfeee2;--wn-bg:#f4e6c3;--er-bg:#f6dcd9;--pv-bd:#4a3f35}
body.th-dark{--bg:#12151a;--sf:#1a1f27;--ink:#e8edf5;--mu:#9aa6b8;--ln:#2b3340;--ac:#2dd4bf;--as:#132e2c;--er:#f87171;--ok:#4ade80;--wn:#fbbf24;--ok-bg:rgba(74,222,128,.14);--wn-bg:rgba(251,191,36,.14);--er-bg:rgba(248,113,113,.14);--pv-bd:#374151}
body.th-teal{--bg:#0f171a;--sf:#162126;--ink:#e6f0f0;--mu:#8da3a8;--ln:#24353c;--ac:#26a69a;--as:#132b29;--er:#f87171;--ok:#4ade80;--wn:#fbbf24;--ok-bg:rgba(74,222,128,.14);--wn-bg:rgba(251,191,36,.14);--er-bg:rgba(248,113,113,.14);--pv-bd:#2e444d}
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{background:var(--bg);color:var(--ink);font:14px/1.55 "PingFang TC","Noto Sans TC","Microsoft JhengHei",system-ui,sans-serif;transition:background-color .15s,color .15s}
header{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;padding:8px 14px;background:var(--sf);border-bottom:1px solid var(--ln);position:sticky;top:0;z-index:5}
header b{font-size:16px}#bt{background:var(--as);color:var(--ac);padding:2px 10px;border-radius:99px;font-weight:600;max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#saved{color:var(--mu);font-size:12px}
nav{display:flex;gap:2px;flex-wrap:wrap;margin-left:auto}
nav button{border:0;background:none;padding:6px 12px;border-radius:6px;font:inherit;font-weight:600;color:var(--mu);cursor:pointer}
nav button.on{background:var(--ac);color:var(--sf)}
#app{display:grid;grid-template-columns:260px minmax(0,1fr);min-height:calc(100vh - 50px)}
aside{background:var(--sf);border-right:1px solid var(--ln);padding:12px;overflow:auto}
main{padding:18px 22px 60px;max-width:1100px;width:100%}
.btn{border:1px solid var(--ln);background:var(--sf);color:var(--ink);padding:5px 11px;border-radius:6px;font:inherit;font-weight:600;cursor:pointer}
.btn:hover{background:var(--bg)}.btn.p{background:var(--ac);border-color:var(--ac);color:var(--sf)}.btn.d{color:var(--er)}.btn.s{padding:2px 7px;font-size:12px}
.ch{display:flex;gap:6px;align-items:center;padding:6px 8px;border:1px solid var(--ln);border-radius:6px;margin-bottom:5px;cursor:pointer}
.ch.on{border-color:var(--ac);background:var(--as)}.ch div{flex:1;min-width:0}
.ch .t{font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ch .m{font-size:11px;color:var(--mu)}
.tab{display:none}.tab.on{display:block}
.card{background:var(--sf);border:1px solid var(--ln);border-radius:8px;padding:14px 16px;margin-bottom:14px}
.card h3{margin:0 0 10px;font-size:15px}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px 14px}
label{display:flex;flex-direction:column;gap:3px;font-weight:600;font-size:13px}
input[type=text],select,textarea{width:100%;border:1px solid var(--ln);border-radius:6px;padding:7px 9px;font:inherit;font-weight:400;background:var(--sf);color:var(--ink)}
input:focus,select:focus,textarea:focus{outline:2px solid var(--ac);outline-offset:-1px}
textarea{resize:vertical;min-height:90px}
#cbody{min-height:420px;font:16px/1.9 "Noto Serif TC","PMingLiU","Songti TC",serif}
.hint{font-size:12px;color:var(--mu);font-weight:400}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:10px}
.chk{flex-direction:row;align-items:center;gap:6px;font-weight:400}
.thumb{height:90px;background:var(--bg);border-radius:6px;display:flex;align-items:center;justify-content:center;overflow:hidden;color:var(--mu);font-size:12px;text-align:center;padding:4px}
.thumb img{max-width:100%;max-height:100%}
#pv{display:block;margin:0 auto;border:12px solid var(--pv-bd);border-radius:20px;background:#fff}
.ck{padding:6px 10px;border-radius:6px;margin-bottom:5px}.ck.ok{background:var(--ok-bg);color:var(--ok)}.ck.wn{background:var(--wn-bg);color:var(--wn)}.ck.er{background:var(--er-bg);color:var(--er)}
pre#log{background:var(--bg);padding:10px;border-radius:6px;max-height:220px;overflow:auto;white-space:pre-wrap;margin:8px 0 0}
#log .dh{font-weight:700;margin-top:8px}#log .dl{background:var(--er-bg);padding:1px 4px}#log .ad{background:var(--ok-bg);padding:1px 4px}#log mark{color:inherit;border-radius:2px;font-weight:700}#log mark.dl{background:rgba(179,38,30,.35)}#log mark.ad{background:rgba(27,122,67,.35)}
#toast{position:fixed;right:18px;bottom:18px;background:#1d2433;color:#fff;padding:9px 15px;border-radius:6px;opacity:0;transition:.2s;pointer-events:none;z-index:9}#toast.on{opacity:1}
body.th-dark #toast,body.th-teal #toast{background:#26303d;border:1px solid var(--ln)}
#drop{border:2px dashed var(--ln);border-radius:8px;padding:16px;text-align:center;color:var(--mu)}#drop.hot{border-color:var(--ac);background:var(--as)}
@media(max-width:860px){#app{grid-template-columns:1fr}aside{border-right:0;border-bottom:1px solid var(--ln);max-height:210px}nav{margin-left:0}}
</style>
</head>
<body>
<header>
<b>JoeZ EPUB Writer</b><span id="bt">未命名作品</span><span id="saved"></span><button class="btn s" id="themeBtn" title="循環切換介面配色（原始／淺褐／深灰／青墨）">配色：原始</button><span id="bk"></span>
<nav id="nav">
<button data-t="meta" class="on">書籍資訊</button><button data-t="chap">章節編輯</button><button data-t="fix">文字整理</button><button data-t="prev">預覽</button><button data-t="out">檢查與匯出</button>
</nav>
</header>
<div id="app">
<aside>
<div class="row"><button class="btn p s" id="addCh">+ 新增章節</button><button class="btn s d" id="delCh" title="刪除目前選取的章節">− 刪除章節</button></div>
<div id="list"></div>
</aside>
<main>
<section class="tab on" id="t-meta">
<div class="card"><h3>匯入</h3>
<div id="drop">把整個資料夾的檔案拖進來（.txt .html .docx .epub 章節、.zip 原稿資料夾、同名圖片與 .ini、metadata.ini、封面、字型）<br><label style="display:inline-block;margin-top:8px"><span class="btn">選擇檔案</span><input type="file" id="fImp" multiple hidden></label>
</div>
<p class="hint">.docx 會自動轉成純文字章節（整本 Word 內若有兩個以上「標題 1」，會依標題拆成多章，匯入前先列出清單讓你確認）；.epub 會拆回章節、圖片與書目資訊。</p></div>
<div class="card"><h3>書目與版權</h3><div class="g" id="fields"></div>
<label style="margin-top:10px">故事簡介（一行一段）<textarea id="summary" style="min-height:130px"></textarea></label></div>
<div class="card"><h3>圖片與字型</h3><div class="g" id="assets"></div>
<p class="hint">字型請選 .woff / .woff2 / .otf / .ttf。要縮小字型體積，請用「檢查與匯出」匯出 chars.txt，交給 subset_font_from_txt.py 子集化後再載入。</p></div>
<div class="card"><h3>排版選項</h3><div class="g">
<label>目錄頁位置<select id="oToc"><option value="after_front_matter">封面、書名頁、版權頁之後</option><option value="front">最前面</option><option value="end">全書最後</option><option value="none">不做書中目錄頁</option></select></label>
<label>直排英文方向<select id="oLat"><option value="rotate">一律橫躺（轉向）</option><option value="upright">一律直立</option><option value="fullwidth">轉全形</option></select></label>
<label>直排純數字「直中橫」最多位數<input type="text" id="oTcy"></label></div></div>
</section>

<section class="tab" id="t-chap">
<div class="row"><b id="cstat"></b><span style="flex:1"></span><button class="btn s" id="cPrev">上一章</button><button class="btn s" id="cNext">下一章</button><button class="btn s d" id="cDel">刪除此章</button></div>
<div class="card"><div class="g"><label>章節標題<input type="text" id="ctitle"></label>
<label>類型<select id="ckind"><option value="preface">序章 / 前言</option><option value="chapter">正文章節</option><option value="side">番外 / 外傳</option><option value="epilogue">後記 / 跋</option></select></label></div></div>
<div class="card"><div class="row"><button class="btn s" data-w="b"><b>B</b> 粗體</button><button class="btn s" data-w="i"><i>I</i> 斜體</button><button class="btn s" data-w="code">code</button><button class="btn s" id="cBlank">整理多餘空行</button><span class="hint">每一行是一個段落；空行 = 場景分隔。</span></div>
<textarea id="cbody"></textarea></div>
<div class="card"><h3>本章插圖（對應同名圖片與 .ini）</h3><div class="g"><div><div class="thumb" id="cthumb"></div>
<div class="row" style="margin-top:6px"><label style="display:inline-block"><span class="btn s">選圖</span><input type="file" accept="image/png,image/jpeg" id="cimg" hidden></label><button class="btn s" id="cimgX">移除</button></div></div>
<label>無障礙替代文字（.ini 首行）<textarea id="calt" style="min-height:90px"></textarea><span class="hint">留白 = 裝飾圖（alt="" role="presentation"）</span></label></div></div>
</section>

<section class="tab" id="t-fix">
<div class="card"><h3>文字整理</h3>
<div class="row" id="fixopts"></div>
<div class="row"><label style="flex-direction:row;align-items:center;gap:6px">範圍<select id="fScope" style="width:auto"><option value="cur">目前章節</option><option value="all">全部章節與簡介</option></select></label>
<button class="btn" id="fPrev">預覽差異</button><button class="btn p" id="fRun">套用整理</button><button class="btn" id="fUndo">復原上一次</button></div>
<label>用語對照表（空白或換行分隔，格式：舊詞=新詞；可自行增刪）<textarea id="fTerms" style="min-height:160px"></textarea></label>
<pre id="log">尚未執行。</pre></div>
</section>

<section class="tab" id="t-prev">
<div class="row"><label class="chk">排版<select id="pMode" style="width:auto"><option value="hor">橫排</option><option value="ver">直排</option></select></label>
<label class="chk">頁面<select id="pPage" style="width:auto"></select></label>
<label class="chk">裝置<select id="pDev" style="width:auto"><option value="390x760">iPhone</option><option value="600x800">iPad / Kobo</option><option value="450x600">6 吋電子紙</option></select></label></div>
<iframe id="pv" width="390" height="760"></iframe>
</section>

<section class="tab" id="t-out">
<div class="card"><h3>檢查</h3><div class="row"><button class="btn p" id="oCheck">執行檢查</button><span class="hint" id="oChars"></span></div><div id="checks"></div></div>
<div class="card"><h3>匯出</h3><div class="row">
<button class="btn p" data-x="epub-hor">EPUB 橫版</button><button class="btn p" data-x="epub-ver">EPUB 直版</button><button class="btn" data-x="epub-both">兩種都下載</button>
<button class="btn" data-x="docx">Word（.docx）</button><button class="btn" data-x="folder">原稿資料夾 .zip</button><button class="btn" data-x="ini">metadata.ini</button><button class="btn" data-x="chars">chars.txt（字型子集用）</button></div>
<p class="hint">「原稿資料夾 .zip」內含 metadata.ini、各章 .txt、插圖與 .ini、封面、字型，可搭配 subset_font_from_txt.py 使用產出子集化字體woff檔。</p>
<p class="hint" style="color:var(--wn)">⚠ 本工具的檢查不等於正式驗證。EPUB 上架（Pubu、Readmoo、Kobo、Apple Books）前，請務必再用 EPUBCheck 驗證。</p></div>
<div class="card"><h3>檢查範圍說明</h3>
<p style="margin:0 0 8px"><b>✔ 本工具有檢查：</b>書名是否填寫、ISBN 位數與檢查碼（10 / 13 碼）、有無封面 / 簡介 / 內嵌字型、空白章節與重複標題、插圖是否缺替代文字、標籤未關閉（自動補齊並提醒）、所有 XHTML / OPF / NCX 是否為合法 XML，以及規格預檢（manifest 與實際檔案是否一致、id 是否重複、spine 引用、必要書目欄位、內部連結與圖片 / 字型路徑、mimetype 位置）。</p>
<p style="margin:0"><b>✖ 本工具沒有檢查：</b>EPUB 規格完整驗證（nav 內容規則、XHTML 內容模型、CSS 屬性合法性等）、圖片尺寸與格式限制、字型是否涵蓋全部用字、各書店各自的審核規則。這些請交給 EPUBCheck 與各平台的上架預檢。</p></div>
<div class="card"><h3>EPUBCheck 正式驗證流程</h3>
<p class="hint" style="margin:0 0 8px">EPUBCheck 是 Java 程式，無法在瀏覽器內執行，所以本工具只能做「預檢」，不能取代它。</p>
<ol style="margin:0 0 8px;padding-left:20px"><li>在上方匯出 EPUB（橫版、直版各自驗證）。</li><li>安裝 Java 11 以上，並從 W3C EPUBCheck 的 GitHub Releases 頁下載 epubcheck 壓縮檔解壓縮。</li><li>在終端機進入該資料夾，執行下方指令。</li><li>結果須為 0 errors；warnings 請逐項確認後再上架。</li></ol>
<textarea id="ecCmd" readonly style="min-height:56px;font-family:monospace"></textarea><div class="row" style="margin-top:6px"><button class="btn" id="ecCopy">複製指令</button><span class="hint">指令中的檔名會跟著書名更新；路徑請依你的實際位置調整。</span></div></div>
<div class="card"><h3>危險操作</h3><div class="row"><button class="btn d" id="clearData" title="清空目前所有編輯資料，但不關閉視窗">資料清除</button><button class="btn d" id="quitNoSave" title="清除暫存並離開，不保留這次的編輯">關閉不存檔離開</button></div>
<p class="hint">兩個動作都會先顯示上次備份時間，並需要連續確認兩次。備份＝匯出「原稿資料夾 .zip」（可再拖回工具匯入）。</p></div>
</section>
</main>
</div>
<div id="toast"></div>
<script>
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const enc=new TextEncoder(),dec=new TextDecoder('utf-8'),U8=s=>enc.encode(s);
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const ex=n=>(String(n).match(/\.\w+$/)||[''])[0].toLowerCase(),stemOf=n=>String(n).replace(/\.[^.]+$/,''),safe=s=>String(s||'book').replace(/[\\/:*?"<>|]/g,'_');
const MIME={'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.woff':'font/woff','.woff2':'font/woff2','.otf':'application/vnd.ms-opentype','.ttf':'application/font-sfnt','.css':'text/css'};
const mime=n=>MIME[ex(n)]||'application/octet-stream';
const FM={'.woff':['font/woff','woff'],'.woff2':['font/woff2','woff2'],'.otf':['application/vnd.ms-opentype','opentype'],'.ttf':['application/font-sfnt','truetype']};
function toast(m,ms=2600){const t=$('#toast');t.textContent=m;t.classList.add('on');clearTimeout(toast.t);toast.t=setTimeout(()=>t.classList.remove('on'),ms)}
function dl(name,data){const b=data instanceof Blob?data:new Blob([data],{type:'text/plain;charset=utf-8'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}

/* ===== 狀態 ===== */
const FIELDS=[['title','書名'],['author','作者'],['publisher','出版者'],['pubDate','出版日期（預設為下個月，格式 YYYY-MM）'],['version','版次'],['price','定價'],['isbn','ISBN'],['language','語系（zh-TW / ja / en）'],['series','系列名稱'],['seriesPos','系列序號'],['address','出版者地址'],['contact','聯絡資訊'],['copyright','版權宣告（第二行；{YEAR} 會自動換成出版年）'],['fontName','字型名稱（選填）'],['fontLicense','字型授權（選填）'],['subjects','主題（逗號分隔）']];
const ASSETS=[['cover','封面圖 cover'],['titleLogo','書名頁 Logo'],['pubLogo','版權頁 Logo'],['bg','底圖 background'],['fontR','內嵌字型：一般體'],['fontB','內嵌字型：粗體']];
const FIXOPTS=[['terms','用語轉換'],['simile','「猶如」隨機替換'],['star','移除 **'],['quote','引號轉「」『』'],['punct','中文後標點全形'],['space','中英間去空格'],['dots','... → ……、-- → ——'],['era','日本年號去空格']];
const THEMES=[['','原始'],['th-sepia','淺褐'],['th-dark','深灰'],['th-teal','青墨']];
const WEEK='一二三四五六日',TERMS0=[...[...WEEK].map(d=>`周${d}=週${d}`),'下周=下週','上周=上週','隔周=隔週','幾周=幾週',...[...'一二三四五六七八九十'].map(d=>`${d}周=${d}週`),'每周=每週',
'裏=裡','甚麼=什麼','建櫻=建桜','沈默=沉默','沈重=沉重','沈入=沉入','沈澱=沉澱','深沈=深沉','人工智能=人工智慧','接口=介面','代碼=程式碼','程序=程式','數據=資料','信息=資訊','屏幕=螢幕','網絡=網路','影音=影片','打印=列印','激活=啟動','數碼=數位','優化=最佳化','內核=核心','概率=機率','性能=效能','在線=線上','項目=專案','運行=運作','登錄=登入','映射管=映像管','循環泵=循環幫浦','剪貼板=剪貼簿','运轉=運轉','规定=規定','摩托車=機車','地鐵=地下鐵','啥=什麼','剥落=剝落','性價比=CP值','咱=我們','土豪式=暴發戶式','賬單=帳單','塑料凳=塑膠凳','隨着=隨著','端着=端著','挣扎=掙扎','抠=摳','丧禮=喪禮','合同=合約','質量=品質','複盤=檢討','立馬=立刻','打車=搭計程車','套路=招數','塑料=塑膠'].join('\n');
const COPY0='Copyright © {YEAR} WEN YAO. All rights reserved.',COPY_OLD='Copyright © 2026 WEN YAO. All rights reserved.';
const fixMeta=m=>{if(m.copyright===COPY_OLD)m.copyright=COPY0;return m};
const yearOf=()=>{const y=((S.meta.pubDate||'').match(/(\d{4})/)||[])[1];return y||String(new Date().getFullYear())};
const cpy=()=>(S.meta.copyright||'').split('{YEAR}').join(yearOf());
const nextMonth=()=>{const d=new Date(2000,0,1);const n=new Date();d.setFullYear(n.getFullYear(),n.getMonth()+1,1);return`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`};
const newMeta=()=>({title:'',author:'',publisher:'',pubDate:nextMonth(),version:'第一版',price:'210',isbn:'',language:'zh-TW',series:'',seriesPos:'',address:'',contact:'',copyright:COPY0,fontName:'',fontLicense:'',subjects:'',summary:''});
const newCh=(o={})=>({id:'c'+Date.now().toString(36)+Math.random().toString(36).slice(2,6),kind:'chapter',title:'',body:'',num:null,stem:'',img:null,alt:'',...o});
let S={meta:newMeta(),chapters:[newCh({title:'第1章'})],assets:{},opts:{toc:'after_front_matter',latin:'rotate',tcy:4},fix:Object.fromEntries(FIXOPTS.map(([k])=>[k,true])),terms:TERMS0,cur:null,theme:0};
S.cur=S.chapters[0].id;let UNDO=null;
const cur=()=>S.chapters.find(c=>c.id===S.cur)||S.chapters[0];

/* ===== 暫存（IndexedDB，離線可用） ===== */
const idb=()=>new Promise((ok,no)=>{const r=indexedDB.open('epub_studio2',1);r.onupgradeneeded=()=>r.result.createObjectStore('p');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});
let svT,NOSAVE=false;function save(){if(NOSAVE)return;clearTimeout(svT);$('#saved').textContent='編輯中…';svT=setTimeout(async()=>{try{const db=await idb();db.transaction('p','readwrite').objectStore('p').put(S,'cur');$('#saved').textContent='已自動暫存'}catch(e){$('#saved').textContent='無法暫存（請記得匯出原稿資料夾 .zip）'}},500)}
async function loadSaved(){try{const db=await idb();return await new Promise(r=>{const q=db.transaction('p').objectStore('p').get('cur');q.onsuccess=()=>r(q.result);q.onerror=()=>r(null)})}catch(e){return null}}

/* ===== ZIP 讀寫（無外部套件；讀取支援 deflate） ===== */
const CT=(()=>{const t=[];for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
const crc32=b=>{let c=-1;for(let i=0;i<b.length;i++)c=CT[(c^b[i])&255]^(c>>>8);return(c^-1)>>>0};
function zipWrite(files){const parts=[],cd=[];let off=0,cds=0;
for(const f of files){const nm=U8(f.name),d=f.data,crc=crc32(d);
const h=new DataView(new ArrayBuffer(30));h.setUint32(0,0x04034b50,true);h.setUint16(4,20,true);h.setUint16(6,0x0800,true);h.setUint16(12,0x21,true);h.setUint32(14,crc,true);h.setUint32(18,d.length,true);h.setUint32(22,d.length,true);h.setUint16(26,nm.length,true);
parts.push(h,nm,d);
const c=new DataView(new ArrayBuffer(46));c.setUint32(0,0x02014b50,true);c.setUint16(4,20,true);c.setUint16(6,20,true);c.setUint16(8,0x0800,true);c.setUint16(14,0x21,true);c.setUint32(16,crc,true);c.setUint32(20,d.length,true);c.setUint32(24,d.length,true);c.setUint16(28,nm.length,true);c.setUint32(42,off,true);
cd.push(c,nm);cds+=46+nm.length;off+=30+nm.length+d.length}
const e=new DataView(new ArrayBuffer(22));e.setUint32(0,0x06054b50,true);e.setUint16(8,files.length,true);e.setUint16(10,files.length,true);e.setUint32(12,cds,true);e.setUint32(16,off,true);
return new Blob([...parts,...cd,e],{type:'application/zip'})}
async function zipRead(buf){const b=buf instanceof Uint8Array?buf:new Uint8Array(buf),v=new DataView(b.buffer,b.byteOffset,b.byteLength);let e=b.length-22;
while(e>=0&&v.getUint32(e,true)!==0x06054b50)e--;if(e<0)throw Error('不是有效的 ZIP / EPUB / DOCX 檔');
const n=v.getUint16(e+10,true);let p=v.getUint32(e+16,true);if(n===0xFFFF||p===0xFFFFFFFF)throw Error('此檔案使用 ZIP64 格式，本工具尚不支援');const z={};
for(let i=0;i<n;i++){const m=v.getUint16(p+10,true),cs=v.getUint32(p+20,true),nl=v.getUint16(p+28,true),xl=v.getUint16(p+30,true),cl=v.getUint16(p+32,true),lo=v.getUint32(p+42,true);
const nb=b.subarray(p+46,p+46+nl);let name;if(v.getUint16(p+8,true)&0x800)name=dec.decode(nb);else{try{name=new TextDecoder('utf-8',{fatal:true}).decode(nb)}catch{try{name=new TextDecoder('big5').decode(nb)}catch{name=dec.decode(nb)}}}p+=46+nl+xl+cl;const ds=lo+30+v.getUint16(lo+26,true)+v.getUint16(lo+28,true);
if(!name.endsWith('/'))z[name]={m,d:b.subarray(ds,ds+cs)}}return z}
async function zget(en){if(!en)return null;if(en.m===0)return en.d;const s=new Blob([en.d]).stream().pipeThrough(new DecompressionStream('deflate-raw'));return new Uint8Array(await new Response(s).arrayBuffer())}
const ztext=async(z,n)=>z[n]?dec.decode(await zget(z[n])):null;
function decText(b){let s;try{s=new TextDecoder('utf-8',{fatal:true}).decode(b)}catch{try{s=new TextDecoder('big5').decode(b)}catch{s=dec.decode(b)}}return s.replace(/^\uFEFF/,'')}

/* ===== TXT / HTML 內文標記 → 合法 XHTML（移植自 txt2epub_unified.py） ===== */
const INL=new Set('b strong i em u s code kbd samp sub sup small mark ruby rt rp'.split(' '));
const TAG=/<(\/?)([A-Za-z][A-Za-z0-9]*)\b[^<>]*?(\/?)>/g;
const escT=t=>t.replace(/&(?!(?:#\d+|#[xX][0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]*);)/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
function inline(line,open){const st=[...open],out=st.map(t=>`<${t}>`);let pos=0,m;TAG.lastIndex=0;
while((m=TAG.exec(line))){out.push(escT(line.slice(pos,m.index)));pos=TAG.lastIndex;const cl=m[1]==='/',nm=m[2].toLowerCase(),sc=m[3]==='/';
if(nm==='br'){if(!cl)out.push('<br/>')}
else if(INL.has(nm)){if(sc)continue;if(!cl){st.push(nm);out.push(`<${nm}>`)}
else if(st.includes(nm)){const i=st.lastIndexOf(nm),ab=st.slice(i+1);out.push(...[...ab].reverse().map(t=>`</${t}>`),`</${nm}>`,...ab.map(t=>`<${t}>`));st.splice(i,1)}}}
out.push(escT(line.slice(pos)));out.push(...[...st].reverse().map(t=>`</${t}>`));return[out.join(''),st]}
const trimBr=s=>s.replace(/^((?:<\w+>)*)(?:\s*<br\/>)+/,'$1').replace(/(?:<br\/>\s*)+((?:<\/\w+>)*)$/,'$1');
const LW="[A-Za-z0-9]+(?:[’'\\-./_][A-Za-z0-9]+)*",LI=`[(\\[{"“‘']*${LW}[)\\]}"”’']*[.,!?;:]*`,LP=`${LI}(?:[ \\u00a0]+(?:&amp;[ \\u00a0]+)?${LI})*`;
const LTOK=new RegExp(`(&#?\\w+;)|(<[^>]*>)|(${LP})`,'g');
function wrapLatin(t){const o=S.opts;return t.replace(LTOK,(m,a,b,c)=>{if(a||b)return m;
if(!/[A-Za-z]/.test(c)&&o.tcy>0&&new RegExp(`^\\d{1,${o.tcy}}$`).test(c))return`<span class="tcy">${c}</span>`;
if(o.latin==='upright')return`<span class="latin-upright">${c}</span>`;
if(o.latin==='fullwidth')return`<span class="lat">${c.replace(/&#?\w+;|[^&]+|&/g,x=>x[0]==='&'?x:[...x].map(ch=>/[A-Za-z0-9]/.test(ch)?String.fromCharCode(ch.charCodeAt(0)+0xFEE0):({'.':'．','-':'－',"'":'＇'}[ch]||ch)).join(''))}</span>`;
return`<span class="latin-rotate">${c}</span>`})}
const fixV=(t,v)=>v?wrapLatin(t.replace(/……|…/g,'︙').replace(/──|—/g,m=>m==='──'?'︱︱':'︱')):t;
const SB='<p class="scene-break">&#160;</p>\n';
function renderLines(lines,vert,label,W){const out=[];let open=[],lb=false;
const warn=n=>W.push(`【${label}】第 ${n} 行附近：標籤 <${open.join('><')}> 沒有關閉，已自動補齊`);
lines.forEach((ln,i)=>{const s=ln.trim();
if(!s){if(open.length){warn(i+1);open=[]}if(!lb){out.push(SB);lb=true}return}
let inner;[inner,open]=inline(s,open);const vis=inner.replace(/<[^>]+>/g,'').replace(/&#160;|&nbsp;/g,' ').trim();
if(!vis){if(/<\s*br\b/i.test(s)||/<\s*p\b[^>]*>\s*<\/\s*p\s*>/i.test(s)){out.push(SB);lb=true}return}
inner=trimBr(inner);const code=/^<code>(?:(?!<\/?code>).)*<\/code>$/s.test(inner);
out.push(`<p${code?' class="code-line"':''}>${fixV(inner,vert)}</p>\n`);lb=false});
if(open.length)warn(lines.length);return out.join('')}
function htmlToLines(raw){const mb=raw.match(/<body[^>]*>([\s\S]*?)<\/body>/i);let c=(mb?mb[1]:raw).replace(/<style[\s\S]*?<\/style>/gi,'').replace(/<script[\s\S]*?<\/script>/gi,'').replace(/<h[12][^>]*>[\s\S]*?<\/h[12]>/i,'');
c=c.replace(/\s*\n\s*/g,'').replace(/<br\s*\/?>/gi,'\n').replace(/<\/p\s*>\s*<p[^>]*>/gi,'\n').replace(/<\/div\s*>\s*<div[^>]*>/gi,'\n').replace(/<\/?(?:p|div)[^>]*>/gi,'\n').replace(/<\/?(?:font|span)[^>]*>/gi,'');return c.trim()}
/* ===== EPUB 樣式（移植自 txt2epub_unified.py） ===== */
const FRONT_CSS=`@page{margin:0}
:root,html,body{color-scheme:light;-apple-color-filter:none!important;writing-mode:horizontal-tb;-webkit-writing-mode:horizontal-tb;-epub-writing-mode:horizontal-tb;font-family:__F__;line-height:1.65;margin:0;padding:0;width:100%;min-height:100%;box-sizing:border-box;background-color:#fff!important;color:#111!important}
div.title-page-container,div.copyright-page,div.title-page-container *,div.copyright-page *{color:#111!important;-webkit-text-fill-color:#111!important}
div.title-page-container,div.copyright-page{position:relative;overflow:hidden;color-scheme:light;background-color:#fff!important;background-image:-webkit-linear-gradient(#fff,#fff),linear-gradient(#fff,#fff)!important;box-sizing:border-box;page-break-inside:avoid;break-inside:avoid}
img.front-bg-img{position:absolute;top:0;left:0;width:100%;height:100%;z-index:0;object-fit:fill;pointer-events:none}
div.title-page-top,div.title-page-middle,div.title-page-bottom,div.copyright-box,div.brand-logo,div.legal-notice{position:relative;z-index:1}
@media (prefers-color-scheme:dark){html,body,div.title-page-container,div.copyright-page,div.copyright-box{background-color:#fff!important}div.legal-notice{background-color:rgba(255,255,255,.65)!important}}
div.title-page-container{display:flex;flex-direction:column;justify-content:space-between;align-items:center;width:100%;min-height:96vh;padding:6% 8% 8% 8%;text-align:center}
div.title-page-top{margin-top:9vh;width:100%;display:flex;flex-direction:column;align-items:center}
div.title-page-top h1{align-self:center;max-width:100%;text-align:center!important;font-size:1.9em;font-weight:600;letter-spacing:.12em;margin:0 0 .6em 0;line-height:1.35;text-shadow:0 0 8px rgba(255,255,255,.95);overflow-wrap:break-word}
div.title-page-middle{margin-top:auto;margin-bottom:3vh;width:100%}
div.title-page-middle p.author{font-size:1.1em;letter-spacing:.1em;margin:0;text-indent:0;text-shadow:0 0 6px rgba(255,255,255,.95)}
div.title-page-bottom{margin-bottom:8vh;width:100%}
div.title-page-bottom div.brand-logo-title{margin-bottom:.5em;text-indent:0}
div.title-page-bottom div.brand-logo-title img{max-height:85px!important;height:85px!important;max-width:100%!important;width:auto!important;display:block;margin:0 auto}
div.title-page-bottom p.publisher{font-size:.95em;letter-spacing:.2em;margin:0;text-indent:0;text-shadow:0 0 6px rgba(255,255,255,.95)}
div.copyright-page{text-align:center;width:100%;min-height:96vh;padding:6% 8% 8% 8%;display:flex;flex-direction:column;justify-content:space-between;align-items:center}
div.copyright-box{text-align:left;display:block;width:100%;box-sizing:border-box;margin-top:.4em;font-size:.8em;line-height:1.55;border-top:1px dashed #999;border-bottom:1px dashed #999;background-color:#fff!important;padding:.7em .8em;border-radius:4px;overflow-wrap:break-word}
div.copyright-box p{text-indent:0;margin:.2em 0}
div.publisher-logo-block{display:block;width:100%;text-align:center;margin-top:.55em;margin-bottom:.2em;line-height:1}
div.publisher-logo-block img{max-height:42px!important;height:42px!important;max-width:100%!important;width:auto!important;display:block;margin:0 auto}
div.legal-notice{text-align:left;display:block;width:100%;box-sizing:border-box;margin-top:.25em;font-size:.72em;line-height:1.45;background-color:rgba(255,255,255,.65)!important;padding:.5em .7em;border-radius:4px}
div.legal-notice p{text-indent:0;margin:.35em 0}
div.cover-adaptive{position:relative;width:100%;height:92vh;margin:0;padding:0;display:flex;align-items:center;justify-content:center;page-break-inside:avoid;break-inside:avoid}
div.cover-adaptive img{width:100%;height:100%;max-width:100%;max-height:100%;object-fit:contain;display:block}
`;
const BOX_CSS=`.record-box{border:1.5px solid #666;background-color:rgba(128,128,128,.08);padding:1.2em;margin:1.5em 0;border-radius:6px}
.record-header{border-bottom:1px dashed #888;padding-bottom:.6em;margin-bottom:.8em;font-weight:bold}
.section-title{font-weight:bold;margin-top:.8em;display:block}
.ai-note{margin-top:1em;padding:.8em 1em;border-left:3px solid #5a7d9a;background-color:rgba(90,125,154,.1)}
.tag-marker{font-family:monospace;opacity:.7;font-size:.9em}
`;
const H_CSS=`@page{margin:5% 8%}
body{font-family:__F__;line-height:1.75;margin:0;padding:0;text-align:justify}
h2{font-size:1.6em;margin-top:1.5em;margin-bottom:1em;text-align:center;border-bottom:1px solid #ccc;padding-bottom:.3em}
p{text-indent:2em;margin-top:0;margin-bottom:.45em;word-wrap:break-word;overflow-wrap:break-word}
p.scene-break{text-indent:0;margin:0;height:1.1em}
ul{line-height:2}
div.illustration{text-align:center;margin-top:1.5em;margin-bottom:1.2em;text-indent:0;page-break-inside:avoid}
div.illustration img{max-width:100%;max-height:75vh;height:auto;border-radius:4px}
`+BOX_CSS;
const V_CSS=`@page{margin:3% 4%}
html,body{writing-mode:vertical-rl;-webkit-writing-mode:vertical-rl;-epub-writing-mode:vertical-rl;text-orientation:upright;-webkit-text-orientation:upright;font-family:__F__;line-height:1.75;margin:0;padding:0;text-align:justify}
h2{font-size:1.6em;margin-right:1em;margin-left:.5em;padding-bottom:.5em;border-bottom:1px solid #ccc;text-align:center}
p{text-indent:2em;margin-left:.45em;margin-right:0;word-wrap:break-word;overflow-wrap:break-word}
p.scene-break{text-indent:0;margin:0;width:1.1em}
div.illustration{text-align:center;margin-right:1.5em;margin-left:1.5em;text-indent:0;page-break-inside:avoid}
div.illustration img{max-height:75vh;width:auto;writing-mode:horizontal-tb}
span.tcy{text-combine-upright:all;-webkit-text-combine:horizontal;-epub-text-combine:horizontal;text-indent:0}
span.lat{letter-spacing:-.25em;padding-bottom:.25em;text-indent:0}
span.latin-rotate{text-orientation:mixed;-webkit-text-orientation:mixed;-epub-text-orientation:mixed;text-combine-upright:none;-webkit-text-combine:none;text-indent:0;letter-spacing:0;white-space:normal;word-wrap:break-word;overflow-wrap:break-word}
span.latin-upright{text-orientation:upright;-webkit-text-orientation:upright;-epub-text-orientation:upright}
`+BOX_CSS;
const CODE_CSS=`b,strong{font-weight:bold}
i,em{font-style:italic}
code,kbd,samp{font-family:monospace,__F__;font-size:.92em;white-space:normal!important;-webkit-hyphens:none;hyphens:none;word-wrap:break-word;overflow-wrap:break-word;text-indent:0;background-color:rgba(128,128,128,.12);padding:.1em .3em;border-radius:3px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
p.code-line{text-indent:0;text-align:start;word-wrap:break-word;overflow-wrap:break-word;background-color:rgba(128,128,128,.12);padding:.1em .7em;padding-block:.1em;padding-inline:.7em;border-radius:4px;margin-block-start:0;margin-block-end:0}
p.code-line+p.code-line{border-top-left-radius:0;border-top-right-radius:0}
p.code-line:has(+p.code-line){border-bottom-left-radius:0;border-bottom-right-radius:0}
p.code-line+p:not(.code-line){margin-block-start:.6em}
p.code-line code{background-color:transparent;padding:0;border-radius:0}
`;
const TOC_CSS=`h2 a.toc-title-link,h2 a.toc-title-link:link,h2 a.toc-title-link:visited{color:inherit;text-decoration:none}
html.toc-page,html.toc-page body{writing-mode:horizontal-tb!important;-webkit-writing-mode:horizontal-tb!important;-epub-writing-mode:horizontal-tb!important;text-orientation:mixed!important;-webkit-text-orientation:mixed!important}
ul.toc-list,nav ol{list-style-type:none;padding:0;margin:0;line-height:2}
ul.toc-list li,nav ol li{margin:.2em .5em;text-indent:0}
ul.toc-list a,nav ol a{text-decoration:none;color:inherit}
`;
const KNOWN={genyomin:['源樣明體','SIL Open Font License 1.1'],genryumin:['源流明體','SIL Open Font License 1.1'],genwanmin:['源雲明體','SIL Open Font License 1.1'],jfopenhuninn:['粉圓體','SIL Open Font License 1.1']};
function fontNotice(W){const f=S.assets.fontR||S.assets.fontB;if(!f)return'';const noise=/^(b|bold|bd|heavy|black|r|regular|rg|normal|book|subset|sub|woff|woff2)$/i,stem=stemOf(f.name);
const rn=stem.split(/[-_ .]+/).filter(t=>t&&!noise.test(t)).join('-')||stem,norm=rn.toLowerCase().replace(/[^a-z]/g,'');let zh,lic;
for(const[k,[a,b]]of Object.entries(KNOWN))if(norm.startsWith(k)){zh=a;lic=b;break}
const dn=S.meta.fontName||(zh?`${zh}（${rn}）`:rn);lic=S.meta.fontLicense||lic;
if(!lic)W.push(`無法判斷字型「${rn}」的授權，版權頁只註明「開源授權」；請填寫「字型授權」欄位`);
return`本書內文使用開源字型「${dn}」，${lic?`依 ${lic} 授權`:'依其開源授權條款'}內嵌於本電子書；字型著作權屬原字型作者所有。`}
function h32(s,seed){let h=seed^0xdeadbeef;for(let i=0;i<s.length;i++){h=Math.imul(h^s.charCodeAt(i),2654435761);h^=h>>>13}return(h>>>0).toString(16).padStart(8,'0')}
const cleanTitle=s=>s.replace(/^\d+[._\-、\s]+/,'').trim();

/* ===== 組裝 EPUB 3 ===== */
function build(mode){
const vert=mode==='ver',m=S.meta,A=S.assets,W=[],F=[],man=[],sp=[],pages=[],L=m.language||'zh-TW';
const add=(href,data,mt,id,pr)=>{F.push({name:'OEBPS/'+href,data:typeof data==='string'?U8(data):data});man.push({id,href,mt,pr})};
let ff='',fH='sans-serif',fV='serif',bo='';
const face=(fam,p,w,f)=>`@font-face{font-family:'${fam}';src:url('../${p}') format('${FM[ex(f.name)][1]}');font-weight:${w};font-style:normal}\n`;
if(A.fontR){const p='fonts/embedded_font_regular'+ex(A.fontR.name);add(p,A.fontR.bytes,FM[ex(A.fontR.name)][0],'font_r');ff+=face('EmbeddedCustomFont',p,'normal',A.fontR);fH="'EmbeddedCustomFont',sans-serif";fV="'EmbeddedCustomFont',serif"}
if(A.fontB){const p='fonts/embedded_font_bold'+ex(A.fontB.name);add(p,A.fontB.bytes,FM[ex(A.fontB.name)][0],'font_b');
if(A.fontR)ff+=face('EmbeddedCustomFont',p,'bold',A.fontB);else{ff+=face('EmbeddedBoldFont',p,'bold',A.fontB);bo="\nstrong,b,h1,h2,h3,h4,h5,h6,.record-header,.section-title{font-family:'EmbeddedBoldFont',sans-serif;font-weight:bold}\n"}}
const rep=(s,f)=>s.split('__F__').join(f);
const hcss=ff+rep(H_CSS,fH)+bo+TOC_CSS+rep(CODE_CSS,fH),vcss=ff+rep(V_CSS,fV)+bo+TOC_CSS+rep(CODE_CSS,fV);
add('style/style.css',vert?vcss:hcss,'text/css','css_main');
if(vert)add('style/toc.css',hcss,'text/css','css_toc');
const tocCss=vert?'style/toc.css':'style/style.css';
add('style/front_matter.css',ff+rep(FRONT_CSS,fH)+bo,'text/css','css_front');
let bgTag='';if(A.bg){const p='images/background'+ex(A.bg.name);add(p,A.bg.bytes,mime(p),'bg_img');bgTag=`<img class="front-bg-img" src="${p}" alt="" role="presentation"/>\n`}
const xh=(t,body,css,cls)=>`<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="${L}" xml:lang="${L}"${cls?` class="${cls}"`:''}>\n<head><meta charset="utf-8"/><title>${esc(t)}</title><link rel="stylesheet" type="text/css" href="${css}"/></head>\n<body${cls?` class="${cls}"`:''}>\n${body}</body>\n</html>`;
const page=(file,id,t,body,css,cls,lin)=>{add(file,xh(t,body,css,cls),'application/xhtml+xml',id);sp.push({id,lin});pages.push([file,t])};
const AU=esc(m.author),PU=esc(m.publisher),T=esc(m.title),DK='ibooks-dark-theme-use-custom-text-color';
const aT=m.author.trim()?m.author.trim()+'著作':'',pT=m.publisher.trim()?m.publisher.trim()+'出版':'',imgAlt=a=>a?`alt="${esc(a)}"`:'alt="" role="presentation"';
const tl=[];
if(A.cover){const p='cover'+ex(A.cover.name);add(p,A.cover.bytes,mime(p),'cover_img','cover-image');
page('cover.xhtml','cover','封面',`<div class="cover-adaptive"><img src="${p}" ${imgAlt(aT+pT)}/></div>\n`,'style/front_matter.css')}
let tlogo='';if(A.titleLogo){const p='images/title_logo'+ex(A.titleLogo.name);add(p,A.titleLogo.bytes,mime(p),'title_logo');tlogo=`<div class="brand-logo-title"><img src="${p}" ${imgAlt(aT)} height="85"/></div>`}
page('title_page.xhtml','title_page','書名頁',`<div class="title-page-container ${DK}">\n${bgTag}<div class="title-page-top"><h1>${T}</h1></div>\n<div class="title-page-middle">${m.author.trim()?`<p class="author">${AU} 著作</p>`:''}</div>\n<div class="title-page-bottom">${tlogo}${m.publisher.trim()?`<p class="publisher">${PU} 出版</p>`:''}</div>\n</div>\n`,'style/front_matter.css',DK);tl.push(['title_page.xhtml','書名頁']);
let plogo='';if(A.pubLogo){const p='images/copyright_logo'+ex(A.pubLogo.name);add(p,A.pubLogo.bytes,mime(p),'copyright_logo');plogo=`<div class="publisher-logo-block"><img src="${p}" ${imgAlt(pT)} height="42"/></div>\n`}
const isbn=(m.isbn||'').trim()||'待取得ISBN後補上',fn=fontNotice(W),row=(k,v)=>`<p><strong>${k}</strong>${v}</p>\n`;
const navLink=S.opts.toc==='none'?'<p class="nav-link" style="text-indent:0;text-align:center;font-size:.8em;margin-top:1.5em"><a href="nav.xhtml">導覽目錄</a></p>\n':'';
page('copyright.xhtml','copyright','版權與作者資訊',`<div class="copyright-page ${DK}">\n${bgTag}<div class="copyright-box">\n${row('書名：',T)}${m.author.trim()?row('作者：',AU):''}${m.contact?row('聯絡資訊：',esc(m.contact)):''}${row('出版日期：',esc(m.pubDate))}${row('版 次：',esc(m.version))}${row('檔案格式：','EPUB')}${row('定 價：',esc(m.price))}${row('ISBN：',esc(isbn))}${row('版權聲明：','本書受著作權法保護。未經著作權人事先書面授權，不得以任何形式重製、散布、改作或公開傳輸本書全部或部分內容；法律另有規定者除外。')}${m.copyright.trim()?`<p>${esc(cpy())}</p>`:''}\n${m.publisher.trim()?row('出版者：',PU):''}${m.address?row('出版者地址：',esc(m.address)):''}${plogo}</div>\n<div class="legal-notice"><p>本書為文學創作。書中所提及之真實地名、品牌、商標或產品名稱，僅為營造時代氛圍與生活情境之合理引用，其商標權與著作權均歸屬於原權利人所有，非代表相關品牌之贊助、認可或合作。書中人物、情節及事件如與現實人物或事件雷同，純屬巧合。</p>\n${fn?`<p>${esc(fn)}</p>\n`:''}${navLink}</div>\n</div>\n`,'style/front_matter.css',DK);tl.push(['copyright.xhtml','版權與作者資訊']);
const navIdx=sp.length;
if((m.summary||'').trim()){let h='<h2>故事簡介</h2>\n';m.summary.split('\n').forEach(p=>{if(p.trim()){const[i]=inline(p.trim(),[]);h+=`<p>${fixV(i,vert)}</p>\n`}});page('intro.xhtml','intro','故事簡介',h,'style/style.css');tl.push(['intro.xhtml','故事簡介'])}
let ic=0;
S.chapters.forEach((c,i)=>{const t=c.title||`第${i+1}章`;let h=`<h2>${fixV(escT(t),vert)}</h2>\n`+renderLines((c.body||'').split(/\r?\n/),vert,t,W);
if(c.img){ic++;const p=`images/illust_${String(ic).padStart(3,'0')}${ex(c.img.name)||'.jpg'}`;add(p,c.img.bytes,mime(p),'img_'+ic);
const lab=/^第.+[章回節]/.test(t)?t:(c.num>0&&c.kind==='chapter'?`第${c.num}章 ${t}`:t),alt=(c.alt||'').trim();
h+=`<div class="illustration">${alt?`<img src="${p}" alt="${esc((lab+' '+alt).trim())}"/>`:`<img src="${p}" alt="" role="presentation"/>`}</div>\n`}
const f=`chap_${String(i+1).padStart(3,'0')}.xhtml`;page(f,'chap_'+(i+1),t,h,'style/style.css');tl.push([f,t])});
const li=tl.map(([f,t])=>`<li><a href="${f}">${esc(t)}</a></li>\n`).join('');
add('nav.xhtml',xh('目錄',`<nav epub:type="toc" id="toc"><h2>目錄</h2>\n<ol>\n${li}</ol></nav>\n`,tocCss),'application/xhtml+xml','nav','nav');sp.push({id:'nav',lin:'no'});
if(S.opts.toc!=='none'){page('toc.xhtml','toc','目錄',`<h2><a class="toc-title-link" href="nav.xhtml">目錄</a></h2>\n<ul class="toc-list">\n${li}</ul>\n`,tocCss,'toc-page');
const e=sp.pop(),pg=pages.pop();const navE=sp.pop();const o=S.opts.toc;
if(o==='front')sp.unshift(e);else if(o==='end')sp.push(e);else sp.splice(navIdx,0,e);sp.push(navE);pages.splice(o==='front'?0:o==='end'?pages.length:navIdx,0,pg)}
add('toc.ncx',`<?xml version="1.0" encoding="utf-8"?>\n<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="UID"/></head><docTitle><text>${T}</text></docTitle><navMap>\n${tl.map(([f,t],i)=>`<navPoint id="np${i+1}" playOrder="${i+1}"><navLabel><text>${esc(t)}</text></navLabel><content src="${f}"/></navPoint>\n`).join('')}</navMap></ncx>`,'application/x-dtbncx+xml','ncx');
const ci=(m.isbn||'').toUpperCase().replace(/[^0-9X]/g,''),key=`${m.title}_${m.author}_${mode}`,hx=[1,2,3,4].map(i=>h32(key,i*7919)).join('');
const uid=(ci.length===10||ci.length===13)?`urn:isbn:${ci}`:`urn:uuid:${hx.slice(0,8)}-${hx.slice(8,12)}-${hx.slice(12,16)}-${hx.slice(16,20)}-${hx.slice(20,32)}`;
const md=(m.pubDate||'').match(/(\d{4})[年\-](\d{1,2})/),iso=md?`${md[1]}-${String(+md[2]).padStart(2,'0')}-01`:/^\d{4}-\d{2}-\d{2}$/.test(m.pubDate||'')?m.pubDate:new Date().toISOString().slice(0,10);
const ncx=F.find(f=>f.name==='OEBPS/toc.ncx');ncx.data=U8(dec.decode(ncx.data).replace('content="UID"',`content="${uid}"`));
let meta=`<dc:identifier id="bookid">${uid}</dc:identifier>\n<dc:title>${T}</dc:title>\n<dc:language>${esc(L)}</dc:language>\n${m.author.trim()?`<dc:creator>${AU}</dc:creator>\n`:''}${m.publisher.trim()?`<dc:publisher>${PU}</dc:publisher>\n`:''}<dc:date>${iso}</dc:date>\n`;
if((m.summary||'').trim())meta+=`<dc:description>${esc(m.summary.replace(/\s+/g,' ').trim())}</dc:description>\n`;
(m.subjects||'').split(/[,，\n]/).map(s=>s.trim()).filter(Boolean).forEach(s=>meta+=`<dc:subject>${esc(s)}</dc:subject>\n`);
if((m.series||'').trim()){meta+=`<meta property="belongs-to-collection" id="coll1">${esc(m.series.trim())}</meta>\n<meta refines="#coll1" property="collection-type">series</meta>\n`;if((m.seriesPos||'').trim())meta+=`<meta refines="#coll1" property="group-position">${esc(m.seriesPos.trim())}</meta>\n`}
meta+=`<meta property="dcterms:modified">${new Date().toISOString().replace(/\.\d+Z$/,'Z')}</meta>\n`+(A.cover?'<meta name="cover" content="cover_img"/>\n':'');
const opf=`<?xml version="1.0" encoding="utf-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="${esc(L)}">\n<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n${meta}</metadata>\n<manifest>\n${man.map(i=>`<item id="${i.id}" href="${i.href}" media-type="${i.mt}"${i.pr?` properties="${i.pr}"`:''}/>`).join('\n')}\n</manifest>\n<spine toc="ncx"${vert?' page-progression-direction="rtl"':''}>\n${sp.map(s=>`<itemref idref="${s.id}"${s.lin?` linear="${s.lin}"`:''}/>`).join('\n')}\n</spine>\n</package>`;
const files=[{name:'mimetype',data:U8('application/epub+zip')},{name:'META-INF/container.xml',data:U8('<?xml version="1.0" encoding="utf-8"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')},{name:'OEBPS/content.opf',data:U8(opf)},...F];
const map={};files.forEach(f=>map[f.name]=f.data);
return{files,map,W,pages,name:`${safe(m.title)}_${vert?'直版':'橫版'}.epub`}}
const epubBlob=b=>{const z=zipWrite(b.files);return new Blob([z],{type:'application/epub+zip'})};
/* ===== 文字整理（移植自 fix_script.py） ===== */
const SIMILE=['猶如','宛如','如同','好似','好比','彷彿','似乎','恰似','猶似'],CJK='\\u3040-\\u30ff\\u3400-\\u4dbf\\u4e00-\\u9fff',H='\\u4e00-\\u9fff';
function fixText(t,o){t=t.replace(/\r\n?/g,'\n');const pr=[];
t=t.replace(/https?:\/\/[^\s]+|www\.[^\s]+|[\w.-]+@[\w.-]+\.\w+|ISBN[\s:：]*[\d\-Xx]+|<[^>]+>|&[a-zA-Z0-9#]+;/g,m=>{pr.push(m);return`\uE000${pr.length-1}\uE001`});
if(o.terms)S.terms.split(/\s+/).forEach(p=>{const i=p.indexOf('=');if(i>0)t=t.split(p.slice(0,i)).join(p.slice(i+1))});
if(o.simile)t=t.replace(/猶如/g,()=>SIMILE[Math.floor(Math.random()*SIMILE.length)]);
if(o.star)t=t.split('**').join('');
t=t.split('\n').map(l=>{if(!l.trim())return'';
if(o.quote)l=l.replace(/[“]/g,'「').replace(/[”"]/g,'」').replace(/[‘『]/g,'『').replace(/’/g,'』');
l=l.replace(/\(/g,'（').replace(/\)/g,'）');
if(o.punct)l=l.replace(new RegExp(`([${H}]),(?=[${H}])`,'g'),'$1，').replace(new RegExp(`([${H}]):`,'g'),'$1：').replace(new RegExp(`([${H}]);`,'g'),'$1；').replace(new RegExp(`([${H}])\\?`,'g'),'$1？').replace(new RegExp(`([${H}])!`,'g'),'$1！').replace(new RegExp(`([${H}])\\.(?=\\s|$)`,'g'),'$1。');
if(o.space)l=l.replace(new RegExp(`([${CJK}])[ \\t]+(?=[A-Za-z0-9])`,'g'),'$1').replace(new RegExp(`([A-Za-z0-9])[ \\t]+(?=[${CJK}])`,'g'),'$1');
if(o.dots)l=l.replace(/\.{3,6}/g,'……').replace(/-{2,}/g,'——');
if(o.era)l=l.replace(/(昭和|平成|令和|大正|明治)\s*(\d{1,2})\s*年/g,(m,e,y)=>`${e}${+y}年`);
return l}).join('\n').replace(/\n{3,}/g,'\n\n');
return t.replace(/\uE000(\d+)\uE001/g,(m,i)=>pr[i])}
let PEND=null;
const fixSig=()=>JSON.stringify([S.fix,S.terms,$('#fScope').value,S.chapters.map(c=>[c.id,h32(c.body||'',1)]),h32(S.meta.summary||'',2)]);
function hl(a,b){let i=0;while(i<a.length&&i<b.length&&a[i]===b[i])i++;let j=0;while(j<a.length-i&&j<b.length-i&&a[a.length-1-j]===b[b.length-1-j])j++;
const w=(s,c)=>{const m=s.slice(i,s.length-j);return esc(s.slice(0,i))+(m?`<mark class="${c}">${esc(m)}</mark>`:'')+esc(s.slice(s.length-j))};return[w(a,'dl'),w(b,'ad')]}
function lineDiff(A,B){const n=A.length,m=B.length;if(n*m>4e6){const o=[];for(let i=0;i<Math.max(n,m);i++)if(A[i]!==B[i])o.push([A[i],B[i]]);return o}
const D=Array.from({length:n+1},()=>new Uint16Array(m+1));for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)D[i][j]=A[i]===B[j]?D[i+1][j+1]+1:Math.max(D[i+1][j],D[i][j+1]);
const out=[];let i=0,j=0,da=[],db=[];const fl=()=>{const k=Math.max(da.length,db.length);for(let x=0;x<k;x++)out.push([da[x],db[x]]);da=[];db=[]};
while(i<n&&j<m){if(A[i]===B[j]){fl();i++;j++}else if(D[i+1][j]>=D[i][j+1])da.push(A[i++]);else db.push(B[j++])}
while(i<n)da.push(A[i++]);while(j<m)db.push(B[j++]);fl();return out}
function computeFix(){const o=S.fix,all=$('#fScope').value==='all',c0=cur(),list=all?S.chapters.map(c=>({k:c.id,t:c.title||'(無標題)',b:c.body||''})):[{k:c0.id,t:c0.title||'(無標題)',b:c0.body||''}];
if(all)list.push({k:'__sum',t:'故事簡介',b:S.meta.summary||''});return list.map(x=>({...x,a:fixText(x.b,o)})).filter(x=>x.a!==x.b)}
function previewFix(){const ch=computeFix();PEND={sig:fixSig(),ch};if(!ch.length){$('#log').textContent='沒有需要修改的內容。';return toast('沒有差異')}
let cnt=0,shown=0;const html=[];
ch.forEach(x=>{const ds=lineDiff(x.b.split('\n'),x.a.split('\n'));cnt+=ds.length;html.push(`<div class="dh">${esc(x.t)}（${ds.length} 處）</div>`);
for(const[a,b]of ds){if(shown>=300)break;shown++;if(a!==undefined&&b!==undefined){const[p,q]=hl(a,b);html.push(`<div class="dl">－ ${p}</div><div class="ad">＋ ${q}</div>`)}else if(a!==undefined)html.push(`<div class="dl">－ ${esc(a)}</div>`);else html.push(`<div class="ad">＋ ${esc(b)}</div>`)}});
$('#log').innerHTML=`<b>預覽：${ch.length} 個項目將被修改，共 ${cnt} 行差異。確認無誤後按「套用整理」。</b>`+html.join('')+(cnt>shown?`<div>…僅顯示前 ${shown} 行，其餘差異同樣會套用。</div>`:'')}
function runFix(){if(!PEND||PEND.sig!==fixSig()){previewFix();return toast('請先確認差異，再按一次「套用整理」',3500)}
UNDO={ch:S.chapters.map(c=>[c.id,c.body]),sum:S.meta.summary};
PEND.ch.forEach(x=>{if(x.k==='__sum')S.meta.summary=x.a;else{const c=S.chapters.find(y=>y.id===x.k);if(c)c.body=x.a}});
const n=PEND.ch.length;PEND=null;$('#log').textContent=`已套用：修改 ${n} 個項目（可按「復原上一次」）。`;save();renderAll();toast(`文字整理完成（修改 ${n} 個項目）`)}
function undoFix(){if(!UNDO)return toast('沒有可復原的動作');UNDO.ch.forEach(([id,b])=>{const c=S.chapters.find(x=>x.id===id);if(c)c.body=b});S.meta.summary=UNDO.sum;UNDO=null;save();renderAll();toast('已復原')}

/* ===== 匯入：docx / epub / 批次資料夾 / metadata.ini ===== */
const WNS='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
async function docxBlocks(bytes){const z=await zipRead(bytes),x=await ztext(z,'word/document.xml');if(!x)throw Error('找不到 word/document.xml');
const P=s=>new DOMParser().parseFromString(s,'application/xml'),H1=new Set(),TTL=new Set(),sx=await ztext(z,'word/styles.xml');
if(sx)for(const st of P(sx).getElementsByTagNameNS(WNS,'style')){const id=st.getAttributeNS(WNS,'styleId'),nm=(st.getElementsByTagNameNS(WNS,'name')[0]?.getAttributeNS(WNS,'val')||'').toLowerCase(),ol=st.getElementsByTagNameNS(WNS,'outlineLvl')[0]?.getAttributeNS(WNS,'val');
if(/^(heading ?1|標題 ?1|标题 ?1)$/.test(nm)||ol==='0')H1.add(id);if(nm==='title')TTL.add(id)}
const body=P(x).getElementsByTagNameNS(WNS,'body')[0],out=[];
const on=e=>e&&e.getAttributeNS(WNS,'val')!=='0'&&e.getAttributeNS(WNS,'val')!=='false';
const kid0=(e,n)=>[...e.children].find(k=>k.localName===n);
const ptext=(p,plain)=>{const segs=[],push=(t,f)=>{if(!t)return;const l=segs[segs.length-1];if(l&&l.b===f.b&&l.i===f.i&&l.c===f.c)l.t+=t;else segs.push({t,b:f.b,i:f.i,c:f.c})};
const walk=(n,f)=>{for(const c of n.childNodes){if(c.nodeType!==1)continue;const ln=c.localName;
if(ln==='r'){const g={...f},rp=kid0(c,'rPr');if(rp){const rs=kid0(rp,'rStyle')?.getAttributeNS(WNS,'val')||'',rf=kid0(rp,'rFonts')?.getAttributeNS(WNS,'ascii')||'';
if(on(kid0(rp,'b'))||/^strong$/i.test(rs))g.b=1;if(on(kid0(rp,'i'))||/^emphasis$/i.test(rs))g.i=1;if(rs==='JoeZCode'||/^(courier|consolas|menlo|monaco|source code|lucida console)/i.test(rf))g.c=1}
for(const k of c.children){const kn=k.localName;if(kn==='t')push(k.textContent,g);else if(kn==='tab')push('\t',g);else if(kn==='br'||kn==='cr')push('\u0001',g)}}
else if(ln==='t')push(c.textContent,f);else walk(c,f)}};
walk(p,{b:0,i:0,c:0});
return segs.map(s=>{let t=s.t.replace(/\u0001/g,plain?' ':'<br>');if(plain)return t;if(s.c)t=`<code>${t}</code>`;if(s.i)t=`<i>${t}</i>`;if(s.b)t=`<b>${t}</b>`;return t}).join('')};
const kid=(e,n)=>[...e.children].find(k=>k.localName===n);
for(const c of body.children){if(c.localName==='p'){const t0=ptext(c,true).trim();if(!t0)continue;
if(/^(＊|\*|＊＊＊|\*\*\*|\*\s\*\s\*)$/.test(t0)){out.push({t:'',sb:true});continue}
const pp=kid(c,'pPr'),ps=pp&&kid(pp,'pStyle')?.getAttributeNS(WNS,'val'),ol=pp&&kid(pp,'outlineLvl')?.getAttributeNS(WNS,'val'),hh=H1.has(ps)||ol==='0',ti=TTL.has(ps);
out.push({h:hh,ti,t:(hh||ti)?t0:ptext(c).trim()})}
else if(c.localName==='tbl'){for(const tr of c.getElementsByTagNameNS(WNS,'tr')){const cells=[...tr.children].filter(e=>e.localName==='tc').map(tc=>[...tc.children].filter(e=>e.localName==='p').map(p=>ptext(p)).join(' / ').trim());out.push({t:cells.join('\t').replace(/\s+$/,'')})}out.push({t:''})}}
return out}
const docxToText=async bytes=>(await docxBlocks(bytes)).map(b=>b.t).join('\n').replace(/\s+$/,'')+'\n';
function docxSplit(bl){if(bl.filter(b=>b.h).length<2)return null;const chs=[];let mode=null,cur=null,sum=null,ign=0;
for(const b of bl){if(b.h){const t=b.t;cur=null;if(/^(目錄|目次|contents|table of contents)$/i.test(t)){mode='skip';continue}
if(/^故事簡介$/.test(t)){mode='sum';sum=[];continue}mode='ch';cur={title:t,lines:[]};chs.push(cur);continue}
if(b.ti)continue;if(mode==='ch')cur.lines.push(b.t);else if(mode==='sum')sum.push(b.t);else if(mode===null)ign+=b.t.length}
return{chapters:chs.map(c=>({title:c.title,body:c.lines.join('\n').trim()})),summary:sum?sum.filter(Boolean).join('\n'):null,ignored:ign}}
const resolve=(base,rel)=>{const st=[];for(const p of(base+decodeURIComponent(rel)).split('/')){if(!p||p==='.')continue;if(p==='..')st.pop();else st.push(p)}return st.join('/')};
function nodeText(el){let s='';for(const n of el.childNodes){if(n.nodeType===3)s+=n.textContent;else if(n.nodeType===1){const t=n.localName,i=nodeText(n);s+=/^(b|strong)$/.test(t)?`<b>${i}</b>`:/^(i|em)$/.test(t)?`<i>${i}</i>`:t==='code'?`<code>${i}</code>`:t==='br'?'<br>':i}}return s}
const kindOf=s=>{const n=(s.match(/\d+/)||[null])[0];return /序/.test(s)||(n!==null&&+n===0)?'preface':/後記|跋/.test(s)?'epilogue':/番外|外傳/.test(s)?'side':'chapter'};
async function importEpub(bytes){const z=await zipRead(bytes);{const en=await ztext(z,'META-INF/encryption.xml');if(en&&[...en.matchAll(/Algorithm="([^"]+)"/g)].some(m=>!/idpf\.org\/2008\/embedding|ns\.adobe\.com\/pdf\/enc#RC/.test(m[1])))throw Error('此 EPUB 含加密 / DRM 內容，無法匯入')}
const cx=await ztext(z,'META-INF/container.xml'),op=(cx.match(/full-path="([^"]+)"/)||[])[1];if(!op||!z[op])throw Error('找不到 OPF（檔案結構不完整）');
const base=op.includes('/')?op.slice(0,op.lastIndexOf('/')+1):'',opf=new DOMParser().parseFromString(await ztext(z,op),'application/xml'),g=n=>(opf.getElementsByTagNameNS('*',n)[0]?.textContent||'').trim();
const man={};[...opf.getElementsByTagNameNS('*','item')].forEach(i=>man[i.getAttribute('id')]={href:resolve(base,i.getAttribute('href')),mt:i.getAttribute('media-type')||'',pr:i.getAttribute('properties')||''});
const chs=[],M=S.meta;let k=0;
let introTxt='';
for(const ir of opf.getElementsByTagNameNS('*','itemref')){const it=man[ir.getAttribute('idref')];if(it&&/(^|\/)intro\.xhtml$/i.test(it.href)){const d=new DOMParser().parseFromString(await ztext(z,it.href),'text/html');introTxt=[...d.querySelectorAll('p')].map(p=>nodeText(p).trim()).filter(Boolean).join('\n')}if(!it||!/html/.test(it.mt)||/nav/.test(it.pr)||/(^|\/)(nav|toc|cover|title_page|copyright|intro)\.xhtml$/i.test(it.href))continue;k++;
const rawc=await ztext(z,it.href);if(rawc==null)continue;
const doc=new DOMParser().parseFromString(rawc,'text/html'),title=(doc.querySelector('h1,h2,h3')?.textContent||doc.title||`第${k}章`).trim(),lines=[],hd=doc.querySelector('h1,h2,h3');
if(/(^|\s)(cover|toc|titlepage|copyright-page)(\s|$)/.test([...doc.querySelectorAll('[epub\\:type]')].map(e=>e.getAttribute('epub:type')).join(' ')))continue;
doc.body.querySelectorAll('p,h1,h2,h3,h4,h5,h6').forEach(p=>{if(p===hd||p.closest('nav'))return;if(p.classList.contains('scene-break')){if(lines.length&&lines[lines.length-1]!=='')lines.push('')}else{const t=nodeText(p).replace(/︙/g,'……').replace(/︱︱/g,'——').replace(/︱/g,'—').trim();if(t)lines.push(t)}});
if(!lines.length){const bc=doc.body.cloneNode(true);bc.querySelector('h1,h2,h3')?.remove();bc.querySelectorAll('br').forEach(x=>x.replaceWith('\n'));bc.querySelectorAll('div,li,blockquote,tr').forEach(x=>x.append('\n'));lines.push(...bc.textContent.split(/\n+/).map(s=>s.trim()).filter(Boolean))}
const c=newCh({title,body:lines.join('\n').trim(),kind:kindOf(title)});
const im=doc.querySelector('div.illustration img')||doc.querySelector('img');if(im){const p=resolve(it.href.includes('/')?it.href.slice(0,it.href.lastIndexOf('/')+1):'',im.getAttribute('src')),bt=await zget(z[p]);if(bt){c.img={name:p.split('/').pop(),bytes:bt};let a=im.getAttribute('alt')||'';if(a.startsWith(title))a=a.slice(title.length);c.alt=a.trim()}}
chs.push(c)}
const cm=[...opf.getElementsByTagNameNS('*','meta')].find(e=>e.getAttribute('name')==='cover'),c0=cm&&man[cm.getAttribute('content')];
if(c0&&z[c0.href]&&/image/.test(c0.mt))S.assets.cover={name:c0.href.split('/').pop(),bytes:await zget(z[c0.href])};
for(const it of Object.values(man)){const bt=z[it.href]&&await zget(z[it.href]),n=it.href.split('/').pop();if(!bt)continue;if(z['META-INF/encryption.xml']&&FM[ex(n)])continue;
if(/cover-image/.test(it.pr))S.assets.cover={name:n,bytes:bt};else if(/^background\./.test(n))S.assets.bg={name:n,bytes:bt};else if(/^title_logo\./.test(n))S.assets.titleLogo={name:n,bytes:bt};else if(/^copyright_logo\./.test(n))S.assets.pubLogo={name:n,bytes:bt};else if(/^embedded_font_regular/.test(n))S.assets.fontR={name:n,bytes:bt};else if(/^embedded_font_bold/.test(n))S.assets.fontB={name:n,bytes:bt}}
if(g('title'))M.title=g('title');if(g('creator'))M.author=g('creator');if(g('publisher'))M.publisher=g('publisher');if(g('date'))M.pubDate=g('date').slice(0,7);if(introTxt||g('description'))M.summary=introTxt||g('description');if(g('language'))M.language=g('language');
const subj=[...opf.getElementsByTagNameNS('*','subject')].map(e=>e.textContent.trim()).filter(Boolean);if(subj.length)M.subjects=subj.join(', ');
const co=[...opf.getElementsByTagNameNS('*','meta')].find(e=>e.getAttribute('property')==='belongs-to-collection');if(co)M.series=co.textContent.trim();
const gp=[...opf.getElementsByTagNameNS('*','meta')].find(e=>e.getAttribute('property')==='group-position');if(gp)M.seriesPos=gp.textContent.trim();
let isbn='';for(const e of opf.getElementsByTagNameNS('*','identifier')){const c=e.textContent.trim().replace(/^urn:isbn:/i,'').replace(/[-\s]/g,'');if(/^(\d{13}|\d{9}[\dXx])$/.test(c)){isbn=c.toUpperCase();break}}
const cp=Object.values(man).find(i=>/(^|\/)copyright\.xhtml$/i.test(i.href));
if(cp&&z[cp.href]){const d=new DOMParser().parseFromString(await ztext(z,cp.href),'text/html'),MAP={出版日期:'pubDate',版次:'version',定價:'price',ISBN:'isbn',出版者地址:'address',聯絡資訊:'contact'};
d.querySelectorAll('.copyright-box p').forEach(p=>{const st=p.querySelector('strong');if(st){const lb=st.textContent.replace(/[\s：:]/g,''),v=p.textContent.replace(st.textContent,'').trim(),k=MAP[lb];if(!k||!v)return;if(k==='isbn'){if(!/待取得/.test(v)&&!isbn)isbn=v}else M[k]=v}else if(/Copyright|©|版權/i.test(p.textContent))M.copyright=p.textContent.trim()})}
if(isbn)M.isbn=isbn;
return chs}
const IKEYS={書名:'title',作者:'author',author:'author',出版者:'publisher',出版日期:'pubDate',版次:'version',定價:'price',ISBN:'isbn',language:'language',系列:'series',系列名稱:'series',系列序號:'seriesPos',系列順序:'seriesPos',版權:'copyright',出版者地址:'address',聯絡資訊:'contact',字型名稱:'fontName',字型授權:'fontLicense',主題:'subjects',簡介:'summary'};
function parseIni(t){const M=S.meta;let ml=null,subj=[];
for(const raw of t.split(/\r?\n/)){const s=raw.trim(),i=s.indexOf('：'),key=i>0?s.slice(0,i).trim():'';
if(ml&&!(key in IKEYS)){ml.push(s);continue}
if(!s)continue;if(ml){M.summary=ml.join('\n').trim();ml=null}
if(!(key in IKEYS))continue;const v=s.slice(i+1).trim(),k=IKEYS[key];
if(k==='subjects'){if(v)subj.push(v)}else if(k==='summary'){M.summary=v;if(!v)ml=[]}else M[k]=v}
if(ml)M.summary=ml.join('\n').trim();if(subj.length)M.subjects=subj.join(', ')}
function buildIni(){const m=S.meta,L=[['書名',m.title],['作者',m.author],['出版者',m.publisher],['出版日期',m.pubDate],['版次',m.version],['定價',m.price],['ISBN',m.isbn],['language',m.language]];
[['系列',m.series],['系列序號',m.seriesPos],['版權',cpy()],['出版者地址',m.address],['字型名稱',m.fontName],['字型授權',m.fontLicense]].forEach(x=>x[1]&&L.push(x));
const out=L.map(([k,v])=>`${k}：${v||''}`);(m.subjects||'').split(/[,，\n]/).map(s=>s.trim()).filter(Boolean).forEach(s=>out.push(`主題：${s}`));out.push('簡介：',m.summary||'');return out.join('\n')+'\n'}
async function importFiles(fl){fl=[...fl];const txt=[],img={},ini={},splits=[];let nCh=0,notes=[],pendSum=null,restored=0,lost=[],skipped=[];const snap={a:{...S.assets},m:{...S.meta}};
{const out=[];for(const f of fl){if(ex(f.name)!=='.zip'){out.push(f);continue}
try{const z=await zipRead(new Uint8Array(await f.arrayBuffer()));let cnt=0;for(const[n,en]of Object.entries(z)){const base=n.split('/').pop();if(!base||base.startsWith('.')||n.startsWith('__MACOSX/')||/^(thumbs\.db|desktop\.ini)$/i.test(base))continue;
const bytes=await zget(en);cnt++;out.push({name:base,arrayBuffer:async()=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength)})}
if(!cnt)notes.push(`${f.name}：壓縮檔內沒有可匯入的檔案`)}catch(err){notes.push(`${f.name}：${err.message}`)}}fl=out}
for(const f of fl){const n=f.name,e=ex(n),st=stemOf(n),lo=st.toLowerCase(),b=new Uint8Array(await f.arrayBuffer());
try{
if(e==='.epub'){const cs=await importEpub(b);txt.push(...cs.map(c=>({ready:c})))}
else if(e==='.docx'){if(n.startsWith('~$'))continue;const bl=await docxBlocks(b),sp=docxSplit(bl);
if(sp&&sp.chapters.length){splits.push({n,sp});sp.chapters.forEach(c=>txt.push({ready:newCh({kind:kindOf(c.title),title:c.title,body:c.body})}));if(sp.summary)pendSum=sp.summary}
else txt.push({st,body:bl.map(x=>x.t).join('\n').replace(/\s+$/,'')+'\n',title:cleanTitle(st)})}
else if(e==='.txt'||e==='.html'||e==='.htm'){if(['metadata','index','author','isbn','version','chars'].includes(lo)){if(lo==='metadata'||lo==='index')parseIni(decText(b));continue}
const raw=decText(b);if(e==='.txt')txt.push({st,body:raw.replace(/\r\n?/g,'\n').trim(),title:cleanTitle(st)});else{const mt=raw.match(/<title>([\s\S]*?)<\/title>/i);txt.push({st,body:htmlToLines(raw),title:mt?mt[1].trim():cleanTitle(st)})}}
else if(e==='.ini'){if(lo==='metadata'||lo==='index')parseIni(decText(b));else ini[st]=(decText(b).split(/\r?\n/).map(s=>s.trim()).find(Boolean))||''}
else if(/\.(png|jpe?g)$/.test(e)){const a={name:n,bytes:b};if(lo==='cover')S.assets.cover=a;else if(lo==='background')S.assets.bg=a;else if(lo==='joez')S.assets.titleLogo=a;else if(['wenyao','logo'].includes(lo))S.assets.pubLogo=a;else img[st]=a}
else if(FM[e]){const bold=/(^|[^A-Za-z])(b|bold|bd|heavy|black)([^A-Za-z]|$)/i.test(st);S.assets[bold?'fontB':'fontR']={name:n,bytes:b}}else if(!/^\./.test(n)&&!/^(thumbs\.db|desktop\.ini)$/i.test(n))skipped.push(n)
}catch(err){notes.push(`${n}：${err.message}`)}}
const items=txt.filter(x=>!x.ready).map(x=>{const nm=x.st.match(/\d+/);const mk=x.title.match(/^【(序|番外|後記)】/);return newCh({kind:mk?({序:'preface',番外:'side',後記:'epilogue'})[mk[1]]:kindOf(x.st),title:mk?x.title.slice(mk[0].length).trim():x.title,body:x.body,stem:x.st,num:nm?+nm[0]:null,img:img[x.st]||null,alt:ini[x.st]||''})}).concat(txt.filter(x=>x.ready).map(x=>x.ready));
if(splits.length){const msg=splits.map(({n,sp})=>`「${n}」依「標題 1」偵測到 ${sp.chapters.length} 章：\n`+sp.chapters.slice(0,15).map((c,i)=>`  ${i+1}. ${c.title}（${c.body.replace(/\s/g,'').length} 字）`).join('\n')+(sp.chapters.length>15?`\n  …還有 ${sp.chapters.length-15} 章`:'')+(sp.summary?'\n  ＋「故事簡介」將填入簡介欄':'')+(sp.ignored?`\n  （第一個標題之前的 ${sp.ignored} 字不會匯入）`:'')+'\n  （「目錄」段落會自動略過）').join('\n\n');
if(!confirm(msg+'\n\n章節切分是否正確？按「確定」匯入，按「取消」放棄這次匯入。')){S.assets=snap.a;S.meta=snap.m;toast('已取消匯入');return}}
if(items.length){if(pendSum)S.meta.summary=pendSum;const keep=S.chapters.some(c=>c.body.trim())&&!confirm(`目前已有章節內容。\n按「確定」＝取代為匯入的 ${items.length} 章；按「取消」＝附加在後面。`);
if(!keep){const old=new Map(S.chapters.filter(c=>c.img).map(c=>[c.title,c])),oldAll=new Map(S.chapters.map(c=>[c.title,c])),used=new Set();
items.forEach(c=>{const o2=oldAll.get(c.title);if(o2&&c.kind==='chapter'&&o2.kind!=='chapter')c.kind=o2.kind;const o=old.get(c.title);if(!c.img&&o){c.img=o.img;c.alt=o.alt;used.add(c.title);restored++}});
old.forEach((o,t)=>{if(!used.has(t)&&!items.some(c=>c.img&&c.img.bytes===o.img.bytes))lost.push(t)})}
S.chapters=keep?S.chapters.concat(items):items
S.cur=S.chapters[0].id}
else if(!S.chapters.length)S.chapters=[newCh({title:'第1章'})],S.cur=S.chapters[0].id;
save();renderAll();toast(`匯入完成${items.length?`：${items.length} 章`:''}${restored?`，已依章名接回 ${restored} 張插圖`:''}${notes.length?`（${notes.length} 個檔案失敗）`:''}`);if(notes.length)alert(notes.join('\n'));if(skipped.length)alert('以下檔案不是支援的類型，已略過：\n'+skipped.join('\n')+'\n\n支援：.txt .html .docx .epub .zip .ini、png / jpg 圖片、woff / woff2 / otf / ttf 字型。');if(lost.length)alert('以下章節原本有插圖，但新檔裡找不到同名章節，插圖沒有接回（可能是改過章名或刪除了）：\n\n'+lost.join('\n')+'\n\n需要的話請到該章手動重新選圖。')}

/* ===== 匯出 docx（移植自 epub_to_docx.py） ===== */
const xe=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const plain=s=>s.replace(/<br\s*\/?>/gi,'\n').replace(/<[^>]+>/g,'');
const DMARK='<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:t>＊</w:t></w:r></w:p>';
function docxRuns(line){const re=/<(\/?)([A-Za-z][A-Za-z0-9]*)\b[^<>]*?(\/?)>/g,f={b:0,i:0,c:0};let pos=0,m,out='';
const run=t=>{if(!t)return;const pr=(f.c?'<w:rStyle w:val="JoeZCode"/>':'')+(f.b?'<w:b/>':'')+(f.i?'<w:i/>':'');out+=`<w:r>${pr?`<w:rPr>${pr}</w:rPr>`:''}<w:t xml:space="preserve">${xe(t)}</w:t></w:r>`};
while((m=re.exec(line))){run(line.slice(pos,m.index));pos=re.lastIndex;const cl=m[1]==='/',nm=m[2].toLowerCase();
if(nm==='br'){if(!cl)out+='<w:r><w:br/></w:r>'}else if(nm==='b'||nm==='strong')f.b=cl?0:1;else if(nm==='i'||nm==='em')f.i=cl?0:1;else if(nm==='code'||nm==='kbd'||nm==='samp')f.c=cl?0:1}
run(line.slice(pos));return out}
function docxBody(t){const out=[];let blank=false;for(const raw of(t||'').split(/\r?\n/)){const s=raw.trim();if(!s){blank=true;continue}if(blank&&out.length)out.push(DMARK);blank=false;out.push(`<w:p>${docxRuns(s)}</w:p>`)}return out.join('')}
function docxBlob(){const P=(t,st)=>`<w:p>${st?`<w:pPr><w:pStyle w:val="${st}"/></w:pPr>`:''}<w:r><w:t xml:space="preserve">${xe(t)}</w:t></w:r></w:p>`;
let b=P(S.meta.title||'未命名書籍','Title')+P('目錄','Heading1')+'<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-3" \\h \\z \\u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>（開啟後若目錄是空的，請按 F9 更新功能變數）</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p><w:p><w:r><w:br w:type="page"/></w:r></w:p>';
const paras=t=>plain(t).split('\n').map(x=>x.trim()).filter(Boolean).map(x=>P(x)).join('');
if((S.meta.summary||'').trim())b+=P('故事簡介','Heading1')+paras(S.meta.summary);
S.chapters.forEach(c=>{b+=P(c.title||'(無標題)','Heading1')+docxBody(c.body||'')});
const NS='xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"',H='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
const sty=(id,n,x,o)=>`<w:style w:type="paragraph" w:styleId="${id}"${o?'':''}><w:name w:val="${n}"/><w:basedOn w:val="Normal"/><w:qFormat/>${x}</w:style>`;
const files=[['[Content_Types].xml',H+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/></Types>'],
['_rels/.rels',H+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'],
['word/_rels/document.xml.rels',H+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/></Relationships>'],
['word/settings.xml',H+`<w:settings ${NS}><w:updateFields w:val="true"/></w:settings>`],
['word/styles.xml',H+`<w:styles ${NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="PMingLiU"/><w:sz w:val="24"/><w:lang w:val="en-US" w:eastAsia="zh-TW"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="360" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>${sty('Title','Title','<w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:b/><w:sz w:val="48"/></w:rPr>')}${sty('Heading1','heading 1','<w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="360" w:after="160"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr>')}<w:style w:type="character" w:styleId="JoeZCode"><w:name w:val="JoeZ Code"/><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:eastAsia="Courier New" w:cs="Courier New"/><w:shd w:val="clear" w:color="auto" w:fill="EDEDED"/></w:rPr></w:style></w:styles>`],
['word/document.xml',H+`<w:document ${NS}><w:body>${b}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr></w:body></w:document>`]];
return new Blob([zipWrite(files.map(([name,t])=>({name,data:U8(t)})))],{type:'application/vnd.openxmlformats-officedocument.wordprocessingml.document'})}
/* ===== 介面 ===== */
const thumbMap=new Map();let prevUrls=[];
const urlOf=a=>{let u=thumbMap.get(a.bytes);if(!u){u=URL.createObjectURL(new Blob([a.bytes],{type:mime(a.name)}));thumbMap.set(a.bytes,u)}return u};
function gcThumbs(){const live=new Set();Object.values(S.assets).forEach(a=>a&&live.add(a.bytes));S.chapters.forEach(c=>c.img&&live.add(c.img.bytes));for(const[k,u]of[...thumbMap]){if(!live.has(k)){URL.revokeObjectURL(u);thumbMap.delete(k)}}}
function renderSide(){$('#list').innerHTML=S.chapters.map((c,i)=>`<div class="ch${c.id===S.cur?' on':''}" data-i="${i}"><div><div class="t">${esc(c.title||'(無標題)')}</div><div class="m">${({preface:'序',chapter:'正文',side:'番外',epilogue:'後記'})[c.kind]} · ${(c.body||'').replace(/\s/g,'').length} 字${c.img?' · 插圖':''}</div></div><span><button class="btn s" data-mv="-1">▲</button> <button class="btn s" data-mv="1">▼</button></span></div>`).join('')}
function renderChap(){const c=cur();if(!c)return;$('#ctitle').value=c.title;$('#ckind').value=c.kind;if($('#cbody').value!==c.body)$('#cbody').value=c.body;$('#calt').value=c.alt||'';
$('#cstat').textContent=`字數：${(c.body||'').replace(/\s/g,'').length}`;const t=$('#cthumb');t.innerHTML='';if(c.img){const i=new Image();i.src=urlOf(c.img);t.appendChild(i)}else t.textContent='尚未選擇圖片'}
function renderMeta(){$$('[data-k]').forEach(e=>e.value=S.meta[e.dataset.k]||'');$('#summary').value=S.meta.summary||'';$('#bt').textContent=S.meta.title||'未命名作品';
$('#oToc').value=S.opts.toc;$('#oLat').value=S.opts.latin;$('#oTcy').value=S.opts.tcy;
ASSETS.forEach(([k])=>{const t=$('#th-'+k),a=S.assets[k];t.innerHTML='';if(!a)t.textContent='尚未選擇';else if(k.startsWith('font'))t.textContent=a.name;else{const i=new Image();i.src=urlOf(a);t.appendChild(i)}});
$$('[data-f]').forEach(e=>e.checked=!!S.fix[e.dataset.f]);$('#fTerms').value=S.terms}
function applyTheme(){const idx=((S.theme||0)%THEMES.length+THEMES.length)%THEMES.length;S.theme=idx;const[cls,label]=THEMES[idx];document.body.classList.remove('th-sepia','th-dark','th-teal');if(cls)document.body.classList.add(cls);const b=$('#themeBtn');if(b)b.textContent='配色：'+label}
const hasContent=()=>S.chapters.some(c=>(c.body||'').trim())||(S.meta.title||'').trim();
function bkText(){if(!S.lastBackup)return'尚未備份過';const d=Math.floor((Date.now()-S.lastBackup)/864e5);return'上次備份：'+(d<1?'今天 '+new Date(S.lastBackup).toLocaleTimeString('zh-TW',{hour:'2-digit',minute:'2-digit'}):d+' 天前')}
function updateBk(){const e=$('#bk');if(!e)return;const old=!S.lastBackup||(Date.now()-S.lastBackup)>3*864e5;e.textContent=bkText();e.style.color=old&&hasContent()?'var(--er)':'var(--mu)';e.style.fontSize='12px';e.title='備份＝匯出原稿資料夾 .zip；超過 3 天未備份會顯示紅字'}
function dangerConfirm(t,d){if(!confirm(`【${t}】\n\n${d}\n\n${bkText()}。建議先到「檢查與匯出」匯出「原稿資料夾 .zip」備份。\n\n要繼續嗎？`))return false;return confirm(`最後確認：真的要「${t}」嗎？\n此動作無法復原。`)}
setInterval(()=>updateBk(),60000);
function renderAll(){applyTheme();renderSide();renderChap();renderMeta();updateBk();updateEc();gcThumbs()}
function showTab(t){$$('#nav button').forEach(b=>b.classList.toggle('on',b.dataset.t===t));$$('.tab').forEach(e=>e.classList.toggle('on',e.id==='t-'+t));if(t==='prev')renderPrev();if(t==='out')runCheck()}
/* 預覽：直接使用實際打包的 XHTML 與 CSS */
function renderPrev(){const b=build($('#pMode').value),sel=$('#pPage'),old=sel.value;
sel.innerHTML=b.pages.map(([f,t])=>`<option value="${f}">${esc(t)}</option>`).join('');if(b.pages.some(p=>p[0]===old))sel.value=old;
prevUrls.forEach(u=>URL.revokeObjectURL(u));prevUrls=[];const uc={};
const url=p=>{if(p in uc)return uc[p];const f=b.map['OEBPS/'+p];if(!f)return uc[p]=null;const u=URL.createObjectURL(new Blob([f],{type:mime(p)}));prevUrls.push(u);return uc[p]=u};
let h=dec.decode(b.map['OEBPS/'+sel.value]);
h=h.replace(/<link[^>]*href="([^"]+\.css)"[^>]*\/>/,(m,href)=>`<style>${dec.decode(b.map['OEBPS/'+href]).replace(/url\('\.\.\/([^']+)'\)/g,(x,p)=>`url('${url(p)}')`)}</style>`).replace(/src="([^"]+)"/g,(m,p)=>{const u=url(p);return u?`src="${u}"`:m}).replace(/<a href="[^"]*"/g,'<a href="javascript:void(0)"');
const [w,hh]=$('#pDev').value.split('x');const f=$('#pv');f.width=w;f.height=hh;f.srcdoc=h}
/* 檢查 */
function isbnOk(c){if(c.length===13){let s=0;for(let i=0;i<13;i++)s+=(+c[i])*(i%2?3:1);return s%10===0}
if(c.length===10){let s=0;for(let i=0;i<10;i++){if(c[i]==='X'&&i!==9)return false;s+=(c[i]==='X'?10:+c[i])*(10-i)}return s%11===0}return false}
function specCheck(b){const L=[],er=t=>L.push(['er',t]),names=new Set(b.files.map(f=>f.name));
if(b.files[0].name!=='mimetype'||dec.decode(b.files[0].data)!=='application/epub+zip')er('mimetype 必須是第一個檔案，內容為 application/epub+zip');
const d=new DOMParser().parseFromString(dec.decode(b.map['OEBPS/content.opf']),'application/xml'),items=[...d.getElementsByTagName('item')],ids=items.map(i=>i.getAttribute('id'));
if(new Set(ids).size!==ids.length)er('manifest 有重複的 id');
const hs=new Set(items.map(i=>'OEBPS/'+i.getAttribute('href')));
items.forEach(i=>{const h=i.getAttribute('href');if(!names.has('OEBPS/'+h))er(`manifest 指向不存在的檔案：${h}`)});
b.files.forEach(f=>{if(f.name.startsWith('OEBPS/')&&f.name!=='OEBPS/content.opf'&&!hs.has(f.name))er(`檔案沒有列入 manifest：${f.name}`)});
const idset=new Set(ids);[...d.getElementsByTagName('itemref')].forEach(r=>{if(!idset.has(r.getAttribute('idref')))er(`spine 引用不存在的項目：${r.getAttribute('idref')}`)});
if(!items.some(i=>/(^|\s)nav(\s|$)/.test(i.getAttribute('properties')||'')))er('缺少 nav 導覽文件');
['identifier','title','language'].forEach(t=>{if(!(d.getElementsByTagName('dc:'+t)[0]?.textContent||'').trim())er(`書目缺少 dc:${t}`)});
if(!d.querySelector('meta[property="dcterms:modified"]'))er('書目缺少 dcterms:modified');
b.files.forEach(f=>{if(!/\.(xhtml|css)$/.test(f.name))return;const dir=f.name.slice(0,f.name.lastIndexOf('/')+1),txt=dec.decode(f.data),refs=[];
if(f.name.endsWith('.css'))txt.replace(/url\('([^']+)'\)/g,(m,u)=>{refs.push(u);return m});else new DOMParser().parseFromString(txt,'application/xml').querySelectorAll('[src],[href]').forEach(e=>{const u=e.getAttribute('src')||e.getAttribute('href');if(u)refs.push(u)});
refs.forEach(u=>{if(/^(#|data:|[a-z][a-z0-9+.-]*:)/i.test(u))return;if(!names.has(resolve(dir,u.split('#')[0])))er(`${f.name.replace('OEBPS/','')} 引用了不存在的檔案：${u}`)})});
return L}
function updateEc(){const e=$('#ecCmd');if(!e)return;const n=safe(S.meta.title);e.value=`java -jar epubcheck.jar "${n}_橫版.epub"\njava -jar epubcheck.jar "${n}_直版.epub"`}
function usedChars(){const s=new Set('，。、；：？！「」『』（）《》〈〉【】—…·．・"\'()[]{}<>-_~!@#$%^&*+=/\\|;:,.? \n0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz');
['hor','ver'].forEach(m=>build(m).files.forEach(f=>{if(f.name.endsWith('.xhtml'))for(const ch of dec.decode(f.data).replace(/<[^>]+>/g,''))s.add(ch)}));return[...s].filter(c=>c.charCodeAt(0)>=32||c==='\n').sort().join('')}
function runCheck(){const L=[],ok=(t)=>L.push(['ok',t]),wn=t=>L.push(['wn',t]),er=t=>L.push(['er',t]),m=S.meta;
if(!m.title.trim())er('尚未填寫書名');else ok(`書名：${m.title}`);

const ci=(m.isbn||'').toUpperCase().replace(/[^0-9X]/g,'');if(!ci)wn('ISBN 尚未填寫（版權頁會顯示「待取得ISBN後補上」）');else if(ci.length!==10&&ci.length!==13)er('ISBN 位數不正確（應為 10 或 13 碼）');else if(!isbnOk(ci))er(`ISBN 檢查碼不正確，請核對最後一碼（${m.isbn}）`);else{ok('ISBN 位數與檢查碼正確');if(ci.length===13&&!/^97[89]/.test(ci))wn('13 碼 ISBN 通常以 978 或 979 開頭，請再確認')}
if(!S.assets.cover)wn('沒有封面圖');if(!(m.summary||'').trim())wn('沒有故事簡介');
if(!S.assets.fontR&&!S.assets.fontB)wn('沒有內嵌字型，將使用閱讀器預設字型');
S.chapters.forEach((c,i)=>{if(!(c.body||'').trim())wn(`第 ${i+1} 章「${c.title}」沒有內容`);if(!(c.title||'').trim())wn(`第 ${i+1} 章沒有標題`);if(c.img&&!(c.alt||'').trim())L.push(['wn',`「${c.title}」的插圖沒有替代文字，將視為裝飾圖`])});
const titles=S.chapters.map(c=>c.title);if(new Set(titles).size<titles.length)wn('有重複的章節標題');
['hor','ver'].forEach(mode=>{const b=build(mode);b.W.forEach(w=>wn(`[${mode==='ver'?'直版':'橫版'}] ${w}`));let bad=0;
b.files.forEach(f=>{if(!f.name.endsWith('.xhtml')&&!f.name.endsWith('.opf')&&!f.name.endsWith('.ncx'))return;const d=new DOMParser().parseFromString(dec.decode(f.data),'application/xml');const pe=d.getElementsByTagName('parsererror')[0];if(pe){bad++;er(`[${mode==='ver'?'直版':'橫版'}] ${f.name} 不是合法 XML：${pe.textContent.split('\n')[0].slice(0,120)}`)}});
if(!bad)ok(`${mode==='ver'?'直版':'橫版'}：所有 XHTML / OPF / NCX 結構檢查通過（正式上架前仍建議跑 epubcheck）`);specCheck(b).forEach(([c,t])=>L.push([c,`[${mode==='ver'?'直版':'橫版'}] ${t}`]))});
$('#checks').innerHTML=L.map(([c,t])=>`<div class="ck ${c}">${c==='ok'?'✔':c==='wn'?'⚠':'✖'} ${esc(t)}</div>`).join('');
$('#oChars').textContent=`全書不重複用字：${usedChars().length} 個`}
/* 匯出 */
function folderZip(){const f=[],pad=(n)=>String(n).padStart(2,'0'),m=S.meta;f.push({name:'metadata.ini',data:U8('\uFEFF'+buildIni())});
const A=S.assets;[['cover','cover'],['bg','background'],['titleLogo','Joez'],['pubLogo','WenYao']].forEach(([k,n])=>A[k]&&f.push({name:n+ex(A[k].name),data:A[k].bytes}));
['fontR','fontB'].forEach(k=>A[k]&&f.push({name:A[k].name,data:A[k].bytes}));
S.chapters.forEach((c,i)=>{let t=safe(c.title||'chapter');if(c.kind==='preface'&&!/序/.test(t))t='【序】'+t;if(c.kind==='side'&&!/番外|外傳/.test(t))t='【番外】'+t;if(c.kind==='epilogue'&&!/後記|跋/.test(t))t='【後記】'+t;
const nm=`${c.kind==='preface'?'00':pad(i+1)}_${t}`;f.push({name:nm+'.txt',data:U8('\uFEFF'+(c.body||'').replace(/\r?\n/g,'\r\n'))});
if(c.img){f.push({name:nm+(ex(c.img.name)||'.jpg'),data:c.img.bytes});if((c.alt||'').trim())f.push({name:nm+'.ini',data:U8('\uFEFF'+c.alt.trim()+'\r\n')})}});
return new Blob([zipWrite(f)],{type:'application/zip'})}
function doExport(x){const m=S.meta;
if(x==='epub-hor'||x==='epub-ver'){const b=build(x.slice(5));dl(b.name,epubBlob(b))}
else if(x==='epub-both'){['hor','ver'].forEach((md,i)=>setTimeout(()=>{const b=build(md);dl(b.name,epubBlob(b))},i*700))}
else if(x==='docx')dl(safe(m.title)+'.docx',docxBlob());
else if(x==='folder')dl(safe(m.title)+'_原稿.zip',folderZip());
else if(x==='ini')dl('metadata.ini','\uFEFF'+buildIni());
else if(x==='chars')dl('chars.txt',usedChars());
if(x==='folder'){S.lastBackup=Date.now();save();updateBk()}
const ep=x.startsWith('epub');toast(ep?'已開始下載。上架前請務必再用 EPUBCheck 驗證':'已開始下載',ep?5500:2600)}
/* 事件 */
function init(){
$('#fields').innerHTML=FIELDS.map(([k,l])=>`<label>${l}<input type="text" data-k="${k}"></label>`).join('');
$('#assets').innerHTML=ASSETS.map(([k,l])=>`<div><div style="font-weight:600;font-size:13px;margin-bottom:3px">${l}</div><div class="thumb" id="th-${k}"></div><div class="row" style="margin-top:6px"><label style="display:inline-block"><span class="btn s">選檔</span><input type="file" hidden data-a="${k}" accept="${k.startsWith('font')?'.woff,.woff2,.otf,.ttf':'image/png,image/jpeg'}"></label><button class="btn s" data-ax="${k}">移除</button></div></div>`).join('');
$('#fixopts').innerHTML=FIXOPTS.map(([k,l])=>`<label class="chk"><input type="checkbox" data-f="${k}">${l}</label>`).join('');
$('#nav').onclick=e=>e.target.dataset.t&&showTab(e.target.dataset.t);
document.body.addEventListener('input',e=>{const t=e.target;
if(t.dataset.k){S.meta[t.dataset.k]=t.value;$('#bt').textContent=S.meta.title||'未命名作品'}
else if(t.id==='summary')S.meta.summary=t.value;
else if(t.id==='ctitle'){cur().title=t.value;renderSide()}
else if(t.id==='cbody'){cur().body=t.value;$('#cstat').textContent=`字數：${t.value.replace(/\s/g,'').length}`;renderSide()}
else if(t.id==='calt')cur().alt=t.value;
else if(t.id==='fTerms')S.terms=t.value;
else if(t.id==='oTcy')S.opts.tcy=Math.max(0,parseInt(t.value)||0);
else return;save()});
document.body.addEventListener('change',async e=>{const t=e.target;
if(t.id==='ckind'){cur().kind=t.value;renderSide()}
else if(t.id==='oToc')S.opts.toc=t.value;else if(t.id==='oLat')S.opts.latin=t.value;
else if(t.dataset.f)S.fix[t.dataset.f]=t.checked;
else if(t.dataset.a&&t.files[0]){const f=t.files[0];S.assets[t.dataset.a]={name:f.name,bytes:new Uint8Array(await f.arrayBuffer())};t.value='';renderMeta()}
else if(t.id==='cimg'&&t.files[0]){const f=t.files[0],c=cur();c.img={name:f.name,bytes:new Uint8Array(await f.arrayBuffer())};t.value='';renderChap();renderSide()}
else if(t.id==='fImp'){await importFiles(t.files);t.value=''}
else if(['pMode','pPage','pDev'].includes(t.id))renderPrev();
else return;save()});
document.body.addEventListener('click',e=>{const t=e.target.closest('button,.ch');if(!t)return;
if(t.dataset.ax){delete S.assets[t.dataset.ax];renderMeta();save()}
else if(t.dataset.mv){const i=+t.closest('.ch').dataset.i,j=i+ +t.dataset.mv;if(j>=0&&j<S.chapters.length){[S.chapters[i],S.chapters[j]]=[S.chapters[j],S.chapters[i]];renderSide();save()}e.stopPropagation()}
else if(t.classList.contains('ch')){S.cur=S.chapters[+t.dataset.i].id;renderSide();renderChap();showTab('chap');save()}
else if(t.dataset.w){const a=$('#cbody'),s=a.selectionStart,z=a.selectionEnd;a.setRangeText(`<${t.dataset.w}>${a.value.slice(s,z)}</${t.dataset.w}>`,s,z,'end');a.dispatchEvent(new Event('input',{bubbles:true}));a.focus()}
else if(t.dataset.x)doExport(t.dataset.x)});
$('#addCh').onclick=()=>{const c=newCh({title:`第${S.chapters.length+1}章`});S.chapters.push(c);S.cur=c.id;renderSide();renderChap();showTab('chap');save()};
const delCh=()=>{if(S.chapters.length<2)return toast('至少需保留一章');const c=cur();if(!confirm(`確定刪除「${c.title||'(無標題)'}」？此動作無法復原。`))return;const i=S.chapters.findIndex(x=>x.id===c.id);S.chapters.splice(i,1);S.cur=S.chapters[Math.max(0,i-1)].id;renderSide();renderChap();save();toast('已刪除章節')};
$('#cDel').onclick=delCh;$('#delCh').onclick=delCh;
$('#cPrev').onclick=()=>{const i=S.chapters.findIndex(c=>c.id===S.cur);if(i>0){S.cur=S.chapters[i-1].id;renderSide();renderChap()}};
$('#cNext').onclick=()=>{const i=S.chapters.findIndex(c=>c.id===S.cur);if(i<S.chapters.length-1){S.cur=S.chapters[i+1].id;renderSide();renderChap()}};
$('#cBlank').onclick=()=>{const c=cur();c.body=(c.body||'').replace(/\n{3,}/g,'\n\n').trim();renderChap();renderSide();save()};
$('#cimgX').onclick=()=>{cur().img=null;renderChap();renderSide();save()};
$('#themeBtn').onclick=()=>{S.theme=((S.theme||0)+1)%THEMES.length;applyTheme();save();toast(`已切換至「${THEMES[S.theme][1]}」配色`)};
$('#clearData').onclick=async()=>{if(!dangerConfirm('資料清除','書目、章節、簡介與已載入的圖片/字型都會清空，但視窗不會關閉。'))return;
clearTimeout(svT);UNDO=null;
const first=newCh({title:'第1章'});
S={...S,meta:newMeta(),chapters:[first],assets:{},cur:first.id,lastBackup:0};
try{const db=await idb();await new Promise(r=>{const q=db.transaction('p','readwrite').objectStore('p').put(S,'cur');q.onsuccess=q.onerror=()=>r()});$('#saved').textContent='已清除並暫存'}catch(e){$('#saved').textContent='已清除（無法暫存）'}
renderAll();toast('已清空所有資料')};
$('#quitNoSave').onclick=async()=>{if(!dangerConfirm('關閉不存檔離開','瀏覽器內的暫存會被清除，這次的所有編輯都不會保留。'))return;
NOSAVE=true;clearTimeout(svT);try{const db=await idb();await new Promise(r=>{const q=db.transaction('p','readwrite').objectStore('p').delete('cur');q.onsuccess=q.onerror=()=>r()})}catch(e){}
thumbMap.forEach(u=>URL.revokeObjectURL(u));prevUrls.forEach(u=>URL.revokeObjectURL(u));window.close();
document.body.innerHTML='<div style="padding:60px 20px;text-align:center;font:16px/1.8 sans-serif"><b>已清除暫存，這次的編輯沒有保留。</b><br>現在可以直接關閉這個分頁。<br><button onclick="location.reload()" style="margin-top:14px;padding:6px 14px">重新開始新專案</button></div>'};
$('#fPrev').onclick=previewFix;$('#fRun').onclick=runFix;$('#ecCopy').onclick=async()=>{const e=$('#ecCmd');try{await navigator.clipboard.writeText(e.value)}catch(x){e.select();document.execCommand('copy')}toast('已複製指令')};$('#fUndo').onclick=undoFix;$('#oCheck').onclick=runCheck;
const dz=$('#drop');['dragover','dragenter'].forEach(v=>dz.addEventListener(v,e=>{e.preventDefault();dz.classList.add('hot')}));['dragleave','drop'].forEach(v=>dz.addEventListener(v,e=>{e.preventDefault();dz.classList.remove('hot')}));
dz.addEventListener('drop',e=>importFiles(e.dataTransfer.files));
}
init();
loadSaved().then(d=>{if(d&&d.chapters&&d.chapters.length){S={...S,...d,meta:fixMeta({...newMeta(),...d.meta}),opts:{...S.opts,...d.opts},fix:{...S.fix,...d.fix}};if(!S.terms)S.terms=TERMS0}renderAll()});
renderAll();
</script>
</body>
</html>
