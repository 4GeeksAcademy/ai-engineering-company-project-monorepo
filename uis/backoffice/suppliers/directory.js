"use strict";

const categoryLabels = {
  carrier_last_mile: "Last-mile carriers",
  carrier_international: "International carriers",
  warehouse_supplies: "Warehouse supplies",
  packaging_materials: "Packaging materials",
  reverse_logistics: "Reverse logistics",
  fleet_maintenance: "Fleet maintenance",
  it_and_wms_software: "IT and WMS software",
  cleaning_and_facilities: "Cleaning and facilities",
};
const currencies = { USA: "USD", Spain: "EUR" };

const countryFilter = document.querySelector("#country-filter");
const categoryFilter = document.querySelector("#category-filter");
const categories = document.querySelector("#create-categories");
const rows = document.querySelector("#supplier-rows");
const count = document.querySelector("#supplier-count");
const emptyState = document.querySelector("#empty-state");
const directoryError = document.querySelector("#directory-error");
const confirmation = document.querySelector("#confirmation");
const createDialog = document.querySelector("#create-dialog");
const createForm = document.querySelector("#create-form");
const createError = document.querySelector("#create-error");
const rateDialog = document.querySelector("#rate-dialog");
const rateForm = document.querySelector("#rate-form");
const rateError = document.querySelector("#rate-error");
let editingSupplier;
let pendingList;

function showMessage(element, message = "") {
  element.textContent = message;
  element.hidden = !message;
}

async function request(path, { method = "GET", payload, signal } = {}) {
  const response = await fetch(path, {
    method,
    signal,
    headers: payload ? { "Content-Type": "application/json" } : undefined,
    body: payload ? JSON.stringify(payload) : undefined,
  });
  const data = await response.json().catch(() => null);
  if (response.ok && data !== null) return data;

  const detail = data?.detail;
  const message = Array.isArray(detail)
    ? detail.map(({ loc, msg }) => {
        const field = loc.slice(1).join(" ").replaceAll("_", " ");
        return field ? field + ": " + msg : msg;
      }).join(" ")
    : detail;
  throw new Error(message || "The directory could not complete this request. Try again.");
}

function cell(text, tag = "td") {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}

function action(text, supplier, handler) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = text;
  button.setAttribute("aria-label", text + " for " + supplier.name);
  button.addEventListener("click", () => handler(supplier, button));
  return button;
}

function supplierRow(supplier) {
  const row = document.createElement("tr");
  row.dataset.supplierId = supplier.id;
  const name = cell(supplier.name, "th");
  name.scope = "row";
  const categoryCell = cell(supplier.categories.map((key) => categoryLabels[key]).join(" · "));
  categoryCell.className = "categories";
  const amount = cell(new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: supplier.currency,
    currencyDisplay: "code",
    maximumFractionDigits: 20,
  }).format(supplier.rate_per_shipment));
  amount.className = "amount";
  amount.title = "Last rate update: " + new Date(supplier.updated_at).toLocaleString();

  const suspended = supplier.status === "suspended";
  const status = cell("");
  const badge = cell(suspended ? "Suspended" : "Active", "span");
  badge.className = suspended ? "badge suspended" : "badge";
  status.append(badge);

  const actions = cell("");
  const controls = document.createElement("div");
  controls.className = "row-actions";
  const edit = action("Edit rate", supplier, openRate);
  edit.dataset.action = "rate";
  const changeStatus = action(suspended ? "Reactivate" : "Suspend", supplier, updateStatus);
  changeStatus.dataset.action = "status";
  controls.append(edit, changeStatus);
  actions.append(controls);
  row.append(name, cell(supplier.country), categoryCell, amount, status, actions);
  return row;
}

async function loadSuppliers() {
  pendingList?.abort();
  const controller = new AbortController();
  pendingList = controller;
  const params = new URLSearchParams();
  if (countryFilter.value) params.set("country", countryFilter.value);
  if (categoryFilter.value) params.set("category", categoryFilter.value);

  showMessage(directoryError);
  emptyState.hidden = true;
  count.textContent = "Loading suppliers…";
  try {
    const suppliers = await request("/suppliers?" + params, { signal: controller.signal });
    if (controller.signal.aborted) return;

    const focused = rows.contains(document.activeElement) ? document.activeElement : null;
    const supplierId = focused?.closest("tr")?.dataset.supplierId;
    const actionName = focused?.dataset.action;
    rows.replaceChildren(...suppliers.map(supplierRow));
    if (supplierId && actionName) {
      const replacement = rows.querySelector(
        '[data-supplier-id="' + supplierId + '"] [data-action="' + actionName + '"]'
      );
      (replacement || countryFilter).focus();
    }
    emptyState.hidden = suppliers.length !== 0;
    count.textContent = suppliers.length + (suppliers.length === 1 ? " supplier" : " suppliers");
  } catch (error) {
    if (controller.signal.aborted) return;
    rows.replaceChildren();
    count.textContent = "Suppliers unavailable";
    showMessage(directoryError, error.message);
  }
}

