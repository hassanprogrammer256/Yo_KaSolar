import { FormEvent, useEffect, useMemo, useState } from "react";
import { ArrowLeft, CreditCard, Search, X } from "lucide-react";
import { useNavigate } from "react-router-dom";
import Layout from "../components/Layout";
import { api } from "../api";
import type { Solar, PaymentPackage, SolarPayment } from "../types";

const UGX = new Intl.NumberFormat("en-UG", {
  style: "currency",
  currency: "UGX",
  maximumFractionDigits: 0
});

export default function AddPaymentPage() {
  const navigate = useNavigate();
  const [solars, setSolars] = useState<Solar[]>([]);
  const [filteredSolars, setFilteredSolars] = useState<Solar[]>([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedSolar, setSelectedSolar] = useState<Solar | null>(null);
  const [amountPaid, setAmountPaid] = useState("");
  const [paymentPackage, setPaymentPackage] = useState("");
  const [availablePackages, setAvailablePackages] = useState<PaymentPackage[]>([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [paymentSummary, setPaymentSummary] = useState<{
    packageName: string;
    packageAmount: number;
    excessAmount: number;
    pendingBalance: number;
    newBalance: number;
    isFullyPaid: boolean;
  } | null>(null);

  // Load all solars
  useEffect(() => {
    loadSolars();
  }, []);

  async function loadSolars() {
    try {
      const response = await api.get("/user/solars/");
      const solarData = response.data.results || response.data || [];
      setSolars(solarData);
      setFilteredSolars(solarData);
    } catch (error) {
      setError("Failed to load solar units.");
    }
  }

  // Filter solars based on search term
  useEffect(() => {
    if (!searchTerm.trim()) {
      setFilteredSolars(solars);
      return;
    }

    const term = searchTerm.toLowerCase().trim();
    const filtered = solars.filter(solar => 
      solar.solar_code?.toLowerCase().includes(term) ||
      solar.customer?.name?.toLowerCase().includes(term) ||
      solar.customer?.phone_number?.includes(term)
    );
    setFilteredSolars(filtered);
  }, [searchTerm, solars]);

  // Handle solar selection
  const handleSolarSelect = (solar: Solar) => {
    setSelectedSolar(solar);
    setSearchTerm(solar.solar_code || "");
    setShowSuggestions(false);
    setPaymentSummary(null);
    setAmountPaid("");
    setPaymentPackage("");
    
    // Load available payment packages for this solar
    if (solar.package?.get_allowed_payment_packages) {
      setAvailablePackages(solar.package.get_allowed_payment_packages);
    } else {
      // Default packages if none specified
      setAvailablePackages([
        { id: 1, name: "daily", amount: 1000 },
        { id: 2, name: "weekly", amount: 7000 },
        { id: 3, name: "monthly", amount: 30000 }
      ]);
    }
  };

  // Calculate payment summary when amount or package changes
  useEffect(() => {
    if (!selectedSolar || !amountPaid || !paymentPackage) {
      setPaymentSummary(null);
      return;
    }

    const amount = parseFloat(amountPaid);
    if (isNaN(amount) || amount <= 0) {
      setPaymentSummary(null);
      return;
    }

    const packageInfo = availablePackages.find(pkg => pkg.name === paymentPackage);
    if (!packageInfo) {
      setPaymentSummary(null);
      return;
    }

    const packageAmount = packageInfo.amount;
    const currentBalance = selectedSolar.pending_balance || 0;
    const excessAmount = Math.max(0, amount - packageAmount);
    const newBalance = Math.max(0, currentBalance - amount);
    const isFullyPaid = newBalance === 0;

    setPaymentSummary({
      packageName: paymentPackage,
      packageAmount: packageAmount,
      excessAmount: excessAmount,
      pendingBalance: currentBalance,
      newBalance: newBalance,
      isFullyPaid: isFullyPaid
    });
  }, [amountPaid, paymentPackage, selectedSolar, availablePackages]);

  // Submit payment
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!selectedSolar) {
      setError("Please select a solar unit.");
      return;
    }

    const amount = parseFloat(amountPaid);
    if (isNaN(amount) || amount <= 0) {
      setError("Please enter a valid amount.");
      return;
    }

    if (!paymentPackage) {
      setError("Please select a payment package.");
      return;
    }

    setSubmitting(true);
    try {
      const response = await api.post("/user/solars/payments/add/", {
        solar_id: selectedSolar.id,
        amount_paid: amount,
        payment_package: paymentPackage
      });

      setSuccess(response.data.message || "Payment registered successfully!");
      setPaymentSummary(null);
      setAmountPaid("");
      setPaymentPackage("");
      
      // Reload solars to get updated data
      await loadSolars();
      
      // Clear selection after successful payment
      setTimeout(() => {
        setSelectedSolar(null);
        setSearchTerm("");
        navigate("/solars");
      }, 2000);

    } catch (requestError: any) {
      const data = requestError.response?.data;
      setError(
        data?.detail || data?.error || data?.message || 
        "Failed to register payment. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Layout title="Add Solar Payment">
      <div className="payment-page">
        <div className="panel payment-panel">
          <div className="panel-heading payment-heading">
            <div className="payment-header-left">
              <button 
                className="back-button" 
                onClick={() => navigate("/solars")}
              >
                <ArrowLeft size={20} />
              </button>
              <div>
                <h2>Register Payment</h2>
                <p>Enter payment details for solar unit</p>
              </div>
            </div>
            <CreditCard size={24} className="payment-icon" />
          </div>

          {error && <div className="page-message error-box">{error}</div>}
          {success && <div className="page-message success-box">{success}</div>}

          <form className="payment-form" onSubmit={handleSubmit}>
            {/* Solar Selection */}
            <div className="form-group solar-search-group">
              <label className="form-label">Search Solar Unit</label>
              <div className="solar-search-container">
                <Search size={18} className="search-icon" />
                <input
                  type="text"
                  className="solar-search-input"
                  value={searchTerm}
                  onChange={(e) => {
                    setSearchTerm(e.target.value);
                    setShowSuggestions(true);
                    if (selectedSolar && e.target.value !== selectedSolar.solar_code) {
                      setSelectedSolar(null);
                      setPaymentSummary(null);
                    }
                  }}
                  onFocus={() => setShowSuggestions(true)}
                  placeholder="Search by solar code, customer name or phone..."
                />
                {selectedSolar && (
                  <button 
                    type="button"
                    className="clear-selection"
                    onClick={() => {
                      setSelectedSolar(null);
                      setSearchTerm("");
                      setPaymentSummary(null);
                      setAmountPaid("");
                      setPaymentPackage("");
                    }}
                  >
                    <X size={16} />
                  </button>
                )}
              </div>

              {/* Suggestions dropdown */}
              {showSuggestions && searchTerm && filteredSolars.length > 0 && !selectedSolar && (
                <div className="solar-suggestions">
                  {filteredSolars.map((solar) => (
                    <div
                      key={solar.id}
                      className="solar-suggestion-item"
                      onClick={() => handleSolarSelect(solar)}
                    >
                      <div className="suggestion-main">
                        <strong>{solar.solar_code}</strong>
                        <span className="suggestion-customer">
                          {solar.customer?.name || "Unassigned"}
                        </span>
                      </div>
                      <div className="suggestion-details">
                        <span className="suggestion-phone">
                          {solar.customer?.phone_number || "No phone"}
                        </span>
                        <span className="suggestion-price">
                          {UGX.format(solar.price)}
                        </span>
                        <span className="suggestion-balance">
                          Balance: {UGX.format(solar.pending_balance)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {showSuggestions && searchTerm && filteredSolars.length === 0 && (
                <div className="solar-suggestions no-results">
                  <p>No solar units found matching "{searchTerm}"</p>
                </div>
              )}
            </div>

            {/* Selected Solar Info */}
            {selectedSolar && (
              <div className="selected-solar-info">
                <div className="solar-info-grid">
                  <div className="info-item">
                    <span className="info-label">Solar Code</span>
                    <span className="info-value">{selectedSolar.solar_code}</span>
                  </div>
                  <div className="info-item">
                    <span className="info-label">Customer</span>
                    <span className="info-value">{selectedSolar.customer?.name || "Unassigned"}</span>
                  </div>
                  <div className="info-item">
                    <span className="info-label">Phone</span>
                    <span className="info-value">{selectedSolar.customer?.phone_number || "-"}</span>
                  </div>
                  <div className="info-item">
                    <span className="info-label">Total Price</span>
                    <span className="info-value">{UGX.format(selectedSolar.price)}</span>
                  </div>
                  <div className="info-item">
                    <span className="info-label">Amount Paid</span>
                    <span className="info-value">{UGX.format(selectedSolar.amount_paid)}</span>
                  </div>
                  <div className="info-item">
                    <span className="info-label">Pending Balance</span>
                    <span className="info-value pending-balance">
                      {UGX.format(selectedSolar.pending_balance)}
                    </span>
                  </div>
                </div>
              </div>
            )}

            {/* Payment Details */}
            {selectedSolar && (
              <>
                <div className="form-row">
                  <div className="form-group">
                    <label className="form-label">Payment Package</label>
                    <select
                      className="form-select"
                      value={paymentPackage}
                      onChange={(e) => setPaymentPackage(e.target.value)}
                      required
                    >
                      <option value="">Select package</option>
                      {availablePackages.map((pkg) => (
                        <option key={pkg.id} value={pkg.name}>
                          {pkg.name.charAt(0).toUpperCase() + pkg.name.slice(1)} - {UGX.format(pkg.amount)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="form-group">
                    <label className="form-label">Amount Paid (UGX)</label>
                    <input
                      type="number"
                      className="form-input"
                      value={amountPaid}
                      onChange={(e) => setAmountPaid(e.target.value)}
                      placeholder="Enter amount"
                      min="0"
                      step="100"
                      required
                    />
                  </div>
                </div>

                {/* Payment Summary */}
                {paymentSummary && (
                  <div className="payment-summary">
                    <h3>Payment Summary</h3>
                    <div className="summary-grid">
                      <div className="summary-item">
                        <span className="summary-label">Package</span>
                        <span className="summary-value package-name">
                          {paymentSummary.packageName.charAt(0).toUpperCase() + paymentSummary.packageName.slice(1)}
                        </span>
                      </div>
                      <div className="summary-item">
                        <span className="summary-label">Package Amount</span>
                        <span className="summary-value">
                          {UGX.format(paymentSummary.packageAmount)}
                        </span>
                      </div>
                      <div className="summary-item">
                        <span className="summary-label">Amount Paid</span>
                        <span className="summary-value">
                          {UGX.format(parseFloat(amountPaid))}
                        </span>
                      </div>
                      {paymentSummary.excessAmount > 0 && (
                        <div className="summary-item excess">
                          <span className="summary-label">Excess Amount</span>
                          <span className="summary-value text-warning">
                            {UGX.format(paymentSummary.excessAmount)}
                          </span>
                        </div>
                      )}
                      <div className="summary-item">
                        <span className="summary-label">Previous Balance</span>
                        <span className="summary-value">
                          {UGX.format(paymentSummary.pendingBalance)}
                        </span>
                      </div>
                      <div className="summary-item">
                        <span className="summary-label">New Balance</span>
                        <span className={`summary-value ${paymentSummary.isFullyPaid ? 'text-success' : 'text-warning'}`}>
                          {UGX.format(paymentSummary.newBalance)}
                        </span>
                      </div>
                      <div className="summary-item full-width">
                        <span className="summary-label">Status</span>
                        <span className={`summary-value status-badge ${paymentSummary.isFullyPaid ? 'fully-paid' : 'partial'}`}>
                          {paymentSummary.isFullyPaid ? "✅ Fully Paid" : "⏳ Partial Payment"}
                        </span>
                      </div>
                    </div>
                  </div>
                )}

                {/* Submit Button */}
                <div className="form-actions">
                  <button
                    type="button"
                    className="cancel-button"
                    onClick={() => navigate("/solars")}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="primary-action-button"
                    disabled={submitting || !selectedSolar || !amountPaid || !paymentPackage}
                  >
                    <CreditCard size={17} />
                    {submitting ? "Processing..." : "Register Payment"}
                  </button>
                </div>
              </>
            )}
          </form>
        </div>
      </div>

      <style>{`
        .payment-page {
          padding: 1rem;
        }

        .payment-panel {
          max-width: 900px;
          margin: 0 auto;
        }

        .payment-heading {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 1.5rem;
        }

        .payment-header-left {
          display: flex;
          align-items: center;
          gap: 1rem;
        }

        .back-button {
          background: none;
          border: none;
          cursor: pointer;
          padding: 0.5rem;
          border-radius: 8px;
          transition: background 0.2s;
        }

        .back-button:hover {
          background: #f0f0f0;
        }

        .payment-icon {
          color: #4a90d9;
        }

        .payment-form {
          display: flex;
          flex-direction: column;
          gap: 1.5rem;
        }

        .solar-search-group {
          position: relative;
        }

        .solar-search-container {
          position: relative;
          display: flex;
          align-items: center;
        }

        .search-icon {
          position: absolute;
          left: 12px;
          color: #999;
        }

        .solar-search-input {
          width: 100%;
          padding: 12px 40px 12px 36px;
          border: 2px solid #ddd;
          border-radius: 8px;
          font-size: 1rem;
          transition: border-color 0.3s;
        }

        .solar-search-input:focus {
          outline: none;
          border-color: #4a90d9;
        }

        .clear-selection {
          position: absolute;
          right: 12px;
          background: none;
          border: none;
          cursor: pointer;
          color: #999;
          padding: 4px;
        }

        .clear-selection:hover {
          color: #333;
        }

        .solar-suggestions {
          position: absolute;
          top: calc(100% + 4px);
          left: 0;
          right: 0;
          background: white;
          border: 2px solid #ddd;
          border-radius: 8px;
          max-height: 300px;
          overflow-y: auto;
          z-index: 1000;
          box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }

        .solar-suggestion-item {
          padding: 12px 16px;
          cursor: pointer;
          border-bottom: 1px solid #f0f0f0;
          transition: background 0.2s;
        }

        .solar-suggestion-item:hover {
          background: #f5f9ff;
        }

        .suggestion-main {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 4px;
        }

        .suggestion-customer {
          color: #666;
          font-size: 0.9rem;
        }

        .suggestion-details {
          display: flex;
          gap: 1rem;
          font-size: 0.85rem;
          color: #888;
        }

        .suggestion-price {
          color: #4a90d9;
          font-weight: 500;
        }

        .suggestion-balance {
          color: #e67e22;
        }

        .no-results {
          padding: 20px;
          text-align: center;
          color: #999;
        }

        .selected-solar-info {
          background: #f8f9fa;
          border-radius: 8px;
          padding: 1rem;
          border: 2px solid #e9ecef;
        }

        .solar-info-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
          gap: 0.75rem;
        }

        .info-item {
          display: flex;
          flex-direction: column;
        }

        .info-label {
          font-size: 0.75rem;
          color: #888;
          text-transform: uppercase;
          letter-spacing: 0.5px;
        }

        .info-value {
          font-weight: 500;
          font-size: 0.95rem;
          margin-top: 2px;
        }

        .pending-balance {
          color: #e67e22;
          font-weight: 600;
        }

        .form-row {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 1rem;
        }

        .form-group {
          display: flex;
          flex-direction: column;
          gap: 0.5rem;
        }

        .form-label {
          font-weight: 500;
          color: #333;
          font-size: 0.9rem;
        }

        .form-input,
        .form-select {
          padding: 10px 12px;
          border: 2px solid #ddd;
          border-radius: 8px;
          font-size: 1rem;
          transition: border-color 0.3s;
        }

        .form-input:focus,
        .form-select:focus {
          outline: none;
          border-color: #4a90d9;
        }

        .payment-summary {
          background: #f8f9fa;
          border-radius: 8px;
          padding: 1.5rem;
          border: 2px solid #e9ecef;
          margin-top: 0.5rem;
        }

        .payment-summary h3 {
          margin: 0 0 1rem 0;
          font-size: 1.1rem;
          color: #333;
        }

        .summary-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
          gap: 0.75rem;
        }

        .summary-item {
          display: flex;
          flex-direction: column;
        }

        .summary-item.full-width {
          grid-column: 1 / -1;
        }

        .summary-label {
          font-size: 0.75rem;
          color: #888;
          text-transform: uppercase;
          letter-spacing: 0.5px;
        }

        .summary-value {
          font-weight: 500;
          font-size: 1rem;
          margin-top: 2px;
        }

        .package-name {
          color: #4a90d9;
          font-weight: 600;
        }

        .text-warning {
          color: #e67e22;
        }

        .text-success {
          color: #27ae60;
        }

        .status-badge {
          display: inline-block;
          padding: 4px 12px;
          border-radius: 20px;
          font-size: 0.9rem;
          font-weight: 500;
        }

        .status-badge.fully-paid {
          background: #d4edda;
          color: #155724;
        }

        .status-badge.partial {
          background: #fff3cd;
          color: #856404;
        }

        .form-actions {
          display: flex;
          gap: 1rem;
          justify-content: flex-end;
          margin-top: 0.5rem;
        }

        .cancel-button {
          padding: 10px 24px;
          background: #f8f9fa;
          border: 2px solid #ddd;
          border-radius: 8px;
          cursor: pointer;
          font-weight: 500;
          transition: all 0.2s;
        }

        .cancel-button:hover {
          background: #e9ecef;
        }

        .primary-action-button {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 10px 24px;
          background: #4a90d9;
          color: white;
          border: none;
          border-radius: 8px;
          cursor: pointer;
          font-weight: 500;
          transition: all 0.2s;
        }

        .primary-action-button:hover:not(:disabled) {
          background: #357abd;
          transform: translateY(-1px);
        }

        .primary-action-button:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .page-message {
          padding: 12px 16px;
          border-radius: 8px;
          margin-bottom: 1rem;
        }

        .error-box {
          background: #f8d7da;
          color: #721c24;
          border: 1px solid #f5c6cb;
        }

        .success-box {
          background: #d4edda;
          color: #155724;
          border: 1px solid #c3e6cb;
        }

        @media (max-width: 768px) {
          .form-row {
            grid-template-columns: 1fr;
          }

          .solar-info-grid {
            grid-template-columns: 1fr 1fr;
          }

          .summary-grid {
            grid-template-columns: 1fr 1fr;
          }

          .form-actions {
            flex-direction: column;
          }

          .form-actions button {
            width: 100%;
            justify-content: center;
          }
        }
      `}</style>
    </Layout>
  );
}