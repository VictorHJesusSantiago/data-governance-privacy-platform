"use strict";

const state = {
  token: sessionStorage.getItem("dgpp-session") || "",
  identity: null,
  demo: null,
  dashboard: null,
  collections: {},
  lastControlReport: null,
  view: "dashboard",
};

const loginView = document.querySelector("#login-view");
const applicationView = document.querySelector("#application-view");
const loginForm = document.querySelector("#login-form");
const loginError = document.querySelector("#login-error");
const loginSelect = document.querySelector("#login-username");
const loginPassword = document.querySelector("#login-password");
const loginHint = document.querySelector("#login-hint");
const identityLabel = document.querySelector("#identity-label");
const notice = document.querySelector("#notice");
const workspace = document.querySelector("#workspace");
const heading = document.querySelector("#view-heading");

const viewNames = {
  dashboard: "Visão geral",
  inventory: "Inventário",
  quality: "Qualidade",
  privacy: "Privacidade",
  policies: "Políticas",
  approvals: "Aprovações",
  reports: "Relatórios",
};

const demoFields = [
  { name: "record_key", type: "identifier", classification: "internal" },
  { name: "region_code", type: "text", classification: "internal" },
  { name: "account_tier", type: "text", classification: "internal" },
  { name: "contact_tag", type: "pseudonymous_reference", classification: "personal" },
];

function element(tag, className = "", text = "") {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== null && text !== undefined) node.textContent = String(text);
  return node;
}

function setNotice(message, isError = false) {
  notice.hidden = !message;
  notice.className = isError ? "notice notice-caution" : "notice";
  notice.textContent = message || "";
}

function apiErrorMessage(error) {
  return error instanceof Error ? error.message : "A operação não foi concluída.";
}

async function request(path, method = "GET", payload = undefined) {
  const headers = { Accept: "application/json" };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  const options = { method, headers, credentials: "same-origin" };
  if (payload !== undefined) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(payload);
  }
  const response = await fetch(path, options);
  const result = response.status === 204 ? {} : await response.json();
  if (!response.ok) {
    if (response.status === 401 && state.token) clearSession();
    throw new Error(result.error || "A operação não foi concluída.");
  }
  return result;
}

function clearSession() {
  state.token = "";
  state.identity = null;
  state.lastControlReport = null;
  sessionStorage.removeItem("dgpp-session");
  applicationView.hidden = true;
  loginView.hidden = false;
  document.querySelector("#identity-panel").hidden = true;
}

function roleCan(capability) {
  const role = state.identity ? state.identity.role : "";
  const matrix = {
    inventory: ["admin", "steward"],
    quality: ["admin", "steward"],
    policy: ["admin", "steward"],
    privacy: ["admin", "privacy"],
    approval: ["admin", "approver"],
  };
  return (matrix[capability] || []).includes(role);
}

function setIdentity(identity) {
  state.identity = identity;
  identityLabel.textContent = `${identity.username} · ${identity.role} · ${identity.organization_id.slice(0, 8)}`;
  document.querySelector("#identity-panel").hidden = false;
  loginView.hidden = true;
  applicationView.hidden = false;
  for (const button of document.querySelectorAll(".nav-button")) {
    const view = button.dataset.view;
    const privateOnly = view === "privacy" && !roleCan("privacy");
    const policyOnly = view === "policies" && !roleCan("policy");
    const approvalOnly = view === "approvals" && !roleCan("approval");
    button.hidden = privateOnly || policyOnly || approvalOnly;
  }
}

async function loadDemoInfo() {
  try {
    state.demo = await request("/api/demo-info");
    loginSelect.replaceChildren();
    for (const [roleKey, username] of Object.entries(state.demo.accounts)) {
      const role = roleKey.endsWith("-other") ? "viewer · outra organização" : roleKey;
      const option = element("option", "", `${username} · ${role}`);
      option.value = username;
      loginSelect.append(option);
    }
    loginPassword.value = state.demo.password;
    loginHint.textContent = `Senha local compartilhada: ${state.demo.password}. Todas as contas e organizações são sintéticas.`;
  } catch {
    loginError.textContent = "A API local ainda não respondeu. Atualize a página após iniciar o serviço.";
  }
}

async function signIn(event) {
  event.preventDefault();
  loginError.textContent = "";
  try {
    const result = await request("/api/login", "POST", {
      username: loginSelect.value,
      password: loginPassword.value,
    });
    state.token = result.token;
    sessionStorage.setItem("dgpp-session", result.token);
    setIdentity(result.identity);
    await refreshWorkspace();
    setNotice("Sessão local iniciada. As operações usam dados sintéticos.");
  } catch (error) {
    loginError.textContent = apiErrorMessage(error);
  }
}

async function signOut() {
  try {
    await request("/api/logout", "POST", {});
  } catch {
    setNotice("A sessão local foi encerrada neste navegador.");
  }
  clearSession();
}

async function refreshWorkspace() {
  if (!state.token) return;
  try {
    const [dashboard, collections] = await Promise.all([
      request("/api/dashboard"),
      request("/api/collections"),
    ]);
    state.dashboard = dashboard;
    state.collections = collections;
    renderCurrentView();
  } catch (error) {
    setNotice(apiErrorMessage(error), true);
  }
}

