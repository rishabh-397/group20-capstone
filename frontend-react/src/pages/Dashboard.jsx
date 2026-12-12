import { useEndpoint } from "../api/DataProvider.jsx";
import { Async, Empty } from "../components/States.jsx";
import KpiBand from "../components/KpiBand.jsx";
import Panel from "../components/Panel.jsx";
import ColumnChart from "../components/charts/ColumnChart.jsx";
import Donut from "../components/charts/Donut.jsx";
import { categorySeries, kpiFields, segmentSeries } from "../lib/selectors.js";
import { count, money, moneyExact, pct } from "../lib/format.js";

const SYM = { INR: "₹", GBP: "£", USD: "$" };
const DONUT_COLORS = ["#22857a", "#3b6fe6", "#2d4a96", "#e3a72f", "#8a5cc2"];
const compact = (v) => (v >= 1e6 ? `${(v / 1e6).toFixed(2)}M` : count(Math.round(v)));
const cm = (v, sym) => `${sym}${compact(v)}`;
const curOf = (text) => SYM[(String(text || "").match(/\((\w{3})\)/) || [])[1]] || "";
const years = (s) => `${String(s.first_date || "").slice(0, 4)}–${String(s.last_date || "").slice(0, 4)}`;

function DonutCard({ title, hint, series, fmt = count }) {
  const colored = series.map((s, i) => ({ ...s, color: DONUT_COLORS[i % DONUT_COLORS.length] }));
  return (
    <Panel title={title} hint={hint} flush>
      <div className="donut-wrap">
        <Donut series={colored} size={200} />
        <div style={{ flex: 1, minWidth: 200 }}>
          {colored.map((s) => (
            <div key={s.name} className="seg-row">
              <span className="swatch" style={{ background: s.color }} />
              <span style={{ flex: 1 }}>{s.name}</span>
              <b>{fmt(s.value)}</b>
            </div>
          ))}
        </div>
      </div>
    </Panel>
  );
}

function SectionTitle({ title, sub }) {
  return (
    <div style={{ margin: "32px 0 14px" }}>
      <h3 style={{ margin: 0 }}>{title}</h3>
      <p style={{ margin: "4px 0 0", opacity: 0.7, fontSize: 14 }}>{sub}</p>
    </div>
  );
}

