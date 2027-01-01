import type { Catalog } from "./api";

// ÖRNEK data for tests.
export const catalog: Catalog = {
  intake_label: "2027/28 kış dönemi",
  degrees: [
    { key: "bachelor", label: "Bachelor", program_count: 0 },
    { key: "master", label: "Master", program_count: 1 },
    { key: "doctorate", label: "Doktora", program_count: 0 },
  ],
  subject_areas: { mathematics: "Matematik" },
  study_fields: { computer_engineering: "Bilgisayar mühendisliği" },
  grade_systems: [
    { id: "tr_4", label: "4'lük sistem", best: 4, passing: 2 },
    { id: "tr_100", label: "100'lük sistem", best: 100, passing: 50 },
  ],
  home_universities: [
    {
      id: "tau",
      name: "Türk-Alman Üniversitesi",
      short_name: "TAÜ",
      grade_system: "tr_4",
      total_ects: 240,
      departments: [{ name: "Bilgisayar Mühendisliği", study_fields: ["computer_engineering"] }],
    },
  ],
  cities: {
    Würzburg: { lat: 49.79, lon: 9.95 },
    Kiel: { lat: 54.32, lon: 10.14 },
    Berlin: { lat: 52.52, lon: 13.4 },
  },
  university_cities: { "Uni A": "Würzburg", "Uni B": "Kiel" },
};
