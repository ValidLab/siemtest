const INJECTED_BUTTON_ID = "r7-companion-open-outlook";

const pageTemplates = [
  {
    subject: "[SOC] Требуется проверка инцидента {incidentId}",
    body: [
      "Здравствуйте.",
      "",
      "Просим проверить инцидент из Rapid7.",
      "",
      "ID: {incidentId}",
      "Организация: {organization}",
      "Тип: {type}",
      "Критичность: {severity}",
      "Статус: {status}",
      "",
      "Краткое описание:",
      "{summary}",
      "",
      "Просьба подтвердить, является ли активность ожидаемой, и сообщить результат проверки."
    ].join("\n")
  },
  {
    subject: "[SOC] Уточнение по событию безопасности {incidentId}",
    body: [
      "Коллеги, добрый день.",
      "",
      "В Rapid7 открыт инцидент, требующий уточнения владельцем системы.",
      "",
      "ID: {incidentId}",
      "Актив: {asset}",
      "Пользователь: {user}",
      "Критичность: {severity}",
      "",
      "Описание:",
      "{summary}",
      "",
      "Пожалуйста, проверьте со своей стороны и вернитесь с комментарием."
    ].join("\n")
  },
  {
    subject: "[SOC] План устранения по инциденту {incidentId}",
    body: [
      "Здравствуйте.",
      "",
      "По инциденту Rapid7 требуется статус обработки и план устранения.",
      "",
      "ID: {incidentId}",
      "Тип: {type}",
      "Статус: {status}",
      "Критичность: {severity}",
      "",
      "Что нужно:",
      "1. Подтвердить применимость.",
      "2. Указать ответственного.",
      "3. Сообщить ожидаемый срок устранения.",
      "",
      "Ссылка: {url}"
    ].join("\n")
  }
];

boot();

function boot() {
  if (!isSupportedMockPage()) {
    return;
  }

  injectButton();
  observePageChanges();
}

function isSupportedMockPage() {
  return document.body?.dataset.mockRapid7 === "true";
}

function injectButton() {
  const slot = document.querySelector("[data-extension-slot]");
  if (!slot || document.getElementById(INJECTED_BUTTON_ID)) {
    return;
  }

  const button = document.createElement("button");
  button.id = INJECTED_BUTTON_ID;
  button.className = "r7-companion-button";
  button.type = "button";
  button.textContent = "Открыть письмо в Outlook";
  button.addEventListener("click", openDraftFromSelectedIncident);

  const status = document.createElement("span");
  status.className = "r7-companion-status";
  status.dataset.r7CompanionStatus = "true";

  slot.append(button, status);
}

function observePageChanges() {
  const observer = new MutationObserver(() => injectButton());
  observer.observe(document.body, { childList: true, subtree: true });
}

function openDraftFromSelectedIncident() {
  const statusNode = document.querySelector("[data-r7-companion-status]");
  const incident = readSelectedIncident();

  if (!incident) {
    setStatus(statusNode, "Не выбран инцидент.");
    return;
  }

  const template = pickRandom(pageTemplates);
  const subject = render(template.subject, incident);
  const body = render(template.body, incident);

  setStatus(statusNode, "Открываю Outlook...");
  window.location.href = buildMailtoUrl({ subject, body });
}

function readSelectedIncident() {
  const row = document.querySelector("[data-incident-row].is-selected");
  if (!row) {
    return null;
  }

  return {
    incidentId: row.dataset.incidentId || "",
    organization: row.dataset.organization || "",
    type: row.dataset.type || "",
    severity: row.dataset.severity || "",
    status: row.dataset.status || "",
    asset: row.dataset.asset || "",
    user: row.dataset.user || "",
    summary: document.querySelector("[data-incident-summary]")?.textContent?.trim() || "",
    url: window.location.href
  };
}

function pickRandom(items) {
  return items[Math.floor(Math.random() * items.length)];
}

function render(template, data) {
  return template.replace(/\{(\w+)\}/g, (_, key) => data[key] ?? "");
}

function buildMailtoUrl({ subject, body }) {
  const params = new URLSearchParams({ subject, body });
  return `mailto:?${params.toString()}`;
}

function setStatus(node, text) {
  if (node) {
    node.textContent = text;
  }
}
