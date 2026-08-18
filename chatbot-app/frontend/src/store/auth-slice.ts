/**
 * Auth slice — updated to support JWT token, role, and localStorage persistence.
 * — by aaryan
 */
import { createSlice, PayloadAction } from "@reduxjs/toolkit";

export type UserRole = "admin" | "hr" | "employee";

export interface AuthUser {
  employee_id: string;
  email: string;
  role: UserRole;
}

interface AuthState {
  isAuthenticated: boolean;
  user: AuthUser | null;
  token: string | null;
}

// Restore auth state from localStorage on load — by aaryan
const storedToken = localStorage.getItem("token");
const storedUser = localStorage.getItem("user");

const initialState: AuthState = {
  isAuthenticated: !!storedToken,
  user: storedUser ? JSON.parse(storedUser) : null,
  token: storedToken,
};

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    // updated: login now stores token + user with role — by aaryan
    login(
      state,
      action: PayloadAction<{ token: string; user: AuthUser }>
    ) {
      state.isAuthenticated = true;
      state.token = action.payload.token;
      state.user = action.payload.user;
      localStorage.setItem("token", action.payload.token);
      localStorage.setItem("user", JSON.stringify(action.payload.user));
    },
    logout(state) {
      state.isAuthenticated = false;
      state.user = null;
      state.token = null;
      localStorage.removeItem("token");
      localStorage.removeItem("user");
    },
  },
});

export const { login, logout } = authSlice.actions;
export default authSlice.reducer;