export default function Dashboard() {
  const kpis = useEndpoint("kpis");
  const sales = useEndpoint("salesOverview");
  const seg = useEndpoint("segmentation");
  const sources = useEndpoint("sources");
  const churn = useEndpoint("churn");
  const rfm = useEndpoint("rfm");
  const fs = useEndpoint("forecastSources");
  const ws = useEndpoint("walmartStores");

  return (
    <>
      <div className="dashboard-intro">
        <h2>Business Sales Forecasting, Transaction Segmentation &amp; Business Insights Using Data Science</h2>
        <p>
          Integrated platform for sales analysis, transaction segmentation, and forecasting.
          <br />
          Includes discount–margin analysis, statistical validation, interactive insights, and business recommendations.
        </p>
      </div>
      <SectionTitle title="Sales and segmentation · original dataset" sub="Sales by category and the discount–margin transaction segments, in rupees (₹)." />
      <div className="grid two">
        <Panel title="Sales by category" hint={sales.status === "demo" ? "top 8 · sample" : "top 8"} flush>
          <Async endpoint={sales} what="the sales overview">
            {(data) => {
              const cat = categorySeries(data);
              if (!cat.length) return <Empty>Category breakdown not present in the sales response.</Empty>;
              return <ColumnChart series={cat.slice(0, 8)} height={360} />;
            }}
          </Async>
        </Panel>

        <Panel title="Transaction segments" hint={seg.status === "demo" ? "sample" : "from clustering"} flush>
          <Async endpoint={seg} what="segmentation">
            {(data) => {
              const segs = segmentSeries(data);
              if (!segs.length) return <Empty>No segments returned.</Empty>;
              return (
                <div className="donut-wrap">
                  <Donut series={segs} size={220} />
                  <div style={{ flex: 1, minWidth: 200 }}>
                    {segs.map((s) => (
                      <div key={s.name} className="seg-row">
                        <span className="swatch" style={{ background: s.color }} />
                        <span style={{ flex: 1 }}>{s.name}</span>
                        <b>{count(s.value)}</b>
                      </div>
                    ))}
                  </div>
                </div>
              );
            }}
          </Async>
        </Panel>
      </div>

      <SectionTitle title="Dataset overview" sub="How records, customers, churn risk and store forecasts are distributed across the three data sources." />
      <div className="grid two">
        <Async endpoint={sources} what="the data sources">
          {(data) => {
            const list = data.sources ?? data;
            const short = (n) => n.replace(/ \(.*\)/, "");
            return (
              <DonutCard
                title="Records by dataset"
                hint="orders, invoices, store-weeks"
                series={list.map((s) => ({ name: short(s.name), value: s.rows }))}
              />
            );
          }}
        </Async>
        <Async endpoint={rfm} what="the RFM segments">
          {(data) => (
            <DonutCard
              title="Online Retail II · customers by segment"
              hint="RFM, 5,878 customers"
              series={(data.segments || []).map((s) => ({ name: s.segment_name, value: s.customers }))}
            />
          )}
        </Async>
        <Async endpoint={rfm} what="the RFM segments">
          {(data) => (
            <DonutCard
              title="Online Retail II · spend by segment"
              hint="£ GBP"
              fmt={(v) => cm(v, "£")}
              series={(data.segments || []).map((s) => ({ name: s.segment_name, value: s.total_spend_gbp }))}
            />
          )}
        </Async>
        <Async endpoint={churn} what="the churn model">
          {(data) => (
            <DonutCard
              title="Online Retail II · churn risk"
              hint="customers by risk band"
              series={(data.risk_bands || []).map((b) => ({ name: b.band.replace(/ \(.*\)/, ""), value: b.customers }))}
            />
          )}
        </Async>
        <Async endpoint={ws} what="the Walmart store forecasts">
          {(data) => {
            const m = (data.models || []).find((x) => x.model.startsWith("Naive x")) || {};
            const better = m.stores_better_than_naive ?? 0;
            return (
              <DonutCard
                title="Walmart · store forecasts"
                hint={`${data.stores} stores, last ${data.holdout_weeks} weeks tested`}
                series={[
                  { name: "Better than plain baseline", value: better },
                  { name: "Same or worse", value: data.stores - better },
                ]}
              />
            );
          }}
        </Async>
      </div>

      <SectionTitle title="Sales performance · original dataset (₹)" sub="Core business figures from the 100,000 orders in the Group 20 dataset." />
      <Async endpoint={kpis} what="the KPIs">
        {(data) => {
          const k = kpiFields(data);
          return (
            <KpiBand
              items={[
                {
                  label: "Total sales",
                  value: money(k.totalSales),
                  meta: Number.isFinite(k.totalSales) ? moneyExact(k.totalSales) : "field not found in response",
                },
                { label: "Transactions", value: count(k.totalTransactions), meta: "records in the dataset" },
                {
                  label: "Total profit",
                  value: money(k.totalProfit),
                  meta: Number.isFinite(k.margin) ? `${pct(k.margin)} margin` : "",
                },
                { label: "Average order value", value: money(k.aov), meta: "sales ÷ transactions" },
                {
                  label: "Leading category",
                  value: k.topCategory ?? "—",
                  text: true,
                  meta: `Leading region: ${k.topRegion ?? "—"}`,
                },
              ]}
            />
          );
        }}
      </Async>

      <SectionTitle title="Data sources" sub="Public datasets added in Phase 2: Online Retail II (UCI) and Walmart weekly sales (Kaggle)." />
      <Async endpoint={sources} what="the data sources">
        {(data) => {
          const list = data.sources ?? data;
          const retail = list.find((s) => s.name.includes("Online Retail")) || {};
          const wm = list.find((s) => s.name.includes("Walmart")) || {};
          return (
            <KpiBand
              items={[
                { label: "Online Retail II invoices", value: count(retail.rows), meta: `${SYM[retail.currency] || ""} ${retail.currency} · ${years(retail)}` },
                { label: "Online Retail II customers", value: count(retail.entities), meta: "repeat buyers" },
                { label: "Walmart store-weeks", value: count(wm.rows), meta: `${SYM[wm.currency] || ""} ${wm.currency} · ${years(wm)}` },
                { label: "Walmart stores", value: count(wm.entities), meta: "weekly sales per store" },
              ]}
            />
          );
        }}
      </Async>

      <SectionTitle title="Customer value segmentation" sub="RFM analysis of Online Retail II customers, with spend in pounds (£)." />
      <Async endpoint={rfm} what="the RFM segments">
        {(data) => {
          const segs = data.segments || [];
          const get = (name) => segs.find((s) => s.segment_name.startsWith(name)) || {};
          const champ = get("Champions");
          const risk = get("At-risk");
          const lapsed = get("Lapsed");
          const total = segs.reduce((a, s) => a + (s.total_spend_gbp || 0), 0);
          return (
            <KpiBand
              items={[
                { label: "Total spend", value: cm(total, "£"), meta: `${count(data.total_customers)} customers` },
                { label: "Champions", value: count(champ.customers), meta: `${champ.customer_share_pct}% of customers` },
                { label: "Champions' spend", value: cm(champ.total_spend_gbp, "£"), meta: `${champ.spend_share_pct}% of all spend` },
                { label: "At-risk regulars", value: count(risk.customers), meta: `${risk.customer_share_pct}% · last order ~${Math.round(risk.avg_recency_days)} days ago` },
                { label: "Lapsed customers", value: count(lapsed.customers), meta: `${lapsed.customer_share_pct}% of customers, ${lapsed.spend_share_pct}% of spend` },
              ]}
            />
          );
        }}
      </Async>

      <SectionTitle title="Customer retention and churn risk" sub="A gradient boosting model scored against a simple 90-day inactivity rule." />
      <Async endpoint={churn} what="the churn model">
        {(data) => {
          const bands = data.risk_bands || [];
          const high = bands.find((b) => b.band.startsWith("High")) || {};
          const total = bands.reduce((a, b) => a + (b.total_spend_gbp || 0), 0);
          const gb = (data.models || []).find((m) => m.model === "Gradient Boosting") || {};
          const rule = (data.models || []).find((m) => m.model.startsWith("Rule")) || {};
          return (
            <KpiBand
              items={[
                { label: "Customers scored", value: count(data.customers_scored), meta: "Online Retail II" },
                { label: "High-risk customers", value: count(high.customers), meta: `${high.share_pct}% of customers` },
                { label: "High-risk spend", value: cm(high.total_spend_gbp, "£"), meta: `${total ? Math.round((high.total_spend_gbp / total) * 100) : 0}% of lifetime spend` },
                { label: "Churn model AUC", value: String(gb.AUC), meta: `simple 90-day rule: ${rule.AUC}` },
              ]}
            />
          );
        }}
      </Async>

      <SectionTitle title="Weekly demand forecasting" sub="Best model for each dataset, tested on the last 26 weeks that the models never saw. Walmart in dollars ($), Online Retail II in pounds (£)." />
      <Async endpoint={fs} what="the weekly forecasts">
        {(data) => {
          const rows = data.results || [];
          const best = (word) => {
            const r = rows.filter((x) => x.dataset.includes(word));
            return r.reduce((a, b) => (b.mape_pct < a.mape_pct ? b : a), r[0] || {});
          };
          const wm = best("Walmart");
          const rt = best("Online Retail");
          const nm = (m) => String(m.model || "").split(" (")[0];
          return (
            <KpiBand
              items={[
                { label: "Walmart forecast error", value: `${wm.mape_pct}%`, meta: `${nm(wm)} · R² ${wm.r2}` },
                { label: "Walmart average weekly miss", value: cm(wm.mae, curOf(wm.dataset)), meta: "USD per week, best model" },
                { label: "Online Retail II forecast error", value: `${rt.mape_pct}%`, meta: `${nm(rt)} · R² ${rt.r2}` },
                { label: "Online Retail II average weekly miss", value: cm(rt.mae, curOf(rt.dataset)), meta: "GBP per week, best model" },
                { label: "Weeks held out for testing", value: String(data.holdout_weeks), meta: "never seen by the models" },
              ]}
            />
          );
        }}
      </Async>
    </>
  );
}