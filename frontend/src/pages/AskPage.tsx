import { useState, type FormEvent } from "react";
import { api, type Answer } from "../api";
import { ExampleTag, Page, Source, Warning } from "../ui";

export function AskPage() {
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
    try {
      setAnswer(await api.ask(question));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }

  const cited = answer?.passages.filter((p) => p.cited) ?? [];
  const others = answer?.passages.filter((p) => !p.cited) ?? [];

  return (
    <Page
      left={
        <>
          <h1>Soru sor</h1>
          <p>Cevap yalnızca kayıtlı sayfalardan gelir. Kaynakta yoksa “bulamadım” der.</p>
          <form onSubmit={submit} className="ask">
            <label htmlFor="question">Sorun</label>
            <textarea
              id="question"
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
          <p className="foot">
            Sorun bir dil modeline gönderilebilir. Adını, öğrenci numaranı veya notlarını yazma.
          </p>
        </>
      }
    >
      <Warning />
      <div aria-live="polite" className="reply">
        {asked && <h2>{asked}</h2>}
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
          </>
        )}
      </div>
      {cited.length > 0 && <Passages title="Kaynaklar" passages={cited} />}
      {others.length > 0 && (
        <details>
          <summary>Aramada çıkan diğer parçalar ({others.length})</summary>
          <Passages passages={others} />
        </details>
      )}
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