function collection(name) {
  return Array.isArray(state.collections[name]) ? state.collections[name] : [];
}

function panel(title, description = "") {
  const card = element("section", "data-card");
  const top = element("div", "panel-heading");
  const text = element("div");
  text.append(element("h3", "", title));
  if (description) text.append(element("p", "muted small-copy", description));
  top.append(text);
  card.append(top);
  return card;
}

function grid(...children) {
  const container = element("div", "section-grid");
  for (const child of children) if (child) container.append(child);
  return container;
}

function displayValue(value) {
  if (Array.isArray(value)) return value.join(", ");
  if (value && typeof value === "object") return JSON.stringify(value);
  if (value === null || value === undefined || value === "") return "—";
  return String(value);
}

function badge(value) {
  const label = displayValue(value);
  const node = element("span", "badge", label.replaceAll("_", " "));
  if (["attention", "pending approval", "pending"].includes(label.replaceAll("_", " ").toLowerCase())) {
    node.classList.add("badge-attention");
  }
  if (label === "denied") node.classList.add("badge-denied");
  return node;
}

function table(records, columns, actionFactory = null) {
  const wrap = element("div", "table-wrap");
  if (!records.length) {
    wrap.append(element("p", "empty-state", "Ainda não há registros nesta seção."));
    return wrap;
  }
  const tableNode = element("table");
  const head = element("thead");
  const headRow = element("tr");
  for (const column of columns) headRow.append(element("th", "", column.label));
  if (actionFactory) headRow.append(element("th", "", "Ações"));
  head.append(headRow);
  const body = element("tbody");
  for (const record of records) {
    const row = element("tr");
    for (const column of columns) {
      const cell = element("td");
      const value = column.render ? column.render(record) : record[column.key];
      if (column.status) cell.append(badge(value));
      else cell.textContent = displayValue(value);
      row.append(cell);
    }
    if (actionFactory) {
      const cell = element("td");
      const actions = element("div", "row-actions");
      for (const action of actionFactory(record)) actions.append(action);
      cell.append(actions);
      row.append(cell);
    }
    body.append(row);
  }
  tableNode.append(head, body);
  wrap.append(tableNode);
  return wrap;
}

function addForm(container, title, description, fields, onSubmit) {
  const card = panel(title, description);
  const form = element("form", "form-stack");
  for (const spec of fields) {
    const label = element("label", "form-field");
    const title = element("span", "", spec.label);
    const control = spec.type === "textarea"
      ? element("textarea")
      : spec.type === "select"
        ? element("select")
        : element("input");
    control.name = spec.name;
    control.required = Boolean(spec.required);
    if (spec.type === "select") {
      for (const optionData of spec.options || []) {
        const option = element("option", "", optionData.label);
        option.value = optionData.value;
        control.append(option);
      }
    } else if (spec.type !== "textarea") {
      control.type = spec.type === "number" ? "number" : "text";
      if (spec.min !== undefined) control.min = String(spec.min);
      if (spec.max !== undefined) control.max = String(spec.max);
    }
    if (spec.value !== undefined) control.value = spec.value;
    if (spec.placeholder) control.placeholder = spec.placeholder;
    if (spec.description) label.append(title, control, element("span", "field-description", spec.description));
    else label.append(title, control);
    form.append(label);
  }
  const submit = element("button", "button button-primary", "Salvar registro");
  submit.type = "submit";
  form.append(submit);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    try {
      const values = Object.fromEntries(new FormData(form).entries());
      await onSubmit(values);
      form.reset();
      await refreshWorkspace();
    } catch (error) {
      setNotice(apiErrorMessage(error), true);
    } finally {
      submit.disabled = false;
    }
  });
  card.append(form);
  container.append(card);
  return card;
}

function button(label, onClick, kind = "button-secondary") {
  const control = element("button", `button button-small ${kind}`, label);
  control.type = "button";
  control.addEventListener("click", async () => {
    control.disabled = true;
    try {
      await onClick();
      await refreshWorkspace();
    } catch (error) {
      setNotice(apiErrorMessage(error), true);
    } finally {
      control.disabled = false;
    }
  });
  return control;
}

async function submit(path, payload, message) {
  await request(path, "POST", payload);
  setNotice(message);
}

function optionsFrom(records, labelKey = "name") {
  return records.map((record) => ({ value: record.id, label: record[labelKey] || record.id }));
}

function renderCurrentView() {
  heading.textContent = viewNames[state.view] || viewNames.dashboard;
  for (const nav of document.querySelectorAll(".nav-button")) {
    if (nav.dataset.view === state.view) nav.setAttribute("aria-current", "page");
    else nav.removeAttribute("aria-current");
  }
  workspace.replaceChildren();
  const renderers = {
    dashboard: renderDashboard,
    inventory: renderInventory,
    quality: renderQuality,
    privacy: renderPrivacy,
    policies: renderPolicies,
    approvals: renderApprovals,
    reports: renderReports,
  };
  (renderers[state.view] || renderDashboard)();
}

