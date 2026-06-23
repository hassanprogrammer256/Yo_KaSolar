import {
  Activity,
  LogOut,
  Menu,
  PanelBottomOpenIcon,
  Users,
  X
} from "lucide-react";
import { useState } from "react";
import { NavLink } from "react-router-dom";
import { useAuth } from "../auth.js";

export default function Layout({
  children,
  title
}: {
  children: React.ReactNode;
  title: string;
}) {
  const { logout } = useAuth();
  const [open, setOpen] = useState(false);

  return (
    <div className="app-shell">
      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="brand">
          <div className="brand-icon"><PanelBottomOpenIcon size={25} /></div>
          <div>
            <strong>Solar Admin</strong>
            <small>Control Centre</small>
          </div>
          <button className="sidebar-close" onClick={() => setOpen(false)}>
            <X />
          </button>
        </div>

        <nav>
          <NavLink to="/" end onClick={() => setOpen(false)}>
            <Activity size={18} /> Dashboard
          </NavLink>
          <NavLink to="/solars" onClick={() => setOpen(false)}>
            <PanelBottomOpenIcon size={18} /> Solar Devices
          </NavLink>
          <NavLink to="/add-payment" onClick={() => setOpen(false)}>
            <PanelBottomOpenIcon size={18} /> Add Payment
          </NavLink>
          {/* <a href="#">
            <Users size={18} /> Customers
          </a> */}
        </nav>

        <button className="logout-button" onClick={logout}>
          <LogOut size={18} /> Sign out
        </button>
      </aside>

      <div className="main-panel">
        <header className="topbar">
          <button className="menu-button" onClick={() => setOpen(true)}>
            <Menu />
          </button>
          <div>
            <h1>{title}</h1>
            <p>Real-time solar payment and connectivity monitoring</p>
          </div>
        </header>
        <main className="content">{children}</main>
      </div>
    </div>
  );
}
