export type Customer = {
  id: number;
  name: string;
  phone_number: string;
};

export type CustomerSolarForm = {
  nin: string;
  name: string;
  phone_number: string;
};

export interface Solar {
  id: string;
  solar_code: string;
  price: number;
  amount_paid: number;
  pending_balance: number;
  is_fully_paid: boolean;
  is_connected: boolean;
  last_seen_at: string | null;
  token_expires_at: string | null;
  customer: Customer | null;
  package: SolarPackage | null;
}

export interface SolarPackage {
  id: number;
  name: string;
  minimum_amount: number;
  maximum_amount: number;
  price_range: { min: number; max: number };
  get_allowed_payment_packages: PaymentPackage[];
}

// export type SolarPackage = {
//   id: number;
//   name: string;
//   minimum_amount: number;
//   maximum_amount: number;
// };

// export type Solar = {
//   id: string;
//   solar_code: string;
//   price: number;
//   amount_paid: number;
//   pending_balance: number;
//   is_fully_paid: boolean;
//   is_connected: boolean;
//   last_seen_at: string | null;
//   token_expires_at: string | null;
//   customer: Customer | null;
//   package: SolarPackage | null;
// };

export type DashboardPayload = {
  totals: {
    customers: number;
    solars: number;
    connected: number;
    disconnected: number;
    fully_paid: number;
    pending: number;
    total_sales: number;
    total_earnings: number;
    pending_payments: number;
    expected_earnings: number;
  };
  package_distribution: Array<{
    package: string;
    count: number;
  }>;
  recent_solars: Solar[];
  generated_at: string;
};

export interface PaymentPackage {
  id: number;
  name: 'daily' | 'weekly' | 'monthly';
  amount: number;
}

export interface SolarPayment {
  token: string;
  solar: string;
  paid_on: string;
  payment_package: string;
  expires_on: string;
  is_expired: boolean;
  days_remaining: number;
  hours_remaining: number;
  is_valid: boolean;
}