import EmployeeSatisfactionGauge, {
  EmployeeSatisfaction,
} from "@/components/admin/EmployeeSatisfaction";
import VibemeterChart, {
  ChartData,
} from "@/components/admin/AverageVibemeterScore";
import AdminBubbleChart, {
  BubbleData,
} from "@/components/admin/AdminBubbleChart";
import HighConcernEmployees from "@/components/admin/NewHighConcernEmployee"; // Employee,
import { BarChart3, Download, Loader2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useSelector } from "react-redux";
import { RootState } from "@/store";

interface AdminData {
  employee_satisfaction: EmployeeSatisfaction;
  vibemeter_scores: ChartData;
  // high_concern_employees: Employee[];
  bubble_data: BubbleData[];
}

const initialData: AdminData = {
  employee_satisfaction: {
    percentage: 0,
    change: 0,
    period: "1 month",
  },
  vibemeter_scores: {
    average: 0,
    percentageChange: 0,
    scores: [],
  },
  // high_concern_employees: [],
  bubble_data: [
    {
      name: "Loading...",
      value: 80,
      description: "Please wait while we load the data.",
    },
  ],
};

export default function AdminDashboard() {
  const [isExporting, setIsExporting] = useState(false);
  const [data, setData] = useState<AdminData>(initialData);
  const [loading, setLoading] = useState<boolean>(false);
  const highRiskEmployeeState = useSelector(
    (state: RootState) => state.highRiskEmployees
  );

  // Create refs for each section to capture them individually
  const section1Ref = useRef<HTMLDivElement>(null);
  const section2Ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Fetch data from API or use demo data
    setLoading(true);
    const fetchData = async () => {
      try {
        const response = await fetch(
          `${import.meta.env.VITE_BACKEND_URL}/api/admin/dashboard`
        );
        if (response.ok) {
          const data = await response.json();
          setData(data);
        }
      } catch (error) {
        console.error("Error fetching data:", error);
        // Handle error - show notification to user
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  // Function to fetch and download PDF from backend
  const generateMultiPagePDF = async () => {
    setIsExporting(true);

    try {
      // Fetch the PDF file from your backend
      const response = await fetch(
        `${import.meta.env.VITE_BACKEND_URL}/api/report`,
        {
          method: "GET",
          headers: {
            Accept: "application/pdf",
            // Include authentication headers if needed
            // 'Authorization': `Bearer ${authToken}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error(`Error: ${response.status} - ${response.statusText}`);
      }

      // Get the PDF as a blob
      const pdfBlob = await response.blob();

      // Create a download link and trigger the download
      const url = window.URL.createObjectURL(pdfBlob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", "dashboard-report.pdf");
      document.body.appendChild(link);
      link.click();

      // Clean up
      window.URL.revokeObjectURL(url);
      document.body.removeChild(link);
    } catch (error) {
      console.error("Error downloading PDF:", error);
      // Show an error notification to the user
      alert("Failed to download the PDF. Please try again later.");
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="flex-1 overflow-auto">
      {/* Header with export button */}
      <header className="bg-muted z-10 p-6 pt-8">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-brand">
              <BarChart3 size={40} />
            </span>
            <h1 className="text-4xl font-semibold text-foreground">Overview</h1>
          </div>
          <button
            onClick={generateMultiPagePDF}
            disabled={isExporting}
            className="flex items-center gap-2 bg-brand hover:bg-brand/90 text-brand-foreground px-4 py-2 rounded-md transition-colors disabled:opacity-50 disabled:pointer-events-none"
          >
            {isExporting ? (
              <>
                  <Loader2 className="animate-spin" />
                <span>Exporting...</span>
              </>
            ) : (
              <>
                <Download />
                <span>Export PDF (A4)</span>
              </>
            )}
          </button>
        </div>
      </header>

      {/* Dashboard content with separate refs for each section */}
      <main className="p-6">
        {/* Section 1 - Top row with gauges */}
        <div
          className="grid grid-cols-1 md:grid-cols-2 gap-4"
          ref={section1Ref}
        >
          <div className="space-y-4">
            <div className="bg-card rounded-lg shadow-card overflow-hidden">
              <EmployeeSatisfactionGauge {...data?.employee_satisfaction} />
            </div>
            <div className="bg-card rounded-lg shadow-card overflow-hidden">
              <VibemeterChart data={data.vibemeter_scores} />
            </div>
          </div>
          <div className="bg-card rounded-lg shadow-card overflow-hidden h-full">
            <HighConcernEmployees
              employees={highRiskEmployeeState.highRiskEmployees}
              loading={highRiskEmployeeState.loading}
            />
          </div>
        </div>

        {/* Section 2 - First bubble chart */}
        <div className="mt-4" ref={section2Ref}>
          <div className="bg-card rounded-lg shadow-card overflow-hidden">
            <AdminBubbleChart data={data.bubble_data} isLoading={loading} />
          </div>
        </div>
      </main>
    </div>
  );
}
