import { useDispatch, useSelector } from "react-redux";
import { RootState, setPersona, login } from "@/store";
import { useNavigate } from "react-router";
import React, { useState } from "react";

interface Profile {
  id: string;
  name: string;
  avatar: string;
  description: string;
}

const ProfileSelectPage: React.FC = () => {
  const [hoveredProfile, setHoveredProfile] = useState<string | null>(null);
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const profiles = useSelector(
    (state: RootState) => state.persona.available_personas
  ) as Profile[];

  const handleProfileSelect = (profile: Profile) => {
    // Navigate to the dashboard with the selected profile ID
    console.log("Selected Profile ID:", profile.id);
    dispatch(setPersona(profile));
    dispatch(
      login({
        token: "mock-jwt-token",
        user: {
          employee_id: profile.id,
          email: `${profile.name.replace(/\s+/g, "").toLowerCase()}@example.com`,
          role: "employee",
        },
      })
    );
    navigate(`/dashboard`);
  };

  return (
    <div className="min-h-screen bg-muted flex flex-col items-center justify-center p-4">
      <h1 className="text-foreground text-4xl font-bold mb-10">Select Persona</h1>
      <div className="flex flex-wrap justify-center gap-6 md:gap-10">
        {profiles.map((profile) => (
          <div
            key={profile.id}
            className="flex flex-col items-center cursor-pointer group"
            onMouseEnter={() => setHoveredProfile(profile.id)}
            onMouseLeave={() => setHoveredProfile(null)}
            onClick={() => handleProfileSelect(profile)}
          >
            <div
              className={`relative mb-3 overflow-hidden rounded-full border-4 ${
                hoveredProfile === profile.id
                  ? "border-brand shadow-elevated"
                  : "border-border"
              } transition-all duration-200`}
            >
              <div className="h-32 w-32 md:h-40 md:w-40 flex items-center justify-center">
                <img
                  src={profile.avatar}
                  alt={profile.name}
                  className="h-full w-full object-cover p-2"
                />
              </div>
            </div>
            <span
              className={`text-lg font-medium transition-colors duration-200 ${
                hoveredProfile === profile.id
                  ? "text-brand"
                  : "text-foreground"
              }`}
            >
              {profile.name}
            </span>
            <span className="text-sm font-semibold text-muted-foreground">
              {profile.description}
            </span>
          </div>
        ))}
      </div>
      
      {/* Admin Login Button — by aaryan */}
      <div className="mt-12">
        <button
          onClick={() => {
            dispatch(
              login({
                token: "mock-jwt-token-admin",
                user: {
                  employee_id: "HR001",
                  email: "admin@example.com",
                  role: "hr",
                },
              })
            );
            navigate(`/admin`);
          }}
          className="px-6 py-3 bg-secondary text-secondary-foreground font-semibold rounded-lg hover:bg-secondary/80 transition-colors border border-border"
        >
          Login as HR Admin
        </button>
      </div>
    </div>
  );
};

export default ProfileSelectPage;
