import { useEffect, useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import type { Answer } from "../api";
import { t, type Text } from "../i18n";
import type { Question, Questions } from "../questions";
import { ExampleTag, formatLocalDay, Page, Row, showDetail, showList, Source, Warning } from "../ui";

export const EXAMPLE_QUESTIONS: Text[] = [
  "VPD nedir, ne zaman gerekir?",
  "Diploma çıkmadan başvurabilir miyim?",
  "Hangi programlar AB dışı öğrenciden ücret alıyor?",
];

const SLOW_SECONDS = 20;

const CITATION = String.raw`\[\d+(?:\s*,\s*\d+)*\]`;
const CITATIONS = new RegExp(String.raw`\s*${CITATION}(?:\s*(?:,|ve|und|and)?\s*${CITATION})*`, "g");

/** The backend checks each sentence by its source numbers. The reader sees the sources below. */
const withoutCitations = (text: string) => text.replace(CITATIONS, "");

/** The questions live in App, this page only shows them. */
export function AskPage({ questions, running, unseenId, news, ...actions }: Questions) {
  const questionBox = useRef<HTMLTextAreaElement>(null);
  const [selectedId, setSelectedId] = useState<string | undefined>((running ?? questions[0])?.id);
  // The question that was typed again although its answer is saved.
  const [repeatedId, setRepeatedId] = useState<string>();

  const selected = questions.find((q) => q.id === selectedId);
  const isWaiting = selected !== undefined && selected === running;
  const answer = isWaiting ? null : selected?.answer;

  // Before the browser draws, so the mark in the navigation does not flash.
  useLayoutEffect(() => {
    if (selected && selected.id === unseenId) actions.markSeen();
  }, [selected, unseenId]);

  // Someone who comes back for an answer should not have to scroll to it on a phone.
  useEffect(() => {
    if (news) showDetail();
  }, []);

  function select(id: string) {
    setSelectedId(id);
    setRepeatedId(undefined);
    showDetail();
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!actions.draft.trim()) return;
    const known = actions.find(actions.draft);
    select(known?.answer ? known.id : actions.ask(actions.draft));
    if (known?.answer) setRepeatedId(known.id);
    actions.setDraft("");
  }

  /** Enter sends like the button, Shift+Enter starts a new line. */
  function sendOnEnter(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    event.preventDefault();
    if (!running) event.currentTarget.form?.requestSubmit();
  }

  function startNew() {
    setSelectedId(undefined);
    questionBox.current?.focus();
  }

  const askAgain = (label: string) => (
    <button
      type="button"
      className="button"
      disabled={running !== null}
      onClick={() => selected && select(actions.ask(selected.question))}
    >
      {label}
    </button>
  );

  const isShown = (p: Answer["passages"][number]) =>
    p.cited || answer?.conflicts.some((c) => c.passage === p.number);
  const sources = answer?.passages.filter(isShown) ?? [];
  const others = answer?.passages.filter((p) => !isShown(p)) ?? [];

  return (
    <Page
      left={
        <>
          <h1>{t("Soru sor")}</h1>
          <p className="lead">
            {t("Cevap yalnızca kayıtlı sayfalardan gelir. Kaynakta yoksa “bulamadım” der.")}
          </p>
          <form onSubmit={submit} className="ask">
            <label htmlFor="question">{t("Sorun")}</label>
            <textarea
              id="question"
              ref={questionBox}
              rows={4}
              required
              minLength={3}
              maxLength={500}
              value={actions.draft}
              onChange={(e) => actions.setDraft(e.target.value)}
              onKeyDown={sendOnEnter}
            />
            <button type="submit" className="button primary" disabled={running !== null}>
              {t("Sor")}
            </button>
          </form>
          <p className="muted">
            {t(
              "Sorun bir dil modeline gönderilebilir. Adını, öğrenci numaranı veya notlarını yazma. Sorular ve cevaplar yalnızca bu tarayıcıda kaydedilir.",
            )}
          </p>
          {questions.length > 0 && (
            <>
              <h2 id="history">{t("Geçmiş sorular")}</h2>
              <ul className="rows history" aria-labelledby="history">
                {questions.map((q) => (
                  <Row
                    key={q.id}
                    name={q.question}
                    value=""
                    detail={stateOf(q, running) ?? formatLocalDay(q.askedAt)}
                    selected={q === selected}
                    onSelect={() => select(q.id)}
                  />
                ))}
              </ul>
              <button
                type="button"
                className="button quiet"
                onClick={() => {
                  if (!window.confirm(t("Bütün sorular ve cevaplar silinsin mi?"))) return;
                  actions.clear();
                  startNew();
                }}
              >
                {t("Geçmişi sil")}
              </button>
            </>
          )}
        </>
      }
    >
      {selected ? (
        // The key gives each question its own live region, so only a new answer is read out.
        <section key={selected.id} className="card">
          <button type="button" className="button back" onClick={showList}>
            {t("Listeye dön")}
          </button>
          <div>
            <h2 className="asked">{selected.question}</h2>
            <p className="muted">{t("Soruldu: {date}", { date: formatLocalDay(selected.askedAt) })}</p>
          </div>
          {repeatedId === selected.id && !isWaiting && (
            <div className="notice repeated">
              <p role="status">
                {t("Bu soruyu daha önce sordun, kayıtlı cevap gösteriliyor.")}
              </p>
              {!selected.error && askAgain(t("Yeniden sor"))}
            </div>
          )}
          {isWaiting && <Waiting since={selected.askedAt} />}
          <div className="reply" aria-live="polite">
            {!isWaiting && selected.error && <p role="alert">{selected.error}</p>}
            {!isWaiting && !selected.error && !answer && (
              <p>{t("Cevap gelmeden sayfa kapandı ya da yenilendi.")}</p>
            )}
            {answer && <Reply answer={answer} />}
          </div>
          <div className="buttons">
            {!isWaiting && (selected.error || !answer) && askAgain(t("Tekrar sor"))}
            <button type="button" className="button" onClick={startNew}>
              {t("Yeni soru")}
            </button>
            <button
              type="button"
              className="button quiet"
              onClick={() => {
                actions.remove(selected.id);
                startNew();
              }}
            >
              {t("Bu soruyu sil")}
            </button>
          </div>
        </section>
      ) : (
        <div className="card examples">
          <h2>{t("Ne sorabilirsin?")}</h2>
          <p>{t("Bir soru seç, kutuya yazılsın. “Sor” demeden gönderilmez.")}</p>
          {EXAMPLE_QUESTIONS.map((example) => (
            <button
              key={example}
              type="button"
              className="button"
              onClick={() => {
                actions.setDraft(t(example));
                questionBox.current?.focus();
              }}
            >
              {t(example)}
            </button>
          ))}
        </div>
      )}
      {sources.length > 0 && (
        <section className="card">
          <Passages title={t("Kaynaklar")} passages={sources} />
        </section>
      )}
      {others.length > 0 && (
        <details key={selected?.id} className="card">
          <summary>
            {t("Aramada çıkan diğer parçalar ({count})", { count: others.length })}
          </summary>
          <Passages passages={others} />
        </details>
      )}
      <Warning />
    </Page>
  );
}

