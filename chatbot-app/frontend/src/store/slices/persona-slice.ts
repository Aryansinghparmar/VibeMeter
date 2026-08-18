import { createSlice } from "@reduxjs/toolkit";

interface Persona {
  id: string;
  name: string;
  description: string;
  avatar: string;
}
interface PersonaState {
  persona: Persona | undefined;
  available_personas: Array<{ id: string; name: string; avatar: string }>;
}

// Reason: Keep the displayed persona and avatar paired after asset-name standardization - by aaryan
const personas = [
  {
    id: "EMP0444",
    name: "Joey",
    description: "Underperforming",
    avatar: "/avatars/joey.png",
  },
  {
    id: "EMP0014",
    name: "Ross",
    description: "Unrecognized efforts",
    avatar: "/avatars/ross.png",
  },
  {
    id: "EMP0283",
    name: "Rachel",
    description: "Dissatisfied",
    avatar: "/avatars/rachel.png",
  },
  {
    id: "EMP0090",
    name: "Monica",
    description: "Burned out",
    avatar: "/avatars/monica.png",
  },
];

const initialState: PersonaState = {
  persona: undefined,
  available_personas: personas,
};

const personaSlice = createSlice({
  name: "persona",
  initialState,
  reducers: {
    setPersona: (state, action) => {
      state.persona = action.payload;
    },
  },
});

export const { setPersona } = personaSlice.actions;
export default personaSlice.reducer;