function renderDashboard() {
  const data = state.dashboard || { counts: {}, connectors: [], pending_approvals: 0 };
  const count = (key) => data.counts[key] || 0;
  const metrics = element("div", "metric-grid");
  const values = [
    ["Fontes", count("sources")],
    ["Conjuntos de dados", count("datasets")],
    ["Execuções de qualidade", count("quality_runs")],
    ["Aprovações pendentes", data.pending_approvals || 0],
  ];
  for (const [label, value] of values) {
    const card = element("article", "metric-card");
    card.append(element("span", "metric-label", label), element("strong", "metric-value", value));
    metrics.append(card);
  }
  workspace.append(metrics);
  const intro = panel("Operação da organização", data.organization || "Espaço local");
  intro.append(element("p", "muted small-copy", "O painel apresenta contagens e estados operacionais. Solicitações e referências de titulares não aparecem nesta visão."));
  intro.append(element("p", "small-copy", `Cadeia de auditoria: ${data.audit_chain?.valid ? "íntegra" : "revisar"} · ${data.audit_chain?.verified_events || 0} eventos verificados`));
  workspace.append(intro);
  const connectorGrid = element("div", "section-grid");
  for (const connector of data.connectors || []) {
    const card = panel(connector.label, connector.simulated ? "SIMULADO · LOCAL" : "CONECTOR");
    card.classList.add("connector-card");
    card.append(element("p", "muted small-copy", connector.description));
    connectorGrid.append(card);
  }
  workspace.append(connectorGrid);
  const runs = panel("Qualidade recente", "Resultados agregados, sem exibir valores de campos.");
  runs.append(table(data.latest_quality_runs || [], [
    { key: "created_at", label: "Executado em" },
    { key: "row_count", label: "Linhas" },
    { key: "rule_count", label: "Regras" },
    { key: "score", label: "Pontuação" },
    { key: "status", label: "Estado", status: true },
  ]));
  workspace.append(runs);
}