function stateOf(question: Question, running: Question | null): string | null {
  if (question === running) return t("Cevap bekleniyor");
  if (!question.answer) return t("Cevap gelmedi");
  return question.answer.found ? null : t("Bulunamadı");
}

/** The real progress is unknown, so only the time is shown. */
function Waiting({ since }: { since: string }) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const seconds = Math.max(0, Math.floor((now - Date.parse(since)) / 1000));
  return (
    <div className="waiting">
      <div className="progress" aria-hidden="true" />
      <p>
        <strong role="status">{t("Kaynaklarda aranıyor, cevap hazırlanıyor")}</strong>{" "}
        <span aria-hidden="true">{t("{count} saniye", { count: seconds })}</span>
      </p>
      {seconds >= SLOW_SECONDS && (
        <p>{t("Uygulama yeni açıldıysa ilk cevap bir dakika sürebilir.")}</p>
      )}
      <p className="muted">{t("Başka sayfaya geçebilirsin, cevap burada bekler.")}</p>
    </div>
  );
}

function Reply({ answer }: { answer: Answer }) {
  return (
    <>
      {answer.fake_model && (
        <p className="notice">
          <ExampleTag />{" "}
          {t(
            "API anahtarı yok, cevap sahte modelden geliyor. Aşağıdaki kaynak parçaları gerçek aramanın sonucu.",
          )}
        </p>
      )}
      <p className="answer">
        {answer.found ? withoutCitations(answer.answer ?? "") : t("Bunu kayıtlı kaynaklarda bulamadım.")}
      </p>
      {answer.conflicts.length > 0 && (
        <div className="notice conflicts">
          <h3>{t("Kaynaklar farklı söylüyor olabilir")}</h3>
          {answer.conflicts.map((conflict, i) => (
            <p key={i}>
              {t("{program}, {label}. Onaylı değer: {approved}. Sayfada ise şu yazıyor:", {
                program: conflict.program,
                label: conflict.label,
                approved: conflict.approved,
              })}{" "}
              <span lang="de">“{conflict.sentence}”</span>
            </p>
          ))}
          <p>{t("Hangisinin geçerli olduğunu resmi sayfadan kontrol et.")}</p>
        </div>
      )}
    </>
  );
}

function Passages({ title, passages }: { title?: string; passages: Answer["passages"] }) {
  return (
    <>
      {title && <h3>{title}</h3>}
      {passages.map((passage) => (
        <div key={passage.number} className="passage">
          <p>
            {passage.is_example && <ExampleTag />} {passage.university}
            {passage.program && `, ${passage.program}`}
            <small>
              {[passage.heading.replace(/,$/, ""), passage.page && t("sayfa {page}", { page: passage.page })]
                .filter(Boolean)
                .join(", ")}
            </small>
          </p>
          {passage.value_text && (
            <p className="approved">{t("Onaylı değer: {value}", { value: passage.value_text })}</p>
          )}
          <Source
            quote={passage.content}
            url={passage.url}
            page={passage.page}
            date={passage.fetched_at}
          />
        </div>
      ))}
    </>
  );
}