async function save(path, method, payload, successMessage) {
  const updated = await request(path, { method, payload });
  showMessage(confirmation, successMessage(updated));
  return updated;
}

function setFormBusy(form, busy) {
  form.querySelectorAll("button").forEach((button) => { button.disabled = busy; });
}

function openRate(supplier) {
  editingSupplier = supplier;
  rateForm.elements.rate_per_shipment.value = supplier.rate_per_shipment;
  rateForm.elements.rate_per_shipment.setCustomValidity("");
  document.querySelector("#rate-supplier").textContent = supplier.name + " · " + supplier.currency;
  showMessage(rateError);
  rateDialog.showModal();
}

async function updateStatus(supplier, button) {
  const status = supplier.status === "active" ? "suspended" : "active";
  button.disabled = true;
  showMessage(directoryError);
  showMessage(confirmation);
  try {
    await save("/suppliers/" + supplier.id + "/status", "PATCH", { status },
      (updated) => updated.name + (updated.status === "active" ? " reactivated." : " suspended."));
    button.disabled = false;
    button.focus();
    await loadSuppliers();
  } catch (error) {
    showMessage(directoryError, error.message);
  } finally {
    button.disabled = false;
  }
}

for (const [key, label] of Object.entries(categoryLabels)) {
  categoryFilter.add(new Option(label, key));
  const option = document.createElement("label");
  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.name = "categories";
  checkbox.value = key;
  option.append(checkbox, label);
  categories.append(option);
}

const categoryInputs = Array.from(categories.querySelectorAll("input"));
function checkCategories() {
  categoryInputs[0].setCustomValidity(
    categoryInputs.some((input) => input.checked) ? "" : "Select at least one category."
  );
}

categories.addEventListener("change", checkCategories);
createForm.elements.country.addEventListener("change", (event) => {
  createForm.elements.currency.value = currencies[event.target.value] || "";
});
createForm.elements.name.addEventListener("input", (event) => {
  const input = event.target;
  input.setCustomValidity(input.value && !input.value.trim() ? "Enter a supplier name." : "");
});
for (const form of [createForm, rateForm]) {
  form.elements.rate_per_shipment.addEventListener("input", (event) => {
    const input = event.target;
    input.setCustomValidity(input.value && input.valueAsNumber <= 0 ? "Enter a positive rate." : "");
  });
}
for (const dialog of [createDialog, rateDialog]) {
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("cancel", (event) => {
    if (dialog.querySelector("button[type='submit']").disabled) event.preventDefault();
  });
}

document.querySelector("#open-create").addEventListener("click", () => {
  createForm.reset();
  createForm.elements.name.setCustomValidity("");
  createForm.elements.rate_per_shipment.setCustomValidity("");
  checkCategories();
  showMessage(createError);
  createDialog.showModal();
});

createForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const fields = new FormData(createForm);
  const payload = Object.fromEntries(fields);
  payload.name = payload.name.trim();
  payload.categories = fields.getAll("categories");
  payload.rate_per_shipment = createForm.elements.rate_per_shipment.valueAsNumber;
  for (const optional of ["service_zone", "contact_email", "notes"]) {
    if (!payload[optional].trim()) delete payload[optional];
  }

  showMessage(createError);
  showMessage(confirmation);
  setFormBusy(createForm, true);
  try {
    await save("/suppliers", "POST", payload, (updated) => updated.name + " registered.");
    createDialog.close();
    await loadSuppliers();
  } catch (error) {
    showMessage(createError, error.message);
  } finally {
    setFormBusy(createForm, false);
  }
});

rateForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  showMessage(rateError);
  showMessage(confirmation);
  setFormBusy(rateForm, true);
  try {
    await save("/suppliers/" + editingSupplier.id + "/rate", "PATCH",
      { rate_per_shipment: rateForm.elements.rate_per_shipment.valueAsNumber },
      (updated) => "Rate updated for " + updated.name + ".");
    rateDialog.close();
    await loadSuppliers();
  } catch (error) {
    showMessage(rateError, error.message);
  } finally {
    setFormBusy(rateForm, false);
  }
});

for (const filter of [countryFilter, categoryFilter]) {
  filter.addEventListener("change", () => {
    showMessage(confirmation);
    loadSuppliers();
  });
}

loadSuppliers();
