const rows = document.querySelectorAll("[data-incident-row]");

for (const row of rows) {
  row.addEventListener("click", () => selectIncident(row));
}

function selectIncident(row) {
  for (const item of rows) {
    item.classList.remove("is-selected");
  }

  row.classList.add("is-selected");

  setText("[data-detail-id]", row.dataset.incidentId);
  setText("[data-detail-organization]", row.dataset.organization);
  setText("[data-detail-asset]", row.dataset.asset);
  setText("[data-detail-user]", row.dataset.user);
  setText("[data-incident-summary]", row.dataset.summary);
}

function setText(selector, text) {
  const node = document.querySelector(selector);
  if (node) {
    node.textContent = text || "";
  }
}
