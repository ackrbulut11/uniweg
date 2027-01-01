import { catalog } from "./fixtures";
import {
  chooseHomeUniversity,
  emptyProfile,
  estimateGermanGrade,
  fromGermanGrade,
  loadProfile,
  toApiProfile,
  type ProfileForm,
} from "./profile";

const send = (change: Partial<ProfileForm>) => toApiProfile({ ...emptyProfile, ...change }, catalog);
const grade = (value: string, best = "4", passing = "2") => ({ value, best, passing, system: "" });

test("private entries never reach the request", () => {
  const secrets = {
    universityName: "GIZLI-uni",
    researchTopic: "GIZLI-konu",
    schoolCountry: "GIZLI-ulke",
    diplomaType: "GIZLI-tur",
    entranceExam: "GIZLI-sinav",
    department: "GIZLI-bolum",
  };
  for (const degree of ["bachelor", "master", "doctorate"] as const) {
    expect(JSON.stringify(send({ ...secrets, degree }))).not.toContain("GIZLI");
  }
});

test("choosing TAÜ fills in the grade scale, credits and study field", () => {
  const other = { ...emptyProfile, grades: { ...emptyProfile.grades, master: grade("3,05", "100", "50") } };
  const filled = chooseHomeUniversity(other, "tau", catalog);
  const { profile } = toApiProfile({ ...filled, department: "Bilgisayar Mühendisliği" }, catalog);
  expect(profile.grade).toEqual({ value: 3.05, best: 4, passing: 2 });
  expect(profile.total_ects).toBe(240);
  expect(profile.study_areas).toEqual(["computer_engineering"]);
});

test("the displayed grade matches the backend's example", () => {
  expect(estimateGermanGrade(grade("3,05"))).toBe(2.43); // 2.425 in test_grades.py
  expect(estimateGermanGrade(grade("4,5"))).toBeNull();
  expect(estimateGermanGrade(grade("abc"))).toBeNull();
});

test("a school grade is not sent as a bachelor grade", () => {
  const grades = { ...emptyProfile.grades, bachelor: grade("90", "100", "50") };
  expect(send({ grades, degree: "master" }).profile.grade).toBeNull();
});

test("an incomplete TestDaF result is reported instead of being ignored", () => {
  const testdaf = { reading: "4", listening: "", writing: "4", speaking: "4" };
  const { profile, problems } = send({ germanTest: "testdaf", testdaf });
  expect(profile.german).toBeNull();
  expect(problems).toHaveLength(1);
});

test.each([
  ["toefl_ibt_120", "80", { test: "toefl_ibt_120", total: 80 }],
  ["toefl_ibt_6", "4,5", { test: "toefl_ibt_6", total: 4.5 }],
  ["toefl_ibt_6", "80", null],
  ["toefl_ibt_120", "4,5", null],
  ["ielts", "6.5", { test: "ielts", overall: 6.5 }],
] as const)("%s score %s", (englishTest, englishScore, expected) => {
  const { profile, problems } = send({ englishTest, englishScore });
  expect(profile.english).toEqual(expected);
  expect(problems).toHaveLength(expected ? 0 : 1);
});

test("a damaged stored profile does not break the app", () => {
  localStorage.setItem("uniweg.profile", "{broken");
  expect(loadProfile()).toEqual(emptyProfile);
});

test("a German grade is shown in the own scale", () => {
  expect(fromGermanGrade(2.275, { best: 4, passing: 2 })).toBe(3.15);
  expect(fromGermanGrade(1, { best: 100, passing: 50 })).toBe(100);
  expect(fromGermanGrade(4, { best: 100, passing: 50 })).toBe(50);
  expect(fromGermanGrade(2.3, { best: 1, passing: 4 })).toBe(2.3);
});
