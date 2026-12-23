"use strict";
const $ = id => document.getElementById(id);
const paths = {
 key:"M14 4a5.5 5.5 0 1 1-2 10L8 18H5v3H2v-5l7-7a5.5 5.5 0 0 1 5-5 M16 8h.1",
 lab:"M9 3h6M10 3v6L4 19q-1 2 2 2h12q3 0 2-2L14 9V3M8 14h8",
 list:"M8 5H5v16h14V5h-3M9 3h6v4H9zM9 14l2 2 4-5",
 chat:"M4 4h16v13H9l-5 4zM8 9h8m-8 4h5",
 time:"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2",
 hash:"M10 3 6 21M18 3l-4 18M4 9h17M3 15h17",
 copy:"M9 9h11v12H9zM5 15H3V3h11v2",
 qr:"M3 3h6v6H3zM15 3h6v6h-6zM3 15h6v6H3zM15 15h2v3h4v3M15 21h.1M21 14v.1",
 arrow:"M4 12h16m-7-7 7 7-7 7",
 reset:"M3 4v6h6M4 9a9 9 0 1 1 0 7",
 history:"M3 4v6h6M4 9a9 9 0 1 1 0 7M12 8v5l3 2",
 download:"M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
 play:"M6 3v18l14-9z",close:"M5 5l14 14M19 5 5 19",
 lock:"M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4M12 15v2",
 done:"M4 12l5 5L20 6", phone:"M6 2h12v20H6zM11 18h2"
};
function icon(key){
 return '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+paths[key]+'"/></svg>';
}
document.querySelectorAll("[data-i]").forEach(i=>i.innerHTML=icon(i.dataset.i));
for(let j=0;j<36;j++){
 const p=document.createElementNS("http://www.w3.org/2000/svg","path");
 p.setAttribute("d","M "+(174+j*4)+" 380 C "+(420+j*4)+" "+(208+j*5)+" "+(198+j*6)+" "+(58+j*5)+" 580 "+(-40+j*6));
 p.setAttribute("stroke","#77e5da");p.setAttribute("opacity",0.10+j*0.002);
 p.setAttribute("stroke-width","0.85");p.setAttribute("fill","none");$("waves").append(p);
}

