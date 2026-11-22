import type { ResultEngineId } from "./types";

export type ComparisonScore = {
  value: number;
  unit: string;
  sd: number | null;
  completed: number;
  planned: number;
  fingerprint: string;
  rank: number;
  top_member: boolean;
};
export type ComparisonRow = {
  key: string;
  chain: string;
  number: number;
  icode: string;
  wt: string;
  scores: Partial<Record<ResultEngineId, ComparisonScore>>;
  mean_rank: number | null;
  rank_spread: number;
  sign_conflict: boolean;
};
export type ComparisonPair = {
  left: ResultEngineId;
  right: ResultEngineId;
  n: number;
  spearman: number | null;
  reason: string | null;
  jaccard: number | null;
  left_top_count: number;
  right_top_count: number;
  common_top_keys: string[];
};
export type Sensitivity = {
  unit: string;
  points: { threshold: number; count: number }[];
  saved_threshold: {
    value: number | null;
    unit: string;
    fingerprint?: string;
    evidence: string;
  } | null;
  saved_applicable: boolean;
  saved_count: number | null;
};
export type AnalyticsReport = {
  analysis_id: string;
  engines: ResultEngineId[];
  available: {
    id: ResultEngineId;
    name: string;
    unit: string;
    has_results: boolean;
    complete_count: number;
    source: string;
    imported: boolean;
    sources: { id: string; name: string | null; unit: string }[];
    fingerprint: string | null;
  }[];
  total_count: number;
  common_count: number;
  excluded_count: number;
  exclusions: Partial<Record<ResultEngineId, Record<string, number>>>;
  top_k: number;
  requested_top_k: number;
  provisional: boolean;
  ranking_reason: string | null;
  rows: ComparisonRow[];
  pairs: ComparisonPair[];
  sensitivity: Partial<Record<ResultEngineId, Sensitivity>>;
};
export const comparisonLabel = (row: ComparisonRow) =>
  `${row.chain.trim() || "∅"}:${row.wt}${row.number}${row.icode}`;
