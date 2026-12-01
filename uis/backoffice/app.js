const form = document.querySelector("#upload");
const fileInput = document.querySelector("#file");
const analyzeButton = document.querySelector("#analyze");
const downloadButton = document.querySelector("#download");
const results = document.querySelector("#results");
const statusMessage = document.querySelector("#status");
const errorMessage = document.querySelector("#error");
const numberFormat = new Intl.NumberFormat("en-US");
const percentFormat = new Intl.NumberFormat("en-US", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

function showList(id, rows, denominator) {
  const items = rows.map(([label, count]) => {
    const item = document.createElement("li");
    const name = document.createElement("span");
    name.textContent = label;
    const value = document.createElement("strong");
    value.textContent = numberFormat.format(count);
    if (denominator !== undefined) {
      value.textContent += ` · ${percentFormat.format(denominator ? count / denominator : 0)}`;
    }
    item.append(name, value);
    return item;
  });
  document.getElementById(id).replaceChildren(...items);
}

function showSummary(summary) {
  for (const metric of ["total", "valid", "invalid"]) {
    document.getElementById(metric).textContent = numberFormat.format(summary[metric]);
  }
  const { average, scored, scores } = summary.satisfaction;
  document.getElementById("average").textContent = average === null ? "Unavailable" : `${average.toFixed(2)} / 5`;
  document.getElementById("scored").textContent = `${numberFormat.format(scored)} closed cases scored`;
  for (const key of ["categories", "statuses", "countries"]) {
    showList(key, Object.entries(summary[key]), summary.valid);
  }
  showList("scores", Object.entries(scores).map(([score, count]) => [`Score ${score}`, count]));
  document.getElementById("issue-note").textContent = summary.invalid
    ? "An invalid record may appear under more than one reason."
    : "No invalid records found.";
  showList("invalid-reasons", summary.invalid_reasons.map(({ label, count }) => [label, count]));
  results.hidden = false;
}

async function errorDetail(response, fallback) {
  const payload = await response.json().catch(() => ({}));
  return typeof payload.detail === "string" ? payload.detail : fallback;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(form);
  analyzeButton.disabled = true;
  fileInput.disabled = true;
  downloadButton.disabled = true;
  errorMessage.textContent = "";
  statusMessage.textContent = "Uploading and analyzing the CSV…";
  form.setAttribute("aria-busy", "true");
  try {
    const response = await fetch("/api/incidents/analyze", { method: "POST", body: data });
    if (!response.ok) {
      throw new Error(await errorDetail(response, "The CSV could not be analyzed."));
    }
    showSummary(await response.json());
    statusMessage.textContent = "Analysis complete.";
  } catch (error) {
    statusMessage.textContent = "";
    errorMessage.textContent = error instanceof TypeError
      ? "Could not reach the analysis service. Try again."
      : error.message;
  } finally {
    form.removeAttribute("aria-busy");
    analyzeButton.disabled = false;
    fileInput.disabled = false;
    downloadButton.disabled = false;
  }
});

downloadButton.addEventListener("click", async () => {
  downloadButton.disabled = true;
  errorMessage.textContent = "";
  try {
    const response = await fetch("/api/incidents/results/export");
    if (!response.ok) {
      throw new Error(await errorDetail(response, "The results could not be downloaded."));
    }
    const url = URL.createObjectURL(await response.blob());
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "results.csv";
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (error) {
    statusMessage.textContent = "";
    errorMessage.textContent = error instanceof TypeError
      ? "Could not reach the export service. Try again."
      : error.message;
  } finally {
    downloadButton.disabled = false;
  }
});
