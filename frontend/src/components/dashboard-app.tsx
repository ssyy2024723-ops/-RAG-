"use client";

import AppShell from "./dashboard-shell";
import { useAppContext } from "../context/AppContext";

interface DashboardAppProps {
  initialDrawer?: string;
  startGraphOpen?: boolean;
}

export default function DashboardApp({ initialDrawer, startGraphOpen }: DashboardAppProps) {
  useAppContext();
  return <AppShell initialDrawer={initialDrawer} startGraphOpen={startGraphOpen} />;
}
