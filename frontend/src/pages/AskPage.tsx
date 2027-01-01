import { useRef, useState, type FormEvent } from "react";
import { api, type Answer } from "../api";
import { ExampleTag, Page, showDetail, Source, Warning } from "../ui";

const EXAMPLE_QUESTIONS = [
  "UTN AI & Robotics için IELTS en az kaç olmalı?",
  "Würzburg Informatik için VPD gerekiyor mu?",
  "FAU Artificial Intelligence için öğrenim ücreti var mı?",
];

export function AskPage() {
  const questionBox = useRef<HTMLTextAreaElement>(null);
  const [question, setQuestion] = useState("");
  const [asked, setAsked] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setAnswer(null);
    setAsked(question);
    showDetail();
    try {
      setAnswer(await api.ask(question));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }

  const shown = (p: Answer["passages"][number]) =>
    p.cited || answer?.conflicts.some((c) => c.passage === p.number);
  const sources = answer?.passages.filter(shown) ?? [];
  const others = answer?.passages.filter((p) => !shown(p)) ?? [];

  return (
    <Page
      left={
        <>
          <h1>Soru sor</h1>
          <p className="lead">Cevap yalnızca kayıtlı sayfalardan gelir. Kaynakta yoksa “bulamadım” der.</p>
          <form onSubmit={submit} className="ask">
            <label htmlFor="question">Sorun</label>
            <textarea
              id="question"
              ref={questionBox}
              rows={4}
              required
              minLength={3}
              maxLength={500}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button type="submit" className="button primary" disabled={loading}>
              Sor
            </button>
          </form>
          <p className="muted">
            Sorun bir dil modeline gönderilebilir. Adını, öğrenci numaranı veya notlarını yazma.
          </p>
        </>
      }
    >
      {!asked && (
        <div className="card examples">
          <h2>Ne sorabilirsin?</h2>
          <p>Bir soru seç, kutuya yazılsın. “Sor” demeden gönderilmez.</p>
          {EXAMPLE_QUESTIONS.map((example) => (
            <button
              key={example}
              type="button"
              className="button"
              onClick={() => {
                setQuestion(example);
                questionBox.current?.focus();
              }}
            >
              {example}
            </button>
          ))}
        </div>
      )}
      <div aria-live="polite" className={asked ? "card reply" : undefined}>
        {asked && <h2 className="asked">{asked}</h2>}
        {loading && <p>Aranıyor. Uygulama yeni açıldıysa ilk cevap bir dakika sürebilir.</p>}
        {error && <p role="alert">{error}</p>}
        {answer && (
          <>
            {answer.fake_model && (
              <p className="notice">
                <ExampleTag /> API anahtarı yok, cevap sahte modelden geliyor. Aşağıdaki kaynak
                parçaları gerçek aramanın sonucu.
              </p>
            )}
            <p className="answer">
              {answer.found ? answer.answer : "Bunu kayıtlı kaynaklarda bulamadım."}
            </p>
            {answer.removed_claims > 0 && (
              <p className="notice">
                Cevaptan {answer.removed_claims} cümle çıkarıldı. Ya kaynağı yazmıyordu ya da
                içindeki sayı veya tarih, gösterdiği kaynakta geçmiyordu.
              </p>
            )}
            {answer.conflicts.length > 0 && (
              <div className="notice conflicts">
                <h3>Kaynaklar farklı söylüyor olabilir</h3>
                {answer.conflicts.map((conflict, i) => (
                  <p key={i}>
                    {conflict.program}, {conflict.label}. Onaylı değer: {conflict.approved}.
                    Sayfada ise şu yazıyor: <span lang="de">“{conflict.sentence}”</span> [
                    {conflict.passage}]
                  </p>
                ))}
                <p>Hangisinin geçerli olduğunu resmi sayfadan kontrol et.</p>
              </div>
            )}
          </>
        )}
      </div>
      {sources.length > 0 && (
        <section className="card">
          <Passages title="Kaynaklar" passages={sources} />
        </section>
      )}
      {others.length > 0 && (
        <details className="card">
          <summary>Aramada çıkan diğer parçalar ({others.length})</summary>
          <Passages passages={others} />
        </details>
      )}
      <Warning />
    </Page>
  );
}

function Passages({ title, passages }: { title?: string; passages: Answer["passages"] }) {
  return (
    <>
      {title && <h3>{title}</h3>}
      {passages.map((passage) => (
        <div key={passage.number} className="passage">
          <p>
            [{passage.number}] {passage.is_example && <ExampleTag />} {passage.university}
            {passage.program && `, ${passage.program}`}
            <small>
              {[passage.heading.replace(/,$/, ""), passage.page && `sayfa ${passage.page}`]
                .filter(Boolean)
                .join(", ")}
            </small>
          </p>
          {passage.value_text && <p className="approved">Onaylı değer: {passage.value_text}</p>}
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
