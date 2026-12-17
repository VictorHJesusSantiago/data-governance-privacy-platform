"use strict";

const DEMO_IDENTITIES = [
  { id: "atlas_steward", label: "Atlas · Data steward", role: "steward", org: "atlas-demo", token: "demo-atlas-steward-token-000002" },
  { id: "atlas_privacy", label: "Atlas · Privacy officer", role: "privacy_officer", org: "atlas-demo", token: "demo-atlas-privacy-token-000003" },
  { id: "atlas_admin", label: "Atlas · Administrator", role: "admin", org: "atlas-demo", token: "demo-atlas-admin-token-00000001" },
  { id: "atlas_analyst", label: "Atlas · Quality analyst", role: "analyst", org: "atlas-demo", token: "demo-atlas-analyst-token-000004" },
  { id: "mar_admin", label: "Mar · Administrator", role: "admin", org: "mar-demo", token: "demo-mar-admin-token-00000000001" },
  { id: "mar_privacy", label: "Mar · Privacy officer", role: "privacy_officer", org: "mar-demo", token: "demo-mar-privacy-token-000000003" },
];

const state = {
  persona: DEMO_IDENTITIES[0],
  dashboard: null,
  governance: null,
  audit: [],
  selectedDataset: "",
  actorId: 0,
  noticeTimer: 0,
};

const byId = (id) => document.getElementById(id);
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[character]);
const formatDate = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? String(value) : new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(date);
};
const currentRole = () => state.persona.role;
const canReview = () => ["admin", "privacy_officer", "steward"].includes(currentRole());
const currentToken = () => state.persona.token;

async function api(path, options = {}) {
  const headers = { Authorization: `Bearer ${currentToken()}`, ...(options.headers || {}) };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch(path, { ...options, headers, body: options.body === undefined ? undefined : JSON.stringify(options.body) });
  const text = await response.text();
  let payload = {};
  try { payload = text ? JSON.parse(text) : {}; } catch { payload = { message: "The local service returned an unreadable response." }; }
  if (!response.ok) {
    const message = payload?.error?.message || `Request failed with status ${response.status}.`;
    throw new Error(message);
  }
  return payload;
}

function notify(message, kind = "success") {
  const element = byId("notice");
  element.textContent = message;
  element.classList.toggle("error", kind === "error");
  element.hidden = false;
  window.clearTimeout(state.noticeTimer);
  state.noticeTimer = window.setTimeout(() => { element.hidden = true; }, 5200);
}

function formObject(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function numericFields(value, fields) {
  const result = { ...value };
  for (const field of fields) if (result[field] !== undefined && result[field] !== "") result[field] = Number(result[field]);
  return result;
}

function fillSelect(select, records, valueKey, labelKey, preferred = "") {
  const previous = preferred || select.value;
  select.replaceChildren();
  if (!records.length) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = "No records available";
    select.append(option);
    return;
  }
  for (const record of records) {
    const option = document.createElement("option");
    option.value = String(record[valueKey]);
    option.textContent = String(record[labelKey]);
    select.append(option);
  }
  if (records.some((record) => String(record[valueKey]) === String(previous))) select.value = String(previous);
}

function emptyMessage(text) {
  return `<div class="empty-state">${escapeHtml(text)}</div>`;
}

