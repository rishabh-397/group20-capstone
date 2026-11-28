import { useEndpoint } from "../api/DataProvider.jsx";
import { Async } from "./States.jsx";
import Panel from "./Panel.jsx";

const fmt = (v) => Number(v).toLocaleString("en-IN");
const gbp = (v) => "£" + Math.round(Number(v)).toLocaleString("en-GB");

/** Which datasets feed the project, with their size, date range and currency. */
export function SourcesPanel() {
  const sources = useEndpoint("sources");
  return (
    <Panel title="Data sources" hint="3 sources, analysed separately">
      <Async endpoint={sources} what="the data sources">
        {(data) => (
          <>
            <table>
              <thead>
                <tr>
                  <th>Source</th>
                  <th className="num">Rows</th>
                  <th className="num">Customers / stores</th>
                  <th style={{ paddingLeft: 28 }}>Period</th>
                  <th>Currency</th>
                </tr>
              </thead>
              <tbody>
                {data.sources.map((s) => (
                  <tr key={s.name}>
                    <td>{s.name}</td>
                    <td className="num">{fmt(s.rows)} {s.grain}</td>
                    <td className="num">{fmt(s.entities)}</td>
                    <td style={{ paddingLeft: 28 }}>{s.first_date} to {s.last_date}</td>
                    <td>{s.currency}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="footnote" style={{ marginTop: 14 }}>
              The sources cover different years and currencies, so they are analysed separately and never added together.
            </p>
          </>
        )}
      </Async>
    </Panel>
  );
}

/** RFM (recency, frequency, monetary) segments for the Online Retail II customers. */
export function RfmPanel() {
  const rfm = useEndpoint("rfm");
  return (
    <Panel title="Customer segments by purchase behaviour (RFM)" hint="Online Retail II · repeat customers">
      <Async endpoint={rfm} what="the RFM segments">
        {(data) => {
          const top = [...data.segments].sort((a, b) => b.spend_share_pct - a.spend_share_pct)[0];
          return (
            <>
              <table>
                <thead>
                  <tr>
                    <th>Segment</th>
                    <th className="num">Customers</th>
                    <th className="num">Share of customers</th>
                    <th className="num">Days since last order</th>
                    <th className="num">Orders</th>
                    <th className="num">Avg spend</th>
                    <th className="num">Share of spend</th>
                  </tr>
                </thead>
                <tbody>
                  {data.segments.map((s) => (
                    <tr key={s.segment_name}>
                      <td>{s.segment_name}</td>
                      <td className="num">{fmt(s.customers)}</td>
                      <td className="num">{s.customer_share_pct}%</td>
                      <td className="num">{s.avg_recency_days}</td>
                      <td className="num">{s.avg_orders}</td>
                      <td className="num">{gbp(s.avg_spend_gbp)}</td>
                      <td className="num">{s.spend_share_pct}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="footnote" style={{ marginTop: 14 }}>
                {data.method}. {top.segment_name} are {top.customer_share_pct}% of the {fmt(data.total_customers)} customers
                but {top.spend_share_pct}% of total spend. Amounts are in {data.currency}.
              </p>
            </>
          );
        }}
      </Async>
    </Panel>
  );
}

/** Weekly forecast model comparison on the Walmart and Online Retail II series. */
export function WeeklyForecastPanel() {
  const fs = useEndpoint("forecastSources");
  return (
    <Panel title="Weekly forecasting on the new datasets" hint="last 26 weeks held out · lower MAPE is better">
      <Async endpoint={fs} what="the weekly model comparison">
        {(data) => {
          const names = [...new Set(data.results.map((r) => r.dataset))];
          return (
            <>
              {names.map((name) => {
                const rows = data.results.filter((r) => r.dataset === name);
                const best = Math.min(...rows.map((r) => r.mape_pct));
                return (
                  <div key={name} style={{ marginBottom: 18 }}>
                    <h3 style={{ margin: "0 0 8px" }}>{name}</h3>
                    <table>
                      <thead>
                        <tr>
                          <th>Model</th>
                          <th className="num">R²</th>
                          <th className="num">MAE</th>
                          <th className="num">MAPE</th>
                        </tr>
                      </thead>
                      <tbody>
                        {rows.map((r) => (
                          <tr key={r.model} style={r.mape_pct === best ? { fontWeight: 700 } : undefined}>
                            <td>{r.model}{r.mape_pct === best ? " (best)" : ""}</td>
                            <td className="num">{r.r2.toFixed(3)}</td>
                            <td className="num">{fmt(r.mae)}</td>
                            <td className="num">{r.mape_pct.toFixed(2)}%</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                );
              })}
              <p className="footnote">{data.note}</p>
            </>
          );
        }}
      </Async>
    </Panel>
  );
}