function renderInventory() {
  const sources = collection("sources");
  const datasets = collection("datasets");
  const canWrite = roleCan("inventory");
  const forms = element("div", "section-grid");
  if (canWrite) {
    addForm(forms, "Cadastrar fonte", "O conector permanece simulado e não lê uma origem externa.", [
      { name: "name", label: "Nome da fonte", required: true, placeholder: "Ledger demonstrativo" },
      { name: "connector_id", label: "Conector simulado", type: "select", required: true, options: [
        { value: "synthetic_csv", label: "CSV sintético local" },
        { value: "synthetic_events", label: "Eventos sintéticos locais" },
      ] },
      { name: "owner", label: "Responsável", required: true, value: state.identity.username },
      { name: "description", label: "Descrição", type: "textarea", placeholder: "Finalidade do sistema de origem" },
    ], (values) => submit("/api/sources", values, "Fonte simulada cadastrada."));
    addForm(forms, "Catalogar conjunto de dados", "Campos demonstrativos são definidos pelo conector local escolhido.", [
      { name: "name", label: "Nome do conjunto", required: true },
      { name: "source_id", label: "Fonte de origem", type: "select", required: true, options: optionsFrom(sources) },
      { name: "domain", label: "Domínio", required: true, value: "Operations" },
      { name: "owner", label: "Responsável", required: true, value: state.identity.username },
      { name: "description", label: "Descrição", type: "textarea" },
    ], (values) => submit("/api/datasets", {
      ...values,
      fields: values.source_id && sources.find((item) => item.id === values.source_id)?.connector_id === "synthetic_events"
        ? [
          { name: "event_key", type: "identifier", classification: "internal" },
          { name: "channel", type: "text", classification: "internal" },
          { name: "consent_state", type: "text", classification: "confidential" },
        ]
        : demoFields,
      tags: ["demo", "catalogued"],
    }, "Conjunto registrado com linhagem inicial."));
    const datasetOptions = optionsFrom(datasets);
    addForm(forms, "Classificar campos", "A etiqueta geral do conjunto é recalculada após cada alteração.", [
      { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: datasetOptions },
      { name: "field", label: "Campo", required: true, placeholder: "contact_tag" },
      { name: "classification", label: "Classificação", type: "select", required: true, options: [
        "public", "internal", "confidential", "personal",
      ].map((value) => ({ value, label: value })) },
    ], async (values) => {
      const dataset = datasets.find((item) => item.id === values.dataset_id);
      await submit(`/api/datasets/${values.dataset_id}/classify`, {
        classifications: { [values.field]: values.classification },
      }, "Classificação de campo atualizada.");
      if (!dataset) throw new Error("Conjunto não encontrado.");
    });
    addForm(forms, "Definir termo de glossário", "Definições pertencem à organização atual.", [
      { name: "term", label: "Termo", required: true },
      { name: "definition", label: "Definição", type: "textarea", required: true },
      { name: "owner", label: "Responsável", required: true, value: state.identity.username },
    ], (values) => submit("/api/glossary", values, "Termo adicionado ao glossário."));
    addForm(forms, "Versionar contrato", "Cada envio cria a próxima versão do esquema atual do conjunto.", [
      { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: datasetOptions },
      { name: "change_note", label: "Nota de alteração", required: true, placeholder: "Versão revisada para a demonstração" },
    ], (values) => submit("/api/contracts", values, "Nova versão de contrato registrada."));
    addForm(forms, "Registrar linhagem", "Vincule dois conjuntos catalogados e uma operação.", [
      { name: "source_dataset_id", label: "Origem", type: "select", required: true, options: datasetOptions },
      { name: "target_dataset_id", label: "Destino", type: "select", required: true, options: datasetOptions },
      { name: "operation", label: "Transformação", required: true, value: "reviewed_transformation" },
    ], (values) => submit("/api/lineage", values, "Relação de linhagem registrada."));
  }
  if (forms.childElementCount) workspace.append(forms);
  const sourceCard = panel("Sistemas de origem", "O rótulo de simulação é persistido com cada origem.");
  sourceCard.append(table(sources, [
    { key: "name", label: "Fonte" },
    { key: "connector_id", label: "Conector" },
    { key: "owner", label: "Responsável" },
    { key: "simulated", label: "Simulado" },
  ]));
  const datasetCard = panel("Catálogo de conjuntos", "Os esquemas armazenam metadados de campos, nunca linhas de origem.");
  datasetCard.append(table(datasets, [
    { key: "name", label: "Conjunto" },
    { key: "domain", label: "Domínio" },
    { key: "owner", label: "Responsável" },
    { key: "classification", label: "Classificação", status: true },
    { key: "fields", label: "Campos", render: (item) => (item.fields || []).map((field) => `${field.name} · ${field.classification}`).join(" | ") },
  ]));
  const glossaryCard = panel("Glossário", "Termos compartilhados no catálogo da organização.");
  glossaryCard.append(table(collection("glossary"), [
    { key: "term", label: "Termo" }, { key: "definition", label: "Definição" }, { key: "owner", label: "Responsável" },
  ]));
  const contractCard = panel("Contratos de dados", "Versões registradas do esquema e suas notas de revisão.");
  contractCard.append(table(collection("contracts"), [
    { key: "dataset_id", label: "Conjunto" }, { key: "version", label: "Versão" }, { key: "change_note", label: "Alteração" }, { key: "status", label: "Estado", status: true },
  ]));
  const contractVersions = collection("contracts");
  if (contractVersions.length >= 2) {
    const choices = contractVersions.map((contract) => ({
      value: contract.id,
      label: `${datasets.find((item) => item.id === contract.dataset_id)?.name || contract.dataset_id} · v${contract.version}`,
    }));
    const comparison = element("div", "contract-comparison");
    addForm(comparison, "Comparar versões", "Escolha versões do mesmo conjunto, da mais antiga para a mais recente.", [
      { name: "before_id", label: "Versão anterior", type: "select", required: true, options: choices },
      { name: "after_id", label: "Versão posterior", type: "select", required: true, options: choices },
    ], async (values) => {
      const result = await request("/api/contracts/compare", "POST", values);
      const summary = result.summary;
      const details = result.changes.map((change) => `${change.field}: ${change.kind}`).join("; ");
      setNotice(`${summary.total} alteração(ões). ${summary.compatibility}. ${details || "Schemas iguais."}`);
    });
    contractCard.append(comparison);
  }
  const lineageCard = panel("Linhagem", "Relações de origem são registradas em eventos separados.");
  lineageCard.append(table(collection("lineage"), [
    { key: "source_id", label: "Fonte" }, { key: "source_dataset_id", label: "Conjunto de origem" }, { key: "target_dataset_id", label: "Destino" }, { key: "operation", label: "Operação" },
  ]));
  if (datasets.length) {
    const impactForm = element("div", "lineage-impact");
    addForm(impactForm, "Consultar impacto de linhagem", "Analise os conjuntos a montante e a jusante registrados no catálogo.", [
      { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: optionsFrom(datasets) },
    ], async (values) => {
      const result = await request(`/api/datasets/${values.dataset_id}/lineage-impact`);
      const names = result.downstream.map((item) => {
        const name = datasets.find((dataset) => dataset.id === item.dataset_id)?.name || item.dataset_id;
        return `${name} (${item.distance})`;
      });
      const warning = result.historical_cycle_detected ? " Atenção: existe ciclo histórico na linhagem." : "";
      setNotice(`${result.upstream_count} a montante; ${result.downstream_count} a jusante. ${names.join(", ")}${warning}`);
    });
    lineageCard.append(impactForm);
  }
  workspace.append(grid(sourceCard, datasetCard), grid(glossaryCard, contractCard), lineageCard);
}

