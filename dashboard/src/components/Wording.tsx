import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

/** Shows Markdown text, one heading level down so the page keeps its own title. */
export function Wording({ text }: Readonly<{ text: string }>) {
  return (
    <div className="wording">
      <Markdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => <h2>{children}</h2>,
          h2: ({ children }) => <h3>{children}</h3>,
          table: ({ children }) => (
            <div className="scroll">
              <table>{children}</table>
            </div>
          ),
        }}
      >
        {text}
      </Markdown>
    </div>
  );
}