function table(headers, rows) {
  if (!rows.length) return emptyMessage("Nothing to show yet.");
  const head = headers.map((header) => `<th scope="col">${escapeHtml(header.label)}</th>`).join("");
  const body = rows.map((row) => `<tr>${headers.map((header) => `<td>${escapeHtml(header.render ? header.render(row) : row[header.key])}</td>`).join("")}</tr>`).join("");
  return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

function statusPill(status) {
  const normalized = String(status || "unknown").toLowerCase().replace(/[^a-z_-]/g, "");
  return `<span class="status-pill ${escapeHtml(normalized)}">${escapeHtml(status || "unknown")}</span>`;
}

function setupPersonas() {
  const select = byId("persona");
  for (const persona of DEMO_IDENTITIES) {
    const option = document.createElement("option");
    option.value = persona.id;
    option.textContent = persona.label;
    select.append(option);
  }
  select.value = state.persona.id;
  select.addEventListener("change", () => {
    state.persona = DEMO_IDENTITIES.find((candidate) => candidate.id === select.value) || DEMO_IDENTITIES[0];
    refreshEverything().catch(showError);
  });
}

function setupNavigation() {
  byId("navigation").addEventListener("click", (event) => {
    const button = event.target.closest("[data-view]");
    if (button) navigate(button.dataset.view);
  });
  document.querySelectorAll("[data-go]").forEach((button) => button.addEventListener("click", () => navigate(button.dataset.go)));
}

function navigate(view) {
  document.querySelectorAll(".view").forEach((section) => {
    const active = section.id === `view-${view}`;
    section.classList.toggle("active", active);
    section.hidden = !active;
  });
  document.querySelectorAll(".nav-item").forEach((button) => button.classList.toggle("active", button.dataset.view === view));
  const heading = byId(`view-${view}`)?.querySelector("h1");
  if (heading) heading.focus({ preventScroll: true });
}

function showError(error) {
  notify(error instanceof Error ? error.message : "The operation could not be completed.", "error");
}

async function withForm(form, operation, success) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const submit = form.querySelector("button[type=submit]");
    if (submit) submit.disabled = true;
    try {
      const result = await operation(formObject(form));
      if (success) success(result);
      form.reset();
      await refreshEverything();
      notify("Saved. The change is recorded in the local audit trail.");
    } catch (error) {
      showError(error);
    } finally {
      if (submit) submit.disabled = false;
    }
  });
}

function renderMetrics(summary) {
  const counts = summary?.counts || {};
  const metrics = [
    { label: "Data sources", value: counts.sources || 0, icon: "◉", foot: "Registered in this organization" },
    { label: "Datasets", value: counts.datasets || 0, icon: "▤", foot: "Catalogued data products" },
    { label: "Quality runs", value: summary?.quality?.runs || 0, icon: "⌁", foot: `${summary?.quality?.failed_rows || 0} rule failures across synthetic rows` },
    { label: "Privacy requests", value: counts.privacy_requests || 0, icon: "◎", foot: "Each decision has review evidence" },
  ];
  byId("metric-grid").innerHTML = metrics.map((metric) => `<article class="metric-card"><div class="metric-top"><span>${escapeHtml(metric.label)}</span><span class="metric-icon" aria-hidden="true">${metric.icon}</span></div><div class="metric-value">${escapeHtml(metric.value)}</div><div class="metric-foot">${escapeHtml(metric.foot)}</div></article>`).join("");
  byId("org-summary").textContent = `${summary.organization} · Signed in as ${state.persona.label} · Retention ${summary.retention.retention_days} days`;
}

function renderDashboard(dashboard) {
  state.dashboard = dashboard;
  renderMetrics(dashboard.summary);
  const datasets = dashboard.datasets || [];
  byId("dataset-cards").innerHTML = datasets.length ? datasets.map((dataset) => `<div class="dataset-row"><div class="dataset-main"><strong>${escapeHtml(dataset.name)}</strong><small>${escapeHtml(dataset.source_name)} · ${escapeHtml(dataset.field_count)} fields${dataset.source_simulated ? " · Simulated" : ""}</small></div><div class="dataset-side"><span class="classification-badge">${escapeHtml(dataset.classification)}</span></div></div>`).join("") : emptyMessage("Register a source and create your first dataset.");
  const requests = dashboard.requests || [];
  byId("request-summary").innerHTML = requests.length ? requests.slice(0, 5).map((request) => `<div class="queue-item"><strong>${escapeHtml(request.request_type)} request #${escapeHtml(request.id)}</strong>${statusPill(request.status)}<small>Subject ${escapeHtml(request.subject_ref)} · Due ${escapeHtml(formatDate(request.due_at))}</small></div>`).join("") : emptyMessage("No requests have been submitted.");
  const connectors = dashboard.connectors || [];
  byId("connector-cards").innerHTML = connectors.map((connector) => `<div class="connector-card"><div class="connector-meta"><strong>${escapeHtml(connector.name)}</strong><span>${connector.simulated ? "SIMULATED" : "UNVERIFIED"}</span></div><p>${escapeHtml(connector.description)}</p><p>${escapeHtml(connector.sample_rows)} synthetic rows · ${escapeHtml(connector.fields.length)} schema fields</p></div>`).join("") || emptyMessage("No local connectors are registered.");
  updateDatasetSelects(datasets);
  renderInventoryTable(datasets);
  renderPrivacyQueue(requests);
}

