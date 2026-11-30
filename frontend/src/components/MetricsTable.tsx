/**
 * components/MetricsTable.tsx
 * ---------------------------
 * Shows the results of an analysis in two simple tables:
 * "Performance" and "Risk". Each row has a short explanation so
 * someone who isn't into finance can still understand the numbers.
 */

import type { Analysis } from "@/types/report";
import { colorClass, formatMoney, formatNumber, formatPercent } from "@/lib/format";

// one row = [name, formatted value, explanation, optional color class]
type Row = [string, string, string, string?];

// small helper component so we don't repeat the table markup twice
function MetricSection({ heading, rows }: { heading: string; rows: Row[] }) {
  return (
    <section>
      <h2>{heading}</h2>
      <table className="metrics-table">
        <tbody>
          {rows.map(([label, value, hint, tone]) => (
            <tr key={label}>
              <th>{label}</th>
              <td className={tone ?? ""}>{value}</td>
              <td className="muted">{hint}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export default function MetricsTable({ analysis }: { analysis: Analysis }) {
  const performanceRows: Row[] = [
    ["Total return", formatPercent(analysis.all_time_return, true), "Change from the first price to the latest price", colorClass(analysis.all_time_return)],
    ["CAGR", formatPercent(analysis.cagr), "Average yearly growth, compounded", colorClass(analysis.cagr)],
    ["Start price", formatMoney(analysis.start_price), `On ${analysis.data_start ?? "—"} (adjusted for splits & dividends)`],
    ["Latest price", formatMoney(analysis.end_price), `On ${analysis.data_end ?? "—"}`],
  ];

  const riskRows: Row[] = [
    ["Volatility", formatPercent(analysis.volatility), "How much the price bounces around per year"],
    ["Max drawdown", formatPercent(analysis.max_drawdown), "Worst drop from a peak to a low", "negative"],
    ["VaR (95%, 1-day)", formatPercent(analysis.var_95), "On 95% of days, the loss was smaller than this"],
    ["Sharpe ratio", formatNumber(analysis.sharpe_ratio), "Return per unit of risk (above 1 is good)"],
    [`Beta vs ${analysis.benchmark}`, formatNumber(analysis.beta), "1.0 = moves with the market, 2.0 = twice as much"],
  ];

  return (
    <>
      <MetricSection heading="Performance" rows={performanceRows} />
      <MetricSection heading="Risk" rows={riskRows} />
      <p className="muted">
        Based on {analysis.trading_days?.toLocaleString() ?? "—"} trading days of Yahoo Finance data.
      </p>
    </>
  );
}
