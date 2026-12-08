// Конфигурация портала проверки сертификатов Digital College
window.CERT_CONFIG = {
  // 1. Вставьте сюда CSV-ссылку опубликованной Google Таблицы:
  // Google Таблица -> Файл -> Поделиться -> Опубликовать в интернете -> Выбрать лист -> Формат CSV -> Опубликовать.
  // Пока поле пустое, портал использует локальный файл ./registry.json
  googleSheetCsvUrl: "",

  // 2. Тема оформления цифрового сертификата: "royal-navy" | "cobalt" | "aurora"
  theme: "royal-navy",

  // 3. Общие данные курса (используются для всех сертификатов этого потока)
  course: {
    title: "QA-тестирование программного обеспечения",
    organization: "Digital College",
    hours: "52",
    hoursLabel: "академических часа",
    practice: "26",
    practiceLabel: "практических занятий",
    period: "Окт — Ноя",
    periodLabel: "2026, очное обучение",
    projectStatus: "Защищён",
    projectLabel: "итоговый QA-проект",
    skills: [
      "Тест-дизайн, чек-листы и кейсы",
      "Баг-репорты, Trello и ретест",
      "DevTools, HTTP и API (Bruno)",
      "Автотесты Playwright",
      "UI/UX, регресс и QA-отчёт"
    ],
    mentorName: "Ж. М. Маратов",
    mentorRole: "Ментор курса",
    directorName: "Талгат Сабитович",
    directorRole: "Заместитель директора по учебно-производственной работе ТОО «Диджитал Колледж»",
    defaultIssueDate: "10 декабря 2026",
    portalLabelPrefix: "qa-portal · cert ·"
  }
};
