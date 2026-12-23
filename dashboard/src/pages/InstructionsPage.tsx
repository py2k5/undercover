import { getInstructions } from "../api";
import { Wording } from "../components/Wording";
import { useApi } from "../useApi";

export function InstructionsPage() {
  const { data, error } = useApi(getInstructions);
  return (
    <>
      <title>Agent instructions | UnderCover</title>
      <h1>Agent instructions</h1>
      <p>
        This is what the UnderCover Agent is told before each claim, word for
        word. It is read only.
      </p>
      {error && <p role="alert">{error}</p>}
      {data && (
        <section className="panel instructions" aria-label="Instructions">
          <Wording text={data.text} />
        </section>
      )}
    </>
  );
}