function renderQuality() {
  const datasets = collection("datasets");
  if (roleCan("quality")) {
    const forms = element("div", "section-grid");
    addForm(forms, "Criar regra", "Tipos são predefinidos e executados apenas nos registros sintéticos.", [
      { name: "name", label: "Nome da regra", required: true },
      { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: optionsFrom(datasets) },
      { name: "field", label: "Campo", required: true, placeholder: "region_code" },
      { name: "rule_type", label: "Verificação", type: "select", required: true, options: [
        ["not_null", "Não nulo"], ["unique", "Único"], ["minimum_length", "Comprimento mínimo"], ["allowed_values", "Valores permitidos"],
      ].map(([value, label]) => ({ value, label })) },
      { name: "minimum", label: "Comprimento mínimo", type: "number", min: 1, max: 100, value: 3 },
      { name: "allowed_values", label: "Valores permitidos, separados por vírgula", placeholder: "BR-S, BR-SE, BR-NE" },
    ], (values) => {
      const body = { ...values };
      if (values.rule_type === "minimum_length") body.minimum = Number(values.minimum);
      if (values.rule_type === "allowed_values") body.allowed_values = values.allowed_values.split(",").map((part) => part.trim()).filter(Boolean);
      if (values.rule_type !== "minimum_length") delete body.minimum;
      if (values.rule_type !== "allowed_values") delete body.allowed_values;
      return submit("/api/quality/rules", body, "Regra de qualidade cadastrada.");
    });
    addForm(forms, "Executar verificações", "A execução persiste contagens e estados, nunca os valores avaliados.", [
      { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: optionsFrom(datasets) },
    ], (values) => submit("/api/quality/run", values, "Verificação concluída. Consulte o resultado agregado abaixo."));
    workspace.append(forms);
  }
  const rulesCard = panel("Regras configuradas", "As regras disponíveis não executam expressões ou código fornecido pelo usuário.");
  rulesCard.append(table(collection("quality_rules"), [
    { key: "name", label: "Regra" }, { key: "dataset_id", label: "Conjunto" }, { key: "field", label: "Campo" }, { key: "rule_type", label: "Tipo" },
  ]));
  const runsCard = panel("Resultados de execução", "O resultado não inclui valores de campo nem amostras da origem.");
  runsCard.append(table(collection("quality_runs"), [
    { key: "created_at", label: "Executado em" }, { key: "dataset_id", label: "Conjunto" }, { key: "row_count", label: "Linhas sintéticas" }, { key: "rule_count", label: "Regras" }, { key: "score", label: "Pontuação" }, { key: "status", label: "Estado", status: true },
  ]));
  workspace.append(grid(rulesCard, runsCard));
}

function renderPrivacy() {
  if (!roleCan("privacy")) return workspace.append(element("p", "empty-state", "Esta área exige papel de privacidade."));
  const forms = element("div", "section-grid");
  addForm(forms, "Solicitação de titular", "Use somente uma referência sintética. A decisão segue para aprovação.", [
    { name: "request_type", label: "Direito solicitado", type: "select", required: true, options: [{ value: "access", label: "Acesso" }, { value: "deletion", label: "Eliminação" }] },
    { name: "subject_ref", label: "Referência sintética", required: true, value: "subj-demo-014" },
    { name: "due_in_days", label: "Prazo operacional em dias", type: "number", min: 1, max: 365, value: 30 },
  ], (values) => submit("/api/privacy-requests", { ...values, due_in_days: Number(values.due_in_days) }, "Solicitação registrada e encaminhada para aprovação."));
  addForm(forms, "Registrar consentimento", "A referência não pode ser e-mail ou identificador natural.", [
    { name: "subject_ref", label: "Referência sintética", required: true, value: "subj-demo-014" },
    { name: "purpose", label: "Finalidade", required: true, value: "service_analytics" },
    { name: "evidence_note", label: "Nota de evidência", value: "synthetic demo record" },
  ], (values) => submit("/api/consents", values, "Consentimento demonstrativo registrado."));
  addForm(forms, "Avaliação de impacto", "Dimensões são marcadores de revisão humana, não uma conclusão legal.", [
    { name: "title", label: "Título", required: true },
    { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: optionsFrom(collection("datasets")) },
    { name: "purpose", label: "Finalidade", type: "textarea", required: true },
    { name: "risk_dimensions", label: "Dimensões, separadas por vírgula", placeholder: "sensitive_classification, broad_access" },
    { name: "mitigations", label: "Mitigações, separadas por vírgula", placeholder: "least_privilege, review" },
    { name: "reviewer", label: "Responsável pela revisão" },
  ], (values) => submit("/api/impact-assessments", {
    ...values,
    risk_dimensions: values.risk_dimensions.split(",").map((part) => part.trim()).filter(Boolean),
    mitigations: values.mitigations.split(",").map((part) => part.trim()).filter(Boolean),
  }, "Avaliação de impacto aberta para análise humana."));
  addForm(forms, "Abrir exceção", "Toda exceção exige decisão de aprovação e uma validade operacional.", [
    { name: "title", label: "Exceção", required: true },
    { name: "control", label: "Controle afetado", required: true },
    { name: "justification", label: "Justificativa", type: "textarea", required: true },
    { name: "owner", label: "Responsável", required: true, value: state.identity.username },
    { name: "expires_in_days", label: "Expira em dias", type: "number", min: 1, max: 365, value: 30 },
  ], (values) => submit("/api/exceptions", { ...values, expires_in_days: Number(values.expires_in_days) }, "Exceção encaminhada para aprovação."));
  workspace.append(forms);
  const requests = panel("Solicitações", "A lista de trabalho usa uma referência sintética mínima.");
  requests.append(table(collection("privacy_requests"), [
    { key: "request_type", label: "Tipo" }, { key: "subject_ref", label: "Referência sintética" }, { key: "received_at", label: "Recebida" }, { key: "status", label: "Estado", status: true }, { key: "evidence_id", label: "Evidência" },
  ]));
  const consents = panel("Consentimentos", "Estados podem ser atualizados e permanecem na trilha operacional.");
  consents.append(table(collection("consents"), [
    { key: "subject_ref", label: "Referência sintética" }, { key: "purpose", label: "Finalidade" }, { key: "status", label: "Estado", status: true }, { key: "captured_at", label: "Capturado em" },
  ], (record) => [button(record.status === "granted" ? "Retirar" : "Restaurar", () => submit(`/api/consents/${record.id}/status`, { status: record.status === "granted" ? "withdrawn" : "granted" }, "Estado do consentimento atualizado."))]));
  const impacts = panel("Avaliações de impacto", "O registro apoia documentação e revisão por pessoas responsáveis.");
  impacts.append(table(collection("impact_assessments"), [
    { key: "title", label: "Avaliação" }, { key: "dataset_id", label: "Conjunto" }, { key: "risk_dimensions", label: "Dimensões" }, { key: "status", label: "Estado", status: true },
  ]));
  const exceptions = panel("Exceções", "Exceções aguardam uma decisão humana e têm validade declarada.");
  exceptions.append(table(collection("exceptions"), [
    { key: "title", label: "Exceção" }, { key: "control", label: "Controle" }, { key: "owner", label: "Responsável" }, { key: "expires_in_days", label: "Validade em dias" }, { key: "status", label: "Estado", status: true },
  ]));
  workspace.append(grid(requests, consents), grid(impacts, exceptions));
}

