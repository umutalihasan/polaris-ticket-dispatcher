export type Profile = 'polaris-support-v1' | 'endava-native-v1';
export type Values = Record<string, string | null>;
export interface Session {
  principal_id: string; recovery_epoch: string; csrf_token: string;
  capabilities: {read_tickets: boolean; create_ticket: boolean; request_prediction: boolean; save_decision: boolean};
}
export interface Identity {
  user: {id: string; username: string; display_name: string; role: 'operator' | 'manager' | 'customer'};
  session: Session;
}
export interface CustomerTicket {
  id: string; subject: string; text: string; created_at: string;
  status: 'received' | 'routed'; routed_at: string | null;
}
export interface Intake {
  channel: 'staff' | 'customer_portal'; customer: Identity['user'] | null; received_at: string | null;
}
export interface Overview {
  profile_id: Profile; as_of: string; scope: string;
  totals: {total: number; waiting: number; decided: number; manual: number; my_decisions: number; new_today: number};
  distribution: {label: string; count: number}[];
  priorities: {label: string; count: number}[];
  daily: {day: string; count: number}[];
  recent: {id: string; subject: string; created_at: string; decision_id: string | null; operator_name: string}[];
  team: {id: string; username: string; display_name: string; role: string; active: boolean;
    last_login_at: string | null; decisions: number}[];
}
export interface Ticket {
  id: string; profile_id: Profile; subject: string; text: string; created_at: string;
}
export interface Prediction {
  id: string; created_at: string; department: string; priority: string;
  department_confidence: number | null; priority_confidence: number | null; model_version: string;
}
export interface Decision {
  id: string; prediction_id: string | null; operator_id: string; revision: string; created_at: string;
  department?: string; priority?: string; category?: string; ticket_type?: string; urgency?: string | null;
}
export interface Detail {
  ticket: Ticket; latest_prediction: Prediction | null; current_decision: Decision | null;
  decision_basis_prediction: Prediction | null; decision_version: string;
  latest_operation: { id: string; status: string } | null;
}
export interface Capability {
  profile_id: Profile; prediction_ready: boolean; bundle_id: string | null;
  tasks: { task_id: string; domain_labels: string[]; trained_labels: string[] }[];
}
export interface ApiProblem {
  code: string; detail: string; command_status?: string; effect_status: string;
  errors?: {field: string; code: string; message: string}[];
}
export const names: Record<string, string> = {
  department: 'Подразделение', priority: 'Приоритет', category: 'Category', ticket_type: 'Type', urgency: 'Urgency',
  engineering: 'Технический отдел', kb_autoresolve: 'Первая линия / база знаний', retention: 'Удержание клиентов',
  sales_success: 'Продажи и сопровождение', security_incident: 'Информационная безопасность',
  low: 'Низкий', medium: 'Средний', high: 'Высокий', critical: 'Критический'
};
