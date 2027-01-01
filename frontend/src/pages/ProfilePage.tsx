import { useState, type Dispatch, type SetStateAction } from "react";
import { Link } from "react-router";
import type { Catalog, DegreeKey } from "../api";
import {
  applyGradeSystem,
  chooseHomeUniversity,
  emptyProfile,
  estimateGermanGrade,
  formatNumber,
  SECTION_LABELS,
  SECTIONS,
  toApiProfile,
  type ProfileForm,
  type Scores,
} from "../profile";
import { isOpen } from "../programs";
import { Choice, Field, Page, Row, showDetail } from "../ui";
import { useRanks } from "../useRanks";

interface Props {
  catalog: Catalog;
  profile: ProfileForm;
  setProfile: Dispatch<SetStateAction<ProfileForm>>;
}

type Topic = "degree" | "education" | "research" | "german" | "english" | "ects" | "fees";

const TOPICS: Record<DegreeKey, Topic[]> = {
  bachelor: ["degree", "education", "german", "english", "fees"],
  master: ["degree", "education", "german", "english", "ects", "fees"],
  doctorate: ["degree", "education", "research", "german", "english", "fees"],
};

const EDUCATION_LABELS: Record<DegreeKey, string> = {
  bachelor: "Lise",
  master: "Lisans",
  doctorate: "Lisans ve master",
};

const CEFR = ["A1", "A2", "B1", "B2", "C1", "C2"];

const ENGLISH_TESTS = {
  toefl_ibt_120: "TOEFL iBT, 0-120 ölçeği",
  toefl_ibt_6: "TOEFL iBT, 1-6 ölçeği",
  ielts: "IELTS",
  cefr: "Seviye belgesi",
};

const TDN = [
  ["0", "3 altı"],
  ["3", "3"],
  ["4", "4"],
  ["5", "5"],
] as const;

export function ScoreInputs(props: { scores: Scores; onChange: (scores: Scores) => void }) {
  return (
    <div className="form">
      {SECTIONS.map((section) => (
        <Choice
          key={section}
          label={SECTION_LABELS[section]}
          value={props.scores[section]}
          options={TDN}
          onChange={(score) => props.onChange({ ...props.scores, [section]: score })}
        />
      ))}
    </div>
  );
}

/** The converted grade as text, or null if there is nothing to convert. */
function germanGradeOf(profile: ProfileForm): string | null {
  const grade = profile.grades[profile.degree];
  const estimate = grade.system === "de" ? null : estimateGermanGrade(grade);
  return estimate === null ? null : formatNumber(estimate);
}

/** What the left column shows for each topic: value and small text. */
function summary(topic: Topic, profile: ProfileForm, catalog: Catalog): [string, string] {
  const grade = profile.grades[profile.degree].value || "Girilmedi";
  const home = catalog.home_universities.find((u) => u.id === profile.homeUniversity);
  const field = profile.department || catalog.study_fields[profile.studyField];
  switch (topic) {
    case "degree":
      return [catalog.degrees.find((d) => d.key === profile.degree)!.label, catalog.intake_label];
    case "education": {
      const estimate = germanGradeOf(profile);
      const german = estimate && `Alman notu ${estimate}`;
      if (profile.degree === "bachelor") {
        const school = [german, profile.diplomaType, profile.schoolCountry];
        return [grade, school.filter(Boolean).join(", ")];
      }
      const ects = profile.totalEcts && `${profile.totalEcts} AKTS`;
      const parts =
        profile.degree === "master"
          ? [german, home?.short_name ?? profile.universityName, field, ects]
          : [german, field, catalog.study_fields[profile.masterField]];
      return [grade, parts.filter(Boolean).join(", ")];
    }
    case "research": {
      const supervisor = { "": "Girilmedi", yes: "Danışman var", no: "Danışman yok" };
      return [supervisor[profile.hasSupervisor], profile.researchTopic];
    }
    case "german":
      if (profile.germanTest === "testdaf") {
        const scores = SECTIONS.map((s) => profile.testdaf[s]);
        const shown = scores.map((s) => (s === "" ? "?" : s === "0" ? "<3" : s));
        return [shown.join(", "), "TestDaF: okuma, dinleme, yazma, konuşma"];
      }
      if (profile.germanTest === "dsh") return [`DSH-${profile.dshLevel}`, ""];
      if (profile.germanTest === "cefr") return [profile.germanLevel, "Seviye belgesi"];
      return ["Belge yok", ""];
    case "english":
      if (profile.englishTest === "") return ["Belge yok", ""];
      return [
        profile.englishTest === "cefr" ? profile.englishLevel : profile.englishScore || "Girilmedi",
        ENGLISH_TESTS[profile.englishTest],
      ];
    case "ects": {
      const filled = Object.entries(profile.subjectEcts).filter(([, value]) => value.trim());
      return [
        filled.length ? `${filled.length} alan` : "Girilmedi",
        filled.map(([area, value]) => `${catalog.subject_areas[area] ?? area} ${value}`).join(", "),
      ];
    }
    case "fees": {
      const citizenship = { "": "Vatandaşlık girilmedi", yes: "AB vatandaşı", no: "AB dışı" };
      return [
        profile.onlyFree ? "Yalnızca ücretsiz" : "Fark etmez",
        citizenship[profile.euCitizen],
      ];
    }
  }
}

