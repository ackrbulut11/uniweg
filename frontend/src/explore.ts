// The sliders of the sieve. A slider only builds another profile to ask about;
// whether a program fits is always decided by the backend.

import type { ApiProfile, Certificate, Grade } from "./api";
import { t } from "./i18n";
import { estimateGermanGrade, formatNumber, SECTIONS, type ProfileForm } from "./profile";

export type SliderKey = "grade" | "german" | "english" | "max_tuition";

export type Test = Certificate["test"];

/** Chosen positions. A slider that was not moved is absent, so the profile value counts. */
export type Trial = Partial<Record<SliderKey, number>> & {
  typedGrade?: Grade; // more exact than the position, and in the scale it was typed in
  germanTest?: Test;
  englishTest?: Test;
};

interface Option {
  label: string;
  apply: (profile: ApiProfile) => ApiProfile;
}

export interface Slider {
  key: SliderKey;
  name: string;
  field: string; // the requirement this value is compared with
  options: Option[]; // from worst to best
  own: number | null; // position of the profile, null when the profile has no value
  ownLabel: string;
  step: number; // how far "one step better" goes
  test?: Test; // languages: the exam the steps belong to
}

const range = (from: number, to: number, step: number) =>
  Array.from({ length: Math.round((to - from) / step) + 1 }, (_, i) => from + i * step);

/** The last option that is not better than the own value. */
const below = (values: number[], own: number) =>
  Math.max(0, values.findLastIndex((value) => value <= own + 1e-9));

const allSections = (score: number): Certificate => ({
  test: "testdaf",
  reading: score,
  listening: score,
  writing: score,
  speaking: score,
});

// Certificates of different tests are never converted into each other, so a slider
// offers steps of one test only.
const CEFR = ["A1", "A2", "B1", "B2", "C1", "C2"];
type Step = [label: string, value: number, certificate: Certificate];
function stepsOf(test: Test): Step[] {
  switch (test) {
    case "testdaf":
      return [3, 4, 5].map((n) => [`TestDaF ${n}`, n, allSections(n)]);
    case "dsh":
      return [1, 2, 3].map((n) => [`DSH-${n}`, n, { test, level: n }]);
    case "cefr":
      return CEFR.map((level, n) => [t("{level} belgesi", { level }), n, { test, level }]);
    case "ielts":
      return range(3.5, 9, 0.5).map((n) => [`IELTS ${formatNumber(n)}`, n, { test, overall: n }]);
    case "toefl_ibt_120":
      return range(50, 120, 1).map((n) => [`TOEFL ${n}`, n, { test, total: n }]);
    case "toefl_ibt_6":
      return range(1, 6, 0.5).map((n) => [`TOEFL ${formatNumber(n)} / 6`, n, { test, total: n }]);
  }
}

/** The exams to choose from, with their names. */
export function testsOf(key: "german" | "english"): [Test, string][] {
  if (key === "german") {
    return [
      ["testdaf", "TestDaF"],
      ["dsh", "DSH"],
      ["cefr", "telc, Goethe, ÖSD"],
    ];
  }
  return [
    ["ielts", "IELTS"],
    ["toefl_ibt_120", "TOEFL (0-120)"],
    ["toefl_ibt_6", "TOEFL (1-6)"],
    ["cefr", t("Seviye belgesi")],
  ];
}

function read(certificate: Certificate): [label: string, value: number] {
  switch (certificate.test) {
    case "testdaf": {
      const scores = SECTIONS.map((section) => certificate[section]);
      const shown = scores.map((score) => score || "<3");
      return [`TestDaF ${shown.join(", ")}`, Math.min(...scores)];
    }
    case "dsh":
      return [`DSH-${certificate.level}`, certificate.level];
    case "cefr":
      return [t("{level} belgesi", { level: certificate.level }), CEFR.indexOf(certificate.level)];
    case "ielts":
      return [`IELTS ${formatNumber(certificate.overall)}`, certificate.overall];
    case "toefl_ibt_120":
      return [`TOEFL ${certificate.total}`, certificate.total];
    case "toefl_ibt_6":
      return [`TOEFL ${formatNumber(certificate.total)} / 6`, certificate.total];
  }
}

