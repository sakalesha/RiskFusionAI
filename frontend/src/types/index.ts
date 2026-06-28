export interface Fact {
  entity: string;
  attribute: string;
  value: number | string | boolean;
}

export interface RuleTraceEntry {
  rule_id: string;
  description: string;
  severity: string;
  facts_matched?: Fact[];
}

export interface RetrievedPrecedent {
  doc_id: string;
  similarity: number;
  content?: string;
  type?: string;
}

export interface Analysis {
  risk_detected: boolean;
  risk_level: 'none' | 'low' | 'medium' | 'critical';
  confidence?: number;
  reason: string;
  rule_trace?: RuleTraceEntry[];
  retrieved_precedents?: RetrievedPrecedent[];
  recommended_action?: string;
  adjacent_warnings?: { zone: string; level: string }[];
}

export interface SensorData {
  id: string;
  type: string;
  zone: string;
  value: number;
  unit: string;
  threshold: number;
}

export interface PermitData {
  id: string;
  type: string;
  zone: string;
  status: string;
  workers: number;
}

export interface OrchestratorAction {
  id: string;
  timestamp: number;
  type: string;
  description?: string;
  message?: string;
  status: string;
}

export interface DashboardPayload {
  state: {
    is_paused?: boolean;
    sensors: SensorData[];
    active_permits: PermitData[];
  };
  analysis: Analysis;
  recent_actions: OrchestratorAction[];
  timing_ms?: any;
}
