import { DashboardContent } from "@/components/DashboardContent";
import { Sidebar } from "@/components/Sidebar";

export default function DashboardPage() {
  return (
    <div className="flex h-screen bg-slate-100">
      <Sidebar />
      <div className="flex-1 overflow-hidden">
        <DashboardContent />
      </div>
    </div>
  );
}
