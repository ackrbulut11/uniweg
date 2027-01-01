import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import type { Catalog, ProgramResult } from "../api";
import {
  applyTrial,
  labelOf,
  move,
  nextPosition,
  slidersFor,
  type Slider,
  type Trial,
} from "../explore";
import { GermanyMap, type TownSign } from "../GermanyMap";
import { toApiProfile, type ProfileForm } from "../profile";
import { blockers, cityOf, daysLeft, daysText, isOpen, statusText } from "../programs";
import { formatDate, Page, Tabs, TrialNote, Warning } from "../ui";
import { useRanks } from "../useRanks";

const VIEWS = [
  ["elek", "Elek"],
  ["harita", "Harita"],
] as const;

const COUNTS = [
  ["program", "Program say"],
  ["university", "Üniversite say"],
] as const;

const programLink = ({ program_id }: ProgramResult) =>
  `/programlar?sekme=all&program=${encodeURIComponent(program_id)}`;

const shortName = ({ program }: ProgramResult) => program.replace(/ \([^)]*\)$/, "");

interface Props {
  catalog: Catalog;
  profile: ProfileForm;
  trial: Trial;
  setTrial: (trial: Trial) => void;
}

export function ExplorePage({ catalog, profile, trial, setTrial }: Props) {
  const [params, setParams] = useSearchParams();
  const [count, setCount] = useState<"program" | "university">("program");
  const view = params.get("gorunum") === "harita" ? "harita" : "elek";

  const own = toApiProfile(profile, catalog).profile;
  const sliders = slidersFor(own, profile, catalog);
  const now = applyTrial(own, sliders, trial);
  // One more question per slider: what would one step better open?
  const steps = sliders.flatMap((slider) => {
    const position = nextPosition(slider, trial);
    return position === null ? [] : [{ slider, position }];
  });
  const { results, error } = useRanks([
    now,
    ...steps.map(({ slider, position }) => slider.options[position]!.apply(now)),
  ]);

  const programs = results?.[0]?.programs ?? [];
  const open = programs.filter(isOpen);
  const wasOpen = new Set(open.map((p) => p.program_id));
  const gains = new Map(
    steps.map(({ slider }, i) => [
      slider.key,
      (results?.[i + 1]?.programs ?? [])
        .filter((p) => isOpen(p) && !wasOpen.has(p.program_id))
        .map((p) => p.program_id),
    ]),
  );
  const best = Math.max(0, ...[...gains.values()].map((ids) => ids.length));

  // Every program stops at the first slider it fails, or at the end if none covers it.
  const stoppedAt = new Map<string, ProgramResult[]>();
  for (const program of programs.filter((p) => !isOpen(p))) {
    const fields = blockers(program).map((check) => check.field);
    const key = sliders.find((slider) => fields.includes(slider.field))?.key ?? "others";
    stoppedAt.set(key, [...(stoppedAt.get(key) ?? []), program]);
  }

  const byCity = new Map<string, ProgramResult[]>();
  for (const program of [...open, ...programs.filter((p) => !isOpen(p))]) {
    const city = cityOf(program, catalog);
    if (city) byCity.set(city, [...(byCity.get(city) ?? []), program]);
  }
  const wanted = params.get("sehir");
  const city = wanted && byCity.has(wanted) ? wanted : ([...byCity.keys()][0] ?? null);
  const withoutCity = programs.filter((p) => !cityOf(p, catalog)).length;

  const show = (key: string, value: string) =>
    setParams(
      (old) => {
        old.set(key, value);
        return old;
      },
      { replace: true },
    );

  const towns = Object.entries(catalog.cities).map(([name, at]) => ({ name, ...at }));
  const signs: TownSign[] = towns
    .filter(({ name }) => byCity.has(name))
    .map((town) => {
      const here = byCity.get(town.name)!.filter(isOpen);
      const universities = new Set(here.map((p) => p.university)).size;
      return {
        ...town,
        count: count === "university" ? universities : here.length,
        label: here.length
          ? `${town.name}: ${universities} üniversite, ${here.length} program sana açık olabilir`
          : `${town.name}: sana uyan program yok`,
      };
    });

  const map = (
    <GermanyMap
      signs={signs}
      others={towns.filter(({ name }) => !byCity.has(name))}
      selected={city}
      onSelect={(name) => show("sehir", name)}
    />
  );
  const mapKey = (
    <p className="muted small">
      Küçük kareler: henüz program eklenmemiş şehirler.
      {withoutCity > 0 && ` ${withoutCity} programın şehri kayıtlı değil, haritada yok.`}
    </p>
  );
  const sign = city && <CitySign city={city} programs={byCity.get(city)!} />;
  const degree = catalog.degrees.find((d) => d.key === profile.degree)!;

  return (
    <Page>
      <h1>{results ? `${open.length} program sana açık olabilir.` : "Keşfet"}</h1>
      <p className="lead">
        {results && `Kayıtlı ${programs.length} ${degree.label} programı şartlarına göre eleniyor. `}
        Sürgüleri oynat, ne değiştiğini gör.
      </p>
      <div className="bar">
        <Tabs
          label="Görünüm"
          value={view}
          options={VIEWS}
          onChange={(value) => show("gorunum", value)}
        />
        {view === "harita" && (
          <Tabs label="Ne sayılsın" value={count} options={COUNTS} onChange={setCount} />
        )}
      </div>
      <TrialNote sliders={sliders} trial={trial} setTrial={setTrial} />
      {error && <p role="alert">{error}</p>}

      {!results ? (
        !error && <p className="lead">Karşılaştırılıyor.</p>
      ) : view === "elek" ? (
        <div className="explore">
          <div className="sieves">
            {sliders.map((slider) => {
              const gain = gains.get(slider.key) ?? [];
              return (
                <Sieve
                  key={slider.key}
                  slider={slider}
                  trial={trial}
                  setTrial={setTrial}
                  stopped={stoppedAt.get(slider.key) ?? []}
                  gain={gain}
                  best={best > 0 && gain.length === best}
                  catalog={catalog}
                />
              );
            })}
            {stoppedAt.has("others") && (
              <section className="sieve" aria-label="Diğer şartlar">
                <div className="control">
                  <h2>Diğer şartlar</h2>
                  <p className="muted small">Tarih ve toplam AKTS gibi, sürgüsü olmayan şartlar.</p>
                </div>
                <Stopped programs={stoppedAt.get("others")!} near={[]} catalog={catalog} />
              </section>
            )}
            <section className="sieve result" aria-label="Kalanlar">
              <p className="total">
                <b>{open.length}</b> program kaldı
              </p>
              <div className="ends">
                <End
                  status="met"
                  text="tutuyor. Bütün şartlar net."
                  programs={open}
                  catalog={catalog}
                />
                <End
                  status="unclear"
                  text="belirsiz. En az bir şartı net değil."
                  programs={open}
                  catalog={catalog}
                />
              </div>
            </section>
            <p className="muted small">
              Sarı tabela bir adım uzağında: o şartta bir basamak ilerlersen açılır.
            </p>
            <Link className="button primary" to="/programlar">
              Listele
            </Link>
          </div>
          <aside className="beside" aria-label="Harita">
            {map}
            <div className="bar">
              {mapKey}
              <button type="button" className="button" onClick={() => show("gorunum", "harita")}>
                Haritayı büyüt
              </button>
            </div>
            {sign}
          </aside>
        </div>
      ) : (
        <div className="explore large">
          <div>
            {map}
            {mapKey}
          </div>
          <div className="beside">
            {sign}
            <section>
              <h2>Değerlerini oynat, tabelalar değişsin</h2>
              <div className="sliders">
                {sliders.map((slider) => (
                  <div key={slider.key}>
                    <SliderInput slider={slider} trial={trial} setTrial={setTrial} />
                  </div>
                ))}
              </div>
            </section>
            <Deadlines programs={programs} catalog={catalog} />
          </div>
        </div>
      )}
      <Warning />
    </Page>
  );
}

