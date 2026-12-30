let columns = [], originalRows = [], currentRows = [], history = [];
const rulesEl = document.getElementById("rules");
const operations = [
  ["strip","Trim leading/trailing spaces"],["collapse_spaces","Collapse repeated spaces"],
  ["lower","Convert to lowercase"],["upper","Convert to UPPERCASE"],["title","Convert to Title Case"],
  ["normalize_email","Normalize email"],["regex_replace","Regex replace"],
  ["split_join","Split and join"],["remove_digits","Remove digits"],["keep_digits","Keep digits"],
  ["remove_extra_punctuation","Normalize repeated punctuation"]
];
const $ = id => document.getElementById(id);
function setStatus(message, error=false){$("status").textContent=message;$("status").style.color=error?"#b34d40":"#287451";}
function escapeHtml(v){return String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function addRule(rule={}){
  const row=document.createElement("div");row.className="rule";
  const col=document.createElement("select");columns.forEach(c=>{const o=document.createElement("option");o.value=c;o.textContent=c;col.append(o);});
  if(rule.column)col.value=rule.column;
  const op=document.createElement("select");operations.forEach(([v,t])=>{const o=document.createElement("option");o.value=v;o.textContent=t;op.append(o);});
  if(rule.operation)op.value=rule.operation;
  const extra=document.createElement("input");extra.type="text";extra.placeholder="Regex pattern (optional)";extra.value=rule.pattern||"";
  extra.className="pattern";
  const remove=document.createElement("button");remove.className="remove";remove.textContent="✕";remove.title="Remove rule";remove.onclick=()=>row.remove();
  const replacement=document.createElement("input");replacement.type="text";replacement.placeholder="Replacement / join with";replacement.value=rule.replacement||rule.join_with||"";
  replacement.className="replacement";
  const delimiter=document.createElement("input");delimiter.type="text";delimiter.placeholder="Split delimiter (default ,)";delimiter.value=rule.delimiter||"";delimiter.className="delimiter";
  const options=document.createElement("div");options.style.display="contents";options.append(extra,replacement,delimiter);
  row.append(col,op,options,remove);rulesEl.append(row);
}
function collectRules(){return [...rulesEl.querySelectorAll(".rule")].map(r=>({
  column:r.children[0].value,operation:r.children[1].value,
  pattern:r.querySelector(".pattern").value,
  replacement:r.querySelector(".replacement").value,
  delimiter:r.querySelector(".delimiter").value||",",
  join_with:r.querySelector(".replacement").value||" "
}));}
async function request(url,opts={}){const res=await fetch(url,opts);const data=await res.json();if(!res.ok)throw new Error(data.error||"Request failed");return data;}

let qualityChartInstance = null, categoryChartInstance = null, spendingChartInstance = null;

function drawCharts(reportData=null){
  if(!currentRows.length || typeof Chart === "undefined") return;
  const countBy = {};
  currentRows.forEach(row=>{
    const category = String(row.category || "Unknown").trim() || "Unknown";
    countBy[category] = (countBy[category] || 0) + 1;
  });
  const amounts = {};
  currentRows.forEach(row=>{
    const category = String(row.category || "Unknown").trim() || "Unknown";
    const amount = Number(String(row.amount || "").replace(/[$, ]/g,""));
    if(Number.isFinite(amount)) amounts[category] = (amounts[category] || 0) + amount;
  });
  const report = reportData || columns.map(col=>{
    const values = currentRows.map(r=>String(r[col] ?? ""));
    return {column:col,blank_cells:values.filter(v=>!v.trim()).length,
      leading_trailing_spaces:values.filter(v=>v!==v.trim()).length,
      repeated_values:values.length-new Set(values).size};
  });
  [qualityChartInstance,categoryChartInstance,spendingChartInstance].forEach(c=>{if(c)c.destroy();});
  qualityChartInstance = new Chart(document.getElementById("qualityChart"),{
    type:"bar",data:{labels:report.map(x=>x.column),datasets:[
      {label:"Blank cells",data:report.map(x=>x.blank_cells)},
      {label:"Outer whitespace",data:report.map(x=>x.leading_trailing_spaces)},
      {label:"Repeated values",data:report.map(x=>x.repeated_values)}]},
    options:{responsive:true,plugins:{legend:{position:"bottom"}},
      scales:{x:{ticks:{maxRotation:45,minRotation:25}},y:{beginAtZero:true,ticks:{precision:0}}}}
  });
  const categories=Object.keys(countBy);
  categoryChartInstance = new Chart(document.getElementById("categoryChart"),{
    type:"doughnut",data:{labels:categories,datasets:[{label:"Transactions",data:categories.map(c=>countBy[c])}]},
    options:{responsive:true,plugins:{legend:{position:"bottom"}}}
  });
  const spendCats=Object.keys(amounts);
  spendingChartInstance = new Chart(document.getElementById("spendingChart"),{
    type:"bar",data:{labels:spendCats,datasets:[{label:"Total amount",data:spendCats.map(c=>Number(amounts[c].toFixed(2)))}]},
    options:{responsive:true,plugins:{legend:{display:false}},scales:{x:{ticks:{maxRotation:35,minRotation:20}},y:{beginAtZero:true}}}
  });
}

function loadData(data){
  columns=data.columns;originalRows=data.rows.map(r=>({...r}));currentRows=data.rows.map(r=>({...r}));history=[];
  rulesEl.innerHTML="";addRule();$("undoBtn").disabled=true;
  render();setStatus(`${data.message} ${data.count} rows · ${columns.length} columns.`);
}
function renderTable(el,rows,compare=false){
  if(!columns.length){el.innerHTML="";return;}
  const head="<thead><tr>"+columns.map(c=>`<th>${escapeHtml(c)}</th>`).join("")+"</tr></thead>";
  const body="<tbody>"+rows.slice(0,50).map((r,i)=>"<tr>"+columns.map(c=>{
    const changed=compare&&String(r[c]??"")!==String(currentRows[i]?.[c]??"");
    return `<td class="${changed?"changed":""}">${escapeHtml(r[c])}</td>`;
  }).join("")+"</tr>").join("")+"</tbody>";
  el.innerHTML=head+body;
}
function render(){
  renderTable($("beforeTable"),originalRows,true);
  renderTable($("afterTable"),currentRows);
  $("rowCount").textContent=`${currentRows.length} rows (showing up to 50)`;
  $("summary").innerHTML=`<div><strong>${currentRows.length}</strong><span>Rows</span></div><div><strong>${columns.length}</strong><span>Columns</span></div>`;
  updateReport();
  drawCharts();
}
async function updateReport(){
  if(!currentRows.length){
    $("reportBody").innerHTML='<tr><td colspan="4">Load data to see the report.</td></tr>';
    return;
  }
  try{const d=await request("/api/report");$("reportBody").innerHTML=d.report.map(x=>`<tr><td>${escapeHtml(x.column)}</td><td>${x.blank_cells}</td><td>${x.leading_trailing_spaces}</td><td>${x.repeated_values}</td></tr>`).join("");drawCharts(d.report);}
  catch(e){setStatus(e.message,true);}
}
async function loadSample(){try{loadData(await request("/api/sample"));}catch(e){setStatus(e.message,true);}}
$("sampleBtn").onclick=loadSample;
$("uploadForm").onsubmit=async e=>{e.preventDefault();const f=$("csvFile").files[0];if(!f){setStatus("Select a CSV file first.",true);return;}
 const fd=new FormData();fd.append("file",f);try{loadData(await request("/api/upload",{method:"POST",body:fd}));}catch(err){setStatus(err.message,true);}};
$("addRule").onclick=()=>{if(!columns.length){setStatus("Load a dataset before adding rules.",true);return;}addRule();};
$("applyBtn").onclick=async()=>{if(!currentRows.length){setStatus("Load a dataset first.",true);return;}
 try{history.push(currentRows.map(r=>({...r})));const d=await request("/api/clean",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({rules:collectRules()})});
 currentRows=d.rows;$("undoBtn").disabled=false;render();setStatus(d.message);}catch(e){history.pop();setStatus(e.message,true);}};
$("undoBtn").onclick=async()=>{if(!history.length)return;const previous=history.pop();
 // Undo is mirrored to the server by reloading original data and replaying remaining snapshots is intentionally avoided:
 // send the selected snapshot to a dedicated restore endpoint in production; here use reset + reapply is safer for this demo.
 try{const d=await request("/api/restore",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({rows:previous})});
 currentRows=d.rows;$("undoBtn").disabled=!history.length;render();setStatus("Undo completed.");}catch(e){setStatus(e.message,true);}};
$("resetBtn").onclick=async()=>{try{const d=await request("/api/reset",{method:"POST"});currentRows=d.rows;history=[];$("undoBtn").disabled=true;render();setStatus(d.message);}catch(e){setStatus(e.message,true);}};
$("exportBtn").onclick=()=>{if(!currentRows.length){setStatus("Load data first.",true);return;}window.location="/api/export";};