export function ProfilePage({ catalog, profile, setProfile }: Props) {
  const [topic, setTopic] = useState<Topic>("degree");
  const topics = TOPICS[profile.degree];
  const current = topics.includes(topic) ? topic : "degree";
  const labels: Record<Topic, string> = {
    degree: "Hedef",
    education: EDUCATION_LABELS[profile.degree],
    research: "Araştırma",
    german: "Almanca",
    english: "İngilizce",
    ects: "Alan AKTS'si",
    fees: "Ücret",
  };
  const { profile: request, problems } = toApiProfile(profile, catalog);
  const programs = useRanks([request]).results?.[0]?.programs;

  return (
    <Page
      left={
        <>
          <h1>Profilin</h1>
          <p className="lead">Yazdıkların yalnızca bu tarayıcıda saklanır. Sıralama için gereken değerler, isimsiz olarak gönderilir.</p>
          <ul className="rows">
            {topics.map((key) => {
              const [value, detail] = summary(key, profile, catalog);
              return (
                <Row
                  key={key}
                  name={labels[key]}
                  value={value}
                  detail={detail}
                  selected={key === current}
                  onSelect={() => {
                    setTopic(key);
                    showDetail();
                  }}
                />
              );
            })}
          </ul>
        </>
      }
    >
      <section className="card">
        <h2>{labels[current]}</h2>
        <TopicForm topic={current} catalog={catalog} profile={profile} setProfile={setProfile} />
        {problems.length > 0 && (
          <p className="notice" role="status">
            Şunlar okunamadı, sıralamada kullanılmaz: {problems.join("; ")}.
          </p>
        )}
      </section>
      <section className="strip">
        {programs && (
          <p>
            <b>{programs.filter(isOpen).length}</b> / {programs.length} program bu profille açık
            olabilir.
          </p>
        )}
        <div className="buttons">
          <Link className="button primary" to="/programlar">
            Programları karşılaştır
          </Link>
          <Link className="button" to="/kesfet">
            Keşfet’te dene
          </Link>
        </div>
      </section>
      <button
        type="button"
        className="button quiet"
        onClick={() => {
          if (window.confirm("Bu tarayıcıdaki profilin silinsin mi?")) setProfile(emptyProfile);
        }}
      >
        Profili sil
      </button>
    </Page>
  );
}

