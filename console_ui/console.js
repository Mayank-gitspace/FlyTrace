"use strict";
const $=id=>document.getElementById(id);
const send=(type,fields={})=>parent.postMessage({isStreamlitMessage:true,type:"streamlit:"+type,...fields},"*");
const text=(id,value)=>{$(id).textContent=value==null?"":value};
const node=(tag,value)=>Object.assign(document.createElement(tag),{textContent:value});
const opts=(id,pairs)=>$(id).replaceChildren(...pairs.map(([v,t])=>new Option(t,v)));
let runs={},key="",now=0,timer=null,reply="",model=null,focus="",pending=false,demoKey="",answered=null,syncing=false,pinned="",lastLook="";
const SITES=[["Main Gate",22,64],["Perimeter Fence",42,22],["Loading Bay",78,32],["Garage",78,64],["Drone Dock",50,48]];
const sitePos=Object.fromEntries(SITES.map(([name,x,y])=>[name,[x,y]]));
const run=()=>runs[key];
const at=(bag,t)=>bag?.[t]??bag?.[String(t)];
function stop(){clearInterval(timer);timer=null;text("play","Play")}
function showAnswer(){
  const box=$("answer");
  box.replaceChildren();
  if(!answered||now<answered.second) return;
  box.append(node("span",answered.text));
  if(answered.note){const note=node("small",answered.note);note.className="note";box.append(note)}
}
function markPending(on){
  pending=on;
  const typed=!run()||run().custom===true||key==="Juniper Gate"||key==="Orchard Gate";
  $("tests").disabled=on;
  $("model").disabled=on||typed;
  $("dropout").disabled=on;
  const analyze=document.querySelector("#custom button");
  const ask=document.querySelector("#qa button");
  if(analyze)analyze.disabled=on;
  if(ask)ask.disabled=on;
  document.querySelectorAll("[data-q]").forEach(b=>{b.disabled=on});
}
function action(name,fields={}){
  if(pending)return;
  markPending(true);
  send("setComponentValue",{dataType:"json",value:{id:crypto.randomUUID(),key,second:now,action:name,...fields}});
}
function choose(k){
  stop();key=k;now=0;focus="";model=null;answered=null;pinned="";lastLook="";$("scenario").value=k;
  for(const id of ["query","answer","added","question"]) {if("value" in $(id))$(id).value="";else text(id,"")}
  $("object").selectedIndex=0;$("lo").value=0;$("hi").value=run().duration;
  opts("where",[["","All zones"],...Array.from(new Set(run().frames.map(f=>f.zone).filter(Boolean))).map(x=>[x,x])]);
  draw();table();showAnswer();
}
function jump(t,id=""){stop();now=t;focus=id;model=null;if(answered&&now<answered.second)answered=null;showAnswer();draw()}
function clock(t){if(!run().clock0.includes(":"))return t+" s";const a=run().clock0.split(":").map(Number);return new Date((a[0]*3600+a[1]*60+a[2]+t)*1000).toISOString().slice(11,19)}
function siteFor(name){
  const place=(name||"").toLowerCase();
  if(place.includes("dock"))return "Drone Dock";
  if(place.includes("fence")||place.includes("perimeter"))return "Perimeter Fence";
  if(place.includes("bay")||place.includes("loading"))return "Loading Bay";
  if(place.includes("garage")||place.includes("orchard"))return "Garage";
  if(place.includes("gate")||place.includes("juniper"))return "Main Gate";
  return "";
}
function repeatNotes(visits){
  const groups={};
  for(const visit of visits.filter(v=>String(v.label).startsWith("Visit ")&&(v.ready??v.frames[0].second)<=now)){
    const phrase=visit.frames[0].caption.split(/ at /i)[0];
    (groups[phrase]||=[]).push(visit);
  }
  return Object.entries(groups).filter(([,list])=>list.length>=2).map(([phrase,list])=>({phrase,count:list.length,frames:list.flatMap(v=>v.frames)}));
}
function place(el,xy){el.hidden=!xy;if(!xy)return;el.style.left=xy[0]+"%";el.style.top=xy[1]+"%"}
function draw(){
  const r=run(), frames=r.frames.filter(f=>f.second<=now), frame=frames.find(f=>f.frame_id===focus&&f.second===now)||frames.at(-1);
  const fs=r.findings.filter(f=>f.second<=now), alerts=fs.filter(f=>f.alert), watch=fs.filter(f=>f.result==="fence_presence");
  const t=Math.max(...Object.keys(r.stats).map(Number).filter(x=>x<=now)), counts=at(r.stats,t);
  const labels=["Indexed frames","Observed object types","Security alerts","Repeated captions"];
  $("metrics").replaceChildren(...labels.map((label,i)=>{const d=node("div",label);d.className="metric";d.append(node("b",i?counts[i]:counts[0]+" / "+r.frames.length));return d}));
  const pill=$("status");
  if(alerts.length){pill.textContent="ALERT";pill.className="pill alert"}
  else if(watch.length){pill.textContent="WATCH";pill.className="pill watch"}
  else if(timer){pill.textContent="PATROLLING";pill.className="pill live"}
  else {pill.textContent="STANDBY";pill.className="pill"}
  text("time",(frame?.frame_id||"--")+" / "+clock(now));
  text("scene",frame?.sentence||frame?.caption||"Press Play or Step +1 to move the clock.");
  const latest=rows=>rows.filter(x=>Number(x.second)<=now).at(-1);
  const pos=latest(r.position), bat=latest(r.battery), sample=latest(r.telemetry);
  const droneSite=siteFor(pos?.location)||siteFor(frame?.zone)||"Main Gate";
  const frameSite=siteFor(frame?.zone)||droneSite;
  const look=pinned||droneSite;
  const lookAt=sitePos[look]||sitePos["Main Gate"];
  const realPlace=pos?.location||frame?.zone||"";
  text("location","ZONE: "+look+(realPlace&&realPlace!==look?" · "+realPlace:""));
  text("telemetry","ALT: "+(pos?pos.altitude_m+" m":"--")+" · BAT: "+(bat?bat.battery_percent+"%":"--")+" · "+(sample?.drone_status||"no status"));
  text("gps","GPS: "+lookAt[0]+", "+lookAt[1]+" site plan");
  const seenAt=name=>frames.some(f=>siteFor(f.zone)===name)||(r.position||[]).some(p=>Number(p.second)<=now&&siteFor(p.location)===name);
  text("site-note",pinned&&pinned!==droneSite?(seenAt(pinned)?"":"No observation at "+pinned+" through this second. Aircraft is at "+droneSite+"."):"");
  syncing=true;$("site").value=look;queueMicrotask(()=>{syncing=false});
  const repeats=repeatNotes(r.visits||[]);
  const repeated=new Set(repeats.flatMap(note=>note.frames.map(row=>row.frame_id)));
  const moved=lastLook!==""&&lastLook!==look;lastLook=look;
  $("pins").replaceChildren(...SITES.map(([name,x,y])=>{const pin=node("span",name);pin.className="pin"+(name===droneSite||name===frameSite?" active":"")+(name===pinned?" focus":"");pin.style.left=x+"%";pin.style.top=y+"%";return pin}));
  place($("drone-point"),sitePos[droneSite]);
  const onFrame=(f,row)=>row&&Number(row.second)<=now&&row.frame_id===frame?.frame_id;
  const cited=alerts.some(f=>(f.evidence||[]).some(e=>onFrame(f,e)));
  const watched=watch.some(f=>(f.evidence||[]).some(e=>onFrame(f,e)));
  const tags=frame&&now-frame.second<=3?frame.tags:[];
  place($("detection"),tags.length?sitePos[frameSite]:null);
  const rank=cited?"CRITICAL":watched?"SUSPICIOUS":frame&&repeated.has(frame.frame_id)?"WARNING":"";
  text("class-name",(tags.join(" + ")||"object").toUpperCase()+(rank?" · "+rank:""));
  $("detection").classList.toggle("severe",rank==="CRITICAL");
  $("detection").classList.toggle("watch",rank==="SUSPICIOUS");
  $("detection").classList.toggle("warn",rank==="WARNING");
  const travel=cited?"alerting":watched?"suspicious":(timer||moved)?"moving":"";
  $("feed").className="feed"+(travel?" "+travel:"");
  $("ticker").className="ticker"+(travel?" "+travel:"");
  const span=$("progress");
  const portion=r.duration?Math.min(100,now/r.duration*100):0;
  span.style.width=portion+"%";
  $("progress-track").setAttribute("aria-valuenow",String(now));
  $("progress-track").setAttribute("aria-valuemax",String(r.duration));
  text("progress-label",now+" / "+r.duration+" s");
  text("summary",model?.second===now?model.text:at(r.story,t));
  text("source",model?.second===now?model.source:at(r.summaries,t));
  const typed=r.custom===true||key==="Juniper Gate"||key==="Orchard Gate";
  $("model").disabled=pending||typed;
  $("model").title=typed?"Model summaries stay off for a session you typed in.":"Optional sentence. Alerts still come only from the rules.";
  const seen=row=>row&&Number(row.second)<=now;
  const cards=[];
  for(const f of alerts.slice().reverse()){
    const evidence=(f.evidence||[]).filter(seen);
    const d=node("article","");d.className="alert-card critical";
    const last=evidence.at(-1);
    const where=siteFor(last?.zone)||siteFor(last?.caption)||"Main Gate";
    d.append(node("b","CRITICAL · "+where+" · "+clock(f.second)),node("p",f.title),node("p",f.why),node("p","Recommendation: "+f.action));
    for(const row of evidence){const b=node("button",row.frame_id+" / "+row.second+" s / "+row.caption);b.onclick=()=>{pinned="";jump(row.second,row.frame_id)};d.append(b)}
    for(const rec of f.records||[]) d.append(node("p",rec.record_id+" / "+rec.gate+" / "+rec.decision));
    cards.push(d);
  }
  for(const f of watch.slice().reverse()){
    const evidence=(f.evidence||[]).filter(seen);
    const d=node("article","");d.className="alert-card suspicious";
    const last=evidence.at(-1);
    const where=siteFor(last?.zone)||siteFor(last?.caption)||"Main Gate";
    d.append(node("b","SUSPICIOUS · "+where+" · "+clock(f.second)),node("p",f.title),node("p",f.why),node("p","Recommendation: "+f.action));
    for(const row of evidence){const b=node("button",row.frame_id+" / "+row.second+" s / "+row.caption);b.onclick=()=>{pinned="";jump(row.second,row.frame_id)};d.append(b)}
    cards.push(d);
  }
  const unverified=fs.filter(f=>f.result==="unverified_presence");
  for(const f of unverified.slice().reverse()){
    const evidence=(f.evidence||[]).filter(seen);
    const d=node("article","");d.className="alert-card warning";
    const last=evidence.at(-1);
    const where=siteFor(last?.zone)||siteFor(last?.caption)||"Main Gate";
    d.append(node("b","WARNING · "+where+" · "+clock(f.second)),node("p",f.title),node("p",f.why),node("p","Recommendation: "+f.action));
    for(const row of evidence){const b=node("button",row.frame_id+" / "+row.second+" s / "+row.caption);b.onclick=()=>{pinned="";jump(row.second,row.frame_id)};d.append(b)}
    cards.push(d);
  }
  const words={2:"twice",3:"three times"};
  for(const note of repeats){
    const d=node("article","");d.className="alert-card warning";
    const where=siteFor(note.frames.at(-1)?.zone)||"Main Gate";
    d.append(node("b","WARNING · "+where+" · "+clock(note.frames.at(-1).second)),node("p",note.phrase[0].toUpperCase()+note.phrase.slice(1)+" observed "+(words[note.count]||note.count+" times")+"."),node("p","Recommendation: Review the cited frames."));
    for(const row of note.frames){const b=node("button",row.frame_id+" / "+row.second+" s");b.onclick=()=>{pinned="";jump(row.second,row.frame_id)};d.append(b)}
    cards.push(d);
  }
  const warnings=unverified.length+repeats.length;
  const parts=[];
  if(alerts.length)parts.push(alerts.length+" critical");
  if(watch.length)parts.push(watch.length+" suspicious");
  if(warnings)parts.push(warnings+" warning");
  $("alert-count").textContent=parts.length?parts.join(" · "):"0 alerts";
  $("alerts").replaceChildren(...cards);
  if(!cards.length) text("alerts","No security alerts through this second.");
  const logs=[...frames.map(f=>[f.second,"FRAME",f.frame_id+" / "+f.caption]),...fs.map(f=>{const kind=f.alert?"ALERT":f.result==="fence_presence"?"SUSPICIOUS":"FINDING";const ids=(f.evidence||[]).filter(seen).map(e=>e.frame_id).join(", ");return [f.second,kind,f.title+" / "+ids+(f.records||[]).map(a=>" / "+a.record_id+" "+a.decision).join("")]}),...r.warnings.filter(w=>w.second<=now).map(w=>[w.second,"BATTERY",w.text]),...r.visits.filter(v=>(v.ready??v.frames[0].second)<=now).map(v=>[v.ready??v.frames[0].second,"VEHICLE",v.label+" / "+v.frames.map(f=>f.frame_id).join(", ")])].sort((a,b)=>b[0]-a[0]);
  $("logs").replaceChildren(...logs.map(([s,type,msg])=>{const d=node("div","");d.className="item";const title=node("strong",clock(s)+" / "+type);title.className=type==="ALERT"?"alert":type==="SUSPICIOUS"?"suspicious":type==="BATTERY"?"warning":"ok";d.append(title,node("span",msg));return d}));
  $("step").disabled=!r.frames.some(f=>f.second>now);
}
function table(){
  const tag=$("object").value, zone=$("where").value, q=$("query").value.toLowerCase();
  const rows=run().frames.filter(f=>f.second>=Number($("lo").value)&&f.second<=Number($("hi").value)&&(!zone||f.zone===zone)&&f.caption.toLowerCase().includes(q)&&(tag==="All objects"||f.tags.includes(tag)||tag==="vehicle"&&f.tags.some(n=>["truck","car","van"].includes(n))));
  $("table").replaceChildren(...rows.map(f=>{const tr=node("tr","");tr.append(node("td",clock(f.second)),node("td",f.zone),node("td",f.tags.join(", ")||"—"));const td=node("td",""),b=node("button",f.frame_id);b.onclick=()=>{pinned="";jump(f.second,f.frame_id)};td.append(b,document.createTextNode(" "+f.caption));tr.append(td);return tr}));
  if(!rows.length){const tr=node("tr","");const td=node("td","No matching frames.");td.colSpan=4;tr.append(td);$("table").append(tr)}
}
function meanDelay(items){
  const nums=items.map(r=>r.delay).filter(d=>d!=="none"&&d!=null).map(d=>parseFloat(d)).filter(n=>!Number.isNaN(n));
  if(!nums.length) return "no true detections";
  const mean=nums.reduce((s,n)=>s+n,0)/nums.length;
  return Number(mean.toPrecision(6)).toString()+" s";
}
function showComparison(rows){
  const groups={};
  for(const row of rows) (groups[row.rule]||=[]).push(row);
  $("compare-totals").replaceChildren(...Object.entries(groups).map(([name,items])=>{
    const falseAlerts=items.reduce((s,r)=>s+Number(r.false_alert),0);
    const misses=items.reduce((s,r)=>s+Number(r.miss),0);
    return node("p",name+": false alerts "+falseAlerts+" / misses "+misses+" / mean delay "+meanDelay(items));
  }));
  $("cases").replaceChildren(...rows.map(r=>{const tr=node("tr","");[r.case,r.rule,r.false_alert,r.miss,r.delay].forEach(v=>tr.append(node("td",String(v))));return tr}));
}
$("scenario").onchange=e=>choose(e.target.value);
$("reset").onclick=()=>choose(key);
$("step").onclick=()=>{pinned="";const next=run().frames.map(f=>f.second).filter(s=>s>now);if(next.length)jump(Math.min(...next))};
function play(){pinned="";stop();text("play","Pause");timer=setInterval(()=>{if(now>=run().duration){stop();draw();return}now=Math.min(now+1,run().duration);focus="";showAnswer();if(now>=run().duration)stop();draw()},1000/Number($("speed").value));draw()}
opts("site",[["follow","Follow the drone"],...SITES.map(([name])=>[name,name])]);
$("site").onchange=()=>{
  if(syncing)return;
  const value=$("site").value;
  if(value==="follow"){pinned="";draw();return}
  pinned=value;
  const frames=run().frames.filter(f=>f.second<=now&&siteFor(f.zone)===value);
  const positions=(run().position||[]).filter(p=>Number(p.second)<=now&&siteFor(p.location)===value);
  if(frames.length)jump(frames.at(-1).second,frames.at(-1).frame_id);
  else if(positions.length)jump(Number(positions.at(-1).second));
  else draw();
};
$("play").onclick=()=>{if(timer){stop();draw();return}if(now>=run().duration){now=0;focus="";answered=null;showAnswer()}play()};
$("demo").title="Play the selected scenario from the start.";
$("demo").onclick=()=>{if(key){choose(key);play()}};
$("speed").onchange=()=>{if(timer)play()};
$("dropout").onchange=()=>{if(syncing)return;stop();action("dropout",{on:$("dropout").checked})};
$("tests").onclick=()=>action("tests");
$("model").onclick=()=>{stop();action("model")};
$("custom").onsubmit=e=>{e.preventDefault();stop();action("inject",{time:Number($("second").value),zone:$("zone").value,status:$("drone-status").value,caption:$("caption").value})};
$("qa").onsubmit=e=>{e.preventDefault();stop();action("ask",{question:$("question").value})};
document.querySelectorAll("[data-q]").forEach(b=>b.onclick=()=>{$("question").value=b.dataset.q;$("qa").requestSubmit()});
document.querySelectorAll("[data-filter]").forEach(b=>b.onclick=()=>{$("object").value=b.dataset.filter;table()});
for(const id of ["lo","hi","query","where","object"])$(id).oninput=table;
window.addEventListener("message",e=>{
  if(e.source!==parent||e.data.type!=="streamlit:render")return;
  const a=e.data.args;runs=a.runs;demoKey=a.default_key;
  opts("scenario",Object.entries(runs).map(([k,r])=>[k,r.label]));
  syncing=true;$("dropout").checked=!!a.dropout;syncing=false;
  showComparison(a.comparison||[]);
  if(!key||!runs[key]){opts("zone",a.zones.map(x=>[x,x]));opts("drone-status",a.statuses.map(x=>[x,x||"No sample"]));choose(a.default_key)}
  else{$("scenario").value=key;draw();table()}
  const res=a.reply||{};
  if(res.id&&res.id!==reply){
    markPending(false);reply=res.id;
    if(res.action==="tests"){
      $("testout").replaceChildren(...(res.checks||[]).map(c=>{const line=node("div",(c.pass?"Pass":"Fail")+" · "+c.name);line.className=c.pass?"pass":"fail";return line}));
    }
    if(res.action==="inject"){if(res.selected){choose(res.selected);jump(res.second)}text("added",res.text)}
    if(res.action==="dropout"&&res.selected&&res.selected!==key)choose(res.selected);
    if(res.key===key){
      if(res.action==="model"){model={second:res.second,text:res.text,source:res.source};draw()}
      if(res.action==="ask"){answered={second:res.second,text:res.text,note:res.note||""};showAnswer()}
      if(res.text&&res.action!=="ask"&&res.action!=="model"&&res.action!=="inject")text("added",res.text);
    }
  }
});
new ResizeObserver(()=>send("setFrameHeight",{height:Math.ceil(document.querySelector("main").getBoundingClientRect().height)+8})).observe(document.querySelector("main"));
send("componentReady",{apiVersion:1});