function renderPolicies() {
  if (!roleCan("policy")) return workspace.append(element("p", "empty-state", "Esta área exige papel de curadoria ou administração."));
  const datasets = collection("datasets");
  const forms = element("div", "section-grid");
  addForm(forms, "Política de acesso", "Decisão consultiva por papel e classificação máxima permitida.", [
    { name: "name", label: "Nome da política", required: true },
    { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: optionsFrom(datasets) },
    { name: "roles", label: "Papéis, separados por vírgula", required: true, value: "steward, privacy" },
    { name: "maximum_classification", label: "Classificação máxima", type: "select", required: true, options: ["public", "internal", "confidential", "personal"].map((value) => ({ value, label: value })) },
    { name: "purpose", label: "Finalidade", required: true, value: "operational_review" },
  ], (values) => submit("/api/access-policies", { ...values, roles: values.roles.split(",").map((part) => part.trim()).filter(Boolean) }, "Política de acesso registrada."));
  addForm(forms, "Política de retenção", "A poda afeta apenas resultados operacionais da coleção escolhida e é auditada.", [
    { name: "name", label: "Nome da política", required: true },
    { name: "target_collection", label: "Coleção operacional", type: "select", required: true, options: ["quality_runs", "exceptions", "consents"].map((value) => ({ value, label: value })) },
    { name: "retention_days", label: "Dias para retenção", type: "number", min: 1, max: 3650, value: 365 },
    { name: "scope_note", label: "Nota de escopo", required: true, value: "Synthetic operational metadata only" },
  ], (values) => submit("/api/retention-policies", { ...values, retention_days: Number(values.retention_days) }, "Política de retenção registrada."));
  addForm(forms, "Política de mascaramento", "A prévia aplica a regra a um valor sintético determinístico.", [
    { name: "name", label: "Nome da política", required: true },
    { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: optionsFrom(datasets) },
    { name: "field", label: "Campo", required: true, value: "contact_tag" },
    { name: "mode", label: "Técnica", type: "select", required: true, options: ["redact", "partial", "tokenize"].map((value) => ({ value, label: value })) },
    { name: "purpose", label: "Finalidade", required: true, value: "safe_preview" },
  ], (values) => submit("/api/masking-policies", values, "Política de mascaramento registrada."));
  addForm(forms, "Avaliar acesso", "Verifica a política para o papel da sessão atual.", [
    { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: optionsFrom(datasets) },
    { name: "purpose", label: "Finalidade declarada", required: true, value: "catalog_review" },
  ], async (values) => {
    const result = await request("/api/access/evaluate", "POST", values);
    setNotice(`Acesso ${result.allowed ? "permitido" : "não permitido"} para este papel. Avaliação registrada na política operacional.`);
  });
  addForm(forms, "Prévia mascarada", "A resposta retorna somente a versão transformada do valor sintético.", [
    { name: "dataset_id", label: "Conjunto", type: "select", required: true, options: optionsFrom(datasets) },
    { name: "field", label: "Campo", required: true, value: "contact_tag" },
  ], async (values) => {
    const result = await request(`/api/datasets/${values.dataset_id}/masking-preview`, "POST", { field: values.field });
    setNotice(`Prévia simulada do campo ${result.field}: ${result.masked_value}`);
  });
  workspace.append(forms);
  const access = panel("Políticas de acesso", "Papel, conjunto, finalidade e classificação máxima.");
  access.append(table(collection("access_policies"), [
    { key: "name", label: "Política" }, { key: "dataset_id", label: "Conjunto" }, { key: "roles", label: "Papéis" }, { key: "maximum_classification", label: "Máximo" }, { key: "status", label: "Estado", status: true },
  ]));
  const retention = panel("Retenção operacional", "Cada execução de poda cria um evento na trilha imutável.");
  retention.append(table(collection("retention_policies"), [
    { key: "name", label: "Política" }, { key: "target_collection", label: "Coleção" }, { key: "retention_days", label: "Dias" }, { key: "status", label: "Estado", status: true },
  ], (record) => state.identity?.role === "admin" ? [button("Aplicar poda", () => submit(`/api/retention/${record.id}/prune`, {}, "Retenção aplicada; a auditoria foi preservada."), "button-danger")] : []));
  const masking = panel("Políticas de mascaramento", "Técnicas disponíveis: redação, exibição parcial e token HMAC local.");
  masking.append(table(collection("masking_policies"), [
    { key: "name", label: "Política" }, { key: "dataset_id", label: "Conjunto" }, { key: "field", label: "Campo" }, { key: "mode", label: "Técnica" },
  ]));
  workspace.append(grid(access, retention), masking);
}

