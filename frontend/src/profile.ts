// The profile form. It is kept in this browser only. toApiProfile() picks the
// fields the rules need; names, universities and the research topic stay here.

import { useEffect, useState } from "react";
import type { ApiProfile, Catalog, Certificate, DegreeKey, TestDaF } from "./api";

export const SECTIONS = ["reading", "listening", "writing", "speaking"] as const;
export type Scores = Record<(typeof SECTIONS)[number], string>;

export const SECTION_LABELS: Scores = {
  reading: "Okuma",
  listening: "Dinleme",
  writing: "Yazma",
  speaking: "Konuşma",
};

interface GradeForm {
  value: string;
  system: string;
  best: string;
  passing: string;
}

export interface ProfileForm {
  degree: DegreeKey;
  // Kept per degree, so a school grade is never read as a bachelor grade.
  grades: Record<DegreeKey, GradeForm>;
  homeUniversity: string; // id from the catalog, or "" for any other university
  universityName: string;
  department: string;
  studyField: string;
  masterField: string;
  totalEcts: string;
  degreeCompleted: "" | "yes" | "no";
  currentEcts: string;
  subjectEcts: Record<string, string>;
  germanTest: "" | "testdaf" | "dsh" | "cefr";
  testdaf: Scores;
  dshLevel: string;
  germanLevel: string;
  englishTest: "" | "toefl_ibt_120" | "toefl_ibt_6" | "ielts" | "cefr";
  englishScore: string;
  englishLevel: string;
  euCitizen: "" | "yes" | "no";
  onlyFree: boolean;
  schoolCountry: string;
  diplomaType: string;
  entranceExam: string;
  researchTopic: string;
  hasSupervisor: "" | "yes" | "no";
}

const emptyGrade: GradeForm = { value: "", system: "tr_4", best: "4", passing: "2" };

export const emptyScores: Scores = { reading: "", listening: "", writing: "", speaking: "" };

export const emptyProfile: ProfileForm = {
  degree: "master",
  grades: {
    bachelor: { value: "", system: "tr_100", best: "100", passing: "50" },
    master: emptyGrade,
    doctorate: emptyGrade,
  },
  homeUniversity: "",
  universityName: "",
  department: "",
  studyField: "",
  masterField: "",
  totalEcts: "",
  degreeCompleted: "",
  currentEcts: "",
  subjectEcts: {},
  germanTest: "",
  testdaf: emptyScores,
  dshLevel: "2",
  germanLevel: "B2",
  englishTest: "",
  englishScore: "",
  englishLevel: "B2",
  euCitizen: "",
  onlyFree: false,
  schoolCountry: "",
  diplomaType: "",
  entranceExam: "",
  researchTopic: "",
  hasSupervisor: "",
};

const STORAGE_KEY = "uniweg.profile";

export function loadProfile(): ProfileForm {
  try {
    const stored = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "{}");
    return {
      ...emptyProfile,
      ...stored,
      grades: { ...emptyProfile.grades, ...stored.grades },
      testdaf: { ...emptyScores, ...stored.testdaf },
    };
  } catch {
    return emptyProfile;
  }
}

export function useProfile() {
  const [profile, setProfile] = useState(loadProfile);
  useEffect(() => localStorage.setItem(STORAGE_KEY, JSON.stringify(profile)), [profile]);
  return [profile, setProfile] as const;
}

/** Accepts "3,05" and "3.05". Returns null for empty or invalid text. */
export function parseNumber(text: string): number | null {
  const clean = text.trim().replace(",", ".");
  return /^\d+(\.\d+)?$/.test(clean) ? Number(clean) : null;
}

export function formatNumber(value: number): string {
  return String(value).replace(".", ",");
}

export function applyGradeSystem(grade: GradeForm, id: string, catalog: Catalog): GradeForm {
  const system = catalog.grade_systems.find((s) => s.id === id);
  if (!system) return { ...grade, system: id };
  return {
    ...grade,
    system: id,
    best: formatNumber(system.best),
    passing: formatNumber(system.passing),
  };
}

/** Fills in what is known about the chosen university. Everything stays editable. */
export function chooseHomeUniversity(
  profile: ProfileForm,
  id: string,
  catalog: Catalog,
): ProfileForm {
  const home = catalog.home_universities.find((u) => u.id === id);
  if (!home) return { ...profile, homeUniversity: "", department: "" };
  return {
    ...profile,
    homeUniversity: id,
    universityName: "",
    department: "",
    totalEcts: String(home.total_ects),
    grades: {
      ...profile.grades,
      master: applyGradeSystem(profile.grades.master, home.grade_system, catalog),
    },
  };
}