function updateDatasetSelects(datasets) {
  const selection = state.selectedDataset || byId("classification-dataset").value || String(datasets[0]?.id || "");
  const targets = ["classification-dataset", "quality-dataset", "quality-form-dataset", "contract-form-dataset", "policy-form-dataset", "impact-form-dataset", "exception-form-dataset", "lineage-upstream", "lineage-downstream"];
  const selects = new Map([
    ["classification-dataset", byId("classification-dataset")],
    ["quality-dataset", byId("quality-dataset")],
    ["quality-form-dataset", byId("quality-form").elements.dataset_id],
    ["contract-form-dataset", byId("contract-form").elements.dataset_id],
    ["policy-form-dataset", byId("policy-form").elements.dataset_id],
    ["impact-form-dataset", byId("impact-form").elements.dataset_id],
    ["exception-form-dataset", byId("exception-form").elements.dataset_id],
    ["lineage-upstream", byId("lineage-form").elements.upstream_id],
    ["lineage-downstream", byId("lineage-form").elements.downstream_id],
  ]);
  for (const [key, select] of selects) fillSelect(select, datasets, "id", "name", targets.includes(key) ? selection : "");
  state.selectedDataset = String(byId("classification-dataset").value || "");
  fillSelect(byId("dataset-form").elements.source_id, state.dashboard?.sources || [], "id", "name");
  const sourceSelect = byId("source-form").elements.connector;
  const available = state.dashboard?.connectors || [];
  sourceSelect.replaceChildren(...available.map((connector) => {
    const option = document.createElement("option"); option.value = connector.key; option.textContent = `${connector.name} · simulated`; return option;
  }));
  if (datasets.length && !datasets.some((item) => String(item.id) === byId("quality-dataset").value)) byId("quality-dataset").value = selection;
  loadClassifications().catch(showError);
  loadQualityFormFields().catch(showError);
}

function renderInventoryTable(datasets) {
  const headers = [
    { key: "name", label: "Dataset" },
    { key: "source_name", label: "Source" },
    { key: "owner", label: "Owner" },
    { key: "classification", label: "Classification" },
    { key: "field_count", label: "Fields" },
    { key: "retention_days", label: "Retention" },
    { key: "source_simulated", label: "Connector", render: (row) => row.source_simulated ? "Simulated" : "Review" },
  ];
  byId("inventory-table").innerHTML = table(headers, datasets);
}

async function loadClassifications() {
  const datasetId = byId("classification-dataset").value;
  if (!datasetId) { byId("field-classification").innerHTML = emptyMessage("Create a dataset to classify its fields."); return; }
  const dataset = await api(`/api/datasets/${encodeURIComponent(datasetId)}`);
  const heading = `<div class="field-row header"><span>Field</span><span>Classification</span><span>Personal data</span><span>Masking</span><span>Type</span></div>`;
  const fields = dataset.fields.map((field) => `<div class="field-row" data-field-id="${escapeHtml(field.id)}"><strong>${escapeHtml(field.name)}</strong><select data-field-classification aria-label="Classification for ${escapeHtml(field.name)}">${["public", "internal", "confidential", "restricted"].map((value) => `<option ${value === field.classification ? "selected" : ""}>${value}</option>`).join("")}</select><label class="personal-toggle"><input data-field-personal type="checkbox" ${field.contains_personal ? "checked" : ""}> Personal</label><select data-field-masking aria-label="Masking rule for ${escapeHtml(field.name)}">${["none", "redact", "hash", "last_four", "generalize"].map((value) => `<option ${value === field.masking_rule ? "selected" : ""}>${value}</option>`).join("")}</select><span class="muted">${escapeHtml(field.data_type)}</span></div>`).join("");
  byId("field-classification").innerHTML = heading + fields;
}