function renderApprovals() {
  if (!roleCan("approval")) return workspace.append(element("p", "empty-state", "Esta área exige papel de aprovação."));
  const pendingRequests = collection("privacy_requests").filter((item) => item.status === "pending_approval");
  const pendingExceptions = collection("exceptions").filter((item) => item.status === "pending_approval");
  const requestCard = panel("Solicitações de privacidade", "Escolha uma decisão e um motivo controlado. Não há campo de texto livre.");
  requestCard.append(table(pendingRequests, [
    { key: "request_type", label: "Tipo" }, { key: "subject_ref", label: "Referência sintética" }, { key: "received_at", label: "Recebida" },
  ], (record) => decisionButtons("privacy-requests", record.id)));
  const exceptionCard = panel("Exceções de controle", "A decisão fica ligada à exceção e a uma evidência hash.");
  exceptionCard.append(table(pendingExceptions, [
    { key: "title", label: "Exceção" }, { key: "control", label: "Controle" }, { key: "justification", label: "Justificativa" },
  ], (record) => decisionButtons("exceptions", record.id)));
  const evidence = panel("Evidências registradas", "Hash de decisão, código de motivo, responsável e horário.");
  evidence.append(table(collection("approvals").filter((item) => item.evidence_hash), [
    { key: "approval_type", label: "Tipo" }, { key: "decision", label: "Decisão", status: true }, { key: "reason_code", label: "Motivo" }, { key: "decided_at", label: "Decidido em" }, { key: "evidence_hash", label: "Hash de evidência" },
  ]));
  workspace.append(requestCard, exceptionCard, evidence);
}

function decisionButtons(collectionName, recordId) {
  const decide = (decision, reasonCode) => async () => {
    const path = `/api/${collectionName}/${recordId}/decide`;
    await submit(path, { decision, reason_code: reasonCode }, `Decisão ${decision === "approve" ? "aprovada" : "negada"} e evidência registrada.`);
  };
  return [
    button("Aprovar", decide("approve", "scope_confirmed")),
    button("Negar", decide("deny", "not_in_scope"), "button-danger"),
  ];
}