/** Bavarian formula, for display only. The backend computes its own for the ranking. */
export function estimateGermanGrade(
  grade: Pick<GradeForm, "value" | "best" | "passing">,
): number | null {
  const [value, best, passing] = [grade.value, grade.best, grade.passing].map(parseNumber);
  if (value === null || best === null || passing === null || best === passing) return null;
  if (value < Math.min(best, passing) || value > Math.max(best, passing)) return null;
  const german = 1 + (3 * (best - value)) / (best - passing);
  return Math.round((german + 1e-9) * 100) / 100;
}

/** The other way round: which grade of this scale matches a German one. For display only. */
export function fromGermanGrade(german: number, scale: { best: number; passing: number }): number {
  const value = scale.best - ((german - 1) * (scale.best - scale.passing)) / 3;
  return Math.round((value + 1e-9) * 100) / 100;
}

export function toTestDaF(scores: Scores): TestDaF | null {
  if (SECTIONS.some((section) => scores[section] === "")) return null;
  return {
    test: "testdaf",
    reading: Number(scores.reading),
    listening: Number(scores.listening),
    writing: Number(scores.writing),
    speaking: Number(scores.speaking),
  };
}

const yesNo = { "": null, yes: true, no: false };

/**
 * The request for the ranking, plus the entries that could not be read. Those are
 * listed for the user, because leaving them out silently would look like "no data".
 */
export function toApiProfile(
  form: ProfileForm,
  catalog: Catalog,
): { profile: ApiProfile; problems: string[] } {
  const problems: string[] = [];

  function read(text: string, label: string, min: number, max: number, step = 1): number | null {
    if (text.trim() === "") return null;
    const value = parseNumber(text);
    if (value === null || value < min || value > max || (value / step) % 1 !== 0) {
      problems.push(label);
      return null;
    }
    return value;
  }

  function german(): Certificate | null {
    switch (form.germanTest) {
      case "testdaf": {
        const scores = toTestDaF(form.testdaf);
        if (!scores) problems.push("Almanca: TestDaF'ın dört bölümünü de gir");
        return scores;
      }
      case "dsh":
        return { test: "dsh", level: Number(form.dshLevel) };
      case "cefr":
        return { test: "cefr", level: form.germanLevel };
      default:
        return null;
    }
  }

  function english(): Certificate | null {
    const test = form.englishTest;
    if (test === "") return null;
    if (test === "cefr") return { test, level: form.englishLevel };
    if (form.englishScore.trim() === "") {
      problems.push("İngilizce puanı");
      return null;
    }
    if (test === "ielts") {
      const overall = read(form.englishScore, "İngilizce puanı", 0, 9, 0.5);
      return overall === null ? null : { test, overall };
    }
    const total =
      test === "toefl_ibt_120"
        ? read(form.englishScore, "İngilizce puanı", 0, 120)
        : read(form.englishScore, "İngilizce puanı", 1, 6, 0.5);
    return total === null ? null : { test, total };
  }

  const gradeForm = form.grades[form.degree];
  let grade: ApiProfile["grade"] = null;
  if (gradeForm.value.trim() !== "") {
    if (estimateGermanGrade(gradeForm) === null) problems.push("Not ortalaması veya not sistemi");
    else
      grade = {
        value: parseNumber(gradeForm.value)!,
        best: parseNumber(gradeForm.best)!,
        passing: parseNumber(gradeForm.passing)!,
      };
  }

  const department = catalog.home_universities
    .find((u) => u.id === form.homeUniversity)
    ?.departments.find((d) => d.name === form.department);
  const ownField = department?.study_fields ?? (form.studyField ? [form.studyField] : []);

  const profile: ApiProfile = {
    degree_level: form.degree,
    german: german(),
    english: english(),
    is_eu_citizen: yesNo[form.euCitizen],
    only_free: form.onlyFree,
    study_areas: [],
    grade,
  };

  if (form.degree === "master") {
    profile.study_areas = ownField;
    profile.total_ects = read(form.totalEcts, "Toplam AKTS", 0, 600);
    profile.degree_completed = yesNo[form.degreeCompleted];
    profile.current_ects = read(form.currentEcts, "Şu anki AKTS", 0, 600);
    profile.subject_ects = {};
    for (const [area, text] of Object.entries(form.subjectEcts)) {
      const value = read(text, `${catalog.subject_areas[area] ?? area} AKTS`, 0, 600);
      if (value !== null) profile.subject_ects[area] = value;
    }
  }
  if (form.degree === "doctorate") {
    profile.study_areas = form.masterField ? [form.masterField] : ownField;
    profile.has_supervisor = yesNo[form.hasSupervisor];
  }
  return { profile, problems };
}