interface SliderProps {
  slider: Slider;
  trial: Trial;
  setTrial: (trial: Trial) => void;
}

function SliderInput({ slider, trial, setTrial }: SliderProps) {
  const id = `slider-${slider.key}`;
  const label = labelOf(slider, trial);
  return (
    <>
      <label htmlFor={id}>
        <b>{slider.name}</b> <span>{label}</span>
      </label>
      <input
        id={id}
        type="range"
        min={0}
        max={slider.options.length - 1}
        value={trial[slider.key] ?? slider.own ?? 0}
        aria-valuetext={label}
        onChange={(e) => setTrial(move(slider, trial, Number(e.target.value)))}
      />
    </>
  );
}

function Sieve(
  props: SliderProps & {
    stopped: ProgramResult[];
    gain: string[];
    best: boolean;
    catalog: Catalog;
  },
) {
  const { slider, trial, setTrial, gain } = props;
  const next = nextPosition(slider, trial);
  return (
    <section className="sieve" aria-label={slider.name}>
      <div className="control">
        <SliderInput slider={slider} trial={trial} setTrial={setTrial} />
        {next !== null && gain.length > 0 ? (
          <button
            type="button"
            className={props.best ? "gain best" : "gain"}
            onClick={() => setTrial(move(slider, trial, next))}
          >
            <span>{stepText(slider, next)}</span> <b>+{gain.length}</b>
          </button>
        ) : (
          <p className="muted small">
            {next !== null
              ? "Bir adım fazlası yeni program açmıyor."
              : slider.own === null
                ? "Profilinde bu değer yok."
                : "Daha yükseği yok."}
          </p>
        )}
      </div>
      <Stopped programs={props.stopped} near={gain} catalog={props.catalog} />
    </section>
  );
}