let mode="totp", state=null, offset=0, page="auth", locked=false, refreshing=false;
let report=null, standards=null, clearQR, copyTime, seq=0;
const modal=$("modal"), otp=$("otp");
const messages={ok:"Đã xác thực",invalid:"Mã sai, hết hạn hoặc đã dùng",locked:"Tạm khóa",format:"Cần đủ 6 chữ số"};
function error(msg=""){
 $("error").hidden=!msg; $("error").textContent=msg;
}
async function api(action, params={}){
 const data={action,mode,label:state?.label,...params};
 let response;
 try {
   response=await fetch("/api",{method:"POST",headers:{"Content-Type":"application/json","X-Lab":document.querySelector('meta[name="lab"]').content},body:JSON.stringify(data),signal:AbortSignal.timeout(8000)});
 } catch {
   throw Error("Mất kết nối với Python. Kiểm tra cửa sổ chạy ứng dụng rồi tải lại trang.");
 }
 const body=await response.json();
 if(!response.ok)throw Error(body.error||"Không thể thực hiện yêu cầu.");
 return body;
}
function feedback(msg="Mỗi mã chỉ được chấp nhận một lần.",cls=""){
 $("feedback").className=cls;
 $("feedback").innerHTML='<i>'+icon(cls==="ok"?"done":cls==="bad"?"close":"lock")+'</i>';
 $("feedback").append(msg);
}
function pin(){
 const value=otp.value.replace(/[\s-]/g,"");
 if(value.length>6 || /[^0-9]/.test(value)){
  otp.value="";
  feedback("Vui lòng nhập đúng 6 chữ số.","bad");
 }else otp.value=value;
 [...$("digits").children].forEach((s,i)=>{s.textContent=otp.value[i]||"";s.classList.toggle("active",i===otp.value.length);});
 $("digits").classList.toggle("done",otp.value.length===6);
 $("check").disabled=!state||locked||otp.value.length!==6||state.remaining>0;
}
otp.oninput=()=>{if(state&&!state.remaining)feedback();pin()};
otp.onclick=()=>otp.setSelectionRange(otp.value.length,otp.value.length);
function table(id,columns,rows){
 const box=document.createElement("div");box.className="scroll";
 const t=document.createElement("table"),head=t.createTHead().insertRow(),body=t.createTBody();
 columns.forEach(text=>{const th=document.createElement("th");th.scope="col";th.textContent=text;head.append(th)});
 for(const row of rows){
   const tr=body.insertRow();
   for(const val of row)tr.insertCell().append(val);
 }
 box.append(t);$(id).replaceChildren(box);
}
function badge(msg,ok){
 const el=document.createElement("span");el.className="result"+(ok?"":" bad");el.textContent=msg;return el;
}
const local=t=>new Date(t*1000).toLocaleTimeString("vi-VN",{hour12:false});
function render(s){
 state={...s};delete state.qr;
 const time=mode==="totp", phone=s.phone;
 $("src").textContent=phone?"GOOGLE AUTHENTICATOR":"BỘ SINH MÃ TRÊN MÁY";
 $("type").textContent=mode.toUpperCase();
 $("code").classList.toggle("phone",phone);
 $("code").textContent=phone?(s.paired?"Đã kết nối":"Chờ xác thực"):s.code.slice(0,3)+" "+s.code.slice(3);
 $("phoneHint").hidden=!phone;
 $("phoneHint").textContent="Xem mã của "+s.label+" trên điện thoại.";
 $("copy").hidden=phone&&s.paired;
 $("copy").querySelector("i").innerHTML=icon(phone?"qr":"copy");
 $("copy").querySelector("span").textContent=phone?"Hiện lại QR":"Sao chép mã";
 $("change").querySelector("i").innerHTML=icon(phone?"reset":"qr");
 $("change").querySelector("span").textContent=phone?"Dùng mã trên máy":"Ghép điện thoại";
 $("unit").textContent=time?"giây":"bộ đếm";
 $("policy").textContent=time?"6 chữ số · 30 giây":"6 chữ số · Theo lượt";
 $("session").textContent="Phiên "+s.label+"  ·  "+(time?"Cho phép lệch ±1 bước":"Bộ đếm kế tiếp: "+s.count);
 $("prompt").textContent=phone?"Nhập 6 chữ số trong Google Authenticator.":"Nhập 6 chữ số từ bộ sinh mã trên máy.";
 $("timer").textContent=time?30-(s.now%30):s.count;
 $("arc").setAttribute("stroke-dasharray",time?((30-s.now%30)/30*100)+" 100":"100 100");
 $("export").disabled=!s.history.length;
 if(s.history.length){
   table("events",["Giờ máy","Loại mã","Phiên","Kết quả"],s.history.map(([t,m,l,r])=>[local(t),m,l,badge(messages[r],r==="ok")]));
 }else{
   $("events").innerHTML='<div class="empty"><i>'+icon("history")+'</i>Chưa có lần xác thực nào trong phiên này.</div>';
 }
 if(s.remaining)feedback("Tạm khóa. Thử lại sau "+s.remaining+" giây.","bad");
 pin();
}
async function update(action="state",params={}){
 const id=++seq;
 const s=await api(action,params);
 if(id!==seq)return;
 offset=s.now*1000-Date.now();
 error();render(s);
 return s;
}
async function guarded(fn){
 if(locked)return;
 locked=true; pin();
 try{await fn()}catch(e){if(modal.open)modal.close();error(e.message)}
 finally{locked=false;pin()}
}
async function tick(){
 if(!state||page!=="auth"||locked||refreshing||document.hidden)return;
 const now=Math.floor((Date.now()+offset)/1000);
 if(mode==="totp"){
  const left=30-now%30;
  $("timer").textContent=left;$("arc").setAttribute("stroke-dasharray",(left/30*100)+" 100");
 }
 if((mode==="totp"&&Math.floor(now/30)!==Math.floor(state.now/30))||state.remaining||now-state.now>=10){
  refreshing=true;
  const was=state.remaining;
  try{
   const s=await update();
   if(s&&was&&!s.remaining)feedback();
  }catch(e){error(e.message);$("code").textContent="—";state=null;pin()}
  finally{refreshing=false}
 }
}
setInterval(tick,1000);
$("form").onsubmit=e=>{
 e.preventDefault();if($("check").disabled)return;
 guarded(async()=>{
  const s=await update("verify",{code:otp.value});
  otp.value="";pin();
  if(s.result==="ok")feedback(mode==="totp"?"Xác thực thành công. Hãy chờ mã tiếp theo.":"Xác thực thành công. Bộ đếm đã tăng.","ok");
  else if(!s.remaining)feedback(messages[s.result]+".","bad");
  otp.focus();
 });
};
function clearPin(){otp.value="";pin();feedback()}
document.querySelectorAll("[data-mode]").forEach(b=>b.onclick=()=>guarded(async()=>{
 if(mode===b.dataset.mode&&state)return;
 mode=b.dataset.mode;
 document.querySelectorAll("[data-mode]").forEach(v=>v.setAttribute("aria-pressed",v===b));
 state=null;clearPin();$("code").textContent="…";await update();
}));
function qrView(qr){
 $("title").textContent="Quét mã bằng điện thoại";
 $("desc").textContent="Mở Google Authenticator, chọn dấu + rồi quét QR. Chọn đúng "+state.label+". Không chụp hay chia sẻ QR. Mã QR sẽ tự ẩn sau 60 giây.";
 $("qr").src=qr;$("qr").hidden=false;$("confirm").textContent="Đã quét, nhập mã";
 $("confirm").onclick=()=>{modal.close();otp.focus()};
 if(!modal.open)modal.showModal();
 clearQR=setTimeout(()=>modal.close(),60000);
}
modal.onclose=()=>{clearTimeout(clearQR);$("qr").removeAttribute("src");$("qr").hidden=true};
$("close").onclick=()=>modal.close();
function replaceProfile(phone){
 if(!state||locked)return;
 $("title").textContent=phone?"Ghép Google Authenticator?":"Tạo phiên trên máy?";
 $("desc").textContent="Thao tác sẽ thay khóa và xóa lịch sử "+mode.toUpperCase()+" hiện tại. Hãy xuất CSV trước nếu cần lưu kết quả."+(phone?" Bạn sẽ nhận QR mới để quét.":" Tài khoản cũ trên điện thoại sẽ không còn dùng được cho phiên này.");
 $("confirm").textContent=phone?"Tạo mã QR":"Tạo phiên mới";
 $("confirm").onclick=()=>guarded(async()=>{
   const s=await update(phone?"phone":"demo");
   clearPin();
   if(phone)qrView(s.qr);else modal.close();
 });
 modal.showModal();
}
$("reset").onclick=()=>replaceProfile(false);
$("change").onclick=()=>replaceProfile(!state?.phone);
$("copy").onclick=()=>guarded(async()=>{
 if(!state)return;
 if(state.phone){qrView((await update("qr")).qr);return}
 if(!state.code)return;
 try{
  await navigator.clipboard.writeText(state.code);
  const label=$("copy").querySelector("span");label.textContent="Đã sao chép";
  clearTimeout(copyTime);copyTime=setTimeout(()=>{if(!state?.phone)label.textContent="Sao chép mã"},1800);
 }catch{feedback("Trình duyệt chặn sao chép. Hãy nhập mã trực tiếp.","bad")}
});
function download(name,rows){
 const csv=rows.map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(",")).join("\r\n");
 const url=URL.createObjectURL(new Blob(["\ufeff"+csv],{type:"text/csv;charset=utf-8"}));
 const a=document.createElement("a");a.href=url;a.download="A16-"+name+".csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$("export").onclick=()=>{if(state)download(state.label,[["UTC","Loại mã","Phiên","Kết quả"],...state.history.map(([t,m,l,r])=>[new Date(t*1000).toISOString(),m,l,messages[r]])])};
