import { useEffect, useState } from "react";
import { fetchJSON } from "../api/client.js";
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

export function GuidePanel() {
  const [q, setQ] = useState("");
  const [res, setRes] = useState(null);
  const [ov, setOv] = useState(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    fetchJSON("/phase2/guide/overview").then(setOv).catch((e) => setErr(e.message));
  }, []);

  const ask = (text) => {
    setQ(text);
    setErr("");
    fetchJSON("/phase2/guide?q=" + encodeURIComponent(text))
      .then(setRes)
      .catch((e) => setErr(e.message));
  };

  const box = { border: "1px solid rgba(128,128,128,0.35)", borderRadius: 8, padding: 12, marginTop: 10 };
  const chip = { border: "1px solid rgba(128,128,128,0.5)", borderRadius: 16, padding: "4px 10px",
                 background: "transparent", color: "inherit", cursor: "pointer", marginRight: 6, marginBottom: 6 };
  const cell = { padding: "6px 12px", textAlign: "left", whiteSpace: "nowrap" };

  return (
    <section style={{ marginTop: 24 }}>
      <h2>Project Guide</h2>
      <p style={{ opacity: 0.75 }}>
        Ask about any dataset, feature or method. Answers come from a knowledge base written by the team.
      </p>
      <form onSubmit={(e) => { e.preventDefault(); ask(q); }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. What is RFM?"
               style={{ width: "70%", padding: 8 }} />
        <button type="submit" style={{ ...chip, marginLeft: 8 }}>Ask</button>
      </form>
      <div style={{ marginTop: 10 }}>
        {(ov?.suggestions || []).map((s) => (
          <button key={s} style={chip} onClick={() => ask(s)}>{s}</button>
        ))}
      </div>
      {err && <p>Could not load the guide: {err}</p>}
      {res && res.results.length === 0 && <p>No match found. Try another word, for example "churn" or "Walmart".</p>}
      {res && res.results.map((r) => (
        <div key={r.id} style={box}>
          <strong>{r.title}</strong> <span style={{ opacity: 0.6 }}>· {r.category}</span>
          <p style={{ margin: "6px 0 0" }}>{r.answer}</p>
        </div>
      ))}
      {ov && (
        <div style={{ marginTop: 18, overflowX: "auto" }}>
          <h3>Which dataset feeds which feature</h3>
          <table style={{ borderCollapse: "collapse" }}>
            <thead>
              <tr>
                <th style={cell}>Feature</th>
                {ov.matrix.columns.map((c) => <th key={c} style={cell}>{c}</th>)}
              </tr>
            </thead>
            <tbody>
              {ov.matrix.rows.map((r) => (
                <tr key={r.feature}>
                  <td style={cell}>{r.feature}</td>
                  {r.uses.map((u, i) => <td key={i} style={cell}>{u ? "✓" : "–"}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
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
                    <th className="num">Risk score</th>
                    <th className="num">Days since last order</th>
                    <th className="num">Orders</th>
                    <th className="num">Lifetime spend</th>
                  </tr>
                </thead>
                <tbody>
                  {data.top_at_risk_customers.map((c) => (
                    <tr key={c.customer_id}>
                      <td>{c.customer_id}</td>
                      <td className="num">{Number(c.churn_probability).toFixed(2)}</td>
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

const SYMBOL = { INR: "₹", GBP: "£", USD: "$" };
const cur = (v, c) => (SYMBOL[c] || "") + Math.round(Number(v)).toLocaleString(c === "INR" ? "en-IN" : "en-GB");

/** Unusual weeks and orders, same detection method on all three datasets. */
export function AnomalyPanel() {
  const an = useEndpoint("anomalies");
  const [tab, setTab] = useState("online_retail");
  return (
    <Panel title="Unusual weeks and orders" hint="automatic detection · same method on all three datasets">
      <Async endpoint={an} what="the anomaly results">
        {(data) => {
          const ds = data.datasets.find((d) => d.key === tab) || data.datasets[0];
          return (
            <>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 14 }}>
                {data.datasets.map((d) => (
                  <button key={d.key} type="button" className="btn" disabled={d.key === ds.key} onClick={() => setTab(d.key)}>
                    {d.name}
                  </button>
                ))}
              </div>
              <p className="footnote" style={{ marginBottom: 14 }}>{data.method}</p>
              <h3 style={{ margin: "0 0 8px" }}>{ds.flagged} of {ds.weeks} weeks flagged as unusual</h3>

              {ds.top_anomalies.length ? (
                <table>
                  <thead>
                    <tr>
                      <th style={{ whiteSpace: "nowrap" }}>Week ending</th>
                      <th className="num" style={{ paddingLeft: 20 }}>Actual</th>
                      <th className="num" style={{ paddingLeft: 20 }}>Expected</th>
                      <th className="num" style={{ paddingLeft: 20, whiteSpace: "nowrap" }}>vs normal</th>
                      <th style={{ paddingLeft: 20 }}>Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {ds.top_anomalies.map((a) => (
                      <tr key={a.week}>
                        <td style={{ whiteSpace: "nowrap" }}>{a.week}</td>
                        <td className="num" style={{ paddingLeft: 20 }}>{cur(a.actual, ds.currency)}</td>
                        <td className="num" style={{ paddingLeft: 20 }}>{cur(a.expected, ds.currency)}</td>
                        <td className="num" style={{ paddingLeft: 20, whiteSpace: "nowrap" }}>{a.ratio === null ? "n/a" : `${a.ratio}x`}</td>
                        <td style={{ paddingLeft: 20 }}>{a.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="footnote">
                  No week stands out in this dataset: weekly sales are very even, so there is nothing unusual to report.
                </p>
              )}

              {ds.key === "walmart" && (
                <>
                  <h3 style={{ margin: "20px 0 8px" }}>Stores with the most unusual weeks</h3>
                  <table>
                    <thead>
                      <tr>
                        <th>Store</th>
                        <th className="num">Flagged weeks</th>
                        <th className="num">of which holiday weeks</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.walmart_stores.map((s) => (
                        <tr key={s.store_id}>
                          <td>Store {s.store_id}</td>
                          <td className="num">{s.flagged_weeks}</td>
                          <td className="num">{s.flagged_holiday_weeks}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="footnote" style={{ marginTop: 14 }}>
                    Chain level: {data.walmart_holiday_check.flagged_weeks_that_are_holiday_weeks} of the{" "}
                    {data.walmart_holiday_check.flagged_weeks_total} flagged weeks carry the data's holiday flag
                    ({data.walmart_holiday_check.holiday_weeks} holiday weeks in total).
                  </p>
                </>
              )}

              {ds.key === "original" && (
                <>
                  <h3 style={{ margin: "20px 0 8px" }}>Most unusual orders ({fmt(data.orders.checked)} checked)</h3>
                  <table>
                    <thead>
                      <tr>
                        <th>Order</th>
                        <th>Date</th>
                        <th className="num">Sales</th>
                        <th className="num">Discount</th>
                        <th className="num">Margin</th>
                        <th className="num">Quantity</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.orders.top.map((o) => (
                        <tr key={o.order_id}>
                          <td>{o.order_id}</td>
                          <td>{o.order_date}</td>
                          <td className="num">{cur(o.sales, "INR")}</td>
                          <td className="num">{o.discount_pct}%</td>
                          <td className="num">{o.margin_pct}%</td>
                          <td className="num">{o.quantity}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="footnote" style={{ marginTop: 14 }}>{data.orders.note}</p>
                </>
              )}
            </>
          );
        }}
      </Async>
    </Panel>
  );
}

/** Data quality checks for each dataset. */
export function QualityPanel() {
  const q = useEndpoint("quality");
  const [tab, setTab] = useState(0);
  return (
    <Panel title="Data quality" hint="checks run on every dataset before modelling">
      <Async endpoint={q} what="the data quality results">
        {(data) => {
          const ds = data.sources[tab] || data.sources[0];
          return (
            <>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 14 }}>
                {data.sources.map((s, i) => (
                  <button key={s.name} type="button" className="btn" disabled={i === tab} onClick={() => setTab(i)}>
                    {s.name}
                  </button>
                ))}
              </div>
              <p className="footnote" style={{ marginBottom: 14 }}>{data.note}</p>
              <table>
                <thead>
                  <tr>
                    <th>Check</th>
                    <th>Column</th>
                    <th className="num" style={{ paddingLeft: 20 }}>Result</th>
                    <th style={{ paddingLeft: 20 }}>Note</th>
                  </tr>
                </thead>
                <tbody>
                  {ds.checks.map((c, i) => (
                    <tr key={i}>
                      <td>{c.check}</td>
                      <td>{c.column}</td>
                      <td className="num" style={{ paddingLeft: 20 }}>{Number.isNaN(Number(c.value)) ? c.value : Number(c.value).toLocaleString("en-GB")}</td>
                      <td style={{ paddingLeft: 20 }}>{c.note}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          );
        }}
      </Async>
    </Panel>
  );
}