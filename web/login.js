// Vé đăng ký, thử thách và phiên chỉ tồn tại trong bộ nhớ của tab.
const loginUI=(()=>{
 let ticket="", stage="", deadline=0, blocked=0, change=0, enrollingQr="", busy=false;
 let kind="",period=0,clockOffset=0,resync=false,manualTimer;
 const next=$("nextOtp");
 function hideManual(){
   clearTimeout(manualTimer);
   $("manualKey").textContent="";
   $("manualEntry").hidden=true;
   $("manualToggle").setAttribute("aria-expanded","false");
   $("manualToggle").textContent="Không quét được HOTP? Nhập khóa thủ công";
 }
 $("manualToggle").onclick=()=>guarded(async()=>{
   if(stage!=="enroll"||kind!=="hotp")return;
   if(!$("manualEntry").hidden){hideManual();return}
   const data=await api("login_manual",{ticket});
   if(!data.manual){await send("status");return}
   if(document.hidden)return;
   $("manualEntry").hidden=false;
   $("manualKey").textContent=data.manual;
   $("manualToggle").setAttribute("aria-expanded","true");
   $("manualToggle").textContent="Ẩn khóa thiết lập";
   manualTimer=setTimeout(hideManual,45000);
 });
 document.addEventListener("visibilitychange",()=>{if(document.hidden)hideManual()});
 function syncFields(on){
   resync=on;
   $("resyncNote").hidden=$("secondField").hidden=next.disabled=!on;
   next.required=on;next.value="";
   $("resync").setAttribute("aria-expanded",String(on));
   $("resync").textContent=on?"Quay về xác thực bằng 1 mã":"Đồng bộ lại HOTP bằng 2 mã";
   $("loginCodeLabel").textContent=on?"Mã thứ nhất chưa dùng":"Mã xác thực 6 chữ số";
 }
 $("resync").onclick=()=>{
   if(busy||kind!=="hotp"||$("hotpTools").hidden)return;
   hideManual();syncFields(!resync);code.value="";note("");code.focus();
 };
 const text={
  setup:["Tạo tài khoản thử","Đặt mật khẩu riêng cho tài khoản demo. Không dùng mật khẩu thật.","Tạo mã QR"],
  pending:["Đang chờ ghép thiết bị","Hoàn tất trong tab đã tạo QR hoặc chờ hết hạn để tạo lại.","Kiểm tra lại"],
  enroll:["Ghép điện thoại","Mở Google Authenticator, chọn dấu + và quét QR. Nhập mã đầu tiên để kích hoạt.","Xác nhận thiết bị"],
  password:["Đăng nhập","Nhập mật khẩu đã đặt trong lần chạy này.","Tiếp tục"],
  otp:["Xác nhận đăng nhập","Nhập mã mới của tài khoản trên điện thoại.","Xác thực và đăng nhập"],
  account:["Đăng nhập thành công","Mật khẩu và mã dùng một lần đều hợp lệ.","Đăng xuất"]
 };
 const errors={
  length:"Hãy đặt mật khẩu thử từ 8 đến 64 ký tự.",
  credentials:"Tên đăng nhập hoặc mật khẩu không đúng.",
  invalid:"Mã không đúng, đã dùng hoặc hết hạn. Hãy thử mã mới.",
  format:"Nhập đủ 6 chữ số.",
  locked:"Đã tạm khóa sau 5 lần nhập sai.",
  expired:"Phiên đã hết hạn hoặc bị thay thế. Hãy bắt đầu lại.",
  activated:"Đã ghép điện thoại. Bây giờ bạn có thể đăng nhập.",
  signed_out:"Đã kết thúc phiên."
 };
 const form=$("entry"),go=$("loginGo"),pass=$("pass"),code=$("loginOtp"),user=$("user");
 function obscure(){
   pass.type="password";$("reveal").textContent="Hiện";$("reveal").setAttribute("aria-label","Hiện mật khẩu");
 }
 $("reveal").onclick=()=>{
   if(pass.type==="text")return obscure();
   pass.type="text";$("reveal").textContent="Ẩn";$("reveal").setAttribute("aria-label","Ẩn mật khẩu");
 };
 function note(str,ok=false){
   $("loginAlert").textContent=str;
   $("loginAlert").className=ok?"good":"bad";
 }
 const seconds=t=>Math.max(0,Math.ceil((t-Date.now())/1000));
 function countdown(){
   const wait=seconds(blocked), left=seconds(deadline), delay=seconds(change);
   const parts=[];
   if(wait)parts.push("Thử lại sau "+wait+" giây");
   if(delay&&!wait)parts.push("Chờ mã mới sau "+delay+" giây");
   if(period){
     const sec=period-(Math.floor((Date.now()+clockOffset)/1000)%period);
     $("otpSeconds").textContent="Đổi mã sau "+sec+" giây";
     $("otpClock").classList.toggle("near",sec<=5);
   }
   const prefix=stage==="account"?"Phiên còn ":stage==="otp"?"Thời gian đăng nhập còn ":"Thời gian ghép còn ";
   if(left)parts.push(prefix+Math.floor(left/60)+":"+String(left%60).padStart(2,"0"));
   $("countdown").textContent=parts.join(" · ");
   go.disabled=busy||!!wait;
   if(!wait&&blocked){blocked=0;note("")}
 }
 function paint(data){
   const previous=stage;
   stage=data.stage;
   kind=data.method||"";
   period=data.period||0;
   clockOffset=data.server_ms-Date.now();
   hideManual();
   $("manualBox").hidden=!(stage==="enroll"&&kind==="hotp");
   $("otpClock").hidden=!period;
   // Chỉ gợi ý đồng bộ sau khi máy chủ từ chối HOTP trong chính bước này.
   const tools=$("hotpTools");
   const sameStep=previous===stage&&!data.ticket;
   const offerSync=kind==="hotp"&&(stage==="enroll"||stage==="otp")&&
     (data.reason==="invalid"||(sameStep&&!tools.hidden));
   tools.hidden=!offerSync;
   syncFields(offerSync&&sameStep&&resync);
   ticket=data.ticket??ticket;
   if(["setup","password","pending"].includes(stage))ticket="";
   if(stage!=="enroll")enrollingQr="";
   if(data.qr)enrollingQr=data.qr;
   deadline=data.ttl?Date.now()+data.ttl*1000:0;
   blocked=data.wait?Date.now()+data.wait*1000:0;
   change=data.change?Date.now()+data.change*1000:0;
   const step={setup:1,pending:1,enroll:1,password:2,otp:3,account:4}[stage];
   [...$("progress").children].forEach((li,i)=>{
     li.className=i+1<step||stage==="account"?"completed":i+1===step?"now":"";
     li.firstElementChild.textContent=li.className==="completed"?"✓":i+1;
   });
   const [title,noteText,button]=text[stage];
   $("stepLabel").textContent=stage==="account"?"PHIÊN ĐÃ XÁC THỰC":"BƯỚC 0"+step+" / 04";
   $("loginTitle").textContent=title;
   $("loginNote").textContent=noteText+(["otp","enroll"].includes(stage)?" Chọn mục "+data.source+".":"");
   if(kind==="hotp"){
     $("loginNote").textContent=(stage==="enroll"?"Quét QR, chọn ":"Chọn ")+data.source+
       (stage==="enroll"?". Dùng mã đang hiện. Nếu chưa có mã, bấm tạo mã một lần.":". Bấm tạo mã mới một lần để đăng nhập.")+
       " HOTP không tự đổi sau 30 giây.";
   }
   if(kind==="totp")$("loginNote").textContent+=" Chỉ nhận mã của chu kỳ hiện tại.";
   go.querySelector("span").textContent=button;
   const credentials=stage==="setup"||stage==="password", otpStage=stage==="enroll"||stage==="otp";
   $("identity").hidden=!credentials;
   $("setupOptions").hidden=stage!=="setup";
   $("challenge").hidden=!otpStage;
   $("enrollImg").hidden=stage!=="enroll";
   if(stage==="enroll")$("pairQr").src=enrollingQr;else $("pairQr").removeAttribute("src");
   $("account").hidden=stage!=="account";
   $("who").textContent=data.user||"";
   $("source").textContent=stage==="account"?data.source:"";
   $("since").textContent=data.since?new Date(data.since*1000).toLocaleString("vi-VN"):"";
   $("cancelLogin").hidden=!otpStage;
   $("cancelLogin").textContent=stage==="enroll"?"Hủy thiết lập":"Quay lại đăng nhập";
   for(const field of [user,pass]){field.disabled=!credentials;field.required=credentials}
   user.readOnly=stage==="setup";user.value="demo";pass.value="";obscure();
   pass.minLength=stage==="setup"?8:1;
   pass.placeholder=stage==="setup"?"8–64 ký tự":"Nhập mật khẩu thử";
   code.disabled=!otpStage;code.required=otpStage;code.value="";
   let alertText=errors[data.reason]||"";
   if(data.reason==="invalid"){
      if(kind==="totp")alertText="Mã không đúng, đã dùng hoặc đã qua chu kỳ 30 giây. Kiểm tra giờ tự động và nhập mã mới.";
      if(kind==="hotp")alertText=resync?
        "Hai mã chưa khớp. Kiểm tra đúng mục "+data.source+" và dùng hai mã mới liên tiếp.":
        "Mã không đúng, đã dùng hoặc lệch bộ đếm. Kiểm tra đúng mục "+data.source+". Nếu đã tạo nhiều mã liên tiếp, hãy chọn đồng bộ lại bằng 2 mã.";
   }
   note(alertText,["activated","signed_out"].includes(data.reason));
   countdown();
   if(previous!==stage||data.reason){
     const focus=credentials?pass:otpStage?code:$("loginTitle");
     focus.focus({preventScroll:true});
   }
 }
 async function send(action,params={}){
   if(busy)return;
   hideManual();busy=true;go.disabled=true;$("cancelLogin").disabled=true;
   try{
     const response=await api("login_"+action,{ticket,...params});
     error();paint(response);
   }catch(e){
     pass.value="";code.value="";
     if(stage==="account"||stage==="enroll")leave();
     error(e.message+" Hãy mở lại thẻ Demo 2FA.");
   }finally{
     busy=false;$("cancelLogin").disabled=false;countdown();
   }
 }
 function leave(){
   hideManual();pass.value="";code.value="";next.value="";obscure();
   $("pairQr").removeAttribute("src");
   for(const id of ["who","source","since"])$(id).textContent="";
   $("account").hidden=true;
 }
 form.onsubmit=ev=>{
   ev.preventDefault();
   if(go.disabled||busy)return;
   guarded(async()=>{
     if(stage==="setup")return send("setup",{method:$("method").value,password:pass.value});
     if(stage==="password")return send("password",{user:user.value,password:pass.value});
     if(stage==="account")return send("exit");
     if(stage==="pending")return send("status");
     if(!["enroll","otp"].includes(stage))return;
     const value=code.value.replace(/[\s-]/g,"");
     if(!/^[0-9]{6}$/.test(value)){note(errors.format);return}
     if(resync&&kind==="hotp"){
       const second=next.value.replace(/[\s-]/g,"");
       if(!/^[0-9]{6}$/.test(second)){note("Mã thứ hai cần đủ 6 chữ số.");return}
       if(value===second){note("Cần hai mã khác nhau liên tiếp.");return}
       return send(stage,{code:value,next_code:second});
     }
     return send(stage,{code:value});
   });
 };
 $("cancelLogin").onclick=()=>guarded(()=>send("exit"));
 setInterval(()=>{
   if(page!=="login"||busy||locked)return;
   countdown();
   if(deadline&&seconds(deadline)===0){
     deadline=0;leave();guarded(()=>send("status"));
   }
 },200);
 window.addEventListener("pagehide",leave);
 window.addEventListener("pageshow",e=>{if(e.persisted&&page==="login")guarded(()=>send("status"))});
 return {leave,open:()=>send("status")};
})();
