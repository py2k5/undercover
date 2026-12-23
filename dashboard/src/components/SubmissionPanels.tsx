import type { Claim } from "../api";
import { formatMoney, formatName } from "../format";
import { Panel } from "./Panel";

/** What the customer sent: their story, the items and the documents. */
export function SubmissionPanels({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <>
      <Panel title="Story">
        <p>{claim.story}</p>
      </Panel>
      <Panel title="Items claimed">
        <table className="items">
          <thead>
            <tr>
              <th>Item</th>
              <th>Category</th>
              <th className="amount">Amount</th>
            </tr>
          </thead>
          <tbody>
            {claim.items.map((item) => (
              <tr key={item.description}>
                <td>{item.description}</td>
                <td>{formatName(item.category)}</td>
                <td className="amount">{formatMoney(item.amount)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th colSpan={2}>Total</th>
              <td className="amount">{formatMoney(claim.amount_claimed)}</td>
            </tr>
          </tfoot>
        </table>
      </Panel>
      <Panel title="Documents">
        <ul className="plain">
          {claim.documents.map((document) => (
            <li key={document.name} className="inset">
              <h3>{document.name}</h3>
              <p>{document.content}</p>
            </li>
          ))}
        </ul>
      </Panel>
    </>
  );
}
