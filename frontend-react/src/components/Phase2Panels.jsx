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

/** Churn prediction: who is likely to place no order in the next 90 days. */
export function ChurnPanel() {
  const churn = useEndpoint("churn");
  return (
    <Panel title="Customer churn prediction" hint="Online Retail II · next 90 days">
      <Async endpoint={churn} what="the churn results">
        {(data) => {
          const bestAuc = Math.max(...data.models.map((m) => m.AUC));
          return (
            <>
              <p className="footnote" style={{ marginBottom: 14 }}>
                {data.question} {data.evaluation}
              </p>

              <h3 style={{ margin: "0 0 8px" }}>Model comparison</h3>
              <table>
                <thead>
                  <tr>
                    <th>Model</th>
                    <th className="num">AUC</th>
                    <th className="num">Precision</th>
                    <th className="num">Recall</th>
                    <th className="num">F1</th>
                  </tr>
                </thead>
                <tbody>
                  {data.models.map((m) => (
                    <tr key={m.model} style={m.AUC === bestAuc ? { fontWeight: 700 } : undefined}>
                      <td>{m.model}{m.AUC === bestAuc ? " (best)" : ""}</td>
                      <td className="num">{m.AUC.toFixed(3)}</td>
                      <td className="num">{m.precision.toFixed(3)}</td>
                      <td className="num">{m.recall.toFixed(3)}</td>
                      <td className="num">{m.F1.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <h3 style={{ margin: "20px 0 8px" }}>Customers by churn risk ({fmt(data.customers_scored)} scored)</h3>
              <table>
                <thead>
                  <tr>
                    <th>Risk band</th>
                    <th className="num">Customers</th>
                    <th className="num">Share</th>
                    <th className="num">Lifetime spend</th>
                  </tr>
                </thead>
                <tbody>
                  {data.risk_bands.map((b) => (
                    <tr key={b.band}>
                      <td>{b.band}</td>
                      <td className="num">{fmt(b.customers)}</td>
                      <td className="num">{b.share_pct}%</td>
                      <td className="num">{gbp(b.total_spend_gbp)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <h3 style={{ margin: "20px 0 8px" }}>Highest-value customers at risk</h3>
              <table>
                <thead>
                  <tr>
                    <th>Customer</th>
                    <th className="num">Churn probability</th>
                    <th className="num">Days since last order</th>
                    <th className="num">Orders</th>
                    <th className="num">Lifetime spend</th>
                  </tr>
                </thead>
                <tbody>
                  {data.top_at_risk_customers.map((c) => (
                    <tr key={c.customer_id}>
                      <td>{c.customer_id}</td>
                      <td className="num">{(c.churn_probability * 100).toFixed(0)}%</td>
                      <td className="num">{c.days_since_last_order}</td>
                      <td className="num">{c.orders}</td>
                      <td className="num">{gbp(c.total_spend_gbp)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="footnote" style={{ marginTop: 14 }}>
                AUC measures how well customers are ranked by risk (0.5 is random). Over half of customers in this dataset
                do not return within 90 days, so risk bands are relative; use the list above to prioritise win-back offers.
              </p>
            </>
          );
        }}
      </Async>
    </Panel>
  );
}

/** Walmart per-store weekly forecasting: model comparison and the easiest / hardest stores. */
export function WalmartStoresPanel() {
  const ws = useEndpoint("walmartStores");
  return (
    <Panel title="Walmart forecasting by store" hint={`45 stores · last 26 weeks held out · lower error is better`}>
      <Async endpoint={ws} what="the per-store Walmart results">
        {(data) => {
          const bestWape = Math.min(...data.models.map((m) => m.WAPE_pct));
          const storeTable = (title, rows) => (
            <div style={{ flex: 1, minWidth: 260 }}>
              <h3 style={{ margin: "0 0 8px" }}>{title}</h3>
              <table>
                <thead>
                  <tr>
                    <th>Store</th>
                    <th className="num">Baseline error</th>
                    <th className="num">Best model error</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.store_id}>
                      <td>Store {r.store_id}</td>
                      <td className="num">{r.baseline_mape_pct.toFixed(2)}%</td>
                      <td className="num">{r.best_model_mape_pct.toFixed(2)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
          return (
            <>
              <p className="footnote" style={{ marginBottom: 14 }}>{data.summary}</p>
              <table>
                <thead>
                  <tr>
                    <th>Model</th>
                    <th className="num">Total error (WAPE)</th>
                    <th className="num">Typical store error</th>
                    <th className="num">All-store total R²</th>
                    <th className="num">Stores beating baseline</th>
                  </tr>
                </thead>
                <tbody>
                  {data.models.map((m) => (
                    <tr key={m.model} style={m.WAPE_pct === bestWape ? { fontWeight: 700 } : undefined}>
                      <td>{m.model}{m.WAPE_pct === bestWape ? " (best)" : ""}</td>
                      <td className="num">{m.WAPE_pct.toFixed(2)}%</td>
                      <td className="num">{m.median_store_MAPE_pct.toFixed(2)}%</td>
                      <td className="num">{m.chain_total_R2.toFixed(3)}</td>
                      <td className="num">{m.stores_better_than_naive} of {data.stores}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div style={{ display: "flex", gap: 24, flexWrap: "wrap", marginTop: 20 }}>
                {storeTable("Easiest stores to forecast", data.easiest_stores)}
                {storeTable("Hardest stores to forecast", data.hardest_stores)}
              </div>
              <p className="footnote" style={{ marginTop: 14 }}>
                The growth-adjusted baseline helps most stores but is worse for a few whose recent growth was unusual.
                The test period contains only one holiday week per store, so holiday effects are only lightly tested.
              </p>
            </>
          );
        }}
      </Async>
    </Panel>
  );
}