function languageSlider(
  key: "german" | "english",
  name: string,
  own: Certificate | null,
  chosen: Test | undefined,
): Slider {
  const test = chosen ?? own?.test ?? testsOf(key)[0]![0];
  const steps = stepsOf(test);
  const [ownLabel, value] = own ? read(own) : [t("Belge yok"), -1];
  return {
    key,
    name,
    field: key,
    options: [
      { label: t("Belge yok"), apply: (profile) => ({ ...profile, [key]: null }) },
      ...steps.map(([label, , certificate]) => ({
        label,
        apply: (profile: ApiProfile) => ({ ...profile, [key]: certificate }),
      })),
    ],
    // A result of another exam has no place among these steps.
    own:
      own && own.test !== test
        ? null
        : below([-Infinity, ...steps.map((step) => step[1])], own ? value : -Infinity),
    ownLabel,
    step: test === "toefl_ibt_120" ? 5 : 1,
    test,
  };
}

/** The fee limits in the order of the slider, null for no limit. */
export const FEE_LIMITS = [0, 300, 500, 1000, null];

function feeLabel(amount: number | null): string {
  if (amount === null) return t("1000 € üstü de olur");
  return amount === 0 ? t("Yalnızca ücretsiz") : t("En çok {amount} €", { amount });
}

const GRADES = range(-4, -1, 0.1).map((n) => Math.round(-n * 10) / 10);
const gradePosition = (german: number) => below(GRADES.map((n) => -n), -german);

export function slidersFor(
  profile: ApiProfile,
  form: ProfileForm,
  trial: Trial = {},
): Slider[] {
  const sliders: Slider[] = [];
  const degree = profile.degree_level;

  if (degree !== "bachelor") {
    const estimate = profile.grade && estimateGermanGrade(form.grades[form.degree]);
    sliders.push({
      key: "grade",
      name: t("Alman notu"),
      field: "min_grade",
      options: GRADES.map((value) => ({
        label: formatNumber(value, 1),
        apply: (p) => ({ ...p, grade: { value, best: 1, passing: 4 } }),
      })),
      own: estimate === null ? null : gradePosition(estimate),
      ownLabel: estimate === null ? t("Girilmedi") : formatNumber(estimate),
      step: 3,
    });
  }

  sliders.push(languageSlider("german", t("Almanca"), profile.german, trial.germanTest));
  sliders.push(languageSlider("english", t("İngilizce"), profile.english, trial.englishTest));

  if (degree !== "doctorate") {
    sliders.push({
      key: "max_tuition",
      name: t("Dönem ücreti"),
      field: "tuition_non_eu",
      options: FEE_LIMITS.map((max_tuition) => ({
        label: feeLabel(max_tuition),
        apply: (p) => ({ ...p, max_tuition }),
      })),
      own: FEE_LIMITS.indexOf(profile.max_tuition),
      ownLabel: feeLabel(profile.max_tuition),
      step: 1,
    });
  }
  return sliders;
}

export function applyTrial(profile: ApiProfile, sliders: Slider[], trial: Trial): ApiProfile {
  return sliders.reduce((result, { key, options }) => {
    if (key === "grade" && trial.typedGrade) return { ...result, grade: trial.typedGrade };
    const position = trial[key];
    return position === undefined ? result : options[position]!.apply(result);
  }, profile);
}

/** What the slider shows now: the tried value, or else the one of the profile. */
export function labelOf(slider: Slider, trial: Trial): string {
  const position = trial[slider.key];
  if (position === undefined) return slider.ownLabel;
  if (slider.key === "grade" && trial.typedGrade) return formatNumber(toGerman(trial.typedGrade)!);
  return slider.options[position]!.label;
}

const toGerman = ({ value, best, passing }: Grade) =>
  estimateGermanGrade({ value: `${value}`, best: `${best}`, passing: `${passing}` });

/** The position one step better, or null when there is none or nothing to start from. */
export function nextPosition(slider: Slider, trial: Trial): number | null {
  const now = trial[slider.key] ?? slider.own;
  const last = slider.options.length - 1;
  return now === null || now === last ? null : Math.min(last, now + slider.step);
}

/** Moving a slider back to the value of the profile ends the trial of that slider. */
export function move(slider: Slider, trial: Trial, position: number): Trial {
  const { [slider.key]: _, ...others } = trial;
  if (slider.key === "grade") delete others.typedGrade;
  return position === slider.own ? others : { ...others, [slider.key]: position };
}

/** A grade typed as a number. It must be inside its scale. */
export function typeGrade(slider: Slider, trial: Trial, typedGrade: Grade): Trial {
  return { ...trial, [slider.key]: gradePosition(toGerman(typedGrade)!), typedGrade };
}

/** Shows the steps of another exam. Nothing is tried until the slider moves. */
export function chooseTest(slider: Slider, trial: Trial, test: Test): Trial {
  const { [slider.key]: _, ...others } = trial;
  return { ...others, [slider.key === "german" ? "germanTest" : "englishTest"]: test };
}
