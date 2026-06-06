const state = {
    logs: [],
    result: null,
    raw: {},
};

const els = {
    apiBase: document.getElementById("apiBase"),
    checkHealthBtn: document.getElementById("checkHealthBtn"),
    healthStatus: document.getElementById("healthStatus"),

    scenarioSelect: document.getElementById("scenarioSelect"),
    useLlm: document.getElementById("useLlm"),
    loadScenarioBtn: document.getElementById("loadScenarioBtn"),
    analyzeScenarioBtn: document.getElementById("analyzeScenarioBtn"),

    repoPath: document.getElementById("repoPath"),
    analyzeCustomBtn: document.getElementById("analyzeCustomBtn"),

    clearBtn: document.getElementById("clearBtn"),
    copyRawBtn: document.getElementById("copyRawBtn"),

    metricSeverity: document.getElementById("metricSeverity"),
    metricConfidence: document.getElementById("metricConfidence"),
    metricClasses: document.getElementById("metricClasses"),
    metricLogs: document.getElementById("metricLogs"),

    logsCount: document.getElementById("logsCount"),
    logsContainer: document.getElementById("logsContainer"),

    summaryContainer: document.getElementById("summaryContainer"),
    causesContainer: document.getElementById("causesContainer"),
    actionsContainer: document.getElementById("actionsContainer"),
    repoContainer: document.getElementById("repoContainer"),

    customLogsInput: document.getElementById("customLogsInput"),
    rawJson: document.getElementById("rawJson"),
    toast: document.getElementById("toast"),
};

function getApiBase() {
    return els.apiBase.value.trim().replace(/\/$/, "");
}

function showToast(message, type = "info") {
    els.toast.textContent = message;
    els.toast.className = "toast";

    if (type === "error") {
        els.toast.style.background = "#991b1b";
    } else if (type === "success") {
        els.toast.style.background = "#166534";
    } else {
        els.toast.style.background = "#0f172a";
    }

    setTimeout(() => {
        els.toast.className = "toast hidden";
    }, 3500);
}

function escapeHtml(value) {
    if (value === null || value === undefined) return "";

    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

async function fetchJson(url, options = {}) {
    const response = await fetch(url, {
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {}),
        },
        ...options,
    });

    const text = await response.text();

    let data;

    try {
        data = text ? JSON.parse(text) : {};
    } catch {
        data = { rawText: text };
    }

    if (!response.ok) {
        throw new Error(data.detail || data.message || `Request failed: ${response.status}`);
    }

    return data;
}

function setLoading(button, isLoading, textWhenLoading = "Loading...") {
    if (!button) return;

    if (isLoading) {
        button.dataset.originalText = button.textContent;
        button.textContent = textWhenLoading;
        button.disabled = true;
    } else {
        button.textContent = button.dataset.originalText || button.textContent;
        button.disabled = false;
    }
}

async function checkHealth() {
    setLoading(els.checkHealthBtn, true, "Checking...");

    try {
        const data = await fetchJson(`${getApiBase()}/`);
        els.healthStatus.textContent = data.message || "Backend reachable";
        els.healthStatus.className = "status ok";
        showToast("Backend is reachable.", "success");
    } catch (error) {
        els.healthStatus.textContent = error.message;
        els.healthStatus.className = "status error";
        showToast(`Backend check failed: ${error.message}`, "error");
    } finally {
        setLoading(els.checkHealthBtn, false);
    }
}

async function loadScenarios() {
    try {
        const data = await fetchJson(`${getApiBase()}/runtime-cases`);
        const scenarios = data.runtime_cases || [];

        els.scenarioSelect.innerHTML = "";

        if (!scenarios.length) {
            els.scenarioSelect.innerHTML = `<option value="">No scenarios found</option>`;
            return;
        }

        for (const scenario of scenarios) {
            const option = document.createElement("option");
            option.value = scenario;
            option.textContent = scenario;
            els.scenarioSelect.appendChild(option);
        }
    } catch (error) {
        els.scenarioSelect.innerHTML = `<option value="">Failed to load scenarios</option>`;
        showToast(`Could not load scenarios: ${error.message}`, "error");
    }
}

async function loadScenarioLogs() {
    const scenario = els.scenarioSelect.value;

    if (!scenario) {
        showToast("Please select a runtime case first.", "error");
        return;
    }

    setLoading(els.loadScenarioBtn, true, "Running sample code...");

    try {
        const data = await fetchJson(`${getApiBase()}/run-sample/${encodeURIComponent(scenario)}`, {
            method: "POST",
        });

        state.logs = data.logs || [];
        state.raw = data;

        renderLogs();
        renderRawJson();

        showToast(`Ran sample code and captured ${state.logs.length} log(s) for '${scenario}'.`, "success");
    } catch (error) {
        showToast(`Failed to run sample code: ${error.message}`, "error");
    } finally {
        setLoading(els.loadScenarioBtn, false);
    }
}