function TopicForm({ topic, catalog, profile, setProfile }: Props & { topic: Topic }) {
  const set = (change: Partial<ProfileForm>) => setProfile((p) => ({ ...p, ...change }));
  const text = (key: keyof ProfileForm, label: string, numeric = false) => (
    <Field label={label}>
      <input
        value={profile[key] as string}
        inputMode={numeric ? "decimal" : undefined}
        onChange={(e) => set({ [key]: e.target.value })}
      />
    </Field>
  );
  const select = (key: keyof ProfileForm, label: string, options: [string, string][]) => (
    <Field label={label}>
      <select
        value={profile[key] as string}
        onChange={(e) => set({ [key]: e.target.value })}
      >
        {options.map(([value, name]) => (
          <option key={value} value={value}>
            {name}
          </option>
        ))}
      </select>
    </Field>
  );
  const choice = (key: keyof ProfileForm, label: string, options: [string, string][]) => (
    <Choice
      label={label}
      value={profile[key] as string}
      options={options}
      onChange={(value) => set({ [key]: value })}
    />
  );
  const yesNo: [string, string][] = [
    ["yes", "Evet"],
    ["no", "Hayır"],
    ["", "Boş"],
  ];
  const fields: [string, string][] = [["", "Seç"], ...Object.entries(catalog.study_fields)];
  const levels = CEFR.map((level): [string, string] => [level, level]);

  const gradeInputs = (label: string) => {
    const grade = profile.grades[profile.degree];
    const german = germanGradeOf(profile);
    const setGrade = (change: Partial<typeof grade>) =>
      set({ grades: { ...profile.grades, [profile.degree]: { ...grade, ...change } } });
    return (
      <>
        <Field label={label}>
          <input
            value={grade.value}
            inputMode="decimal"
            onChange={(e) => setGrade({ value: e.target.value })}
          />
        </Field>
        <Field label="Hangi not sistemi?">
          <select
            value={grade.system}
            onChange={(e) => setGrade(applyGradeSystem(grade, e.target.value, catalog))}
          >
            {catalog.grade_systems.map((system) => (
              <option key={system.id} value={system.id}>
                {system.label}
              </option>
            ))}
            <option value="other">Başka</option>
          </select>
        </Field>
        <Field label="En iyi not">
          <input
            value={grade.best}
            inputMode="decimal"
            onChange={(e) => setGrade({ best: e.target.value })}
          />
        </Field>
        <Field label="Geçme notu">
          <input
            value={grade.passing}
            inputMode="decimal"
            onChange={(e) => setGrade({ passing: e.target.value })}
          />
        </Field>
        {german && (
          <p className="converted" role="status">
            <b>Alman notuyla yaklaşık {german}</b> (Bavyera formülü, kesin hesabı üniversite yapar)
          </p>
        )}
      </>
    );
  };

  switch (topic) {
    case "degree":
      return (
        <fieldset className="choices">
          <legend>Almanya'da hangi dereceye başvuracaksın?</legend>
          {catalog.degrees.map((degree) => (
            <label key={degree.key}>
              <input
                type="radio"
                name="degree"
                checked={profile.degree === degree.key}
                onChange={() => set({ degree: degree.key })}
              />
              <span>
                {degree.label}
                <small>
                  {degree.program_count
                    ? `${degree.program_count} program kayıtlı`
                    : "Bu derecede henüz program yok"}
                </small>
              </span>
            </label>
          ))}
        </fieldset>
      );

    case "education":
      if (profile.degree === "bachelor") {
        return (
          <div className="form">
            {text("schoolCountry", "Diplomanın ülkesi")}
            {text("diplomaType", "Diploma türü")}
            {gradeInputs("Lise notu")}
            {text("entranceExam", "Üniversite sınavı veya yerleştirme")}
          </div>
        );
      }
      if (profile.degree === "doctorate") {
        return (
          <div className="form">
            {select("studyField", "Lisans alanı", fields)}
            {select("masterField", "Master alanı", fields)}
            {gradeInputs("Master notu")}
          </div>
        );
      }
      return <MasterEducation {...{ catalog, profile, setProfile, text, select, choice, gradeInputs, fields, yesNo }} />;

    case "research":
      return (
        <div className="form">
          {text("researchTopic", "Araştırma konusu (gönderilmez)")}
          {choice("hasSupervisor", "Danışman buldun mu?", yesNo)}
        </div>
      );

    case "german":
      return (
        <>
          <div className="form">
            {select("germanTest", "Belge", [
              ["", "Almanca belgem yok"],
              ["testdaf", "TestDaF"],
              ["dsh", "DSH"],
              ["cefr", "telc, Goethe, ÖSD (seviye belgesi)"],
            ])}
            {profile.germanTest === "dsh" &&
              choice("dshLevel", "DSH sonucu", [["1", "DSH-1"], ["2", "DSH-2"], ["3", "DSH-3"]])}
            {profile.germanTest === "cefr" && choice("germanLevel", "Seviye", levels)}
          </div>
          {profile.germanTest === "testdaf" && (
            <>
              <p>Sonucunu bölüm bölüm yaz, bazı okullar her bölüme ayrı bakıyor.</p>
              <ScoreInputs scores={profile.testdaf} onChange={(testdaf) => set({ testdaf })} />
              <p>
                Daha yüksek bir sonucun neyi değiştireceğini{" "}
                <Link to="/kesfet">Keşfet sayfasında</Link> deneyebilirsin.
              </p>
            </>
          )}
        </>
      );

    case "english":
      return (
        <div className="form">
          {select("englishTest", "Belge", [
            ["", "İngilizce belgem yok"],
            ...(Object.entries(ENGLISH_TESTS) as [string, string][]),
          ])}
          {profile.englishTest === "cefr" && choice("englishLevel", "Seviye", levels)}
          {profile.englishTest !== "" &&
            profile.englishTest !== "cefr" &&
            text("englishScore", "Toplam puan", true)}
        </div>
      );

    case "ects":
      return (
        <>
          <p>İsteğe bağlı. Boş bıraktığın alanın şartı “belirsiz” çıkar.</p>
          <div className="form">
            {Object.entries(catalog.subject_areas).map(([area, label]) => (
              <Field key={area} label={label}>
                <input
                  inputMode="numeric"
                  value={profile.subjectEcts[area] ?? ""}
                  onChange={(e) =>
                    set({ subjectEcts: { ...profile.subjectEcts, [area]: e.target.value } })
                  }
                />
              </Field>
            ))}
          </div>
        </>
      );

    case "fees":
      return (
        <>
          <div className="form">{choice("euCitizen", "AB vatandaşı mısın?", yesNo)}</div>
          <label className="check">
            <input
              type="checkbox"
              checked={profile.onlyFree}
              onChange={(e) => set({ onlyFree: e.target.checked })}
            />
            <span>
              Yalnızca ücretsiz programlar
              <small>Senden ücret alan programlar elenir. Dönem katkı payı ücret sayılmaz.</small>
            </span>
          </label>
        </>
      );
  }
}