function meter(value,n){
 const el=document.createElement("span"),m=document.createElement("meter");
 m.max=n;m.value=value;el.append(m,value+" / "+n+"  ("+Math.round(100*value/n)+"%)");return el;
}
function resetResults(message){
 report=null;
 $("saveLab").disabled=true;
 $("last").textContent=message;
 for(const id of ["driftPlot","reusePlot"]){
   $(id).hidden=true;$(id).replaceChildren();
 }
 $("drift").replaceChildren();$("reuse").replaceChildren();
}
$("trials").onchange=()=>resetResults("Đã đổi số lượt. Hãy chạy lại trước khi xuất CSV.");
$("run").onclick=()=>guarded(async()=>{
 const n=Number($("trials").value);
 $("run").disabled=true;$("trials").disabled=true;
 resetResults("Đang chạy "+n+" lượt mỗi trường hợp…");
 try{
  const data=await api("run",{n});error();
  if(data.drift.length!==11||data.reuse.length!==2||
     [...data.drift,...data.reuse].some(r=>r[1]!==n)||n!==Number($("trials").value)){
    throw Error("Số lượt không khớp. Vui lòng chạy lại.");
  }
  paintPlots(data);
  table("drift",["Lệch giờ","Đúng bước hiện tại","Cho phép ±1 bước"],data.drift.map(([d,k,a,b])=>[(d>0?"+":"")+d+" giây",meter(a,k),meter(b,k)]));
  table("reuse",["Loại mã","Lần đầu thành công","Trước · nhận lại","Sau · nhận lại"],data.reuse.map(([m,k,f,a,b])=>[m,f+" / "+k,a+" / "+k,badge(b+" / "+k,b===0&&f===k)]));
  report=data;
  $("last").textContent="Đã chạy "+n+" lượt mỗi trường hợp · "+new Date(data.time).toLocaleTimeString("vi-VN");
  $("saveLab").disabled=false;
 }catch(e){resetResults("Chưa có kết quả. Hãy chạy lại.");throw e}
 finally{$("run").disabled=false;$("trials").disabled=false}
});
$("saveLab").onclick=()=>{
 const n=Number($("trials").value);
 if(!report||report.drift[0][1]!==n){resetResults("Vui lòng chạy lại.");return}
 const rate=(x,k)=>Number((100*x/k).toFixed(2));
 const head=[report.time,report.start];
 download("thu-nghiem-"+n+"-luot-"+report.time.slice(0,19).replace(/[-:]/g,"")+"Z",[
 ["UTC","Bắt đầu bước (Unix)","Phép thử","Loại","Lệch (giây)","Lượt","Đúng bước","Cho phép ±1","Lần đầu","Nhận lại trước","Nhận lại sau","Đúng bước (%)","Cho phép ±1 (%)","Nhận lại trước (%)","Nhận lại sau (%)","Phiên bản"],
 ...report.drift.map(([d,k,a,b])=>[...head,"Lệch giờ","TOTP",d,k,a,b,"","","",rate(a,k),rate(b,k),"","","1.1.2"]),
 ...report.reuse.map(([m,k,f,a,b])=>[...head,"Dùng lại",m,"",k,"","",f,a,b,"","",rate(a,k),rate(b,k),"1.1.2"])]);
};
async function rfc(){
 standards=await api("rfc");error();
 const rows=standards.rows,passed=rows.filter(r=>r[5]).length;
 $("score").textContent=passed+" / "+rows.length+" trường hợp khớp với RFC";
 $("score").classList.toggle("bad",passed!==rows.length);
 for(const [mode,id,label] of [["TOTP","rt","Thời gian Unix"],["HOTP","rh","Bộ đếm"]]){
  table(id,[label,"Hàm băm","Mã chuẩn","Thực tế","Kết quả"],rows.filter(r=>r[0]===mode).map(([,h,t,e,a,ok])=>[t,h,e,a,badge(ok?"Khớp":"Sai",ok)]));
 }
 $("saveRfc").disabled=false;
}
$("rerun").onclick=()=>guarded(rfc);
$("saveRfc").onclick=()=>download("RFC",[["Loại mã","Hàm băm","Bộ đếm hoặc giây Unix","Mã chuẩn","Thực tế","Khớp"],...standards.rows]);
document.querySelectorAll("[data-page]").forEach(b=>b.onclick=()=>guarded(async()=>{
 if(page==="login" && b.dataset.page!=="login")loginUI.leave();
 page=b.dataset.page;
 document.querySelectorAll("nav button").forEach(v=>v.removeAttribute("aria-current"));b.setAttribute("aria-current","page");
 document.querySelectorAll("main>section").forEach(v=>v.hidden=v.id!==page);
 if(page==="login")await loginUI.open();
 if(page==="rfc")await rfc();
 if(page==="auth"){clearPin();await update()}
}));
feedback();
guarded(()=>update());
