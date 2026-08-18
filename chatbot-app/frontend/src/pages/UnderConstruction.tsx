import { BarChart3 } from "lucide-react";

export default function UnderConstruction() {
  return (
    <div className="flex-1 overflow-auto">
      {/* Header - now in gray area */}
      <header className=" bg-gray-100 z-10 p-6 pt-8">
        <div className="flex items-center gap-3">
          <span className="text-brand">
            <BarChart3 size={40} />
          </span>
          <h1 className="text-4xl font-semibold text-gray-800">Link</h1>
        </div>
      </header>

      {/* Dashboard content */}
      <main className="p-6 pt-4">Under Construction</main>
    </div>
  );
}