interface EducationProps extends Props {
  text: (key: keyof ProfileForm, label: string, numeric?: boolean) => React.ReactNode;
  select: (key: keyof ProfileForm, label: string, options: [string, string][]) => React.ReactNode;
  choice: (key: keyof ProfileForm, label: string, options: [string, string][]) => React.ReactNode;
  gradeInputs: (label: string) => React.ReactNode;
  fields: [string, string][];
  yesNo: [string, string][];
}

function MasterEducation(props: EducationProps) {
  const { catalog, profile, setProfile, text, select, choice, gradeInputs, fields, yesNo } = props;
  const home = catalog.home_universities.find((u) => u.id === profile.homeUniversity);
  return (
    <div className="form">
      <Field label="Üniversite">
        <select
          value={profile.homeUniversity}
          onChange={(e) => setProfile((p) => chooseHomeUniversity(p, e.target.value, catalog))}
        >
          <option value="">Başka bir üniversite</option>
          {catalog.home_universities.map((university) => (
            <option key={university.id} value={university.id}>
              {university.name}
            </option>
          ))}
        </select>
      </Field>
      {home ? (
        select("department", "Bölüm", [
          ["", "Seç"],
          ...home.departments.map((d): [string, string] => [d.name, d.name]),
        ])
      ) : (
        <>
          {text("universityName", "Üniversitenin adı (gönderilmez)")}
          {select("studyField", "Lisans alanı", fields)}
        </>
      )}
      {gradeInputs("Not ortalaması")}
      {text("totalEcts", "Mezuniyette toplam AKTS", true)}
      {choice("degreeCompleted", "Mezun oldun mu?", yesNo)}
      {profile.degreeCompleted !== "yes" && text("currentEcts", "Şu ana kadar aldığın AKTS", true)}
    </div>
  );
}