async function loadQualityFormFields() {
  const datasetId = byId("quality-form").elements.dataset_id.value;
  const fieldSelect = byId("quality-form").elements.field;
  if (!datasetId) { fillSelect(fieldSelect, [], "name", "name"); return; }
  const dataset = await api(`/api/datasets/${encodeURIComponent(datasetId)}`);
  fillSelect(fieldSelect, dataset.fields, "name", "name");
}

function renderQualityResult(run) {
  const failures = Number(run.failed || 0);
  byId("quality-result").innerHTML = `<div class="result-summary ${failures ? "has-failures" : ""}"><span>${failures ? "Review recommended" : "Checks passed"}</span><span>${escapeHtml(run.passed)} pass · ${escapeHtml(failures)} fail</span></div>${(run.results || []).map((result) => `<div class="result-item"><span>${escapeHtml(result.name)}<br><small>${escapeHtml(result.message)}</small></span><span>${escapeHtml(result.ratio * 100)}%</span></div>`).join("")}`;
}

async function loadQualityHistory() {
  const datasetId = byId("quality-dataset").value;
  if (!datasetId) { byId("quality-history").innerHTML = emptyMessage("Choose or create a dataset to view run history."); return; }
  const runs = await api(`/api/datasets/${encodeURIComponent(datasetId)}/quality/runs`);
  const headers = [{ key: "created_at", label: "Run time", render: (row) => formatDate(row.created_at) }, { key: "row_count", label: "Synthetic rows" }, { key: "passed", label: "Pass" }, { key: "failed", label: "Fail" }, { key: "results", label: "Rules", render: (row) => row.results.length }];
  byId("quality-history").innerHTML = table(headers, runs);
}

function updateRuleParameters() {
  const kind = byId("quality-form").elements.kind.value;
  const field = byId("quality-form").elements.field.value;
  const templates = {
    not_null: "<p class=\"muted\">Checks that the selected field is present in each synthetic row.</p>",
    unique: "<p class=\"muted\">Checks non-empty values for duplicates.</p>",
    allowed_values: "<label>Comma-separated values<input name=\"allowed_values\" value=\"paid,pending,cancelled\"></label>",
    regex: "<label>Safe regular expression<input name=\"pattern\" value=\"ORD-[0-9]{3}\" maxlength=\"120\"></label>",
    numeric_range: "<label>Minimum<input name=\"minimum\" type=\"number\" value=\"0\"></label><label>Maximum<input name=\"maximum\" type=\"number\" value=\"100000\"></label>",
    freshness_days: "<label>Maximum age in days<input name=\"days\" type=\"number\" min=\"1\" max=\"3650\" value=\"30\"></label>",
  };
  byId("rule-parameters").innerHTML = templates[kind] || "";
  byId("quality-form").elements.name.value = kind === "unique" ? "Order key is unique" : `${kind.replaceAll("_", " ")} · ${field || "field"}`;
}

function requestActions(request) {
  const independentReviewer = Number(request.created_by) !== Number(state.actorId);
  if (request.status === "pending_review" && canReview() && independentReviewer) return `<div class="request-actions"><button class="button button-secondary" data-review="approve" data-id="${escapeHtml(request.id)}">Approve</button><button class="button button-danger" data-review="reject" data-id="${escapeHtml(request.id)}">Reject</button></div>`;
  if (request.status === "approved" && canReview() && independentReviewer) return `<div class="request-actions"><button class="button button-primary" data-fulfill="${escapeHtml(request.id)}" data-type="${escapeHtml(request.request_type)}">Record fulfillment</button></div>`;
  return "";
}