function stepText({ key, options }: Slider, position: number): string {
  const { label } = options[position]!;
  if (key === "grade") return `Notun ${label} olsaydı`;
  if (key === "mathematics") return `${label} olursa`;
  return key === "only_free" ? "Ücret ödeyebilirsen" : `${label} alırsan`;
}

function Stopped(props: { programs: ProgramResult[]; near: string[]; catalog: Catalog }) {
  return (
    <div className="stopped">
      <p>
        <b>{props.programs.length}</b> takıldı
      </p>
      <Plates {...props} />
    </div>
  );
}

const MAX_PLATES = 12; // more would push the next slider off the screen

function Plates(props: { programs: ProgramResult[]; near: string[]; catalog: Catalog }) {
  const { near, catalog } = props;
  // The ones within reach first, so they are never in the hidden rest.
  const sorted = props.programs.toSorted(
    (a, b) => Number(near.includes(b.program_id)) - Number(near.includes(a.program_id)),
  );
  return (
    <ul className="plates">
      {sorted.slice(0, MAX_PLATES).map((program) => (
        <li key={program.program_id}>
          <Link
            className={near.includes(program.program_id) ? "near" : undefined}
            to={programLink(program)}
          >
            <b>{cityOf(program, catalog) ?? program.university}</b> <span>{shortName(program)}</span>
          </Link>
        </li>
      ))}
      {sorted.length > MAX_PLATES && <li>ve {sorted.length - MAX_PLATES} program daha</li>}
    </ul>
  );
}

function End(props: {
  status: "met" | "unclear";
  text: string;
  programs: ProgramResult[];
  catalog: Catalog;
}) {
  const own = props.programs.filter((p) => p.status === props.status);
  return (
    <div className={`end ${props.status}`}>
      <p>
        <b>{own.length}</b> {props.text}
      </p>
      <Plates
        programs={own}
        near={props.status === "met" ? own.map((p) => p.program_id) : []}
        catalog={props.catalog}
      />
    </div>
  );
}

function CitySign({ city, programs }: { city: string; programs: ProgramResult[] }) {
  const open = programs.filter(isOpen);
  return (
    <section className={open.length ? "sign" : "sign shut"} aria-live="polite">
      <p>
        {open.length
          ? `${new Set(open.map((p) => p.university)).size} üniversite, ${open.length} program sana açık olabilir`
          : "Sana uyan program yok"}
      </p>
      <h2 className="city">{city}</h2>
      <ul>
        {programs.map((program) => (
          <li key={program.program_id}>
            <Link to={programLink(program)}>
              <b>{program.program}</b>{" "}
              <span>{program.deadline ? formatDate(program.deadline.date) : "Tarih yok"}</span>{" "}
              <span className="state">{statusText(program)}</span>
            </Link>
          </li>
        ))}
      </ul>
      <Link className="button primary" to={`/programlar?sehir=${encodeURIComponent(city)}`}>
        {city} listesini aç
      </Link>
    </section>
  );
}

function Deadlines({ programs, catalog }: { programs: ProgramResult[]; catalog: Catalog }) {
  const next = programs
    .filter((p) => p.deadline && daysLeft(p.deadline.date) >= 0)
    .sort((a, b) => a.deadline!.date.localeCompare(b.deadline!.date))
    .slice(0, 6);
  if (next.length === 0) return null;
  return (
    <section>
      <h2>Son başvuruya ne kadar var?</h2>
      <ul className="ways">
        {next.map((program) => (
          <li key={program.program_id}>
            <Link to={programLink(program)}>
              <span>
                <b>{cityOf(program, catalog) ?? program.university}</b> {shortName(program)}
              </span>{" "}
              <span>
                {daysText(program)}
                {program.deadline!.is_estimate && " (tahmini)"}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
