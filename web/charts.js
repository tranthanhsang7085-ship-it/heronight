// Các biểu đồ lấy dữ liệu từ cùng kết quả máy chủ với bảng và CSV.
function plot(id, rows, labels, heading){
 const container=$(id);
 container.hidden=false;
 const legend=document.createElement("div");legend.className="legend";
 for(const name of labels){
  const key=document.createElement("span");key.textContent=name;legend.append(key);
 }
 const frame=document.createElement("div");frame.className="scroll";
 const ns="http://www.w3.org/2000/svg";
 const svg=document.createElementNS(ns,"svg");
 svg.setAttribute("viewBox","0 0 900 266");svg.setAttribute("role","img");
 svg.setAttribute("aria-label",heading+". Số liệu chi tiết ở bảng bên dưới.");
 function add(name,attrs,label=""){
   const el=document.createElementNS(ns,name);
   for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
   el.textContent=label;svg.append(el);return el;
 }
 const font={"font-size":14,fill:"#415b69","text-anchor":"middle"};
 const top=24,h=195,start=58,end=886;
 for(const share of [0,25,50,75,100]){
   const y=top+h*(1-share/100);
   add("line",{x1:start,x2:end,y1:y,y2:y,stroke:"#dce6e8"});
   add("text",{...font,x:start-10,y:y+5,"text-anchor":"end"},share+"%");
 }
 const stride=(end-start)/rows.length, width=Math.min(66,stride*0.30);
 rows.forEach(([name,total,a,b],i)=>{
   const center=start+(i+.5)*stride;
   add("text",{...font,x:center,y:245},name);
   [a,b].forEach((value,k)=>{
     const pct=value/total, height=h*pct, base=top+h;
     const x=center+(k===0?-width-7:7),y=base-height;
     const hue=k===0?"#43599c":"#078372";
     const r=add("rect",{x,y,width,height,rx:3,fill:hue});
     const title=document.createElementNS(ns,"title");
     title.textContent=labels[k]+" · "+name+" · "+value+"/"+total;r.append(title);
     add("text",{...font,"font-size":11,"font-weight":600,fill:hue,x:x+width/2,y:y-6},Math.round(100*pct)+"%");
   });
 });
 frame.append(svg);container.replaceChildren(legend,frame);
}
function paintPlots(data){
 plot("driftPlot",data.drift.map(([d,...vals])=>[(d>0?"+":"")+d+" s",...vals]),
      ["Đúng bước hiện tại","Cho phép ±1 bước"],"Tỷ lệ chấp nhận theo độ lệch giờ");
 plot("reusePlot",data.reuse.map(([m,n,,a,b])=>[m,n,a,b]),
      ["Trước bảo vệ","Sau bảo vệ"],"Tỷ lệ chấp nhận lại mã");
}