function renderPrivacyQueue(requests) {
  byId("privacy-queue").innerHTML = requests.length ? requests.map((request) => `<div class="request-card"><div><strong>${escapeHtml(request.request_type)} request #${escapeHtml(request.id)}</strong> ${statusPill(request.status)}<p>Subject reference ${escapeHtml(request.subject_ref)} · Created ${escapeHtml(formatDate(request.created_at))} · Due ${escapeHtml(formatDate(request.due_at))}</p><p>${escapeHtml(request.notes || "No note")}</p></div>${requestActions(request)}</div>`).join("") : emptyMessage("Submit a synthetic access or deletion request to start the approval flow.");
}

function renderCompactList(elementId, records, primary, secondary = "status") {
  const element = byId(elementId);
  element.innerHTML = records.length ? records.slice(0, 8).map((record) => `<div class="compact-item"><strong>${escapeHtml(record[primary])}</strong><span>${escapeHtml(record[secondary] ?? "")}</span></div>`).join("") : "";
}

function renderGovernance(data) {
  state.governance = data;
  renderCompactList("glossary-list", data.glossary || [], "name", "definition");
  renderCompactList("policy-list", data.access_policies || [], "role", "decision");
  renderCompactList("consent-list", data.consent || [], "purpose", "status");
  renderCompactList("impact-list", data.impact_assessments || [], "title", "status");
  renderCompactList("exception-list", data.exceptions || [], "category", "status");
  renderCompactList("lineage-list", data.lineage || [], "upstream_name", "downstream_name");
  renderCompactList("retention-summary", [data.retention], "name", "retention_days");
  const retentionForm = byId("retention-form");
  retentionForm.elements.retention_days.value = data.retention.retention_days;
  const datasetId = byId("contract-form").elements.dataset_id.value;
  if (datasetId) api(`/api/datasets/${encodeURIComponent(datasetId)}/contracts`).then((contracts) => {
    renderCompactList("contract-list", contracts, "version", "status");
  }).catch(showError);
  const expiry = new Date(); expiry.setDate(expiry.getDate() + 30);
  byId("exception-form").elements.expires_at.min = new Date().toISOString().slice(0, 10);
  byId("exception-form").elements.expires_at.value ||= expiry.toISOString().slice(0, 10);
}

async function refreshAudit() {
  const [events, verification] = await Promise.all([api("/api/audit"), api("/api/audit/verify")]);
  state.audit = events;
  byId("audit-verification").className = `verification-card ${verification.valid ? "valid" : "invalid"}`;
  byId("audit-verification").textContent = verification.valid ? `Integrity verified · ${verification.events_checked} event(s) checked · SHA-256 chain is intact.` : `Integrity issue at event ${verification.broken_event_id}.`;
  const headers = [{ key: "created_at", label: "Time", render: (row) => formatDate(row.created_at) }, { key: "actor", label: "Actor" }, { key: "action", label: "Action" }, { key: "entity_type", label: "Object" }, { key: "event_hash", label: "Event digest", render: (row) => `${String(row.event_hash).slice(0, 16)}…` }];
  byId("audit-table").innerHTML = table(headers, events);
}

async function refreshEverything() {
  byId("org-summary").textContent = `Loading ${state.persona.org}…`;
  const identity = await api("/api/me");
  state.actorId = identity.id;
  const dashboard = await api("/api/dashboard");
  renderDashboard(dashboard);
  const governance = await api("/api/governance");
  renderGovernance(governance);
  await Promise.all([loadQualityHistory(), refreshAudit()]);
}

