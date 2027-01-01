// Types of the backend responses, and the only place that calls the backend.

import { currentLanguage, t } from "./i18n";

export type DegreeKey = "bachelor" | "master" | "doctorate";
export type Status = "met" | "unclear" | "missing" | "eliminated";
export type ReviewStatus = "pending" | "approved" | "rejected";

export interface Catalog {
  intake_label: string;
  degrees: { key: DegreeKey; label: string; program_count: number }[];
  subject_areas: Record<string, string>;
  study_fields: Record<string, string>;
  grade_systems: { id: string; label: string; best: number; passing: number }[];
  home_universities: {
    id: string;
    name: string;
    short_name: string;
    grade_system: string;
    total_ects: number;
    departments: { name: string; study_fields: string[] }[];
  }[];
  cities: Record<string, { lat: number; lon: number }>;
  university_cities: Record<string, string>;
}

export interface Quote {
  quote: string;
  url: string;
}

export interface Evidence extends Quote {
  checked_at: string;
  more: Quote[];
}

export interface Check {
  field: string;
  label: string;
  status: Status;
  reason: string;
  value_text: string;
  review_status: ReviewStatus | "absent";
  note: string | null;
  alternative_group: string | null;
  evidence: Evidence | null;
}

export interface ProgramResult {
  program_id: string;
  university: string;
  program: string;
  is_example: boolean;
  status: Status;
  reason: string;
  deadline: { date: string; is_estimate: boolean } | null;
  area_match: boolean | null;
  checks: Check[];
}

export interface RankResponse {
  german_grade: string | null;
  programs: ProgramResult[];
}

export interface StatusChange {
  program_id: string;
  university: string;
  program: string;
  is_example: boolean;
  before: Status;
  after: Status;
  reason: string;
  checks: { label: string; before: Status; after: Status }[];
}

export interface Answer {
  found: boolean;
  answer: string | null;
  fake_model: boolean;
  removed_claims: number;
  conflicts: {
    program: string;
    label: string;
    approved: string;
    passage: number;
    sentence: string;
  }[];
  passages: {
    number: number;
    content: string;
    heading: string;
    page: number | null;
    url: string;
    university: string;
    program: string | null;
    is_example: boolean;
    fetched_at: string;
    cited: boolean;
    value_text: string | null;
  }[];
}

export interface ReviewItem {
  requirement_id: number;
  program_id: string;
  university: string;
  program: string;
  is_example: boolean;
  field: string;
  label: string;
  hint: string;
  value_text: string;
  is_absent: boolean; // the source does not state the requirement
  quote: string | null;
  url: string | null;
  more_evidence: Quote[];
  checked_at: string;
  note: string | null;
  alternatives: string[];
  review_status: ReviewStatus;
}

export interface TestDaF {
  test: "testdaf";
  reading: number;
  listening: number;
  writing: number;
  speaking: number;
}

export type Certificate =
  | TestDaF
  | { test: "dsh"; level: number }
  | { test: "cefr"; level: string }
  | { test: "ielts"; overall: number }
  | { test: "toefl_ibt_120" | "toefl_ibt_6"; total: number };

/** A grade in its own scale. The backend converts it to a German one. */
export interface Grade {
  value: number;
  best: number;
  passing: number;
}

export interface ApiProfile {
  degree_level: DegreeKey;
  german: Certificate | null;
  english: Certificate | null;
  is_eu_citizen: boolean | null;
  max_tuition: number | null; // euros per semester, null when the fee does not matter
  study_areas: string[];
  grade: Grade | null;
  total_ects?: number | null;
  subject_ects?: Record<string, number>;
  degree_completed?: boolean | null;
  current_ects?: number | null;
  has_supervisor?: boolean | null;
}

async function request<T>(path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: {
        "Accept-Language": currentLanguage(),
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error(t("Sunucuya ulaşılamıyor. Backend çalışıyor mu?"));
  }
  if (!response.ok) {
    const detail = await response.json().then(
      (data) => data.detail,
      () => null,
    );
    throw new Error(
      typeof detail === "string"
        ? detail
        : t("İstek tamamlanamadı (hata {status}). Backend çalışıyor mu?", {
            status: response.status,
          }),
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export const api = {
  catalog: () => request<Catalog>("/catalog"),
  rank: (profile: ApiProfile) => request<RankResponse>("/rank", { profile }),
  testdafGoal: (profile: ApiProfile, testdaf: TestDaF) =>
    request<{ changes: StatusChange[] }>("/rank/testdaf", { profile, testdaf }),
  ask: (question: string) => request<Answer>("/ask", { question }),
  review: () => request<ReviewItem[]>("/review"),
  decide: (id: number, review_status: ReviewStatus) =>
    request<void>(`/review/${id}`, { review_status }),
  correct: (item: ReviewItem, value: string, quote: string, separate: boolean) =>
    request<void>(`/review/${item.program_id}/${item.field}/correction`, { value, quote, separate }),
};
