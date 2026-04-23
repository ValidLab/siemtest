const templates = [
  {
    subject: "[SOC] Требуется проверка инцидента Rapid7",
    body: [
      "Здравствуйте.",
      "",
      "Просим проверить инцидент Rapid7.",
      "",
      "Инцидент: INC-{randomId}",
      "Критичность: High",
      "Описание: обнаружена активность, требующая подтверждения владельцем системы.",
      "",
      "Просьба подтвердить легитимность активности и сообщить результат проверки."
    ].join("\n")
  },
  {
    subject: "[SOC] Запрос информации по событию безопасности",
    body: [
      "Коллеги, добрый день.",
      "",
      "В Rapid7 зарегистрировано событие безопасности.",
      "",
      "Инцидент: INC-{randomId}",
      "Кратко: требуется уточнить, является ли активность ожидаемой.",
      "",
      "Пожалуйста, проверьте со своей стороны и вернитесь с комментарием."
    ].join("\n")
  },
  {
    subject: "[SOC] Уточнение по уязвимости",
    body: [
      "Здравствуйте.",
      "",
      "По данным Rapid7 требуется уточнение по обнаруженной уязвимости.",
      "",
      "Инцидент: INC-{randomId}",
      "Приоритет: Medium",
      "Действие: подтвердить применимость и план устранения.",
      "",
      "Просьба прислать статус и ожидаемый срок исправления."
    ].join("\n")
  }
];

const button = document.getElementById("open-draft");
const status = document.getElementById("status");

button.addEventListener("click", () => {
  const template = pickRandom(templates);
  const randomId = Math.floor(100000 + Math.random() * 900000).toString();
  const subject = template.subject;
  const body = template.body.replaceAll("{randomId}", randomId);
  const mailtoUrl = buildMailtoUrl({ subject, body });

  status.textContent = "Открываю почтовый клиент...";
  chrome.tabs.create({ url: mailtoUrl });
});

function pickRandom(items) {
  return items[Math.floor(Math.random() * items.length)];
}

function buildMailtoUrl({ subject, body }) {
  const params = new URLSearchParams({
    subject,
    body
  });

  return `mailto:?${params.toString()}`;
}