function addSourceAndDatasetHandlers() {
  withForm(byId("source-form"), (body) => api("/api/sources", { method: "POST", body }), (source) => {
    byId("dataset-form").elements.source_id.value = String(source.id);
    byId("dataset-form").elements.name.value = source.name.includes("orders") ? "Synthetic order events" : "Synthetic support tickets";
  });
  withForm(byId("dataset-form"), (body) => api("/api/datasets", { method: "POST", body: numericFields(body, ["source_id"]) }), (dataset) => {
    state.selectedDataset = String(dataset.id);
  });
  byId("classification-dataset").addEventListener("change", (event) => {
    state.selectedDataset = event.target.value;
    loadClassifications().catch(showError);
  });
  byId("save-classification").addEventListener("click", async () => {
    const datasetId = byId("classification-dataset").value;
    if (!datasetId) return showError(new Error("Choose a dataset first."));
    const fields = [...document.querySelectorAll(".field-row[data-field-id]")].map((row) => ({
      id: Number(row.dataset.fieldId),
      classification: row.querySelector("[data-field-classification]").value,
      contains_personal: row.querySelector("[data-field-personal]").checked,
      masking_rule: row.querySelector("[data-field-masking]").value,
    }));
    try {
      await api(`/api/datasets/${encodeURIComponent(datasetId)}/fields/classify`, { method: "POST", body: { fields } });
      await refreshEverything();
      notify("Field classification saved and audited.");
    } catch (error) { showError(error); }
  });
}

function addQualityHandlers() {
  byId("quality-form").elements.dataset_id.addEventListener("change", () => loadQualityFormFields().catch(showError));
  byId("quality-form").elements.kind.addEventListener("change", updateRuleParameters);
  byId("quality-form").elements.field.addEventListener("change", updateRuleParameters);
  withForm(byId("quality-form"), (body) => {
    const config = { field: body.field };
    if (body.kind === "allowed_values") config.values = body.allowed_values.split(",").map((value) => value.trim()).filter(Boolean);
    if (body.kind === "regex") config.pattern = body.pattern;
    if (body.kind === "numeric_range") { config.minimum = Number(body.minimum); config.maximum = Number(body.maximum); }
    if (body.kind === "freshness_days") config.days = Number(body.days);
    return api(`/api/datasets/${encodeURIComponent(body.dataset_id)}/quality/rules`, { method: "POST", body: { name: body.name, kind: body.kind, config } });
  });
  byId("quality-dataset").addEventListener("change", () => loadQualityHistory().catch(showError));
  byId("run-quality").addEventListener("click", async () => {
    const datasetId = byId("quality-dataset").value;
    if (!datasetId) return showError(new Error("Choose a dataset first."));
    try {
      const run = await api(`/api/datasets/${encodeURIComponent(datasetId)}/quality/runs`, { method: "POST", body: {} });
      renderQualityResult(run);
      await refreshEverything();
      notify(`Quality run completed on ${run.row_count} synthetic row(s).`);
    } catch (error) { showError(error); }
  });
}

function addPrivacyHandlers() {
  withForm(byId("privacy-form"), async (body) => {
    const result = await api("/api/privacy/requests", { method: "POST", body });
    byId("privacy-form").elements.subject_ref.value = "";
    return result;
  }, (request) => { notify(`Request #${request.id} is now waiting for review.`); });
  byId("refresh-requests").addEventListener("click", () => refreshEverything().catch(showError));
  byId("privacy-queue").addEventListener("click", async (event) => {
    const review = event.target.closest("[data-review]");
    const fulfill = event.target.closest("[data-fulfill]");
    try {
      if (review) {
        await api(`/api/privacy/requests/${encodeURIComponent(review.dataset.id)}/review`, { method: "POST", body: { decision: review.dataset.review, comment: "Reviewed in the local synthetic demonstration." } });
        await refreshEverything();
        notify(`Request ${review.dataset.review} decision recorded.`);
      }
      if (fulfill) {
        const method = fulfill.dataset.type === "deletion" ? "deletion_recorded" : ["access", "portability"].includes(fulfill.dataset.type) ? "access_package" : "simulated_review";
        await api(`/api/privacy/requests/${encodeURIComponent(fulfill.dataset.fulfill)}/fulfill`, { method: "POST", body: { method } });
        await refreshEverything();
        notify("Simulated fulfillment and evidence digest recorded.");
      }
    } catch (error) { showError(error); }
  });
}

