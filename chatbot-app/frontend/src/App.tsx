/**
 * App routes — updated: wrapped in ProtectedRoute for auth guards — by aaryan
 */
import { DashboardPage, Graph, AdminDashboard } from "./pages";
import ActionPlanDetails from "./pages/ActionPlanDetails";
import FocusGroupPage from "./pages/FocusGroupPage";
import ActionPlanPage from "./pages/ActionPlanPage";
import AdminLayout from "./components/AdminLayout";
import ProtectedRoute from "./components/ProtectedRoute";
import EmployeesPage from "./pages/EmployeesPage";
import SurveysPage from "./pages/SurveysPage";
import PersonaPage from "./pages/PersonaPage";
import { Route, Routes } from "react-router";
import Questions from "./pages/Questions";
import { Toaster } from "sonner";

function App() {
  return (
    <>
      <Toaster richColors position="top-right" />
      <Routes>
        {/* Public route — persona selection / login — by aaryan */}
        <Route path="/" element={<PersonaPage />} />

        {/* Authenticated employee routes — by aaryan */}
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/graph"
          element={
            <ProtectedRoute>
              <Graph />
            </ProtectedRoute>
          }
        />

        {/* Admin/HR-only routes — by aaryan */}
        <Route
          path="/admin"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <AdminDashboard />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/questions"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <Questions />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/focus-groups"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <FocusGroupPage />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/focus-groups/:id"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <FocusGroupPage />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/employees"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <EmployeesPage />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/employees/:employee_id"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <EmployeesPage />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/action-plan"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <ActionPlanPage />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/action-plan/:actionId"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <ActionPlanDetails />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/surveys"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <SurveysPage />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/surveys/:survey_id"
          element={
            <ProtectedRoute allowedRoles={["admin", "hr"]}>
              <AdminLayout>
                <SurveysPage />
              </AdminLayout>
            </ProtectedRoute>
          }
        />
      </Routes>
    </>
  );
}

export default App;
