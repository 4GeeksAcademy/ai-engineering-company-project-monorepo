// reporting.js – fetch KPI data and render table
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("kpi-form");
  const statusDiv = document.getElementById("status");
  const errorDiv = document.getElementById("error");
  const table = document.getElementById("kpi-table");
  const tbody = table.querySelector("tbody");

  const hideAll = () => {
    statusDiv.hidden = true;
    errorDiv.hidden = true;
    table.hidden = true;
    tbody.innerHTML = "";
  };

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAll();
    statusDiv.textContent = "Loading…";
    statusDiv.hidden = false;

    const weekStart = document.getElementById("week-start").value;
    const office = document.getElementById("office").value;
    const programmeId = document.getElementById("programme-id").value.trim();

    const params = new URLSearchParams();
    if (weekStart) params.append("week_start", weekStart);
    if (office) params.append("office", office);
    if (programmeId) params.append("programme_id", programmeId);

    try {
      const resp = await fetch(`/reporting/weekly-office-program-performance?${params}`);
      if (!resp.ok) {
        const err = await resp.json();
        throw new Error(err.detail || `Error ${resp.status}`);
      }
      const data = await resp.json();
      if (!data.entries || data.entries.length === 0) {
        throw new Error("No KPI data returned for the selected filters.");
      }
      // Populate table
      data.entries.forEach((e) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${e.office ?? ""}</td>
          <td>${e.programme_id ?? ""}</td>
          <td>${data.week_start ?? ""}</td>
          <td>${e.total_material_cost ?? ""}</td>
          <td>${e.kits_delivered_count ?? ""}</td>
          <td>${e.shortage_events_count ?? ""}</td>
          <td>${e.cost_variance_events_count ?? ""}</td>
          <td>${e.currency ?? ""}</td>
        `;
        tbody.appendChild(tr);
      });
      table.hidden = false;
    } catch (err) {
      errorDiv.textContent = err.message;
      errorDiv.hidden = false;
    } finally {
      statusDiv.hidden = true;
    }
  });
});
