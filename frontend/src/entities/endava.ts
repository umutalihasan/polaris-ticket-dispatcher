export const endavaFields = ['category', 'ticket_type', 'urgency'] as const;
type EndavaField = typeof endavaFields[number];

export type EndavaSuggestion = Record<EndavaField, string | null> & {
  reason: string;
  models: Record<EndavaField, string>;
};

export const endavaFieldTitles: Record<EndavaField, string> = {
  category: 'Категория (Category)',
  ticket_type: 'Тип обращения (Type)',
  urgency: 'Срочность (Urgency)'
};

const endavaLabels: Partial<Record<EndavaField, Record<string, string>>> = {
  ticket_type: {'0': 'Инцидент', '1': 'Запрос на обслуживание'},
  urgency: {'0': 'Высокая', '1': 'Средняя', '2': 'Низкая', '3': 'Не применяется'}
};

export function endavaLabel(field: string, code: string | null) {
  if (code === null || code === 'not_applicable') return 'Не применяется';
  if (field === 'category') return `Категория ${code}`;
  const title = endavaLabels[field as EndavaField]?.[code];
  return title ? `${code} · ${title}` : `Код ${code}`;
}
