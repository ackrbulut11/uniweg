// The sliders of the sieve. A slider only builds another profile to ask about;
// whether a program fits is always decided by the backend.

import type { ApiProfile, Catalog, Certificate } from "./api";
import { estimateGermanGrade, formatNumber, SECTIONS, type ProfileForm } from "./profile";

export type SliderKey = "grade" | "german" | "english" | "mathematics" | "only_free";

/** Chosen positions. A slider that was not moved is absent, so the profile value counts. */
export type Trial = Partial<Record<SliderKey, number>>;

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
const STEPS: Record<Certificate["test"], Step[]> = {
  testdaf: [3, 4, 5].map((n) => [`TestDaF ${n}`, n, allSections(n)]),
  dsh: [1, 2, 3].map((n) => [`DSH-${n}`, n, { test: "dsh", level: n }]),
  cefr: CEFR.map((level, n) => [`${level} belgesi`, n, { test: "cefr", level }]),
  ielts: range(3.5, 9, 0.5).map((n) => [
    `IELTS ${formatNumber(n)}`,
    n,
    { test: "ielts", overall: n },
  ]),
  toefl_ibt_120: range(50, 120, 5).map((n) => [
    `TOEFL ${n}`,
    n,
    { test: "toefl_ibt_120", total: n },
  ]),
  toefl_ibt_6: range(1, 6, 0.5).map((n) => [
    `TOEFL ${formatNumber(n)} / 6`,
    n,
    { test: "toefl_ibt_6", total: n },
  ]),
};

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
      return [`${certificate.level} belgesi`, CEFR.indexOf(certificate.level)];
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
  test: Certificate["test"],
): Slider {
  const steps = STEPS[own?.test ?? test];
  const [ownLabel, value] = own ? read(own) : ["Belge yok", -1];
  return {
    key,
    name,
    field: key,
    options: [
      { label: "Belge yok", apply: (profile) => ({ ...profile, [key]: null }) },
      ...steps.map(([label, , certificate]) => ({
        label,
        apply: (profile: ApiProfile) => ({ ...profile, [key]: certificate }),
      })),
    ],
    own: below([-Infinity, ...steps.map((step) => step[1])], own ? value : -Infinity),
    ownLabel,
    step: 1,
  };
}

export function slidersFor(profile: ApiProfile, form: ProfileForm, catalog: Catalog): Slider[] {
  const sliders: Slider[] = [];
  const degree = profile.degree_level;

  if (degree !== "bachelor") {
    const estimate = profile.grade && estimateGermanGrade(form.grades[form.degree]);
    const grades = range(-4, -1, 0.1).map((n) => Math.round(-n * 10) / 10);
    sliders.push({
      key: "grade",
      name: "Alman notu",
      field: "min_grade",
      options: grades.map((value) => ({
        label: value.toFixed(1).replace(".", ","),
        apply: (p) => ({ ...p, grade: { value, best: 1, passing: 4 } }),
      })),
      own: estimate === null ? null : below(grades.map((n) => -n), -estimate),
      ownLabel: estimate === null ? "Girilmedi" : formatNumber(estimate),
      step: 3,
    });
  }

  sliders.push(languageSlider("german", "Almanca", profile.german, "testdaf"));
  sliders.push(languageSlider("english", "İngilizce", profile.english, "ielts"));

  if (degree === "master") {
    const credits = range(0, 60, 6);
    const own = profile.subject_ects?.mathematics;
    sliders.push({
      key: "mathematics",
      name: catalog.subject_areas.mathematics ?? "Matematik",
      field: "subject_ects",
      options: credits.map((value) => ({
        label: `${value} AKTS`,
        apply: (p) => ({ ...p, subject_ects: { ...p.subject_ects, mathematics: value } }),
      })),
      own: own === undefined ? null : below(credits, own),
      ownLabel: own === undefined ? "Girilmedi" : `${own} AKTS`,
      step: 1,
    });
  }

  if (degree !== "doctorate") {
    const options = [true, false].map((only_free) => ({
      label: only_free ? "Yalnızca ücretsiz" : "Fark etmez",
      apply: (p: ApiProfile) => ({ ...p, only_free }),
    }));
    const own = profile.only_free ? 0 : 1;
    sliders.push({
      key: "only_free",
      name: "Ücret",
      field: "tuition_non_eu",
      options,
      own,
      ownLabel: options[own]!.label,
      step: 1,
    });
  }
  return sliders;
}

export function applyTrial(profile: ApiProfile, sliders: Slider[], trial: Trial): ApiProfile {
  return sliders.reduce((result, { key, options }) => {
    const position = trial[key];
    return position === undefined ? result : options[position]!.apply(result);
  }, profile);
}

/** What the slider shows now: the tried value, or else the one of the profile. */
export const labelOf = (slider: Slider, trial: Trial) =>
  trial[slider.key] === undefined ? slider.ownLabel : slider.options[trial[slider.key]!]!.label;

/** The position one step better, or null when there is none or nothing to start from. */
export function nextPosition(slider: Slider, trial: Trial): number | null {
  const now = trial[slider.key] ?? slider.own;
  const last = slider.options.length - 1;
  return now === null || now === last ? null : Math.min(last, now + slider.step);
}

/** Moving a slider back to the value of the profile ends the trial of that slider. */
export function move(slider: Slider, trial: Trial, position: number): Trial {
  const { [slider.key]: _, ...others } = trial;
  return position === slider.own ? others : { ...others, [slider.key]: position };
}