async function analyzeScenario() {
    const scenario = els.scenarioSelect.value;

    if (!scenario) {
        showToast("Please select a runtime case first.", "error");
        return;
    }

    setLoading(els.analyzeScenarioBtn, true, "Running and analyzing...");

    try {
        const useLlm = els.useLlm.checked;
        const url = `${getApiBase()}/analyze/runtime/${encodeURIComponent(scenario)}?use_llm=${useLlm}`;

        const data = await fetchJson(url, {
            method: "POST",
        });

        state.logs = data.logs || [];
        state.result = data.analysis || data;
        state.raw = data;

        renderAll();

        showToast(`Runtime analysis complete for '${scenario}'.`, "success");
    } catch (error) {
        showToast(`Analysis failed: ${error.message}`, "error");
    } finally {
        setLoading(els.analyzeScenarioBtn, false);
    }
}

function parseCustomLogsInput() {
    const value = els.customLogsInput.value.trim();

    if (!value) {
        throw new Error("Custom logs input is empty.");
    }

    // First try JSON.
    try {
        const parsed = JSON.parse(value);

        if (Array.isArray(parsed)) {
            return parsed.map((item) => ({
                timestamp: item.timestamp || null,
                service: item.service || "custom-service",
                level: item.level || "ERROR",
                message: item.message || String(item),
            }));
        }

        if (parsed.logs && Array.isArray(parsed.logs)) {
            return parsed.logs.map((item) => ({
                timestamp: item.timestamp || null,
                service: item.service || "custom-service",
                level: item.level || "ERROR",
                message: item.message || String(item),
            }));
        }

        throw new Error("JSON must be an array of logs or an object with a logs array.");
    } catch (jsonError) {
        // If JSON parsing failed, treat as newline-separated logs.
        const lines = value
            .split("\n")
            .map((line) => line.trim())
            .filter(Boolean);

        if (!lines.length) {
            throw new Error("No valid log lines found.");
        }

        return lines.map((line, index) => ({
            timestamp: new Date().toISOString(),
            service: "custom-service",
            level: inferLevel(line),
            message: line,
            index,
        }));
    }
}

function inferLevel(message) {
    const lower = message.toLowerCase();

    if (lower.includes("fatal") || lower.includes("critical")) return "CRITICAL";
    if (lower.includes("error") || lower.includes("exception") || lower.includes("failed")) return "ERROR";
    if (lower.includes("warn")) return "WARNING";
    if (lower.includes("debug")) return "DEBUG";
    if (lower.includes("trace")) return "TRACE";

    return "INFO";
}

async function analyzeCustomLogs() {
    setLoading(els.analyzeCustomBtn, true, "Analyzing...");

    try {
        const logs = parseCustomLogsInput();

        const body = {
            logs,
            repo_path: els.repoPath.value.trim() || "./sample_target_repo",
            use_llm: els.useLlm.checked,
        };

        const data = await fetchJson(`${getApiBase()}/analyze`, {
            method: "POST",
            body: JSON.stringify(body),
        });

        state.logs = logs;
        state.result = data;
        state.raw = data;

        renderAll();

        showToast("Custom logs analyzed successfully.", "success");
    } catch (error) {
        showToast(`Custom analysis failed: ${error.message}`, "error");
    } finally {
        setLoading(els.analyzeCustomBtn, false);
    }
}

function renderAll() {
    renderMetrics();
    renderLogs();
    renderSummary();
    renderRootCauses();
    renderActions();
    renderRepoContext();
    renderRawJson();
}

function renderMetrics() {
    const result = state.result || {};
    const classes = result.incident_classes || [];

    els.metricSeverity.textContent = result.overall_severity || "—";

    if (typeof result.confidence === "number") {
        els.metricConfidence.textContent = `${Math.round(result.confidence * 100)}%`;
    } else {
        els.metricConfidence.textContent = "—";
    }

    els.metricClasses.textContent = classes.length ? classes.length : "—";
    els.metricLogs.textContent = state.logs.length || result.features?.raw_log_count || "—";
}

