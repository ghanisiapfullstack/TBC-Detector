import React from "react";
import Header from "./Header";
import AnalysisPage from "./AnalysisPage";

export default function App() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Header />
      <AnalysisPage />
      <footer className="border-t border-slate-200 bg-white">
        <div className="max-w-5xl mx-auto px-6 py-6 text-xs text-slate-500 text-center">
          TB Detector &middot; Alat bantu skrining berbasis AI &middot;
          <span className="ml-1">Bukan pengganti diagnosis medis profesional.</span>
        </div>
      </footer>
    </div>
  );
}
