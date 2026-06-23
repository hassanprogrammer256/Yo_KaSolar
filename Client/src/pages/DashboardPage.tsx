import {
  Banknote,
  CircleDollarSign,
  PanelBottom,
  PlugZap,
  RefreshCw,
  Users,
  Wifi,
  WifiOff
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";
import Layout from "../components/Layout";
import StatCard from "../components/StatCard";
import { useDashboard } from "../hooks/useDashboard";

const UGX = new Intl.NumberFormat("en-UG", {
  style: "currency",
  currency: "UGX",
  maximumFractionDigits: 0
});

const PIE_COLORS = ["#16a34a", "#f59e0b", "#2563eb", "#7c3aed"];

function dateTime(value: string | null) {
  return value ? new Date(value).toLocaleString() : "Not reported";
}

export default function DashboardPage() {
  const { data, loading, socketConnected, error, refresh } = useDashboard();

  if (loading && !data) {
    return <div className="center-state">Loading solar dashboard…</div>;
  }

  const totals = data!.totals;
  const paymentData = [
    { name: "Earned", amount: totals.total_earnings },
    { name: "Pending", amount: totals.pending_payments },
    { name: "Expected", amount: totals.expected_earnings }
  ];
  console.log({data})

  return (
    <Layout title="Dashboard">
      <div className="dashboard-toolbar">
        <span className={socketConnected ? "live online" : "live offline"}>
          {socketConnected ? <Wifi size={15} /> : <WifiOff size={15} />}
          {socketConnected ? "Live" : "Offline"}
        </span>
        <button className="secondary-button" onClick={refresh}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {error && <div className="error-box">{error}</div>}

      <section className="stats-grid">
        <StatCard icon={PanelBottom} title="Solar Units" value={totals.solars} helper={`${totals.connected} connected`} />
        <StatCard icon={Users} title="Customers" value={totals.customers} helper="Registered customers" />
        <StatCard icon={PlugZap} title="Connected" value={totals.connected} helper={`${totals.disconnected} disconnected`} />
        <StatCard icon={Banknote} title="Total Earnings" value={UGX.format(totals.total_earnings)} helper="All money received" />
        <StatCard icon={CircleDollarSign} title="Completed Sales" value={UGX.format(totals.total_sales)} helper={`${totals.fully_paid} fully paid`} />
        <StatCard icon={Banknote} title="Pending Payments" value={UGX.format(totals.pending_payments)} helper={`${totals.pending} incomplete`} />
      </section>

      <section className="chart-grid">
        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Payment Summary</h2>
              <p>Current financial performance</p>
            </div>
          </div>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={paymentData}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" />
                <YAxis tickFormatter={(value) => `${Number(value) / 1000}k`} />
                <Tooltip formatter={(value) => UGX.format(Number(value))} />
                <Bar dataKey="amount" fill="#16a34a" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Package Distribution</h2>
              <p>Solar units by package</p>
            </div>
          </div>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data!.package_distribution}
                  dataKey="count"
                  nameKey="package"
                  innerRadius={58}
                  outerRadius={95}
                  paddingAngle={4}
                >
                  {data!.package_distribution.map((_, index) => (
                    <Cell key={index} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </article>
      </section>

      <section className="panel table-panel">
        <div className="panel-heading">
          <div>
            <h2>Recent Solar Units</h2>
            <p>Latest connection and expiry reports</p>
          </div>
          <small>Updated {new Date(data!.generated_at).toLocaleTimeString()}</small>
        </div>

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Solar</th>
                <th>Customer</th>
                <th>Package</th>
                <th>Paid</th>
                <th>Balance</th>
                <th>Connection</th>
                <th>expiry</th>
              </tr>
            </thead>
            <tbody>
              {data!.recent_solars.map((solar) => (
                <tr key={solar.id}>
                  <td><strong>{solar.solar_code}</strong></td>
                  <td>{solar.customer?.name || "None"}</td>
                  <td className="capitalize">{solar.package?.name || "Unassigned"}</td>
                  <td>{UGX.format(solar.amount_paid)}</td>
                  <td>{UGX.format(solar.pending_balance)}</td>
                  <td>
                    <span className={solar.is_connected ? "status connected" : "status disconnected"}>
                      {solar.is_connected ? "Connected" : "Disconnected"}
                    </span>
                  </td>
                  <td>{dateTime(solar.token_expires_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </Layout>
  );
}