function renderLogs() {
    const logs = state.logs || [];

    els.logsCount.textContent = `${logs.length} log${logs.length === 1 ? "" : "s"}`;

    if (!logs.length) {
        els.logsContainer.className = "logs-container empty";
        els.logsContainer.textContent = "No logs loaded yet.";
        renderMetrics();
        return;
    }

    els.logsContainer.className = "logs-container";

    const rows = logs
        .map((log, index) => {
            const level = escapeHtml(log.level || "UNKNOWN");

            return `
        <tr>
          <td>${index + 1}</td>
          <td>${escapeHtml(log.timestamp || "—")}</td>
          <td>${escapeHtml(log.service || "UNKNOWN")}</td>
          <td><span class="level ${level}">${level}</span></td>
          <td class="log-message">${escapeHtml(log.message || "")}</td>
        </tr>
      `;
        })
        .join("");

    els.logsContainer.innerHTML = `
    <table class="logs-table">
      <thead>
        <tr>
          <th>#</th>
          <th>Timestamp</th>
          <th>Service</th>
          <th>Level</th>
          <th>Message</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;

    renderMetrics();
}

function renderSummary() {
    const result = state.result;

    if (!result) {
        els.summaryContainer.innerHTML = `<div class="empty-state">No analysis result yet.</div>`;
        return;
    }

    const classes = result.incident_classes || [];
    const facts = result.confirmed_facts || [];
    const failurePoints = result.primary_failure_points || [];
    const impactedServices = result.impacted_services || [];

    const classHtml = classes.length
        ? classes
            .map(
                (item) => `
            <div class="card">
              <h4>${escapeHtml(item.category || "Unknown Class")}</h4>
              <div class="card-meta">
                <span class="tag primary">Score: ${escapeHtml(item.score ?? "—")}</span>
                <span class="tag success">Confidence: ${formatConfidence(item.confidence)}</span>
              </div>
              <p>${escapeHtml(item.description || "")}</p>
              ${renderList(item.evidence || [], "Evidence")}
            </div>
          `
            )
            .join("")
        : `<div class="empty-state">No incident classes returned.</div>`;

    const factsHtml = facts.length
        ? `
      <div class="card">
        <h4>Confirmed Facts</h4>
        ${renderList(facts)}
      </div>
    `
        : "";

    const failureHtml = failurePoints.length
        ? `
      <div class="card">
        <h4>Primary Failure Points</h4>
        ${failurePoints
            .map(
                (point) => `
              <div class="card-meta">
                <span class="tag danger">${escapeHtml(point.file || "unknown file")}</span>
                <span class="tag warning">Line ${escapeHtml(point.line || "—")}</span>
                <span class="tag">${escapeHtml(point.function || "unknown function")}</span>
              </div>
              <p>${escapeHtml(point.evidence || "")}</p>
            `
            )
            .join("<hr />")}
      </div>
    `
        : "";

    const servicesHtml = impactedServices.length
        ? `
      <div class="card">
        <h4>Impacted Services</h4>
        ${impactedServices
            .map(
                (svc) => `
              <div class="card-meta">
                <span class="tag primary">${escapeHtml(svc.service || "UNKNOWN")}</span>
              </div>
              <p>${escapeHtml(svc.impact || "")}</p>
              <small>${escapeHtml(svc.evidence || "")}</small>
            `
            )
            .join("<hr />")}
      </div>
    `
        : "";

    els.summaryContainer.innerHTML = `
    <div class="card">
      <h4>Summary</h4>
      <div class="card-meta">
        <span class="tag danger">Severity: ${escapeHtml(result.overall_severity || "UNKNOWN")}</span>
        <span class="tag success">Confidence: ${formatConfidence(result.confidence)}</span>
        <span class="tag warning">Human Review: ${result.needs_human_review ? "Yes" : "No"}</span>
      </div>
      <p>${escapeHtml(result.incident_summary || "No summary returned.")}</p>
    </div>

    ${factsHtml}
    ${failureHtml}
    ${servicesHtml}

    <h4>Incident Classes</h4>
    ${classHtml}
  `;
}

function renderRootCauses() {
    const causes = state.result?.suspected_root_causes || [];

    if (!causes.length) {
        els.causesContainer.innerHTML = `<div class="empty-state">No root causes returned.</div>`;
        return;
    }

    els.causesContainer.innerHTML = causes
        .map(
            (cause) => `
        <div class="card">
          <h4>${escapeHtml(cause.cause || "Suspected Root Cause")}</h4>
          <div class="card-meta">
            <span class="tag primary">${escapeHtml(cause.category || "UNKNOWN")}</span>
            <span class="tag success">Confidence: ${formatConfidence(cause.confidence)}</span>
          </div>
          <p><strong>Reasoning:</strong> ${escapeHtml(cause.reasoning || "")}</p>
          ${renderList(cause.evidence || [], "Evidence")}
        </div>
      `
        )
        .join("");
}

function renderActions() {
    const actions = state.result?.recommended_actions || [];

    if (!actions.length) {
        els.actionsContainer.innerHTML = `<div class="empty-state">No recommended actions returned.</div>`;
        return;
    }

    els.actionsContainer.innerHTML = actions
        .map(
            (action) => `
        <div class="card">
          <h4>${escapeHtml(action.action || "Recommended Action")}</h4>
          <div class="card-meta">
            <span class="tag danger">${escapeHtml(action.priority || "P?")}</span>
            <span class="tag primary">${escapeHtml(action.category || "GENERAL")}</span>
            <span class="tag success">Confidence: ${formatConfidence(action.classification_confidence)}</span>
          </div>
          <p><strong>Why:</strong> ${escapeHtml(action.why || "")}</p>
          ${action.commands_or_code
                    ? `<pre class="snippet">${escapeHtml(action.commands_or_code)}</pre>`
                    : ""
                }
        </div>
      `
        )
        .join("");
}

function renderRepoContext() {
    const contexts = state.result?.repo_context_used || [];

    if (!contexts.length) {
        els.repoContainer.innerHTML = `<div class="empty-state">No repository context returned.</div>`;
        return;
    }

    els.repoContainer.innerHTML = contexts
        .map((item) => {
            const context = item.context || {};
            const frame = item.frame || {};
            const title = context.relative_file || context.file || item.file || "Repo Context";
            const line = context.requested_line || frame.line || item.line || "—";

            return `
        <div class="card">
          <h4>${escapeHtml(title)}</h4>
          <div class="card-meta">
            <span class="tag primary">${escapeHtml(item.type || "context")}</span>
            <span class="tag warning">Line ${escapeHtml(line)}</span>
            ${item.term
                    ? `<span class="tag success">Term: ${escapeHtml(item.term)}</span>`
                    : ""
                }
          </div>
          ${context.snippet
                    ? `<pre class="snippet">${escapeHtml(context.snippet)}</pre>`
                    : `<p>No snippet returned.</p>`
                }
        </div>
      `;
        })
        .join("");
}

function renderRawJson() {
    els.rawJson.textContent = JSON.stringify(state.raw || state.result || {}, null, 2);
}

function renderList(items, title = null) {
    if (!Array.isArray(items) || !items.length) return "";

    return `
    ${title ? `<p><strong>${escapeHtml(title)}:</strong></p>` : ""}
    <ul>
      ${items.map((item) => `<li>${escapeHtml(formatUnknown(item))}</li>`).join("")}
    </ul>
  `;
}

function formatUnknown(value) {
    if (value === null || value === undefined) return "";

    if (typeof value === "string") return value;

    try {
        return JSON.stringify(value);
    } catch {
        return String(value);
    }
}

function formatConfidence(value) {
    if (typeof value !== "number") return "—";
    return `${Math.round(value * 100)}%`;
}

function clearDashboard() {
    state.logs = [];
    state.result = null;
    state.raw = {};

    els.customLogsInput.value = "";

    renderAll();
    showToast("Dashboard cleared.", "success");
}

async function copyRawJson() {
    const text = JSON.stringify(state.raw || state.result || {}, null, 2);

    try {
        await navigator.clipboard.writeText(text);
        showToast("Raw JSON copied to clipboard.", "success");
    } catch {
        showToast("Could not copy to clipboard.", "error");
    }
}

function setupTabs() {
    const tabs = document.querySelectorAll(".tab");
    const contents = document.querySelectorAll(".tab-content");

    tabs.forEach((tab) => {
        tab.addEventListener("click", () => {
            const targetId = tab.dataset.tab;

            tabs.forEach((item) => item.classList.remove("active"));
            contents.forEach((item) => item.classList.remove("active"));

            tab.classList.add("active");
            document.getElementById(targetId).classList.add("active");
        });
    });
}

function setupEventListeners() {
    els.checkHealthBtn.addEventListener("click", checkHealth);
    els.loadScenarioBtn.addEventListener("click", loadScenarioLogs);
    els.analyzeScenarioBtn.addEventListener("click", analyzeScenario);
    els.analyzeCustomBtn.addEventListener("click", analyzeCustomLogs);
    els.clearBtn.addEventListener("click", clearDashboard);
    els.copyRawBtn.addEventListener("click", copyRawJson);

    els.apiBase.addEventListener("change", async () => {
        await loadScenarios();
    });
}

async function init() {
    setupTabs();
    setupEventListeners();
    renderAll();

    await checkHealth();
    await loadScenarios();
}

init();