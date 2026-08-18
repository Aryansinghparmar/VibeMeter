/**
 * ProtectedRoute — wraps routes that require authentication and/or specific roles.
 * Redirects to "/" (persona/login page) if not authenticated.
 * Shows 403 if authenticated but wrong role.
 * — by aaryan
 */
import { FC, ReactNode } from "react";
import { Navigate } from "react-router";
import { useSelector } from "react-redux";
import { RootState } from "../store";
import { UserRole } from "../store/auth-slice";

interface ProtectedRouteProps {
  children: ReactNode;
  /** If set, user must have one of these roles. Omit for "any authenticated user". */
  allowedRoles?: UserRole[];
}

const ProtectedRoute: FC<ProtectedRouteProps> = ({
  children,
  allowedRoles,
}) => {
  const { isAuthenticated, user } = useSelector(
    (state: RootState) => state.auth
  );

  if (!isAuthenticated || !user) {
    return <Navigate to="/" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    // Authenticated but wrong role — redirect to their appropriate dashboard — by aaryan
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
};

export default ProtectedRoute;
