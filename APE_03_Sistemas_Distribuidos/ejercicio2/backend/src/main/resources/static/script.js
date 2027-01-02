const API = "/api/cajero";
const balanceElement = document.querySelector("#balance");
const balanceNote = document.querySelector("#balance-note");
const refreshButton = document.querySelector("#refresh-button");
const messageElement = document.querySelector("#message");
const resultsSection = document.querySelector("#results");
const runButtons = [...document.querySelectorAll(".run-button")];

const money = (amount) => new Intl.NumberFormat("es-EC", {
  style: "currency", currency: "USD", maximumFractionDigits: 0
}).format(amount);

function showMessage(text, type = "info") {
  messageElement.textContent = text;
  messageElement.className = `message ${type}`;
  messageElement.hidden = false;
}

async function readResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  const body = contentType.includes("application/json") ? await response.json() : null;
  if (!response.ok) {
    throw new Error(body?.error || `La solicitud falló (HTTP ${response.status}).`);
  }
  return body;
}

async function loadBalance({ quiet = false } = {}) {
  refreshButton.disabled = true;
  if (!quiet) balanceNote.textContent = "Actualizando…";
  try {
    const response = await fetch(`${API}/saldo`, { headers: { Accept: "application/json" } });
    const data = await readResponse(response);
    if (typeof data?.saldo !== "number") throw new Error("La respuesta del saldo no tiene el formato esperado.");
    balanceElement.textContent = money(data.saldo);
    balanceNote.textContent = "Saldo reportado por el servicio";
    return data.saldo;
  } catch (error) {
    balanceElement.textContent = "No disponible";
    balanceNote.textContent = "No se pudo consultar la cuenta";
    if (!quiet) showMessage(error.message, "error");
    throw error;
  } finally {
    refreshButton.disabled = false;
  }
}

function addMetric(container, label, value) {
  const item = document.createElement("div");
  item.className = "metric";
  const name = document.createElement("p");
  name.className = "metric-label";
  name.textContent = label;
  const amount = document.createElement("p");
  amount.className = "metric-value";
  amount.textContent = value;
  item.append(name, amount);
  container.append(item);
}

function renderResult(result) {
  const badge = document.querySelector("#result-badge");
  const isMutex = result.modo === "CON_MUTEX";
  badge.textContent = isMutex ? "CON MUTEX" : "SIN MUTEX";
  badge.className = `result-badge${isMutex ? "" : " race"}`;
  document.querySelector("#verification").textContent = result.verificacion || "La simulación terminó.";

  const metrics = document.querySelector("#metrics");
  metrics.replaceChildren();
  addMetric(metrics, "Saldo inicial", money(result.saldoInicial));
  addMetric(metrics, "Saldo final", money(result.saldoFinal));
  addMetric(metrics, "Saldo esperado", money(result.saldoEsperado));

  const operations = document.querySelector("#operations-body");
  operations.replaceChildren();
  for (const operation of result.operaciones || []) {
    const row = document.createElement("tr");
    const values = [operation.proceso, operation.tipo, money(operation.monto)];
    for (const value of values) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    const outcome = document.createElement("td");
    outcome.textContent = operation.realizada ? "Realizada" : "Rechazada";
    outcome.className = operation.realizada ? "operation-ok" : "operation-no";
    row.append(outcome);
    const balance = document.createElement("td");
    balance.textContent = money(operation.saldoDespues);
    row.append(balance);
    operations.append(row);
  }

  const events = document.querySelector("#events-list");
  events.replaceChildren();
  for (const event of result.eventos || []) {
    const item = document.createElement("li");
    const meta = document.createElement("span");
    meta.className = "event-meta";
    meta.textContent = `#${event.orden} · ${event.tiempoMs.toFixed(2)} ms · ${event.proceso}`;
    const detail = document.createElement("span");
    detail.textContent = `${event.mensaje}${event.saldo == null ? "" : ` · saldo ${money(event.saldo)}`}`;
    item.append(meta, detail);
    events.append(item);
  }
  resultsSection.hidden = false;
}

async function runSimulation(mode) {
  runButtons.forEach((button) => { button.disabled = true; });
  refreshButton.disabled = true;
  const label = mode === "con-mutex" ? "con mutex" : "sin mutex";
  showMessage(`Ejecutando simulación ${label}…`, "info");
  try {
    const response = await fetch(`${API}/simular/${mode}`, {
      method: "POST",
      headers: { Accept: "application/json" }
    });
    const result = await readResponse(response);
    renderResult(result);
    await loadBalance({ quiet: true });
    showMessage(`Simulación ${label} completada. El saldo se actualizó con la respuesta del servicio.`, "success");
    resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    runButtons.forEach((button) => { button.disabled = false; });
    refreshButton.disabled = false;
  }
}

refreshButton.addEventListener("click", () => loadBalance().catch(() => {}));
runButtons.forEach((button) => button.addEventListener("click", () => runSimulation(button.dataset.mode)));
loadBalance().catch(() => {});
