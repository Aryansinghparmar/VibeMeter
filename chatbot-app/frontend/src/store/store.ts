import {
  configureStore,
  EnhancedStore,
  ThunkDispatch,
  UnknownAction,
} from "@reduxjs/toolkit";
import { websocketMiddleware } from "./middlewares/web-socket-middleware";
import highRiskEmployeeReducer from "./slices/high-risk-slice";
import suggestionsReducer from "./slices/suggestions-slice";
import personaReducer from "./slices/persona-slice";
import chatReducer from "./slices/chat-slice";
import authReducer from "./auth-slice";

export const store: EnhancedStore = configureStore({
  reducer: {
    auth: authReducer,
    chat: chatReducer,
    persona: personaReducer,
    suggestions: suggestionsReducer,
    highRiskEmployees: highRiskEmployeeReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware().concat(websocketMiddleware),
});

// Infer types for state and dispatch
export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = ThunkDispatch<RootState, unknown, UnknownAction>;
