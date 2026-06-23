import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api";
import type { DashboardPayload } from "../types";

const WS_BASE_URL =
  import.meta.env.VITE_WS_BASE_URL || "ws://127.0.0.1:8000";

export function useDashboard() {
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [socketConnected, setSocketConnected] = useState(false);
  const [error, setError] = useState("");
  const reconnectTimer = useRef<number | undefined>();

  const load = useCallback(async () => {
    try {
      const response = await api.get("/user/dashboard/");
      setData(response.data);
      setError("");
    } catch {
      setError("Could not load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();

    const interval = window.setInterval(load, 10_000);
    const token = localStorage.getItem("access_token");
    let socket: WebSocket | null = null;
    let disposed = false;

    function connect() {
      if (!token || disposed) return;

      socket = new WebSocket(
        `${WS_BASE_URL}/ws/solar-dashboard/?token=${encodeURIComponent(token)}`
      );

      socket.onopen = () => setSocketConnected(true);

      socket.onmessage = (event) => {
        const message = JSON.parse(event.data);
        if (message.type === "dashboard_snapshot") {
          setData(message.payload);
          setLoading(false);
        }
      };

      socket.onerror = () => setSocketConnected(false);

      socket.onclose = () => {
        setSocketConnected(false);
        if (!disposed) {
          reconnectTimer.current = window.setTimeout(connect, 3000);
        }
      };
    }

    connect();

    return () => {
      disposed = true;
      window.clearInterval(interval);
      if (reconnectTimer.current) {
        window.clearTimeout(reconnectTimer.current);
      }
      socket?.close();
    };
  }, [load]);

  return {
    data,
    loading,
    socketConnected,
    error,
    refresh: load
  };
}