function addGovernanceHandlers() {
  withForm(byId("glossary-form"), (body) => api("/api/glossary", { method: "POST", body }));
  withForm(byId("contract-form"), (body) => api(`/api/datasets/${encodeURIComponent(body.dataset_id)}/contracts`, { method: "POST", body: { status: "active", contract: { change_note: body.change_note, fields: [], compatibility: "review required" } } }));
  withForm(byId("policy-form"), (body) => api(`/api/datasets/${encodeURIComponent(body.dataset_id)}/access-policies`, { method: "POST", body: { ...body, dataset_id: undefined } }));
  withForm(byId("consent-form"), (body) => api("/api/consent", { method: "POST", body: numericFields(body, ["duration_days"]) }));
  withForm(byId("impact-form"), (body) => api("/api/impact-assessments", { method: "POST", body: numericFields(body, ["dataset_id"]) }));
  withForm(byId("exception-form"), (body) => api("/api/exceptions", { method: "POST", body: { ...body, dataset_id: Number(body.dataset_id), expires_at: new Date(`${body.expires_at}T23:59:59Z`).toISOString() } }));
  withForm(byId("lineage-form"), (body) => api("/api/lineage", { method: "POST", body: numericFields(body, ["upstream_id", "downstream_id"]) }));
  withForm(byId("retention-form"), (body) => api("/api/retention", { method: "PUT", body: numericFields(body, ["retention_days"]) }));
  byId("purge-expired").addEventListener("click", async () => {
    if (!window.confirm("Apply the configured local retention policy now?")) return;
    try { const result = await api("/api/retention/purge", { method: "POST", body: {} }); await refreshEverything(); notify(`Retention purge recorded. ${JSON.stringify(result.removed_counts)}`); } catch (error) { showError(error); }
  });
}

function addEvidenceHandlers() {
  byId("verify-audit").addEventListener("click", async () => {
    try {
      const result = await api("/api/audit/verify");
      byId("audit-verification").className = `verification-card ${result.valid ? "valid" : "invalid"}`;
      byId("audit-verification").textContent = result.valid ? `Integrity verified · ${result.events_checked} event(s) checked.` : `Integrity issue at event ${result.broken_event_id}.`;
    } catch (error) { showError(error); }
  });
  byId("refresh-audit").addEventListener("click", () => refreshAudit().catch(showError));
  withForm(byId("export-form"), async (body) => {
    const created = await api("/api/exports", { method: "POST", body });
    const exportData = await api(`/api/exports/${encodeURIComponent(created.id)}`);
    byId("export-result").innerHTML = `<div class="result-summary"><span>Audited ${escapeHtml(created.scope)} export · ${escapeHtml(created.row_count)} row(s)</span><span>${escapeHtml(created.sha256.slice(0, 12))}…</span></div><button class="button button-secondary" id="download-export" type="button">Download ${escapeHtml(created.format.toUpperCase())}</button>`;
    byId("download-export").addEventListener("click", () => {
      const blob = new Blob([exportData.payload], { type: created.format === "csv" ? "text/csv;charset=utf-8" : "application/json;charset=utf-8" });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `governance-${created.scope}-${created.id}.${created.format}`;
      link.click();
      URL.revokeObjectURL(link.href);
    }, { once: true });
    return created;
  });
}

function setupRefresh() {
  byId("refresh-dashboard").addEventListener("click", () => refreshEverything().then(() => notify("Dashboard refreshed from local storage.")).catch(showError));
}

function setupForms() {
  addSourceAndDatasetHandlers();
  addQualityHandlers();
  addPrivacyHandlers();
  addGovernanceHandlers();
  addEvidenceHandlers();
  setupRefresh();
}

async function start() {
  setupPersonas();
  setupNavigation();
  setupForms();
  updateRuleParameters();
  try {
    const health = await fetch("/api/health").then((response) => response.json());
    if (health.status !== "ok") throw new Error("The local service is not ready.");
    await refreshEverything();
  } catch (error) { showError(error); }
}

document.addEventListener("DOMContentLoaded", start);
