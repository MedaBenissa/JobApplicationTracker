const $ = selector => document.querySelector(selector);
const form = $("form"), fields = form.elements, modal = $("dialog");
let dashboard, current;

async function request(method, path, body) {
  const response = await fetch(path, {method, headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
  if (!response.headers.get("content-type")?.includes("application/json")) throw Error("Request failed. Check the local server.");
  const data = await response.json();
  if (!response.ok) throw Error(data.error);
  dashboard = data;
  render();
}

function element(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
}

function render() {
  const d = dashboard;
  for (const key of ["total","interviews","offers"]) $("#"+key).textContent = d[key];
  $("#rate").textContent = d.rate === null ? "—" : d.rate+"%";
  $("#detail").textContent = d.total ? d.interviews+" of "+d.total+" applications" : "No applications yet";
  const query = $("#search").value.trim().toLowerCase();
  const stage = $("#filter").value;
  const jobs = d.jobs.filter(j => (!stage || j.stage === stage) && (j.company+" "+j.role).toLowerCase().includes(query));
  $("#count").textContent = jobs.length;
  const rows = $("#rows");
  rows.replaceChildren();
  if (!jobs.length) rows.append(element("p",d.total ? "No matching applications." : "Add your first application to start tracking interviews."));
  for (const j of jobs) {
    const row = element("div","");
    row.className = "row";
    const name = element("div","");
    name.append(element("strong",j.company),element("span",j.role));
    const badge = element("em",j.stage);
    badge.className = j.stage;
    const edit = element("button","Edit");
    edit.className = "plain";
    edit.setAttribute("aria-label","Edit "+j.company+" "+j.role);
    edit.onclick = () => openForm(j);
    row.append(name,element("time",j.applied),badge,element("div",j.interviewed?"Yes":"No"),edit);
    rows.append(row);
  }
}

function syncInterview() {
  fields.interviewed.disabled = fields.stage.value === "Interview";
  if (fields.interviewed.disabled) fields.interviewed.checked = true;
}

function openForm(job) {
  current = job;
  form.reset();
  $("#error").textContent = "";
  $("#title").textContent = job ? "Edit application" : "Add application";
  $("#remove").hidden = !job;
  fields.applied.value = fields.applied.max = dashboard.today;
  if (job) {
    for (const key of ["company","role","stage","notes","applied"]) fields[key].value = job[key];
    fields.interviewed.checked = !!job.interviewed;
  }
  syncInterview();
  modal.showModal();
  fields.company.focus();
}

async function submit(method, data) {
  $("#save").disabled = $("#remove").disabled = true;
  try {
    await request(method, current ? "/jobs/"+current.id : "/jobs", data);
    modal.close();
  } catch (e) {
    $("#error").textContent = e.message;
  } finally {
    $("#save").disabled = $("#remove").disabled = false;
  }
}

form.onsubmit = event => {
  event.preventDefault();
  submit(current ? "PUT" : "POST", {...Object.fromEntries(new FormData(form)), interviewed:fields.interviewed.checked});
};
$("#remove").onclick = () => {
  if (confirm("Delete the application to "+current.company+"? This changes your totals.")) submit("DELETE");
};
$("#close").onclick = () => modal.close();
fields.stage.onchange = syncInterview;
request("GET","/jobs").then(() => {
  for (const stage of dashboard.stages) {
    fields.stage.add(new Option(stage,stage));
    $("#filter").add(new Option(stage,stage));
  }
  $("#add").onclick = () => openForm(null);
  $("#filter").onchange = $("#search").oninput = render;
}).catch(e => $("#status").textContent = e.message);