function renderReports() {
  const coverageCard = panel("Cobertura do catálogo", "Identifique lacunas de documentação e controles por conjunto.");
  const coverageOutput = element("div");
  coverageCard.append(button("Consultar cobertura", async () => {
    const result = await request("/api/reports/catalog-coverage");
    coverageOutput.replaceChildren();
    coverageOutput.append(element("p", "muted small-copy", `${result.dataset_count} conjuntos analisados; ${result.datasets_with_gaps} com lacunas.`));
    const names = {
      owner_present: "Responsável",
      fields_classified: "Campos classificados",
      contract_present: "Contrato ativo",
      quality_rule_present: "Regra de qualidade ativa",
      quality_run_present: "Execução de qualidade com regras",
      access_policy_present: "Política de acesso",
      sensitive_fields_masked: "Mascaramento de campos sensíveis",
    };
    const rows = Object.entries(result.missing_counts).map(([key, value]) => ({ control: names[key] || key, missing: value }));
    coverageOutput.append(table(rows, [{ key: "control", label: "Controle" }, { key: "missing", label: "Conjuntos com lacuna" }]));
    if (Object.keys(result.truncated_collections).length) {
      coverageOutput.append(element("p", "muted small-copy", "Resultado parcial: mais de 500 registros em uma ou mais coleções."));
    }
    coverageOutput.append(element("p", "muted small-copy", "Indicadores operacionais; é necessária revisão humana."));
  }));
  coverageCard.append(coverageOutput);
  const assuranceCard = panel(
    "Garantia operacional versionada",
    "Execute 13.000 verificações de metadados em 1.000 pacotes locais. O resultado é limitado à organização atual.",
  );
  const assuranceOutput = element("div");
  const showAssurance = (result) => {
    assuranceOutput.replaceChildren();
    if (!result) return;
    const summary = `${result.pack_count} pacotes · ${result.check_count} verificações · ${result.passed_count} aprovadas · ${result.attention_count} para revisão · ${result.not_applicable_count} sem dados aplicáveis.`;
    assuranceOutput.append(element("p", "muted small-copy", summary));
    const severities = Object.entries(result.attention_by_severity || {}).map(([severity, count]) => ({ severity, count }));
    assuranceOutput.append(table(severities, [
      { key: "severity", label: "Severidade" },
      { key: "count", label: "Verificações para revisão" },
    ]));
    if (result.findings?.length) {
      assuranceOutput.append(element("h4", "", "Primeiros apontamentos"));
      assuranceOutput.append(table(result.findings, [
        { key: "check_id", label: "Controle" },
        { key: "collection", label: "Área" },
        { key: "severity", label: "Severidade" },
        { key: "failed_count", label: "Ocorrências" },
        { key: "objective", label: "Objetivo" },
        { key: "recommendation", label: "Próxima revisão" },
      ]));
    }
    const partial = Object.entries(result.collection_coverage || {}).filter(([, count]) => count.partial);
    if (partial.length) {
      assuranceOutput.append(element("p", "muted small-copy", `Amostra parcial em ${partial.length} coleções, com limite de 500 registros por coleção.`));
    }
    assuranceOutput.append(element("p", "muted small-copy", `Evidência persistida ${result.id ? `como ${result.id}` : "localmente"}; a execução não inclui valores de campo nem referências de titulares.`));
    assuranceOutput.append(element("p", "muted small-copy", result.legal_assessment));
  };
  assuranceCard.append(button("Executar controles e guardar evidência", async () => {
    state.lastControlReport = await request("/api/reports/control-assurance", "POST", {});
    showAssurance(state.lastControlReport);
    setNotice("Controles executados. O resumo foi persistido e auditado na organização atual.");
  }));
  assuranceCard.append(button("Baixar a última evidência", async () => {
    if (!state.lastControlReport) {
      state.lastControlReport = collection("control_runs")[0] || null;
    }
    if (!state.lastControlReport) throw new Error("Execute os controles antes de baixar uma evidência.");
    downloadJson("dgpp-evidencia-controles.json", state.lastControlReport);
  }));
  assuranceCard.append(assuranceOutput);
  showAssurance(state.lastControlReport || collection("control_runs")[0] || null);
  const reportCard = panel("Relatório operacional", "Contagens agregadas e resumos de qualidade da organização atual.");
  const reportButton = button("Exportar relatório JSON", async () => {
    const report = await request("/api/reports/export");
    downloadJson("dgpp-relatorio-operacional.json", report);
    setNotice("Exportação criada e registrada na auditoria.");
  });
  reportCard.append(reportButton);
  reportCard.append(element("p", "muted small-copy", "O arquivo não contém referência de titular, linha de origem ou valor de campo."));
  const auditCard = panel("Trilha de auditoria", "Exportação organiza eventos por organização e verifica a cadeia de hashes.");
  auditCard.append(button("Exportar evidências JSON", async () => {
    const audit = await request("/api/audit/export");
    downloadJson("dgpp-evidencias-auditoria.json", audit);
    setNotice(`Auditoria exportada. Cadeia ${audit.chain_valid ? "íntegra" : "inválida"}, ${audit.verified_events} eventos verificados.`);
  }));
  auditCard.append(element("p", "muted small-copy", "Eventos armazenam ação, recurso e metadados mínimos. O conteúdo das solicitações não vai para os logs HTTP."));
  const limits = panel("Escopo da ferramenta", "Suporte a operações humanas, sem decisão automática de conformidade.");
  limits.append(element("p", "muted small-copy", "Revise cada decisão, base legal, prazo e controle com responsáveis qualificados. Este relatório não declara conformidade."));
  workspace.append(coverageCard, assuranceCard, grid(reportCard, auditCard), limits);
}

function downloadJson(filename, object) {
  const blob = new Blob([JSON.stringify(object, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = element("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

loginForm.addEventListener("submit", signIn);
document.querySelector("#logout-button").addEventListener("click", signOut);
document.querySelector("#refresh-button").addEventListener("click", refreshWorkspace);
for (const nav of document.querySelectorAll(".nav-button")) {
  nav.addEventListener("click", () => {
    state.view = nav.dataset.view;
    setNotice("");
    renderCurrentView();
  });
}

async function restoreSession() {
  await loadDemoInfo();
  if (!state.token) return;
  try {
    const result = await request("/api/dashboard");
    state.dashboard = result;
    state.identity = {
      username: "sessão local",
      role: result.role,
      organization_id: "organização atual",
    };
    setIdentity(state.identity);
    await refreshWorkspace();
  } catch {
    clearSession();
  }
}

restoreSession();
