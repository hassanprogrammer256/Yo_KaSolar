import { FormEvent, useEffect, useMemo, useState } from "react";
import { Plus, Search, UserRoundPlus, X } from "lucide-react";
import Layout from "../components/Layout";
import { api } from "../api";
import type { Customer, CustomerSolarForm, Solar } from "../types";
// import {Accordion} from '@mui/joy'

const UGX = new Intl.NumberFormat("en-UG", {
  style: "currency",
  currency: "UGX",
  maximumFractionDigits: 0
});

export default function SolarsPage() {
  const [solars, setSolars] = useState<Solar[]>([]);
  const [unassignedSolars, setUnassignedSolars] = useState<Solar[]>([]);
  // const [customers, setCustomers] = useState<Customer[]>([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [showAddModal, setShowAddModal] = useState(false);
  const [showAssignModal, setShowAssignModal] = useState(false);
  const [price, setPrice] = useState("");
  const [customersolarform, setCustomerSolarForm] =  useState <CustomerSolarForm >({nin:'',name:'',phone_number:''});
  const [solarId, setSolarId] = useState("");
  const [customerId, setCustomerId] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function loadSolars() {
    const response = await api.get("/user/solars/");
    setSolars(response.data.results || response.data);
  }

  async function loadCustomers() {
    const response = await api.get("/user/customers/");
    // setCustomers(response.data.results || response.data);
  }



  async function loadUnassigned() {
    const response = await api.get("/user/solars/unassigned/");
    setUnassignedSolars(response.data.results || response.data);
  }

  async function loadAll() {
    try {
      await Promise.all([loadSolars(), loadCustomers(), loadUnassigned()]);
      setError("");
    } catch {
      setError("Could not load solar or customer information.");
    }
  }

  useEffect(() => {
    loadAll();
    const interval = window.setInterval(() => {
      loadSolars().catch(() => undefined);
      loadUnassigned().catch(() => undefined);
    }, 10_000);
    return () => window.clearInterval(interval);
  }, []);

  const filtered = useMemo(() => {
    const value = query.trim().toLowerCase();
    if (!value) return solars;

    return solars.filter((solar) =>
      `${solar.solar_code} ${solar.customer?.name || ""} ${
        solar.customer?.phone_number || ""
      } ${solar.package?.name || ""}`
        .toLowerCase()
        .includes(value)
    );
  }, [query, solars]);

  async function addSolar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");

    const numericPrice = Number(price);
    // const numericAmount = Number(amountPaid || 0);

    if (numericPrice <= 0) {
      setError("Enter a valid price greater than zero.");
      return;
    }
    // if (numericAmount < 0 || numericAmount > numericPrice) {
    //   setError("Amount paid must be between zero and the solar price.");
    //   return;
    // }

    setSubmitting(true);
    try {
      const response = await api.post("/user/solars/add/", {
        price: numericPrice,
      });
      setShowAddModal(false);
      setPrice("");
      setSuccess(response.data.message || "Solar added successfully.");
      await loadAll();
    } catch (requestError: any) {
      const data = requestError.response?.data;
      setError(
        data?.detail || data?.price?.[0] || data?.amount_paid?.[0] ||
          "Could not add the solar."
      );
    } finally {
      setSubmitting(false);
    }
  }

  async function assignSolar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!solarId || customersolarform.nin === '' || customersolarform.name === '' || customersolarform.phone_number === '') {
      setError("All Fields are Required.");
      return;
    }

    setSubmitting(true);
    try {
      const response = await api.post(`/user/solars/${solarId}/assign/`, {
        customer:customersolarform
      });
      setShowAssignModal(false);
      setSolarId("");
      setCustomerSolarForm({nin:'',name:'',phone_number:''});
      setSuccess(response.data.message || "Solar assigned successfully.");
      await loadAll();
    } catch (requestError: any) {
      setError(requestError.response?.data?.detail || "Could not assign the solar.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Layout title="Solar Devices">
      <section className="panel table-panel">
        <div className="panel-heading solar-page-heading">
          <div>
            <h2>All Solar Units</h2>
            <p>Search installations, payments and connectivity</p>
          </div>

          <div className="solar-page-actions">
            <div className="search-box">
              <Search size={17} />
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search solar or customer"
              />
            </div>

            <button
              type="button"
              className="secondary-action-button"
              onClick={() => {
                setError("");
                setSuccess("");
                setShowAssignModal(true);
              }}
              disabled={unassignedSolars.length === 0}
            >
              <UserRoundPlus size={17} /> Assign Solar
            </button>

            <button
              type="button"
              className="primary-action-button"
              onClick={() => {
                setError("");
                setSuccess("");
                setShowAddModal(true);
              }}
            >
              <Plus size={17} /> Add Solar
            </button>
          </div>
        </div>

        {error && <div className="page-message error-box">{error}</div>}
        {success && <div className="page-message success-box">{success}</div>}

        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Code</th><th>Customer</th><th>Phone</th><th>Package</th>
                <th>Price</th><th>Paid</th><th>Balance</th><th>Status</th>
                <th>Last Seen</th><th>Token Expiry</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((solar) => (
                <tr key={solar.id}>
                  <td><strong>{solar.solar_code}</strong></td>
                  <td>{solar.customer?.name || <span className="unassigned-label">None</span>}</td>
                  <td>{solar.customer?.phone_number || "-"}</td>
                  <td className="capitalize">{solar.package?.name || "-"}</td>
                  <td>{UGX.format(solar.price)}</td>
                  <td>{UGX.format(solar.amount_paid)}</td>
                  <td>{UGX.format(solar.pending_balance)}</td>
                  <td>
                    <span className={solar.is_connected ? "status connected" : "status disconnected"}>
                      {solar.is_connected ? "Connected" : "Disconnected"}
                    </span>
                  </td>
                  <td>{solar.last_seen_at ? new Date(solar.last_seen_at).toLocaleString() : "-"}</td>
                  <td>{solar.token_expires_at ? new Date(solar.token_expires_at).toLocaleString() : "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {showAddModal && (
        <div className="modal-backdrop" onMouseDown={() => setShowAddModal(false)}>
          <div className="modal-card" onMouseDown={(event) => event.stopPropagation()}>
            <div className="modal-heading">
              <div><h2>Add Solar Unit</h2><p>Register it first, then assign it later.</p></div>
              <button className="modal-close-button" onClick={() => setShowAddModal(false)}><X size={20} /></button>
            </div>
            <form className="modal-form" onSubmit={addSolar}>
              <label>Solar price
                <input type="number" min="1" value={price} onChange={(event) => setPrice(event.target.value)} required />
              </label>
          
              <div className="modal-actions">
                <button type="button" className="cancel-button" onClick={() => setShowAddModal(false)}>Cancel</button>
                <button type="submit" className="primary-action-button" disabled={submitting}>
                  <Plus size={17} /> {submitting ? "Adding..." : "Add Solar"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showAssignModal && (
        <div className="modal-backdrop" onMouseDown={() => setShowAssignModal(false)}>
          <div className="modal-card" onMouseDown={(event) => event.stopPropagation()}>
            <div className="modal-heading">
              <div><h2>Assign Solar</h2><p>Assign an unallocated solar to a customer.</p></div>
              <button className="modal-close-button" onClick={() => setShowAssignModal(false)}><X size={20} /></button>
            </div>

            <form className="modal-form" onSubmit={assignSolar}>
              <label>Unassigned solar
                <select value={solarId} onChange={(event) => setSolarId(event.target.value)} required>
                  <option value="">Select solar</option>
                  {unassignedSolars.map((solar) => (
                    <option key={solar.id} value={solar.id}>{solar.solar_code}—{UGX.format(solar.price)} ({solar.package?.name})</option>
                  ))}
                </select>
              </label>
              <label>Customer
                  <label>Name
                <input type="text" maxLength={30} minLength={8} value={customersolarform?.name} placeholder="Customer Name" onChange={(event) => setCustomerSolarForm(customersolarform => ({...customersolarform, name:event.target.value}))} required />
              </label> 
                  <label>NIN
                <input type="text"  maxLength={14} minLength={14} value={customersolarform.nin} placeholder="Customer NIN" onChange={(event) => setCustomerSolarForm(customersolarform => ({...customersolarform, nin:event.target.value}))} required />
              </label> 
                  <label>Phone Number
                <input type="text" maxLength={10} minLength={10} value={customersolarform.phone_number} placeholder="Customer Phone Number (07...)" onChange={(event) => setCustomerSolarForm(customersolarform => ({...customersolarform, phone_number:event.target.value}))} required />
              </label> 
    
              </label>
               <div className="modal-actions">
                <button type="button" className="cancel-button" onClick={() => setShowAssignModal(false)}>Cancel</button>
                <button type="submit" className="primary-action-button" disabled={submitting ||customersolarform.name === "" || customersolarform.nin === '' || customersolarform.phone_number === ''}>
                  <UserRoundPlus size={17} /> {submitting ? "Assigning..." : "Assign Solar"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </Layout>
  );
}
